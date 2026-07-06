@echo off

echo ========================================
echo   LangChain RAG Knowledge Base System
echo ========================================
echo.
echo Killing old Python processes...
taskkill /F /IM python.exe >nul 2>&1
echo Done.
echo.
echo Starting Backend  on http://127.0.0.1:8000 ...
echo Starting Frontend on http://localhost:5173 ...
echo.
echo   Login: admin / 123456
echo ========================================

REM Start Backend
start "Backend-8000" /D "%~dp0backend" cmd /k "python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload"

REM Wait a moment
timeout /t 4 /nobreak >nul

REM Start Frontend
start "Frontend-5173" /D "%~dp0frontend" cmd /k "npm run dev"

REM Wait for frontend to be ready
timeout /t 4 /nobreak >nul

REM Open browser
echo.
echo Opening browser...
start http://localhost:5173/#/login

echo.
echo All services started! Browser should open shortly.
echo.
echo If the page doesn't load, wait a few more seconds and refresh.
echo.
pause
