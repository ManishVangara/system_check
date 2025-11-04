#!/usr/bin/env python3
"""
Interview Platform API - Server-side component for Option 5
Manages system check sessions and receives results from client executables
"""

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import secrets
import uuid
import os
from pathlib import Path
from collections import defaultdict
import time

# Initialize FastAPI
app = FastAPI(title="Interview Platform System Check API")

# CORS configuration (adjust for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------------------------
# Data Models
# ----------------------------------------------
class CheckSession(BaseModel):
    """Model for a system check session"""
    session_id: str
    token: str
    candidate_email: str
    interview_id: Optional[str] = None
    created_at: datetime
    expires_at: datetime
    status: str = "pending"  # pending, completed, expired, failed
    results: Optional[Dict[str, Any]] = None
    client_version: Optional[str] = None
    submitted_at: Optional[datetime] = None

class CreateSessionRequest(BaseModel):
    """Request to create a new check session"""
    candidate_email: str
    interview_id: Optional[str] = None
    expiry_minutes: int = Field(default=30, ge=5, le=120)

class SubmitResultsRequest(BaseModel):
    """Request from client executable with check results"""
    token: str
    results: Dict[str, Any]
    client_version: str

class SessionStatusResponse(BaseModel):
    """Response for session status queries"""
    session_id: str
    status: str
    results: Optional[Dict[str, Any]] = None
    message: str

# ----------------------------------------------
# In-Memory Storage (Replace with database in production!)
# ----------------------------------------------
sessions: Dict[str, CheckSession] = {}
sessions_by_token: Dict[str, str] = {}  # token -> session_id mapping

# Rate limiting storage
rate_limit_store: Dict[str, List[float]] = defaultdict(list)

# ----------------------------------------------
# Configuration
# ----------------------------------------------
EXECUTABLES_DIR = Path("executables")
EXECUTABLES_DIR.mkdir(exist_ok=True)

# Supported platforms
PLATFORM_EXECUTABLES = {
    "windows": "SystemCheckClient.exe",
    "macos": "SystemCheckClient",
    "linux": "SystemCheckClient"
}

# ----------------------------------------------
# Helper Functions
# ----------------------------------------------
def generate_token() -> str:
    """Generate a secure random token"""
    return secrets.token_urlsafe(32)

def cleanup_expired_sessions():
    """Remove expired sessions from storage"""
    now = datetime.utcnow()
    expired_sessions = [
        sid for sid, session in sessions.items()
        if session.expires_at < now and session.status == "pending"
    ]
    for sid in expired_sessions:
        session = sessions[sid]
        sessions_by_token.pop(session.token, None)
        sessions.pop(sid)
        session.status = "expired"

def rate_limit_check(identifier: str, max_requests: int = 10, window_seconds: int = 60) -> bool:
    """Simple rate limiting. Returns True if rate limit exceeded."""
    now = time.time()
    # Clean old entries
    rate_limit_store[identifier] = [
        timestamp for timestamp in rate_limit_store[identifier]
        if now - timestamp < window_seconds
    ]
    # Check limit
    if len(rate_limit_store[identifier]) >= max_requests:
        return True
    # Add new entry
    rate_limit_store[identifier].append(now)
    return False

# ----------------------------------------------
# API Endpoints
# ----------------------------------------------

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Interview Platform System Check API",
        "version": "1.0.0",
        "description": "Manages system security checks for interview candidates",
        "endpoints": {
            "create_session": "POST /api/system-check/session",
            "get_session_status": "GET /api/system-check/session/{session_id}",
            "submit_results": "POST /api/system-check/result",
            "download_executable": "GET /api/system-check/download/{platform}",
            "candidate_page": "GET /check/{session_id}"
        }
    }

@app.post("/api/system-check/session", response_model=CheckSession)
async def create_check_session(request: CreateSessionRequest, http_request: Request):
    """
    Create a new system check session for a candidate
    Returns session details including download URL
    """
    # Rate limiting by IP
    client_ip = http_request.client.host
    if rate_limit_check(client_ip, max_requests=10, window_seconds=60):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")

    # Cleanup expired sessions
    cleanup_expired_sessions()

    # Generate session
    session_id = str(uuid.uuid4())
    token = generate_token()
    now = datetime.utcnow()

    session = CheckSession(
        session_id=session_id,
        token=token,
        candidate_email=request.candidate_email,
        interview_id=request.interview_id,
        created_at=now,
        expires_at=now + timedelta(minutes=request.expiry_minutes),
        status="pending"
    )

    # Store session
    sessions[session_id] = session
    sessions_by_token[token] = session_id

    return session

