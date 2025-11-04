#!/usr/bin/env python3
"""
System Check Client - One-time executable for interview platform
Runs system security checks and reports back to server
"""

import subprocess
import platform
import json
import os
import sys
import argparse
import requests
from datetime import datetime
from typing import Dict, List, Any

# Version
VERSION = "1.0.0"

# ----------------------------------------------
# Helper functions (same as system_check_fixed_api)
# ----------------------------------------------
def detect_remote_tools() -> List[str]:
    """Detects if any remote-access software is running."""
    tools = []
    known_tools = ["anydesk", "teamviewer", "vnc", "rustdesk", "ultraviewer", "chrome remote desktop"]
    try:
        if platform.system() == "Windows":
            result = subprocess.run(["tasklist"], capture_output=True, text=True, timeout=10)
        else:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=10)
        for tool in known_tools:
            if tool.lower().replace(" ", "") in result.stdout.lower().replace(" ", ""):
                tools.append(tool)
    except Exception as e:
        print(f"Error checking remote tools: {e}")
    return tools

def check_multiple_monitors() -> bool:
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
                    if "spdisplays_ndrvs" in gpu:
                        monitor_count += len(gpu["spdisplays_ndrvs"])

                return monitor_count > 1

            except (json.JSONDecodeError, KeyError, subprocess.TimeoutExpired):
                return False

        elif sys == "Linux":
            result = subprocess.run(["xrandr", "--listmonitors"], capture_output=True, text=True, timeout=10)
            return "Monitors: 1" not in result.stdout

    except Exception as e:
        print(f"Error checking monitors: {e}")
        return False

    return False

def count_devices(device_type: str) -> int:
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
        print(f"Device count error: {e}")
        return 1

    return 1

def check_virtual_machine() -> bool:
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
        print(f"VM detection error: {e}")
        return False

def is_rdp_session() -> bool:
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
        print(f"RDP check error: {e}")
        return False

    return False

# ----------------------------------------------
# System Check Function
# ----------------------------------------------
def run_system_check() -> Dict[str, Any]:
    """Run all system checks and return results."""
    print("Running system security checks...")
    print("-" * 50)

    result = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "platform": platform.system(),
        "platform_version": platform.version(),
        "machine": platform.machine(),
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

    # Print results
    print(f"✓ Remote access tools: {result['remote_access_tools'] or 'None detected'}")
    print(f"✓ RDP session: {result['is_rdp']}")
    print(f"✓ Multiple monitors: {result['multiple_monitors']}")
    print(f"✓ Multiple keyboards: {result['multiple_keyboards']}")
    print(f"✓ Multiple mice: {result['multiple_mice']}")
    print(f"✓ Virtual machine: {result['virtual_machine']}")
    print("-" * 50)
    print(f"Overall Status: {result['status']}")
    print("-" * 50)

    return result

# ----------------------------------------------
# Send Results to Server
# ----------------------------------------------
def send_results_to_server(server_url: str, token: str, results: Dict[str, Any]) -> bool:
    """Send check results to the interview platform server."""
    try:
        print(f"\nSending results to server...")

        endpoint = f"{server_url}/api/system-check/result"
        payload = {
            "token": token,
            "results": results,
            "client_version": VERSION
        }

        response = requests.post(
            endpoint,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        if response.status_code == 200:
            print("✓ Results sent successfully!")
            return True
        else:
            print(f"✗ Server returned error: {response.status_code}")
            print(f"  Message: {response.text}")
            return False

    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to server. Please check your internet connection.")
        return False
    except requests.exceptions.Timeout:
        print("✗ Connection timed out. Please try again.")
        return False
    except Exception as e:
        print(f"✗ Error sending results: {e}")
        return False

# ----------------------------------------------
# Main Function
# ----------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="System Check Client for Interview Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example usage:
  SystemCheckAPI --server https://interview.example.com --token abc123xyz

This tool performs security checks and reports to the interview platform.
        """
    )

    parser.add_argument(
        "--server",
        required=True,
        help="Interview platform server URL (e.g., https://interview.example.com)"
    )

    parser.add_argument(
        "--token",
        required=True,
        help="Unique session token provided by the platform"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"System Check Client v{VERSION}"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run checks but don't send results to server"
    )

    args = parser.parse_args()

    print("=" * 50)
    print("System Check Client for Interview Platform")
    print(f"Version: {VERSION}")
    print("=" * 50)
    print()

    # Run system checks
    try:
        results = run_system_check()
    except Exception as e:
        print(f"\n✗ Error running system checks: {e}")
        input("\nPress Enter to exit...")
        sys.exit(1)

    # Send results to server (unless dry-run)
    if args.dry_run:
        print("\n[DRY RUN] Skipping server submission")
        print("\nResults that would be sent:")
        print(json.dumps(results, indent=2))
        success = True
    else:
        success = send_results_to_server(args.server, args.token, results)

    # Final message
    print()
    if success:
        print("=" * 50)
        print("✓ System check completed successfully!")
        print("=" * 50)
        print("\nYou can now close this window and return to the")
        print("interview platform to continue.")
        print()
        input("Press Enter to exit...")
        sys.exit(0)
    else:
        print("=" * 50)
        print("✗ System check failed to submit results")
        print("=" * 50)
        print("\nPlease:")
        print("1. Check your internet connection")
        print("2. Try running the check again")
        print("3. Contact support if the problem persists")
        print()
        input("Press Enter to exit...")
        sys.exit(1)

if __name__ == "__main__":
    main()
