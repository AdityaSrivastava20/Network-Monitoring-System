@echo off
title NetPulse Network Monitor Launcher
echo Starting NetPulse Backend on http://localhost:8005 ...
start "NetPulse Backend (Port 8005)" cmd /k "cd /d "%~dp0backend" && .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8005"

echo Starting NetPulse Frontend on http://localhost:5175 ...
start "NetPulse Frontend (Port 5175)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo Waiting for servers to initialize...
timeout /t 4 /nobreak >nul
start http://localhost:5175