@app.get("/api/system-check/session/{session_id}", response_model=SessionStatusResponse)
async def get_session_status(session_id: str):
    """
    Get the status of a system check session
    Used by web frontend to poll for completion
    """
    cleanup_expired_sessions()

    session = sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Check if expired
    if session.expires_at < datetime.utcnow() and session.status == "pending":
        session.status = "expired"

    return SessionStatusResponse(
        session_id=session.session_id,
        status=session.status,
        results=session.results,
        message=f"Session {session.status}"
    )

@app.post("/api/system-check/result")
async def submit_check_results(request: SubmitResultsRequest, http_request: Request):
    """
    Receive system check results from client executable
    """
    # Rate limiting by IP
    client_ip = http_request.client.host
    if rate_limit_check(f"submit_{client_ip}", max_requests=20, window_seconds=60):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")

    # Find session by token
    session_id = sessions_by_token.get(request.token)
    if not session_id:
        raise HTTPException(status_code=404, detail="Invalid token")

    session = sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Check if expired
    if session.expires_at < datetime.utcnow():
        session.status = "expired"
        raise HTTPException(status_code=410, detail="Session expired")

    # Check if already submitted
    if session.status == "completed":
        raise HTTPException(status_code=409, detail="Results already submitted")

    # Store results
    session.results = request.results
    session.client_version = request.client_version
    session.submitted_at = datetime.utcnow()
    session.status = "completed"

    return {
        "success": True,
        "message": "Results received successfully",
        "session_id": session.session_id
    }

@app.get("/api/system-check/download/{platform}")
async def download_executable(platform: str):
    """
    Download the system check executable for specified platform
    """
    platform = platform.lower()

    if platform not in PLATFORM_EXECUTABLES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid platform. Supported: {list(PLATFORM_EXECUTABLES.keys())}"
        )

    filename = PLATFORM_EXECUTABLES[platform]
    filepath = EXECUTABLES_DIR / filename

    if not filepath.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Executable not found for {platform}. Please contact administrator."
        )

    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="application/octet-stream"
    )

@app.get("/check/{session_id}", response_class=HTMLResponse)
async def candidate_check_page(session_id: str):
    """
    Web page for candidates to download executable and see results
    This is what candidates see in their browser
    """
    session = sessions.get(session_id)
    if not session:
        return HTMLResponse(content="""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Session Not Found</title>
                <style>
                    body { font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px; }
                    .error { background: #fee; border: 1px solid #fcc; padding: 20px; border-radius: 5px; }
                </style>
            </head>
            <body>
                <div class="error">
                    <h2>❌ Session Not Found</h2>
                    <p>The system check session you're looking for doesn't exist or has expired.</p>
                    <p>Please contact support or request a new check link.</p>
                </div>
            </body>
            </html>
        """, status_code=404)

    # Get the HTML template (will create this next)
    html_content = generate_candidate_page_html(session)
    return HTMLResponse(content=html_content)

