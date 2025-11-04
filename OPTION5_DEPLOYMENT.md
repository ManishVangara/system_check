# Option 5 Deployment Guide: Web App + On-Demand Executable

## Architecture Overview

```
┌─────────────┐
│  Candidate  │
│   Browser   │
└──────┬──────┘
       │ 1. Visit check URL
       │
       ▼
┌─────────────────────────────────┐
│  Interview Platform Server      │
│  (interview_platform_api.py)    │
│                                 │
│  • Creates check session        │
│  • Generates unique token       │
│  • Serves web page              │
│  • Hosts executables            │
└────────┬────────────────────────┘
         │ 2. Downloads executable
         │
         ▼
┌──────────────────────┐
│  Client Machine      │
│  SystemCheckClient   │
│                      │
│  • Runs checks       │
│  • Sends results     │
└──────────────────────┘
         │ 3. Submits results
         │
         ▼
┌─────────────────────────────────┐
│  Interview Platform Server      │
│  • Receives results             │
│  • Updates session              │
│  • Web page polls & updates     │
└─────────────────────────────────┘
```

---

## Components

### 1. **Server-Side API** (`interview_platform_api.py`)
- FastAPI application
- Manages check sessions
- Serves executables for download
- Receives results from client
- Provides candidate-facing web interface

### 2. **Client Executable** (`system_check_client.py`)
- Standalone executable (Windows/macOS/Linux)
- Accepts server URL and token via command line
- Runs system security checks
- Sends results back to server
- One-time use (exits after completion)

### 3. **Web Interface** (Embedded in server API)
- Candidate-facing page
- Download buttons for each platform
- Real-time status updates
- Results display

---

## Setup Instructions

### Prerequisites

- Python 3.8+
- pip package manager
- Internet connection
- (Optional) Code signing certificates

### Step 1: Install Dependencies

```bash
# Install Python dependencies
pip install -r requirements.txt
pip install -r requirements-build.txt
```

### Step 2: Build Client Executables

Build executables for all platforms you want to support:

```bash
# Build for current platform
python3 build_client_executable.py
```

**Platform-Specific Builds:**

#### Windows (on Windows machine):
```cmd
python build_client_executable.py
# Output: dist/SystemCheckClient.exe
```

#### macOS (on Mac):
```bash
python3 build_client_executable.py
# Output: dist/SystemCheckClient
```

#### Linux (on Linux machine):
```bash
python3 build_client_executable.py
# Output: dist/SystemCheckClient
```

### Step 3: (Recommended) Sign Executables

See `CODE_SIGNING_GUIDE.md` for detailed instructions.

**Quick signing commands:**

```bash
# Windows (with EV certificate)
signtool sign /n "Your Company" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 dist/SystemCheckClient.exe

# macOS (with Apple Developer certificate)
codesign --sign "Developer ID Application: Your Name" --timestamp --options runtime dist/SystemCheckClient
xcrun notarytool submit dist/SystemCheckClient.zip --keychain-profile "notary-profile" --wait
xcrun stapler staple dist/SystemCheckClient

# Linux (GPG signing - optional)
gpg --detach-sign --armor dist/SystemCheckClient
```

### Step 4: Deploy Executables to Server

```bash
# Create executables directory on server
mkdir -p executables

# Copy built and signed executables
# Windows executable
cp dist/SystemCheckClient.exe executables/SystemCheckClient.exe

# macOS executable
cp dist/SystemCheckClient executables/SystemCheckClient.macos

# Linux executable
cp dist/SystemCheckClient executables/SystemCheckClient.linux

# Update server configuration to match filenames
```

**Server Directory Structure:**
```
interview_platform/
├── interview_platform_api.py
├── executables/
│   ├── SystemCheckClient.exe      # Windows
│   ├── SystemCheckClient           # macOS (rename to match)
│   └── SystemCheckClient           # Linux (rename to match)
├── requirements.txt
└── .env
```

### Step 5: Configure Server

**Option A: Environment Variables**

