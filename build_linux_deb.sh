#!/bin/bash
# Build Debian/Ubuntu DEB package

set -e

PACKAGE_NAME="systemcheck-api"
VERSION="1.0.0"
ARCH="amd64"

echo "======================================"
echo "Building DEB Package for Debian/Ubuntu"
echo "======================================"

# Build executable
echo ""
echo "Step 1: Building executable with PyInstaller..."
python3 build_executable.py

# Create DEB package structure
echo ""
echo "Step 2: Creating DEB package structure..."
DEB_ROOT="${PACKAGE_NAME}_${VERSION}_${ARCH}"
rm -rf "$DEB_ROOT"
mkdir -p "$DEB_ROOT/DEBIAN"
mkdir -p "$DEB_ROOT/opt/systemcheck-api"
mkdir -p "$DEB_ROOT/etc/systemd/system"

# Copy files
echo "Copying files..."
cp dist/SystemCheckAPI "$DEB_ROOT/opt/systemcheck-api/"
chmod +x "$DEB_ROOT/opt/systemcheck-api/SystemCheckAPI"
cp systemcheck-api.service "$DEB_ROOT/etc/systemd/system/"

# Create control file
cat > "$DEB_ROOT/DEBIAN/control" << EOF
Package: $PACKAGE_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Maintainer: Your Company <support@example.com>
Description: System Check API Service
 Provides a REST API for performing system security checks
 including remote access detection, hardware monitoring, and
 virtual machine detection.
EOF

# Create postinst script
cat > "$DEB_ROOT/DEBIAN/postinst" << 'EOF'
#!/bin/bash
set -e

systemctl daemon-reload
systemctl enable systemcheck-api.service
systemctl start systemcheck-api.service

echo ""
echo "System Check API installed successfully!"
echo "Service is running on http://localhost:8000/api/system-check"
echo ""
echo "Useful commands:"
echo "  - Check status: systemctl status systemcheck-api"
echo "  - View logs: journalctl -u systemcheck-api -f"
echo "  - Stop service: systemctl stop systemcheck-api"
echo "  - Start service: systemctl start systemcheck-api"
echo ""

exit 0
EOF

chmod +x "$DEB_ROOT/DEBIAN/postinst"

# Create prerm script
cat > "$DEB_ROOT/DEBIAN/prerm" << 'EOF'
#!/bin/bash
set -e

systemctl stop systemcheck-api.service 2>/dev/null || true
systemctl disable systemcheck-api.service 2>/dev/null || true

exit 0
EOF

chmod +x "$DEB_ROOT/DEBIAN/prerm"

# Build DEB package
echo ""
echo "Step 3: Building DEB package..."
mkdir -p installers
dpkg-deb --build "$DEB_ROOT" "installers/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"

# Clean up
rm -rf "$DEB_ROOT"

echo ""
echo "======================================"
echo "Build completed successfully!"
echo "======================================"
echo ""
echo "DEB package created at: installers/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"
echo ""
echo "To install on Debian/Ubuntu systems:"
echo "  sudo dpkg -i ${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"
echo ""
echo "To uninstall:"
echo "  sudo dpkg -r $PACKAGE_NAME"
echo ""
