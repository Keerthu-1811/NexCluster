import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../features/bluetooth/presentation/bluetooth_controller.dart';
import '../models/vehicle_state.dart';
import 'direct_backend.dart';
import 'transport_mode.dart';

final clusterTelemetryProvider =
    Provider.autoDispose<
      ({VehicleState vehicle, bool simulated, bool direct, bool connected})
    >((ref) {
      if (TransportMode.selected == TransportMode.ble) {
        final connected = ref.watch(
          bluetoothControllerProvider.select((state) => state.isReady),
        );
        return (
          vehicle: connected
              ? ref.watch(vehicleStateProvider)
              : VehicleState.unavailable,
          simulated: kDebugMode && const bool.fromEnvironment('BLE_BENCH'),
          direct: false,
          connected: connected,
        );
      }
      final payload = ref.watch(backendStateProvider).valueOrNull;
      final simulated = payload?['telemetry_source'] == 'simulated';
      return (
        vehicle: payload == null || (simulated && !kDebugMode)
            ? VehicleState.unavailable
            : backendTelemetry(payload),
        simulated: simulated && kDebugMode,
        direct: payload != null,
        connected: payload != null,
      );
    });
