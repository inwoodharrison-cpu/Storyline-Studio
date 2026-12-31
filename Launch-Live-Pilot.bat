@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul || (echo Install Python 3.12 first. & pause & exit /b 1)
if not exist .venv\Scripts\python.exe (
  python -m venv .venv
  if errorlevel 1 exit /b 1
)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (pause & exit /b 1)
.venv\Scripts\python.exe launch_live.py
pause
