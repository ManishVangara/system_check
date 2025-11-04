; System Check API - Windows NSIS Installer Script

!define APPNAME "System Check API"
!define COMPANYNAME "YourCompany"
!define DESCRIPTION "System Security Check Service"
!define VERSIONMAJOR 1
!define VERSIONMINOR 0
!define VERSIONBUILD 0

!define INSTALLDIR "$PROGRAMFILES64\${APPNAME}"

RequestExecutionLevel admin
InstallDir "${INSTALLDIR}"

Name "${APPNAME}"
OutFile "installers\SystemCheckAPI-Setup.exe"

Page directory
Page instfiles

Section "Install"
    SetOutPath $INSTDIR

    ; Copy executable
    File "dist\SystemCheckAPI.exe"

    ; Copy service wrapper script
    File "install_windows_service.bat"

    ; Create uninstaller
    WriteUninstaller "$INSTDIR\Uninstall.exe"

    ; Add to Add/Remove Programs
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayName" "${APPNAME}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "UninstallString" "$INSTDIR\Uninstall.exe"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "Publisher" "${COMPANYNAME}"
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "VersionMajor" ${VERSIONMAJOR}
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "VersionMinor" ${VERSIONMINOR}
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoRepair" 1

    ; Install and start Windows service
    DetailPrint "Installing Windows service..."
    ExecWait '"$INSTDIR\install_windows_service.bat" install' $0
    DetailPrint "Service installation result: $0"

    ; Create firewall rule
    DetailPrint "Configuring Windows Firewall..."
    nsExec::ExecToLog 'netsh advfirewall firewall add rule name="${APPNAME}" dir=in action=allow protocol=TCP localport=8000 program="$INSTDIR\SystemCheckAPI.exe"'

SectionEnd

Section "Uninstall"
    ; Stop and remove service
    ExecWait '"$INSTDIR\install_windows_service.bat" uninstall'

    ; Remove firewall rule
    nsExec::ExecToLog 'netsh advfirewall firewall delete rule name="${APPNAME}"'

    ; Remove files
    Delete "$INSTDIR\SystemCheckAPI.exe"
    Delete "$INSTDIR\install_windows_service.bat"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"

    ; Remove registry keys
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}"
SectionEnd
