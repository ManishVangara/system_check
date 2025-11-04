# Quick Start Guide - Option 5 Implementation

## 5-Minute Setup for Testing

### Step 1: Install Dependencies
```bash
pip install fastapi uvicorn requests pyinstaller
```

### Step 2: Build the Client Executable
```bash
python3 build_client_executable.py
```

**Output:** `dist/SystemCheckClient` or `dist/SystemCheckClient.exe`

### Step 3: Create Executables Directory
```bash
mkdir executables

# Copy the built executable
# Windows
copy dist\SystemCheckClient.exe executables\

# macOS/Linux
cp dist/SystemCheckClient executables/
```

### Step 4: Start the Server
```bash
python3 interview_platform_api.py
```

Server will start on http://localhost:8000

### Step 5: Test It!

#### Terminal 1 - Create a Session:
```bash
curl -X POST http://localhost:8000/api/system-check/session \
  -H "Content-Type: application/json" \
  -d '{"candidate_email": "test@example.com", "expiry_minutes": 30}'
```

**Copy the `session_id` and `token` from response**

#### Terminal 2 - Access Web Page:
Open browser: http://localhost:8000/check/{session_id}

#### Terminal 3 - Or Test Client Directly:
```bash
# Dry run (just tests, doesn't submit)
./dist/SystemCheckClient \
  --server http://localhost:8000 \
  --token YOUR_TOKEN_HERE \
  --dry-run

# Real run (submits results)
./dist/SystemCheckClient \
  --server http://localhost:8000 \
  --token YOUR_TOKEN_HERE
```

### Step 6: Check Results
Refresh the browser or:
```bash
curl http://localhost:8000/api/system-check/session/{session_id}
```

---

## Complete Example Workflow

```bash
# 1. Start server in background
python3 interview_platform_api.py &

# 2. Create session and capture response
SESSION=$(curl -s -X POST http://localhost:8000/api/system-check/session \
  -H "Content-Type: application/json" \
  -d '{"candidate_email": "test@example.com"}')

# 3. Extract session_id and token
SESSION_ID=$(echo $SESSION | python3 -c "import sys, json; print(json.load(sys.stdin)['session_id'])")
TOKEN=$(echo $SESSION | python3 -c "import sys, json; print(json.load(sys.stdin)['token'])")

echo "Session ID: $SESSION_ID"
echo "Token: $TOKEN"
echo "URL: http://localhost:8000/check/$SESSION_ID"

# 4. Run system check
./dist/SystemCheckClient --server http://localhost:8000 --token $TOKEN

# 5. Get results
curl http://localhost:8000/api/system-check/session/$SESSION_ID | python3 -m json.tool
```

---

## What You'll See

### 1. Server Output:
```
============================================================
Interview Platform System Check API
============================================================
Executables directory: /path/to/executables
Supported platforms: ['windows', 'macos', 'linux']

API ready!
============================================================
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 2. Client Executable Output:
```
==================================================
System Check Client for Interview Platform
Version: 1.0.0
==================================================

Running system security checks...
--------------------------------------------------
✓ Remote access tools: None detected
✓ RDP session: False
✓ Multiple monitors: False
✓ Multiple keyboards: False
✓ Multiple mice: False
✓ Virtual machine: False
--------------------------------------------------
Overall Status: PASS
--------------------------------------------------

Sending results to server...
✓ Results sent successfully!

==================================================
✓ System check completed successfully!
==================================================

You can now close this window and return to the
interview platform to continue.

Press Enter to exit...
```

### 3. Browser Display:
- Green "✅ Check Complete" message
- All check results displayed
- "✓ Proceed to Interview" button (if PASS)

---

## API Endpoints Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API information |
| POST | `/api/system-check/session` | Create new check session |
| GET | `/api/system-check/session/{id}` | Get session status |
| POST | `/api/system-check/result` | Submit check results (from client) |
| GET | `/api/system-check/download/{platform}` | Download executable |
| GET | `/check/{session_id}` | Candidate web page |
| GET | `/api/admin/sessions` | List all sessions (admin) |

---

## Testing Different Scenarios

### Test a PASS Result:
Just run on a normal computer - should pass all checks.

### Test a FAIL Result:
Run the executable in a VM, or with multiple monitors connected.

### Test Session Expiry:
```bash
# Create session with 1 minute expiry
curl -X POST http://localhost:8000/api/system-check/session \
  -H "Content-Type: application/json" \
  -d '{"candidate_email": "test@example.com", "expiry_minutes": 1}'

