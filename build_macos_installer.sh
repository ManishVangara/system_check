#!/bin/bash
# Build macOS PKG Installer

set -e

echo "======================================"
echo "Building macOS Installer"
echo "======================================"

# Check if running on macOS
if [ "$(uname)" != "Darwin" ]; then
    echo "WARNING: This script should be run on macOS for best results"
    echo "Continuing anyway..."
fi

# Build executable
echo ""
echo "Step 1: Building executable with PyInstaller..."
python3 build_executable.py

# Create package structure
echo ""
echo "Step 2: Creating package structure..."
PKG_ROOT="pkg_root"
PKG_SCRIPTS="pkg_scripts"
rm -rf "$PKG_ROOT" "$PKG_SCRIPTS"
mkdir -p "$PKG_ROOT/usr/local/bin"
mkdir -p "$PKG_ROOT/Library/LaunchDaemons"
mkdir -p "$PKG_SCRIPTS"

# Copy files to package root
echo "Copying files..."
cp dist/SystemCheckAPI "$PKG_ROOT/usr/local/bin/"
chmod +x "$PKG_ROOT/usr/local/bin/SystemCheckAPI"
cp com.systemcheck.api.plist "$PKG_ROOT/Library/LaunchDaemons/"

# Create post-install script
cat > "$PKG_SCRIPTS/postinstall" << 'EOF'
#!/bin/bash
# Post-installation script

# Set permissions
chmod +x /usr/local/bin/SystemCheckAPI
chmod 644 /Library/LaunchDaemons/com.systemcheck.api.plist
chown root:wheel /Library/LaunchDaemons/com.systemcheck.api.plist

# Create log directory
mkdir -p /usr/local/var/log

# Load service
launchctl load /Library/LaunchDaemons/com.systemcheck.api.plist

echo "System Check API installed and started successfully"
exit 0
EOF

chmod +x "$PKG_SCRIPTS/postinstall"

# Create pre-uninstall script
cat > "$PKG_SCRIPTS/preinstall" << 'EOF'
#!/bin/bash
# Pre-installation script - stop existing service if running

if launchctl list | grep -q "com.systemcheck.api"; then
    launchctl unload /Library/LaunchDaemons/com.systemcheck.api.plist 2>/dev/null || true
fi
exit 0
EOF

chmod +x "$PKG_SCRIPTS/preinstall"

# Build PKG
echo ""
echo "Step 3: Building PKG installer..."
mkdir -p installers
pkgbuild --root "$PKG_ROOT" \
         --scripts "$PKG_SCRIPTS" \
         --identifier "com.systemcheck.api" \
         --version "1.0.0" \
         --install-location "/" \
         "installers/SystemCheckAPI-1.0.0.pkg"

# Clean up
rm -rf "$PKG_ROOT" "$PKG_SCRIPTS"

echo ""
echo "======================================"
echo "Build completed successfully!"
echo "======================================"
echo ""
echo "Installer created at: installers/SystemCheckAPI-1.0.0.pkg"
echo ""
echo "To install on client machines:"
echo "  1. Double-click SystemCheckAPI-1.0.0.pkg"
echo "  2. Follow the installation wizard"
echo "  3. Service will start automatically on port 8000"
echo ""
echo "To verify installation:"
echo "  sudo launchctl list | grep systemcheck"
echo "  curl http://localhost:8000/api/system-check"
echo ""
