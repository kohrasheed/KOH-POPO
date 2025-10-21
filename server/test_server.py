# Simple Test Server for Koh-Popo
# This is a simplified version for testing without full dependencies

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Any
import uvicorn

app = FastAPI(title="Koh-Popo Test Server", version="1.0.0")

# Enable CORS for testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create test upload directory
os.makedirs("test_uploads", exist_ok=True)

# Initialize SQLite database
def init_db():
    conn = sqlite3.connect("test_kohp.db")
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE,
            created_at TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS captures (
            id INTEGER PRIMARY KEY,
            filename TEXT,
            file_path TEXT,
            file_size INTEGER,
            uploaded_at TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY,
            capture_id INTEGER,
            scan_type TEXT,
            status TEXT,
            created_at TEXT,
            completed_at TEXT,
            FOREIGN KEY (capture_id) REFERENCES captures (id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS findings (
            id INTEGER PRIMARY KEY,
            scan_id INTEGER,
            severity TEXT,
            title TEXT,
            description TEXT,
            url TEXT,
            parameter TEXT,
            evidence TEXT,
            created_at TEXT,
            FOREIGN KEY (scan_id) REFERENCES scans (id)
        )
    """)
    
    # Insert test user
    cursor.execute("INSERT OR IGNORE INTO users (username, created_at) VALUES (?, ?)",
                   ("admin", datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully")

@app.on_event("startup")
async def startup_event():
    init_db()

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/api/v1/health")
async def api_health_check():
    return {"status": "healthy", "service": "koh-popo-api"}

@app.post("/api/v1/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        # Save the uploaded file
        file_path = f"test_uploads/{file.filename}"
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Save to database
        conn = sqlite3.connect("test_kohp.db")
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO captures (filename, file_path, file_size, uploaded_at) VALUES (?, ?, ?, ?)",
            (file.filename, file_path, len(content), datetime.now().isoformat())
        )
        capture_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return {
            "capture_id": capture_id,
            "filename": file.filename,
            "file_size": len(content),
            "status": "uploaded"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/scans")
async def create_scan(scan_data: Dict[str, Any]):
    try:
        capture_id = scan_data.get("capture_id")
        scan_types = scan_data.get("scan_types", ["sqlmap"])
        
        conn = sqlite3.connect("test_kohp.db")
        cursor = conn.cursor()
        
        scan_ids = []
        for scan_type in scan_types:
            cursor.execute(
                "INSERT INTO scans (capture_id, scan_type, status, created_at) VALUES (?, ?, ?, ?)",
                (capture_id, scan_type, "queued", datetime.now().isoformat())
            )
            scan_ids.append(cursor.lastrowid)
        
        conn.commit()
        conn.close()
        
        return {
            "scan_ids": scan_ids,
            "status": "queued",
            "message": f"Created {len(scan_ids)} scans"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/scans")
async def list_scans():
    try:
        conn = sqlite3.connect("test_kohp.db")
        cursor = conn.cursor()
        cursor.execute("""
            SELECT s.id, s.capture_id, s.scan_type, s.status, s.created_at, s.completed_at, c.filename
            FROM scans s
            LEFT JOIN captures c ON s.capture_id = c.id
            ORDER BY s.created_at DESC
        """)
        
        scans = []
        for row in cursor.fetchall():
            scans.append({
                "id": row[0],
                "capture_id": row[1],
                "scan_type": row[2],
                "status": row[3],
                "created_at": row[4],
                "completed_at": row[5],
                "filename": row[6]
            })
        
        conn.close()
        return {"scans": scans}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/scans/{scan_id}")
async def get_scan(scan_id: int):
    try:
        conn = sqlite3.connect("test_kohp.db")
        cursor = conn.cursor()
        cursor.execute("""
            SELECT s.id, s.capture_id, s.scan_type, s.status, s.created_at, s.completed_at, c.filename
            FROM scans s
            LEFT JOIN captures c ON s.capture_id = c.id
            WHERE s.id = ?
        """, (scan_id,))
        
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Scan not found")
        
        scan = {
            "id": row[0],
            "capture_id": row[1],
            "scan_type": row[2],
            "status": row[3],
            "created_at": row[4],
            "completed_at": row[5],
            "filename": row[6]
        }
        
        # Get findings for this scan
        cursor.execute("""
            SELECT id, severity, title, description, url, parameter, evidence, created_at
            FROM findings
            WHERE scan_id = ?
        """, (scan_id,))
        
        findings = []
        for finding_row in cursor.fetchall():
            findings.append({
                "id": finding_row[0],
                "severity": finding_row[1],
                "title": finding_row[2],
                "description": finding_row[3],
                "url": finding_row[4],
                "parameter": finding_row[5],
                "evidence": finding_row[6],
                "created_at": finding_row[7]
            })
        
        scan["findings"] = findings
        conn.close()
        return scan
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/findings")
async def list_findings():
    try:
        conn = sqlite3.connect("test_kohp.db")
        cursor = conn.cursor()
        cursor.execute("""
            SELECT f.id, f.scan_id, f.severity, f.title, f.description, f.url, f.parameter, f.evidence, f.created_at, s.scan_type, c.filename
            FROM findings f
            LEFT JOIN scans s ON f.scan_id = s.id
            LEFT JOIN captures c ON s.capture_id = c.id
            ORDER BY f.created_at DESC
        """)
        
        findings = []
        for row in cursor.fetchall():
            findings.append({
                "id": row[0],
                "scan_id": row[1],
                "severity": row[2],
                "title": row[3],
                "description": row[4],
                "url": row[5],
                "parameter": row[6],
                "evidence": row[7],
                "created_at": row[8],
                "scan_type": row[9],
                "filename": row[10]
            })
        
        conn.close()
        return {"findings": findings}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/captures")
async def list_captures():
    try:
        conn = sqlite3.connect("test_kohp.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, filename, file_size, uploaded_at FROM captures ORDER BY uploaded_at DESC")
        
        captures = []
        for row in cursor.fetchall():
            captures.append({
                "id": row[0],
                "filename": row[1],
                "file_size": row[2],
                "uploaded_at": row[3]
            })
        
        conn.close()
        return {"captures": captures}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Test endpoint to create sample findings
@app.post("/api/v1/test/create-sample-findings/{scan_id}")
async def create_sample_findings(scan_id: int):
    try:
        conn = sqlite3.connect("test_kohp.db")
        cursor = conn.cursor()
        
        # Create some sample findings
        sample_findings = [
            {
                "severity": "critical",
                "title": "SQL Injection vulnerability",
                "description": "The parameter 'id' is vulnerable to SQL injection",
                "url": "http://example.com/user?id=1",
                "parameter": "id",
                "evidence": "sqlmap identified the following injection point(s) with a total of 47 HTTP(S) requests"
            },
            {
                "severity": "high",
                "title": "Authentication Bypass",
                "description": "Authentication can be bypassed using SQL injection",
                "url": "http://example.com/login",
                "parameter": "password",
                "evidence": "Payload: password=' OR '1'='1"
            },
            {
                "severity": "medium",
                "title": "Information Disclosure",
                "description": "Database schema information disclosed",
                "url": "http://example.com/user?id=1",
                "parameter": "id",
                "evidence": "Database: mysql, Table: users, Columns: id,username,password"
            }
        ]
        
        for finding in sample_findings:
            cursor.execute("""
                INSERT INTO findings (scan_id, severity, title, description, url, parameter, evidence, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                scan_id,
                finding["severity"],
                finding["title"],
                finding["description"],
                finding["url"],
                finding["parameter"],
                finding["evidence"],
                datetime.now().isoformat()
            ))
        
        # Update scan status to completed
        cursor.execute(
            "UPDATE scans SET status = ?, completed_at = ? WHERE id = ?",
            ("completed", datetime.now().isoformat(), scan_id)
        )
        
        conn.commit()
        conn.close()
        
        return {
            "message": f"Created {len(sample_findings)} sample findings for scan {scan_id}",
            "scan_id": scan_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    print("🚀 Starting Koh-Popo Test Server...")
    print("📊 Server will be available at: http://localhost:8000")
    print("📖 API docs will be at: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)