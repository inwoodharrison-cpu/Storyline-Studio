@echo off
cd /d "%~dp0"
set "STORYLINE_RENDER_SAMPLES=16"
set "STORYLINE_RHUBARB="
for /r "worker-tools" %%f in (rhubarb.exe) do if exist "%%f" set "STORYLINE_RHUBARB=%%f"
:run
".venv312\Scripts\python.exe" tools\render_worker.py
if %errorlevel%==2 goto stop
echo The worker stopped. Starting it again in 20 seconds...
timeout /t 20 /nobreak >nul
goto run
:stop
pause
