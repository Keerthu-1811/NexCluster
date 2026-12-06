import 'package:flutter/material.dart';

abstract final class AppColors {
  static const orange = Color(0xFFF58220);
  static const blue = Color(0xFF0066CC);
  static const darkBlue = Color(0xFF4D9FFF);
}

abstract final class AppTheme {
  static ThemeData get light => _theme(
    Brightness.light,
    Colors.white,
    const Color(0xFFF5F5F5),
    const Color(0xFF171717),
    const Color(0xFF737373),
    const Color(0xFFE5E5E5),
    AppColors.blue,
  );
  static ThemeData get dark => _theme(
    Brightness.dark,
    Colors.black,
    const Color(0xFF161616),
    const Color(0xFFF5F5F5),
    const Color(0xFFA3A3A3),
    const Color(0xFF292929),
    AppColors.darkBlue,
  );

  static ThemeData _theme(
    Brightness brightness,
    Color surface,
    Color container,
    Color text,
    Color muted,
    Color border,
    Color blue,
  ) {
    final scheme = ColorScheme(
      brightness: brightness,
      primary: AppColors.orange,
      onPrimary: Colors.black,
      secondary: blue,
      onSecondary: Colors.white,
      error: const Color(0xFFD92D20),
      onError: Colors.white,
      surface: surface,
      onSurface: text,
      outline: border,
      surfaceContainer: container,
      onSurfaceVariant: muted,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: surface,
      dividerColor: border,
      textTheme: ThemeData(brightness: brightness).textTheme.apply(
        bodyColor: text,
        displayColor: text,
        fontFamily: 'Roboto',
      ),
      cardTheme: CardThemeData(
        elevation: 0,
        color: container,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(48, 52),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
        ),
      ),
    );
  }
}
