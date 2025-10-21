# Certificate Generation Script for Koh-Popo IAST Proxy
# This creates a custom CA certificate for HTTPS interception

param(
    [string]$Domain = "koh-popo-proxy.local",
    [string]$OutputDir = "certs",
    [switch]$Help
)

if ($Help) {
    Write-Host @"
=======================================================
        KOH-POPO CERTIFICATE GENERATOR
=======================================================

USAGE:
    .\generate-certs.ps1 [options]

OPTIONS:
    -Domain      Domain name for certificate (default: koh-popo-proxy.local)
    -OutputDir   Output directory for certificates (default: certs)
    -Help        Show this help message

EXAMPLES:
    .\generate-certs.ps1
    .\generate-certs.ps1 -Domain "myproxy.local"

OUTPUT FILES:
    ca-cert.pem      # CA Certificate (install in Firefox)
    ca-key.pem       # CA Private Key  
    proxy-cert.pem   # Proxy Certificate
    proxy-key.pem    # Proxy Private Key
    install-guide.txt # Installation instructions

"@
    exit 0
}

# Create output directory
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
Set-Location $OutputDir

Write-Host "🔐 Generating certificates for Koh-Popo IAST Proxy..." -ForegroundColor Cyan
Write-Host ""

# Check if OpenSSL is available
$opensslAvailable = $false
try {
    $null = openssl version 2>$null
    $opensslAvailable = $true
    Write-Host "✅ OpenSSL found" -ForegroundColor Green
} catch {
    Write-Host "❌ OpenSSL not found" -ForegroundColor Red
}

