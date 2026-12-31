# Puts the storyteller voice on this PC. Everything stays in this folder and is free (Qwen3-TTS, Apache 2.0).
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$env = Join-Path $root '.voice-env'
$py = Join-Path $env 'Scripts\python.exe'
Write-Host '1/4 Making a separate space for it'
if (-not (Test-Path $py)) { & py -3.12 -m venv $env; if (-not (Test-Path $py)) { & python -m venv $env } }
Write-Host '2/4 Getting the graphics card tools (about 3 GB)'
& $py -m pip install --quiet --upgrade pip
& $py -m pip install --quiet torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu126
Write-Host '3/4 Getting the voice (about 5 GB)'
& $py -m pip install --quiet qwen-tts soundfile
Write-Host '4/4 Trying it out'
$test = Join-Path $root 'data\voice-test'
New-Item -ItemType Directory -Force $test | Out-Null
$spec = @{ lines = @("If you slam the front door and it starts crying, that's the neighbours up as well.", "By Sunday you'll have met eleven other parents, all pushing fridges."); out = $test; sample = (Join-Path $root 'assets\voice\storyteller.wav'); said = "If you shout at the toaster and it starts crying, that's your morning gone. Don't shout back. It'll only start screaming, and demand a cup of tea." } | ConvertTo-Json
[IO.File]::WriteAllText((Join-Path $test 'spec.json'), $spec)
& $py (Join-Path $root 'tools\storyteller.py') (Join-Path $test 'spec.json') 2>&1 | Tee-Object -FilePath (Join-Path $test 'log.txt')
if (Test-Path (Join-Path $test 'storyteller_01.wav')) { 'ok' | Out-File (Join-Path $env 'ready.txt') -Encoding ascii; Write-Host 'The storyteller voice is ready.' } else { Write-Host 'The voice is not working yet. Videos will keep using the old voice.' }
