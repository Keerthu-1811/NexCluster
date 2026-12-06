import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:latlong2/latlong.dart';

typedef Place = ({String name, LatLng point});
typedef Step = ({
  LatLng point,
  String maneuver,
  String instruction,
  double meters,
  double seconds,
});
typedef RoutePlan = ({
  List<LatLng> line,
  List<Step> steps,
  double meters,
  double seconds,
});

class Routing {
  static const searchBase = String.fromEnvironment('GEOCODER_URL');
  static const routeBase = String.fromEnvironment(
    'ROUTER_URL',
    defaultValue: kDebugMode
        ? 'https://routing.openstreetmap.de/routed-car'
        : '',
  );
  static const tileUrl = String.fromEnvironment(
    'TILE_URL',
    defaultValue: kDebugMode
        ? 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
        : '',
  );
  static const attribution = String.fromEnvironment(
    'MAP_ATTRIBUTION',
    defaultValue: '© OpenStreetMap contributors',
  );
  static bool get configured =>
      (searchBase.isNotEmpty || kDebugMode) && routeBase.isNotEmpty;

  Future<dynamic> _get(String url, Map<String, String> query) async {
    final uri = Uri.parse(url).replace(queryParameters: query);
    if (uri.scheme != 'https' || uri.host.isEmpty) {
      throw const FormatException('Navigation providers require HTTPS URLs.');
    }
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 10);
    try {
      final request = await client
          .getUrl(uri)
          .timeout(const Duration(seconds: 12));
      request.headers.set(HttpHeaders.userAgentHeader, 'VisteonCompanion/1.0');
      final response = await request.close().timeout(
        const Duration(seconds: 15),
      );
      if (response.statusCode != 200) {
        throw HttpException('Provider returned ${response.statusCode}');
      }
      return jsonDecode(
        await response
            .transform(utf8.decoder)
            .join()
            .timeout(const Duration(seconds: 15)),
      );
    } finally {
      client.close(force: true);
    }
  }

  Future<List<Place>> search(String query, {LatLng? near}) async {
    if (searchBase.isEmpty && kDebugMode) {
      final data = await _get('https://photon.komoot.io/api/', {
        'q': query,
        'limit': '12',
        if (near != null) 'lat': near.latitude.toStringAsFixed(2),
        if (near != null) 'lon': near.longitude.toStringAsFixed(2),
      });
      return [
        for (final feature in data['features'] as List)
          (
            name: {
              for (final key in [
                'name',
                'street',
                'district',
                'city',
                'state',
                'country',
              ])
                if (feature['properties'][key] case final String value) value,
            }.join(', '),
            point: _point(feature['geometry']['coordinates']),
          ),
      ];
    }
    final data =
        await _get('$searchBase/search', {
              'q': query,
              'format': 'jsonv2',
              'limit': '6',
            })
            as List;
    return [
      for (final result in data)
        (
          name: result['display_name'] as String,
          point: LatLng(
            double.parse(result['lat'] as String),
            double.parse(result['lon'] as String),
          ),
        ),
    ];
  }

  Future<RoutePlan> route(LatLng from, LatLng to) async {
    final data = await _get(
      '$routeBase/route/v1/driving/${from.longitude},${from.latitude};${to.longitude},${to.latitude}',
      {'steps': 'true', 'geometries': 'geojson', 'overview': 'full'},
    );
    if (data['code'] != 'Ok') {
      throw const FormatException('No driving route available.');
    }
    final route = (data['routes'] as List).first;
    final steps = <Step>[];
    for (final leg in route['legs'] as List) {
      for (final step in leg['steps'] as List) {
        final turn = step['maneuver'];
        if (turn['type'] == 'depart') continue;
        final maneuver = mapManeuver(
          turn['type'] as String,
          turn['modifier'] as String?,
        );
        final road = step['name'] as String;
        final label = switch (maneuver) {
          'turn_left' => 'Turn left',
          'turn_right' => 'Turn right',
          'slight_left' => 'Bear left',
          'slight_right' => 'Bear right',
          'u_turn' => 'Make a U-turn',
          'roundabout' => 'Enter the roundabout',
          'arrive' => 'Arrive at your destination',
          _ => 'Continue',
        };
        final exit = turn['exit'];
        steps.add((
          point: _point(turn['location']),
          maneuver: maneuver,
          instruction: maneuver == 'arrive'
              ? label
              : '$label${exit is int ? ', take exit $exit' : ''}${road.isEmpty ? '' : ' onto $road'}',
          meters: (step['distance'] as num).toDouble(),
          seconds: (step['duration'] as num).toDouble(),
        ));
      }
    }
    if (steps.isEmpty) {
      throw const FormatException('Route has no maneuver data.');
    }
    return (
      line: [
        for (final point in route['geometry']['coordinates'] as List)
          _point(point),
      ],
      steps: steps,
      meters: (route['distance'] as num).toDouble(),
      seconds: (route['duration'] as num).toDouble(),
    );
  }

  LatLng _point(dynamic xy) =>
      LatLng((xy[1] as num).toDouble(), (xy[0] as num).toDouble());
}

String mapManeuver(String type, String? modifier) {
  if (type == 'arrive') return 'arrive';
  if (type.contains('roundabout') || type.contains('rotary')) {
    return 'roundabout';
  }
  return switch (modifier) {
    'left' || 'sharp left' => 'turn_left',
    'right' || 'sharp right' => 'turn_right',
    'slight left' => 'slight_left',
    'slight right' => 'slight_right',
    'uturn' => 'u_turn',
    'straight' => 'continue_straight',
    _ => 'unknown',
  };
}
