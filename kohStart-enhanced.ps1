# Enhanced Koh-Popo Startup with HTTPS Alternatives
param(
    [switch]$UseStandardProxy,    # Use only Koh-Popo native proxy
    [switch]$UseMitmproxy,        # Use mitmproxy for HTTPS interception
    [switch]$UseDualProxy,        # Use both Koh-Popo (HTTP) + mitmproxy (HTTPS)
    [switch]$InstallMitmproxy,    # Install mitmproxy first
    [switch]$Help
)

if ($Help) {
    Write-Host @"
=======================================================
        KOH-POPO ENHANCED STARTUP SCRIPT
              HTTPS ALTERNATIVES
=======================================================

USAGE:
    .\kohStart-enhanced.ps1 [options]

PROXY OPTIONS:
    -UseStandardProxy    Use only Koh-Popo native proxy (HTTP + tunnel HTTPS)
    -UseMitmproxy        Use mitmproxy for HTTPS interception only
    -UseDualProxy        Use Koh-Popo for HTTP + mitmproxy for HTTPS (recommended)
    -InstallMitmproxy    Install mitmproxy via pip first

EXAMPLES:
    .\kohStart-enhanced.ps1 -UseDualProxy        # Best option: dual proxy setup
    .\kohStart-enhanced.ps1 -UseMitmproxy        # mitmproxy only for HTTPS
    .\kohStart-enhanced.ps1 -UseStandardProxy    # Native Koh-Popo only

BROWSER CONFIGURATION:
    Dual Proxy Mode:     HTTP: 127.0.0.1:6969, HTTPS: 127.0.0.1:8080
    mitmproxy Only:      HTTP/HTTPS: 127.0.0.1:8080
    Standard Proxy:      HTTP/HTTPS: 127.0.0.1:6969

"@
    exit 0
}

# Set default if no mode specified
if (-not $UseStandardProxy -and -not $UseMitmproxy -and -not $UseDualProxy) {
    $UseDualProxy = $true
    Write-Host "🎯 No mode specified, using dual proxy mode (recommended)" -ForegroundColor Yellow
}

# Configuration
$ProjectPath = Get-Location
$AgentPath = Join-Path $ProjectPath "agent"

