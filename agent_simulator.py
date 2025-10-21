# Python IAST Agent Simulator
# Simulates the Go agent functionality for testing purposes

import json
import time
import os
import uuid
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import requests
import socket
from urllib.parse import urlparse, parse_qs

class IastAgentSimulator:
    def __init__(self, config_file="config.yaml"):
        self.config = self.load_config()
        self.captured_requests = []
        self.output_dir = "captures"
        os.makedirs(self.output_dir, exist_ok=True)
        
    def load_config(self):
        """Load configuration (simplified)"""
        return {
            "proxy_port": 6969,
            "target_domains": ["example.com", "test.local"],
            "output_dir": "captures",
            "server_url": "http://localhost:8000"
        }
        
    def capture_request(self, request_data):
        """Simulate capturing an HTTP request"""
        capture = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat(),
            "request": request_data.get("request", {}),
            "response": request_data.get("response", {})
        }
        
        self.captured_requests.append(capture)
        print(f"📡 Captured request: {capture['request'].get('method', 'GET')} {capture['request'].get('url', 'unknown')}")
        
    def create_sample_captures(self):
        """Create sample captured traffic for testing"""
        print("🎭 Creating sample captured traffic...")
        
        sample_requests = [
            {
                "request": {
                    "method": "GET",
                    "url": "http://example.com/users?id=1",
                    "headers": {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                        "Accept": "text/html,application/xhtml+xml",
                        "Host": "example.com"
                    },
                    "parameters": {"id": "1"}
                },
                "response": {
                    "status_code": 200,
                    "headers": {
                        "Content-Type": "text/html; charset=utf-8",
                        "Server": "nginx/1.18.0"
                    },
                    "body": "<html><body><h1>User Profile</h1><p>User ID: 1</p></body></html>"
                }
            },
            {
                "request": {
                    "method": "POST",
                    "url": "http://example.com/login",
                    "headers": {
                        "Content-Type": "application/x-www-form-urlencoded",
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
                    },
                    "body": "username=admin&password=secret123"
                },
                "response": {
                    "status_code": 302,
                    "headers": {
                        "Location": "/dashboard",
                        "Set-Cookie": "session_id=abc123def456; HttpOnly; Secure"
                    }
                }
            },
            {
                "request": {
                    "method": "GET",
                    "url": "http://example.com/search?q=test&category=all",
                    "headers": {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                        "Accept": "application/json"
                    },
                    "parameters": {"q": "test", "category": "all"}
                },
                "response": {
                    "status_code": 200,
                    "headers": {
                        "Content-Type": "application/json"
                    },
                    "body": '{"results": [{"id": 1, "title": "Test Result"}]}'
                }
            },
            {
                "request": {
                    "method": "PUT",
                    "url": "http://example.com/api/user/1",
                    "headers": {
                        "Content-Type": "application/json",
                        "Authorization": "Bearer token123"
                    },
                    "body": '{"name": "John Doe", "email": "john@example.com"}'
                },
                "response": {
                    "status_code": 200,
                    "headers": {
                        "Content-Type": "application/json"
                    },
                    "body": '{"success": true, "message": "User updated"}'
                }
            },
            {
                "request": {
                    "method": "DELETE",
                    "url": "http://example.com/api/user/2",
                    "headers": {
                        "Authorization": "Bearer token123"
                    }
                },
                "response": {
                    "status_code": 204,
                    "headers": {}
                }
            }
        ]
        
        for req_data in sample_requests:
            self.capture_request(req_data)
            time.sleep(0.1)  # Small delay to simulate real traffic
            
    def generate_koh_file(self):
        """Generate a .koh file from captured requests"""
        if not self.captured_requests:
            print("⚠️ No captured requests to save")
            return None
            
        koh_data = {
            "metadata": {
                "version": "1.0",
                "agent": "koh-agent-simulator",
                "created_at": datetime.now().isoformat(),
                "capture_count": len(self.captured_requests),
                "target_domains": self.config.get("target_domains", [])
            },
            "captures": self.captured_requests
        }
        
        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"capture_{timestamp}.koh"
        filepath = os.path.join(self.output_dir, filename)
        
        # Write to file
        with open(filepath, 'w') as f:
            json.dump(koh_data, f, indent=2)
            
        print(f"💾 Generated .koh file: {filepath}")
        print(f"📊 Contains {len(self.captured_requests)} captured requests")
        
        return filepath
        
    def upload_to_server(self, koh_file_path):
        """Upload .koh file to the server"""
        try:
            server_url = self.config.get("server_url", "http://localhost:8000")
            
            with open(koh_file_path, 'rb') as f:
                files = {'file': (os.path.basename(koh_file_path), f, 'application/json')}
                
                print(f"🚀 Uploading {os.path.basename(koh_file_path)} to {server_url}")
                response = requests.post(f"{server_url}/api/v1/upload", files=files, timeout=10)
                
            if response.status_code == 200:
                data = response.json()
                capture_id = data.get('capture_id')
                print(f"✅ Upload successful! Capture ID: {capture_id}")
                return capture_id
            else:
                print(f"❌ Upload failed: HTTP {response.status_code}")
                print(f"Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Upload error: {str(e)}")
            return None
            
    def trigger_scan(self, capture_id):
        """Trigger a security scan"""
        try:
            server_url = self.config.get("server_url", "http://localhost:8000")
            
            scan_data = {
                "capture_id": capture_id,
                "scan_types": ["sqlmap"]
            }
            
            print(f"🔍 Triggering security scan for capture {capture_id}")
            response = requests.post(f"{server_url}/api/v1/scans", json=scan_data, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                scan_ids = data.get('scan_ids', [])
                print(f"✅ Scan initiated! Scan IDs: {scan_ids}")
                return scan_ids
            else:
                print(f"❌ Scan failed: HTTP {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Scan error: {str(e)}")
            return None
            
    def check_server_connection(self):
        """Check if the server is reachable"""
        try:
            server_url = self.config.get("server_url", "http://localhost:8000")
            response = requests.get(f"{server_url}/health", timeout=5)
            
            if response.status_code == 200:
                print(f"✅ Server connection OK: {server_url}")
                return True
            else:
                print(f"⚠️ Server responded with HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Cannot connect to server: {str(e)}")
            return False
            
    def run_full_agent_test(self):
        """Run complete IAST agent simulation"""
        print("🤖 Koh-Popo IAST Agent Simulator")
        print("=" * 50)
        
        # Test 1: Check server connection
        if not self.check_server_connection():
            print("❌ Cannot connect to server. Make sure the server is running.")
            return False
            
        # Test 2: Create sample captures
        self.create_sample_captures()
        
        # Test 3: Generate .koh file
        koh_file = self.generate_koh_file()
        if not koh_file:
            print("❌ Failed to generate .koh file")
            return False
            
        # Test 4: Upload to server
        capture_id = self.upload_to_server(koh_file)
        if not capture_id:
            print("❌ Failed to upload file")
            return False
            
        # Test 5: Trigger scan
        scan_ids = self.trigger_scan(capture_id)
        if not scan_ids:
            print("❌ Failed to trigger scan")
            return False
            
        print("\n" + "=" * 50)
        print("🎉 IAST Agent Test Complete!")
        print(f"📁 Generated file: {koh_file}")
        print(f"🆔 Capture ID: {capture_id}")
        print(f"🔍 Scan IDs: {scan_ids}")
        print("\n✅ Agent simulation successful - ready for real Go implementation!")
        
        return True

def main():
    print("🚀 Testing Koh-Popo IAST Agent Functionality")
    print()
    
    # Create and run agent simulator
    agent = IastAgentSimulator()
    success = agent.run_full_agent_test()
    
    if success:
        print("\n🎯 Next: Test the React UI and CLI tool")
    else:
        print("\n🔧 Fix agent issues before proceeding")

if __name__ == "__main__":
    main()