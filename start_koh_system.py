#!/usr/bin/env python3
"""
Koh-Popo Complete System Launcher
Starts all components: API Server, Dashboard, MITM Proxy
"""

import subprocess
import time
import sys
import os

def start_component(name, command, delay=2):
    """Start a system component"""
    print(f"🚀 Starting {name}...")
    try:
        if sys.platform == "win32":
            # Windows - start in new window
            subprocess.Popen([
                "powershell", "-Command",
                f"Start-Process powershell -ArgumentList '-NoExit', '-Command', 'cd \"{os.getcwd()}\"; {command}' -WindowStyle Normal"
            ])
        else:
            # Linux/Mac
            subprocess.Popen(command, shell=True)
        
        print(f"✅ {name} starting...")
        time.sleep(delay)
        return True
    except Exception as e:
        print(f"❌ Failed to start {name}: {e}")
        return False

def main():
    print("=" * 60)
    print("🎯 KOH-POPO SECURITY FRAMEWORK - COMPLETE STARTUP")
    print("=" * 60)
    
    components = [
        ("API Server (FastAPI)", "python enhanced_server.py"),
        ("Dashboard Server", "python -m http.server 3000"),
        ("MITM Proxy", "python start_mitm_proxy.py"),
    ]
    
    success_count = 0
    for name, command in components:
        if start_component(name, command):
            success_count += 1
        time.sleep(1)
    
    print("\n" + "=" * 60)
    print(f"🎉 STARTUP COMPLETE: {success_count}/{len(components)} components started")
    print("=" * 60)
    
    if success_count == len(components):
        print("\n✅ ALL SYSTEMS OPERATIONAL:")
        print("   🔧 API Server: http://localhost:8000")
        print("   🌐 Dashboard: http://localhost:3000/dashboard-dark.html")
        print("   🔗 MITM Proxy: 127.0.0.1:9696")
        print("\n🔧 BROWSER SETUP:")
        print("   HTTP Proxy: 127.0.0.1:9696")
        print("   HTTPS Proxy: 127.0.0.1:9696")
        print("\n🎯 Ready for security testing!")
    else:
        print(f"\n⚠️  Only {success_count} components started successfully")
    
    print("\n⛔ Press Ctrl+C to stop all services")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")

if __name__ == "__main__":
    main()