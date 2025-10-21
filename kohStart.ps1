# Enhanced Koh-Popo System Startup Script with Dark Theme Support
param(
    [switch]$Help,
    [switch]$AgentOnly,
    [switch]$ServerOnly,
    [switch]$NoAgent,
    [switch]$EnableProxy,
    [switch]$UseMITM,
    [switch]$NoMITM,
    [switch]$Verbose,
    [string]$Theme = "dark",    # Theme: dark, light, auto
    [int]$Port = 6969,
    [int]$MITMPort = 9696
)

if ($Help) {
    Write-Host @"

=======================================================
           KOH-POPO SECURITY FRAMEWORK
                  STARTUP SCRIPT
=======================================================

USAGE:
    .\kohStart.ps1 [options]

OPTIONS:
    -Help           Show this help message
    -AgentOnly      Start only the IAST agent
    -ServerOnly     Start only the API server  
    -NoAgent        Skip IAST agent startup
    -EnableProxy    Configure system proxy for traffic capture
    -UseMITM        Force use of MITM proxy (default: enabled)
    -NoMITM         Disable MITM proxy (use Go agent instead)
    -Verbose        Show detailed output
    -Theme          Theme mode: dark, light, auto
    -Port           IAST agent port (default: 6969)
    -MITMPort       MITM proxy port (default: 9696)

EXAMPLES:
    .\kohStart.ps1                      # Start all components with MITM proxy
    .\kohStart.ps1 -EnableProxy         # Start all + configure system proxy
    .\kohStart.ps1 -NoMITM              # Start without MITM proxy (Go agent only)
    .\kohStart.ps1 -AgentOnly           # Start only agent
    .\kohStart.ps1 -Theme light         # Use light theme
    .\kohStart.ps1 -Port 9090           # Custom port

COMPONENTS STARTED:
    [+] FastAPI Server     (http://localhost:8000)
    [+] Web Dashboard      (http://localhost:3000)  
    [+] IAST Agent         (proxy on port $Port)
    [+] MITM Proxy         (HTTPS proxy on port $MITMPort) [if -UseMITM]

"@
    exit 0
}

# Theme Configuration
$ThemeConfig = @{
    Dark = @{
        Primary = "Magenta"
        Secondary = "Cyan" 
        Success = "Green"
        Warning = "Yellow"
        Error = "Red"
        Info = "Blue"
        Muted = "DarkGray"
        Title = "White"
    }
    Light = @{
        Primary = "DarkMagenta"
        Secondary = "DarkCyan"
        Success = "DarkGreen"
        Warning = "DarkYellow"
        Error = "DarkRed"
        Info = "DarkBlue"
        Muted = "Gray"
        Title = "Black"
    }
}

# Auto-detect theme based on time
if ($Theme -eq "auto") {
    $currentHour = (Get-Date).Hour
    $Theme = if ($currentHour -ge 6 -and $currentHour -lt 18) { "light" } else { "dark" }
}

$Colors = if ($Theme -eq "dark") { $ThemeConfig.Dark } else { $ThemeConfig.Light }

# Configuration
$ProjectPath = Get-Location
$ServerPath = Join-Path $ProjectPath "server"
$AgentPath = Join-Path $ProjectPath "agent"

# Enhanced themed messaging functions
function Write-ThemedMessage {
    param(
        [string]$Message,
        [string]$Type = "Info",
        [string]$Icon = "",
        [switch]$NoTimestamp
    )
    
    $timestamp = Get-Date -Format "HH:mm:ss"
    $color = $Colors[$Type]
    
    $iconMap = @{
        "Success" = "[+]"
        "Error" = "[!]"
        "Warning" = "[*]"
        "Info" = "[i]"
        "Primary" = "[>]"
        "Secondary" = "[-]"
    }
    
    if ($Icon) {
        $prefix = if ($NoTimestamp) { "$Icon " } else { "[$timestamp] $Icon " }
    } else {
        $iconChar = if ($iconMap.ContainsKey($Type)) { $iconMap[$Type] } else { "[*]" }
        $prefix = if ($NoTimestamp) { "$iconChar " } else { "[$timestamp] $iconChar " }
    }
    
    Write-Host "$prefix$Message" -ForegroundColor $color
}

function Write-Success { param($msg) Write-ThemedMessage $msg -Type "Success" }
function Write-Error { param($msg) Write-ThemedMessage $msg -Type "Error" }
function Write-Info { param($msg) Write-ThemedMessage $msg -Type "Info" }
function Write-Warning { param($msg) Write-ThemedMessage $msg -Type "Warning" }

function Show-StartupBanner {
    Write-Host ""
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host "           KOH-POPO SECURITY FRAMEWORK" -ForegroundColor $Colors.Title
    Write-Host "                 STARTUP SEQUENCE" -ForegroundColor $Colors.Title
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host ""
    Write-Host "Theme: $Theme Mode" -ForegroundColor $Colors.Secondary
    Write-Host "Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor $Colors.Secondary
    Write-Host ""
}

function Start-FastAPIServer {
    Write-Info "Starting FastAPI Server..."
    
    if (-not (Test-Path $ServerPath)) {
        Write-Error "Server directory not found: $ServerPath"
        return $false
    }
    
    # Check if Python is available
    try {
        $pythonVersion = & python --version 2>$null
        Write-Success "Python available: $pythonVersion"
    }
    catch {
        Write-Error "Python not found. Please install Python 3.8+"
        return $false
    }
    
    # Check for port conflicts and clean up
    $portCheck = netstat -ano | findstr ":8000" 2>$null
    if ($portCheck) {
        Write-Warning "Port 8000 is already in use. Cleaning up existing processes..."
        $processIds = ($portCheck | ForEach-Object { ($_ -split '\s+')[-1] } | Sort-Object -Unique)
        foreach ($processId in $processIds) {
            if ($processId -and $processId -ne "0") {
                try {
                    $proc = Get-Process -Id $processId -ErrorAction SilentlyContinue
                    if ($proc) {
                        Write-Info "Stopping process $processId ($($proc.ProcessName)) using port 8000"
                        Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
                    }
                }
                catch {
                    Write-Warning "Could not stop process $processId"
                }
            }
        }
        Start-Sleep -Seconds 3
    }
    
    # Install/upgrade required dependencies
    Write-Info "Installing Python dependencies..."
    $pythonPackages = @(
        "fastapi>=0.104.0",
        "uvicorn[standard]>=0.24.0", 
        "python-multipart>=0.0.6",
        "sqlalchemy>=2.0.0",
        "pydantic>=2.0.0",
        "structlog>=23.0.0",
        "httpx>=0.25.0"
    )
    
    foreach ($package in $pythonPackages) {
        & python -m pip install --upgrade $package --quiet 2>$null
    }
    
    # Start server from project root with better process management
    Set-Location $ProjectPath
    Write-Info "Launching FastAPI server on port 8000..."
    
    $startServerScript = @'
import uvicorn
import sys
import os

# Add the project path to Python path
sys.path.insert(0, os.getcwd())

if __name__ == "__main__":
    uvicorn.run(
        "server.main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=False, 
        log_level="info"
    )
'@
    
    # Write the script to a temporary file
    $tempScript = Join-Path $env:TEMP "koh_start_server.py"
    $startServerScript | Out-File -FilePath $tempScript -Encoding UTF8
    
    # Start the server with the temporary script
    $serverJob = Start-Job -ScriptBlock {
        param($ProjectPath, $ScriptPath)
        Set-Location $ProjectPath
        & python $ScriptPath
    } -ArgumentList $ProjectPath, $tempScript
    
    # Wait for server to be ready with timeout and better error handling
    $maxAttempts = 60  # Increased timeout
    $attempt = 0
    
    Write-Info "Waiting for server to start (timeout: 60 seconds)..."
    do {
        Start-Sleep -Seconds 1
        $attempt++
        try {
            $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
            if ($response.StatusCode -eq 200) {
                Write-Success "FastAPI Server is ready (http://localhost:8000)"
                
                # Test the captures endpoint
                try {
                    $capturesTest = Invoke-WebRequest -Uri "http://localhost:8000/captures?limit=1" -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
                    if ($capturesTest.StatusCode -eq 200) {
                        Write-Success "Captures endpoint is accessible"
                    }
                }
                catch {
                    Write-Warning "Captures endpoint test failed - this may be normal if no captures exist"
                }
                
                return $true
            }
        }
        catch {
            # Check if job failed
            if ($serverJob.State -eq "Failed") {
                $jobOutput = Receive-Job -Job $serverJob -ErrorAction SilentlyContinue
                Write-Error "Server job failed. Output: $jobOutput"
                return $false
            }
        }
        
        # Show progress every 15 seconds
        if ($attempt % 15 -eq 0) {
            Write-Info "Still waiting for server... (attempt $attempt/$maxAttempts)"
            
            # Check job state
            $jobState = $serverJob.State
            if ($jobState -ne "Running") {
                Write-Warning "Server job state: $jobState"
            }
        }
    } while ($attempt -lt $maxAttempts)
    
    # If we get here, server didn't start in time
    Write-Error "FastAPI Server failed to start within 60 seconds"
    
    # Get job output for debugging
    if ($serverJob.State -eq "Running") {
        Write-Info "Server job is still running. Check for port conflicts or configuration errors."
    } else {
        $jobOutput = Receive-Job -Job $serverJob -ErrorAction SilentlyContinue
        if ($jobOutput) {
            Write-Warning "Server job output: $jobOutput"
        }
    }
    
    return $false
}

function Start-Dashboard {
    Write-Info "Starting Web Dashboard..."
    
    # Check for Node.js/HTTP server
    $hasNode = $false
    try {
        & node --version | Out-Null
        $hasNode = $true
        Write-Success "Node.js is available"
    }
    catch {
        Write-Warning "Node.js not found, using Python HTTP server"
    }
    
    if ($hasNode) {
        # Try to start with live-server if available
        Write-Info "Attempting to start with live-server..."
        $dashboardJob = Start-Job -ScriptBlock {
            Set-Location $using:ProjectPath
            & npx live-server --port=3000 --no-browser --quiet
        }
    } else {
        # Fallback to Python HTTP server
        Write-Info "Starting Python HTTP server on port 3000..."
        $dashboardJob = Start-Job -ScriptBlock {
            Set-Location $using:ProjectPath
            & python -m http.server 3000
        }
    }
    
    # Wait for dashboard to be ready
    Start-Sleep -Seconds 3
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 5 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Success "Web Dashboard is ready (http://localhost:3000)"
            return $true
        }
    }
    catch {
        Write-Warning "Dashboard may still be starting up"
    }
    
    return $true
}

