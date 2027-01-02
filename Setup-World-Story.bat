@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "tools\setup-world-story.ps1"
if errorlevel 1 echo Setup stopped. Read the message above and try again.
pause
