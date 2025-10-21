#!/usr/bin/env python3
"""
Fresh MITM Approach for Koh-Popo
Using mitmproxy with proper setup
"""

import subprocess
import sys
import time
import requests
import os

def check_prerequisites():
    """Check if all prerequisites are installed"""
    print("🔍 Checking prerequisites...")
    
    # Check Python
    try:
        python_version = sys.version
        print(f"✅ Python: {python_version.split()[0]}")
    except:
        print("❌ Python not found")
        return False
    
    # Check mitmproxy
    try:
        import mitmproxy
        print("✅ mitmproxy: Available")
    except ImportError:
        print("❌ mitmproxy not found")
        print("   Install with: pip install mitmproxy")
        return False
    
    return True

def start_koh_popo_backend():
    """Start Koh-Popo backend services only"""
    print("🚀 Starting Koh-Popo backend services...")
    
    # Start the backend without the Go agent
    cmd = ["powershell", "-Command", "cd '$PWD'; .\\kohStart.ps1 -NoAgent"]
    
    try:
        process = subprocess.Popen(cmd, shell=True)
        print("✅ Backend services starting...")
        
        # Wait for services to be ready
        print("⏳ Waiting for API server...")
        for i in range(30):  # Wait up to 30 seconds
            try:
                response = requests.get("http://localhost:8000/health", timeout=2)
                if response.status_code == 200:
                    print("✅ Koh-Popo API server is ready")
                    return True
            except:
                time.sleep(1)
        
        print("❌ API server failed to start")
        return False
        
    except Exception as e:
        print(f"❌ Failed to start backend: {e}")
        return False

def start_mitmweb():
    """Start mitmproxy with web interface"""
    print("🌐 Starting mitmproxy with web interface...")
    
    # Create mitm directory for certificates
    os.makedirs(".mitm", exist_ok=True)
    
    cmd = [
        sys.executable, "-m", "mitmproxy.tools.web",
        "--listen-port", "8080",
        "--web-port", "8081", 
        "--set", "confdir=.mitm",
        "--set", "web_open_browser=false"
    ]
    
    try:
        process = subprocess.Popen(cmd)
        print("✅ mitmweb starting...")
        
        # Wait for web interface to be ready
        print("⏳ Waiting for web interface...")
        for i in range(15):
            try:
                response = requests.get("http://localhost:8081", timeout=2)
                if response.status_code == 200:
                    print("✅ mitmweb is ready")
                    return process
            except:
                time.sleep(1)
        
        print("⚠️ mitmweb may still be starting...")
        return process
        
    except Exception as e:
        print(f"❌ Failed to start mitmweb: {e}")
        return None

def create_simple_integration():
    """Create a simple integration script"""
    integration_code = '''#!/usr/bin/env python3
"""
Simple mitmproxy addon for Koh-Popo integration
"""

import json
import requests
import uuid
from datetime import datetime
from mitmproxy import http

class SimpleKohPopoAddon:
    def __init__(self):
        self.api_url = "http://localhost:8000"
        print("🛡️ Koh-Popo MITM addon loaded")
        
    def request(self, flow: http.HTTPFlow) -> None:
        """Capture requests"""
        print(f"📨 {flow.request.method} {flow.request.pretty_url}")
        
    def response(self, flow: http.HTTPFlow) -> None:
        """Capture responses and send to Koh-Popo"""
        try:
            capture = {
                "id": str(uuid.uuid4()),
                "method": flow.request.method,
                "url": flow.request.pretty_url,
                "headers": dict(flow.request.headers),
                "body": self.safe_decode(flow.request.content),
                "response_status": flow.response.status_code,
                "response_headers": dict(flow.response.headers),
                "response_body": self.safe_decode(flow.response.content),
                "timestamp": datetime.now().isoformat(),
                "source": "mitmweb-https",
                "intercepted": True
            }
            
            # Send to Koh-Popo API
            requests.post(f"{self.api_url}/captures", json=capture, timeout=2)
            print(f"✅ Captured: {flow.request.method} {flow.request.pretty_url}")
            
        except Exception as e:
            print(f"⚠️ Capture failed: {e}")
    
    def safe_decode(self, content):
        if not content:
            return ""
        try:
            return content.decode('utf-8')
        except:
            return f"<binary: {len(content)} bytes>"

addons = [SimpleKohPopoAddon()]
'''
    
    with open("simple_addon.py", "w") as f:
        f.write(integration_code)
    
    print("✅ Created simple_addon.py")

def show_configuration():
    """Show configuration instructions"""
    print("\n" + "="*60)
    print("🎉 MITM SETUP COMPLETE!")
    print("="*60)
    print()
    print("🔧 BROWSER CONFIGURATION:")
    print("   HTTP Proxy:  127.0.0.1:8080")
    print("   HTTPS Proxy: 127.0.0.1:8080")
    print("   ✅ Use proxy for all protocols")
    print()
    print("📜 CERTIFICATE INSTALLATION:")
    print("   1. Visit: http://mitm.it")
    print("   2. Download certificate for your browser")
    print("   3. Install in browser certificate store")
    print()
    print("🌐 ACCESS POINTS:")
    print("   MITM Web Interface: http://localhost:8081")
    print("   Koh-Popo Dashboard: http://localhost:3000/dashboard-dark.html")
    print("   Koh-Popo API:       http://localhost:8000")
    print()
    print("🧪 TEST HTTPS INTERCEPTION:")
    print("   Visit: https://httpbin.org/ip")
    print("   Check captures in both interfaces")
    print()
    print("Press Ctrl+C to stop all services")

def main():
    print("🛡️ KOH-POPO FRESH MITM SETUP")
    print("="*40)
    print()
    
    # Check prerequisites
    if not check_prerequisites():
        print("Please install missing prerequisites and try again.")
        return
    
    # Start backend services
    if not start_koh_popo_backend():
        print("Backend services failed to start")
        return
    
    # Create integration
    create_simple_integration()
    
    # Start mitmweb
    mitm_process = start_mitmweb()
    if not mitm_process:
        print("mitmweb failed to start")
        return
    
    # Show configuration
    show_configuration()
    
    try:
        # Keep running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping services...")
        if mitm_process:
            mitm_process.terminate()
        print("✅ All services stopped")

if __name__ == "__main__":
    main()
'''