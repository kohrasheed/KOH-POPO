"""
Standalone mitmproxy launcher for Koh-Popo HTTPS MITM
"""

import subprocess
import sys
import time
import requests

def check_api_server():
    """Check if Koh-Popo API is running"""
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        return response.status_code == 200
    except:
        return False

def start_mitmproxy():
    """Start mitmproxy with integration"""
    print("🛡️ Starting mitmproxy for HTTPS MITM...")
    
    # Check if API server is running
    if not check_api_server():
        print("❌ Koh-Popo API server not running on port 8000")
        print("   Please start it first with: .\\kohStart.ps1")
        return False
    
    print("✅ Koh-Popo API server is running")
    
    # Start mitmproxy
    cmd = [
        sys.executable, "-m", "mitmproxy.tools.dump",
        "-s", "simple_mitm_addon.py",
        "--listen-port", "8080",
        "--set", "confdir=.mitm"
    ]
    
    print(f"🚀 Starting: {' '.join(cmd)}")
    
    try:
        # Start the process
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        
        print("✅ mitmproxy started successfully!")
        print("📡 MITM Proxy listening on: http://127.0.0.1:8080")
        print("")
        print("🔧 BROWSER CONFIGURATION:")
        print("   HTTP/HTTPS Proxy: 127.0.0.1:8080")
        print("   Certificate: Visit http://mitm.it")
        print("")
        print("🌐 Dashboard: http://localhost:3000/dashboard-dark.html")
        print("")
        print("Press Ctrl+C to stop...")
        
        # Monitor the process
        while True:
            line = process.stdout.readline()
            if line:
                print(f"MITM: {line.strip()}")
            elif process.poll() is not None:
                break
            time.sleep(0.1)
                
    except KeyboardInterrupt:
        print("\n🛑 Stopping mitmproxy...")
        process.terminate()
        process.wait()
        print("✅ mitmproxy stopped")
    except Exception as e:
        print(f"❌ Error starting mitmproxy: {e}")
        return False
    
    return True

if __name__ == "__main__":
    start_mitmproxy()