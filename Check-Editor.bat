@echo off
cd /d "%~dp0"
".venv312\Scripts\python.exe" tools\check-editor.py
timeout /t 20
