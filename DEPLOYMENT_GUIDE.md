# System Check API - Deployment Guide

This guide is for end users who need to install the System Check API on client machines.

## What is System Check API?

System Check API is a service that runs on client machines to perform security checks including:
- Detection of remote access software
- Multiple monitor detection
- External keyboard/mouse detection
- Virtual machine detection
- Remote desktop session detection

The API runs as a background service and provides results via a REST endpoint.

---

## Installation Instructions

### Windows

1. **Download** the installer: `SystemCheckAPI-Setup.exe`

2. **Run the installer** as Administrator:
   - Right-click `SystemCheckAPI-Setup.exe`
   - Select "Run as administrator"

3. **Follow the installation wizard**:
   - Accept the license agreement
   - Choose installation directory (default: `C:\Program Files\System Check API`)
   - Click "Install"

4. **Verify installation**:
   - Open Command Prompt
   - Run: `sc query SystemCheckAPI`
   - Status should show "RUNNING"

5. **Test the API**:
   ```cmd
   curl http://localhost:8000/api/system-check
   ```
   Or open in browser: http://localhost:8000/api/system-check

---

### macOS

1. **Download** the installer: `SystemCheckAPI-1.0.0.pkg`

2. **Install the package**:
   - Double-click `SystemCheckAPI-1.0.0.pkg`
   - Click "Continue" and follow prompts
   - Enter admin password when requested

3. **Verify installation**:
   ```bash
   sudo launchctl list | grep systemcheck
   ```
   Should show: `com.systemcheck.api`

4. **Test the API**:
   ```bash
   curl http://localhost:8000/api/system-check
   ```
   Or open in browser: http://localhost:8000/api/system-check

---

### Linux (Debian/Ubuntu)

1. **Download** the package: `systemcheck-api_1.0.0_amd64.deb`

2. **Install the package**:
   ```bash
   sudo dpkg -i systemcheck-api_1.0.0_amd64.deb
   ```

3. **Verify installation**:
   ```bash
   systemctl status systemcheck-api
   ```
   Status should show "active (running)"

4. **Test the API**:
   ```bash
   curl http://localhost:8000/api/system-check
   ```

---

### Linux (RHEL/CentOS/Fedora)

1. **Download** the package: `systemcheck-api-1.0.0-1.*.rpm`

2. **Install the package**:
   ```bash
   sudo rpm -ivh systemcheck-api-1.0.0-1.*.rpm
   ```

3. **Verify installation**:
   ```bash
   systemctl status systemcheck-api
   ```
   Status should show "active (running)"

4. **Test the API**:
   ```bash
   curl http://localhost:8000/api/system-check
   ```

---

### Linux (Generic)

For other Linux distributions:

1. **Download and extract**: `systemcheck-api-1.0.0-linux.tar.gz`
   ```bash
   tar xzf systemcheck-api-1.0.0-linux.tar.gz
   cd systemcheck-api-1.0.0-linux
   ```

2. **Install**:
   ```bash
   sudo ./install_linux_service.sh install
   ```

3. **Verify**:
   ```bash
   systemctl status systemcheck-api
   ```

4. **Test the API**:
   ```bash
   curl http://localhost:8000/api/system-check
   ```

---

## Using the API

### Endpoint

**URL**: `http://localhost:8000/api/system-check`
**Method**: GET
**Port**: 8000

### Response Format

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

### Status Codes

- **PASS**: No security concerns detected
- **FAIL**: One or more security concerns detected

### Example API Calls

**Using curl:**
```bash
curl http://localhost:8000/api/system-check
```

**Using PowerShell:**
```powershell
Invoke-RestMethod -Uri http://localhost:8000/api/system-check
```

**Using Python:**
```python
import requests
response = requests.get('http://localhost:8000/api/system-check')
print(response.json())
```

**Using JavaScript:**
```javascript
fetch('http://localhost:8000/api/system-check')
  .then(response => response.json())
  .then(data => console.log(data));
```

---

## Managing the Service

### Windows

