import 'dart:async';

/// Keeps active guidance alive independently of stationary GPS updates.
class GuidanceHeartbeat {
  Timer? _timer;

  void start(void Function() publish) {
    stop();
    _timer = Timer.periodic(const Duration(seconds: 4), (_) => publish());
  }

  void stop() {
    _timer?.cancel();
    _timer = null;
  }
}
