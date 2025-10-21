# Simple Certificate Generator for Koh-Popo HTTPS Interception
param(
    [string]$Domain = "koh-popo-proxy.local",
    [string]$OutputDir = "certs"
)

Write-Host "Generating certificates for HTTPS interception..." -ForegroundColor Cyan

# Create output directory
if (!(Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
    Write-Host "Created directory: $OutputDir" -ForegroundColor Green
}

# Use Git's OpenSSL
$opensslPath = "${env:ProgramFiles}\Git\usr\bin\openssl.exe"

if (!(Test-Path $opensslPath)) {
    Write-Host "ERROR: OpenSSL not found at: $opensslPath" -ForegroundColor Red
    exit 1
}

Write-Host "Using OpenSSL: $opensslPath" -ForegroundColor Green

# Generate CA private key
Write-Host "Generating CA private key..." -ForegroundColor Yellow
& $opensslPath genrsa -out "$OutputDir\ca-key.pem" 2048

# Generate CA certificate
Write-Host "Generating CA certificate..." -ForegroundColor Yellow
& $opensslPath req -new -x509 -days 365 -key "$OutputDir\ca-key.pem" -out "$OutputDir\ca-cert.pem" -subj "/CN=Koh-Popo Root CA/O=Koh-Popo IAST/C=US"

# Generate proxy private key
Write-Host "Generating proxy private key..." -ForegroundColor Yellow
& $opensslPath genrsa -out "$OutputDir\proxy-key.pem" 2048

# Create certificate config
$certConfig = "distinguished_name = req_distinguished_name`n"
$certConfig += "req_extensions = v3_req`n"
$certConfig += "prompt = no`n"
$certConfig += "`n"
$certConfig += "[req_distinguished_name]`n"
$certConfig += "CN = $Domain`n"
$certConfig += "O = Koh-Popo Proxy`n"
$certConfig += "C = US`n"
$certConfig += "`n"
$certConfig += "[v3_req]`n"
$certConfig += "keyUsage = keyEncipherment, dataEncipherment`n"
$certConfig += "extendedKeyUsage = serverAuth`n"
$certConfig += "subjectAltName = @alt_names`n"
$certConfig += "`n"
$certConfig += "[alt_names]`n"
$certConfig += "DNS.1 = $Domain`n"
$certConfig += "DNS.2 = localhost`n"
$certConfig += "DNS.3 = *.local`n"
$certConfig += "DNS.4 = *.com`n"
$certConfig += "DNS.5 = *.org`n"
$certConfig += "IP.1 = 127.0.0.1`n"

$certConfig | Out-File -FilePath "$OutputDir\proxy.conf" -Encoding ASCII

# Generate proxy certificate signing request
Write-Host "Generating proxy certificate request..." -ForegroundColor Yellow
& $opensslPath req -new -key "$OutputDir\proxy-key.pem" -out "$OutputDir\proxy.csr" -config "$OutputDir\proxy.conf"

# Sign the proxy certificate with CA
Write-Host "Signing proxy certificate..." -ForegroundColor Yellow
& $opensslPath x509 -req -in "$OutputDir\proxy.csr" -CA "$OutputDir\ca-cert.pem" -CAkey "$OutputDir\ca-key.pem" -CAcreateserial -out "$OutputDir\proxy-cert.pem" -days 365 -extensions v3_req -extfile "$OutputDir\proxy.conf"

# Clean up
Remove-Item "$OutputDir\proxy.csr" -ErrorAction SilentlyContinue
Remove-Item "$OutputDir\proxy.conf" -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "CERTIFICATES GENERATED SUCCESSFULLY!" -ForegroundColor Green
Write-Host ""
Write-Host "Generated files in '$OutputDir':" -ForegroundColor Cyan
Write-Host "  - ca-cert.pem     (Install in Firefox)" -ForegroundColor White
Write-Host "  - ca-key.pem      (CA private key)" -ForegroundColor White
Write-Host "  - proxy-cert.pem  (Proxy certificate)" -ForegroundColor White
Write-Host "  - proxy-key.pem   (Proxy private key)" -ForegroundColor White
Write-Host ""

# Create installation guide
$guide = "FIREFOX CERTIFICATE INSTALLATION GUIDE`n"
$guide += "`n"
$guide += "Step 1: Install CA Certificate in Firefox`n"
$guide += "1. Open Firefox`n"
$guide += "2. Go to Settings (about:preferences)`n"
$guide += "3. Search for 'certificates'`n"
$guide += "4. Click 'View Certificates'`n"
$guide += "5. Go to 'Authorities' tab`n"
$guide += "6. Click 'Import...'`n"
$guide += "7. Select: $OutputDir\ca-cert.pem`n"
$guide += "8. Check 'Trust this CA to identify websites'`n"
$guide += "9. Click 'OK'`n"
$guide += "`n"
$guide += "Step 2: Configure Firefox Proxy`n"
$guide += "1. Firefox Settings -> Network Settings`n"
$guide += "2. Manual proxy configuration:`n"
$guide += "   HTTP Proxy: 127.0.0.1:6969`n"
$guide += "   HTTPS Proxy: 127.0.0.1:6969`n"
$guide += "   Check: Use this proxy server for all protocols`n"
$guide += "`n"
$guide += "Step 3: Test HTTPS Interception`n"
$guide += "1. Start Koh-Popo: .\kohStart.ps1`n"
$guide += "2. Visit: https://httpbin.org/ip`n"
$guide += "3. No certificate warnings!`n"
$guide += "4. Check dashboard: http://localhost:3000`n"

$guide | Out-File -FilePath "firefox-certificate-guide.txt" -Encoding UTF8

Write-Host "NEXT STEPS:" -ForegroundColor Yellow
Write-Host "1. Install ca-cert.pem in Firefox (see firefox-certificate-guide.txt)" -ForegroundColor White
Write-Host "2. Configure Firefox proxy to 127.0.0.1:6969" -ForegroundColor White
Write-Host "3. Restart Koh-Popo to load certificates" -ForegroundColor White
Write-Host ""
Write-Host "Full instructions saved to: firefox-certificate-guide.txt" -ForegroundColor Cyan
Write-Host ""
Write-Host "Ready for seamless HTTPS interception!" -ForegroundColor Green