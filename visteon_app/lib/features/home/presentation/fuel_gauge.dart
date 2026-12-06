import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../../core/theme/app_theme.dart';

class FuelGauge extends StatelessWidget {
  const FuelGauge({super.key, required this.value});
  final double? value;

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
    tween: Tween(end: (value ?? 0).clamp(0, 100)),
    duration: const Duration(milliseconds: 650),
    curve: Curves.easeOutCubic,
    builder: (context, animated, child) => SizedBox.square(
      dimension: 156,
      child: CustomPaint(
        painter: _GaugePainter(
          animated / 100,
          Theme.of(context).colorScheme.outline,
        ),
        child: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                value == null ? '—' : '${value!.round()}%',
                style: const TextStyle(
                  fontSize: 34,
                  fontWeight: FontWeight.w700,
                  fontFeatures: [FontFeature.tabularFigures()],
                ),
              ),
              Text(
                'Fuel level',
                style: TextStyle(
                  color: Theme.of(context).colorScheme.onSurfaceVariant,
                ),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

class _GaugePainter extends CustomPainter {
  const _GaugePainter(this.value, this.track);
  final double value;
  final Color track;
  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 12
      ..strokeCap = StrokeCap.round;
    canvas.drawArc(
      rect.deflate(8),
      math.pi * .75,
      math.pi * 1.5,
      false,
      paint..color = track.withValues(alpha: .45),
    );
    canvas.drawArc(
      rect.deflate(8),
      math.pi * .75,
      math.pi * 1.5 * value,
      false,
      paint..color = AppColors.orange,
    );
  }

  @override
  bool shouldRepaint(_GaugePainter oldDelegate) =>
      value != oldDelegate.value || track != oldDelegate.track;
}
