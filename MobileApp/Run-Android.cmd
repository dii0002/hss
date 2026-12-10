@echo off
setlocal
cd /d "%~dp0"
flutter run --dart-define=SALON_API=http://10.0.2.2:8018
