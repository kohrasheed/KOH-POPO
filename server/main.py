from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timedelta
import os
import json
import uuid
from typing import List, Optional
# import redis  # Commented out for SQLite-only setup
import structlog

from . import models, schemas, crud, database, auth, worker_queue
from .config import get_settings

# Setup structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

settings = get_settings()
app = FastAPI(
    title="Koh-Popo API",
    description="Web Assurance Framework API",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Database dependency
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Auth dependency
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    payload = auth.verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = crud.get_user_by_id(db, user_id=payload.get("sub"))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Koh-Popo API server")
    
    # Create database tables
    models.Base.metadata.create_all(bind=database.engine)
    
    # Initialize Redis connection (commented out for SQLite-only setup)
    # try:
    #     redis_client = redis.from_url(settings.redis_url)
    #     redis_client.ping()
    #     logger.info("Connected to Redis")
    # except Exception as e:
    #     logger.error("Failed to connect to Redis", error=str(e))

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Koh-Popo API Server", "version": "1.0.0", "status": "healthy"}

@app.get("/health")
async def health_check():
    """Detailed health check"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {}
    }
    
    # Check database
    try:
        db = next(get_db())
        db.execute(text("SELECT 1"))
        health_status["services"]["database"] = "healthy"
    except Exception as e:
        health_status["services"]["database"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check Redis (commented out for SQLite-only setup)
    # try:
    #     redis_client = redis.from_url(settings.redis_url)
    #     redis_client.ping()
    #     health_status["services"]["redis"] = "healthy"
    # except Exception as e:
    #     health_status["services"]["redis"] = f"unhealthy: {str(e)}"
    #     health_status["status"] = "degraded"
    
    return health_status

# Authentication endpoints
@app.post("/api/v1/auth/token", response_model=schemas.Token)
async def login(user_credentials: schemas.UserLogin, db: Session = Depends(get_db)):
    """Authenticate user and return JWT token"""
    user = crud.authenticate_user(db, user_credentials.username, user_credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    access_token = auth.create_access_token(data={"sub": str(user.id)})
    logger.info("User authenticated", user_id=user.id, username=user.username)
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/v1/users", response_model=schemas.User)
async def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Create a new user (admin only in production)"""
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    return crud.create_user(db=db, user=user)

# File upload endpoint
@app.post("/api/v1/upload", response_model=schemas.CaptureResponse)
async def upload_koh_file(
    file: UploadFile = File(...),
    project: Optional[str] = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a .koh file for processing"""
    
    # Validate file extension
    if not file.filename.endswith('.koh'):
        raise HTTPException(status_code=400, detail="Only .koh files are allowed")
    
    # Validate file size
    max_size = settings.max_file_size_mb * 1024 * 1024
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(status_code=413, detail=f"File too large. Maximum size: {settings.max_file_size_mb}MB")
    
    try:
        # Parse and validate JSON content
        capture_data = json.loads(content.decode('utf-8'))
        
        # Generate capture record
        capture_id = str(uuid.uuid4())
        
        # Store file
        file_path = os.path.join(settings.artifact_storage_path, f"{capture_id}.koh")
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        # Create database record
        db_capture = crud.create_capture(
            db=db,
            capture_id=capture_id,
            filename=file.filename,
            file_path=file_path,
            project=project or "default",
            user_id=current_user.id,
            metadata=capture_data.get('metadata', {})
        )
        
        logger.info("File uploaded", 
                   capture_id=capture_id, 
                   filename=file.filename,
                   user_id=current_user.id)
        
        return schemas.CaptureResponse(
            capture_id=capture_id,
            filename=file.filename,
            project=db_capture.project,
            status="uploaded",
            created_at=db_capture.created_at
        )
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in .koh file")
    except Exception as e:
        logger.error("Upload failed", error=str(e))
        raise HTTPException(status_code=500, detail="Upload failed")

# Scan endpoints
@app.post("/api/v1/scan", response_model=schemas.ScanResponse)
async def start_scan(
    scan_request: schemas.ScanRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start a security scan on a captured file or target"""
    
    # Validate capture exists if capture_id provided
    if scan_request.capture_id:
        capture = crud.get_capture(db, capture_id=scan_request.capture_id)
        if not capture:
            raise HTTPException(status_code=404, detail="Capture not found")
        
        # Check permissions
        if capture.user_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=403, detail="Access denied")
    
    # Create scan run record
    run_id = str(uuid.uuid4())
    db_run = crud.create_scan_run(
        db=db,
        run_id=run_id,
        capture_id=scan_request.capture_id,
        target_url=scan_request.target_url,
        policy_id=scan_request.policy_id,
        plugins=scan_request.plugins,
        user_id=current_user.id
    )
    
    # Queue scan job
    job_data = {
        "run_id": run_id,
        "capture_id": scan_request.capture_id,
        "target_url": scan_request.target_url,
        "policy_id": scan_request.policy_id,
        "plugins": scan_request.plugins,
        "user_id": current_user.id
    }
    
    worker_queue.enqueue_scan_job(job_data)
    
    logger.info("Scan started", run_id=run_id, user_id=current_user.id)
    
    return schemas.ScanResponse(
        run_id=run_id,
        status="queued",
        created_at=db_run.created_at
    )

@app.post("/api/v1/scan/sqlmap")
async def start_sqlmap_scan(
    capture_id: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start a SQLMap scan on a specific capture"""
    
    # First, find the capture file in the agent's captures directory
    possible_capture_dirs = [
        os.path.join(os.path.dirname(__file__), "..", "agent", "captures"),
        os.path.join(os.path.dirname(__file__), "..", "captures"),
        "./agent/captures",
        "./captures"
    ]
    
    capture_file = None
    for capture_dir in possible_capture_dirs:
        abs_dir = os.path.abspath(capture_dir)
        if os.path.exists(abs_dir):
            # Look for the capture file by ID or filename
            for filename in os.listdir(abs_dir):
                if filename.endswith('.koh'):
                    filepath = os.path.join(abs_dir, filename)
                    try:
                        with open(filepath, 'r') as f:
                            data = json.load(f)
                        if data.get('id') == capture_id or filename.replace('.koh', '') == capture_id:
                            capture_file = filepath
                            break
                    except:
                        continue
            if capture_file:
                break
    
    if not capture_file:
        raise HTTPException(status_code=404, detail="Capture file not found")
    
    # Import SQLMap integration
    try:
        from .sqlmap_integration import SQLMapScanner
        
        # Initialize scanner
        scanner = SQLMapScanner()
        
        # Start scan in background
        import threading
        
        run_id = str(uuid.uuid4())
        
        def run_scan():
            try:
                # Run the scan
                results = scanner.scan_capture(capture_file)
                
                # Store results (in a real implementation, you'd save to database)
                logger.info("SQLMap scan completed", 
                           run_id=run_id, 
                           findings=len(results.get('findings', [])))
                
                # For now, just log the results
                # In production, you'd save to database and update status
                
            except Exception as e:
                logger.error("SQLMap scan failed", run_id=run_id, error=str(e))
            finally:
                scanner.cleanup()
        
        # Start scan in background thread
        thread = threading.Thread(target=run_scan)
        thread.daemon = True
        thread.start()
        
        return {
            "run_id": run_id,
            "status": "started",
            "message": "SQLMap scan started successfully",
            "scan_type": "sql_injection"
        }
        
    except ImportError:
        raise HTTPException(
            status_code=501, 
            detail="SQLMap integration not available. Please install SQLMap."
        )
    except Exception as e:
        logger.error("Failed to start SQLMap scan", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start scan: {str(e)}"
        )

# Run status and results endpoints
@app.get("/api/v1/runs/{run_id}/status", response_model=schemas.RunStatus)
async def get_run_status(
    run_id: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get the status of a scan run"""
    
    run = crud.get_scan_run(db, run_id=run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    # Check permissions
    if run.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return schemas.RunStatus(
        run_id=run.run_id,
        status=run.status,
        progress=run.progress,
        started_at=run.started_at,
        completed_at=run.completed_at,
        error_message=run.error_message
    )

@app.get("/api/v1/runs/{run_id}/findings", response_model=List[schemas.Finding])
async def get_run_findings(
    run_id: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get findings for a scan run"""
    
    run = crud.get_scan_run(db, run_id=run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    # Check permissions
    if run.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Access denied")
    
    findings = crud.get_findings_by_run_id(db, run_id=run_id)
    return findings

@app.get("/api/v1/runs")
async def list_runs(
    project: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List scan runs for the current user"""
    
    runs = crud.get_user_scan_runs(
        db, 
        user_id=current_user.id,
        project=project,
        limit=limit,
        offset=offset
    )
    
    return runs

@app.get("/api/v1/captures")
@app.get("/captures")  # Also support the shorter path for dashboard compatibility
async def list_captures(
    project: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    """List captured traffic data - public endpoint for dashboard compatibility"""
    
    try:
        # Read captures from the IAST agent's capture directory
        # Try multiple possible locations for the captures directory
        possible_capture_dirs = [
            os.path.join(os.path.dirname(__file__), "..", "agent", "captures"),
            os.path.join(os.path.dirname(__file__), "..", "captures"),
            "./agent/captures",
            "./captures"
        ]
        
        captures_dir = None
        for potential_dir in possible_capture_dirs:
            abs_path = os.path.abspath(potential_dir)
            if os.path.exists(abs_path):
                captures_dir = abs_path
                break
        
        if not captures_dir:
            logger.warning("No captures directory found in any of the expected locations")
            return {
                "captures": [],
                "total": 0,
                "limit": limit,
                "offset": offset,
                "status": "warning",
                "message": "No captures directory found"
            }
        
        capture_list = []
        
        logger.info(f"Reading captures from directory: {captures_dir}")
        
        # Get all .koh files sorted by modification time (newest first)
        koh_files = []
        for filename in os.listdir(captures_dir):
            if filename.endswith('.koh'):
                filepath = os.path.join(captures_dir, filename)
                try:
                    mtime = os.path.getmtime(filepath)
                    koh_files.append((filepath, filename, mtime))
                except:
                    continue
            
        # Sort by modification time (newest first)
        koh_files.sort(key=lambda x: x[2], reverse=True)
        
        # Apply offset and limit
        koh_files = koh_files[offset:offset + limit]
        
        # Parse each capture file
        for filepath, filename, mtime in koh_files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    capture_data = json.load(f)
                
                # Extract key information for dashboard
                capture_dict = {
                    "id": capture_data.get("id", capture_data.get("capture_id", filename.replace('.koh', ''))),
                    "capture_id": capture_data.get("id", capture_data.get("capture_id", filename.replace('.koh', ''))),
                    "filename": filename,
                    "domain": capture_data.get("domain", capture_data.get("url", "").split("//")[-1].split("/")[0] if capture_data.get("url") else "unknown"),
                    "method": capture_data.get("method", "GET"),
                    "path": capture_data.get("url", "/"),
                    "status_code": capture_data.get("response_status", 0),
                    "timestamp": capture_data.get("timestamp", datetime.fromtimestamp(mtime).isoformat()),
                    "project": project or "default",
                    "meta_data": capture_data.get("metadata", {}),
                    "created_at": capture_data.get("timestamp", datetime.fromtimestamp(mtime).isoformat()),
                    "file_path": filepath,
                    "request_headers": capture_data.get("headers", {}),
                    "response_headers": capture_data.get("response_headers", {}),
                    "request_body": capture_data.get("body", ""),
                    "response_body": capture_data.get("response_body", ""),
                    "duration": capture_data.get("duration", 0),
                    "remote_addr": capture_data.get("remote_addr", "unknown")
                }
                capture_list.append(capture_dict)
                
            except Exception as e:
                logger.warning("Failed to parse capture file", filename=filename, error=str(e))
                continue
        
        return {
            "captures": capture_list, 
            "total": len(capture_list), 
            "limit": limit, 
            "offset": offset,
            "status": "success",
            "message": f"Found {len(capture_list)} captures from IAST agent"
        }
        
    except Exception as e:
        logger.error("Failed to read captures", error=str(e))
        return {
            "captures": [],
            "total": 0,
            "limit": limit,
            "offset": offset,
            "status": "error",
            "message": f"Error reading captures: {str(e)}"
        }

# File serving endpoint
@app.get("/api/v1/files/{file_path:path}")
async def get_file(
    file_path: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Serve artifact files with RBAC"""
    
    # Security: validate file path and user permissions
    full_path = os.path.join(settings.artifact_storage_path, file_path)
    
    # Ensure path is within artifact storage
    if not os.path.commonpath([settings.artifact_storage_path, full_path]) == settings.artifact_storage_path:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    # TODO: Implement proper RBAC based on file ownership/project membership
    
    return FileResponse(full_path)

# Plugin management endpoints
@app.get("/api/v1/plugins")
async def list_plugins(current_user: models.User = Depends(get_current_user)):
    """List available plugins"""
    
    # TODO: Implement plugin registry
    plugins = [
        {
            "name": "sqlmap",
            "version": "1.0.0",
            "type": "scanner",
            "capabilities": ["sql-testing"],
            "enabled": True
        },
        {
            "name": "nikto",
            "version": "1.0.0", 
            "type": "scanner",
            "capabilities": ["web-scanning"],
            "enabled": False
        }
    ]
    
    return plugins

@app.post("/api/v1/plugins")
async def install_plugin(
    plugin_request: schemas.PluginInstallRequest,
    current_user: models.User = Depends(get_current_user)
):
    """Install a new plugin"""
    
    # TODO: Implement plugin installation
    # This would typically:
    # 1. Download plugin from registry/git repo
    # 2. Validate plugin manifest
    # 3. Build/pull Docker image
    # 4. Register in plugin database
    
    raise HTTPException(status_code=501, detail="Plugin installation not implemented")

# Enhanced Dashboard Features

@app.post("/api/v1/captures/{capture_id}/analyze")
async def analyze_capture_security(capture_id: str):
    """AI-powered security analysis of a capture"""
    try:
        # Try multiple possible file patterns
        possible_paths = [
            os.path.join("agent/captures", f"{capture_id}.koh"),
            os.path.join("captures", f"{capture_id}.koh"),
            os.path.join("agent/captures", f"{capture_id}"),
            os.path.join("captures", f"{capture_id}")
        ]
        
        # Also try finding files that contain the capture_id
        import glob
        search_patterns = [
            os.path.join("agent/captures", f"*{capture_id}*.koh"),
            os.path.join("captures", f"*{capture_id}*.koh")
        ]
        
        capture_path = None
        for pattern in search_patterns:
            files = glob.glob(pattern)
            if files:
                capture_path = files[0]  # Take the first match
                break
        
        if not capture_path:
            for path in possible_paths:
                if os.path.exists(path):
                    capture_path = path
                    break
        
        if not capture_path:
            raise HTTPException(status_code=404, detail=f"Capture not found: {capture_id}")
        
        with open(capture_path, 'r', encoding='utf-8') as f:
            capture = json.load(f)
        
        # Perform security analysis
        vulnerabilities = perform_security_analysis(capture)
        
        # Log analysis
        logger.info("Security analysis completed", 
                   capture_id=capture_id, 
                   vulnerabilities_found=len(vulnerabilities))
        
        return {
            "capture_id": capture_id,
            "analysis_timestamp": datetime.now().isoformat(),
            "vulnerabilities": vulnerabilities,
            "risk_score": calculate_risk_score(vulnerabilities)
        }
        
    except Exception as e:
        logger.error("Security analysis failed", capture_id=capture_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.post("/api/v1/captures/{capture_id}/scan")
async def scan_capture(capture_id: str, scan_type: str):
    """Run specific security scan on a capture"""
    try:
        # Try multiple possible file patterns (same logic as analyze endpoint)
        possible_paths = [
            os.path.join("agent/captures", f"{capture_id}.koh"),
            os.path.join("captures", f"{capture_id}.koh"),
            os.path.join("agent/captures", f"{capture_id}"),
            os.path.join("captures", f"{capture_id}")
        ]
        
        # Also try finding files that contain the capture_id
        import glob
        search_patterns = [
            os.path.join("agent/captures", f"*{capture_id}*.koh"),
            os.path.join("captures", f"*{capture_id}*.koh")
        ]
        
        capture_path = None
        for pattern in search_patterns:
            files = glob.glob(pattern)
            if files:
                capture_path = files[0]  # Take the first match
                break
        
        if not capture_path:
            for path in possible_paths:
                if os.path.exists(path):
                    capture_path = path
                    break
        
        if not capture_path:
            raise HTTPException(status_code=404, detail=f"Capture not found: {capture_id}")
        
        with open(capture_path, 'r', encoding='utf-8') as f:
            capture = json.load(f)
        
        # Run specific scan
        scan_result = run_security_scan(scan_type, capture)
        
        # Log scan
        logger.info("Security scan completed", 
                   capture_id=capture_id, 
                   scan_type=scan_type,
                   result=scan_result.get('status'))
        
        return {
            "capture_id": capture_id,
            "scan_type": scan_type,
            "scan_timestamp": datetime.now().isoformat(),
            "result": scan_result
        }
        
    except Exception as e:
        logger.error("Security scan failed", 
                    capture_id=capture_id, 
                    scan_type=scan_type, 
                    error=str(e))
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")

@app.get("/api/v1/captures/{capture_id}/viewed")
async def get_capture_viewed_status(capture_id: str):
    """Get viewed status of a capture (placeholder for future user tracking)"""
    # This is a placeholder - in a real implementation, you'd track this per user
    return {"capture_id": capture_id, "viewed": False}

@app.post("/api/v1/captures/{capture_id}/viewed")
async def mark_capture_viewed(capture_id: str):
    """Mark a capture as viewed (placeholder for future user tracking)"""
    # This is a placeholder - in a real implementation, you'd track this per user in DB
    logger.info("Capture marked as viewed", capture_id=capture_id)
    return {"capture_id": capture_id, "viewed": True}

# Security Analysis Helper Functions
def perform_security_analysis(capture):
    """Perform comprehensive security analysis on a capture"""
    vulnerabilities = []
    
    url = capture.get('path', '')
    method = capture.get('method', '')
    request_body = capture.get('request_body', '')
    response_body = capture.get('response_body', '')
    headers = capture.get('headers', {})
    response_headers = capture.get('response_headers', {})
    
    # SQL Injection Analysis
    if contains_sql_patterns(url + request_body):
        vulnerabilities.append({
            "id": "sql_injection",
            "title": "A03:2021 – Injection (SQL)",
            "description": "Potential SQL injection vulnerability detected in request parameters.",
            "severity": "high",
            "owasp_category": "A03:2021",
            "confidence": "medium"
        })
    
    # XSS Analysis
    if contains_xss_patterns(url + request_body + response_body):
        vulnerabilities.append({
            "id": "xss",
            "title": "A03:2021 – Injection (XSS)",
            "description": "Cross-site scripting patterns detected. User input may not be properly sanitized.",
            "severity": "high",
            "owasp_category": "A03:2021",
            "confidence": "medium"
        })
    
    # Sensitive Data Exposure
    if contains_sensitive_data(response_body):
        vulnerabilities.append({
            "id": "sensitive_data",
            "title": "A02:2021 – Cryptographic Failures",
            "description": "Potential sensitive data exposure detected in response.",
            "severity": "medium",
            "owasp_category": "A02:2021",
            "confidence": "low"
        })
    
    # Security Misconfiguration
    if has_security_misconfigurations(response_headers):
        vulnerabilities.append({
            "id": "security_misconfiguration",
            "title": "A05:2021 – Security Misconfiguration",
            "description": "Missing security headers or insecure configurations detected.",
            "severity": "medium",
            "owasp_category": "A05:2021",
            "confidence": "high"
        })
    
    # Authentication Issues
    if has_broken_auth_patterns(url, headers):
        vulnerabilities.append({
            "id": "broken_auth",
            "title": "A07:2021 – Identification and Authentication Failures",
            "description": "Weak authentication patterns or session management issues detected.",
            "severity": "high",
            "owasp_category": "A07:2021",
            "confidence": "medium"
        })
    
    return vulnerabilities

def run_security_scan(scan_type, capture):
    """Run a specific security scan"""
    url = capture.get('path', '')
    method = capture.get('method', '')
    request_body = capture.get('request_body', '')
    response_body = capture.get('response_body', '')
    headers = capture.get('headers', {})
    
    if scan_type == "sql-injection":
        found = contains_sql_patterns(url + request_body)
        return {
            "status": "vulnerable" if found else "safe",
            "title": "SQL Injection Scan",
            "description": "Potential SQL injection vectors found" if found else "No SQL injection patterns detected",
            "details": "Check user input validation and parameterized queries" if found else None
        }
    
    elif scan_type == "xss":
        found = contains_xss_patterns(url + request_body + response_body)
        return {
            "status": "vulnerable" if found else "safe",
            "title": "XSS Detection Scan",
            "description": "XSS patterns detected" if found else "No XSS patterns found",
            "details": "Implement proper input sanitization and output encoding" if found else None
        }
    
    elif scan_type == "auth-bypass":
        found = has_broken_auth_patterns(url, headers)
        return {
            "status": "vulnerable" if found else "safe",
            "title": "Authentication Bypass Scan",
            "description": "Potential authentication weaknesses" if found else "Authentication appears secure",
            "details": "Review authentication mechanisms and session management" if found else None
        }
    
    elif scan_type == "directory-traversal":
        import re
        found = bool(re.search(r'\.\.\/|\.\.\\|%2e%2e%2f', url, re.IGNORECASE))
        return {
            "status": "vulnerable" if found else "safe",
            "title": "Directory Traversal Scan",
            "description": "Directory traversal patterns detected" if found else "No directory traversal patterns found",
            "details": "Validate and sanitize file path inputs" if found else None
        }
    
    elif scan_type == "sensitive-data":
        found = contains_sensitive_data(response_body)
        return {
            "status": "vulnerable" if found else "safe",
            "title": "Sensitive Data Scan",
            "description": "Potential sensitive data exposure" if found else "No sensitive data patterns detected",
            "details": "Review data exposure and implement proper data classification" if found else None
        }
    
    elif scan_type == "csrf":
        found = is_csrf_vulnerable(method, headers)
        return {
            "status": "vulnerable" if found else "safe",
            "title": "CSRF Analysis",
            "description": "Request lacks CSRF protection" if found else "CSRF protection appears adequate",
            "details": "Implement CSRF tokens for state-changing operations" if found else None
        }
    
    else:
        return {
            "status": "unknown",
            "title": f"{scan_type} Scan",
            "description": "Unknown scan type",
            "details": None
        }

# Pattern Detection Functions
def contains_sql_patterns(text):
    """Detect potential SQL injection patterns"""
    import re
    sql_patterns = [
        r"('|\"|`)(.*?)(union|select|insert|update|delete|drop|create|alter)",
        r"(union\s+select|or\s+1\s*=\s*1|and\s+1\s*=\s*1)",
        r"('|\")?\s*(or|and)\s*\w+\s*=\s*\w+"
    ]
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in sql_patterns)

def contains_xss_patterns(text):
    """Detect potential XSS patterns"""
    import re
    xss_patterns = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe|<object|<embed",
        r"alert\s*\(|confirm\s*\(|prompt\s*\("
    ]
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in xss_patterns)

def contains_sensitive_data(text):
    """Detect potential sensitive data patterns"""
    import re
    sensitive_patterns = [
        r"password\s*[:=]\s*[\"']?\w+",
        r"api[_-]?key\s*[:=]\s*[\"']?\w+",
        r"secret\s*[:=]\s*[\"']?\w+",
        r"token\s*[:=]\s*[\"']?\w+",
        r"credit[_-]?card|ssn|social[_-]?security"
    ]
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in sensitive_patterns)

def has_security_misconfigurations(headers):
    """Check for missing security headers"""
    required_headers = ['x-content-type-options', 'x-frame-options', 'x-xss-protection']
    headers_lower = {k.lower(): v for k, v in headers.items()}
    return any(header not in headers_lower for header in required_headers)

def has_broken_auth_patterns(url, headers):
    """Check for authentication-related issues"""
    import re
    return bool(re.search(r'admin|login|auth', url, re.IGNORECASE)) and 'authorization' not in headers

def is_csrf_vulnerable(method, headers):
    """Check for CSRF vulnerability"""
    return (method.upper() in ['POST', 'PUT', 'DELETE'] and 
            'x-csrf-token' not in headers and 
            'x-requested-with' not in headers)

def calculate_risk_score(vulnerabilities):
    """Calculate overall risk score based on vulnerabilities"""
    severity_weights = {"high": 10, "medium": 5, "low": 2, "info": 1}
    total_score = sum(severity_weights.get(v.get("severity", "info"), 1) for v in vulnerabilities)
    
    if total_score == 0:
        return "low"
    elif total_score <= 5:
        return "medium"
    elif total_score <= 15:
        return "high"
    else:
        return "critical"

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)