@echo off
setlocal

:: Set working directory to project root
cd /d "%~dp0"

echo ========================================================
echo   AI-Based Programming Error Helper - Streamlit Runner
echo ========================================================
echo Project Root: %CD%

:: Check if backend is running on 8000
echo Checking if FastAPI backend is running on http://127.0.0.1:8000 ...
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/v1/health' -TimeoutSec 2 -UseBasicParsing; Write-Host '[OK] FastAPI backend is active.' } catch { Write-Host '[NOTE] FastAPI backend is not detected on port 8000.' -ForegroundColor Yellow; Write-Host 'Start backend via START_PROJECT.bat or python -m uvicorn backend.app.main:app' -ForegroundColor Yellow }"

:: Start Streamlit app
echo.
echo Launching Streamlit dashboard on http://127.0.0.1:8501 ...
start "AI Error Helper - Streamlit" cmd /k "python -m streamlit run backend/app_streamlit.py --server.port 8501"

:: Wait and open browser
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8501/"

echo.
echo ========================================================
echo Streamlit interface launched at: http://127.0.0.1:8501/
echo ========================================================
