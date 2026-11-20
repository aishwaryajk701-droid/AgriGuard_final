@echo off
title AgriGuard Launcher
echo ====================================================
echo Starting AgriGuard Full-Stack Platform...
echo ====================================================

start "AgriGuard Backend (Port 8000)" "%~dp0run_backend.bat"
timeout /t 3 /nobreak >nul
start "AgriGuard Live Map (Port 8501)" "%~dp0run_streamlit.bat"
timeout /t 2 /nobreak >nul
start "AgriGuard Frontend (Port 5173)" "%~dp0run_frontend.bat"

echo.
echo Servers have been launched in separate windows!
echo - Web App:   http://localhost:5173
echo - Backend:   http://127.0.0.1:8000
echo - Swagger:   http://127.0.0.1:8000/docs
echo.
pause
