@echo off
rem Start the server on Windows. Another port: set PORT=8002 before running.
setlocal
cd /d "%~dp0.."

if not exist api\.venv\Scripts\python.exe (echo Run scripts\setup.bat first. & exit /b 1)
if not exist .env (echo Run scripts\setup.bat first. & exit /b 1)
if not defined PORT set PORT=8001
rem The embedding model is in the repository.
set HF_HUB_OFFLINE=1
echo Open http://127.0.0.1:%PORT%/ui/   (Ctrl+C stops the server)
api\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port %PORT%
