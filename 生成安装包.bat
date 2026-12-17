@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ==========================================
echo     Jackson VPN 2.0 - Windows Installer
echo ==========================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python 3.10+ is required only for building.
  echo Install from https://www.python.org/downloads/windows/
  pause
  exit /b 1
)

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" (
  echo [ERROR] Inno Setup 6 is not installed.
  echo Install it from https://jrsoftware.org/isdl.php
  pause
  exit /b 1
)

echo [1/3] Installing PyInstaller...
py -3 -m pip install --upgrade pyinstaller
if errorlevel 1 goto failed

echo [2/3] Building JacksonVPN.exe...
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name JacksonVPN jackson_vpn.py
if errorlevel 1 goto failed

echo [3/3] Creating Windows installer...
"%ISCC%" JacksonVPN.iss
if errorlevel 1 goto failed

echo.
echo SUCCESS: Output\JacksonVPN-Setup-2.0.0.exe
echo This is the installer. Users can double-click it to install.
echo The Mihomo network core is downloaded by the app on first use.
pause
exit /b 0

:failed
echo.
echo BUILD FAILED. Please read the error above.
pause
exit /b 1
