# Creates the Windows runner (windows\ folder) the first time, then applies the Offline Player patches (exe name, icon, title).
# Safe to run again. Needs the Flutter SDK on PATH.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Write-Utf8NoBom($path, $text) { [IO.File]::WriteAllText((Join-Path $root $path), $text, (New-Object Text.UTF8Encoding $false)) }
function Read-Text($path) { [IO.File]::ReadAllText((Join-Path $root $path)) }

if (-not (Test-Path 'windows\CMakeLists.txt')) {
  Write-Host 'Creating the Windows runner ...'
  $tmp = Join-Path ([IO.Path]::GetTempPath()) ('op_scaffold_' + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory $tmp | Out-Null
  Push-Location $tmp
  try { flutter create --platforms=windows --project-name offline_player --org com.offlineplayer . | Out-Host } finally { Pop-Location }
  if (-not (Test-Path (Join-Path $tmp 'windows\CMakeLists.txt'))) { throw 'flutter create did not produce a windows folder.' }
  Copy-Item (Join-Path $tmp 'windows') (Join-Path $root 'windows') -Recurse
  Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

Write-Host 'Applying Offline Player patches ...'
# 1) exe name  ->  OfflinePlayer.exe
$cm = Read-Text 'windows\CMakeLists.txt'
$cm = [regex]::Replace($cm, 'set\(BINARY_NAME "[^"]*"\)', 'set(BINARY_NAME "OfflinePlayer")')
Write-Utf8NoBom 'windows\CMakeLists.txt' $cm

# 2) icon
Copy-Item 'assets\icon\app_icon.ico' 'windows\runner\resources\app_icon.ico' -Force

# 3) window title and version-info strings
$mc = Read-Text 'windows\runner\main.cpp'
$mc = $mc -replace 'L"offline_player"', 'L"Offline Player"'
Write-Utf8NoBom 'windows\runner\main.cpp' $mc

$rc = Read-Text 'windows\runner\Runner.rc'
$rc = $rc -replace 'offline_player\.exe', 'OfflinePlayer.exe'
$rc = $rc -replace '"offline_player"', '"Offline Player"'
$rc = $rc -replace '"com\.offlineplayer"', '"Offline Player"'
$rc = $rc -replace 'Copyright \(C\) \d{4} com\.offlineplayer\. All rights reserved\.', 'Offline Player'
Write-Utf8NoBom 'windows\runner\Runner.rc' $rc
Write-Host 'Windows runner ready.'
