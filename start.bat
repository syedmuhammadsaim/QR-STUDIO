@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Python was not found. Install Python 3.14+ and try again.
        pause
        exit /b 1
    )
)

if not exist ".env" (
    copy .env.example .env >nul
    echo Created .env from .env.example. Review it before deploying.
)

echo Installing or updating dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
)

echo.
echo Starting QR-STUDIO on http://127.0.0.1:5000
echo Press Ctrl+C to stop the server.
echo.
".venv\Scripts\python.exe" run.py

pause
