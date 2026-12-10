@echo off
setlocal
cd /d "%~dp0"
where flutter >nul 2>&1
if errorlevel 1 (echo Flutter SDK not found. Install Flutter first. & pause & exit /b 1)
if not exist "android\gradlew" flutter create --platforms=android --project-name san_mobile .
if errorlevel 1 exit /b 1
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\Enable-DebugHttp.ps1"
if errorlevel 1 exit /b 1
flutter pub get
if errorlevel 1 exit /b 1
echo Ready. Run: flutter run --dart-define=SALON_API=http://10.0.2.2:8018
pause

