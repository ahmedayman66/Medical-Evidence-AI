@echo off
title Medical Evidence AI - Control Center
setlocal enabledelayedexpansion

:MENU
cls
echo ==============================================================================
echo                 MEDICAL EVIDENCE AI - CLINICAL SAAS PLATFORM
echo ==============================================================================
echo.
echo   [1] Start Full Stack (FastAPI Backend + Next.js Frontend)
echo   [2] Start FastAPI Backend Only  (http://127.0.0.1:8000)
echo   [3] Start Next.js Frontend Only (http://localhost:3000)
echo   [4] Run Automated Test Suite    (pytest ai/tests)
echo   [5] Run Data Integrity Check    (ai/scripts/validate.py)
echo   [6] Exit
echo.
echo ==============================================================================
set /p choice="Select an option [1-6]: "

if "%choice%"=="1" goto FULL_STACK
if "%choice%"=="2" goto BACKEND_ONLY
if "%choice%"=="3" goto FRONTEND_ONLY
if "%choice%"=="4" goto RUN_TESTS
if "%choice%"=="5" goto RUN_VALIDATE
if "%choice%"=="6" goto EXIT

echo.
echo Invalid selection. Please choose 1 to 6.
timeout /t 2 >nul
goto MENU

:FULL_STACK
cls
echo ==============================================================================
echo   Launching Full Stack Platform...
echo ==============================================================================
echo [1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "Medical Evidence Backend (:8000)" cmd /k "python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir backend --reload-dir ai"

echo [2/2] Starting Next.js Frontend on http://localhost:3000 ...
start "Medical Evidence Frontend (:3000)" cmd /k "cd frontend && npm run dev"

echo.
echo ==============================================================================
echo [SUCCESS] Both servers are running in separate windows!
echo - Frontend UI:      http://localhost:3000
echo - Swagger API Docs: http://127.0.0.1:8000/docs
echo ==============================================================================
echo.
pause
goto MENU

:BACKEND_ONLY
cls
echo Starting FastAPI Backend Server on http://127.0.0.1:8000 ...
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
pause
goto MENU

:FRONTEND_ONLY
cls
echo Starting Next.js Frontend Server on http://localhost:3000 ...
cd frontend
npm run dev
pause
goto MENU

:RUN_TESTS
cls
echo Running Full Pytest Test Suite (ai/tests)...
pytest ai/tests
echo.
pause
goto MENU

:RUN_VALIDATE
cls
echo Running Production Data & Artifacts Validation...
python ai/scripts/validate.py
echo.
pause
goto MENU

:EXIT
cls
echo Goodbye!
exit /b 0
