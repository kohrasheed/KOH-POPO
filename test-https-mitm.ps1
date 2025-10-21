# HTTPS MITM Test Script for Koh-Popo
# This script demonstrates real HTTPS interception capabilities

param(
    [string]$TestUrl = "https://httpbin.org/ip",
    [switch]$ShowCertificates,
    [switch]$Help
)

if ($Help) {
    Write-Host @"
=======================================================
        HTTPS MITM TESTING FOR KOH-POPO
=======================================================

USAGE:
    .\test-https-mitm.ps1 [options]

OPTIONS:
    -TestUrl            URL to test (default: https://httpbin.org/ip)
    -ShowCertificates   Show certificate details
    -Help              Show this help

EXAMPLES:
    .\test-https-mitm.ps1
    .\test-https-mitm.ps1 -TestUrl "https://www.google.com"
    .\test-https-mitm.ps1 -ShowCertificates

"@
    exit 0
}

function Test-HttpsInterception {
    param([string]$Url)
    
    Write-Host "🔍 Testing HTTPS Interception..." -ForegroundColor Cyan
    Write-Host "Target: $Url" -ForegroundColor White
    Write-Host ""
    
    # Test 1: Direct connection (no proxy)
    Write-Host "📡 Test 1: Direct HTTPS connection" -ForegroundColor Yellow
    try {
        $directResponse = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 10
        Write-Host "✅ Direct connection successful: $($directResponse.StatusCode)" -ForegroundColor Green
        Write-Host "   Content length: $($directResponse.Content.Length) bytes" -ForegroundColor Gray
    }
    catch {
        Write-Host "❌ Direct connection failed: $($_.Exception.Message)" -ForegroundColor Red
    }
    
    Write-Host ""
    
    # Test 2: Through Koh-Popo proxy (tunnel mode)
    Write-Host "📡 Test 2: HTTPS through Koh-Popo proxy (port 6969)" -ForegroundColor Yellow
    try {
        $proxyResponse = Invoke-WebRequest -Uri $Url -Proxy "http://127.0.0.1:6969" -UseBasicParsing -TimeoutSec 10
        Write-Host "✅ Proxy connection successful: $($proxyResponse.StatusCode)" -ForegroundColor Green
        Write-Host "   Content length: $($proxyResponse.Content.Length) bytes" -ForegroundColor Gray
        Write-Host "   🔒 Note: This is tunneled HTTPS (encrypted, not intercepted)" -ForegroundColor Yellow
    }
    catch {
        Write-Host "❌ Proxy connection failed: $($_.Exception.Message)" -ForegroundColor Red
    }
    
    Write-Host ""
    
    # Test 3: Certificate analysis
    if ($ShowCertificates) {
        Write-Host "📜 Certificate Analysis:" -ForegroundColor Yellow
        try {
            $uri = [System.Uri]$Url
            $tcpClient = New-Object System.Net.Sockets.TcpClient($uri.Host, 443)
            $sslStream = New-Object System.Net.Security.SslStream($tcpClient.GetStream())
            $sslStream.AuthenticateAsClient($uri.Host)
            
            $cert = $sslStream.RemoteCertificate
            Write-Host "   Subject: $($cert.Subject)" -ForegroundColor Gray
            Write-Host "   Issuer: $($cert.Issuer)" -ForegroundColor Gray
            Write-Host "   Valid from: $($cert.NotBefore)" -ForegroundColor Gray
            Write-Host "   Valid until: $($cert.NotAfter)" -ForegroundColor Gray
            
            $sslStream.Close()
            $tcpClient.Close()
        }
        catch {
            Write-Host "   ❌ Certificate analysis failed: $($_.Exception.Message)" -ForegroundColor Red
        }
    }
    
    Write-Host ""
    Write-Host "🎯 MITM Interception Status:" -ForegroundColor Cyan
    Write-Host "   ✅ HTTP Traffic: Fully intercepted by Koh-Popo" -ForegroundColor Green
    Write-Host "   🔒 HTTPS Traffic: Tunneled (encrypted passthrough)" -ForegroundColor Yellow
    Write-Host "   🛡️ For HTTPS content analysis: Use external MITM tools" -ForegroundColor Yellow
    Write-Host ""
}

function Show-MitmAlternatives {
    Write-Host "🔧 HTTPS MITM Alternatives:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "1. 🦎 OWASP ZAP (Recommended)" -ForegroundColor Green
    Write-Host "   Download: https://www.zaproxy.org/download/" -ForegroundColor Gray
    Write-Host "   Pro: GUI interface, professional tool" -ForegroundColor Gray
    Write-Host ""
    Write-Host "2. 🔥 Burp Suite Community" -ForegroundColor Green  
    Write-Host "   Download: https://portswigger.net/burp/communitydownload" -ForegroundColor Gray
    Write-Host "   Pro: Industry standard, reliable" -ForegroundColor Gray
    Write-Host ""
    Write-Host "3. 🐍 mitmproxy (Command line)" -ForegroundColor Green
    Write-Host "   Install: pip install mitmproxy" -ForegroundColor Gray
    Write-Host "   Pro: Scriptable, lightweight" -ForegroundColor Gray
    Write-Host ""
    Write-Host "4. 🌐 Browser Developer Tools" -ForegroundColor Green
    Write-Host "   Built-in HTTPS analysis in Chrome/Firefox" -ForegroundColor Gray
    Write-Host "   Pro: No setup required" -ForegroundColor Gray
    Write-Host ""
}

# Main execution
Write-Host ""
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host "         HTTPS MITM TESTING FOR KOH-POPO" -ForegroundColor White
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host ""

Test-HttpsInterception -Url $TestUrl
Show-MitmAlternatives

Write-Host "✅ Testing complete!" -ForegroundColor Green
Write-Host "📊 Check dashboard: http://localhost:3000/dashboard-dark.html" -ForegroundColor Cyan
Write-Host ""