function Start-IASTAgent {
    if ($NoAgent) {
        Write-Warning "Skipping IAST Agent (NoAgent flag set)"
        return $true
    }
    
    Write-Info "Starting IAST Agent on port $Port..."
    
    # Check for port conflicts
    $portCheck = netstat -ano | findstr ":$Port" 2>$null
    if ($portCheck) {
        Write-Warning "Port $Port is already in use. Attempting to kill existing processes..."
        $processIds = ($portCheck | ForEach-Object { ($_ -split '\s+')[-1] } | Sort-Object -Unique)
        foreach ($processId in $processIds) {
            if ($processId -and $processId -ne "0") {
                try {
                    Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
                    Write-Info "Stopped process $processId using port $Port"
                }
                catch {
                    Write-Warning "Could not stop process $processId"
                }
            }
        }
        Start-Sleep -Seconds 2
    }
    
    # Check if Go is available
    $hasGo = $false
    try {
        $goVersion = & go version 2>$null
        Write-Success "Go available: $goVersion"
        $hasGo = $true
    }
    catch {
        Write-Warning "Go not found, using Python agent simulator"
    }
    
    if ($hasGo -and (Test-Path "$AgentPath\*.go")) {
        # Build and run Go agent (koh-agent)
        Set-Location $AgentPath
        Write-Info "Building IAST Agent (using enhanced version)..."
        
        # Use the enhanced main-fixed.go if available
        if (Test-Path "main-fixed.go") {
            Write-Info "Using enhanced proxy with HTTPS fixes..."
            & go build -o koh-agent.exe main-fixed.go
        } else {
            # Use the build script if available, otherwise build directly
            if (Test-Path "$ProjectPath\build-agent.ps1") {
                Set-Location $ProjectPath
                & .\build-agent.ps1
                Set-Location $AgentPath
            } else {
                & go build -o koh-agent.exe .
            }
        }
        
        if (Test-Path "koh-agent.exe") {
            Write-Info "Starting Go IAST Agent..."
            $currentPort = $Port
            $currentAgentPath = $AgentPath
            $agentJob = Start-Job -ScriptBlock {
                param($AgentPath, $Port)
                Set-Location $AgentPath
                & .\koh-agent.exe --port $Port
            } -ArgumentList $currentAgentPath, $currentPort
            
            # Verify agent started successfully
            Start-Sleep -Seconds 3
            $portCheck = netstat -ano | findstr ":$Port" 2>$null
            if ($portCheck) {
                Write-Success "IAST Agent started (proxy on port $Port)"
                return $true
            } else {
                Write-Error "IAST Agent failed to bind to port $Port"
                return $false
            }
        } else {
            Write-Error "Failed to build Go agent"
            Set-Location $ProjectPath
            return $false
        }
    } else {
        # Use Python simulator as fallback
        Set-Location $ProjectPath
        if (Test-Path "agent_simulator.py") {
            Write-Info "Starting Python Agent Simulator..."
            $currentProjectPath = $ProjectPath
            $currentPort = $Port
            $agentJob = Start-Job -ScriptBlock {
                param($ProjectPath, $Port)
                Set-Location $ProjectPath
                & python agent_simulator.py --port $Port
            } -ArgumentList $currentProjectPath, $currentPort
            Start-Sleep -Seconds 2
            Write-Success "Python Agent Simulator started (proxy on port $Port)"
            return $true
        } else {
            Write-Warning "No IAST agent available (no Go binary or Python simulator)"
            Set-Location $ProjectPath
            return $false
        }
    }
    
    Set-Location $ProjectPath
}

