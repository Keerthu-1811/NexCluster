import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../features/bluetooth/presentation/bluetooth_controller.dart';
import '../../features/navigation/guidance.dart';
import 'direct_backend.dart';
import 'transport_mode.dart';

enum GuidanceResult { accepted, rejected, unavailable, timedOut }

typedef Guidance = ({
  int sequence,
  bool active,
  String maneuver,
  int? meters,
  String instruction,
  int timestamp,
  List<List<int>>? preview,
  String? eta,
  double? remainingKm,
});

abstract interface class GuidanceTransport {
  Future<GuidanceResult> send(Guidance guidance);
}

final guidanceTransportProvider = Provider<GuidanceTransport>(
  (ref) => TransportMode.selected == TransportMode.http
      ? HttpGuidance(ref.read(directBackendProvider))
      : BleGuidance(ref),
);

class HttpGuidance implements GuidanceTransport {
  HttpGuidance(this.backend);
  final DirectBackend backend;

  @override
  Future<GuidanceResult> send(Guidance message) async {
    final result = await backend.request(
      '/api/v1/navigation/state',
      body: guidanceBody(
        message.sequence,
        active: message.active,
        maneuver: message.maneuver,
        meters: message.meters,
        instruction: message.instruction,
        timestamp: message.timestamp,
        preview: message.preview,
        eta: message.eta,
        remainingKm: message.remainingKm,
      ),
    );
    return result['sequence'] == message.sequence
        ? GuidanceResult.accepted
        : GuidanceResult.rejected;
  }
}

class BleGuidance implements GuidanceTransport {
  BleGuidance(this.ref);
  final Ref ref;

  @override
  Future<GuidanceResult> send(Guidance message) async {
    final repository = ref.read(bleRepositoryProvider);
    final channel = repository.navigation;
    final ack = repository.navigationAck;
    if (channel == null || ack == null) return GuidanceResult.unavailable;
    final result = Completer<GuidanceResult>();
    final subscription = ack.onValueReceived.listen((value) {
      if (value.length != 4 ||
          value[0] != 1 ||
          (value[1] | value[2] << 8) != message.sequence ||
          result.isCompleted) {
        return;
      }
      result.complete(
        value[3] == 0 ? GuidanceResult.accepted : GuidanceResult.rejected,
      );
    });
    try {
      for (final frame in guidanceFrames(
        message.sequence,
        active: message.active,
        maneuver: message.maneuver,
        meters: message.meters,
        instruction: message.instruction,
        timestamp: message.timestamp,
        preview: repository.supportsRoutePreview ? message.preview : null,
        eta: repository.supportsRouteProgress ? message.eta : null,
        remainingKm: repository.supportsRouteProgress
            ? message.remainingKm
            : null,
      )) {
        if (repository.navigation != channel) return GuidanceResult.unavailable;
        await channel.write(frame, timeout: 3);
      }
      return await result.future.timeout(
        const Duration(seconds: 3),
        onTimeout: () => GuidanceResult.timedOut,
      );
    } finally {
      await subscription.cancel();
    }
  }
}
