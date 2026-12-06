import 'package:flutter/foundation.dart';

enum TransportMode {
  http,
  ble;

  static final selected = parse(
    const String.fromEnvironment(
      'TRANSPORT',
      defaultValue: kDebugMode ? 'http' : 'ble',
    ),
  );

  static TransportMode parse(String value) => switch (value) {
    'http' => http,
    'ble' => ble,
    _ => throw ArgumentError.value(value, 'TRANSPORT', 'Expected http or ble'),
  };
}
