@echo off
setlocal

set "ROOT=%~dp0"

if not exist "%ROOT%backend\.venv\Scripts\python.exe" (
  echo [ERROR] Missing backend virtual environment: backend\.venv
  echo Run the backend setup first.
  pause
  exit /b 1
)

if not exist "%ROOT%frontend\node_modules" (
  echo [ERROR] Missing frontend dependencies: frontend\node_modules
  echo Run npm install --legacy-peer-deps in the frontend folder first.
  pause
  exit /b 1
)

start "Image Tool Backend" cmd /k "cd /d ""%ROOT%"" && backend\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8010 --app-dir backend"
start "Image Tool Frontend" cmd /k "cd /d ""%ROOT%frontend"" && npm run dev"

timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:5173

echo Started backend on http://127.0.0.1:8010
echo Started frontend on http://127.0.0.1:5173

endlocal
