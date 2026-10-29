@echo off
title LeadPulse Backend (FastAPI)
cd /d "%~dp0"
echo ========================================================
echo Starting LeadPulse Backend Server on http://localhost:8000
echo ========================================================
.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
pause
