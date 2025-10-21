# Koh-Popo MITM Setup Guide
# Fresh approach using Burp Suite Community Edition

Write-Host @"
🛡️ KOH-POPO MITM SETUP - FRESH START
=====================================

We'll use Burp Suite Community Edition for reliable HTTPS MITM.
This is the industry standard and most reliable approach.

SETUP STEPS:
1. Download Burp Suite Community Edition
2. Configure Burp as MITM proxy  
3. Export captures to Koh-Popo
4. Start integrated system

"@ -ForegroundColor Cyan

# Step 1: Download Burp Suite
function Download-BurpSuite {
    Write-Host "📥 Step 1: Download Burp Suite Community Edition" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Download from: https://portswigger.net/burp/communitydownload" -ForegroundColor White
    Write-Host ""
    Write-Host "✅ FREE Community Edition includes:" -ForegroundColor Green
    Write-Host "   - Full HTTPS MITM proxy" -ForegroundColor Gray
    Write-Host "   - Certificate management" -ForegroundColor Gray  
    Write-Host "   - Traffic capture and analysis" -ForegroundColor Gray
    Write-Host "   - Export capabilities" -ForegroundColor Gray
    Write-Host ""
    
    $download = Read-Host "Have you downloaded Burp Suite? (y/n)"
    return $download -eq "y"
}

# Step 2: Alternative - Use mitmweb (web interface)
function Setup-Mitmweb {
    Write-Host "🌐 Alternative: mitmweb (Web Interface)" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Starting mitmproxy with web interface..." -ForegroundColor White
    
    try {
        # Start mitmweb on port 8081 (web interface) and proxy on 8080
        Start-Process -FilePath "python" -ArgumentList "-m","mitmproxy.tools.web","--listen-port","8080","--web-port","8081" -NoNewWindow
        
        Start-Sleep 3
        
        Write-Host "✅ mitmweb started!" -ForegroundColor Green
        Write-Host ""
        Write-Host "🔧 CONFIGURATION:" -ForegroundColor Cyan
        Write-Host "   Proxy: http://127.0.0.1:8080" -ForegroundColor White
        Write-Host "   Web Interface: http://127.0.0.1:8081" -ForegroundColor White
        Write-Host "   Certificate: http://mitm.it" -ForegroundColor White
        Write-Host ""
        
        return $true
    }
    catch {
        Write-Host "❌ Failed to start mitmweb" -ForegroundColor Red
        return $false
    }
}

# Step 3: Start Koh-Popo Backend
function Start-KohPopoBackend {
    Write-Host "🚀 Step 3: Starting Koh-Popo Backend Services" -ForegroundColor Yellow
    Write-Host ""
    
    # Start only the API server and dashboard (no agent)
    Start-Process -FilePath "powershell" -ArgumentList "-Command","cd '$PWD'; .\kohStart.ps1 -NoAgent" -NoNewWindow
    
    # Wait for services to start
    Write-Host "Waiting for services to start..." -ForegroundColor Gray
    Start-Sleep 10
    
    # Check if API is running
    try {
        $response = Invoke-WebRequest "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 5
        if ($response.StatusCode -eq 200) {
            Write-Host "✅ Koh-Popo API server running" -ForegroundColor Green
            return $true
        }
    }
    catch {
        Write-Host "❌ Koh-Popo API server failed to start" -ForegroundColor Red
        return $false
    }
}

# Step 4: Integration Script
function Create-BurpIntegration {
    Write-Host "🔗 Step 4: Creating Burp Suite Integration" -ForegroundColor Yellow
    Write-Host ""
    
    $integrationScript = @'
"""
Burp Suite to Koh-Popo Integration Script
Run this script to export Burp captures to Koh-Popo
"""

import json
import requests
import uuid
from datetime import datetime

def export_burp_to_kohpopo(burp_export_file):
    """Export Burp Suite captures to Koh-Popo API"""
    
    api_url = "http://localhost:8000"
    
    try:
        with open(burp_export_file, 'r') as f:
            burp_data = json.load(f)
        
        for item in burp_data:
            capture = {
                "id": str(uuid.uuid4()),
                "method": item.get("method", "GET"),
                "url": item.get("url", ""),
                "headers": item.get("request_headers", {}),
                "body": item.get("request_body", ""),
                "response_status": item.get("status_code", 200),
                "response_headers": item.get("response_headers", {}),
                "response_body": item.get("response_body", ""),
                "timestamp": datetime.now().isoformat(),
                "source": "burp-suite-mitm",
                "intercepted": True
            }
            
            response = requests.post(f"{api_url}/captures", json=capture)
            if response.status_code == 200:
                print(f"✅ Exported: {capture['method']} {capture['url']}")
            else:
                print(f"❌ Failed: {capture['url']}")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python burp_integration.py <burp_export.json>")
        sys.exit(1)
    
    export_burp_to_kohpopo(sys.argv[1])
'@

    $integrationScript | Out-File -FilePath "burp_integration.py" -Encoding UTF8
    Write-Host "✅ Created burp_integration.py" -ForegroundColor Green
    Write-Host ""
}

# Main execution
function Start-MitmSetup {
    Write-Host "🎯 Choose MITM Approach:" -ForegroundColor Cyan
    Write-Host "1. Burp Suite Community (Recommended - Most Reliable)" -ForegroundColor White
    Write-Host "2. mitmweb (Web Interface - Quick Start)" -ForegroundColor White
    Write-Host ""
    
    $choice = Read-Host "Enter choice (1 or 2)"
    
    switch ($choice) {
        "1" {
            if (Download-BurpSuite) {
                Write-Host "🎉 Burp Suite Setup Complete!" -ForegroundColor Green
                Write-Host ""
                Write-Host "NEXT STEPS:" -ForegroundColor Yellow
                Write-Host "1. Start Burp Suite" -ForegroundColor White
                Write-Host "2. Go to Proxy tab → Options" -ForegroundColor White  
                Write-Host "3. Set proxy listener to 127.0.0.1:8080" -ForegroundColor White
                Write-Host "4. Configure browser to use proxy 127.0.0.1:8080" -ForegroundColor White
                Write-Host "5. Install Burp CA certificate in browser" -ForegroundColor White
                Write-Host ""
            }
        }
        "2" {
            if (Setup-Mitmweb) {
                Write-Host "🎉 mitmweb Setup Complete!" -ForegroundColor Green
                Write-Host ""
                Write-Host "NEXT STEPS:" -ForegroundColor Yellow
                Write-Host "1. Open web interface: http://127.0.0.1:8081" -ForegroundColor White
                Write-Host "2. Configure browser proxy: 127.0.0.1:8080" -ForegroundColor White
                Write-Host "3. Install certificate: http://mitm.it" -ForegroundColor White
                Write-Host ""
            }
        }
        default {
            Write-Host "❌ Invalid choice" -ForegroundColor Red
            return
        }
    }
    
    # Start backend services
    if (Start-KohPopoBackend) {
        Create-BurpIntegration
        
        Write-Host "🎉 MITM SETUP COMPLETE!" -ForegroundColor Green
        Write-Host ""
        Write-Host "🌐 Access Points:" -ForegroundColor Cyan
        Write-Host "   Dashboard: http://localhost:3000/dashboard-dark.html" -ForegroundColor White
        Write-Host "   API: http://localhost:8000" -ForegroundColor White
        if ($choice -eq "2") {
            Write-Host "   MITM Web: http://localhost:8081" -ForegroundColor White
        }
        Write-Host ""
        Write-Host "✅ Ready for HTTPS MITM testing!" -ForegroundColor Green
    }
}

# Run the setup
Start-MitmSetup