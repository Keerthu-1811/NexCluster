import 'package:flutter_blue_plus/flutter_blue_plus.dart';

enum ClusterConnectionPhase {
  disconnected,
  scanning,
  connecting,
  discovering,
  ready,
  reconnecting,
  error,
}

class ClusterConnectionState {
  const ClusterConnectionState({
    this.phase = ClusterConnectionPhase.disconnected,
    this.devices = const [],
    this.connectedDevice,
    this.message,
  });
  final ClusterConnectionPhase phase;
  final List<ScanResult> devices;
  final BluetoothDevice? connectedDevice;
  final String? message;
  bool get isReady => phase == ClusterConnectionPhase.ready;

  ClusterConnectionState copyWith({
    ClusterConnectionPhase? phase,
    List<ScanResult>? devices,
    BluetoothDevice? connectedDevice,
    String? message,
    bool clearMessage = false,
  }) => ClusterConnectionState(
    phase: phase ?? this.phase,
    devices: devices ?? this.devices,
    connectedDevice: connectedDevice ?? this.connectedDevice,
    message: clearMessage ? null : message ?? this.message,
  );
}
