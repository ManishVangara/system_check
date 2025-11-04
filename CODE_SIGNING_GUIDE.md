# Code Signing Guide for System Check Executable

## Why Code Signing is Important

When users download and run executables from the internet, operating systems show scary warnings:
- **Windows**: "Windows protected your PC - Unknown publisher"
- **macOS**: "Cannot be opened because it is from an unidentified developer"
- **SmartScreen**: Blocks downloads from unknown publishers

**Code signing solves this by:**
- Proving the software comes from you (verified identity)
- Showing the file hasn't been tampered with
- Reducing security warnings
- Building user trust
- Required for enterprise deployment

---

## Overview: Code Signing by Platform

| Platform | Certificate Type | Cost | Validation Time | Validity Period |
|----------|-----------------|------|-----------------|-----------------|
| Windows | EV Code Signing | $300-$500/year | 3-7 days | 1-3 years |
| macOS | Apple Developer | $99/year | Instant (if Apple ID) | 1 year |
| Linux | Not required | Free (self-sign) | Instant | Custom |

---

## 1. Windows Code Signing

### Option A: EV Code Signing Certificate (Recommended)

**What is EV?**
- Extended Validation (EV) certificates provide highest trust
- Requires physical USB token (can't be exported - more secure)
- **Immediate SmartScreen reputation** (no warnings from day 1)
- Required for kernel-mode drivers

**Providers:**
- **DigiCert** (most popular): $474/year
- **Sectigo** (formerly Comodo): $474/year
- **SSL.com**: $299/year
- **Entrust**: $599/year

**Requirements:**
- Registered business (LLC, Corporation, etc.)
- DUNS number (free from Dun & Bradstreet)
- Business documents (articles of incorporation, business license)
- Phone verification
- Physical address verification

**Process:**
1. **Register your business** (if not already)
   - LLC/Corporation in your state
   - Get DUNS number: https://www.dnb.com/duns-number.html (free, 30 days)

2. **Purchase EV certificate** from provider
   - Choose "EV Code Signing Certificate"
   - Submit business documents
   - Complete phone verification

3. **Receive USB token** (3-7 business days)
   - SafeNet or YubiKey token
   - Contains private key (never leaves token)
   - Keep it secure!

4. **Install certificate and tools**
   ```cmd
   # Windows SDK includes signtool.exe
   # Download from: https://developer.microsoft.com/windows/downloads/windows-sdk/
   ```

5. **Sign your executable**
   ```cmd
   # Basic signing
   signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a "SystemCheckAPI.exe"

   # With specific certificate
   signtool sign /f "MyCert.pfx" /p "password" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "SystemCheckAPI.exe"

   # With USB token
   signtool sign /n "Your Company Name" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "SystemCheckAPI.exe"
   ```

6. **Verify signature**
   ```cmd
   signtool verify /pa "SystemCheckAPI.exe"
   ```

---

### Option B: Standard Code Signing Certificate

**Difference from EV:**
- Standard certificate = $100-$200/year (cheaper)
- Software file (PFX) instead of USB token
- **Requires SmartScreen reputation building** (takes weeks/months)
- Downloads will show warnings until reputation is built

**When to use:**
- Budget constraints
- Low download volume
- Internal use only
- Testing before EV purchase

**Same providers as EV**, same process but:
- Less verification required
- No physical token
- Get PFX file via email/download

---

### Windows Signing Script

Create `sign_windows.bat`:
```batch
@echo off
REM Windows Code Signing Script

set SIGNTOOL="C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\signtool.exe"
set TIMESTAMP_SERVER=http://timestamp.digicert.com
set EXECUTABLE=%1

if "%EXECUTABLE%"=="" (
    echo Usage: sign_windows.bat ^<executable^>
    exit /b 1
)

echo Signing %EXECUTABLE%...

REM Sign with USB token (EV certificate)
%SIGNTOOL% sign ^
    /n "Your Company Name" ^
    /fd SHA256 ^
    /tr %TIMESTAMP_SERVER% ^
    /td SHA256 ^
    /v ^
    %EXECUTABLE%

if %errorlevel% neq 0 (
    echo ERROR: Signing failed
    exit /b 1
)

echo Verifying signature...
%SIGNTOOL% verify /pa /v %EXECUTABLE%

if %errorlevel% neq 0 (
    echo ERROR: Verification failed
    exit /b 1
)

echo SUCCESS: %EXECUTABLE% signed and verified
```

---

## 2. macOS Code Signing

### Requirements:
- **Apple Developer Account**: $99/year
- **macOS machine** (for signing)
- **Xcode Command Line Tools**

### Step-by-Step Process:

#### 1. Join Apple Developer Program
- Visit: https://developer.apple.com/programs/
- Enroll as Individual ($99/year) or Organization ($99/year)
- Organization requires DUNS number

#### 2. Create Certificates
```bash
# Install Xcode Command Line Tools
xcode-select --install

# List available signing identities
security find-identity -v -p codesigning

# If no identity, create one in Xcode:
# Xcode → Preferences → Accounts → Manage Certificates → + → Developer ID Application
```

#### 3. Sign Your Application
```bash
# Sign the executable
codesign --sign "Developer ID Application: Your Name (TEAM_ID)" \
         --timestamp \
         --options runtime \
         --force \
         SystemCheckAPI

# Verify signature
codesign --verify --verbose SystemCheckAPI

# Check signature details
codesign -dv SystemCheckAPI
```

#### 4. Notarize with Apple (Required for macOS 10.15+)

Notarization proves your app is malware-free.

```bash
# Create app-specific password at appleid.apple.com
# Store credentials
xcrun notarytool store-credentials "notary-profile" \
    --apple-id "your@email.com" \
    --team-id "YOUR_TEAM_ID" \
    --password "app-specific-password"

# Create ZIP for notarization
ditto -c -k --keepParent SystemCheckAPI SystemCheckAPI.zip

# Submit for notarization
xcrun notarytool submit SystemCheckAPI.zip \
    --keychain-profile "notary-profile" \
    --wait

# If successful, staple the notarization ticket
xcrun stapler staple SystemCheckAPI

# Verify notarization
spctl -a -vv -t install SystemCheckAPI
```

---

### macOS Signing Script

Create `sign_macos.sh`:
```bash
#!/bin/bash
# macOS Code Signing and Notarization Script

set -e

EXECUTABLE="$1"
SIGNING_IDENTITY="Developer ID Application: Your Name (TEAM_ID)"
NOTARY_PROFILE="notary-profile"

if [ -z "$EXECUTABLE" ]; then
    echo "Usage: $0 <executable>"
    exit 1
fi

echo "=== Signing $EXECUTABLE ==="
codesign --sign "$SIGNING_IDENTITY" \
         --timestamp \
         --options runtime \
         --force \
         "$EXECUTABLE"

echo "=== Verifying signature ==="
codesign --verify --verbose "$EXECUTABLE"

echo "=== Creating ZIP for notarization ==="
ZIP_FILE="${EXECUTABLE}.zip"
ditto -c -k --keepParent "$EXECUTABLE" "$ZIP_FILE"

echo "=== Submitting for notarization ==="
xcrun notarytool submit "$ZIP_FILE" \
    --keychain-profile "$NOTARY_PROFILE" \
    --wait

echo "=== Stapling notarization ticket ==="
xcrun stapler staple "$EXECUTABLE"

echo "=== Verifying notarization ==="
spctl -a -vv -t install "$EXECUTABLE"

echo "=== SUCCESS ==="
rm "$ZIP_FILE"
```

---

## 3. Linux Code Signing

**Good news:** Linux doesn't require code signing for most use cases!

However, you can still sign binaries for integrity verification:

### Option A: GPG Signing (Most Common)

```bash
# Generate GPG key (if you don't have one)
gpg --full-generate-key

# Sign the executable
gpg --detach-sign --armor SystemCheckAPI

# Creates SystemCheckAPI.asc signature file
# Distribute both files together

# Users verify with:
gpg --verify SystemCheckAPI.asc SystemCheckAPI
```

### Option B: Self-Signed Certificate

```bash
# Create certificate
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

# Sign binary (creates signature)
openssl dgst -sha256 -sign key.pem -out SystemCheckAPI.sig SystemCheckAPI

# Verify
openssl dgst -sha256 -verify <(openssl x509 -in cert.pem -pubkey -noout) \
    -signature SystemCheckAPI.sig SystemCheckAPI
```

---

## 4. Automated Signing in CI/CD

### GitHub Actions Example

`.github/workflows/build-and-sign.yml`:
```yaml
name: Build and Sign Executables

on:
  push:
    tags:
      - 'v*'

jobs:
  build-windows:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements-build.txt

      - name: Build executable
        run: python build_executable.py

      - name: Sign executable
        env:
          CERTIFICATE: ${{ secrets.WINDOWS_CERTIFICATE_BASE64 }}
          CERTIFICATE_PASSWORD: ${{ secrets.CERTIFICATE_PASSWORD }}
        run: |
          # Decode certificate
          echo $env:CERTIFICATE | base64 -d > cert.pfx

          # Sign
          signtool sign /f cert.pfx /p $env:CERTIFICATE_PASSWORD `
            /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 `
            dist\SystemCheckAPI.exe

          # Clean up
          del cert.pfx

      - name: Upload artifact
        uses: actions/upload-artifact@v3
        with:
          name: windows-signed
          path: dist/SystemCheckAPI.exe

  build-macos:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements-build.txt

      - name: Build executable
        run: python build_executable.py

      - name: Import certificate
        env:
          CERTIFICATE: ${{ secrets.MACOS_CERTIFICATE_BASE64 }}
          CERTIFICATE_PASSWORD: ${{ secrets.CERTIFICATE_PASSWORD }}
        run: |
          # Create keychain
          security create-keychain -p actions temp.keychain
          security default-keychain -s temp.keychain
          security unlock-keychain -p actions temp.keychain

          # Import certificate
          echo $CERTIFICATE | base64 --decode > cert.p12
          security import cert.p12 -k temp.keychain -P $CERTIFICATE_PASSWORD -T /usr/bin/codesign
          security set-key-partition-list -S apple-tool:,apple: -s -k actions temp.keychain

          rm cert.p12

      - name: Sign and notarize
        env:
          APPLE_ID: ${{ secrets.APPLE_ID }}
          APPLE_PASSWORD: ${{ secrets.APPLE_APP_PASSWORD }}
          TEAM_ID: ${{ secrets.TEAM_ID }}
        run: |
          codesign --sign "Developer ID Application" --timestamp --options runtime dist/SystemCheckAPI

          ditto -c -k --keepParent dist/SystemCheckAPI SystemCheckAPI.zip

          xcrun notarytool submit SystemCheckAPI.zip \
            --apple-id "$APPLE_ID" \
            --password "$APPLE_PASSWORD" \
            --team-id "$TEAM_ID" \
            --wait

          xcrun stapler staple dist/SystemCheckAPI

      - name: Upload artifact
        uses: actions/upload-artifact@v3
        with:
          name: macos-signed
          path: dist/SystemCheckAPI
```

---

## 5. Cost Summary

### Production Setup (Recommended)
| Item | Cost | Notes |
|------|------|-------|
| Windows EV Code Signing | $300-$500/year | No SmartScreen warnings |
| Apple Developer Account | $99/year | Required for macOS signing |
| Linux | $0 | GPG signing (free) |
| **Total Year 1** | **$400-$600** | |
| **Total Year 2+** | **$400-$600/year** | Renewals |

### Budget Option
| Item | Cost | Notes |
|------|------|-------|
| Windows Standard Code Signing | $100-$200/year | SmartScreen warnings initially |
| Apple Developer Account | $99/year | Required for macOS |
| Linux | $0 | GPG signing |
| **Total Year 1** | **$200-$300** | |

### Internal/Testing Only
| Item | Cost | Notes |
|------|------|-------|
| Self-signed certificates | $0 | Warnings on all platforms |
| Manual security exceptions | $0 | IT can whitelist |

---

## 6. Quick Start Checklist

### Before Launch (4-6 weeks):
- [ ] Register business (if EV certificate needed)
- [ ] Get DUNS number (if EV - takes 30 days)
- [ ] Purchase Windows code signing certificate
- [ ] Enroll in Apple Developer Program
- [ ] Set up signing process in build pipeline

### For Each Release:
- [ ] Build executables with PyInstaller
- [ ] Sign Windows executable
- [ ] Sign and notarize macOS executable
- [ ] (Optional) GPG sign Linux binary
- [ ] Test on clean machines
- [ ] Verify no security warnings
- [ ] Upload to distribution server

---

## 7. Testing Signed Executables

### Windows:
```cmd
# Check signature
signtool verify /pa SystemCheckAPI.exe

# View certificate details
signtool verify /v /pa SystemCheckAPI.exe

# Test SmartScreen (download and run)
# Should show your company name, no warnings
```

### macOS:
```bash
# Verify signature
codesign --verify --verbose SystemCheckAPI

# Check notarization
spctl -a -vv -t install SystemCheckAPI

# View certificate
codesign -dv SystemCheckAPI
```

### User Testing:
- Download on fresh machine (not dev machine)
- Run executable
- Should show your company name
- Minimal or no security warnings

---

## 8. Troubleshooting

### Windows: "The specified timestamp server could not be reached"
- **Solution**: Try alternate timestamp servers:
  ```
  http://timestamp.digicert.com
  http://timestamp.sectigo.com
  http://timestamp.globalsign.com/tsa/r6advanced1
  ```

### macOS: Notarization fails with "Invalid bundle structure"
- **Solution**: Use `--options runtime` when signing
- Ensure all libraries are also signed

### SmartScreen still showing warnings (Standard cert)
- **Solution**: This is normal! Build reputation by:
  - Having 50+ downloads without issues
  - Waiting 2-4 weeks
  - Getting good feedback/ratings
  - OR upgrade to EV certificate

### "Certificate not trusted" on macOS
- **Solution**: Ensure using "Developer ID Application" cert, not "Mac App Distribution"
- Notarize the app

---

## 9. Resources

### Certificate Providers:
- **DigiCert**: https://www.digicert.com/signing/code-signing-certificates
- **Sectigo**: https://sectigo.com/ssl-certificates-tls/code-signing
- **SSL.com**: https://www.ssl.com/certificates/code-signing/

### Documentation:
- **Microsoft SignTool**: https://docs.microsoft.com/en-us/windows/win32/seccrypto/signtool
- **Apple Code Signing**: https://developer.apple.com/support/code-signing/
- **Apple Notarization**: https://developer.apple.com/documentation/security/notarizing_macos_software_before_distribution

### Tools:
- **Windows SDK**: https://developer.microsoft.com/windows/downloads/windows-sdk/
- **Xcode**: https://developer.apple.com/xcode/

---

## 10. Recommendations

### For Your Interview Platform (Option 5):

1. **Start with self-signed** for testing/development
2. **Inform candidates** to expect security warnings during beta
3. **Purchase EV certificate** before production launch
4. **Enroll in Apple Developer** immediately (no waiting period)
5. **Automate signing** in your build process

### Timeline:
- **Week 1-2**: Development with self-signed certificates
- **Week 3**: Purchase certificates, start verification process
- **Week 4-5**: Receive certificates, integrate into build
- **Week 6**: Test signed executables with real users
- **Week 7+**: Production release with signed executables

---

Would you like me to create automated signing scripts for your build process?
