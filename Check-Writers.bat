@echo off
cd /d "%~dp0"
".venv312\Scripts\python.exe" tools\check-writers.py 5
timeout /t 10
