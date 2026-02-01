@echo off
echo ========================================
echo   AffiliatePilot - Starting Backend
echo ========================================
echo.

cd /d "%~dp0"

echo Checking Python...
python --version
echo.

echo Starting FastAPI server...
echo API will run on: http://localhost:8000
echo.

python api.py

pause