**Check status:**
```cmd
sc query SystemCheckAPI
```

**Stop service:**
```cmd
sc stop SystemCheckAPI
```

**Start service:**
```cmd
sc start SystemCheckAPI
```

**Restart service:**
```cmd
sc stop SystemCheckAPI && sc start SystemCheckAPI
```

**Uninstall:**
- Control Panel → Programs and Features → System Check API → Uninstall

---

### macOS

**Check status:**
```bash
sudo launchctl list | grep systemcheck
```

**Stop service:**
```bash
sudo launchctl unload /Library/LaunchDaemons/com.systemcheck.api.plist
```

**Start service:**
```bash
sudo launchctl load /Library/LaunchDaemons/com.systemcheck.api.plist
```

**View logs:**
```bash
tail -f /usr/local/var/log/systemcheck-api.log
```

**Uninstall:**
```bash
sudo launchctl unload /Library/LaunchDaemons/com.systemcheck.api.plist
sudo rm /Library/LaunchDaemons/com.systemcheck.api.plist
sudo rm /usr/local/bin/SystemCheckAPI
```

---

### Linux

**Check status:**
```bash
systemctl status systemcheck-api
```

**Stop service:**
```bash
sudo systemctl stop systemcheck-api
```

**Start service:**
```bash
sudo systemctl start systemcheck-api
```

**Restart service:**
```bash
sudo systemctl restart systemcheck-api
```

**View logs:**
```bash
sudo journalctl -u systemcheck-api -f
```

**Uninstall (DEB):**
```bash
sudo dpkg -r systemcheck-api
```

**Uninstall (RPM):**
```bash
sudo rpm -e systemcheck-api
```

**Uninstall (Generic):**
```bash
sudo ./install_linux_service.sh uninstall
```

---

## Troubleshooting

### Service Not Running

**Windows:**
1. Check Event Viewer: `eventvwr.msc`
2. Look for SystemCheckAPI errors
3. Restart service: `sc start SystemCheckAPI`

**macOS:**
1. Check logs: `cat /usr/local/var/log/systemcheck-api-error.log`
2. Reload service: `sudo launchctl load /Library/LaunchDaemons/com.systemcheck.api.plist`

**Linux:**
1. Check logs: `sudo journalctl -u systemcheck-api -xe`
2. Restart service: `sudo systemctl restart systemcheck-api`

---

### API Not Responding

1. **Check if service is running** (see commands above)

2. **Check port 8000** is not blocked:
   ```bash
   # Linux/macOS
   netstat -an | grep 8000

   # Windows
   netstat -an | findstr 8000
   ```

3. **Firewall issues:**
   - Windows: Check Windows Firewall settings
   - Linux: Check `iptables` or `firewalld`
   - macOS: Check Security & Privacy → Firewall

4. **Test locally:**
   ```bash
   curl http://127.0.0.1:8000/api/system-check
   ```

---

### Permission Errors

- **Windows**: Run installer as Administrator
- **macOS**: Use `sudo` for installation and service management
- **Linux**: Use `sudo` for installation and service management

---

## Firewall Configuration

The API runs on **port 8000**. If you need to access it from other machines:

**Windows:**
```cmd
netsh advfirewall firewall add rule name="System Check API" dir=in action=allow protocol=TCP localport=8000
```

**Linux (firewalld):**
```bash
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
```

**Linux (ufw):**
```bash
sudo ufw allow 8000/tcp
```

---

## Security Notes

1. **Local Access Only**: By default, the API only accepts connections from localhost
2. **No Authentication**: The API does not require authentication (add if needed)
3. **Read-Only**: The API only reads system information, it doesn't modify anything
4. **Network Access**: Be cautious about exposing port 8000 to untrusted networks

---

## Support

For assistance:
1. Check the logs (see Managing the Service section)
2. Verify the service is running
3. Test the API endpoint
4. Contact your system administrator

## Version Information

- **Version**: 1.0.0
- **API Port**: 8000
- **Endpoint**: `/api/system-check`
