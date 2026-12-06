import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:visteon_app/features/navigation/guidance.dart';
import 'package:visteon_app/features/navigation/routing.dart';
import 'package:visteon_app/shared/models/vehicle_state.dart';

void main() {
  test('guidance fits default ATT payload and round-trips UTF-8', () {
    final frames = guidanceFrames(
      0x1234,
      active: true,
      maneuver: 'turn_left',
      meters: 250,
      instruction: 'Turn left onto Rue de l’Église',
      timestamp: 123,
    );
    for (var i = 0; i < frames.length; i++) {
      expect(frames[i].length, lessThanOrEqualTo(20));
      expect(frames[i].take(5), [1, 0x34, 0x12, i, frames.length]);
    }
    final body = jsonDecode(
      utf8.decode(frames.expand((frame) => frame.skip(5)).toList()),
    );
    expect(body['instruction'], 'Turn left onto Rue de l’Église');
    expect(body['distance_to_turn_m'], 250);
  });

  test('maps OSRM maneuvers into the cluster protocol', () {
    expect(mapManeuver('turn', 'sharp left'), 'turn_left');
    expect(mapManeuver('roundabout', 'right'), 'roundabout');
    expect(mapManeuver('arrive', null), 'arrive');
    expect(mapManeuver('unknown', null), 'unknown');
  });

  test('telemetry expires independently of its values', () {
    final now = DateTime.utc(2026);
    final state = VehicleState(
      protocolVersion: 1,
      sequence: 3,
      receivedAt: now,
    );
    expect(state.freshness(now), DataFreshness.live);
    expect(
      state.freshness(now.add(const Duration(seconds: 4))),
      DataFreshness.stale,
    );
    expect(VehicleState.unavailable.freshness(now), DataFreshness.unavailable);
  });
}
