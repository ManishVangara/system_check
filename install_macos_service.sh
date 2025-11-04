#!/bin/bash
# macOS Service Installation Script for System Check API

set -e

SERVICE_NAME="com.systemcheck.api"
PLIST_FILE="${SERVICE_NAME}.plist"
LAUNCH_AGENTS_DIR="/Library/LaunchDaemons"
PLIST_PATH="${LAUNCH_AGENTS_DIR}/${PLIST_FILE}"
EXECUTABLE_SRC="SystemCheckAPI"
EXECUTABLE_DEST="/usr/local/bin/SystemCheckAPI"
LOG_DIR="/usr/local/var/log"

install_service() {
    echo "Installing System Check API Service..."

    # Create log directory
    mkdir -p "$LOG_DIR"

    # Copy executable
    echo "Copying executable to /usr/local/bin..."
    cp "$EXECUTABLE_SRC" "$EXECUTABLE_DEST"
    chmod +x "$EXECUTABLE_DEST"

    # Copy plist file
    echo "Installing LaunchDaemon..."
    cp "$PLIST_FILE" "$PLIST_PATH"
    chmod 644 "$PLIST_PATH"
    chown root:wheel "$PLIST_PATH"

    # Load the service
    echo "Loading service..."
    launchctl load "$PLIST_PATH"

    echo "✓ Service installed and started successfully!"
    echo "  - Service will start automatically on boot"
    echo "  - Logs: $LOG_DIR/systemcheck-api.log"
    echo "  - API available at: http://localhost:8000/api/system-check"
}

uninstall_service() {
    echo "Uninstalling System Check API Service..."

    # Unload service if loaded
    if launchctl list | grep -q "$SERVICE_NAME"; then
        echo "Stopping service..."
        launchctl unload "$PLIST_PATH" 2>/dev/null || true
    fi

    # Remove files
    echo "Removing files..."
    rm -f "$PLIST_PATH"
    rm -f "$EXECUTABLE_DEST"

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
