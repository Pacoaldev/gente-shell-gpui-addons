# Builds Gentle Shell Desktop with the Sparks and Lightning typing effects.
# Usage: .\install.ps1   (needs git and Rust: https://rustup.rs)
$ErrorActionPreference = 'Stop'

$Upstream    = if ($env:GSG_UPSTREAM) { $env:GSG_UPSTREAM } else { 'https://github.com/Gentleman-Programming/gentle-shell-gpui.git' }
$BaseCommit  = 'affab9f614cb2b8964b98954574345c5d99adeee'
$Work        = if ($env:GSG_ADDON_DIR) { $env:GSG_ADDON_DIR } else { Join-Path $env:LOCALAPPDATA 'gentle-shell-gpui-addons' }
$Patch       = Join-Path $PSScriptRoot 'patches\composer-effects.patch'

if (-not (Get-Command git -ErrorAction SilentlyContinue))   { throw 'git is required' }
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) { throw 'cargo is required (https://rustup.rs)' }
if (-not (Test-Path $Patch))                                { throw "missing $Patch" }

if (-not (Test-Path (Join-Path $Work '.git'))) {
    Write-Host "Cloning Gentle Shell Desktop into $Work"
    git clone --quiet $Upstream $Work
    if ($LASTEXITCODE -ne 0) { throw 'git clone failed' }
}

Set-Location $Work
git fetch --quiet origin main
git checkout --quiet --force -B addon FETCH_HEAD
if ($LASTEXITCODE -ne 0) { throw 'git checkout failed' }

git apply -3 $Patch 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Upstream main moved and the patch conflicts; using the pinned base $BaseCommit."
    git checkout --quiet --force -B addon $BaseCommit
    if ($LASTEXITCODE -ne 0) { throw 'git checkout of the pinned base failed' }
    git apply -3 $Patch
    if ($LASTEXITCODE -ne 0) { throw 'the patch did not apply' }
} else {
    Write-Host "Effects applied on upstream main ($(git rev-parse --short HEAD))."
}

Write-Host 'Building (a few minutes the first time)...'
cargo build --release -p gentle-shell-gpui
if ($LASTEXITCODE -ne 0) { throw 'cargo build failed' }

$Bin = Join-Path $Work 'target\release\gentle-shell-gpui.exe'
if (-not (Test-Path $Bin)) { throw "build finished without $Bin" }

Write-Host ''
Write-Host "Done: $Bin"
Write-Host 'Start it, then choose Configuration > Appearance > Typing effect:'
Write-Host '  Sparks     orange embers with a star flare'
Write-Host '  Lightning  blue zigzag bolts'
Write-Host ''
Write-Host 'Do not install app updates from Configuration > App: an official update'
Write-Host 'replaces this binary and removes the effects. After updating upstream,'
Write-Host 'run this script again.'
