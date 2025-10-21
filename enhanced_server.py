#!/usr/bin/env python3
"""
Minimal Enhanced FastAPI Server for Koh-Popo Dashboard
Includes new endpoints for security analysis and scanning
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os
import json
import glob
import re
from datetime import datetime
from typing import List, Dict, Any

app = FastAPI(
    title="Koh-Popo Enhanced API",
    description="Enhanced Web Security Analysis API",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "database": "healthy",
            "security_analysis": "healthy"
        }
    }

# Original captures endpoint
@app.get("/captures")
async def get_captures(limit: int = 50, capture_id: str = None):
    """Get captures with optional filtering"""
    captures = []
    
    # Check both possible directories
    capture_dirs = ["agent/captures", "captures"]
    
    for dir_path in capture_dirs:
        if os.path.exists(dir_path):
            try:
                for file_path in glob.glob(os.path.join(dir_path, "*.koh")):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            capture = json.load(f)
                            
                        # Add filename and file info
                        capture["filename"] = os.path.basename(file_path)
                        capture["file_path"] = file_path
                        
                        # If looking for specific capture
                        if capture_id and capture.get("id") != capture_id:
                            continue
                            
                        captures.append(capture)
                        
                    except Exception as e:
                        print(f"Error loading {file_path}: {e}")
                        continue
                        
            except Exception as e:
                print(f"Error accessing {dir_path}: {e}")
                continue
    
    # Sort by timestamp if available
    captures.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    
    return {
        "captures": captures[:limit],
        "total": len(captures),
        "limit": limit
    }

# Enhanced Security Analysis Endpoint
@app.post("/api/v1/captures/{capture_id}/analyze")
async def analyze_capture_security(capture_id: str):
    """AI-powered security analysis of a capture"""
    try:
        # Find the capture file
        capture_path = find_capture_file(capture_id)
        if not capture_path:
            raise HTTPException(status_code=404, detail=f"Capture not found: {capture_id}")
        
        with open(capture_path, 'r', encoding='utf-8') as f:
            capture = json.load(f)
        
        # Perform security analysis
        vulnerabilities = perform_security_analysis(capture)
        
        return {
            "capture_id": capture_id,
            "analysis_timestamp": datetime.now().isoformat(),
            "vulnerabilities": vulnerabilities,
            "risk_score": calculate_risk_score(vulnerabilities),
            "capture_file": os.path.basename(capture_path)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

# Enhanced Security Scan Endpoint
@app.post("/api/v1/captures/{capture_id}/scan")
async def scan_capture(capture_id: str, scan_type: str):
    """Run specific security scan on a capture"""
    try:
        # Find the capture file
        capture_path = find_capture_file(capture_id)
        if not capture_path:
            raise HTTPException(status_code=404, detail=f"Capture not found: {capture_id}")
        
        with open(capture_path, 'r', encoding='utf-8') as f:
            capture = json.load(f)
        
        # Run specific scan
        scan_result = run_security_scan(scan_type, capture)
        
        return {
            "capture_id": capture_id,
            "scan_type": scan_type,
            "scan_timestamp": datetime.now().isoformat(),
            "result": scan_result,
            "capture_file": os.path.basename(capture_path)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")

# Helper function to find capture files
def find_capture_file(capture_id: str) -> str:
    """Find a capture file by ID using flexible matching"""
    search_patterns = [
        # Direct filename matches
        f"agent/captures/{capture_id}.koh",
        f"captures/{capture_id}.koh",
        f"agent/captures/{capture_id}",
        f"captures/{capture_id}",
        # Pattern matches
        f"agent/captures/*{capture_id}*.koh",
        f"captures/*{capture_id}*.koh"
    ]
    
    for pattern in search_patterns:
        if '*' in pattern:
            files = glob.glob(pattern)
            if files:
                return files[0]
        else:
            if os.path.exists(pattern):
                return pattern
    
    # Try searching by ID within files
    for dir_path in ["agent/captures", "captures"]:
        if os.path.exists(dir_path):
            for file_path in glob.glob(os.path.join(dir_path, "*.koh")):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    if data.get("id") == capture_id:
                        return file_path
                except:
                    continue
    
    return None

# Security Analysis Functions
def perform_security_analysis(capture: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Perform comprehensive security analysis on a capture"""
    vulnerabilities = []
    
    url = capture.get('path', '') or capture.get('url', '')
    method = capture.get('method', '')
    request_body = capture.get('request_body', '') or capture.get('body', '')
    response_body = capture.get('response_body', '') or capture.get('response_preview', '')
    headers = capture.get('headers', {}) or capture.get('request_headers', {})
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
    
    return vulnerabilities

