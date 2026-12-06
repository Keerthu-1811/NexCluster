import 'dart:async';

import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../shared/models/vehicle_state.dart';
import '../../../shared/services/transport_mode.dart';
import '../data/ble_repository.dart';
import '../domain/connection_state.dart';

final bleRepositoryProvider = Provider((ref) {
  final repository = BleRepository();
  ref.onDispose(repository.dispose);
  return repository;
});
final vehicleStateProvider = StateProvider<VehicleState>(
  (_) => VehicleState.unavailable,
);
final telemetryClockProvider = StreamProvider.autoDispose<DateTime>((ref) {
  final updates = StreamController<DateTime>();
  final timer = Timer.periodic(
    const Duration(seconds: 1),
    (_) => updates.add(DateTime.now()),
  );
  ref.onDispose(() {
    timer.cancel();
    unawaited(updates.close());
  });
  return updates.stream;
});
final bluetoothControllerProvider =
    StateNotifierProvider<BluetoothController, ClusterConnectionState>(
      (ref) => BluetoothController(ref, ref.watch(bleRepositoryProvider)),
    );

class BluetoothController extends StateNotifier<ClusterConnectionState> {
  BluetoothController(this.ref, this.repository)
    : super(const ClusterConnectionState());
  final Ref ref;
  final BleRepository repository;
  StreamSubscription<List<ScanResult>>? _scan;
  StreamSubscription<VehicleState>? _telemetry;
  StreamSubscription<bool>? _scanning;
  StreamSubscription<BluetoothConnectionState>? _link;
  int _generation = 0;

  Future<void> startScan() async {
    if (TransportMode.selected != TransportMode.ble) {
      state = const ClusterConnectionState(
        phase: ClusterConnectionPhase.error,
        message: 'Build with TRANSPORT=ble to connect to a BLE cluster.',
      );
      return;
    }
    try {
      if (!await FlutterBluePlus.isSupported) {
        throw StateError('This phone does not support Bluetooth Low Energy.');
      }
      if (!await repository.requestPermissions()) {
        state = const ClusterConnectionState(
          phase: ClusterConnectionPhase.error,
          message: 'Bluetooth permission is required to find your cluster.',
        );
        return;
      }
      if (await FlutterBluePlus.adapterState.first !=
          BluetoothAdapterState.on) {
        throw StateError('Turn on Bluetooth and try again.');
      }
      state = const ClusterConnectionState(
        phase: ClusterConnectionPhase.scanning,
      );
      await _scan?.cancel();
      await _scanning?.cancel();
      _scanning = FlutterBluePlus.isScanning.skip(1).listen((scanning) {
        if (!scanning &&
            mounted &&
            state.phase == ClusterConnectionPhase.scanning) {
          state = state.copyWith(
            phase: ClusterConnectionPhase.disconnected,
            message: state.devices.isEmpty
                ? 'No compatible clusters found. Try scanning again.'
                : null,
          );
        }
      });
      _scan = repository.scan().listen(
        (devices) => state = state.copyWith(devices: devices),
        onError: (Object error) => state = ClusterConnectionState(
          phase: ClusterConnectionPhase.error,
          message: _friendlyError(error),
        ),
      );
    } catch (error) {
      if (mounted) {
        state = ClusterConnectionState(
          phase: ClusterConnectionPhase.error,
          message: _friendlyError(error),
        );
      }
    }
  }

  Future<void> connect(ScanResult result) async {
    if (TransportMode.selected != TransportMode.ble) return;
    final generation = ++_generation;
    await _scanning?.cancel();
    await _scan?.cancel();
    state = state.copyWith(
      phase: ClusterConnectionPhase.connecting,
      connectedDevice: result.device,
      clearMessage: true,
    );
    await FlutterBluePlus.stopScan();
    await _connect(result.device, generation);
  }

  Future<bool> _connect(BluetoothDevice device, int generation) async {
    try {
      await _link?.cancel();
      await _telemetry?.cancel();
      final stream = await repository.connect(device);
      if (!mounted || generation != _generation) return false;
      state = state.copyWith(phase: ClusterConnectionPhase.ready);
      _telemetry = stream.listen(
        (value) => ref.read(vehicleStateProvider.notifier).state = value,
        onError: (Object error) {},
      );
      _link = device.connectionState.listen((link) {
        if (link == BluetoothConnectionState.disconnected &&
            mounted &&
            generation == _generation &&
            state.isReady) {
          unawaited(_reconnect(device, generation));
        }
      });
      return true;
    } catch (error) {
      await repository.disconnect();
      if (!mounted || generation != _generation) return false;
      state = ClusterConnectionState(
        phase: ClusterConnectionPhase.error,
        message: _friendlyError(error),
      );
      return false;
    }
  }

  Future<void> _reconnect(BluetoothDevice device, int generation) async {
    ref.read(vehicleStateProvider.notifier).state = VehicleState.unavailable;
    for (final seconds in [1, 2, 4]) {
      state = ClusterConnectionState(
        phase: ClusterConnectionPhase.reconnecting,
        connectedDevice: device,
      );
      await Future<void>.delayed(Duration(seconds: seconds));
      if (!mounted || generation != _generation) return;
      if (await _connect(device, generation)) return;
      if (!mounted || generation != _generation) return;
    }
  }

  Future<void> disconnect() async {
    _generation++;
    await _link?.cancel();
    await _telemetry?.cancel();
    await repository.disconnect();
    ref.read(vehicleStateProvider.notifier).state = VehicleState.unavailable;
    state = const ClusterConnectionState();
  }

  String _friendlyError(Object error) => error is StateError
      ? error.message
      : 'Unable to connect. Check that the cluster is on and nearby.';

  @override
  void dispose() {
    _generation++;
    _link?.cancel();
    _scanning?.cancel();
    _scan?.cancel();
    _telemetry?.cancel();
    super.dispose();
  }
}
