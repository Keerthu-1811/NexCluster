import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:visteon_app/features/navigation/guidance.dart';
import 'package:visteon_app/shared/protocol/ble_protocol.dart';
import 'package:visteon_app/shared/services/direct_backend.dart';
import 'package:visteon_app/shared/services/transport_mode.dart';

List<int> bytes(String hex) => [
  for (var offset = 0; offset < hex.length; offset += 2)
    int.parse(hex.substring(offset, offset + 2), radix: 16),
];

void main() {
  final vectors = jsonDecode(
    File('../protocol/vectors.json').readAsStringSync(),
  );
  test('Dart and Python share the telemetry binary vectors', () {
    for (final vector in vectors['telemetry']) {
      final decoded = BleProtocol.decodeTelemetry(
        bytes(vector['hex'] as String),
      );
      expect(decoded.fuelPercent, vector['input']['fuel_percent']);
      expect(decoded.batteryVoltage, vector['input']['battery_voltage']);
      expect(decoded.simulatedSpeedKmh, vector['input']['simulated_speed_kmh']);
    }
    for (final hex in vectors['invalid']) {
      expect(
        () => BleProtocol.decodeTelemetry(bytes(hex as String)),
        throwsFormatException,
      );
    }
  });

  test('Dart navigation encoding matches the Python reassembly vector', () {
    final data = vectors['navigation'];
    final body = data['body'];
    expect(
      guidanceFrames(
        body['sequence'] as int,
        active: body['navigation_active'] as bool,
        maneuver: body['maneuver'] as String,
        meters: body['distance_to_turn_m'] as int,
        instruction: body['instruction'] as String,
        timestamp: body['timestamp_ms'] as int,
      ),
      (data['fragments'] as List).map((hex) => bytes(hex as String)).toList(),
    );
  });

  test('HTTP telemetry preserves zero and rejects invalid fields', () {
    final state = backendTelemetry({
      'protocol_version': 1,
      'sequence': 1,
      'fuel_percent': 0,
      'battery_voltage': 'bad',
      'updated_at': '2026-12-01T00:00:00Z',
    });
    expect(state.fuelPercent, 0);
    expect(state.batteryVoltage, isNull);
    expect(TransportMode.parse('http'), TransportMode.http);
    expect(TransportMode.parse('ble'), TransportMode.ble);
    expect(() => TransportMode.parse('automatic'), throwsArgumentError);
  });
}
