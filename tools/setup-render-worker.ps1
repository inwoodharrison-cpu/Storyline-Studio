# One-time setup so this PC renders the videos queued on your Storyline site.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

function Find-Exe($name, $places) {
  $cmd = Get-Command $name -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }
  foreach ($p in $places) {
    $hit = Get-ChildItem -Path $p -Filter $name -Recurse -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
    if ($hit) { return $hit.FullName }
  }
  return $null
}

function Test-Py312 {
  $ErrorActionPreference = 'Continue'
  try { & py -3.12 -c "pass" 2>$null | Out-Null; return $LASTEXITCODE -eq 0 } catch { return $false }
}

Write-Host "1/5 Blender"
$blenderPlaces = @("$env:ProgramFiles\Blender Foundation", "${env:ProgramFiles(x86)}\Steam\steamapps\common\Blender")
$blender = Find-Exe 'blender.exe' $blenderPlaces
if (-not $blender) {
  Write-Host "Installing Blender (free). Say Yes if Windows asks."
  winget install --id BlenderFoundation.Blender -e --accept-source-agreements --accept-package-agreements
  $blender = Find-Exe 'blender.exe' $blenderPlaces
}
if (-not $blender) { throw "Blender did not install. Install it from blender.org, then run this again." }

Write-Host "2/5 FFmpeg"
$places = @("$env:LOCALAPPDATA\Microsoft\WinGet\Packages")
$ffmpeg = Find-Exe 'ffmpeg.exe' $places
if (-not $ffmpeg) {
  winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
  $ffmpeg = Find-Exe 'ffmpeg.exe' $places
}
if (-not $ffmpeg) { throw "FFmpeg did not install." }

Write-Host "3/5 Python packages"
# The voice does not work on Python 3.14 or newer, so the worker gets its own 3.12.
$python = "$root\.venv312\Scripts\python.exe"
if (-not (Test-Path $python)) {
  if (-not (Test-Py312)) { winget install --id Python.Python.3.12 -e --scope user --accept-source-agreements --accept-package-agreements }
  if (Test-Py312) { py -3.12 -m venv "$root\.venv312" }
  else {
    $base312 = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
    if (-not (Test-Path $base312)) { throw "Python 3.12 did not install. Get it from python.org, then run this again." }
    & $base312 -m venv "$root\.venv312"
  }
}
& $python -m pip install --quiet -r "$root\requirements.txt" kokoro-onnx==0.6.0
if ($LASTEXITCODE -ne 0) { throw "Python packages did not install." }

Write-Host "4/5 Voice and lip-sync (about 440 MB from GitHub)"
New-Item -ItemType Directory -Force "$root\.kokoro-models", "$root\worker-tools" | Out-Null
$base = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0'
foreach ($f in 'kokoro-v1.0.onnx', 'voices-v1.0.bin') {
  if (-not (Test-Path "$root\.kokoro-models\$f")) {
    Invoke-WebRequest "$base/$f" -OutFile "$root\.kokoro-models\$f.part"
    Move-Item "$root\.kokoro-models\$f.part" "$root\.kokoro-models\$f"
  }
}
$rhubarb = Find-Exe 'rhubarb.exe' @("$root\worker-tools")
if (-not $rhubarb) {
  Invoke-WebRequest 'https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Windows.zip' -OutFile "$root\worker-tools\rhubarb.zip"
  Expand-Archive "$root\worker-tools\rhubarb.zip" "$root\worker-tools" -Force
}

Write-Host "5/5 Sign in"
New-Item -ItemType Directory -Force "$root\assets\polyhaven" | Out-Null
# Free CC0 lighting from polyhaven.com
foreach ($hdri in @(@('indoor','studio_small_09'), @('outdoor','kloofendal_48d_partly_cloudy_puresky'))) {
  $target = "$root\assets\polyhaven\$($hdri[0]).hdr"
  if (-not (Test-Path $target)) { Invoke-WebRequest "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/$($hdri[1])_1k.hdr" -OutFile $target }
}
New-Item -ItemType Directory -Force "$root\assets\polyhaven\tex" | Out-Null
foreach ($set in @(@('floor','concrete_floor_worn_001'), @('brick','red_brick_03'), @('plate','metal_plate'), @('wood','wood_table_001'))) {
  foreach ($map in @('diff','rough','nor_gl')) {
    $target = "$root\assets\polyhaven\tex\$($set[0])_$map.jpg"
    if (-not (Test-Path $target)) { Invoke-WebRequest "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/$($set[1])/$($set[1])_$($map)_1k.jpg" -OutFile $target }
  }
}
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { Write-Host "Ollama was not found. Videos still render; Jarvis free-form changes need Ollama from ollama.com" }
elseif (-not ((ollama list) -match '\d+(\.\d+)?\s*[GM]B')) { Write-Host "Ollama has no local model. Run:  ollama pull llama3.1:8b" }
$secure = Read-Host "Paste your site password (Railway, Variables, STUDIO_PASSWORD)" -AsSecureString
$password = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
$config = @{ url = 'https://storyline-studio-production.up.railway.app'; password = $password; path = @((Split-Path $blender), (Split-Path $ffmpeg)) }
[IO.File]::WriteAllText("$root\worker-config.json", ($config | ConvertTo-Json))

# Start the worker every time you sign in to Windows.
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Startup'))\Storyline Render Worker.lnk")
$shortcut.TargetPath = "$root\Start-Render-Worker.bat"
$shortcut.WorkingDirectory = $root
$shortcut.WindowStyle = 7
$shortcut.Save()
Start-Process "$root\Start-Render-Worker.bat" -WorkingDirectory $root
Start-Process "https://storyline-studio-production.up.railway.app/game"
Write-Host "Done. The worker is running in its own window and the site is open. Sign in with the name studio."