function Start-MITMProxy {
    if ($NoAgent -and -not $UseMITM) {
        Write-Warning "Skipping MITM Proxy (NoAgent flag set and UseMITM not specified)"
        return $true
    }
    
    if (-not $UseMITM) {
        Write-Info "MITM Proxy disabled (use -UseMITM to enable)"
        return $true
    }
    
    Write-Info "Starting MITM Proxy for HTTPS interception on port $MITMPort..."
    
    # Check for port conflicts
    $portCheck = netstat -ano | findstr ":$MITMPort" 2>$null
    if ($portCheck) {
        Write-Warning "Port $MITMPort is already in use. Attempting to kill existing processes..."
        $processIds = ($portCheck | ForEach-Object { ($_ -split '\s+')[-1] } | Sort-Object -Unique)
        foreach ($processId in $processIds) {
            if ($processId -and $processId -ne "0") {
                try {
                    Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
                    Write-Info "Stopped process $processId using port $MITMPort"
                }
                catch {
                    Write-Warning "Could not stop process $processId"
                }
            }
        }
        Start-Sleep -Seconds 2
    }
    
    # Check if mitmproxy executables are available
    $mitmwebPath = "C:\Users\kohra\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\LocalCache\local-packages\Python312\Scripts\mitmweb.exe"

    # Prefer the system mitmweb if present, otherwise fall back to the project's start_mitm_proxy.py
    $useProjectLauncher = $false
    if (-not (Test-Path $mitmwebPath)) {
        Write-Warning "mitmweb.exe not found at expected location. Will try project launcher 'start_mitm_proxy.py' instead."
        $projectLauncher = Join-Path $ProjectPath "start_mitm_proxy.py"
        if (Test-Path $projectLauncher) {
            $useProjectLauncher = $true
            Write-Info "Found project MITM launcher: $projectLauncher"
        } else {
            Write-Error "Neither mitmweb.exe nor start_mitm_proxy.py found. Please install mitmproxy or add start_mitm_proxy.py to the project root."
            return $false
        }
    }

    # Prefer integration agent in agent/ if present
    $agentScriptPath = Join-Path $ProjectPath "agent\mitm_agent.py"
    if (-not (Test-Path $agentScriptPath)) {
        Write-Warning "MITM agent not found at $agentScriptPath - integration may be limited"
    }

    try {
        Write-Info "Launching MITM Proxy with Koh-Popo integration..."

        if ($useProjectLauncher) {
            # Use the Python project launcher which wraps mitmproxy
            $launcher = Join-Path $ProjectPath "start_mitm_proxy.py"
            $mitmJob = Start-Job -ScriptBlock {
                param($LauncherPath, $ProjectPath)
                Set-Location $ProjectPath
                & python $LauncherPath
            } -ArgumentList $launcher, $ProjectPath
        } else {
            # Use mitmweb directly
            $mitmJob = Start-Job -ScriptBlock {
                param($mitmwebPath, $MITMPort, $ProjectPath)
                Set-Location $ProjectPath
                & $mitmwebPath --listen-port $MITMPort --web-port 8081 -s agent/mitm_agent.py
            } -ArgumentList $mitmwebPath, $MITMPort, $ProjectPath
        }

        Start-Sleep -Seconds 3

        # Verify MITM proxy is running
        $mitmCheck = netstat -ano | findstr ":$MITMPort" 2>$null
        if ($mitmCheck) {
            Write-Success "MITM Proxy started successfully"
            Write-Success "  - Proxy listening on port $MITMPort"
            Write-Success "  - Web interface (if available): http://127.0.0.1:8081"
            Write-Success "  - HTTPS interception enabled with Koh-Popo integration"
            return $true
        } else {
            Write-Error "MITM Proxy failed to start on port $MITMPort"
            return $false
        }
    }
    catch {
        Write-Error "Failed to start MITM Proxy: $($_.Exception.Message)"
        return $false
    }
}

