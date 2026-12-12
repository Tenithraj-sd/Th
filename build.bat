@echo off
setlocal
cd /d "%~dp0"
title Offline Player - build for Windows 11
echo.
echo  Offline Player (Flutter) - Windows build
echo  ----------------------------------------
where flutter >nul 2>&1
if errorlevel 1 (
  echo  Flutter SDK was not found.
  echo.
  echo  1. Install Flutter: https://docs.flutter.dev/get-started/install/windows/desktop
  echo  2. Install Visual Studio 2022 with the "Desktop development with C++" workload.
  echo  3. Open a new terminal and run this file again.
  echo.
  pause
  exit /b 1
)
echo  [1/5] Preparing the Windows runner ...
powershell -NoProfile -ExecutionPolicy Bypass -File tools\scaffold_windows.ps1
if errorlevel 1 goto :fail
echo  [2/5] Getting packages ...
call flutter pub get
if errorlevel 1 goto :fail
echo  [3/5] Building the release exe (first build takes a few minutes) ...
call flutter build windows --release
if errorlevel 1 goto :fail
echo  [4/5] Packaging (Node for magnet links, runtime DLLs, zip, Setup.exe) ...
powershell -NoProfile -ExecutionPolicy Bypass -File tools\package_windows.ps1
if errorlevel 1 goto :fail
echo  [5/5] Done.
echo.
echo  Your files are in the "dist" folder:
echo    OfflinePlayer-Setup.exe          (installer)
echo    OfflinePlayer-portable-win64.zip (no install, unzip and run OfflinePlayer.exe)
echo.
start "" "%~dp0dist"
pause
exit /b 0
:fail
echo.
echo  Build failed - read the messages above. Run "flutter doctor" to check your setup.
pause
exit /b 1
