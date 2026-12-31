# Free video watching for Storyline: Watch + Whisper (on this PC, no keys, no fees) + Ollama.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
$root = (Get-Location).Path
$py = Join-Path $root ".venv312\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "Run Setup-Render-Worker.bat first."; exit 1 }
function Step($what) { if ($LASTEXITCODE -ne 0) { Write-Host "$what did not finish."; exit 1 } }

Write-Host "1/3 Video downloader"
& $py -m pip install --quiet --upgrade yt-dlp; Step "yt-dlp"

Write-Host "2/3 Whisper (a large download, be patient)"
$venv = Join-Path $root ".whisperx-venv"
$vpy = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $vpy)) { & $py -m venv $venv; Step "Making the Whisper folder" }
& $vpy -m pip install --quiet torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cpu; Step "PyTorch"
& $vpy -m pip install --quiet whisperx==3.8.6; Step "WhisperX"
Set-Content (Join-Path $venv ".deps-ok") "ok"
$config = Join-Path $env:USERPROFILE ".config\watch"
New-Item -ItemType Directory -Force $config | Out-Null
$envFile = Join-Path $config ".env"
if (Test-Path $envFile) { Write-Host "Keeping your existing Watch settings." }
else {
    Set-Content $envFile @("WATCH_ENGINE=local", "WATCH_WHISPER_BACKEND=whisperx", "WATCH_WHISPERX_BIN=$venv\Scripts\whisperx.exe")
}

Write-Host "3/3 Ollama (writes the ideas and scripts, free)"
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Host "Windows will ask you to agree before installing."
    winget install --id Ollama.Ollama -e
    $env:Path += ";$env:LOCALAPPDATA\Programs\Ollama"
}
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    if (-not ((ollama list) -match '\d+(\.\d+)?\s*[GM]B')) { ollama pull llama3.1:8b }
} else { Write-Host "Ollama is not installed yet. Run this again after installing it." }
Write-Host "Done."