def run_security_scan(scan_type: str, capture: Dict[str, Any]) -> Dict[str, Any]:
    """Run a specific security scan"""
    url = capture.get('path', '') or capture.get('url', '')
    method = capture.get('method', '')
    request_body = capture.get('request_body', '') or capture.get('body', '')
    response_body = capture.get('response_body', '') or capture.get('response_preview', '')
    headers = capture.get('headers', {}) or capture.get('request_headers', {})
    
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
    
    elif scan_type == "directory-traversal":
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
    
    else:
        return {
            "status": "unknown",
            "title": f"{scan_type} Scan",
            "description": "Scan completed",
            "details": None
        }

# Pattern Detection Functions
def contains_sql_patterns(text: str) -> bool:
    """Detect potential SQL injection patterns"""
    sql_patterns = [
        r"('|\"|`)(.*?)(union|select|insert|update|delete|drop|create|alter)",
        r"(union\s+select|or\s+1\s*=\s*1|and\s+1\s*=\s*1)",
        r"('|\")?\s*(or|and)\s*\w+\s*=\s*\w+"
    ]
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in sql_patterns)

def contains_xss_patterns(text: str) -> bool:
    """Detect potential XSS patterns"""
    xss_patterns = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe|<object|<embed",
        r"alert\s*\(|confirm\s*\(|prompt\s*\("
    ]
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in xss_patterns)

def contains_sensitive_data(text: str) -> bool:
    """Detect potential sensitive data patterns"""
    sensitive_patterns = [
        r"password\s*[:=]\s*[\"']?\w+",
        r"api[_-]?key\s*[:=]\s*[\"']?\w+",
        r"secret\s*[:=]\s*[\"']?\w+",
        r"token\s*[:=]\s*[\"']?\w+",
        r"credit[_-]?card|ssn|social[_-]?security"
    ]
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in sensitive_patterns)

def has_security_misconfigurations(headers: Dict[str, str]) -> bool:
    """Check for missing security headers"""
    required_headers = ['x-content-type-options', 'x-frame-options', 'x-xss-protection']
    headers_lower = {k.lower(): v for k, v in headers.items()}
    return any(header not in headers_lower for header in required_headers)

def calculate_risk_score(vulnerabilities: List[Dict[str, Any]]) -> str:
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

# Clear All Captures Endpoint
@app.delete("/api/captures/clear")
async def clear_all_captures():
    """Clear all captured traffic data"""
    try:
        cleared_count = 0
        capture_dirs = ["agent/captures", "captures"]
        
        for dir_path in capture_dirs:
            if os.path.exists(dir_path):
                # Get all .koh files
                koh_files = glob.glob(os.path.join(dir_path, "*.koh"))
                
                # Delete each capture file
                for file_path in koh_files:
                    try:
                        os.remove(file_path)
                        cleared_count += 1
                        print(f"Deleted capture file: {file_path}")
                    except Exception as e:
                        print(f"Error deleting {file_path}: {e}")
                        continue
        
        return {
            "success": True,
            "message": f"Successfully cleared {cleared_count} capture files",
            "cleared_count": cleared_count,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Error clearing captures: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to clear captures: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    print("Starting Enhanced Koh-Popo API Server...")
    uvicorn.run(app, host="0.0.0.0", port=8000)