Create `.env` file:
```bash
# Server configuration
HOST=0.0.0.0
PORT=8000

# CORS configuration (production)
ALLOWED_ORIGINS=https://yourinterviewplatform.com,https://app.yourinterviewplatform.com

# Session configuration
DEFAULT_SESSION_EXPIRY_MINUTES=30
MAX_SESSION_EXPIRY_MINUTES=120

# Rate limiting
RATE_LIMIT_REQUESTS_PER_MINUTE=10

# Executables
EXECUTABLES_DIR=./executables
```

**Option B: Hardcode in `interview_platform_api.py`**

Update configuration section:
```python
# Configuration
EXECUTABLES_DIR = Path("/var/www/interview-platform/executables")
ALLOWED_ORIGINS = ["https://yourinterviewplatform.com"]
```

### Step 6: Start Server

```bash
# Development
python3 interview_platform_api.py

# Production (with Gunicorn)
gunicorn interview_platform_api:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --timeout 120
```

### Step 7: Test the System

#### Create a test session:
```bash
curl -X POST http://localhost:8000/api/system-check/session \
  -H "Content-Type: application/json" \
  -d '{
    "candidate_email": "test@example.com",
    "interview_id": "INT-123",
    "expiry_minutes": 30
  }'
```

**Response:**
```json
{
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "token": "super-secret-token-xyz",
  "candidate_email": "test@example.com",
  "interview_id": "INT-123",
  "created_at": "2024-11-04T12:00:00Z",
  "expires_at": "2024-11-04T12:30:00Z",
  "status": "pending"
}
```

#### Access candidate page:
```
http://localhost:8000/check/a1b2c3d4-e5f6-7890-abcd-ef1234567890
```

#### Test client executable locally:
```bash
# Dry run (doesn't send to server)
./dist/SystemCheckClient \
  --server http://localhost:8000 \
  --token super-secret-token-xyz \
  --dry-run

# Real run (sends to server)
./dist/SystemCheckClient \
  --server http://localhost:8000 \
  --token super-secret-token-xyz
```

---

## Integration with Your Interview Platform

### Flow Diagram

```
1. Candidate schedules interview
   ↓
2. Interview platform creates system check session
   POST /api/system-check/session
   ↓
3. Send email to candidate with check URL
   "Please complete system check: https://platform.com/check/{session_id}"
   ↓
4. Candidate clicks link, opens browser
   GET /check/{session_id}
   ↓
5. Candidate downloads executable for their OS
   GET /api/system-check/download/{platform}
   ↓
6. Candidate runs executable
   Executable runs with: --server https://platform.com --token {token}
   ↓
7. Executable sends results to server
   POST /api/system-check/result
   ↓
8. Web page polls for completion (JavaScript)
   GET /api/system-check/session/{session_id}
   ↓
9. Results displayed, candidate proceeds to interview
```

### Example Integration Code

#### Creating a Session (Python)

```python
import requests

def create_system_check_for_candidate(candidate_email, interview_id):
    """Create a system check session for a candidate"""
    response = requests.post(
        "https://yourplatform.com/api/system-check/session",
        json={
            "candidate_email": candidate_email,
            "interview_id": interview_id,
            "expiry_minutes": 30
        }
    )

    if response.status_code == 200:
        session = response.json()

        # Send email to candidate
        check_url = f"https://yourplatform.com/check/{session['session_id']}"
        send_email(
            to=candidate_email,
            subject="Complete Your System Check",
            body=f"Please complete your system check: {check_url}"
        )

        return session
    else:
        raise Exception(f"Failed to create session: {response.text}")
```

#### Checking Session Status (Python)

```python
def get_check_results(session_id):
    """Get the results of a system check"""
    response = requests.get(
        f"https://yourplatform.com/api/system-check/session/{session_id}"
    )

    if response.status_code == 200:
        data = response.json()

        if data['status'] == 'completed':
            results = data['results']

            # Check if passed
            if results['status'] == 'PASS':
                print("✓ Candidate passed security check")
                return True
            else:
                print("✗ Candidate failed security check")
                print(f"  Issues: {results}")
                return False
        elif data['status'] == 'pending':
            print("⏳ Check still pending")
            return None
        elif data['status'] == 'expired':
            print("⏰ Check session expired")
            return False
```

