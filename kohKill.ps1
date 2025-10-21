# Enhanced Koh-Popo System Shutdown Script with Dark Theme and MITM Support
param(
    [switch]$Help,
    [switch]$Force,
    [switch]$NoConfirm,
    [switch]$AgentOnly,
    [switch]$ServerOnly,
    [switch]$MITMOnly,
    [switch]$Verbose,
    [switch]$DisableProxy,
    [string]$Theme = "dark"    # Theme: dark, light, auto
)

if ($Help) {
    Write-Host @"

=======================================================
           KOH-POPO SECURITY FRAMEWORK
                 SHUTDOWN SCRIPT
=======================================================

USAGE:
    .\kohKill.ps1 [options]

OPTIONS:
    -Help           Show this help message
    -Force          Force terminate processes immediately
    -NoConfirm      Skip confirmation prompts
    -AgentOnly      Stop only the IAST agent
    -ServerOnly     Stop only server components
    -MITMOnly       Stop only MITM proxy processes
    -DisableProxy   Disable system proxy settings
    -Verbose        Show detailed output
    -Theme          Theme mode: dark, light, auto

EXAMPLES:
    .\kohKill.ps1                       # Graceful shutdown with confirmation
    .\kohKill.ps1 -Force -NoConfirm     # Immediate force shutdown
    .\kohKill.ps1 -AgentOnly            # Stop only IAST agent
    .\kohKill.ps1 -ServerOnly           # Stop only servers
    .\kohKill.ps1 -MITMOnly             # Stop only MITM proxy

SHUTDOWN SEQUENCE:
    [1] Stop PowerShell background jobs
    [2] Terminate MITM proxy processes
    [3] Terminate IAST agent processes  
    [4] Stop FastAPI server processes
    [5] Stop web dashboard processes
    [6] Disable system proxy settings
    [7] Clean up temporary files
    [8] Verify shutdown completion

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

# Auto-detect theme
if ($Theme -eq "auto") {
    $currentHour = (Get-Date).Hour
    $Theme = if ($currentHour -ge 6 -and $currentHour -lt 18) { "light" } else { "dark" }
}

$Colors = if ($Theme -eq "dark") { $ThemeConfig.Dark } else { $ThemeConfig.Light }

# Enhanced port-based process cleanup function
function Stop-ProcessByPort {
    param(
        [int[]]$Ports,
        [string]$Description = "processes",
        [switch]$Force
    )
    
    foreach ($port in $Ports) {
        Write-Info "Checking port $port for $Description..."
        
        # Find processes using the port
        $netstatOutput = netstat -ano | findstr ":$port " 2>$null
        
        if ($netstatOutput) {
            $processIds = @()
            
            foreach ($line in $netstatOutput) {
                $parts = $line -split '\s+' | Where-Object { $_ -ne '' }
                if ($parts.Length -ge 5) {
                    $processId = $parts[-1]
                    if ($processId -ne "0" -and $processId -match '^\d+$') {
                        $processIds += [int]$processId
                    }
                }
            }
            
            $uniquePids = $processIds | Sort-Object -Unique
            
            foreach ($processId in $uniquePids) {
                try {
                    $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
                    if ($process) {
                        Write-Host "    [>] Stopping process $processId ($($process.ProcessName)) using port $port" -ForegroundColor $Colors.Muted
                        
                        if ($Force) {
                            Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
                        } else {
                            Stop-Process -Id $processId -ErrorAction SilentlyContinue
                        }
                        
                        # Verify the process was stopped
                        Start-Sleep -Milliseconds 500
                        $checkProcess = Get-Process -Id $processId -ErrorAction SilentlyContinue
                        if (-not $checkProcess) {
                            Write-Success "    [>] Successfully stopped process $processId"
                        } else {
                            Write-Warning "    [>] Process $processId may still be running"
                        }
                    }
                }
                catch {
                    Write-Warning "    [>] Could not stop process $processId`: $($_.Exception.Message)"
                }
            }
        } else {
            Write-Success "    [>] No processes found using port $port"
        }
    }
}

# Enhanced themed messaging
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

function Show-ShutdownBanner {
    Write-Host ""
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host "           KOH-POPO SECURITY FRAMEWORK" -ForegroundColor $Colors.Title
    Write-Host "                SHUTDOWN SEQUENCE" -ForegroundColor $Colors.Title
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host ""
    Write-Host "Mode: $(if ($Force) { 'Force Termination' } else { 'Graceful Shutdown' })" -ForegroundColor $Colors.Secondary
    Write-Host "Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor $Colors.Secondary
    Write-Host ""
}

function Confirm-Shutdown {
    if ($NoConfirm) {
        return $true
    }
    
    Write-Host "This will stop all Koh-Popo services. Continue? " -NoNewline -ForegroundColor $Colors.Warning
    Write-Host "(y/N): " -NoNewline -ForegroundColor $Colors.Info
    
    $response = Read-Host
    return $response -match "^[Yy]"
}

function Stop-BackgroundJobs {
    if ($MITMOnly) {
        Write-Warning "Skipping background jobs (MITMOnly mode)"
        return
    }
    
    Write-Info "Stopping PowerShell background jobs..."
    
    $jobs = Get-Job -ErrorAction SilentlyContinue
    if ($jobs) {
        $runningJobs = $jobs | Where-Object { $_.State -eq "Running" }
        
        if ($runningJobs) {
            foreach ($job in $runningJobs) {
                if ($Verbose) {
                    Write-Host "    [>] Stopping job $($job.Id): $($job.Name)" -ForegroundColor $Colors.Muted
                }
                
                if ($Force) {
                    Stop-Job -Job $job -ErrorAction SilentlyContinue
                } else {
                    # Try graceful stop first
                    $job | Stop-Job -ErrorAction SilentlyContinue
                    Start-Sleep -Milliseconds 500
                }
            }
            
            # Remove completed jobs
            Start-Sleep -Seconds 1
            Get-Job | Remove-Job -ErrorAction SilentlyContinue
            
            Write-Success "Background jobs stopped"
        } else {
            Write-Info "No running background jobs found"
        }
    } else {
        Write-Info "No background jobs found"
    }
}

function Stop-MITMProxy {
    if ($AgentOnly -or $ServerOnly) {
        Write-Warning "Skipping MITM Proxy ($(if ($AgentOnly) { 'AgentOnly' } else { 'ServerOnly' }) mode)"
        return
    }
    
    Write-Info "Stopping MITM Proxy processes..."
    
    # Stop mitmweb processes
    $mitmwebProcesses = Get-Process -Name "mitmweb*" -ErrorAction SilentlyContinue
    if ($mitmwebProcesses) {
        foreach ($process in $mitmwebProcesses) {
            if ($Verbose) {
                Write-Host "    [>] Stopping mitmweb process: $($process.Id)" -ForegroundColor $Colors.Muted
            }
            
            try {
                if ($Force) {
                    $process | Stop-Process -Force -ErrorAction SilentlyContinue
                } else {
                    $process | Stop-Process -ErrorAction SilentlyContinue
                }
            }
            catch {
                Write-Warning "Could not stop mitmweb process $($process.Id)"
            }
        }
        Write-Success "Mitmweb processes stopped"
    } else {
        Write-Info "No mitmweb processes found"
    }
    
    # Stop mitmdump processes (if any)
    $mitmdumpProcesses = Get-Process -Name "mitmdump*" -ErrorAction SilentlyContinue
    if ($mitmdumpProcesses) {
        foreach ($process in $mitmdumpProcesses) {
            if ($Verbose) {
                Write-Host "    [>] Stopping mitmdump process: $($process.Id)" -ForegroundColor $Colors.Muted
            }
            
            try {
                if ($Force) {
                    $process | Stop-Process -Force -ErrorAction SilentlyContinue
                } else {
                    $process | Stop-Process -ErrorAction SilentlyContinue
                }
            }
            catch {
                Write-Warning "Could not stop mitmdump process $($process.Id)"
            }
        }
        Write-Success "Mitmdump processes stopped"
    }
    
    # Stop Python processes that might be running mitmproxy
    $pythonProcesses = Get-Process -Name "python*" -ErrorAction SilentlyContinue
    if ($pythonProcesses) {
        foreach ($process in $pythonProcesses) {
            try {
                # Get full command line to better identify mitmproxy processes
                $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($process.Id)").CommandLine
                if ($cmd -and ($cmd -match 'start_mitm_proxy.py' -or $cmd -match 'mitm_agent.py' -or $cmd -match 'mitmdump' -or $cmd -match 'mitmweb' -or $cmd -like "*9696*" -or $cmd -like "*8081*")) {
                    if ($Verbose) {
                        Write-Host "    [>] Stopping MITM Python process: $($process.Id) - $cmd" -ForegroundColor $Colors.Muted
                    } else {
                        Write-Info "Stopping python-based mitmproxy process (PID: $($process.Id))"
                    }
                    
                    if ($Force) {
                        $process | Stop-Process -Force -ErrorAction SilentlyContinue
                    } else {
                        $process | Stop-Process -ErrorAction SilentlyContinue
                    }
                }
            }
            catch {
                # CommandLine property might not be accessible or other errors
            }
        }
    }
    
    # Clean up MITM proxy ports (9696 and 8081)
    Write-Info "Cleaning up MITM proxy ports..."
    Stop-ProcessByPort -Ports @(9696, 8081) -Description "MITM Proxy services" -Force:$Force
    
    Write-Success "MITM Proxy shutdown complete"
}

function Stop-IASTAgent {
    if ($ServerOnly -or $MITMOnly) {
        Write-Warning "Skipping IAST Agent ($(if ($ServerOnly) { 'ServerOnly' } else { 'MITMOnly' }) mode)"
        return
    }
    
    Write-Info "Stopping IAST Agent processes..."
    
    # Stop any IAST agent processes
    $agentProcesses = Get-Process -Name "*koh*", "*agent*" -ErrorAction SilentlyContinue
    if ($agentProcesses) {
        foreach ($process in $agentProcesses) {
            if ($Verbose) {
                Write-Host "    [>] Stopping agent process: $($process.Id)" -ForegroundColor $Colors.Muted
            }
            
            if ($Force) {
                $process | Stop-Process -Force -ErrorAction SilentlyContinue
            } else {
                $process | Stop-Process -ErrorAction SilentlyContinue
            }
        }
        
        Start-Sleep -Seconds 2
        
        # Verify processes are stopped
        $remainingAgents = Get-Process -Name "*koh*", "*agent*" -ErrorAction SilentlyContinue
        if ($remainingAgents) {
            Write-Warning "Some IAST agent processes may still be running"
        } else {
            Write-Success "IAST Agent processes stopped"
        }
    } else {
        Write-Info "No IAST Agent processes found"
    }
    
    # Check for Python agent simulator
    $pythonProcesses = Get-Process -Name "python*" -ErrorAction SilentlyContinue
    if ($pythonProcesses) {
        # Try to identify agent simulator processes
        foreach ($process in $pythonProcesses) {
            try {
                if ($process.CommandLine -like "*agent_simulator*") {
                    if ($Verbose) {
                        Write-Host "    [>] Stopping Python agent simulator: $($process.Id)" -ForegroundColor $Colors.Muted
                    }
                    
                    if ($Force) {
                        $process | Stop-Process -Force -ErrorAction SilentlyContinue
                    } else {
                        $process | Stop-Process -ErrorAction SilentlyContinue
                    }
                }
            }
            catch {
                # CommandLine property might not be accessible
            }
        }
    }
}

function Stop-FastAPIServer {
    if ($AgentOnly -or $MITMOnly) {
        Write-Warning "Skipping FastAPI Server ($(if ($AgentOnly) { 'AgentOnly' } else { 'MITMOnly' }) mode)"
        return
    }
    
    Write-Info "Stopping FastAPI Server processes..."
    
    $pythonProcesses = Get-Process -Name "python*" -ErrorAction SilentlyContinue
    
    if ($pythonProcesses) {
        $serverProcesses = @()
        
        foreach ($process in $pythonProcesses) {
            try {
                # Try to identify uvicorn/FastAPI processes
                if ($process.CommandLine -like "*uvicorn*" -or $process.CommandLine -like "*main:app*") {
                    $serverProcesses += $process
                }
            }
            catch {
                # If CommandLine is not accessible, check for common server patterns
                # This is a fallback method
            }
        }
        
        if ($serverProcesses) {
            foreach ($process in $serverProcesses) {
                if ($Verbose) {
                    Write-Host "    [>] Stopping FastAPI server: $($process.Id)" -ForegroundColor $Colors.Muted
                }
                
                try {
                    if ($Force) {
                        $process | Stop-Process -Force -ErrorAction SilentlyContinue
                    } else {
                        $process | Stop-Process -ErrorAction SilentlyContinue
                    }
                }
                catch {
                    Write-Warning "Could not stop process $($process.Id)"
                }
            }
            
            Write-Success "FastAPI Server processes stopped"
        } else {
            # If we can't identify specific server processes, warn user
            Write-Warning "Could not identify specific FastAPI server processes"
            Write-Info "You may need to manually check Python processes"
        }
    } else {
        Write-Info "No Python processes found"
    }
}

function Stop-Dashboard {
    if ($AgentOnly -or $MITMOnly) {
        Write-Warning "Skipping Dashboard ($(if ($AgentOnly) { 'AgentOnly' } else { 'MITMOnly' }) mode)"
        return
    }
    
    Write-Info "Stopping Web Dashboard processes..."
    
    # Stop Node.js processes (live-server, etc.)
    $nodeProcesses = Get-Process -Name "node*" -ErrorAction SilentlyContinue
    
    if ($nodeProcesses) {
        foreach ($process in $nodeProcesses) {
            if ($Verbose) {
                Write-Host "    [>] Stopping Node.js process: $($process.Id)" -ForegroundColor $Colors.Muted
            }
            
            try {
                if ($Force) {
                    $process | Stop-Process -Force -ErrorAction SilentlyContinue
                } else {
                    $process | Stop-Process -ErrorAction SilentlyContinue
                }
            }
            catch {
                Write-Warning "Could not stop process $($process.Id)"
            }
        }
        
        Write-Success "Node.js processes stopped"
    } else {
        Write-Info "No Node.js processes found"
    }
    
    # Stop any Python HTTP servers on port 3000
    try {
        $portCheck = Test-NetConnection -ComputerName "localhost" -Port 3000 -InformationLevel Quiet -WarningAction SilentlyContinue
        if ($portCheck) {
            Write-Warning "Port 3000 still in use - may need manual intervention"
        }
    }
    catch {
        # Port test failed, assume it's not in use
    }
}

function Clear-TempFiles {
    Write-Info "Cleaning up temporary files..."
    
    $tempPatterns = @(
        "*.tmp",
        "*.log",
        "*temp*",
        "koh-agent.exe"  # Remove built Go executable
    )
    
    foreach ($pattern in $tempPatterns) {
        try {
            $files = Get-ChildItem -Path . -Name $pattern -File -ErrorAction SilentlyContinue
            if ($files) {
                foreach ($file in $files) {
                    if ($Verbose) {
                        Write-Host "    [>] Removing: $file" -ForegroundColor $Colors.Muted
                    }
                    Remove-Item $file -Force -ErrorAction SilentlyContinue
                }
            }
        }
        catch {
            # Ignore errors for cleanup
        }
    }
    
    # Clean agent build artifacts
    if (Test-Path "agent\koh-agent.exe") {
        Remove-Item "agent\koh-agent.exe" -Force -ErrorAction SilentlyContinue
        if ($Verbose) {
            Write-Host "    [>] Removed: agent\koh-agent.exe" -ForegroundColor $Colors.Muted
        }
    }
    
    Write-Success "Temporary files cleaned"
}

function Disable-SystemProxy {
    Write-Info "Disabling system proxy settings..."
    
    try {
        # Disable Internet Explorer/WinHTTP proxy
        $registryPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
        
        if (Test-Path $registryPath) {
            Set-ItemProperty -Path $registryPath -Name "ProxyEnable" -Value 0 -ErrorAction SilentlyContinue
            Remove-ItemProperty -Path $registryPath -Name "ProxyServer" -ErrorAction SilentlyContinue
            Remove-ItemProperty -Path $registryPath -Name "ProxyOverride" -ErrorAction SilentlyContinue
            
            if ($Verbose) {
                Write-Host "    [>] Disabled IE/WinHTTP proxy settings" -ForegroundColor $Colors.Muted
            }
        }
        
        # Reset WinHTTP proxy using netsh
        $netshResult = netsh winhttp reset proxy 2>$null
        if ($LASTEXITCODE -eq 0) {
            if ($Verbose) {
                Write-Host "    [>] Reset WinHTTP proxy to direct access" -ForegroundColor $Colors.Muted
            }
        }
        
        # Clear Windows system proxy (for newer Windows versions)
        try {
            $proxySettings = Get-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" -ErrorAction SilentlyContinue
            if ($proxySettings.ProxyEnable -eq 1) {
                Set-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" -Name "ProxyEnable" -Value 0
            }
        }
        catch {
            # Ignore registry errors
        }
        
        Write-Success "System proxy disabled - normal browsing restored"
    }
    catch {
        Write-Warning "Failed to disable proxy settings: $($_.Exception.Message)"
        Write-Host "    [!] You may need to manually disable proxy in browser settings" -ForegroundColor $Colors.Warning
        Write-Host "    [!] Or run: netsh winhttp reset proxy" -ForegroundColor $Colors.Warning
    }
}

function Verify-Shutdown {
    Write-Info "Verifying shutdown completion..."
    
    $issues = @()
    
    # Check for remaining processes
    $remainingPython = Get-Process -Name "python*" -ErrorAction SilentlyContinue
    $remainingNode = Get-Process -Name "node*" -ErrorAction SilentlyContinue  
    $remainingAgent = Get-Process -Name "*koh*", "*agent*" -ErrorAction SilentlyContinue
    
    if ($remainingPython) {
        $issues += "Python processes still running: $($remainingPython.Count)"
    }
    if ($remainingNode) {
        $issues += "Node.js processes still running: $($remainingNode.Count)"
    }
    if ($remainingAgent) {
        $issues += "Agent processes still running: $($remainingAgent.Count)"
    }
    
    # Check for remaining jobs
    $remainingJobs = Get-Job -State Running -ErrorAction SilentlyContinue
    if ($remainingJobs) {
        $issues += "Background jobs still running: $($remainingJobs.Count)"
    }
    
    # Check ports
    $ports = @(8000, 3000, 6969, 9696, 8081)  # FastAPI, Dashboard, Agent, MITM Proxy, MITM Web UI
    foreach ($port in $ports) {
        try {
            $connection = Test-NetConnection -ComputerName "localhost" -Port $port -InformationLevel Quiet -WarningAction SilentlyContinue
            if ($connection) {
                $issues += "Port $port still in use"
            }
        }
        catch {
            # Ignore port test errors
        }
    }
    
    if ($issues.Count -eq 0) {
        Write-Success "Shutdown completed successfully"
        return $true
    } else {
        Write-Warning "Shutdown completed with issues:"
        foreach ($issue in $issues) {
            Write-Host "    [!] $issue" -ForegroundColor $Colors.Error
        }
        return $false
    }
}

function Show-ShutdownSummary {
    Write-Host ""
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host "                SHUTDOWN COMPLETE" -ForegroundColor $Colors.Success
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host ""
    Write-Host "All Koh-Popo services have been stopped." -ForegroundColor $Colors.Success
    Write-Host ""
    Write-Host "To restart the system:" -ForegroundColor $Colors.Title
    Write-Host "  [>] Full startup:     .\kohStart.ps1" -ForegroundColor $Colors.Info
    Write-Host "  [>] Check status:     .\kohStatus.ps1" -ForegroundColor $Colors.Info
    Write-Host ""
    Write-Host "Thank you for using Koh-Popo!" -ForegroundColor $Colors.Secondary
    Write-Host ""
}

function Show-PostShutdownRecommendations {
    Write-Host "Post-Shutdown Recommendations:" -ForegroundColor $Colors.Title
    Write-Host ""
    Write-Host "  [*] Check for any remaining processes:" -ForegroundColor $Colors.Info
    Write-Host "      Get-Process | Where-Object { \$_.ProcessName -like '*python*' -or \$_.ProcessName -like '*node*' }" -ForegroundColor $Colors.Muted
    Write-Host ""
    Write-Host "  [*] Verify ports are released:" -ForegroundColor $Colors.Info
    Write-Host "      netstat -an | findstr ':8000 :3000 :6969'" -ForegroundColor $Colors.Muted
    Write-Host ""
    Write-Host "  [*] Clear browser cache if needed" -ForegroundColor $Colors.Info
    Write-Host ""
    Write-Host "  [*] Review capture files in ./captures/" -ForegroundColor $Colors.Info
    Write-Host ""
}

# Main execution
Show-ShutdownBanner

if (-not (Confirm-Shutdown)) {
    Write-Warning "Shutdown cancelled by user"
    exit 0
}

Write-Host "Initiating shutdown sequence..." -ForegroundColor $Colors.Primary
Write-Host ""

try {
    # Handle MITMOnly mode
    if ($MITMOnly) {
        Write-Info "MITM-only shutdown mode - stopping MITM proxy services..."
        Stop-MITMProxy
    } else {
        # Enhanced shutdown with port-based cleanup
        if (-not $AgentOnly) {
            Write-Info "Phase 1: Stopping background jobs and services..."
            Stop-BackgroundJobs
            
            Write-Info "Phase 2: Stopping MITM proxy services..."
            Stop-MITMProxy
            
            Write-Info "Phase 3: Port-based process cleanup..."
            # Clean up processes by the ports they're using
            if (-not $ServerOnly) {
                Stop-ProcessByPort -Ports @(6969) -Description "IAST Agent" -Force:$Force
            }
            if (-not $AgentOnly) {
                Stop-ProcessByPort -Ports @(8000, 3000) -Description "FastAPI Server and Dashboard" -Force:$Force
            }
            
            Write-Info "Phase 4: Traditional process cleanup (fallback)..."
        }
        
        # Execute traditional shutdown steps as fallback
        if (-not $ServerOnly) {
            Stop-IASTAgent
        }
        if (-not $AgentOnly) {  
            Stop-FastAPIServer
            Stop-Dashboard
        }
        
        if ($DisableProxy -or (-not $AgentOnly -and -not $ServerOnly -and -not $MITMOnly)) {
            Disable-SystemProxy
        }
        
        if (-not $AgentOnly -and -not $ServerOnly -and -not $MITMOnly) {
            Clear-TempFiles
        }
    }
    
    Write-Host ""
    $shutdownSuccess = Verify-Shutdown
    
    Show-ShutdownSummary
    
    if ($Verbose -and -not $shutdownSuccess) {
        Show-PostShutdownRecommendations
    }
}
catch {
    Write-Error "Shutdown failed: $($_.Exception.Message)"
    exit 1
}

# Contact & Support
# Project Maintainer: kohrasheed@gmail.com | Discord: Selmorion#5455