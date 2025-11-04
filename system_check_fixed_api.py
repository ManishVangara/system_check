from fastapi import FastAPI, HTTPException
import subprocess
import platform
import json
import os
from datetime import datetime

app = FastAPI(title="System Security Check API")

# ----------------------------------------------
# Helper functions
# ----------------------------------------------
def detect_remote_tools():
    """Detects if any remote-access software is running."""
    tools = []
    known_tools = ["anydesk", "teamviewer", "vnc", "rustdesk", "ultraviewer", "chrome remote desktop"]
    try:
        if platform.system() == "Windows":
            result = subprocess.run(["tasklist"], capture_output=True, text=True)
        else:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
        for tool in known_tools:
            if tool.lower().replace(" ", "") in result.stdout.lower().replace(" ", ""):
                tools.append(tool)
    except Exception as e:
        print("Error checking remote tools:", e)
    return tools

def check_multiple_monitors():
    """Check if multiple monitors are connected."""
    try:
        sys = platform.system()
        if sys == "Windows":
            result = subprocess.run(
                ["powershell", "-Command", "(Get-CimInstance -Namespace root\\wmi -ClassName WmiMonitorBasicDisplayParams).Count"],
                capture_output=True, text=True, timeout=10
            )
            count = int(result.stdout.strip()) if result.stdout.strip().isdigit() else 1
            return count > 1
        
        elif sys == "Darwin":  # macOS
            
            try:
                result = subprocess.run(
                    ["system_profiler", "-json", "SPDisplaysDataType"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                data = json.loads(result.stdout)
                displays = data.get("SPDisplaysDataType", [])
                
                monitor_count = 0
                for gpu in displays:
                    # Each GPU can have multiple displays
                    if "spdisplays_ndrvs" in gpu:
                        monitor_count += len(gpu["spdisplays_ndrvs"])
                
                print(f"[DEBUG] macOS monitors detected (JSON method): {monitor_count}")
                return monitor_count > 1
            
            except (json.JSONDecodeError, KeyError, subprocess.TimeoutExpired) as e:
                print(f"[DEBUG] JSON method failed: {e}, trying ioreg...")
                
        
        elif sys == "Linux":
            result = subprocess.run(["xrandr", "--listmonitors"], capture_output=True, text=True, timeout=10)
            return "Monitors: 1" not in result.stdout
    
    except Exception as e:
        print(f"Error checking monitors: {e}")
        return False
    
    return False

def count_devices(device_type):
    """Count active external devices (mouse, keyboard, etc.) ignoring internal/ghost entries."""
    try:
        sys = platform.system()
        if sys == "Windows":
            cmd = [
                "powershell",
                "-Command",
                f"Get-PnpDevice -Class {device_type} | Select-Object Status, FriendlyName"
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
            names = lines[2:]  # skip headers
            
            # Filter based on device type
            if device_type.lower() == "mouse":
                ok_devices = [
                    line for line in names
                    if "ok" in line.lower()
                    and not any(k in line.lower() for k in ["elan", "touchpad"])
                ]
                return len(ok_devices)
            elif device_type.lower() == "keyboard":
                ok_devices = [
                    line for line in names
                    if "ok" in line.lower()
                    and not any(k in line.lower() for k in ["hid", "internal", "ps/2"])
                ]
                return len(ok_devices)
        
        elif sys == "Linux":
            result = subprocess.run(["xinput", "list"], capture_output=True, text=True, timeout=10)
            lines = result.stdout.lower().splitlines()
            if device_type.lower() == "mouse":
                return len([l for l in lines if "mouse" in l and "touchpad" not in l])
            if device_type.lower() == "keyboard":
                return len([l for l in lines if "keyboard" in l])
        
        elif sys == "Darwin":
            result = subprocess.run(["system_profiler", "SPUSBDataType"], capture_output=True, text=True, timeout=10)
            text = result.stdout.lower()
            if device_type.lower() == "mouse":
                return text.count("mouse")
            if device_type.lower() == "keyboard":
                return text.count("keyboard")
    
    except Exception as e:
        print("Device count error:", e)
        return 1  
    
    return 1

def check_virtual_machine():
    """Detect if system is running inside a virtual machine.
    Ignores local hypervisors like WSL2 or Docker Desktop."""
    try:
        sys = platform.system()
        if sys == "Windows":
            result = subprocess.run(["systeminfo"], capture_output=True, text=True, timeout=15)
            text = result.stdout.lower()
            
            # Detect known VM vendors
            vm_keywords = ["vmware", "virtualbox", "qemu", "parallels"]
            if any(k in text for k in vm_keywords):
                return True
            
            # Ignore Hyper-V layer used by WSL2/Docker
            if "hyper-v requirements" in text and "a hypervisor has been detected" in text:
                return False  # You're on physical hardware with Hyper-V enabled
            return False
        
        elif sys == "Darwin":  # macOS
            result = subprocess.run(["sysctl", "machdep.cpu.brand_string"], capture_output=True, text=True, timeout=10)
            text = result.stdout.lower()
            vm_keywords = ["virtualbox", "vmware", "parallels"]
            return any(k in text for k in vm_keywords)
        
        elif sys == "Linux":
            result = subprocess.run(["systemd-detect-virt"], capture_output=True, text=True, timeout=10)
            text = result.stdout.lower().strip()
            return text not in ["", "none"]
    
    except Exception as e:
        print("VM detection error:", e)
        return False

def is_rdp_session():
    """Check if the current session is a remote desktop session."""
    try:
        if platform.system() == "Windows":
            return os.environ.get("SESSIONNAME", "").startswith("RDP")
        
        elif platform.system() == "Darwin":
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=10)
            return "screensharingd" in result.stdout.lower()
        
        elif platform.system() == "Linux":
            result = subprocess.run(["who"], capture_output=True, text=True, timeout=10)
            return "(:0)" not in result.stdout
    
    except Exception as e:
        print("RDP check error:", e)
        return False
    
    return False

# ----------------------------------------------
# Main Endpoint
# ----------------------------------------------
@app.get("/api/system-check")
def system_check():
    try:
        result = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "remote_access_tools": detect_remote_tools(),
            "is_rdp": is_rdp_session(),
            "multiple_monitors": check_multiple_monitors(),
            "multiple_keyboards": count_devices("Keyboard") > 1,
            "multiple_mice": count_devices("Mouse") > 1,
            "virtual_machine": check_virtual_machine(),
        }
        
        # Final decision
        if any([
            result["remote_access_tools"],
            result["is_rdp"],
            result["multiple_monitors"],
            result["multiple_keyboards"],
            result["multiple_mice"],
            result["virtual_machine"]
        ]):
            result["status"] = "FAIL"
        else:
            result["status"] = "PASS"
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"System check failed: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)