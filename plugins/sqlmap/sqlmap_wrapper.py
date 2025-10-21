#!/usr/bin/env python3
"""
SQLMap Plugin Wrapper for Koh-Popo
Executes SQLMap against captured requests and processes results
"""

import os
import sys
import json
import subprocess
import tempfile
import urllib.parse
from pathlib import Path
import re
from typing import Dict, List, Optional, Any

def log(message: str, level: str = "INFO"):
    """Simple logging to stderr"""
    print(f"[{level}] {message}", file=sys.stderr)

class SQLMapWrapper:
    def __init__(self):
        self.workspace = Path("/workspace")
        self.output_dir = self.workspace / "output"
        self.output_dir.mkdir(exist_ok=True)
        
        # Configuration from environment
        self.capture_file = os.getenv("CAPTURE_FILE")
        self.target_url = os.getenv("TARGET_URL")
        self.risk_level = int(os.getenv("CONFIG_RISK_LEVEL", "2"))
        self.level = int(os.getenv("CONFIG_LEVEL", "2"))
        self.allow_exploit = os.getenv("CONFIG_ALLOW_EXPLOIT", "false").lower() == "true"
        self.threads = int(os.getenv("CONFIG_THREADS", "3"))
        self.timeout = int(os.getenv("CONFIG_TIMEOUT", "1800"))
        
        log(f"SQLMap wrapper initialized with risk={self.risk_level}, level={self.level}")
    
    def load_capture_data(self) -> Optional[Dict]:
        """Load and parse .koh capture file"""
        if not self.capture_file or not os.path.exists(self.capture_file):
            log(f"Capture file not found: {self.capture_file}", "ERROR")
            return None
        
        try:
            with open(self.capture_file, 'r') as f:
                data = json.load(f)
            log(f"Loaded capture data for {data.get('domain', 'unknown')}")
            return data
        except Exception as e:
            log(f"Failed to parse capture file: {e}", "ERROR")
            return None
    
    def extract_targets_from_capture(self, capture_data: Dict) -> List[Dict[str, str]]:
        """Extract testable targets from capture data"""
        targets = []
        
        request = capture_data.get("request", {})
        method = request.get("method", "GET")
        path = request.get("path", "/")
        domain = capture_data.get("domain", "")
        
        # Build full URL
        scheme = "https" if "443" in str(domain) or path.startswith("https") else "http"
        if not domain.startswith(("http://", "https://")):
            base_url = f"{scheme}://{domain}"
        else:
            base_url = domain
        
        full_url = urllib.parse.urljoin(base_url, path)
        
        # Extract parameters for testing
        parsed_url = urllib.parse.urlparse(full_url)
        
        # GET parameters
        if parsed_url.query:
            targets.append({
                "url": f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}?{parsed_url.query}",
                "method": "GET",
                "type": "url_params"
            })
        
        # POST data if available
        body = request.get("body")
        if method in ["POST", "PUT", "PATCH"] and body:
            targets.append({
                "url": f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}",
                "method": method,
                "data": body,
                "type": "post_data"
            })
        
        # If no parameters found, test the URL anyway
        if not targets:
            targets.append({
                "url": full_url,
                "method": method,
                "type": "simple"
            })
        
        log(f"Extracted {len(targets)} targets from capture")
        return targets
    
    def build_sqlmap_command(self, target: Dict[str, str]) -> List[str]:
        """Build SQLMap command for a target"""
        
        cmd = [
            "python3", "/opt/sqlmap/sqlmap.py",
            "--batch",  # Non-interactive
            "--random-agent",
            f"--level={self.level}",
            f"--risk={self.risk_level}",
            f"--threads={self.threads}",
            "--timeout=30",
            "--retries=2",
            f"--output-dir={self.output_dir}",
        ]
        
        # Add URL
        cmd.extend(["-u", target["url"]])
        
        # Add method and data for POST requests
        if target.get("data"):
            cmd.extend(["--data", target["data"]])
        
        # Add headers (simplified)
        cmd.extend(["--user-agent", "Mozilla/5.0 (compatible; Koh-Popo/1.0)"])
        
        # Techniques to test
        cmd.append("--technique=BEUSTQ")  # Boolean, Error, Union, Stacked, Time, Query
        
        # Database enumeration (non-destructive)
        cmd.extend([
            "--dbs",           # Enumerate databases
            "--tables",        # Enumerate tables
            "--columns",       # Enumerate columns
            "--count",         # Count entries
        ])
        
        # Limit data extraction unless exploit is allowed
        if not self.allow_exploit:
            cmd.append("--no-cast")
            cmd.append("--hex")
        else:
            log("Destructive testing enabled", "WARNING")
            cmd.append("--dump")
        
        return cmd
    
    def run_sqlmap(self, target: Dict[str, str]) -> Dict[str, Any]:
        """Execute SQLMap against a target"""
        
        cmd = self.build_sqlmap_command(target)
        log(f"Running SQLMap: {' '.join(cmd[:10])}...")  # Don't log full command for security
        
        try:
            # Create target-specific output directory
            target_output = self.output_dir / f"target_{hash(target['url']) % 10000}"
            target_output.mkdir(exist_ok=True)
            
            # Run SQLMap
            result = subprocess.run(
                cmd,
                cwd=str(target_output),
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            # Save raw output
            with open(target_output / "sqlmap_output.log", "w") as f:
                f.write("STDOUT:\n")
                f.write(result.stdout)
                f.write("\nSTDERR:\n") 
                f.write(result.stderr)
            
            return {
                "success": True,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "output_dir": str(target_output)
            }
            
        except subprocess.TimeoutExpired:
            log(f"SQLMap timed out after {self.timeout} seconds", "WARNING")
            return {"success": False, "error": "Timeout"}
        except Exception as e:
            log(f"SQLMap execution failed: {e}", "ERROR")
            return {"success": False, "error": str(e)}
    
    def parse_sqlmap_output(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse SQLMap output to extract findings"""
        
        findings = []
        
        if not result.get("success"):
            return findings
        
        stdout = result.get("stdout", "")
        stderr = result.get("stderr", "")
        
        # Check for injection indicators
        injection_found = False
        
        # Common SQLMap success indicators
        success_patterns = [
            r"Parameter.*appears to be.*injectable",
            r"sqlmap identified the following injection point",
            r"retrieved.*entries",
            r"Database.*\[.*\]",
            r"Table.*\[.*\]"
        ]
        
        for pattern in success_patterns:
            if re.search(pattern, stdout, re.IGNORECASE):
                injection_found = True
                break
        
        if injection_found:
            # Extract database information
            databases = self._extract_databases(stdout)
            tables = self._extract_tables(stdout)
            injection_types = self._extract_injection_types(stdout)
            
            # Create finding
            finding = {
                "title": "SQL Injection Vulnerability Detected",
                "description": self._build_description(stdout, injection_types),
                "severity": self._determine_severity(injection_types, databases),
                "cvss_score": self._calculate_cvss(injection_types),
                "confidence": 0.9,  # High confidence for SQLMap findings
                "evidence": [
                    {
                        "type": "sqlmap_output",
                        "content": stdout[:2000],  # Truncate for storage
                        "metadata": {
                            "databases": databases,
                            "tables": tables,
                            "injection_types": injection_types
                        }
                    }
                ],
                "reproduction_steps": self._build_reproduction_steps(result),
                "remediation": [
                    "Use parameterized queries (prepared statements)",
                    "Validate and sanitize all user inputs",
                    "Apply principle of least privilege to database accounts",
                    "Use stored procedures where appropriate",
                    "Implement proper error handling to avoid information disclosure"
                ]
            }
            
            findings.append(finding)
            log(f"SQL injection detected: {injection_types}")
        else:
            log("No SQL injection vulnerabilities detected")
        
        return findings
    
    def _extract_databases(self, output: str) -> List[str]:
        """Extract database names from SQLMap output"""
        databases = []
        
        # Look for database enumeration output
        db_pattern = r"available databases \[(\d+)\]:(.*?)(?=\n\w|\n\n|$)"
        match = re.search(db_pattern, output, re.DOTALL | re.IGNORECASE)
        
        if match:
            db_text = match.group(2)
            # Extract individual database names
            for line in db_text.split('\n'):
                line = line.strip()
                if line and line.startswith('[*]'):
                    db_name = line.replace('[*]', '').strip()
                    if db_name:
                        databases.append(db_name)
        
        return databases
    
    def _extract_tables(self, output: str) -> List[str]:
        """Extract table names from SQLMap output"""
        tables = []
        
        # Look for table enumeration
        table_patterns = [
            r"Table: (\w+)",
            r"\[(\d+) tables?\]",
            r"\|\s+(\w+)\s+\|"  # Table format
        ]
        
        for pattern in table_patterns:
            matches = re.findall(pattern, output, re.IGNORECASE)
            tables.extend(matches)
        
        return list(set(tables))  # Remove duplicates
    
    def _extract_injection_types(self, output: str) -> List[str]:
        """Extract SQL injection types found"""
        types = []
        
        type_patterns = {
            "boolean": r"boolean-based blind",
            "error": r"error-based",
            "union": r"UNION query",
            "time": r"time-based blind", 
            "stacked": r"stacked queries"
        }
        
        for inj_type, pattern in type_patterns.items():
            if re.search(pattern, output, re.IGNORECASE):
                types.append(inj_type)
        
        return types
    
    def _build_description(self, output: str, injection_types: List[str]) -> str:
        """Build vulnerability description"""
        desc = "SQL injection vulnerability detected using automated testing. "
        
        if injection_types:
            desc += f"Injection types found: {', '.join(injection_types)}. "
        
        desc += "This vulnerability allows an attacker to manipulate SQL queries and potentially access, modify, or delete database contents."
        
        return desc
    
    def _determine_severity(self, injection_types: List[str], databases: List[str]) -> str:
        """Determine vulnerability severity"""
        
        # High risk injection types
        high_risk = ["union", "stacked", "error"]
        
        if any(t in injection_types for t in high_risk):
            return "HIGH"
        elif databases:  # Database access confirmed
            return "HIGH" 
        elif injection_types:  # Any injection confirmed
            return "MEDIUM"
        else:
            return "LOW"
    
    def _calculate_cvss(self, injection_types: List[str]) -> float:
        """Calculate CVSS score based on injection types"""
        
        base_score = 7.5  # Base SQL injection score
        
        # Adjust based on injection capabilities
        if "union" in injection_types:
            base_score = min(9.0, base_score + 1.0)
        if "stacked" in injection_types:
            base_score = min(9.5, base_score + 1.5)
        if "error" in injection_types:
            base_score = min(8.5, base_score + 0.5)
        
        return round(base_score, 1)
    
    def _build_reproduction_steps(self, result: Dict[str, Any]) -> List[str]:
        """Build reproduction steps"""
        
        steps = [
            "1. Configure SQLMap with appropriate risk and level settings",
            "2. Execute SQLMap against the vulnerable parameter",
            "3. Observe successful injection confirmation",
            "4. Review extracted database information"
        ]
        
        # Add specific command if safe to log
        if result.get("output_dir"):
            steps.append(f"5. Review detailed output in {result['output_dir']}")
        
        return steps
    
    def run(self):
        """Main execution method"""
        
        log("Starting SQLMap wrapper execution")
        
        findings = []
        
        try:
            # Load capture data or use direct target
            if self.capture_file:
                capture_data = self.load_capture_data()
                if not capture_data:
                    raise Exception("Failed to load capture data")
                
                targets = self.extract_targets_from_capture(capture_data)
            elif self.target_url:
                targets = [{"url": self.target_url, "method": "GET", "type": "direct"}]
            else:
                raise Exception("No target URL or capture file provided")
            
            # Test each target
            for i, target in enumerate(targets):
                log(f"Testing target {i+1}/{len(targets)}: {target['url']}")
                
                result = self.run_sqlmap(target)
                target_findings = self.parse_sqlmap_output(result)
                findings.extend(target_findings)
            
            # Write results
            result_data = {
                "success": True,
                "findings": findings,
                "metadata": {
                    "tool": "sqlmap",
                    "version": "1.8.2", 
                    "targets_tested": len(targets),
                    "vulnerabilities_found": len(findings)
                }
            }
            
            with open(self.workspace / "result.json", "w") as f:
                json.dump(result_data, f, indent=2)
            
            log(f"SQLMap execution completed. Found {len(findings)} vulnerabilities.")
            
        except Exception as e:
            log(f"SQLMap wrapper failed: {e}", "ERROR")
            
            # Write error result
            error_result = {
                "success": False,
                "error": str(e),
                "findings": [],
                "metadata": {"tool": "sqlmap"}
            }
            
            with open(self.workspace / "result.json", "w") as f:
                json.dump(error_result, f, indent=2)
            
            sys.exit(1)

if __name__ == "__main__":
    wrapper = SQLMapWrapper()
    wrapper.run()