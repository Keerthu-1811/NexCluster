import 'dart:convert';
import 'dart:typed_data';

Map<String, Object?> guidanceBody(
  int sequence, {
  required bool active,
  required String maneuver,
  required int? meters,
  required String instruction,
  required int timestamp,
  List<List<int>>? preview,
  String? eta,
  double? remainingKm,
}) => {
  'protocol_version': 1,
  'sequence': sequence,
  'navigation_active': active,
  'maneuver': maneuver,
  'distance_to_turn_m': meters,
  'instruction': String.fromCharCodes(instruction.runes.take(160)),
  'timestamp_ms': timestamp,
  if (active && preview != null) 'route_preview_m': preview,
  if (active && eta != null) 'nav_eta': eta,
  if (active && remainingKm != null) 'nav_remaining_km': remainingKm,
};

List<List<int>> guidanceFrames(
  int sequence, {
  required bool active,
  required String maneuver,
  required int? meters,
  required String instruction,
  required int timestamp,
  List<List<int>>? preview,
  String? eta,
  double? remainingKm,
}) {
  final body = utf8.encode(
    jsonEncode(
      guidanceBody(
        sequence,
        active: active,
        maneuver: maneuver,
        meters: meters,
        instruction: preview == null && eta == null && remainingKm == null
            ? instruction
            : String.fromCharCodes(instruction.runes.take(110)),
        timestamp: timestamp,
        preview: preview,
        eta: eta,
        remainingKm: remainingKm,
      ),
    ),
  );
  final count = (body.length + 14) ~/ 15;
  return List.generate(count, (index) {
    final header = ByteData(5)
      ..setUint8(0, 1)
      ..setUint16(1, sequence, Endian.little)
      ..setUint8(3, index)
      ..setUint8(4, count);
    return [...header.buffer.asUint8List(), ...body.skip(index * 15).take(15)];
  });
}
