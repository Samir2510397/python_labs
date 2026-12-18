@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "GAME_PORT=8080"
set "CAMP_PORT=3000"
set "GAME_URL=http://127.0.0.1:%CAMP_PORT%"
call start_swagger.cmd --api-only || exit /b 1
call :ready && goto open

set "NODE_EXE=node.exe"
where.exe node.exe >nul 2>nul || set "NODE_EXE=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
"%NODE_EXE%" --version >nul 2>nul
if errorlevel 1 (
    echo Node.js 18 or newer is required. Install it from https://nodejs.org/
    pause
    exit /b 1
)
start "Lab 6 - Game - Ctrl+C to stop" "%NODE_EXE%" "camp-client\start.mjs"
for /L %%i in (1,1,15) do (
    timeout /t 1 /nobreak >nul
    call :ready && goto open
)
echo Game did not start. Check the game window and port %CAMP_PORT%.
pause
exit /b 1

:ready
curl.exe --noproxy "*" -fs --max-time 2 "%GAME_URL%/" | findstr.exe /L /C:"camp-scene" >nul || exit /b 1
curl.exe --noproxy "*" -fs --max-time 2 "%GAME_URL%/api/v1/hero-classes" | findstr.exe /L /C:"starterKit" >nul
exit /b %errorlevel%

:open
start "" "%GAME_URL%/"
