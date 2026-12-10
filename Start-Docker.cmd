@echo off
setlocal
cd /d "%~dp0"
if not exist ".env" (echo Copy .env.example to .env and set SALON_ADMIN_PASSWORD. & pause & exit /b 1)
docker compose up --build -d --wait
if errorlevel 1 (pause & exit /b 1)
start "" http://127.0.0.1:8018
