@echo off
rem One-time setup on Windows: virtual environment, packages and .env.
setlocal
cd /d "%~dp0.."

if not exist api\.venv\Scripts\python.exe (
  py -3.12 -m venv api\.venv || (echo Python 3.12 is needed, from python.org & exit /b 1)
)
call api\.venv\Scripts\activate.bat
python -m pip install --quiet poetry==2.0.1 || exit /b 1
pushd api
poetry install --only main || (popd & exit /b 1)
popd

if exist .env (
  echo .env is already there, so it was left as it is.
) else (
  copy scripts\env.template .env >nul
  echo Created .env. Put your endpoint and key in it.
)
echo Ready. Start the server with scripts\start.bat