#### JavaScript Integration

```javascript
// Create session from frontend
async function createSystemCheck(candidateEmail, interviewId) {
  const response = await fetch('/api/system-check/session', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      candidate_email: candidateEmail,
      interview_id: interviewId,
      expiry_minutes: 30
    })
  });

  const session = await response.json();

  // Redirect to check page
  window.location.href = `/check/${session.session_id}`;
}

// Poll for results
async function pollCheckStatus(sessionId) {
  const interval = setInterval(async () => {
    const response = await fetch(`/api/system-check/session/${sessionId}`);
    const data = await response.json();

    if (data.status === 'completed') {
      clearInterval(interval);
      displayResults(data.results);

      if (data.results.status === 'PASS') {
        enableInterviewButton();
      }
    } else if (data.status === 'expired') {
      clearInterval(interval);
      showExpiredMessage();
    }
  }, 3000); // Poll every 3 seconds
}
```

---

## Production Deployment

### Using Docker

**Dockerfile:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY interview_platform_api.py .
COPY executables/ executables/

# Expose port
EXPOSE 8000

# Run server
CMD ["uvicorn", "interview_platform_api:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Build and run:**
```bash
docker build -t interview-platform-check .
docker run -p 8000:8000 -v $(pwd)/executables:/app/executables interview-platform-check
```

### Using systemd (Linux Server)

**Service file:** `/etc/systemd/system/interview-check-api.service`
```ini
[Unit]
Description=Interview Platform System Check API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/interview-platform
ExecStart=/usr/bin/gunicorn interview_platform_api:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --timeout 120
Restart=always

[Install]
WantedBy=multi-user.target
```

**Enable and start:**
```bash
sudo systemctl enable interview-check-api
sudo systemctl start interview-check-api
sudo systemctl status interview-check-api
```

### Nginx Reverse Proxy

**Configuration:** `/etc/nginx/sites-available/interview-platform`
```nginx
server {
    listen 80;
    server_name yourplatform.com;

    location /api/system-check/ {
        proxy_pass http://localhost:8000/api/system-check/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /check/ {
        proxy_pass http://localhost:8000/check/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## Security Considerations

### 1. **Token Security**
- Tokens are generated using `secrets.token_urlsafe(32)` (256 bits)
- Single-use tokens
- Expire after configured time (default 30 minutes)
- Not reusable after submission

### 2. **Rate Limiting**
- Built-in rate limiting per IP address
- Default: 10 requests per 60 seconds for session creation
- Default: 20 requests per 60 seconds for result submission
- Adjust in code based on your needs

### 3. **CORS Configuration**
```python
# Production: Restrict to your domains only
ALLOWED_ORIGINS = [
    "https://yourplatform.com",
    "https://app.yourplatform.com"
]

# Update in interview_platform_api.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,  # Not ["*"]
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

### 4. **HTTPS Only**
- **Always use HTTPS in production**
- Sensitive data (tokens, results) must be encrypted in transit
- Use Let's Encrypt for free SSL certificates

### 5. **Executable Security**
- **Code sign all executables** (see CODE_SIGNING_GUIDE.md)
- Keep executables up to date
- Version tracking via `client_version` field

### 6. **Data Storage**
- Current implementation uses in-memory storage
- **Production: Use database** (PostgreSQL, MySQL, MongoDB)
- Implement data retention policies
- Regular cleanup of expired sessions

### 7. **Input Validation**
- All inputs validated via Pydantic models
- Email validation
- Token format validation
- Results structure validation

---

## Database Integration (Recommended for Production)

Replace in-memory storage with a database:

### PostgreSQL Example

**Install:**
```bash
pip install sqlalchemy psycopg2-binary
```

**Database schema:**
```sql
CREATE TABLE check_sessions (
    session_id UUID PRIMARY KEY,
    token VARCHAR(64) UNIQUE NOT NULL,
    candidate_email VARCHAR(255) NOT NULL,
    interview_id VARCHAR(100),
    created_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    status VARCHAR(20) NOT NULL,
    results JSONB,
    client_version VARCHAR(20),
    submitted_at TIMESTAMP
);

CREATE INDEX idx_token ON check_sessions(token);
CREATE INDEX idx_status ON check_sessions(status);
CREATE INDEX idx_expires_at ON check_sessions(expires_at);
```

**Update `interview_platform_api.py`:**
```python
from sqlalchemy import create_engine, Column, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import UUID
import uuid

DATABASE_URL = "postgresql://user:password@localhost/interview_platform"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class CheckSessionDB(Base):
    __tablename__ = "check_sessions"

    session_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token = Column(String(64), unique=True, nullable=False)
    candidate_email = Column(String(255), nullable=False)
    # ... other fields

# Replace in-memory storage with database queries
```

---

## Monitoring and Logging

### Add Logging

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('interview_check_api.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Use in endpoints
@app.post("/api/system-check/session")
async def create_check_session(request: CreateSessionRequest):
    logger.info(f"Creating session for {request.candidate_email}")
    # ...
```

### Metrics to Track

- Sessions created per day
- Success rate (PASS vs FAIL)
- Average completion time
- Platform distribution (Windows/Mac/Linux)
- Common failure reasons
- Session expiry rate

### Health Check Endpoint

```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "sessions_active": len([s for s in sessions.values() if s.status == "pending"]),
        "sessions_completed": len([s for s in sessions.values() if s.status == "completed"])
    }
```

---

## Troubleshooting

### Issue: Executable won't run / Security warnings

**Solution:**
- Sign the executable (see CODE_SIGNING_GUIDE.md)
- For testing: Instruct users to bypass security warnings
- Windows: Right-click → Properties → Unblock
- macOS: System Preferences → Security → Allow

### Issue: Can't connect to server

**Solution:**
- Check firewall settings
- Ensure server is accessible from internet
- Test with: `curl https://yourplatform.com/health`
- Check CORS settings

### Issue: Sessions expiring too quickly

**Solution:**
- Increase `expiry_minutes` when creating session
- Default is 30 minutes, max is 120 minutes
- Consider candidate's time zone and download speed

### Issue: Results not updating in web page

**Solution:**
- Check browser console for errors
- Ensure polling is working (every 3 seconds)
- Check network tab for API calls
- Verify session_id matches

### Issue: Database filling up

**Solution:**
- Implement cleanup job for old sessions
- Add data retention policy
- Archive completed sessions after 30 days

---

## FAQ

**Q: Do candidates need to install anything permanently?**
A: No, the executable is one-time use only. It runs, submits results, and exits.

**Q: What if a candidate has multiple computers?**
A: They should run the check on the computer they'll use for the interview.

**Q: How long is the check valid?**
A: Sessions expire after 30 minutes by default (configurable). Results are stored until you delete them.

**Q: Can candidates retake the check?**
A: Yes, create a new session with a new token.

**Q: What platforms are supported?**
A: Windows 10+, macOS 10.13+, Linux (most distributions)

**Q: How do I update the checks?**
A: Modify `system_check_client.py`, rebuild executables, sign them, and deploy to server.

**Q: Is this GDPR compliant?**
A: You'll need to add privacy policy, data retention, and consent mechanisms. Current implementation stores minimal data.

---

## Next Steps

1. ✅ **Test locally** with the provided commands
2. ✅ **Build executables** for all platforms
3. ✅ **Sign executables** (see CODE_SIGNING_GUIDE.md)
4. ✅ **Deploy to production server**
5. ✅ **Integrate with your interview platform**
6. ✅ **Test end-to-end flow** with real candidates
7. ✅ **Set up monitoring and logging**
8. ✅ **Implement database storage**
9. ✅ **Add privacy policy and terms**

---

## Support

For issues or questions:
- Check logs: `interview_check_api.log`
- Test health endpoint: `curl https://yourplatform.com/health`
- Review session status: `GET /api/admin/sessions`
- Check executable works: `./SystemCheckClient --help`

---

**Version:** 1.0.0
**Last Updated:** 2024-11-04
**Option:** 5 - Web App + On-Demand Executable
