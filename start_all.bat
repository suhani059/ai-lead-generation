@echo off
title LeadPulse Launcher
cd /d "%~dp0"
echo Starting LeadPulse Backend and Frontend...
start "LeadPulse Backend" cmd /k "%~dp0start_backend.bat"
start "LeadPulse Frontend" cmd /k "%~dp0start_frontend.bat"
echo Both servers started!
ping -n 3 127.0.0.1 >nul
start http://localhost:5173
