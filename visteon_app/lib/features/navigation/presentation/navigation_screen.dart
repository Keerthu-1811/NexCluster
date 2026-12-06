import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart' hide Step;
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';

import '../../../core/widgets/app_shell.dart';
import '../../../shared/services/direct_backend.dart';
import '../../../shared/services/guidance_transport.dart';
import '../../bluetooth/presentation/bluetooth_controller.dart';
import '../routing.dart';
import '../route_preview.dart';
import '../guidance_heartbeat.dart';

class NavigationScreen extends ConsumerStatefulWidget {
  const NavigationScreen({super.key});

  @override
  ConsumerState<NavigationScreen> createState() => _NavigationScreenState();
}

class _NavigationScreenState extends ConsumerState<NavigationScreen>
    with SingleTickerProviderStateMixin {
  final routing = Routing();
  final map = MapController();
  final search = TextEditingController();
  StreamSubscription<Position>? gps;
  Timer? gpsRetry;
  final guidanceHeartbeat = GuidanceHeartbeat();
  LatLng? location;
  Place? destination;
  RoutePlan? plan;
  List<Place> results = [];
  bool busy = false, active = false, arrived = false, closed = false;
  int index = 0, sequence = DateTime.now().millisecondsSinceEpoch & 65535;
  double distance = 0;
  String? error;
  String sync = 'Cluster disconnected';
  DateTime lastSend = DateTime.fromMillisecondsSinceEpoch(0);
  DateTime lastReroute = DateTime.fromMillisecondsSinceEpoch(0);
  bool sending = false, pending = false;
  bool followingLocation = false;
  bool gpsInterrupted = false;
  late final AnimationController cameraAnimation;
  VoidCallback? cameraTick;

  @override
  void initState() {
    super.initState();
    cameraAnimation = AnimationController(vsync: this);
  }

  void focusLocation(LatLng point, double zoom, Duration duration) {
    cameraAnimation.stop();
    final previous = cameraTick;
    if (previous != null) cameraAnimation.removeListener(previous);
    if (MediaQuery.disableAnimationsOf(context)) {
      map.move(point, zoom);
      return;
    }
    final start = map.camera.center;
    final startZoom = map.camera.zoom;
    final longitudeDelta =
        (point.longitude - start.longitude + 540) % 360 - 180;
    void tick() {
      final t = Curves.easeOutCubic.transform(cameraAnimation.value);
      map.move(
        LatLng(
          start.latitude + (point.latitude - start.latitude) * t,
          (start.longitude + longitudeDelta * t + 540) % 360 - 180,
        ),
        startZoom + (zoom - startZoom) * t,
      );
    }

    cameraTick = tick;
    cameraAnimation.duration = duration;
    cameraAnimation.addListener(tick);
    unawaited(cameraAnimation.forward(from: 0));
  }

  double between(LatLng a, LatLng b) => Geolocator.distanceBetween(
    a.latitude,
    a.longitude,
    b.latitude,
    b.longitude,
  );

  Future<void> locate() async {
    if (!await Geolocator.isLocationServiceEnabled()) {
      throw StateError('Turn on phone location services.');
    }
    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }
    if (permission == LocationPermission.deniedForever) {
      throw StateError('Allow location in Android app settings.');
    }
    if (permission == LocationPermission.denied) {
      throw StateError('Allow location to use navigation.');
    }
    final position = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(
        timeLimit: Duration(seconds: 20),
      ),
    );
    if (!mounted) return;
    setState(() => location = LatLng(position.latitude, position.longitude));
  }

  Future<void> run(Future<void> Function() operation) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await operation();
    } catch (failure) {
      if (mounted) {
        setState(
          () => error = failure is StateError
              ? failure.message
              : 'Navigation is temporarily unavailable. Check GPS and your internet connection.',
        );
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> preview(Place place, {bool reroute = false}) async {
    if (location == null) await locate();
    if (!mounted) return;
    final route = await routing.route(location!, place.point);
    if (!mounted || (reroute && !active)) return;
    setState(() {
      plan = route;
      destination = place;
      results = [];
      arrived = false;
      index = 0;
      distance = between(location!, route.steps.first.point);
    });
    if (!reroute && route.line.length > 1) {
      cameraAnimation.stop();
      map.fitCamera(
        CameraFit.bounds(
          bounds: LatLngBounds.fromPoints(route.line),
          padding: const EdgeInsets.fromLTRB(35, 100, 35, 250),
        ),
      );
    }
    if (reroute) unawaited(transmit());
  }

  Future<void> start() async {
    await locate();
    if (!mounted) return;
    setState(() {
      active = true;
      gpsInterrupted = false;
      followingLocation = true;
      distance = between(location!, plan!.steps[index].point);
    });
    focusLocation(location!, 17, const Duration(milliseconds: 650));
    watchGps();
    guidanceHeartbeat.start(() {
      if (mounted && active && !sending) unawaited(transmit());
    });
    unawaited(transmit());
  }

  void watchGps() {
    gps =
        Geolocator.getPositionStream(
          locationSettings: const LocationSettings(
            accuracy: LocationAccuracy.best,
          ),
        ).listen(
          onPosition,
          onError: (Object failure) {
            if (mounted && active) {
              markGpsInterrupted();
            }
          },
          onDone: () {
            if (mounted && active) {
              markGpsInterrupted();
              gpsRetry?.cancel();
              gpsRetry = Timer(const Duration(seconds: 3), () {
                if (mounted && active) watchGps();
              });
            }
          },
        );
  }

  void markGpsInterrupted() {
    setState(() {
      gpsInterrupted = true;
      error = 'Waiting for GPS. Showing the last known guidance.';
    });
  }

  void onPosition(Position position) {
    if (!mounted || !active || position.accuracy > 45) return;
    final current = LatLng(position.latitude, position.longitude);
    final route = plan!;
    final now = DateTime.now();
    final previousIndex = index;
    final previousDistance = distance;
    setState(() {
      location = current;
      gpsInterrupted = false;
      if (error == 'Waiting for GPS. Showing the last known guidance.') {
        error = null;
      }
      distance = between(current, route.steps[index].point);
      if (distance < 30 && index < route.steps.length - 1) {
        index++;
        distance = between(current, route.steps[index].point);
      }
    });
    if (followingLocation) {
      focusLocation(current, 17, const Duration(milliseconds: 350));
    }
    if (index == route.steps.length - 1 && distance < 25) {
      finish(reached: true);
      return;
    }
    if (!busy &&
        now.difference(lastReroute).inSeconds >= 20 &&
        offRoute(current, route.line)) {
      lastReroute = now;
      unawaited(run(() => preview(destination!, reroute: true)));
    }
    if (previousIndex != index ||
        now.difference(lastSend).inSeconds >= 5 ||
        (now.difference(lastSend).inSeconds >= 2 &&
            (previousDistance - distance).abs() >= 20)) {
      unawaited(transmit());
    }
  }

  bool offRoute(LatLng point, List<LatLng> line) {
    final scale = math.cos(point.latitude * math.pi / 180);
    for (var i = 1; i < line.length; i++) {
      final a = line[i - 1], b = line[i];
      final x = (a.longitude - point.longitude) * scale;
      final y = a.latitude - point.latitude;
      final dx = (b.longitude - a.longitude) * scale;
      final dy = b.latitude - a.latitude;
      final length = dx * dx + dy * dy;
      final t = length == 0
          ? 0.0
          : (-(x * dx + y * dy) / length).clamp(0.0, 1.0);
      if ((x + dx * t) * (x + dx * t) + (y + dy * t) * (y + dy * t) <
          0.00065 * 0.00065) {
        return false;
      }
    }
    return true;
  }

  void finish({bool reached = false}) {
    guidanceHeartbeat.stop();
    gpsRetry?.cancel();
    cameraAnimation.stop();
    unawaited(gps?.cancel());
    gps = null;
    setState(() {
      active = false;
      followingLocation = false;
      arrived = reached;
      plan = null;
    });
    unawaited(transmit());
  }

  Future<void> transmit() async {
    if (active && gpsInterrupted) return;
    if (sending) {
      pending = true;
      return;
    }
    final direct = ref.read(backendStateProvider).valueOrNull != null;
    if (!direct && !ref.read(bluetoothControllerProvider).isReady) return;
    sending = true;
    final id = sequence = (sequence + 1) & 65535;
    final step = active ? plan?.steps[index] : null;
    final now = DateTime.now();
    lastSend = now;
    final route = plan;
    final progress = step != null && route != null
        ? routeProgress(route)
        : null;
    final position = location;
    final preview = step != null && position != null && route != null
        ? routePreview(position, route.line)
        : null;
    final previewSupported =
        direct || ref.read(bleRepositoryProvider).supportsRoutePreview;
    try {
      setState(() => sync = 'Sending guidance');
      final result = await ref.read(guidanceTransportProvider).send((
        sequence: id,
        eta: progress == null ? null : '${(progress.seconds / 60).ceil()} min',
        remainingKm: progress == null
            ? null
            : (progress.meters / 100).round() / 10,
        preview: preview,
        active: step != null,
        maneuver: step?.maneuver ?? (arrived ? 'arrive' : 'unknown'),
        meters: step == null ? null : distance.round().clamp(0, 1000000),
        instruction: step?.instruction ?? '',
        timestamp: now.millisecondsSinceEpoch,
      ));
      if (!closed) {
        setState(
          () => sync = switch (result) {
            GuidanceResult.accepted =>
              step == null
                  ? 'Guidance cleared'
                  : !previewSupported
                  ? 'Guidance synchronized · Pi mini-map unsupported'
                  : preview == null
                  ? 'Guidance synchronized · Waiting for route preview'
                  : 'Guidance synchronized · Mini-map sent',
            GuidanceResult.unavailable =>
              'Cluster guidance channel unavailable',
            GuidanceResult.rejected => 'Cluster rejected guidance',
            GuidanceResult.timedOut => 'No cluster acknowledgment',
          },
        );
      }
    } catch (_) {
      if (!closed) setState(() => sync = 'Could not send cluster guidance');
    } finally {
      sending = false;
      if (pending && !closed) {
        pending = false;
        unawaited(transmit());
      }
    }
  }

  @override
  void dispose() {
    closed = true;
    guidanceHeartbeat.stop();
    gpsRetry?.cancel();
    unawaited(gps?.cancel());
    search.dispose();
    cameraAnimation.dispose();
    map.dispose();
    super.dispose();
  }

  ({double meters, double seconds}) routeProgress(RoutePlan route) {
    if (!active) return (meters: route.meters, seconds: route.seconds);
    final following = route.steps.skip(index);
    return (
      meters:
          distance +
          following.fold<double>(0, (sum, step) => sum + step.meters),
      seconds:
          following.fold<double>(0, (sum, step) => sum + step.seconds) +
          (route.meters > 0 ? distance * route.seconds / route.meters : 0),
    );
  }

  @override
  Widget build(BuildContext context) {
    final direct = ref.watch(
      backendStateProvider.select((state) => state.valueOrNull != null),
    );
    ref.listen(
      backendStateProvider.select((state) => state.valueOrNull != null),
      (_, ready) {
        if (ready && active) unawaited(transmit());
        if (!ready && mounted) setState(() => sync = 'Cluster disconnected');
      },
    );
    final connected = ref.watch(
      bluetoothControllerProvider.select((value) => value.isReady),
    );
    ref.listen(bluetoothControllerProvider.select((value) => value.isReady), (
      _,
      ready,
    ) {
      if (ready) {
        unawaited(transmit());
      } else {
        setState(() => sync = 'Cluster disconnected');
      }
    });
    final colors = Theme.of(context).colorScheme;
    final route = plan;
    final step = active ? route?.steps[index] : null;
    final progress = route == null ? null : routeProgress(route);
    final remaining = progress?.meters;
    final seconds = progress?.seconds;
    return AppShell(
      index: 1,
      child: Stack(
        children: [
          FlutterMap(
            mapController: map,
            options: MapOptions(
              initialCenter: const LatLng(0, 0),
              initialZoom: 2,
              onPositionChanged: (_, hasGesture) {
                if (!hasGesture) return;
                cameraAnimation.stop();
                if (followingLocation) {
                  setState(() => followingLocation = false);
                }
              },
            ),
            children: [
              if (Routing.tileUrl.isNotEmpty)
                TileLayer(
                  urlTemplate: Routing.tileUrl,
                  userAgentPackageName: 'com.example.visteon_app',
                ),
              if (route != null)
                PolylineLayer(
                  polylines: [
                    Polyline(
                      points: route.line,
                      strokeWidth: 5,
                      color: colors.secondary,
                    ),
                  ],
                ),
              if (location case final point?)
                MarkerLayer(
                  markers: [
                    Marker(
                      point: point,
                      child: DecoratedBox(
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: colors.secondary.withValues(alpha: .22),
                        ),
                        child: Center(
                          child: Container(
                            width: 17,
                            height: 17,
                            decoration: BoxDecoration(
                              color: colors.secondary,
                              shape: BoxShape.circle,
                              border: Border.all(color: Colors.white, width: 2),
                            ),
                          ),
                        ),
                      ),
                    ),
                    if (destination case final place?)
                      Marker(
                        point: place.point,
                        child: const Icon(
                          Icons.place,
                          color: Colors.deepOrange,
                        ),
                      ),
                  ],
                ),
            ],
          ),
          Positioned(
            top: 12,
            left: 12,
            right: 12,
            child: Column(
              children: [
                if (step != null)
                  Card(
                    elevation: 3,
                    child: AnimatedSwitcher(
                      duration: const Duration(milliseconds: 240),
                      child: ListTile(
                        key: ValueKey(step.instruction),
                        leading: Icon(
                          switch (step.maneuver) {
                            'turn_left' || 'slight_left' => Icons.turn_left,
                            'turn_right' || 'slight_right' => Icons.turn_right,
                            'u_turn' => Icons.u_turn_left,
                            'roundabout' => Icons.roundabout_right,
                            'arrive' => Icons.place,
                            _ => Icons.straight,
                          },
                          size: 30,
                          color: colors.secondary,
                        ),
                        title: Text(
                          '${distance.round()} m · ${step.instruction}',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                        subtitle: Text(
                          connected || direct ? sync : 'Cluster disconnected',
                        ),
                      ),
                    ),
                  ),
                if (!active)
                  SearchBar(
                    controller: search,
                    enabled: Routing.configured && !busy,
                    hintText: 'Search for a destination',
                    onSubmitted: (query) => run(() async {
                      if (query.trim().isEmpty) return;
                      final found = await routing.search(
                        query.trim(),
                        near: map.camera.zoom >= 10 ? map.camera.center : null,
                      );
                      if (mounted) {
                        setState(() {
                          results = found;
                          error = found.isEmpty
                              ? 'No destinations found.'
                              : null;
                        });
                      }
                    }),
                    leading: const Icon(Icons.search),
                  ),
                if (!active || !followingLocation)
                  Align(
                    alignment: Alignment.centerRight,
                    child: IconButton.filledTonal(
                      tooltip: active
                          ? 'Resume following'
                          : 'Show current location',
                      onPressed: busy
                          ? null
                          : () => run(() async {
                              if (!active || location == null) await locate();
                              if (!mounted || location == null) return;
                              if (active) {
                                setState(() => followingLocation = true);
                              }
                              focusLocation(
                                location!,
                                active ? 17 : 15,
                                const Duration(milliseconds: 500),
                              );
                            }),
                      icon: const Icon(Icons.my_location),
                    ),
                  ),
                if (busy) const LinearProgressIndicator(),
                if (results.isNotEmpty)
                  Card(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxHeight: 180),
                      child: ListView(
                        shrinkWrap: true,
                        children: [
                          for (final place in results)
                            ListTile(
                              title: Text(place.name),
                              enabled: !busy,
                              onTap: () => run(() => preview(place)),
                            ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ),
          Positioned(
            left: 12,
            right: 12,
            bottom: 8,
            child: AnimatedSize(
              duration: const Duration(milliseconds: 240),
              curve: Curves.easeOutCubic,
              alignment: Alignment.bottomCenter,
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (Routing.tileUrl.isNotEmpty)
                        Text(
                          Routing.attribution,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      if (!Routing.configured)
                        const Text(
                          'Navigation setup required. Configure the map, search and routing providers.',
                        ),
                      if (error != null)
                        Text(error!, style: TextStyle(color: colors.error)),
                      if (arrived) const Text('Destination reached'),
                      if (!active && route != null)
                        Text(
                          destination!.name,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                      if (remaining != null && seconds != null)
                        Text(
                          '${(remaining / 1000).toStringAsFixed(1)} km · ${(seconds / 60).ceil()} min',
                        ),
                      if (!active)
                        Text(
                          direct
                              ? 'Backend connected'
                              : connected
                              ? sync
                              : 'Cluster disconnected',
                        ),
                      if (active)
                        OutlinedButton(
                          onPressed: () => finish(),
                          child: const Text('End navigation'),
                        ),
                      if (!active && route != null)
                        FilledButton(
                          onPressed: busy ? null : () => run(start),
                          child: const Text('Start navigation'),
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
