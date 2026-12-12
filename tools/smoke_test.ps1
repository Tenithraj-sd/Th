# Launch-tests the DELIVERED files the way a user gets them: unzip the portable zip, silently install Setup.exe, and start each
# OfflinePlayer.exe in OP_SMOKETEST mode (starts, loads libmpv, plays a generated picture, exits 0). Any failure fails the build.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $env:LOCALAPPDATA 'OfflinePlayer\log.txt'

function Test-Exe([string]$exe, [string]$label) {
  Write-Host "=== Smoke test: $label ($exe)"
  if (-not (Test-Path $exe)) { throw "$label : $exe does not exist" }
  Remove-Item $log -Force -ErrorAction SilentlyContinue
  $env:OP_SMOKETEST = '1'
  $p = Start-Process -FilePath $exe -PassThru -WorkingDirectory (Split-Path $exe)
  $null = $p.Handle
  $done = $p.WaitForExit(90000)
  if (-not $done) { try { $p.Kill() } catch {} }
  $code = if ($done) { $p.ExitCode } else { -1 }
  Remove-Item Env:\OP_SMOKETEST -ErrorAction SilentlyContinue
  Write-Host '--- app log ---'
  if (Test-Path $log) { Get-Content $log | Write-Host } else { Write-Host '(no log file was written)' }
  Write-Host '---------------'
  if (-not $done) { throw "$label : app did not finish within 90 s (hung or never showed a frame)" }
  if ($code -ne 0) { throw "$label : app exited with code $code (see log above)" }
  $txt = if (Test-Path $log) { Get-Content $log -Raw } else { '' }
  if ($txt -notmatch 'first frame shown') { throw "$label : the app never drew its first frame" }
  Write-Host "OK: $label"
}

# 1) portable zip, extracted somewhere clean
$tmp = Join-Path $env:RUNNER_TEMP 'op_portable'
if (-not $env:RUNNER_TEMP) { $tmp = Join-Path ([IO.Path]::GetTempPath()) 'op_portable' }
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
Expand-Archive (Join-Path $root 'dist\OfflinePlayer-portable-win64.zip') $tmp -Force
Test-Exe (Join-Path $tmp 'OfflinePlayer.exe') 'portable zip'
foreach ($need in 'node\node.exe', 'data\flutter_assets\assets\torrent\sidecar.mjs') {
  if (-not (Test-Path (Join-Path $tmp $need))) { throw "portable zip is missing $need" }
}

# 2) the installer
$setup = Join-Path $root 'dist\OfflinePlayer-Setup.exe'
if (Test-Path $setup) {
  $inst = Join-Path ([IO.Path]::GetTempPath()) 'op_installed'
  Remove-Item $inst -Recurse -Force -ErrorAction SilentlyContinue
  $ip = Start-Process $setup -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-', "/DIR=`"$inst`"" -PassThru -Wait
  if ($ip.ExitCode -ne 0) { throw "Setup.exe failed with exit code $($ip.ExitCode)" }
  Test-Exe (Join-Path $inst 'OfflinePlayer.exe') 'installed by Setup.exe'
} else { throw 'OfflinePlayer-Setup.exe was not produced' }
Write-Host 'ALL SMOKE TESTS PASSED'
