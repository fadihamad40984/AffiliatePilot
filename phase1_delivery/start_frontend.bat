@echo off
echo ========================================
echo   AffiliatePilot - Starting Frontend
echo ========================================
echo.

cd /d "%~dp0\web"

echo Checking Node.js...
node --version
echo.

echo Installing dependencies (if needed)...
if not exist "node_modules" (
    echo Running npm install...
    call npm install
) else (
    echo Dependencies already installed.
)
echo.

echo Starting Next.js development server...
echo Dashboard will run on: http://localhost:3000
echo.

call npm run dev

pause
