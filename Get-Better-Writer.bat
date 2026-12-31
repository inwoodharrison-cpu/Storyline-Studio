@echo off
cd /d "%~dp0"
set "PATH=%PATH%;%LOCALAPPDATA%\Programs\Ollama"
set "LOG=data\worker\writer-model.log"
echo Before > "%LOG%"
ollama list >> "%LOG%" 2>&1
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv >> "%LOG%" 2>&1
powershell -NoProfile -Command "'Free GB on this drive: ' + [math]::Round((Get-Item .).PSDrive.Free/1GB)" >> "%LOG%" 2>&1
echo Downloading the better writer, about 9 GB...
ollama pull qwen3:14b
if errorlevel 1 (echo FAILED >> "%LOG%") else (echo READY >> "%LOG%")
ollama list >> "%LOG%" 2>&1
pause
