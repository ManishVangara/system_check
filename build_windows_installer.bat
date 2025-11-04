@echo off
REM Build Windows Installer using NSIS

echo ======================================
echo Building Windows Installer
echo ======================================

REM Check if NSIS is installed
where makensis >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: NSIS is not installed or not in PATH
    echo Please download and install NSIS from: https://nsis.sourceforge.io/Download
    exit /b 1
)

REM Build executable first
echo.
echo Step 1: Building executable with PyInstaller...
python build_executable.py
if %errorlevel% neq 0 (
    echo ERROR: Failed to build executable
    exit /b 1
)

REM Build NSIS installer
echo.
echo Step 2: Creating NSIS installer...
makensis windows_installer.nsi
if %errorlevel% neq 0 (
    echo ERROR: Failed to create installer
    exit /b 1
)

echo.
echo ======================================
echo Build completed successfully!
echo ======================================
echo.
echo Installer created at: installers\SystemCheckAPI-Setup.exe
echo.
echo To install on client machines:
echo   1. Run SystemCheckAPI-Setup.exe as Administrator
echo   2. Follow the installation wizard
echo   3. Service will start automatically on port 8000
echo.
pause
