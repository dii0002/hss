import 'package:flutter/material.dart';

const ink = Color(0xFF171512);
const panel = Color(0xFF211E19);
const line = Color(0xFF39342C);
const sand = Color(0xFFD7C3A1);
const muted = Color(0xFFA9A195);

final sanTheme = ThemeData(
  brightness: Brightness.dark,
  scaffoldBackgroundColor: ink,
  colorScheme: const ColorScheme.dark(
      primary: sand, surface: panel, secondary: Color(0xFF9A8060)),
  appBarTheme: const AppBarTheme(
      backgroundColor: ink, foregroundColor: Colors.white, elevation: 0),
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: panel,
    border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: line)),
    enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: line)),
  ),
  navigationBarTheme: NavigationBarThemeData(
    backgroundColor: panel,
    indicatorColor: sand.withValues(alpha: .18),
    labelTextStyle: WidgetStateProperty.all(const TextStyle(fontSize: 11)),
  ),
  useMaterial3: true,
);
