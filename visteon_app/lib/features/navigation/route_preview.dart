import 'dart:math' as math;

import 'package:latlong2/latlong.dart';

const _metersPerDegree = 111195.0;
typedef _Point = math.Point<double>;

/// A north-up, phone-relative route preview in whole east/north meters.
List<List<int>>? routePreview(LatLng origin, List<LatLng> route) {
  if (route.length < 2) return null;
  final longitudeScale = math.cos(origin.latitude * math.pi / 180);
  final points = [
    for (final point in route)
      _Point(
        ((point.longitude - origin.longitude + 540) % 360 - 180) *
            _metersPerDegree *
            longitudeScale,
        (point.latitude - origin.latitude) * _metersPerDegree,
      ),
  ];
  var best = const _Point(0, 0);
  var nearestDistance = double.infinity;
  var next = 0;
  for (var i = 1; i < points.length; i++) {
    final candidate = _project(const _Point(0, 0), points[i - 1], points[i]);
    if (candidate.magnitude < nearestDistance) {
      nearestDistance = candidate.magnitude;
      best = candidate;
      next = i;
    }
  }
  if (nearestDistance > 65) return null;

  final preview = [best];
  var remaining = 350.0;
  for (var i = next; i < points.length && remaining > 0; i++) {
    final delta = points[i] - preview.last;
    final length = delta.magnitude;
    if (length < 0.5) continue;
    preview.add(preview.last + delta * math.min(1, remaining / length));
    remaining -= length;
  }
  if (preview.length < 2) return null;

  // Keep the most significant corners first, with a fixed BLE payload budget.
  final keep = <int>{0, preview.length - 1};
  while (keep.length < 10) {
    final anchors = keep.toList()..sort();
    var strongest = 3.0;
    int? corner;
    for (var k = 1; k < anchors.length; k++) {
      final a = anchors[k - 1], b = anchors[k];
      for (var i = a + 1; i < b; i++) {
        final deviation = preview[i].distanceTo(
          _project(preview[i], preview[a], preview[b]),
        );
        if (deviation > strongest) {
          strongest = deviation;
          corner = i;
        }
      }
    }
    if (corner == null) break;
    keep.add(corner);
  }
  return [
    for (final i in keep.toList()..sort())
      [preview[i].x.round(), preview[i].y.round()],
  ];
}

_Point _project(_Point point, _Point a, _Point b) {
  final step = b - a;
  final lengthSquared = step.x * step.x + step.y * step.y;
  if (lengthSquared == 0) return a;
  final fromA = point - a;
  final fraction = ((fromA.x * step.x + fromA.y * step.y) / lengthSquared)
      .clamp(0.0, 1.0);
  return a + step * fraction;
}
