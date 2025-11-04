#!/bin/bash
# Build RPM package for RHEL/CentOS/Fedora

set -e

PACKAGE_NAME="systemcheck-api"
VERSION="1.0.0"
RELEASE="1"

echo "======================================"
echo "Building RPM Package for RHEL/CentOS/Fedora"
echo "======================================"

# Check if rpmbuild is installed
if ! command -v rpmbuild &> /dev/null; then
    echo "ERROR: rpmbuild is not installed"
    echo "Install it with: sudo yum install rpm-build (RHEL/CentOS)"
    echo "            or: sudo dnf install rpm-build (Fedora)"
    exit 1
fi

# Build executable
echo ""
echo "Step 1: Building executable with PyInstaller..."
python3 build_executable.py

# Create RPM build structure
echo ""
echo "Step 2: Creating RPM build structure..."
RPM_ROOT="$HOME/rpmbuild"
mkdir -p "$RPM_ROOT"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}

# Create source tarball
echo "Creating source tarball..."
TAR_NAME="${PACKAGE_NAME}-${VERSION}"
mkdir -p "$TAR_NAME/opt/systemcheck-api"
mkdir -p "$TAR_NAME/etc/systemd/system"
cp dist/SystemCheckAPI "$TAR_NAME/opt/systemcheck-api/"
cp systemcheck-api.service "$TAR_NAME/etc/systemd/system/"
tar czf "$RPM_ROOT/SOURCES/${TAR_NAME}.tar.gz" "$TAR_NAME"
rm -rf "$TAR_NAME"

# Create RPM spec file
cat > "$RPM_ROOT/SPECS/${PACKAGE_NAME}.spec" << EOF
Name:           $PACKAGE_NAME
Version:        $VERSION
Release:        $RELEASE%{?dist}
Summary:        System Check API Service

License:        Proprietary
URL:            https://example.com
Source0:        %{name}-%{version}.tar.gz

Requires:       systemd

%description
Provides a REST API for performing system security checks including
remote access detection, hardware monitoring, and virtual machine detection.

%prep
%setup -q

%install
rm -rf %{buildroot}
mkdir -p %{buildroot}/opt/systemcheck-api
mkdir -p %{buildroot}/etc/systemd/system
cp opt/systemcheck-api/SystemCheckAPI %{buildroot}/opt/systemcheck-api/
cp etc/systemd/system/systemcheck-api.service %{buildroot}/etc/systemd/system/

%files
%attr(0755,root,root) /opt/systemcheck-api/SystemCheckAPI
%attr(0644,root,root) /etc/systemd/system/systemcheck-api.service

%post
systemctl daemon-reload
systemctl enable systemcheck-api.service
systemctl start systemcheck-api.service
echo "System Check API installed and started successfully"
echo "API available at: http://localhost:8000/api/system-check"

%preun
systemctl stop systemcheck-api.service 2>/dev/null || true
systemctl disable systemcheck-api.service 2>/dev/null || true

%postun
systemctl daemon-reload

%changelog
* $(date +'%a %b %d %Y') Your Name <your@email.com> - $VERSION-$RELEASE
- Initial package release
EOF

# Build RPM
echo ""
echo "Step 3: Building RPM package..."
rpmbuild -ba "$RPM_ROOT/SPECS/${PACKAGE_NAME}.spec"

# Copy to installers directory
echo ""
echo "Copying RPM to installers directory..."
mkdir -p installers
cp "$RPM_ROOT/RPMS/x86_64/${PACKAGE_NAME}-${VERSION}-${RELEASE}".*.rpm installers/ 2>/dev/null || \
cp "$RPM_ROOT/RPMS/noarch/${PACKAGE_NAME}-${VERSION}-${RELEASE}".*.rpm installers/ 2>/dev/null || true

echo ""
echo "======================================"
echo "Build completed successfully!"
echo "======================================"
echo ""
echo "RPM package created in: installers/"
echo ""
echo "To install on RHEL/CentOS/Fedora systems:"
echo "  sudo rpm -ivh ${PACKAGE_NAME}-${VERSION}-${RELEASE}.*.rpm"
echo ""
echo "To uninstall:"
echo "  sudo rpm -e $PACKAGE_NAME"
echo ""
