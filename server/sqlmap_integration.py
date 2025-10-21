"""
SQLMap Integration for Koh-Popo IAST Framework
Provides SQLMap scanning capabilities for captured HTTP traffic
"""

import os
import json
import subprocess
import uuid
import tempfile
from typing import Dict, Any, List, Optional
from pathlib import Path
import structlog

logger = structlog.get_logger()

class SQLMapScanner:
    """SQLMap scanner integration"""
    
    def __init__(self, sqlmap_path: Optional[str] = None):
        """Initialize SQLMap scanner
        
        Args:
            sqlmap_path: Path to sqlmap.py script. If None, tries to find it in PATH
        """
        self.sqlmap_path = sqlmap_path or self._find_sqlmap()
        self.temp_dir = tempfile.mkdtemp(prefix="kohp_sqlmap_")
        
    def _find_sqlmap(self) -> str:
        """Find SQLMap installation"""
        possible_paths = [
            "sqlmap.py",
            "sqlmap",
            "/usr/bin/sqlmap",
            "/usr/local/bin/sqlmap",
            "C:\\sqlmap\\sqlmap.py",
            os.path.expanduser("~/sqlmap/sqlmap.py")
        ]
        
        for path in possible_paths:
            if os.path.exists(path) or self._check_command_exists(path):
                return path
        
        raise RuntimeError("SQLMap not found. Please install SQLMap and ensure it's in PATH")
    
    def _check_command_exists(self, command: str) -> bool:
        """Check if command exists in PATH"""
        try:
            subprocess.run([command, "--version"], 
                         capture_output=True, 
                         check=True, 
                         timeout=10)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def scan_capture(self, capture_file_path: str, options: Dict[str, Any] = None) -> Dict[str, Any]:
        """Scan a capture file with SQLMap
        
        Args:
            capture_file_path: Path to the .koh capture file
            options: Additional SQLMap options
            
        Returns:
            Dict containing scan results
        """
        
        # Load capture data
        with open(capture_file_path, 'r') as f:
            capture_data = json.load(f)
        
        # Extract scan targets from capture
        targets = self._extract_targets_from_capture(capture_data)
        
        if not targets:
            return {
                "status": "completed",
                "findings": [],
                "message": "No parameters found for SQL injection testing"
            }
        
        all_findings = []
        
        # Scan each target
        for target in targets:
            try:
                findings = self._scan_target(target, options or {})
                all_findings.extend(findings)
            except Exception as e:
                logger.error("Failed to scan target", target=target, error=str(e))
                all_findings.append({
                    "type": "error",
                    "message": f"Failed to scan target: {str(e)}",
                    "target": target
                })
        
        return {
            "status": "completed", 
            "findings": all_findings,
            "targets_scanned": len(targets),
            "total_findings": len([f for f in all_findings if f.get("type") != "error"])
        }
    
    def _extract_targets_from_capture(self, capture_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract scannable targets from capture data"""
        targets = []
        
        url = capture_data.get("url", "")
        method = capture_data.get("method", "GET").upper()
        headers = capture_data.get("headers", {})
        body = capture_data.get("body", "")
        
        if not url:
            return targets
        
        # Check for URL parameters
        if "?" in url and "=" in url:
            targets.append({
                "url": url,
                "method": method,
                "headers": headers,
                "data": None,
                "type": "url_params"
            })
        
        # Check for POST data
        if method in ["POST", "PUT", "PATCH"] and body:
            # Check if body contains parameters
            if ("=" in body and "&" in body) or body.startswith("{"):
                # Remove query parameters from URL for POST scanning
                base_url = url.split("?")[0]
                targets.append({
                    "url": base_url,
                    "method": method,
                    "headers": headers,
                    "data": body,
                    "type": "post_data"
                })
        
        return targets
    
    def _scan_target(self, target: Dict[str, Any], options: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Scan a specific target with SQLMap"""
        
        findings = []
        
        # Create SQLMap command
        cmd = [
            "python" if self.sqlmap_path.endswith(".py") else self.sqlmap_path
        ]
        
        if self.sqlmap_path.endswith(".py"):
            cmd.append(self.sqlmap_path)
        
        # Basic options
        cmd.extend([
            "--url", target["url"],
            "--batch",  # Non-interactive mode
            "--random-agent",  # Use random User-Agent
            "--timeout", "30",  # Request timeout
            "--retries", "2",  # Number of retries
            "--level", str(options.get("level", 1)),
            "--risk", str(options.get("risk", 1)),
        ])
        
        # Add method-specific options
        if target.get("data"):
            cmd.extend(["--data", target["data"]])
        
        # Add headers
        headers = target.get("headers", {})
        for key, value in headers.items():
            if key.lower() not in ["host", "content-length", "connection"]:
                cmd.extend(["--header", f"{key}: {value}"])
        
        # Output options
        output_dir = os.path.join(self.temp_dir, f"scan_{uuid.uuid4().hex[:8]}")
        os.makedirs(output_dir, exist_ok=True)
        
        cmd.extend([
            "--output-dir", output_dir,
            "--flush-session",  # Clean session
        ])
        
        # Detection options
        if options.get("detect_all", False):
            cmd.append("--all")
        else:
            cmd.extend([
                "--dbs",  # Enumerate databases
                "--current-db",  # Current database
                "--current-user",  # Current user
                "--is-dba",  # Check if DBA
            ])
        
        try:
            logger.info("Starting SQLMap scan", target=target["url"], method=target["method"])
            
            # Run SQLMap
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=options.get("timeout", 300),  # 5 minutes default
                cwd=self.temp_dir
            )
            
            # Parse results
            findings.extend(self._parse_sqlmap_output(result, target, output_dir))
            
        except subprocess.TimeoutExpired:
            findings.append({
                "type": "timeout",
                "severity": "info",
                "message": "SQLMap scan timed out",
                "target": target,
                "url": target["url"]
            })
        except Exception as e:
            findings.append({
                "type": "error",
                "severity": "error", 
                "message": f"SQLMap scan failed: {str(e)}",
                "target": target,
                "url": target["url"]
            })
        
        return findings
    
    def _parse_sqlmap_output(self, result: subprocess.CompletedProcess, 
                           target: Dict[str, Any], output_dir: str) -> List[Dict[str, Any]]:
        """Parse SQLMap output and extract findings"""
        
        findings = []
        
        # Check if vulnerabilities were found
        output = result.stdout.lower()
        
        if "is vulnerable" in output or "injectable" in output:
            # Parse the detailed log file if it exists
            log_file = os.path.join(output_dir, "log")
            if os.path.exists(log_file):
                try:
                    with open(log_file, 'r') as f:
                        log_content = f.read()
                    
                    findings.append({
                        "type": "sql_injection",
                        "severity": "high",
                        "title": "SQL Injection Vulnerability Detected",
                        "description": "SQLMap detected potential SQL injection vulnerability",
                        "url": target["url"],
                        "method": target["method"],
                        "parameter_type": target["type"],
                        "evidence": self._extract_evidence_from_log(log_content),
                        "recommendation": "Implement parameterized queries and input validation",
                        "cvss_score": 8.5,
                        "references": [
                            "https://owasp.org/www-community/attacks/SQL_Injection",
                            "https://cwe.mitre.org/data/definitions/89.html"
                        ]
                    })
                except Exception as e:
                    logger.warning("Failed to parse log file", error=str(e))
        
        # Check for other interesting information
        if "current database" in output:
            findings.append({
                "type": "information_disclosure",
                "severity": "medium",
                "title": "Database Information Disclosed",
                "description": "SQLMap was able to extract database information",
                "url": target["url"],
                "method": target["method"],
                "evidence": self._extract_db_info(result.stdout),
                "recommendation": "Review database permissions and error handling"
            })
        
        if not findings:
            # No vulnerabilities found
            findings.append({
                "type": "clean",
                "severity": "info",
                "title": "No SQL Injection Vulnerabilities Found",
                "description": "SQLMap did not detect any SQL injection vulnerabilities",
                "url": target["url"],
                "method": target["method"],
                "parameter_type": target["type"]
            })
        
        return findings
    
    def _extract_evidence_from_log(self, log_content: str) -> str:
        """Extract relevant evidence from SQLMap log"""
        lines = log_content.split('\n')
        evidence_lines = []
        
        for line in lines:
            if any(keyword in line.lower() for keyword in 
                   ['injectable', 'vulnerable', 'payload', 'database', 'error']):
                evidence_lines.append(line.strip())
        
        return '\n'.join(evidence_lines[:10])  # Limit to first 10 relevant lines
    
    def _extract_db_info(self, output: str) -> str:
        """Extract database information from SQLMap output"""
        lines = output.split('\n')
        db_info = []
        
        for line in lines:
            if any(keyword in line.lower() for keyword in 
                   ['database', 'dbms', 'version', 'user']):
                db_info.append(line.strip())
        
        return '\n'.join(db_info[:5])  # Limit to first 5 relevant lines
    
    def scan_url_direct(self, url: str, method: str = "GET", 
                       data: str = None, headers: Dict[str, str] = None,
                       options: Dict[str, Any] = None) -> Dict[str, Any]:
        """Scan a URL directly (without capture file)"""
        
        target = {
            "url": url,
            "method": method,
            "headers": headers or {},
            "data": data,
            "type": "direct"
        }
        
        findings = self._scan_target(target, options or {})
        
        return {
            "status": "completed",
            "findings": findings,
            "targets_scanned": 1,
            "total_findings": len([f for f in findings if f.get("type") != "error"])
        }
    
    def cleanup(self):
        """Clean up temporary files"""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except Exception as e:
            logger.warning("Failed to cleanup temp directory", error=str(e))

def create_sqlmap_worker():
    """Factory function to create SQLMap scanner"""
    try:
        return SQLMapScanner()
    except RuntimeError as e:
        logger.error("Failed to initialize SQLMap scanner", error=str(e))
        return None