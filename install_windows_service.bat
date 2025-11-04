@echo off
REM Windows Service Installation Script for System Check API

set SERVICE_NAME=SystemCheckAPI
set SERVICE_DISPLAY_NAME=System Check API Service
set SERVICE_DESCRIPTION=Runs system security checks via REST API
set EXECUTABLE=%~dp0SystemCheckAPI.exe

if "%1"=="install" goto install
if "%1"=="uninstall" goto uninstall
if "%1"=="start" goto start
if "%1"=="stop" goto stop

echo Usage: %0 [install^|uninstall^|start^|stop]
exit /b 1

:install
echo Installing %SERVICE_DISPLAY_NAME%...
sc create %SERVICE_NAME% binPath= "%EXECUTABLE%" DisplayName= "%SERVICE_DISPLAY_NAME%" start= auto
if %errorlevel% neq 0 (
    echo Failed to create service
    exit /b 1
)
sc description %SERVICE_NAME% "%SERVICE_DESCRIPTION%"
sc start %SERVICE_NAME%
echo Service installed and started successfully
exit /b 0

:uninstall
echo Stopping %SERVICE_DISPLAY_NAME%...
sc stop %SERVICE_NAME%
timeout /t 3 /nobreak >nul
echo Removing %SERVICE_DISPLAY_NAME%...
sc delete %SERVICE_NAME%
echo Service removed successfully
exit /b 0

:start
echo Starting %SERVICE_DISPLAY_NAME%...
sc start %SERVICE_NAME%
exit /b 0

:stop
echo Stopping %SERVICE_DISPLAY_NAME%...
sc stop %SERVICE_NAME%
exit /b 0