# ----------------------------------------------
# HTML Generation
# ----------------------------------------------
def generate_candidate_page_html(session: CheckSession) -> str:
    """Generate the HTML page for candidates"""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>System Security Check - Interview Platform</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}

            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
            }}

            .container {{
                background: white;
                border-radius: 12px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                max-width: 600px;
                width: 100%;
                padding: 40px;
            }}

            h1 {{
                color: #333;
                margin-bottom: 10px;
                font-size: 28px;
            }}

            .subtitle {{
                color: #666;
                margin-bottom: 30px;
                font-size: 14px;
            }}

            .status-box {{
                background: #f8f9fa;
                border-left: 4px solid #667eea;
                padding: 20px;
                border-radius: 4px;
                margin-bottom: 30px;
            }}

            .status-box h2 {{
                color: #333;
                font-size: 18px;
                margin-bottom: 10px;
            }}

            .status-box p {{
                color: #666;
                line-height: 1.6;
            }}

            .download-section {{
                margin: 30px 0;
            }}

            .download-buttons {{
                display: flex;
                flex-direction: column;
                gap: 10px;
                margin-top: 15px;
            }}

            .download-btn {{
                display: flex;
                align-items: center;
                justify-content: center;
                gap: 10px;
                padding: 15px 25px;
                border: none;
                border-radius: 6px;
                font-size: 16px;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.3s;
                text-decoration: none;
                color: white;
            }}

            .download-btn.windows {{
                background: #0078d4;
            }}

            .download-btn.windows:hover {{
                background: #106ebe;
            }}

            .download-btn.macos {{
                background: #333;
            }}

            .download-btn.macos:hover {{
                background: #111;
            }}

            .download-btn.linux {{
                background: #dd4814;
            }}

            .download-btn.linux:hover {{
                background: #c23e0f;
            }}

            .instructions {{
                background: #fff9e6;
                border: 1px solid #ffe066;
                padding: 20px;
                border-radius: 6px;
                margin-top: 20px;
            }}

            .instructions h3 {{
                color: #856404;
                margin-bottom: 10px;
                font-size: 16px;
            }}

            .instructions ol {{
                margin-left: 20px;
                color: #856404;
                line-height: 1.8;
            }}

            .loading {{
                text-align: center;
                padding: 30px;
            }}

            .spinner {{
                border: 4px solid #f3f3f3;
                border-top: 4px solid #667eea;
                border-radius: 50%;
                width: 50px;
                height: 50px;
                animation: spin 1s linear infinite;
                margin: 0 auto 20px;
            }}

            @keyframes spin {{
                0% {{ transform: rotate(0deg); }}
                100% {{ transform: rotate(360deg); }}
            }}

            .results {{
                margin-top: 30px;
            }}

            .result-item {{
                display: flex;
                justify-content: space-between;
                padding: 12px;
                border-bottom: 1px solid #eee;
            }}

            .result-item:last-child {{
                border-bottom: none;
            }}

            .result-label {{
                color: #666;
                font-weight: 500;
            }}

            .result-value {{
                color: #333;
                font-weight: 600;
            }}

            .result-value.pass {{
                color: #28a745;
            }}

            .result-value.fail {{
                color: #dc3545;
            }}

            .status-badge {{
                display: inline-block;
                padding: 8px 16px;
                border-radius: 20px;
                font-size: 14px;
                font-weight: 600;
                margin-top: 10px;
            }}

            .status-badge.pending {{
                background: #fff3cd;
                color: #856404;
            }}

            .status-badge.completed {{
                background: #d4edda;
                color: #155724;
            }}

            .status-badge.expired {{
                background: #f8d7da;
                color: #721c24;
            }}

            .security-note {{
                background: #e7f3ff;
                border-left: 4px solid #0078d4;
                padding: 15px;
                margin-top: 20px;
                border-radius: 4px;
                font-size: 13px;
                color: #004085;
            }}

            .button-primary {{
                background: #28a745;
                color: white;
                padding: 15px 30px;
                border: none;
                border-radius: 6px;
                font-size: 16px;
                font-weight: 600;
                cursor: pointer;
                width: 100%;
                margin-top: 20px;
            }}

            .button-primary:hover {{
                background: #218838;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔒 System Security Check</h1>
            <p class="subtitle">Interview Platform</p>

            <div class="status-box">
                <h2>Session Information</h2>
                <p><strong>Candidate:</strong> {session.candidate_email}</p>
                <p><strong>Session ID:</strong> {session.session_id[:8]}...</p>
                <p><strong>Status:</strong> <span class="status-badge {session.status}">{session.status.upper()}</span></p>
            </div>

            <div id="content">
                <div class="download-section">
                    <h2>Step 1: Download System Check Tool</h2>
                    <p>Please download and run the security check tool for your operating system:</p>

                    <div class="download-buttons">
                        <a href="/api/system-check/download/windows" class="download-btn windows" download>
                            🪟 Download for Windows
                        </a>
                        <a href="/api/system-check/download/macos" class="download-btn macos" download>
                            🍎 Download for macOS
                        </a>
                        <a href="/api/system-check/download/linux" class="download-btn linux" download>
                            🐧 Download for Linux
                        </a>
                    </div>

                    <div class="instructions">
                        <h3>📋 Instructions:</h3>
                        <ol>
                            <li>Click the download button for your operating system above</li>
                            <li>Run the downloaded executable</li>
                            <li>Wait for the check to complete (usually 10-30 seconds)</li>
                            <li>This page will automatically update when complete</li>
                        </ol>
                    </div>

                    <div class="security-note">
                        <strong>🔐 Security Note:</strong> This tool checks for remote access software,
                        virtual machines, and multiple monitors/input devices. Your privacy is important -
                        we only collect information necessary for interview security.
                    </div>
                </div>

                <div id="waiting" style="display: none;">
                    <div class="loading">
                        <div class="spinner"></div>
                        <h3>Waiting for system check to complete...</h3>
                        <p>Please run the downloaded executable if you haven't already.</p>
                    </div>
                </div>

                <div id="results" style="display: none;">
                    <!-- Results will be populated by JavaScript -->
                </div>
            </div>
        </div>

        <script>
            const sessionId = '{session.session_id}';
            let pollInterval;

            // Start polling when user clicks a download button
            document.querySelectorAll('.download-btn').forEach(btn => {{
                btn.addEventListener('click', function() {{
                    setTimeout(() => {{
                        startPolling();
                    }}, 2000);
                }});
            }});

            function startPolling() {{
                document.getElementById('waiting').style.display = 'block';

                pollInterval = setInterval(async () => {{
                    try {{
                        const response = await fetch(`/api/system-check/session/${{sessionId}}`);
                        const data = await response.json();

                        if (data.status === 'completed') {{
                            clearInterval(pollInterval);
                            showResults(data.results);
                        }} else if (data.status === 'expired') {{
                            clearInterval(pollInterval);
                            showExpired();
                        }}
                    }} catch (error) {{
                        console.error('Polling error:', error);
                    }}
                }}, 3000); // Poll every 3 seconds
            }}

            function showResults(results) {{
                document.getElementById('waiting').style.display = 'none';
                document.getElementById('content').innerHTML = `
                    <div class="status-box">
                        <h2>✅ Check Complete</h2>
                        <p>Your system security check has been completed successfully.</p>
                    </div>

                    <div class="results">
                        <h3>Check Results:</h3>
                        <div class="result-item">
                            <span class="result-label">Overall Status:</span>
                            <span class="result-value ${{results.status === 'PASS' ? 'pass' : 'fail'}}">
                                ${{results.status}}
                            </span>
                        </div>
                        <div class="result-item">
                            <span class="result-label">Remote Access Tools:</span>
                            <span class="result-value">${{results.remote_access_tools.length > 0 ? results.remote_access_tools.join(', ') : 'None'}}</span>
                        </div>
                        <div class="result-item">
                            <span class="result-label">RDP Session:</span>
                            <span class="result-value">${{results.is_rdp ? 'Yes' : 'No'}}</span>
                        </div>
                        <div class="result-item">
                            <span class="result-label">Multiple Monitors:</span>
                            <span class="result-value">${{results.multiple_monitors ? 'Yes' : 'No'}}</span>
                        </div>
                        <div class="result-item">
                            <span class="result-label">Multiple Keyboards:</span>
                            <span class="result-value">${{results.multiple_keyboards ? 'Yes' : 'No'}}</span>
                        </div>
                        <div class="result-item">
                            <span class="result-label">Multiple Mice:</span>
                            <span class="result-value">${{results.multiple_mice ? 'Yes' : 'No'}}</span>
                        </div>
                        <div class="result-item">
                            <span class="result-label">Virtual Machine:</span>
                            <span class="result-value">${{results.virtual_machine ? 'Yes' : 'No'}}</span>
                        </div>
                    </div>

                    ${{results.status === 'PASS' ? `
                        <button class="button-primary" onclick="proceedToInterview()">
                            ✓ Proceed to Interview
                        </button>
                    ` : `
                        <div class="security-note" style="background: #f8d7da; border-color: #dc3545; color: #721c24;">
                            <strong>⚠️ Check Failed:</strong> Your system did not pass the security requirements.
                            Please ensure you meet the requirements and try again, or contact support.
                        </div>
                    `}}
                `;
            }}

            function showExpired() {{
                document.getElementById('waiting').style.display = 'none';
                document.getElementById('content').innerHTML = `
                    <div class="status-box" style="border-color: #dc3545;">
                        <h2>⏰ Session Expired</h2>
                        <p>This check session has expired. Please request a new link from the interview platform.</p>
                    </div>
                `;
            }}

            function proceedToInterview() {{
                // In production, redirect to interview platform
                alert('Redirecting to interview platform...');
                window.location.href = '/interview/start';
            }}
        </script>
    </body>
    </html>
    """

# ----------------------------------------------
# Admin Endpoints (Optional)
# ----------------------------------------------
@app.get("/api/admin/sessions")
async def list_all_sessions():
    """List all sessions (for admin purposes)"""
    cleanup_expired_sessions()
    return {
        "total_sessions": len(sessions),
        "sessions": list(sessions.values())
    }

@app.delete("/api/admin/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session (for admin purposes)"""
    session = sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    sessions_by_token.pop(session.token, None)
    sessions.pop(session_id)

    return {"success": True, "message": f"Session {session_id} deleted"}

# ----------------------------------------------
# Startup Event
# ----------------------------------------------
@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    print("=" * 60)
    print("Interview Platform System Check API")
    print("=" * 60)
    print(f"Executables directory: {EXECUTABLES_DIR.absolute()}")
    print(f"Supported platforms: {list(PLATFORM_EXECUTABLES.keys())}")
    print("\nAPI ready!")
    print("=" * 60)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
