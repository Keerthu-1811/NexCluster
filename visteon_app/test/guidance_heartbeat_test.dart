import 'package:flutter_test/flutter_test.dart';
import 'package:visteon_app/features/navigation/guidance_heartbeat.dart';

void main() {
  testWidgets('stationary navigation keeps publishing and stops on end', (
    tester,
  ) async {
    final heartbeat = GuidanceHeartbeat();
    var sends = 0;
    heartbeat.start(() => sends++);
    try {
      await tester.pump(const Duration(seconds: 16));
      expect(sends, 4);
      heartbeat.stop();
      await tester.pump(const Duration(seconds: 16));
      expect(sends, 4);
    } finally {
      heartbeat.stop();
    }
  });
}
