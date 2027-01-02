# Preserve the existing worker virtual environment, render tools and sign-in.
# Free software only. Do not read, replace or display worker-config.json.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$python = Join-Path $root ".venv312\Scripts\python.exe"
if (!(Test-Path $python)) { throw "Existing Python 3.12 worker environment missing. Run the normal Storyline worker setup first." }
& $python -m pip install --disable-pip-version-check "numpy>=1.26,<3" "scipy>=1.11,<2" "edge-tts>=6.1,<8"
if ($LASTEXITCODE) { throw "Free Python renderer dependencies did not install." }
$systemNode = (Get-Command node -ErrorAction SilentlyContinue) -and (Get-Command npm.cmd -ErrorAction SilentlyContinue)
if (!$systemNode) {
    # Free packaged Node.js, kept inside the worker environment. No installer or admin rights.
    & $python -m pip install --disable-pip-version-check "nodejs-wheel-binaries==24.19.0"
    if ($LASTEXITCODE) { throw "The packaged Node.js did not install." }
    $nodeHome = Join-Path $root ".venv312\Lib\site-packages\nodejs_wheel"
    $node = Join-Path $nodeHome "node.exe"
    $npmCli = Join-Path $nodeHome "lib\node_modules\npm\bin\npm-cli.js"
    if (!(Test-Path $node) -or !(Test-Path $npmCli)) { throw "The packaged Node.js is incomplete." }
    $env:Path = "$env:Path;$nodeHome"
}
Push-Location (Join-Path $root "video-maker")
try {
    if ($systemNode) { & npm.cmd ci --ignore-scripts --no-audit --no-fund }
    else { & $node $npmCli ci --ignore-scripts --no-audit --no-fund }
    if ($LASTEXITCODE) { throw "Locked browser renderer dependencies did not install." }
    & node node_modules\playwright\cli.js install chromium
    if ($LASTEXITCODE) { throw "Chromium did not install. No video job was started." }
} finally { Pop-Location }
Write-Host "World Story renderer setup is complete. No sign-in or posting settings changed."
Write-Host "Restart Start-Render-Worker.bat and enable World Story in Make > World Story."
