# System Check API - Installer Package

## Overview

This package contains everything needed to build cross-platform installers for the System Check API service.

## Quick Start

### For Developers (Building Installers)

1. **Install build dependencies:**
   ```bash
   pip install -r requirements-build.txt
   ```

2. **Build for your platform:**

   **Windows:**
   ```cmd
   build_windows_installer.bat
   ```

   **macOS:**
   ```bash
   ./build_macos_installer.sh
   ```

   **Linux:**
   ```bash
   ./build_linux_installer.sh
   ```

3. **Find your installer in the `installers/` directory**

For detailed build instructions, see [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md)

---

### For End Users (Installing the Service)

See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for complete installation instructions.

**Quick installation:**

- **Windows**: Run `SystemCheckAPI-Setup.exe` as Administrator
- **macOS**: Double-click `SystemCheckAPI-1.0.0.pkg`
- **Linux (DEB)**: `sudo dpkg -i systemcheck-api_1.0.0_amd64.deb`
- **Linux (RPM)**: `sudo rpm -ivh systemcheck-api-1.0.0-1.*.rpm`

---

## Project Structure

```
system_check/
├── system_check_fixed_api.py          # Main API application
├── requirements.txt                    # Runtime dependencies
├── requirements-build.txt              # Build dependencies
│
├── build_executable.py                 # Universal build script
├── system_check_fixed_api.spec        # PyInstaller configuration
│
├── Windows/
│   ├── windows_installer.nsi          # NSIS installer script
│   ├── install_windows_service.bat    # Service installation script
│   └── build_windows_installer.bat    # Windows build script
│
├── macOS/
│   ├── com.systemcheck.api.plist      # LaunchDaemon configuration
│   ├── install_macos_service.sh       # Service installation script
│   └── build_macos_installer.sh       # macOS build script
│
├── Linux/
│   ├── systemcheck-api.service        # systemd service file
│   ├── install_linux_service.sh       # Service installation script
│   ├── build_linux_deb.sh            # Debian/Ubuntu build script
│   ├── build_linux_rpm.sh            # RHEL/CentOS/Fedora build script
│   └── build_linux_installer.sh       # Linux master build script
│
├── installers/                         # Output directory for built packages
│
├── BUILD_INSTRUCTIONS.md              # Developer build guide
├── DEPLOYMENT_GUIDE.md                # End user installation guide
└── README_INSTALLERS.md               # This file
```

---

## Supported Platforms

| Platform | Format | Auto-Start | Output File |
|----------|--------|------------|-------------|
| Windows 10/11 | NSIS EXE | Windows Service | SystemCheckAPI-Setup.exe |
| Windows Server | NSIS EXE | Windows Service | SystemCheckAPI-Setup.exe |
| macOS 10.13+ | PKG | LaunchDaemon | SystemCheckAPI-1.0.0.pkg |
| Debian/Ubuntu | DEB | systemd | systemcheck-api_1.0.0_amd64.deb |
| RHEL/CentOS/Fedora | RPM | systemd | systemcheck-api-1.0.0-1.*.rpm |
| Generic Linux | tar.gz | systemd | systemcheck-api-1.0.0-linux.tar.gz |

---

## What Gets Installed

### Windows
- **Executable**: `C:\Program Files\System Check API\SystemCheckAPI.exe`
- **Service**: "System Check API Service" (auto-start)
- **Firewall**: Rule added for port 8000
- **Uninstaller**: Available in Add/Remove Programs

### macOS
- **Executable**: `/usr/local/bin/SystemCheckAPI`
- **Service**: LaunchDaemon (auto-start on boot)
- **Logs**: `/usr/local/var/log/systemcheck-api.log`

### Linux
- **Executable**: `/opt/systemcheck-api/SystemCheckAPI`
- **Service**: systemd unit (auto-start on boot)
- **Logs**: Available via `journalctl -u systemcheck-api`

---

## API Endpoint

After installation, the API is available at:

```
http://localhost:8000/api/system-check
```

### Example Response

```json
{
  "timestamp": "2024-11-04T12:34:56.789Z",
  "remote_access_tools": [],
  "is_rdp": false,
  "multiple_monitors": false,
  "multiple_keyboards": false,
  "multiple_mice": false,
  "virtual_machine": false,
  "status": "PASS"
}
```

---

## Build Requirements

### All Platforms
- Python 3.8+
- PyInstaller 5.0+

### Windows
- NSIS 3.0+ (https://nsis.sourceforge.io/)

### macOS
- Xcode Command Line Tools
- pkgbuild (included in macOS)

### Linux (DEB)
- dpkg-deb (usually pre-installed)

### Linux (RPM)
- rpm-build package

---

## Development Workflow

1. **Modify the API** (`system_check_fixed_api.py`)
2. **Test locally**:
   ```bash
   python system_check_fixed_api.py
   curl http://localhost:8000/api/system-check
   ```
3. **Build executable**:
   ```bash
   python build_executable.py
   ```
4. **Build platform installer** (see Build Instructions)
5. **Test installer on target platform**
6. **Distribute to clients**

---

## Testing Checklist

Before distributing installers:

- [ ] API responds correctly at `http://localhost:8000/api/system-check`
- [ ] Service starts automatically after installation
- [ ] Service restarts on system reboot
- [ ] Uninstaller removes all files and services
- [ ] Firewall rules are configured (Windows)
- [ ] Logs are accessible
- [ ] No permission errors

---

## Customization

### Change API Port

Edit `system_check_fixed_api.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8000)  # Change 8000 to desired port
```

Then rebuild installers.

### Add SSL/TLS

Install additional dependencies:
```bash
pip install python-multipart
```

Update `system_check_fixed_api.py`:
```python
uvicorn.run(
    app,
    host="0.0.0.0",
    port=8443,
    ssl_keyfile="/path/to/key.pem",
    ssl_certfile="/path/to/cert.pem"
)
```

### Modify Service Name

Update the service name in:
- Windows: `install_windows_service.bat`
- macOS: `com.systemcheck.api.plist`
- Linux: `systemcheck-api.service`

---

## Troubleshooting Build Issues

### "PyInstaller not found"
```bash
pip install --upgrade pyinstaller
```

### "Module not found" during build
Add to `system_check_fixed_api.spec` in `hiddenimports`:
```python
hiddenimports=['missing_module_name']
```

### NSIS build fails (Windows)
- Ensure NSIS is installed and in PATH
- Try: `where makensis` to verify

### RPM build fails (Linux)
```bash
sudo yum install rpm-build rpmdevtools
```

---

## Security Considerations

1. **Code Signing**: For production, sign executables
2. **Network Access**: Consider restricting to localhost only
3. **Authentication**: Add API authentication for sensitive deployments
4. **Updates**: Implement secure update mechanism
5. **Logging**: Review what information is logged

---

## License

[Add your license information here]

---

## Support

For build issues, see [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md)
For installation issues, see [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

---

## Changelog

### Version 1.0.0 (2024-11-04)
- Initial release
- Support for Windows, macOS, and Linux
- Auto-start service configuration
- Basic security checks implementation