function Enable-SystemProxy {
    param([int]$ProxyPort = $Port)
    
    Write-Info "Configuring system proxy for comprehensive traffic capture..."
    
    try {
        $proxyServer = "127.0.0.1:$ProxyPort"
        
        # Configure Internet Explorer/WinHTTP proxy settings
        $registryPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
        
        if (Test-Path $registryPath) {
            Set-ItemProperty -Path $registryPath -Name "ProxyEnable" -Value 1
            Set-ItemProperty -Path $registryPath -Name "ProxyServer" -Value $proxyServer
            Set-ItemProperty -Path $registryPath -Name "ProxyOverride" -Value "localhost;127.*;10.*;192.168.*;*.local"
            
            if ($Verbose) {
                Write-Host "    [>] Configured IE/WinHTTP proxy: $proxyServer" -ForegroundColor $Colors.Muted
            }
        }
        
        # Set WinHTTP proxy using netsh (for system-wide coverage)
        $netshResult = netsh winhttp set proxy proxy-server="$proxyServer" bypass-list="localhost;127.*;10.*;192.168.*;*.local"
        if ($LASTEXITCODE -eq 0) {
            if ($Verbose) {
                Write-Host "    [>] Configured WinHTTP system proxy: $proxyServer" -ForegroundColor $Colors.Muted
            }
        } else {
            Write-Warning "Failed to set WinHTTP proxy (may require admin rights)"
        }
        
        # Notify user about browser configuration
        Write-Host ""
        Write-Host "    [!] For complete traffic capture, configure your browsers:" -ForegroundColor $Colors.Warning
        Write-Host "        • Chrome: Use --proxy-server=$proxyServer flag" -ForegroundColor $Colors.Info
        Write-Host "        • Firefox: Set proxy in Settings → Network Settings" -ForegroundColor $Colors.Info
        Write-Host "        • Edge: Uses system proxy automatically" -ForegroundColor $Colors.Info
        Write-Host ""
        
        Write-Success "System proxy configured - all HTTP/HTTPS traffic will be captured"
        return $true
    }
    catch {
        Write-Warning "Failed to configure system proxy: $($_.Exception.Message)"
        Write-Host "    [!] Traffic capture will be limited to manual proxy configuration" -ForegroundColor $Colors.Warning
        return $false
    }
}

