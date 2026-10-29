@echo off
title LeadPulse Launcher
cd /d "%~dp0"
echo Starting LeadPulse Backend and Frontend...
start "LeadPulse Backend" cmd /c "start_backend.bat"
start "LeadPulse Frontend" cmd /c "start_frontend.bat"
echo Both servers started!
timeout /t 3 /nobreak >nul
start http://localhost:5173
