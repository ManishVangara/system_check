#!/bin/bash
# Master Linux installer build script

set -e

echo "======================================"
echo "Linux Installer Builder"
echo "======================================"
echo ""
echo "Select the package format to build:"
echo "  1) DEB (Debian/Ubuntu)"
echo "  2) RPM (RHEL/CentOS/Fedora)"
echo "  3) Both DEB and RPM"
echo "  4) Generic installer (tar.gz with install script)"
echo ""
read -p "Enter choice [1-4]: " choice

case $choice in
    1)
        ./build_linux_deb.sh
        ;;
    2)
        ./build_linux_rpm.sh
        ;;
    3)
        ./build_linux_deb.sh
        echo ""
        ./build_linux_rpm.sh
        ;;
    4)
        echo ""
        echo "Building generic installer..."
        python3 build_executable.py

        mkdir -p installers
        TARBALL="installers/systemcheck-api-1.0.0-linux.tar.gz"

        tar czf "$TARBALL" \
            dist/SystemCheckAPI \
            systemcheck-api.service \
            install_linux_service.sh

        echo ""
        echo "✓ Generic installer created: $TARBALL"
        echo ""
        echo "To install on any Linux system:"
        echo "  tar xzf systemcheck-api-1.0.0-linux.tar.gz"
        echo "  cd systemcheck-api-1.0.0-linux"
        echo "  sudo ./install_linux_service.sh install"
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac

echo ""
echo "Build process completed!"
