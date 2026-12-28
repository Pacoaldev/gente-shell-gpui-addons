# Builds Gentle Shell Desktop with the Sparks and Lightning typing effects.
# Usage: .\install.ps1   (needs git and Rust: https://rustup.rs)
$ErrorActionPreference = 'Stop'

$Upstream    = if ($env:GSG_UPSTREAM) { $env:GSG_UPSTREAM } else { 'https://github.com/Gentleman-Programming/gentle-shell-gpui.git' }
$BaseCommit  = '80c96b44ad31f3c68f21fc79307b6d3a9291be9a'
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
# The shipping profile: LTO and one codegen unit, as in the official release.
# A plain `--release` build renders theme scenes choppy, and the app needs
# gentle-shell-server beside it to run its agents.
cargo --config packaging/windows/cargo-config.toml build --profile dist --locked `
    -p gentle-shell-gpui -p gentle-shell-server
if ($LASTEXITCODE -ne 0) { throw 'cargo build failed' }

$Bin = Join-Path $Work 'target\dist\gentle-shell-gpui.exe'
$Server = Join-Path $Work 'target\dist\gentle-shell-server.exe'
if (-not (Test-Path $Bin))    { throw "build finished without $Bin" }
if (-not (Test-Path $Server)) { throw "build finished without $Server" }

Write-Host ''
Write-Host "Done: $Bin"
Write-Host 'Start it, then choose Configuration > Appearance > Typing effect:'
Write-Host '  Sparks     orange embers with a star flare'
Write-Host '  Lightning  blue zigzag bolts'
Write-Host ''
Write-Host 'Do not install app updates from Configuration > App: an official update'
Write-Host 'replaces this binary and removes the effects. After updating upstream,'
Write-Host 'run this script again.'
