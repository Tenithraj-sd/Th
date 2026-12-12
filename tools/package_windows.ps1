# Run after "flutter build windows --release". Adds the app-local runtime files, makes the portable zip and the Setup.exe.
param([string]$NodeVersion = '20.18.1', [switch]$NoInstaller)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$rel = Join-Path $root 'build\windows\x64\runner\Release'
if (-not (Test-Path (Join-Path $rel 'OfflinePlayer.exe'))) { throw "OfflinePlayer.exe not found in $rel - run 'flutter build windows --release' first." }
$dist = Join-Path $root 'dist'
New-Item -ItemType Directory $dist -Force | Out-Null

# 1) Visual C++ runtime next to the exe (so a clean Windows 11 needs nothing installed)
foreach ($n in 'msvcp140.dll','msvcp140_1.dll','msvcp140_2.dll','vcruntime140.dll','vcruntime140_1.dll','concrt140.dll') {
  $src = Join-Path $env:SystemRoot "System32\$n"
  if (Test-Path $src) { Copy-Item $src $rel -Force }
}

# 2) portable Node.js for the magnet / torrent engine
$nodeDir = Join-Path $rel 'node'
if (-not (Test-Path (Join-Path $nodeDir 'node.exe'))) {
  Write-Host "Downloading Node.js $NodeVersion ..."
  $zip = Join-Path ([IO.Path]::GetTempPath()) "node-$NodeVersion.zip"
  $ex = Join-Path ([IO.Path]::GetTempPath()) "node-$NodeVersion"
  Invoke-WebRequest "https://nodejs.org/dist/v$NodeVersion/node-v$NodeVersion-win-x64.zip" -OutFile $zip
  if (Test-Path $ex) { Remove-Item $ex -Recurse -Force }
  Expand-Archive $zip $ex -Force
  $inner = Get-ChildItem $ex -Directory | Select-Object -First 1
  New-Item -ItemType Directory $nodeDir -Force | Out-Null
  Copy-Item (Join-Path $inner.FullName 'node.exe') $nodeDir -Force
  if (Test-Path (Join-Path $inner.FullName 'LICENSE')) { Copy-Item (Join-Path $inner.FullName 'LICENSE') (Join-Path $nodeDir 'LICENSE') -Force }
}

# 3) portable zip
$portable = Join-Path $dist 'OfflinePlayer-portable-win64.zip'
if (Test-Path $portable) { Remove-Item $portable -Force }
Compress-Archive -Path (Join-Path $rel '*') -DestinationPath $portable -CompressionLevel Optimal
Write-Host "Portable zip: $portable"

# 4) installer
if (-not $NoInstaller) {
  $ver = '1.0.0'
  $m = [regex]::Match((Get-Content (Join-Path $root 'pubspec.yaml') -Raw), 'version:\s*([0-9]+\.[0-9]+\.[0-9]+)')
  if ($m.Success) { $ver = $m.Groups[1].Value }
  $iscc = $null
  foreach ($c in @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe")) { if (Test-Path $c) { $iscc = $c; break } }
  if (-not $iscc) { $cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue; if ($cmd) { $iscc = $cmd.Source } }
  if (-not $iscc) {
    Write-Host 'Inno Setup not found - trying winget / choco ...'
    try { winget install --id JRSoftware.InnoSetup -e --silent --accept-package-agreements --accept-source-agreements | Out-Host } catch {}
    foreach ($c in @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe")) { if (Test-Path $c) { $iscc = $c; break } }
    if (-not $iscc -and (Get-Command choco -ErrorAction SilentlyContinue)) { choco install innosetup -y --no-progress | Out-Host; $c = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"; if (Test-Path $c) { $iscc = $c } }
  }
  if ($iscc) {
    & $iscc "/DAppVersion=$ver" (Join-Path $root 'installer\offline_player.iss') | Out-Host
    Write-Host "Installer: $(Join-Path $dist 'OfflinePlayer-Setup.exe')"
  } else {
    Write-Warning 'Inno Setup is not installed, so only the portable zip was made. Install it (winget install JRSoftware.InnoSetup) and run this script again for Setup.exe.'
  }
}
Write-Host 'Done. Output is in the dist folder.'
