#!/usr/bin/env python3
"""
Build script for creating platform-specific executables and installers
"""
import subprocess
import platform
import os
import shutil
from pathlib import Path

def build_executable():
    """Build the executable using PyInstaller"""
    print(f"Building executable for {platform.system()}...")

    # Clean previous builds
    for dir in ['build', 'dist']:
        if os.path.exists(dir):
            shutil.rmtree(dir)
            print(f"Cleaned {dir} directory")

    # Run PyInstaller
    cmd = ['pyinstaller', '--clean', 'system_check_fixed_api.spec']
    result = subprocess.run(cmd, check=True)

    if result.returncode == 0:
        print("✓ Executable built successfully!")
        print(f"✓ Output location: dist/SystemCheckAPI")
        return True
    return False

def create_installer_structure():
    """Create directory structure for installers"""
    os.makedirs('installers', exist_ok=True)
    print("✓ Created installers directory")

if __name__ == "__main__":
    print("=" * 60)
    print("System Check API - Build Script")
    print("=" * 60)

    try:
        if build_executable():
            create_installer_structure()
            print("\n" + "=" * 60)
            print("Build completed successfully!")
            print("=" * 60)
            print("\nNext steps:")
            print(f"  - Windows: Run 'build_windows_installer.bat'")
            print(f"  - macOS: Run './build_macos_installer.sh'")
            print(f"  - Linux: Run './build_linux_installer.sh'")
    except Exception as e:
        print(f"\n✗ Build failed: {e}")
        exit(1)
