#!/usr/bin/env python3
"""
Build script for System Check Client executable (Option 5)
"""
import subprocess
import platform
import os
import shutil
from pathlib import Path

def build_client_executable():
    """Build the client executable using PyInstaller"""
    print("=" * 60)
    print("Building System Check Client Executable")
    print("=" * 60)
    print(f"Platform: {platform.system()}")
    print()

    # Clean previous builds
    for dir in ['build', 'dist']:
        if os.path.exists(dir):
            shutil.rmtree(dir)
            print(f"✓ Cleaned {dir} directory")

    # Run PyInstaller
    print("\nRunning PyInstaller...")
    cmd = ['pyinstaller', '--clean', 'system_check_client.spec']
    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("\n" + "=" * 60)
        print("✅ Build completed successfully!")
        print("=" * 60)

        # Determine output filename
        sys_name = platform.system()
        if sys_name == "Windows":
            exe_name = "SystemCheckClient.exe"
        else:
            exe_name = "SystemCheckClient"

        output_path = Path("dist") / exe_name
        if output_path.exists():
            size_mb = output_path.stat().st_size / (1024 * 1024)
            print(f"\n📦 Executable: {output_path}")
            print(f"📏 Size: {size_mb:.2f} MB")
            print()
            print("Next steps:")
            print("  1. Test the executable:")
            if sys_name == "Windows":
                print(f"     dist\\{exe_name} --server http://localhost:8000 --token test123 --dry-run")
            else:
                print(f"     ./dist/{exe_name} --server http://localhost:8000 --token test123 --dry-run")
            print()
            print("  2. Sign the executable (see CODE_SIGNING_GUIDE.md)")
            print()
            print("  3. Copy to server's executables directory:")
            print(f"     cp dist/{exe_name} ../interview_platform/executables/")
            print()
        return True
    else:
        print("\n❌ Build failed!")
        return False

if __name__ == "__main__":
    try:
        success = build_client_executable()
        exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        exit(1)
