@echo off
setlocal
cd /d "%~dp0"

set "PORT=5000"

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
echo Starting QR-STUDIO server on http://127.0.0.1:%PORT% ...
start "QR-STUDIO Server" cmd /k "cd /d "%~dp0" && set PORT=%PORT% && ".venv\Scripts\python.exe" run.py"

echo Waiting for the server to start...
ping -n 7 127.0.0.1 >nul

echo Opening QR-STUDIO in your browser...
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" "http://127.0.0.1:%PORT%"
) else if exist "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" "http://127.0.0.1:%PORT%"
) else (
    start "" "http://127.0.0.1:%PORT%"
)

echo.
echo QR-STUDIO is running in a separate window.
echo Close that window to stop the server.
pause
