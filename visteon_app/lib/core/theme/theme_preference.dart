import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

final themePreferenceProvider = NotifierProvider<ThemePreference, ThemeMode>(
  ThemePreference.new,
);

class ThemePreference extends Notifier<ThemeMode> {
  static const _key = 'app_theme';
  int _revision = 0;

  @override
  ThemeMode build() {
    final revision = ++_revision;
    ref.onDispose(() => _revision++);
    unawaited(_restore(revision));
    return ThemeMode.system;
  }

  Future<void> _restore(int revision) async {
    try {
      final preferences = await SharedPreferences.getInstance();
      final saved = preferences.getString(_key);
      if (revision == _revision) {
        state = ThemeMode.values.asNameMap()[saved] ?? ThemeMode.system;
      }
    } on PlatformException {
      // The device theme is the fallback if preferences are inaccessible.
    } on MissingPluginException {
      // Widget tests can run without a platform preferences store.
    }
  }

  Future<void> select(ThemeMode mode) async {
    _revision++;
    state = mode;
    final preferences = await SharedPreferences.getInstance();
    if (!await preferences.setString(_key, mode.name)) {
      throw StateError('App appearance could not be saved');
    }
  }
}

class ThemeMenu extends ConsumerWidget {
  const ThemeMenu({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final mode = ref.watch(themePreferenceProvider);
    return PopupMenuButton<ThemeMode>(
      tooltip: 'App appearance',
      icon: Icon(switch (mode) {
        ThemeMode.light => Icons.light_mode_outlined,
        ThemeMode.dark => Icons.dark_mode_outlined,
        ThemeMode.system => Icons.contrast,
      }),
      onSelected: (value) async {
        try {
          await ref.read(themePreferenceProvider.notifier).select(value);
        } catch (_) {
          if (context.mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text('Could not save app appearance')),
            );
          }
        }
      },
      itemBuilder: (_) => [
        CheckedPopupMenuItem(
          value: ThemeMode.light,
          checked: mode == ThemeMode.light,
          child: const Text('Light mode'),
        ),
        CheckedPopupMenuItem(
          value: ThemeMode.dark,
          checked: mode == ThemeMode.dark,
          child: const Text('Dark mode'),
        ),
        CheckedPopupMenuItem(
          value: ThemeMode.system,
          checked: mode == ThemeMode.system,
          child: const Text('Device theme'),
        ),
      ],
    );
  }
}
