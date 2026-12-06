import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:latlong2/latlong.dart';
import 'package:visteon_app/features/navigation/guidance.dart';
import 'package:visteon_app/features/navigation/route_preview.dart';

void main() {
  test('route preview keeps the bend and clips the path ahead', () {
    final preview = routePreview(const LatLng(0, 0), const [
      LatLng(-0.001, 0),
      LatLng(0.001, 0),
      LatLng(0.001, 0.004),
    ]);
    expect(preview, [
      [0, 0],
      [0, 111],
      [239, 111],
    ]);
    expect(
      routePreview(const LatLng(1, 0), const [LatLng(0, 0), LatLng(0, 1)]),
      isNull,
    );
  });

  test('mini-map fragments fit the receiver limits even with escaped text', () {
    final frames = guidanceFrames(
      1,
      active: true,
      maneuver: 'turn_left',
      meters: 180,
      instruction: '\u0000' * 160,
      timestamp: 1800000000000,
      preview: List.generate(10, (i) => [500 - i, -500 + i]),
    );
    expect(frames.length, lessThanOrEqualTo(80));
    expect(frames.every((frame) => frame.length <= 20), isTrue);
    final body = jsonDecode(
      utf8.decode(frames.expand((frame) => frame.skip(5)).toList()),
    );
    expect(body['route_preview_m'][0], [500, -500]);
  });
}
