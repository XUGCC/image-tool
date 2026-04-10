@echo off
setlocal

set "ROOT=%~dp0"

if not exist "%ROOT%launch-app.vbs" (
  echo [ERROR] Missing launch-app.vbs
  pause
  exit /b 1
)

start "" wscript.exe "%ROOT%launch-app.vbs"

endlocal