function Show-StartupSummary {
    Write-Host ""
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host "                STARTUP COMPLETE" -ForegroundColor $Colors.Success
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host ""
    Write-Host "Access Points:" -ForegroundColor $Colors.Title
    Write-Host "  [>] Dark Dashboard:  http://localhost:3000/dashboard-dark.html" -ForegroundColor $Colors.Secondary
    Write-Host "  [>] API Server:      http://localhost:8000" -ForegroundColor $Colors.Secondary  
    Write-Host "  [>] API Docs:        http://localhost:8000/docs" -ForegroundColor $Colors.Secondary
    Write-Host "  [>] Health Check:    http://localhost:8000/health" -ForegroundColor $Colors.Secondary
    Write-Host ""
    Write-Host "Proxy Configuration:" -ForegroundColor $Colors.Title
    if ($UseMITM) {
        Write-Host "  [>] MITM Proxy:      127.0.0.1:$MITMPort (HTTPS interception)" -ForegroundColor $Colors.Info
        Write-Host "  [>] MITM Web UI:     http://127.0.0.1:8081" -ForegroundColor $Colors.Info
        if (-not $NoAgent) {
            Write-Host "  [>] HTTP Proxy:      127.0.0.1:$Port (Go agent)" -ForegroundColor $Colors.Info
        }
    } else {
        Write-Host "  [>] HTTP Proxy:      127.0.0.1:$Port" -ForegroundColor $Colors.Info
        Write-Host "  [>] HTTPS Proxy:     127.0.0.1:$Port" -ForegroundColor $Colors.Info
    }
    Write-Host ""
    Write-Host "Management Commands:" -ForegroundColor $Colors.Title
    Write-Host "  [>] Check Status:    .\kohStatus.ps1" -ForegroundColor $Colors.Warning
    Write-Host "  [>] Stop Services:   .\kohKill.ps1" -ForegroundColor $Colors.Warning
    Write-Host ""
    Write-Host "Happy Security Testing!" -ForegroundColor $Colors.Success
    Write-Host ""
}

# Main execution
Show-StartupBanner

try {
    $success = $true
    
    if (-not $AgentOnly) {
        if (-not (Start-FastAPIServer)) {
            $success = $false
        }
        
        if (-not (Start-Dashboard)) {
            $success = $false
        }
    }
    
    if (-not $ServerOnly) {
        if (-not (Start-IASTAgent)) {
            $success = $false
        }
        
        # Start MITM Proxy by default (override with -NoMITM if needed)
        if (-not $NoMITM) {
            $UseMITM = $true
            if (-not (Start-MITMProxy)) {
                $success = $false
            }
        }
        
        # Configure system proxy if requested
        if ($EnableProxy -and $success) {
            $proxyPort = if ($UseMITM) { $MITMPort } else { $Port }
            Enable-SystemProxy -ProxyPort $proxyPort | Out-Null
        }
    }
    
    if ($success) {
        Show-StartupSummary
    } else {
        Write-Error "Some components failed to start. Check the logs above."
        exit 1
    }
}
catch {
    Write-Error "Startup failed: $($_.Exception.Message)"
    exit 1
}

# Contact & Support
# Project Maintainer: kohrasheed@gmail.com | Discord: Selmorion#5455