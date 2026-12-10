@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Алдымен Setup.cmd іске қосыңыз. & pause & exit /b 1)
echo Телефон мен компьютер бір Wi-Fi желісінде болуы керек.
echo Телефонға компьютердің Wi-Fi IPv4 мекенжайын http://КОМПЬЮТЕР_IP:8018 түрінде енгізіңіз.
echo Мысалы: http://192.168.1.12:8018
echo Телефон браузерінен /api/health бетін ашып қосылымды тексеруге болады.
echo Серверді тоқтату үшін Ctrl+C басыңыз.
".venv\Scripts\python.exe" run.py --host 0.0.0.0
if errorlevel 1 pause
