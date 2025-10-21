# HTTPS Interception Setup for Koh-Popo IAST Proxy
# This script helps configure Firefox for proper HTTPS traffic capture

param(
    [switch]$InstallOpenSSL,
    [switch]$GenerateCerts,
    [switch]$ConfigureFirefox,
    [switch]$TestHTTPS,
    [switch]$Help
)

if ($Help) {
    Write-Host @"
=======================================================
        KOH-POPO HTTPS INTERCEPTION SETUP
=======================================================

USAGE:
    .\setup-https.ps1 [options]

OPTIONS:
    -InstallOpenSSL     Install OpenSSL via Chocolatey
    -GenerateCerts      Generate CA and proxy certificates
    -ConfigureFirefox   Show Firefox configuration steps
    -TestHTTPS          Test HTTPS interception
    -Help               Show this help message

EXAMPLES:
    .\setup-https.ps1 -InstallOpenSSL    # Install OpenSSL first
    .\setup-https.ps1 -GenerateCerts     # Generate certificates
    .\setup-https.ps1 -ConfigureFirefox  # Show Firefox setup
    .\setup-https.ps1 -TestHTTPS         # Test interception

FULL SETUP:
    .\setup-https.ps1 -InstallOpenSSL -GenerateCerts -ConfigureFirefox

"@
    exit 0
}

$Colors = @{
    Success = "Green"
    Warning = "Yellow"
    Error = "Red"
    Info = "Cyan"
    Primary = "Magenta"
}

function Write-Step { param($msg) Write-Host "[STEP] $msg" -ForegroundColor $Colors.Primary }
function Write-Success { param($msg) Write-Host "[OK] $msg" -ForegroundColor $Colors.Success }
function Write-Warning { param($msg) Write-Host "[WARN] $msg" -ForegroundColor $Colors.Warning }
function Write-Error { param($msg) Write-Host "[ERROR] $msg" -ForegroundColor $Colors.Error }
function Write-Info { param($msg) Write-Host "[INFO] $msg" -ForegroundColor $Colors.Info }

Write-Host ""
Write-Host "🔐 KOH-POPO HTTPS INTERCEPTION SETUP" -ForegroundColor $Colors.Primary
Write-Host "====================================="
Write-Host ""

