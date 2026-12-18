@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "DOCS=http://localhost:8080/docs"
call :ready && goto open

if not exist ".venv\Scripts\python.exe" (
    echo Python environment missing. Follow the setup steps in LAB6.md.
    pause
    exit /b 1
)
start "Lab 6 - API - Ctrl+C to stop" ".venv\Scripts\python.exe" -m uvicorn labs.lab6.app:app --host localhost --port 8080
for /L %%i in (1,1,15) do (
    timeout /t 1 /nobreak >nul
    call :ready && goto open
)
echo Swagger UI did not start. Check the API window and port 8080.
pause
exit /b 1

:ready
curl.exe --noproxy "*" -fs --max-time 2 http://localhost:8080/openapi | findstr.exe /L /C:"/api/v1/hero-classes" >nul
exit /b %errorlevel%

:open
if /i "%~1"=="--api-only" exit /b 0
start "" "%DOCS%"
