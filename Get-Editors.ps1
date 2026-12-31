# Downloads the three free video editors next to Storyline. Nothing is installed or run.
$ErrorActionPreference = "Stop"
$folder = Join-Path $PSScriptRoot "editors"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Git is not installed. Get it free from https://git-scm.com/download/win then run this again."
    exit 1
}
New-Item -ItemType Directory -Force $folder | Out-Null
$env:GIT_LFS_SKIP_SMUDGE = "1"
foreach ($repo in "openfilm/openfilm", "heygen-com/hyperframes", "0xsline/OpenChatCut") {
    $name = $repo.Split("/")[1]
    $target = Join-Path $folder $name
    if (Test-Path $target) { Write-Host "$name is already there."; continue }
    Write-Host "Downloading $name..."
    git clone --depth 1 "https://github.com/$repo" $target
}
Write-Host "Done. The editors are in $folder. Your finished videos are in 'Finished videos'."