if ($InstallOpenSSL) {
    Write-Step "Installing OpenSSL via Chocolatey..."
    
    # Check if Chocolatey is installed
    if (!(Get-Command choco -ErrorAction SilentlyContinue)) {
        Write-Warning "Chocolatey not found. Installing Chocolatey first..."
        Set-ExecutionPolicy Bypass -Scope Process -Force
        [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
        iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
        refreshenv
    }
    
    Write-Info "Installing OpenSSL..."
    choco install openssl -y
    refreshenv
    
    # Verify installation
    try {
        $opensslVersion = openssl version
        Write-Success "OpenSSL installed: $opensslVersion"
    } catch {
        Write-Error "OpenSSL installation failed"
        Write-Info "Manual installation: https://slproweb.com/products/Win32OpenSSL.html"
    }
}

if ($GenerateCerts) {
    Write-Step "Generating CA and Proxy Certificates..."
    
    # Create certs directory
    $certsDir = "certs"
    New-Item -ItemType Directory -Force -Path $certsDir | Out-Null
    $originalLocation = Get-Location
    Set-Location $certsDir
    
    try {
        # Check if OpenSSL is available
        $null = openssl version 2>$null
        
        Write-Info "Generating Root CA private key..."
        openssl genrsa -out ca-key.pem 4096 2>$null
        
        Write-Info "Generating Root CA certificate..."
        $caConfig = @"
[req]
distinguished_name = req_distinguished_name
x509_extensions = v3_ca
prompt = no

[req_distinguished_name]
C = US
ST = Testing
L = Security
O = Koh-Popo IAST
OU = Security Testing
CN = Koh-Popo Root CA

[v3_ca]
basicConstraints = critical,CA:TRUE
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer:always
"@
        $caConfig | Out-File -FilePath "ca.conf" -Encoding ASCII
        openssl req -new -x509 -days 3650 -key ca-key.pem -out ca-cert.pem -config ca.conf 2>$null
        
        Write-Info "Generating Proxy private key..."
        openssl genrsa -out proxy-key.pem 2048 2>$null
        
        Write-Info "Generating Proxy certificate..."
        $proxyConfig = @"
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = US
ST = Testing
L = Security
O = Koh-Popo IAST
OU = Security Testing
CN = koh-popo-proxy

[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth,clientAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = localhost
DNS.2 = *.local
DNS.3 = *.test
DNS.4 = *.example
DNS.5 = koh-popo-proxy
IP.1 = 127.0.0.1
IP.2 = ::1
"@
        $proxyConfig | Out-File -FilePath "proxy.conf" -Encoding ASCII
        openssl req -new -key proxy-key.pem -out proxy.csr -config proxy.conf 2>$null
        openssl x509 -req -in proxy.csr -CA ca-cert.pem -CAkey ca-key.pem -CAcreateserial -out proxy-cert.pem -days 365 -extensions v3_req -extfile proxy.conf 2>$null
        
        # Convert to PKCS12 for easier import
        Write-Info "Creating PKCS12 bundle..."
        openssl pkcs12 -export -out proxy.p12 -inkey proxy-key.pem -in proxy-cert.pem -certfile ca-cert.pem -password pass:koh-popo
        
        # Clean up temporary files
        Remove-Item "ca.conf", "proxy.conf", "proxy.csr", "ca-cert.srl" -ErrorAction SilentlyContinue
        
        Write-Success "Certificates generated successfully!"
        Write-Info "Files created:"
        Write-Host "  - ca-cert.pem (Root CA - INSTALL IN FIREFOX)"
        Write-Host "  - ca-key.pem (Root CA private key)"
        Write-Host "  - proxy-cert.pem (Proxy certificate)"
        Write-Host "  - proxy-key.pem (Proxy private key)"
        Write-Host "  - proxy.p12 (PKCS12 bundle)"
        
    } catch {
        Write-Error "Certificate generation failed. OpenSSL not found."
        Write-Info "Install OpenSSL first: .\setup-https.ps1 -InstallOpenSSL"
    }
    
    Set-Location $originalLocation
}

if ($ConfigureFirefox) {
    Write-Step "Firefox Configuration for HTTPS Interception"
    Write-Host ""
    
    Write-Info "STEP 1: Import CA Certificate"
    Write-Host "1. Open Firefox"
    Write-Host "2. Go to Settings (Ctrl+,)"
    Write-Host "3. Search for 'certificates'"
    Write-Host "4. Click 'View Certificates'"
    Write-Host "5. Go to 'Authorities' tab"
    Write-Host "6. Click 'Import...'"
    Write-Host "7. Select: certs\ca-cert.pem"
    Write-Host "8. ✅ Check 'Trust this CA to identify websites'"
    Write-Host "9. ✅ Check 'Trust this CA to identify email users'"
    Write-Host "10. Click 'OK'"
    Write-Host ""
    
    Write-Info "STEP 2: Configure Proxy"
    Write-Host "1. Firefox Settings → Network Settings"
    Write-Host "2. Select 'Manual proxy configuration'"
    Write-Host "3. HTTP Proxy: 127.0.0.1 Port: 6969"
    Write-Host "4. HTTPS Proxy: 127.0.0.1 Port: 6969"
    Write-Host "5. ✅ Check 'Use this proxy server for all protocols'"
    Write-Host "6. ✅ Check 'Proxy DNS when using SOCKS v5'"
    Write-Host "7. Click 'OK'"
    Write-Host ""
    
    Write-Info "STEP 3: Test Configuration"
    Write-Host "1. Restart Firefox"
    Write-Host "2. Visit: https://httpbin.org/ip"
    Write-Host "3. Should load without certificate warnings"
    Write-Host "4. Check Koh-Popo dashboard for captured traffic"
}

if ($TestHTTPS) {
    Write-Step "Testing HTTPS Interception..."
    
    # Check if Koh-Popo is running
    $agentRunning = Test-NetConnection -ComputerName "127.0.0.1" -Port 6969 -InformationLevel Quiet -WarningAction SilentlyContinue
    $serverRunning = Test-NetConnection -ComputerName "127.0.0.1" -Port 8000 -InformationLevel Quiet -WarningAction SilentlyContinue
    
    if ($agentRunning) {
        Write-Success "IAST Agent is running on port 6969"
    } else {
        Write-Error "IAST Agent not running. Start with: .\kohStart.ps1"
        return
    }
    
    if ($serverRunning) {
        Write-Success "FastAPI Server is running on port 8000"
    } else {
        Write-Warning "FastAPI Server not running, but agent can still capture"
    }
    
    Write-Info "Testing HTTPS interception..."
    Write-Host ""
    Write-Host "Manual Test Steps:"
    Write-Host "1. Configure Firefox proxy to 127.0.0.1:6969"
    Write-Host "2. Install CA certificate (certs\ca-cert.pem)"
    Write-Host "3. Visit these HTTPS sites:"
    Write-Host "   - https://httpbin.org/ip"
    Write-Host "   - https://httpbin.org/headers"
    Write-Host "   - https://api.github.com/user"
    Write-Host "   - https://www.google.com"
    Write-Host ""
    Write-Host "4. Check for captured traffic:"
    Write-Host "   - Dashboard: http://localhost:3000/dashboard-dark.html"
    Write-Host "   - Captures folder: agent\captures\"
    Write-Host ""
    
    # Check if there are any captures
    $capturesDir = "agent\captures"
    if (Test-Path $capturesDir) {
        $captureFiles = Get-ChildItem $capturesDir -Filter "*.koh" | Sort-Object LastWriteTime -Descending
        if ($captureFiles) {
            Write-Success "Found $($captureFiles.Count) capture files"
            Write-Info "Latest capture: $($captureFiles[0].Name) ($($captureFiles[0].LastWriteTime))"
        } else {
            Write-Warning "No capture files found yet"
        }
    }
}

# If no specific action requested, show summary
if (-not ($InstallOpenSSL -or $GenerateCerts -or $ConfigureFirefox -or $TestHTTPS)) {
    Write-Info "Quick HTTPS Interception Setup:"
    Write-Host ""
    Write-Host "1. Generate certificates:"
    Write-Host "   .\setup-https.ps1 -GenerateCerts"
    Write-Host ""
    Write-Host "2. Configure Firefox:"
    Write-Host "   .\setup-https.ps1 -ConfigureFirefox"
    Write-Host ""
    Write-Host "3. Test interception:"
    Write-Host "   .\setup-https.ps1 -TestHTTPS"
    Write-Host ""
    Write-Warning "OR use quick method: Accept certificate warnings in Firefox"
    Write-Host "   - Configure proxy to 127.0.0.1:6969"
    Write-Host "   - Visit HTTPS sites and click 'Accept Risk and Continue'"
}

Write-Host ""
Write-Host "🎯 Ready for HTTPS traffic interception!" -ForegroundColor $Colors.Success