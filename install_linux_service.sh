#!/bin/bash
# Linux Service Installation Script for System Check API

set -e

SERVICE_NAME="systemcheck-api"
INSTALL_DIR="/opt/systemcheck-api"
EXECUTABLE="SystemCheckAPI"
SERVICE_FILE="${SERVICE_NAME}.service"
SYSTEMD_DIR="/etc/systemd/system"

install_service() {
    echo "Installing System Check API Service..."

    # Check if running as root
    if [ "$EUID" -ne 0 ]; then
        echo "ERROR: This script must be run as root (use sudo)"
        exit 1
    fi

    # Create installation directory
    echo "Creating installation directory..."
    mkdir -p "$INSTALL_DIR"

    # Copy executable
    echo "Copying executable..."
    cp "$EXECUTABLE" "$INSTALL_DIR/"
    chmod +x "$INSTALL_DIR/$EXECUTABLE"

    # Copy systemd service file
    echo "Installing systemd service..."
    cp "$SERVICE_FILE" "$SYSTEMD_DIR/"
    chmod 644 "$SYSTEMD_DIR/$SERVICE_FILE"

    # Reload systemd
    echo "Reloading systemd..."
    systemctl daemon-reload

    # Enable and start service
    echo "Enabling and starting service..."
    systemctl enable "$SERVICE_NAME"
    systemctl start "$SERVICE_NAME"

    # Check status
    sleep 2
    if systemctl is-active --quiet "$SERVICE_NAME"; then
        echo ""
        echo "✓ Service installed and started successfully!"
        echo "  - Service will start automatically on boot"
        echo "  - View logs: journalctl -u $SERVICE_NAME -f"
        echo "  - Check status: systemctl status $SERVICE_NAME"
        echo "  - API available at: http://localhost:8000/api/system-check"
    else
        echo ""
        echo "✗ Service installation completed but service is not running"
        echo "  Check logs: journalctl -u $SERVICE_NAME -xe"
        exit 1
    fi
}

uninstall_service() {
    echo "Uninstalling System Check API Service..."

    # Check if running as root
    if [ "$EUID" -ne 0 ]; then
        echo "ERROR: This script must be run as root (use sudo)"
        exit 1
    fi

    # Stop and disable service
    echo "Stopping and disabling service..."
    systemctl stop "$SERVICE_NAME" 2>/dev/null || true
    systemctl disable "$SERVICE_NAME" 2>/dev/null || true

    # Remove files
    echo "Removing files..."
    rm -f "$SYSTEMD_DIR/$SERVICE_FILE"
    rm -rf "$INSTALL_DIR"

    # Reload systemd
    systemctl daemon-reload

    echo "✓ Service uninstalled successfully!"
}

case "$1" in
    install)
        install_service
        ;;
    uninstall)
        uninstall_service
        ;;
    *)
        echo "Usage: $0 {install|uninstall}"
        exit 1
        ;;
esac
