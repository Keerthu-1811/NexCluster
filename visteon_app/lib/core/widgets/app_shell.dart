import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class AppShell extends StatelessWidget {
  const AppShell({super.key, required this.index, required this.child});
  final int index;
  final Widget child;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(child: child),
    bottomNavigationBar: SafeArea(
      minimum: const EdgeInsets.fromLTRB(12, 8, 12, 16),
      child: Center(
        heightFactor: 1,
        child: Material(
          elevation: 7,
          shadowColor: Colors.black26,
          color: Theme.of(context).colorScheme.surface,
          shape: StadiumBorder(
            side: BorderSide(color: Theme.of(context).dividerColor),
          ),
          child: Padding(
            padding: const EdgeInsets.all(5),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                tab(context, 0, Icons.home_outlined, 'Home'),
                const SizedBox(width: 4),
                tab(context, 1, Icons.near_me, 'Navigation'),
              ],
            ),
          ),
        ),
      ),
    ),
  );

  Widget tab(BuildContext context, int value, IconData icon, String text) {
    final colors = Theme.of(context).colorScheme;
    final selected = index == value;
    final foreground = selected
        ? (colors.brightness == Brightness.dark
              ? colors.primary
              : const Color(0xFF9F4300))
        : colors.onSurfaceVariant;
    return Semantics(
      selected: selected,
      button: true,
      child: InkWell(
        customBorder: const StadiumBorder(),
        onTap: () => context.go(value == 0 ? '/' : '/navigation'),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOutCubic,
          constraints: const BoxConstraints(minHeight: 44),
          padding: const EdgeInsets.symmetric(horizontal: 14),
          decoration: ShapeDecoration(
            shape: const StadiumBorder(),
            color: selected
                ? colors.primary.withValues(alpha: .15)
                : Colors.transparent,
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 18, color: foreground),
              const SizedBox(width: 7),
              Text(
                text,
                style: TextStyle(
                  color: foreground,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