function Write-Status { param($msg) Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $msg" -ForegroundColor Cyan }
function Write-Success { param($msg) Write-Host "[$(Get-Date -Format 'HH:mm:ss')] ✅ $msg" -ForegroundColor Green }
function Write-Error { param($msg) Write-Host "[$(Get-Date -Format 'HH:mm:ss')] ❌ $msg" -ForegroundColor Red }
function Write-Warning { param($msg) Write-Host "[$(Get-Date -Format 'HH:mm:ss')] ⚠️ $msg" -ForegroundColor Yellow }

function Install-Mitmproxy {
    Write-Status "Installing mitmproxy..."
    
    # Check if Python is available
    try {
        $pythonVersion = & python --version 2>$null
        Write-Success "Python available: $pythonVersion"
    }
    catch {
        Write-Error "Python not found. Please install Python 3.8+ first."
        return $false
    }
    
    # Install mitmproxy
    try {
        Write-Status "Installing mitmproxy via pip..."
        & python -m pip install mitmproxy --upgrade 2>$null
        
        # Verify installation
        try {
            # Test if we can import mitmproxy
            $mitmTest = & python -c "import mitmproxy; print('mitmproxy', mitmproxy.__version__)" 2>$null
            if ($mitmTest) {
                Write-Success "mitmproxy installed successfully: $mitmTest"
                return $true
            } else {
                Write-Error "mitmproxy installation verification failed"
                return $false
            }
        } catch {
            Write-Error "mitmproxy installation verification failed"
            return $false
        }
    }
    catch {
        Write-Error "Failed to install mitmproxy: $($_.Exception.Message)"
        return $false
    }
}

function Start-KohPopoServices {
    Write-Status "Starting Koh-Popo core services..."
    
    # Use the existing startup script for core services
    $originalPath = Get-Location
    Set-Location $ProjectPath
    
    if ($UseStandardProxy) {
        & .\kohStart.ps1
    } else {
        # Start without the agent for dual proxy mode
        & .\kohStart.ps1 -NoAgent
    }
    
    Set-Location $originalPath
    return $true
}

function Start-KohPopoAgent {
    param([string]$Mode = "standard")
    
    Write-Status "Starting Koh-Popo Agent in $Mode mode..."
    
    Set-Location $AgentPath
    
    # Build the enhanced agent
    if (Test-Path "main-fixed.go") {
        & go build -o koh-agent.exe main-fixed.go
    } else {
        & go build -o koh-agent.exe .
    }
    
    if (-not (Test-Path "koh-agent.exe")) {
        Write-Error "Failed to build Koh-Popo agent"
        return $false
    }
    
    # Start agent based on mode
    if ($Mode -eq "tunnel") {
        $agentJob = Start-Job -ScriptBlock {
            param($AgentPath)
            Set-Location $AgentPath
            & .\koh-agent.exe --tunnel-only
        } -ArgumentList $AgentPath
    } else {
        $agentJob = Start-Job -ScriptBlock {
            param($AgentPath)
            Set-Location $AgentPath
            & .\koh-agent.exe
        } -ArgumentList $AgentPath
    }
    
    Start-Sleep -Seconds 3
    
    # Verify agent started
    $portCheck = netstat -ano | findstr ":6969" 2>$null
    if ($portCheck) {
        Write-Success "Koh-Popo Agent started on port 6969"
        return $true
    } else {
        Write-Error "Koh-Popo Agent failed to start"
        return $false
    }
}

function Start-MitmproxyIntegration {
    Write-Status "Starting mitmproxy with Koh-Popo integration..."
    
    # Check if mitmproxy is available
    try {
        # Try direct mitmdump command first
        $mitmVersion = & mitmdump --version 2>$null
        if ($mitmVersion) {
            Write-Success "mitmproxy available: $($mitmVersion[0])"
        } else {
            # Fallback to Python module approach
            $mitmTest = & python -c "import mitmproxy; print('mitmproxy module available')" 2>$null
            if ($mitmTest) {
                Write-Success "mitmproxy available via Python module"
            } else {
                throw "mitmproxy not accessible"
            }
        }
    }
    catch {
        Write-Error "mitmproxy not found. Use -InstallMitmproxy to install."
        return $false
    }
    
    # Check if integration script exists
    $integrationScript = Join-Path $ProjectPath "mitmproxy_koh_integration.py"
    if (-not (Test-Path $integrationScript)) {
        Write-Error "Integration script not found: $integrationScript"
        return $false
    }
    
    # Verify Koh-Popo API is running
    try {
        $apiCheck = Invoke-WebRequest "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 5
        Write-Success "Koh-Popo API is running"
    }
    catch {
        Write-Error "Koh-Popo API not accessible. Make sure core services are running."
        return $false
    }
    
    # Start mitmproxy with integration
    Write-Status "Starting mitmproxy on port 8080..."
    $mitmJob = Start-Job -ScriptBlock {
        param($ProjectPath, $IntegrationScript)
        Set-Location $ProjectPath
        # Try mitmdump command first, fallback to Python module
        try {
            & mitmdump -s $IntegrationScript --listen-port 8080 --set confdir=.mitm 2>$null
        } catch {
            # Fallback to Python module approach
            & python -m mitmproxy.tools.dump -s $IntegrationScript --listen-port 8080 --set confdir=.mitm
        }
    } -ArgumentList $ProjectPath, $integrationScript
    
    Start-Sleep -Seconds 3
    
    # Verify mitmproxy started
    $portCheck = netstat -ano | findstr ":8080" 2>$null
    if ($portCheck) {
        Write-Success "mitmproxy started on port 8080"
        return $true
    } else {
        Write-Error "mitmproxy failed to start"
        return $false
    }
}

function Show-ProxyConfiguration {
    Write-Host ""
    Write-Host "========================================================" -ForegroundColor Magenta
    Write-Host "             PROXY CONFIGURATION GUIDE" -ForegroundColor White
    Write-Host "========================================================" -ForegroundColor Magenta
    Write-Host ""
    
    if ($UseStandardProxy) {
        Write-Host "🔧 BROWSER PROXY SETTINGS:" -ForegroundColor Yellow
        Write-Host "   HTTP Proxy:  127.0.0.1:6969" -ForegroundColor White
        Write-Host "   HTTPS Proxy: 127.0.0.1:6969" -ForegroundColor White
        Write-Host "   ✅ Use proxy for all protocols" -ForegroundColor Green
        Write-Host ""
        Write-Host "⚠️  HTTPS NOTE: Certificate warnings will appear" -ForegroundColor Yellow
        Write-Host "   Click 'Advanced' → 'Accept Risk and Continue'" -ForegroundColor White
    }
    elseif ($UseMitmproxy) {
        Write-Host "🔧 BROWSER PROXY SETTINGS:" -ForegroundColor Yellow
        Write-Host "   HTTP Proxy:  127.0.0.1:8080" -ForegroundColor White
        Write-Host "   HTTPS Proxy: 127.0.0.1:8080" -ForegroundColor White
        Write-Host "   ✅ Use proxy for all protocols" -ForegroundColor Green
        Write-Host ""
        Write-Host "📜 CERTIFICATE INSTALLATION:" -ForegroundColor Yellow
        Write-Host "   1. Visit: http://mitm.it" -ForegroundColor White
        Write-Host "   2. Download certificate for your browser" -ForegroundColor White
        Write-Host "   3. Install in browser's certificate store" -ForegroundColor White
    }
    else { # Dual proxy
        Write-Host "🔧 DUAL PROXY CONFIGURATION:" -ForegroundColor Yellow
        Write-Host "   Option A - Use mitmproxy for all traffic:" -ForegroundColor Cyan
        Write-Host "      HTTP Proxy:  127.0.0.1:8080" -ForegroundColor White
        Write-Host "      HTTPS Proxy: 127.0.0.1:8080" -ForegroundColor White
        Write-Host "      Certificate: http://mitm.it" -ForegroundColor White
        Write-Host ""
        Write-Host "   Option B - Separate HTTP/HTTPS:" -ForegroundColor Cyan
        Write-Host "      HTTP Proxy:  127.0.0.1:6969 (Koh-Popo)" -ForegroundColor White
        Write-Host "      HTTPS Proxy: 127.0.0.1:8080 (mitmproxy)" -ForegroundColor White
        Write-Host ""
        Write-Host "   🎯 RECOMMENDED: Use Option A for simplicity" -ForegroundColor Green
    }
    
    Write-Host ""
    Write-Host "🌐 ACCESS POINTS:" -ForegroundColor Yellow
    Write-Host "   Dashboard: http://localhost:3000/dashboard-dark.html" -ForegroundColor White
    Write-Host "   API:       http://localhost:8000" -ForegroundColor White
    Write-Host "   Health:    http://localhost:8000/health" -ForegroundColor White
    Write-Host ""
    Write-Host "🎯 TEST URLS:" -ForegroundColor Yellow
    Write-Host "   HTTP:  http://httpbin.org/ip" -ForegroundColor White
    Write-Host "   HTTPS: https://httpbin.org/ip" -ForegroundColor White
    Write-Host ""
}

# Main execution
Write-Host ""
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host "        KOH-POPO ENHANCED STARTUP" -ForegroundColor White
Write-Host "           HTTPS ALTERNATIVES" -ForegroundColor White
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host ""

try {
    $success = $true
    
    # Install mitmproxy if requested
    if ($InstallMitmproxy) {
        if (-not (Install-Mitmproxy)) {
            $success = $false
        } else {
            Write-Host ""
            Write-Host "✅ mitmproxy installation complete!" -ForegroundColor Green
            Write-Host "   Now run: .\kohStart-enhanced.ps1 -UseDualProxy" -ForegroundColor Cyan
            exit 0
        }
    }
    
    # Start core services
    if (-not (Start-KohPopoServices)) {
        $success = $false
    }
    
    # Start proxy components based on mode
    if ($UseStandardProxy) {
        Write-Status "Standard proxy mode: Using native Koh-Popo agent only"
        # Agent already started by kohStart.ps1
    }
    elseif ($UseMitmproxy) {
        Write-Status "mitmproxy mode: Using mitmproxy for HTTPS interception"
        if (-not (Start-MitmproxyIntegration)) {
            $success = $false
        }
    }
    else { # Dual proxy
        Write-Status "Dual proxy mode: Koh-Popo (HTTP) + mitmproxy (HTTPS)"
        
        # Start Koh-Popo agent in tunnel mode for HTTP
        if (-not (Start-KohPopoAgent -Mode "tunnel")) {
            $success = $false
        }
        
        # Start mitmproxy for HTTPS
        if (-not (Start-MitmproxyIntegration)) {
            $success = $false
        }
    }
    
    if ($success) {
        Write-Host ""
        Write-Success "All services started successfully!"
        Show-ProxyConfiguration
        
        Write-Host "========================================================" -ForegroundColor Magenta
        Write-Host "              READY FOR TESTING!" -ForegroundColor Green
        Write-Host "========================================================" -ForegroundColor Magenta
        Write-Host ""
    } else {
        Write-Error "Some services failed to start. Check the output above."
        exit 1
    }
}
catch {
    Write-Error "Startup failed: $($_.Exception.Message)"
    exit 1
}