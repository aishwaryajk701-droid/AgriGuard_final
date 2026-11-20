@echo off
title AgriGuard Frontend Server (Vite React)
echo ====================================================
echo Starting AgriGuard Frontend on http://localhost:5173
echo ====================================================
set "PATH=C:\Program Files\nodejs;%PATH%"
cd /d "%~dp0frontend"
if not exist "node_modules\" (
    echo Node dependencies not found. Running npm install...
    call npm install
)
call .\node_modules\.bin\vite.cmd --host 127.0.0.1 --port 5173
pause
