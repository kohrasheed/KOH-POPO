#!/usr/bin/env python3
"""
Koh-Popo MITM Proxy Launcher
Properly launches mitmproxy with all security features
"""

import sys
import os
from mitmproxy.tools import main

def start_mitm_proxy():
    """Start MITM proxy with Koh-Popo agent"""
    print("🚀 Starting Koh-Popo MITM Proxy...")
    print("📁 Agent: agent/mitm_agent.py")
    print("🔧 Config: agent/mitm_config")
    print("🌐 Port: 9696")
    print("🔗 Configure browser proxy: 127.0.0.1:9696")
    print("⛔ To stop: Press Ctrl+C")
    print("-" * 50)
    
    # Set up command line arguments for mitmproxy
    sys.argv = [
        'mitmdump',
        '-s', 'agent/mitm_agent.py',  # Our security agent
        '--set', 'confdir=agent/mitm_config',  # Config directory
        '--listen-port', '9696',  # Proxy port
        '--set', 'web_open_browser=false',  # Don't auto-open browser
        '--set', 'ssl_insecure=true',  # Allow self-signed certs for testing
    ]
    
    # Start mitmproxy
    try:
        main.mitmdump()
    except KeyboardInterrupt:
        print("\n🛑 MITM Proxy stopped")
    except Exception as e:
        print(f"❌ Error starting MITM proxy: {e}")

if __name__ == "__main__":
    start_mitm_proxy()