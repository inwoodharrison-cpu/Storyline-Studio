# Preserve the existing worker virtual environment, render tools and sign-in.
# Free software only. Do not read, replace or display worker-config.json.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$python = Join-Path $root ".venv312\Scripts\python.exe"
if (!(Test-Path $python)) { throw "Existing Python 3.12 worker environment missing. Run the normal Storyline worker setup first." }
if (!(Get-Command node -ErrorAction SilentlyContinue)) { throw "Install free Node.js LTS from https://nodejs.org, reopen this window and run Setup-World-Story again." }
if (!(Get-Command npm.cmd -ErrorAction SilentlyContinue)) { throw "npm.cmd was not found. Repair Node.js LTS." }
& $python -m pip install --disable-pip-version-check "numpy>=1.26,<3" "scipy>=1.11,<2" "edge-tts>=6.1,<8"
if ($LASTEXITCODE) { throw "Free Python renderer dependencies did not install." }
Push-Location (Join-Path $root "video-maker")
try {
    & npm.cmd ci --ignore-scripts --no-audit --no-fund
    if ($LASTEXITCODE) { throw "Locked browser renderer dependencies did not install." }
    & npx.cmd playwright install chromium
    if ($LASTEXITCODE) { throw "Chromium did not install. No video job was started." }
} finally { Pop-Location }
Write-Host "World Story renderer setup is complete. No sign-in or posting settings changed."
Write-Host "Restart Start-Render-Worker.bat and enable World Story in Make > World Story."
