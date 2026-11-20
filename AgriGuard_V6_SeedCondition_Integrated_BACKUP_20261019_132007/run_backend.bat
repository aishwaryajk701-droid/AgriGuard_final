@echo off
title AgriGuard Backend Server (FastAPI)
echo ===================================================
echo Starting AgriGuard Backend on http://127.0.0.1:8000
echo ===================================================
cd /d "%~dp0backend"
if exist ".\venv\Scripts\activate.bat" (
    call ".\venv\Scripts\activate.bat"
)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pause
