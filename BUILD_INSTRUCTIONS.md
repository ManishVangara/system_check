# Build Instructions for System Check API Installers

This guide explains how to build installers for all supported platforms.

## Prerequisites

### All Platforms
- Python 3.8 or higher
- pip (Python package manager)

### Install Build Dependencies
```bash
pip install -r requirements-build.txt
```

---

## Windows Installer

### Additional Requirements
- **NSIS (Nullsoft Scriptable Install System)**: Download from https://nsis.sourceforge.io/Download
- Add NSIS to your system PATH

### Build Steps
1. Open Command Prompt as Administrator
2. Navigate to the project directory
3. Run the build script:
   ```cmd
   build_windows_installer.bat
   ```

### Output
- **Installer**: `installers/SystemCheckAPI-Setup.exe`
- **Size**: ~15-20 MB (includes Python runtime)

### What the Installer Does
- Installs the executable to `C:\Program Files\System Check API`
- Creates and starts a Windows Service
- Adds firewall rule for port 8000
- Adds entry to Add/Remove Programs

---

## macOS Installer

### Additional Requirements
- macOS 10.13 or higher
- Xcode Command Line Tools: `xcode-select --install`

### Build Steps
1. Open Terminal
2. Navigate to the project directory
3. Make the script executable and run:
   ```bash
   chmod +x build_macos_installer.sh
   ./build_macos_installer.sh
   ```

### Output
- **Installer**: `installers/SystemCheckAPI-1.0.0.pkg`
- **Size**: ~10-15 MB

### What the Installer Does
- Installs executable to `/usr/local/bin/SystemCheckAPI`
- Creates LaunchDaemon in `/Library/LaunchDaemons`
- Starts service automatically
- Logs to `/usr/local/var/log/systemcheck-api.log`

---

## Linux Installer

### Build DEB Package (Debian/Ubuntu)

#### Additional Requirements
- `dpkg-deb` (usually pre-installed)

#### Build Steps
```bash
chmod +x build_linux_deb.sh
./build_linux_deb.sh
```

#### Output
- **Package**: `installers/systemcheck-api_1.0.0_amd64.deb`

---

### Build RPM Package (RHEL/CentOS/Fedora)

#### Additional Requirements
```bash
# RHEL/CentOS
sudo yum install rpm-build

# Fedora
sudo dnf install rpm-build
```

#### Build Steps
```bash
chmod +x build_linux_rpm.sh
./build_linux_rpm.sh
```

#### Output
- **Package**: `installers/systemcheck-api-1.0.0-1.*.rpm`

---

### Build Generic Linux Installer

For distributions not using DEB or RPM:

```bash
chmod +x build_linux_installer.sh
./build_linux_installer.sh
# Select option 4 for generic installer
```

#### Output
- **Archive**: `installers/systemcheck-api-1.0.0-linux.tar.gz`

---

## Quick Build for All Platforms

### Using the Universal Build Script

```bash
python3 build_executable.py
```

This creates the base executable in `dist/SystemCheckAPI`, which can then be used by platform-specific installer scripts.

---

## Testing the Build

After building, test the installer:

### Windows
```cmd
# Install
SystemCheckAPI-Setup.exe

# Verify service
sc query SystemCheckAPI

# Test API
curl http://localhost:8000/api/system-check
```

### macOS
```bash
# Install
sudo installer -pkg SystemCheckAPI-1.0.0.pkg -target /

# Verify service
sudo launchctl list | grep systemcheck

# Test API
curl http://localhost:8000/api/system-check
```

### Linux (DEB)
```bash
# Install
sudo dpkg -i systemcheck-api_1.0.0_amd64.deb

# Verify service
systemctl status systemcheck-api

# Test API
curl http://localhost:8000/api/system-check
```

### Linux (RPM)
```bash
# Install
sudo rpm -ivh systemcheck-api-1.0.0-1.*.rpm

# Verify service
systemctl status systemcheck-api

# Test API
curl http://localhost:8000/api/system-check
```

---

## Troubleshooting

### PyInstaller Issues
- **Error**: "Unable to find module"
  - **Solution**: Add missing modules to `hiddenimports` in `system_check_fixed_api.spec`

- **Error**: Build fails with import errors
  - **Solution**: Ensure all dependencies are installed: `pip install -r requirements-build.txt`

### Platform-Specific Issues

#### Windows
- **NSIS not found**: Add NSIS to system PATH or install from official website
- **Service fails to start**: Check Windows Event Viewer for errors

#### macOS
- **Code signing required**: Add codesigning identity or disable Gatekeeper for testing
- **Permission denied**: Ensure you have admin privileges

#### Linux
- **dpkg-deb not found**: Install `dpkg-dev` package
- **Service fails to start**: Check logs with `journalctl -u systemcheck-api -xe`

---

## Distribution

After building, distribute the appropriate installer:

| Platform | File | Distribution Method |
|----------|------|---------------------|
| Windows | `SystemCheckAPI-Setup.exe` | Email, USB, Network share |
| macOS | `SystemCheckAPI-1.0.0.pkg` | Email, USB, Network share |
| Linux (Deb) | `systemcheck-api_1.0.0_amd64.deb` | Package repo or direct download |
| Linux (RPM) | `systemcheck-api-1.0.0-1.*.rpm` | Package repo or direct download |
| Linux (Generic) | `systemcheck-api-1.0.0-linux.tar.gz` | Direct download |

---

## Security Considerations

1. **Code Signing**: For production, sign executables with valid certificates
2. **HTTPS**: Consider adding SSL/TLS support for production deployments
3. **Firewall**: Installers configure firewall rules - review before deployment
4. **Updates**: Plan for automated update mechanism in production

---

## Support

For issues or questions:
- Check logs on client machines
- Review the API documentation
- Test the API endpoint: `http://localhost:8000/api/system-check`