if ($opensslAvailable) {
    Write-Host "🔑 Generating CA Certificate..." -ForegroundColor Yellow
    
    # Generate CA private key
    openssl genrsa -out ca-key.pem 2048 2>$null
    
    # Generate CA certificate
    $caConfig = @"
[req]
distinguished_name = req_distinguished_name
x509_extensions = v3_ca
prompt = no

[req_distinguished_name]
C = US
ST = Security
L = Testing
O = Koh-Popo IAST
OU = Security Testing
CN = Koh-Popo CA

[v3_ca]
basicConstraints = critical,CA:TRUE
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer:always
"@
    
    $caConfig | Out-File -FilePath "ca.conf" -Encoding ASCII
    
    openssl req -new -x509 -days 365 -key ca-key.pem -out ca-cert.pem -config ca.conf 2>$null
    
    Write-Host "🔑 Generating Proxy Certificate..." -ForegroundColor Yellow
    
    # Generate proxy private key
    openssl genrsa -out proxy-key.pem 2048 2>$null
    
    # Generate proxy certificate signing request
    $proxyConfig = @"
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = US
ST = Security
L = Testing
O = Koh-Popo IAST
OU = Security Testing
CN = $Domain

[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation,digitalSignature,keyEncipherment
subjectAltName = @alt_names

[alt_names]
DNS.1 = $Domain
DNS.2 = localhost
DNS.3 = *.local
IP.1 = 127.0.0.1
IP.2 = ::1
"@
    
    $proxyConfig | Out-File -FilePath "proxy.conf" -Encoding ASCII
    
    openssl req -new -key proxy-key.pem -out proxy.csr -config proxy.conf 2>$null
    
    # Sign the proxy certificate with CA
    openssl x509 -req -in proxy.csr -CA ca-cert.pem -CAkey ca-key.pem -CAcreateserial -out proxy-cert.pem -days 365 -extensions v3_req -extfile proxy.conf 2>$null
    
    # Clean up temporary files
    Remove-Item "ca.conf", "proxy.conf", "proxy.csr", "ca-cert.srl" -ErrorAction SilentlyContinue
    
    Write-Host "✅ Certificates generated successfully!" -ForegroundColor Green
    
    # Create installation guide
    $installGuide = @"
# Koh-Popo IAST Proxy Certificate Installation Guide

## Generated Files:
- ca-cert.pem      # Root CA Certificate (INSTALL THIS IN FIREFOX)
- ca-key.pem       # CA Private Key (keep secure)
- proxy-cert.pem   # Proxy Server Certificate  
- proxy-key.pem    # Proxy Server Private Key

## Firefox Installation Steps:

1. Open Firefox
2. Go to Settings (about:preferences)
3. Search for "certificates"
4. Click "View Certificates"
5. Go to "Authorities" tab
6. Click "Import"
7. Select the file: ca-cert.pem
8. Check "Trust this CA to identify websites"
9. Click OK

## Proxy Configuration:
# 1. Firefox Settings → Network Settings
# 2. Manual proxy configuration:
#    - HTTP Proxy: 127.0.0.1 Port: 6969
#    - HTTPS Proxy: 127.0.0.1 Port: 6969
#    - Use this proxy server for all protocols: ✓

## Verification:
1. Start Koh-Popo: .\kohStart.ps1
2. Visit: https://httpbin.org/ip
3. Check for no certificate warnings

## Security Note:
These certificates are for testing only. Do not use in production
without proper certificate management.
"@
    
    $installGuide | Out-File -FilePath "install-guide.txt" -Encoding UTF8
    
    Write-Host ""
    Write-Host "📋 Next Steps:" -ForegroundColor Cyan
    Write-Host "1. Install ca-cert.pem in Firefox (see install-guide.txt)" -ForegroundColor White
    Write-Host "2. Configure Firefox proxy to 127.0.0.1:6969" -ForegroundColor White
    Write-Host "3. Start Koh-Popo with .\kohStart.ps1" -ForegroundColor White
    Write-Host ""
    Write-Host "📄 Full instructions saved to: install-guide.txt" -ForegroundColor Yellow
    
} else {
    Write-Host ""
    Write-Host "⚠️  OpenSSL not found. Please install OpenSSL or use alternative method." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "📥 Install OpenSSL options:" -ForegroundColor Cyan
    Write-Host "1. Chocolatey: choco install openssl" -ForegroundColor White  
    Write-Host "2. Download: https://slproweb.com/products/Win32OpenSSL.html" -ForegroundColor White
    Write-Host "3. Git Bash (if installed): includes OpenSSL" -ForegroundColor White
    Write-Host ""
    
    # Create manual instructions
    $manualInstructions = @"
# Manual Certificate Setup for Firefox + Koh-Popo

## Option 1: Accept Certificate Warnings (Quick & Easy)
1. Configure Firefox proxy to 127.0.0.1:6969
2. Visit any HTTPS site
3. Click "Advanced" → "Accept Risk and Continue"
4. Continue browsing (warnings will appear for each new site)

## Option 2: Disable Certificate Checking (Testing Only)
1. In Firefox address bar, type: about:config
2. Search for: security.tls.insecure_fallback_hosts
3. Add domains you want to test (comma separated)
4. Or set security.mixed_content.block_active_content to false

## Option 3: Use HTTP Sites Only
1. Test with HTTP sites: http://httpbin.org/
2. Many APIs work over HTTP for testing

## Option 4: Install OpenSSL and Re-run Script
1. Install OpenSSL from: https://slproweb.com/products/Win32OpenSSL.html
2. Add to PATH: C:\Program Files\OpenSSL-Win64\bin
3. Re-run: .\generate-certs.ps1

## Proxy Configuration for Firefox:
# Settings → Network Settings → Manual proxy configuration:
# - HTTP Proxy: 127.0.0.1 Port: 6969  
# - HTTPS Proxy: 127.0.0.1 Port: 6969
# - Use this proxy server for all protocols: ✓
"@
    
    $manualInstructions | Out-File -FilePath "manual-setup-guide.txt" -Encoding UTF8
    Write-Host "📄 Manual setup instructions saved to: manual-setup-guide.txt" -ForegroundColor Yellow
}

Set-Location ..
Write-Host ""
Write-Host "🎯 Ready to test with Firefox on port 6969!" -ForegroundColor Green