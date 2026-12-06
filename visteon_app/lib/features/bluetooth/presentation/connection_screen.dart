import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../shared/services/direct_backend.dart';
import '../domain/connection_state.dart';
import 'bluetooth_controller.dart';

class ConnectionScreen extends ConsumerWidget {
  const ConnectionScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(bluetoothControllerProvider);
    final direct = ref.watch(backendStateProvider).valueOrNull != null;
    final controller = ref.read(bluetoothControllerProvider.notifier);
    final busy = {
      ClusterConnectionPhase.scanning,
      ClusterConnectionPhase.connecting,
      ClusterConnectionPhase.discovering,
      ClusterConnectionPhase.reconnecting,
    }.contains(state.phase);
    return Scaffold(
      appBar: AppBar(title: const Text('Connect your cluster')),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          if (ref.watch(directBackendProvider).enabled)
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.lan_outlined),
              title: const Text('Direct backend'),
              subtitle: Text(direct ? 'Connected' : 'Waiting for backend'),
              trailing: Icon(
                direct ? Icons.check_circle_outline : Icons.link_off,
              ),
            ),
          Container(
            width: 72,
            height: 72,
            decoration: BoxDecoration(
              color: Theme.of(context).colorScheme.secondaryContainer,
              shape: BoxShape.circle,
            ),
            child: Icon(
              state.isReady
                  ? Icons.bluetooth_connected
                  : Icons.bluetooth_searching,
              color: Theme.of(context).colorScheme.secondary,
              size: 34,
            ),
          ),
          const SizedBox(height: 20),
          Text(
            state.isReady
                ? 'Cluster connected'
                : 'Find your instrument cluster',
            textAlign: TextAlign.center,
            style: Theme.of(
              context,
            ).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          Text(
            state.isReady
                ? 'The cluster is connected over Bluetooth.'
                : 'Turn on the Raspberry Pi cluster and keep your phone nearby.',
            textAlign: TextAlign.center,
            style: TextStyle(
              color: Theme.of(context).colorScheme.onSurfaceVariant,
              height: 1.45,
            ),
          ),
          if (state.message != null) ...[
            const SizedBox(height: 20),
            Material(
              color: Theme.of(context).colorScheme.errorContainer,
              borderRadius: BorderRadius.circular(14),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(
                      Icons.error_outline,
                      color: Theme.of(context).colorScheme.error,
                    ),
                    const SizedBox(width: 10),
                    Expanded(child: Text(state.message!)),
                  ],
                ),
              ),
            ),
          ],
          const SizedBox(height: 28),
          if (state.isReady) ...[
            Card(
              child: ListTile(
                contentPadding: const EdgeInsets.all(16),
                leading: const CircleAvatar(
                  child: Icon(Icons.directions_car_filled_outlined),
                ),
                title: Text(
                  state.connectedDevice?.platformName.isNotEmpty == true
                      ? state.connectedDevice!.platformName
                      : 'Visteon instrument cluster',
                ),
                subtitle: const Text('Connected and receiving telemetry'),
                trailing: const Icon(Icons.check_circle, color: Colors.green),
              ),
            ),
            const SizedBox(height: 16),
            OutlinedButton(
              onPressed: controller.disconnect,
              style: OutlinedButton.styleFrom(
                minimumSize: const Size.fromHeight(52),
              ),
              child: const Text('Disconnect'),
            ),
          ] else ...[
            FilledButton.icon(
              onPressed: busy ? null : controller.startScan,
              icon: busy
                  ? const SizedBox.square(
                      dimension: 20,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.search),
              label: Text(
                state.phase == ClusterConnectionPhase.scanning
                    ? 'Scanning…'
                    : 'Scan for devices',
              ),
            ),
            const SizedBox(height: 20),
            if (state.devices.isEmpty &&
                state.phase == ClusterConnectionPhase.scanning)
              const _EmptyScan(),
            for (final result in state.devices)
              Card(
                child: ListTile(
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 16,
                    vertical: 8,
                  ),
                  leading: const CircleAvatar(
                    child: Icon(Icons.directions_car_filled_outlined),
                  ),
                  title: Text(
                    result.device.platformName.isEmpty
                        ? 'Visteon instrument cluster'
                        : result.device.platformName,
                  ),
                  subtitle: const Text('Compatible cluster'),
                  trailing: FilledButton.tonal(
                    onPressed:
                        state.phase == ClusterConnectionPhase.connecting ||
                            state.phase == ClusterConnectionPhase.discovering ||
                            state.phase == ClusterConnectionPhase.reconnecting
                        ? null
                        : () => controller.connect(result),
                    child: const Text('Connect'),
                  ),
                ),
              ),
          ],
        ],
      ),
    );
  }
}

class _EmptyScan extends StatelessWidget {
  const _EmptyScan();
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 34),
    child: Column(
      children: [
        Icon(
          Icons.radar,
          size: 42,
          color: Theme.of(context).colorScheme.onSurfaceVariant,
        ),
        const SizedBox(height: 12),
        const Text('Looking for compatible devices…'),
        const SizedBox(height: 6),
        Text(
          'Only Visteon cluster devices will appear here.',
          style: TextStyle(
            color: Theme.of(context).colorScheme.onSurfaceVariant,
          ),
        ),
      ],
    ),
  );
}
