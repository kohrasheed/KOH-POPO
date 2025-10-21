"""
Fresh MITM Setup for Koh-Popo - Simple Working Version
"""

import subprocess
import sys
import time
import requests
import os

def main():
    print("🛡️ KOH-POPO FRESH MITM SETUP")
    print("="*40)
    
    # Step 1: Check mitmproxy
    try:
        import mitmproxy
        print("✅ mitmproxy available")
    except ImportError:
        print("❌ mitmproxy not found. Install with: pip install mitmproxy")
        return
    
    # Step 2: Start Koh-Popo backend
    print("\n🚀 Starting Koh-Popo backend...")
    
    backend_cmd = ["powershell", "-Command", ".\\kohStart.ps1 -NoAgent"]
    try:
        backend_process = subprocess.Popen(backend_cmd, cwd=os.getcwd())
        print("✅ Backend starting...")
        
        # Wait for API
        print("⏳ Waiting for API server...")
        for i in range(30):
            try:
                response = requests.get("http://localhost:8000/health", timeout=2)
                if response.status_code == 200:
                    print("✅ API server ready")
                    break
            except:
                time.sleep(1)
        else:
            print("⚠️ API server may still be starting...")
        
    except Exception as e:
        print(f"❌ Backend failed: {e}")
        return
    
    # Step 3: Start mitmweb
    print("\n🌐 Starting mitmweb...")
    
    mitm_cmd = [
        sys.executable, "-m", "mitmproxy.tools.web",
        "--listen-port", "8080",
        "--web-port", "8081",
        "--set", "confdir=.mitm"
    ]
    
    try:
        mitm_process = subprocess.Popen(mitm_cmd)
        print("✅ mitmweb starting...")
        
        # Wait a bit for startup
        time.sleep(5)
        
    except Exception as e:
        print(f"❌ mitmweb failed: {e}")
        return
    
    # Step 4: Show configuration
    print("\n" + "="*50)
    print("🎉 MITM SETUP COMPLETE!")
    print("="*50)
    print()
    print("🔧 BROWSER PROXY CONFIGURATION:")
    print("   HTTP Proxy:  127.0.0.1:8080")
    print("   HTTPS Proxy: 127.0.0.1:8080")
    print()
    print("📜 CERTIFICATE:")
    print("   Visit: http://mitm.it")
    print("   Download and install browser certificate")
    print()
    print("🌐 ACCESS POINTS:")
    print("   MITM Web:    http://localhost:8081")
    print("   Dashboard:   http://localhost:3000/dashboard-dark.html")
    print("   API:         http://localhost:8000")
    print()
    print("🧪 TEST:")
    print("   Visit: https://httpbin.org/ip")
    print()
    print("Press Ctrl+C to stop...")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping...")
        mitm_process.terminate()
        backend_process.terminate()
        print("✅ Stopped")

if __name__ == "__main__":
    main()