import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'core/theme/app_theme.dart';
import 'core/theme/theme_preference.dart';
import 'features/bluetooth/presentation/connection_screen.dart';
import 'features/home/presentation/home_screen.dart';
import 'features/navigation/presentation/navigation_screen.dart';

final appRouter = GoRouter(
  routes: [
    StatefulShellRoute.indexedStack(
      builder: (context, state, shell) => shell,
      branches: [
        StatefulShellBranch(
          routes: [
            GoRoute(path: '/', builder: (context, state) => const HomeScreen()),
          ],
        ),
        StatefulShellBranch(
          routes: [
            GoRoute(
              path: '/navigation',
              builder: (context, state) => const NavigationScreen(),
            ),
          ],
        ),
      ],
    ),
    GoRoute(
      path: '/connection',
      builder: (context, state) => const ConnectionScreen(),
    ),
  ],
);

class VisteonApp extends ConsumerWidget {
  const VisteonApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) => MaterialApp.router(
    title: 'Visteon Companion',
    debugShowCheckedModeBanner: false,
    theme: AppTheme.light,
    darkTheme: AppTheme.dark,
    themeMode: ref.watch(themePreferenceProvider),
    routerConfig: appRouter,
  );
}