# Wait 2 minutes, then try to submit
# Should get "Session expired" error
```

### Test Rate Limiting:
```bash
# Try to create 15 sessions rapidly (limit is 10/minute)
for i in {1..15}; do
  curl -X POST http://localhost:8000/api/system-check/session \
    -H "Content-Type: application/json" \
    -d "{\"candidate_email\": \"test$i@example.com\"}"
done

# Should see "Rate limit exceeded" after 10th request
```

---

## Integration Example

### Python Integration:
```python
import requests

# Your interview platform code
def require_system_check_before_interview(candidate):
    # Create check session
    response = requests.post(
        "http://localhost:8000/api/system-check/session",
        json={
            "candidate_email": candidate.email,
            "interview_id": candidate.interview_id,
            "expiry_minutes": 30
        }
    )
    session = response.json()

    # Send email with link
    send_email(
        to=candidate.email,
        subject="Complete System Check",
        body=f"Please complete your system check: "
             f"http://platform.com/check/{session['session_id']}"
    )

    return session['session_id']

# Later, check if completed
def is_system_check_complete(session_id):
    response = requests.get(
        f"http://localhost:8000/api/system-check/session/{session_id}"
    )
    data = response.json()

    if data['status'] == 'completed':
        return data['results']['status'] == 'PASS'
    return False
```

---

## Next Steps

Once you've tested locally:

1. **Sign the executables** → See `CODE_SIGNING_GUIDE.md`
2. **Deploy to production** → See `OPTION5_DEPLOYMENT.md`
3. **Integrate with your platform** → Use the Python examples above
4. **Set up monitoring** → Add logging and metrics
5. **Switch to database** → Replace in-memory storage

---

## Common Issues

### "Executable not found" error
**Solution:** Make sure executables are in the `executables/` directory relative to the server script.

### "Connection refused" from client
**Solution:** Check server is running and accessible. Try `curl http://localhost:8000/`

### Security warnings when running executable
**Solution:** For testing, this is normal. For production, sign the executable (see CODE_SIGNING_GUIDE.md)

### Session not found
**Solution:** Sessions are stored in memory. Server restart clears them. Use database for persistence.

---

## Architecture Diagram

```
┌──────────────┐
│   Browser    │  1. Visit /check/{session_id}
└──────┬───────┘  2. Download executable
       │          3. Run executable
       │
       ▼
┌─────────────────────────┐
│  FastAPI Server         │
│  (Port 8000)            │
│                         │
│  Routes:                │
│  • Create session       │
│  • Serve web page       │
│  • Host executables     │
│  • Receive results      │
│  • Provide status       │
└─────────┬───────────────┘
          │
          ▼
┌──────────────────────┐
│  Client Executable   │  Runs on candidate's machine
│                      │
│  • Detects remote    │
│    access tools      │
│  • Checks monitors   │
│  • Checks devices    │
│  • Checks VM         │
│  • Sends results     │
└──────────────────────┘
```

---

## File Structure

```
system_check/
├── system_check_client.py          # Client executable source
├── system_check_client.spec        # PyInstaller config
├── interview_platform_api.py       # Server API
├── build_client_executable.py      # Build script
│
├── requirements.txt                # Dependencies
├── requirements-build.txt          # Build dependencies
│
├── executables/                    # Executable hosting
│   ├── SystemCheckClient.exe       # Windows
│   ├── SystemCheckClient           # macOS/Linux
│
├── CODE_SIGNING_GUIDE.md          # How to sign executables
├── OPTION5_DEPLOYMENT.md          # Full deployment guide
└── QUICKSTART_OPTION5.md          # This file
```

---

**Ready to test?** Follow Step 1 above! 🚀
