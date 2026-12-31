@echo off
cd /d "%~dp0"
set "STORYLINE_RENDER_SAMPLES=16"
set "STORYLINE_RHUBARB="
for /r "worker-tools" %%f in (rhubarb.exe) do if exist "%%f" set "STORYLINE_RHUBARB=%%f"
".venv312\Scripts\python.exe" tools\render_worker.py
pause
