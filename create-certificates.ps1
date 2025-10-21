# 🔐 Koh-Popo Certificate Generator for HTTPS Interception
# Generates CA and proxy certificates for seamless HTTPS interception

param(
    [string]$Domain = "koh-popo-proxy.local",
    [string]$OutputDir = "certs"
)

Write-Host ""
Write-Host "🔐 KOH-POPO CERTIFICATE GENERATOR" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Domain: $Domain" -ForegroundColor White
Write-Host "Output: $OutputDir" -ForegroundColor White
Write-Host ""

# Create output directory
if (!(Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
    Write-Host "📁 Created directory: $OutputDir" -ForegroundColor Green
}

# Use Git's OpenSSL
$opensslPath = "${env:ProgramFiles}\Git\usr\bin\openssl.exe"

if (!(Test-Path $opensslPath)) {
    Write-Host "❌ OpenSSL not found at: $opensslPath" -ForegroundColor Red
    Write-Host "Please install Git for Windows or OpenSSL manually" -ForegroundColor Yellow
    exit 1
}

Write-Host "✅ Using OpenSSL: $opensslPath" -ForegroundColor Green
Write-Host ""

try {
    # Step 1: Generate CA private key
    Write-Host "🔑 Step 1: Generating CA private key..." -ForegroundColor Yellow
    & $opensslPath genrsa -out "$OutputDir\ca-key.pem" 2048
    if ($LASTEXITCODE -ne 0) { throw "Failed to generate CA private key" }
    Write-Host "✅ CA private key generated" -ForegroundColor Green

    # Step 2: Generate CA certificate
    Write-Host "📜 Step 2: Generating CA certificate..." -ForegroundColor Yellow
    & $opensslPath req -new -x509 -days 365 -key "$OutputDir\ca-key.pem" -out "$OutputDir\ca-cert.pem" -subj "/CN=Koh-Popo Root CA/O=Koh-Popo IAST/C=US"
    if ($LASTEXITCODE -ne 0) { throw "Failed to generate CA certificate" }
    Write-Host "✅ CA certificate generated" -ForegroundColor Green

    # Step 3: Generate proxy private key
    Write-Host "🔐 Step 3: Generating proxy private key..." -ForegroundColor Yellow
    & $opensslPath genrsa -out "$OutputDir\proxy-key.pem" 2048
    if ($LASTEXITCODE -ne 0) { throw "Failed to generate proxy private key" }
    Write-Host "✅ Proxy private key generated" -ForegroundColor Green

    # Step 4: Create certificate configuration
    Write-Host "📋 Step 4: Creating certificate config..." -ForegroundColor Yellow
    $certConfig = @"
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
CN = $Domain
O = Koh-Popo Proxy
C = US

[v3_req]
keyUsage = keyEncipherment, dataEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = $Domain
DNS.2 = localhost
DNS.3 = *.local
DNS.4 = *.com
DNS.5 = *.org
DNS.6 = *.net
IP.1 = 127.0.0.1
IP.2 = ::1
"@

    $certConfig | Out-File -FilePath "$OutputDir\proxy.conf" -Encoding ASCII
    Write-Host "✅ Certificate config created" -ForegroundColor Green

    # Step 5: Generate proxy certificate signing request
    Write-Host "📝 Step 5: Generating proxy certificate request..." -ForegroundColor Yellow
    & $opensslPath req -new -key "$OutputDir\proxy-key.pem" -out "$OutputDir\proxy.csr" -config "$OutputDir\proxy.conf"
    if ($LASTEXITCODE -ne 0) { throw "Failed to generate proxy CSR" }
    Write-Host "✅ Proxy certificate request generated" -ForegroundColor Green

    # Step 6: Sign the proxy certificate with CA
    Write-Host "✍️  Step 6: Signing proxy certificate..." -ForegroundColor Yellow
    & $opensslPath x509 -req -in "$OutputDir\proxy.csr" -CA "$OutputDir\ca-cert.pem" -CAkey "$OutputDir\ca-key.pem" -CAcreateserial -out "$OutputDir\proxy-cert.pem" -days 365 -extensions v3_req -extfile "$OutputDir\proxy.conf"
    if ($LASTEXITCODE -ne 0) { throw "Failed to sign proxy certificate" }
    Write-Host "✅ Proxy certificate signed" -ForegroundColor Green

    # Clean up temporary files
    Remove-Item "$OutputDir\proxy.csr" -ErrorAction SilentlyContinue
    Remove-Item "$OutputDir\proxy.conf" -ErrorAction SilentlyContinue

    Write-Host ""
    Write-Host "🎉 CERTIFICATES GENERATED SUCCESSFULLY!" -ForegroundColor Green
    Write-Host "=======================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "📁 Generated files in '$OutputDir':" -ForegroundColor Cyan
    Write-Host "   • ca-cert.pem     - Root CA certificate (INSTALL IN FIREFOX)" -ForegroundColor White
    Write-Host "   • ca-key.pem      - CA private key" -ForegroundColor White
    Write-Host "   • proxy-cert.pem  - Proxy certificate" -ForegroundColor White
    Write-Host "   • proxy-key.pem   - Proxy private key" -ForegroundColor White
    Write-Host ""

    # Create Firefox installation guide
    $firefoxGuide = @"
FIREFOX CERTIFICATE INSTALLATION GUIDE

Step 1: Install CA Certificate in Firefox
1. Open Firefox
2. Go to Settings (about:preferences)
3. Search for certificates
4. Click View Certificates
5. Go to Authorities tab
6. Click Import...
7. Select: $OutputDir\ca-cert.pem
8. Check Trust this CA to identify websites
9. Click OK

Step 2: Configure Firefox Proxy
1. Firefox Settings - Network Settings
2. Manual proxy configuration:
   HTTP Proxy: 127.0.0.1:6969
   HTTPS Proxy: 127.0.0.1:6969
   Check: Use this proxy server for all protocols

Step 3: Test HTTPS Interception
1. Start Koh-Popo: .\kohStart.ps1
2. Visit: https://httpbin.org/ip
3. No certificate warnings!
4. Check dashboard: http://localhost:3000

Security Note: These certificates are for testing only.
"@

    $firefoxGuide | Out-File -FilePath "firefox-certificate-guide.txt" -Encoding UTF8

    Write-Host "📋 NEXT STEPS:" -ForegroundColor Yellow
    Write-Host "1. Install ca-cert.pem in Firefox (see firefox-certificate-guide.txt)" -ForegroundColor White
    Write-Host "2. Configure Firefox proxy to 127.0.0.1:6969" -ForegroundColor White
    Write-Host "3. Restart Koh-Popo to load certificates" -ForegroundColor White
    Write-Host ""
    Write-Host "📄 Full instructions saved to: firefox-certificate-guide.txt" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "🎯 Ready for seamless HTTPS interception!" -ForegroundColor Green

} catch {
    Write-Host ""
    Write-Host "❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Please check the error above and try again." -ForegroundColor Yellow
    exit 1
}