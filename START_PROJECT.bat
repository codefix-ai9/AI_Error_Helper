@echo off
setlocal

:: Ensure the script runs with the project root as working directory
cd /d "%~dp0"

echo ===================================================
echo           AI Error Helper - Starting Services
echo ===================================================
echo Project Root: %CD%

:: Validate project root working directory
if not exist "backend\app\main.py" (
    echo [ERROR] backend\app\main.py not found.
    echo Please ensure this batch script is located in the project root directory.
    pause
    exit /b 1
)

if not exist "frontend\package.json" (
    echo [ERROR] frontend\package.json not found.
    echo Please ensure this batch script is located in the project root directory.
    pause
    exit /b 1
)

:: 1. Start FastAPI backend in a separate persistent window
echo.
echo [1/3] Starting FastAPI backend on http://127.0.0.1:8000 ...
start "AI Error Helper - Backend" cmd /k "python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000"

:: 2. Start React/Vite frontend in a separate persistent window
echo.
echo [2/3] Starting React/Vite frontend on http://127.0.0.1:5173 ...
start "AI Error Helper - Frontend" cmd /k "npm.cmd --prefix frontend run dev -- --host 127.0.0.1"

:: 3. Startup delay before opening dashboard
echo.
echo [3/3] Waiting for servers to initialize...
timeout /t 3 /nobreak >nul

:: Open dashboard in default browser
echo Opening dashboard in default browser...
start "" "http://127.0.0.1:5173/"

echo.
echo ===================================================
echo Services successfully launched:
echo   - Backend:  http://127.0.0.1:8000/docs
echo   - Frontend: http://127.0.0.1:5173/
echo ===================================================
