import 'package:flutter/material.dart';
import 'screens/app_shell.dart';
import 'theme.dart';

void main() => runApp(const SanMobileApp());

class SanMobileApp extends StatelessWidget {
  const SanMobileApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'SÄN atelier',
        debugShowCheckedModeBanner: false,
        theme: sanTheme,
        home: const AppShell(),
      );
}
