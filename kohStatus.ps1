# Enhanced Koh-Popo System Status Script with Dark Theme and MITM Support
param(
    [switch]$Help,
    [switch]$Detailed,
    [switch]$Continuous,
    [switch]$Json,
    [switch]$Verbose,
    [switch]$MITMStatus,
    [string]$Theme = "dark"    # Theme: dark, light, auto
)

if ($Help) {
    Write-Host @"

=======================================================
           KOH-POPO SECURITY FRAMEWORK
                  STATUS CHECKER  
=======================================================

USAGE:
    .\kohStatus.ps1 [options]

OPTIONS:
    -Help           Show this help message
    -Detailed       Show comprehensive system information
    -Continuous     Monitor status continuously (Ctrl+C to exit)
    -Json          Output status in JSON format
    -Verbose       Show detailed diagnostic information
    -MITMStatus    Show detailed MITM proxy status
    -Theme         Theme mode: dark, light, auto

EXAMPLES:
    .\kohStatus.ps1                     # Basic status check
    .\kohStatus.ps1 -Detailed           # Comprehensive report
    .\kohStatus.ps1 -MITMStatus         # MITM proxy status
    .\kohStatus.ps1 -Continuous         # Live monitoring
    .\kohStatus.ps1 -Json               # JSON output

STATUS COMPONENTS:
    [+] Process Status      (Running services)
    [+] Port Availability   (Network bindings)
    [+] MITM Proxy Status   (HTTPS interception)
    [+] API Health         (Server endpoints)  
    [+] File System        (Captures & logs)
    [+] System Resources   (CPU, Memory)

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

# Configuration
$ProjectPath = Get-Location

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

function Show-StatusBanner {
    Write-Host ""
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host "           KOH-POPO SECURITY FRAMEWORK" -ForegroundColor $Colors.Title
    Write-Host "                 SYSTEM STATUS" -ForegroundColor $Colors.Title
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host ""
    Write-Host "Scan Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor $Colors.Secondary
    Write-Host "Theme: $Theme Mode" -ForegroundColor $Colors.Secondary
}

function Test-ProcessStatus {
    Write-Host "Process Status:" -ForegroundColor $Colors.Title
    
    # Check for MITM Proxy processes first
    $mitmwebProcesses = Get-Process -Name "mitmweb*" -ErrorAction SilentlyContinue
    if ($mitmwebProcesses) {
        Write-Success "MITM Proxy (mitmweb) running (PID: $($mitmwebProcesses[0].Id))"
        if ($Verbose -and $mitmwebProcesses.Count -gt 1) {
            Write-Host "    [>] Multiple mitmweb instances: $($mitmwebProcesses.Count)" -ForegroundColor $Colors.Muted
        }
    } else {
        Write-Warning "MITM Proxy (mitmweb) not detected"
    }
    
    # Check for mitmdump processes
    $mitmdumpProcesses = Get-Process -Name "mitmdump*" -ErrorAction SilentlyContinue
    if ($mitmdumpProcesses) {
        Write-Success "MITM Proxy (mitmdump) running (PID: $($mitmdumpProcesses[0].Id))"
    }
    
    # Check for Python processes (FastAPI server and MITM integration)
    $pythonProcesses = Get-Process -Name "python*" -ErrorAction SilentlyContinue
    if ($pythonProcesses) {
        $serverProcess = $pythonProcesses | Where-Object { $_.CommandLine -like "*uvicorn*" -or $_.CommandLine -like "*main:app*" }
        if ($serverProcess) {
            Write-Success "FastAPI Server running (PID: $($serverProcess.Id))"
        } else {
            Write-Info "Python processes found, checking for server..."
        }
        
        # Check for MITM integration script
        $mitmIntegrationProcess = $pythonProcesses | Where-Object { $_.CommandLine -like "*mitm_koh_integration*" }
        if ($mitmIntegrationProcess) {
            Write-Success "MITM Integration script running (PID: $($mitmIntegrationProcess.Id))"
        }
    } else {
        Write-Warning "No Python processes detected"
    }
    
    # Check for Node.js processes (Dashboard)
    $nodeProcesses = Get-Process -Name "node*" -ErrorAction SilentlyContinue
    if ($nodeProcesses) {
        Write-Success "Node.js processes running (Dashboard likely active)"
    } else {
        Write-Warning "No Node.js processes detected"
    }
    
    # Check for Go processes (IAST Agent)  
    $goProcesses = Get-Process -Name "*koh*", "*agent*" -ErrorAction SilentlyContinue
    if ($goProcesses) {
        Write-Success "IAST Agent processes detected"
    } else {
        Write-Warning "No IAST Agent processes detected"
    }
    
    # Check PowerShell background jobs
    $jobs = Get-Job -ErrorAction SilentlyContinue
    if ($jobs) {
        $runningJobs = $jobs | Where-Object { $_.State -eq "Running" }
        if ($runningJobs) {
            Write-Success "Background jobs active: $($runningJobs.Count)"
            if ($Verbose) {
                $runningJobs | ForEach-Object {
                    Write-Host "    [>] Job $($_.Id): $($_.Name)" -ForegroundColor $Colors.Muted
                }
            }
        }
    }
    
    Write-Host ""
}

function Test-PortStatus {
    Write-Host "Port Status:" -ForegroundColor $Colors.Title
    
    $ports = @(8000, 3000, 6969, 9696, 8081)
    
    foreach ($port in $ports) {
        try {
            $connection = Test-NetConnection -ComputerName "localhost" -Port $port -InformationLevel Quiet -WarningAction SilentlyContinue
            if ($connection) {
                $service = switch ($port) {
                    8000 { "FastAPI Server" }
                    3000 { "Web Dashboard" }  
                    6969 { "IAST Agent Proxy" }
                    9696 { "MITM Proxy (HTTPS)" }
                    8081 { "MITM Web UI" }
                }
                Write-Success "$service listening on port $port"
            } else {
                $serviceDesc = switch ($port) {
                    8000 { "FastAPI Server" }
                    3000 { "Web Dashboard" }  
                    6969 { "IAST Agent Proxy" }
                    9696 { "MITM Proxy (HTTPS)" }
                    8081 { "MITM Web UI" }
                }
                Write-Warning "$serviceDesc port $port not in use"
            }
        }
        catch {
            Write-Warning "Cannot test port $port"
        }
    }
    
    Write-Host ""
}

function Test-MITMProxyStatus {
    param(
        [int]$MITMPort = 9696,
        [string]$ProjectPath = $PSScriptRoot
    )
    
    Write-Host "MITM Proxy Status:" -ForegroundColor $Colors.Title
    
    # Check for a process listening on the MITM port
    $portCheck = netstat -ano | findstr ":$MITMPort" 2>$null
    if ($portCheck) {
        # Try to map PID to a process name to give more context
        $pid = ($portCheck -split '\s+')[-1]
        try {
            $proc = Get-Process -Id $pid -ErrorAction Stop
            $procName = $proc.ProcessName
        } catch {
            $procName = "PID $pid"
        }
        Write-Success "MITM Proxy listening on port $MITMPort (process: $procName)"
        
        # Check if MITM Web UI is also accessible
        try {
            $mitmWebResponse = Invoke-WebRequest -Uri "http://localhost:8081" -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
            if ($mitmWebResponse.StatusCode -eq 200) {
                Write-Success "MITM Web UI accessible on port 8081"
            }
        } catch {
            Write-Info "MITM Web UI not accessible on port 8081 (may not be enabled)"
        }
        return $true
    }

    # If no one is listening on port, check if the project launcher is running as a background job
    $launcher = Join-Path $ProjectPath "start_mitm_proxy.py"
    $pythonJobs = Get-Process -Name python -ErrorAction SilentlyContinue
    if (Test-Path $launcher -and $pythonJobs) {
        # Heuristic: look for python processes with command line referencing start_mitm_proxy.py or agent/mitm_agent.py
        $found = $false
        foreach ($p in $pythonJobs) {
            try {
                $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($p.Id)").CommandLine
                if ($cmd -and ($cmd -match 'start_mitm_proxy.py' -or $cmd -match 'mitm_agent.py' -or $cmd -match 'mitmdump' -or $cmd -match 'mitmweb')) {
                    Write-Success "Python process running mitmproxy (PID: $($p.Id))"
                    if ($Verbose) {
                        Write-Host "    [>] Command: $cmd" -ForegroundColor $Colors.Muted
                    }
                    $found = $true
                    break
                }
            } catch {
                # ignore processes we can't query
            }
        }
        if ($found) { return $true }
    }

    Write-Warning "No MITM proxy detected (port $MITMPort not in use)"
    return $false
    
    # Check MITM proxy port
    try {
        $mitmProxyPort = Test-NetConnection -ComputerName "localhost" -Port 9696 -InformationLevel Quiet -WarningAction SilentlyContinue
        if ($mitmProxyPort) {
            Write-Success "MITM Proxy listening on port 9696"
            
            if ($Detailed -or $MITMStatus) {
                # Try to get additional information about the proxy
                Write-Info "    [>] MITM Proxy is ready for HTTPS interception"
                Write-Host "    [>] Configure browsers to use proxy: 127.0.0.1:9696" -ForegroundColor $Colors.Muted
                Write-Host "    [>] Install mitmproxy CA certificate for HTTPS" -ForegroundColor $Colors.Muted
            }
        } else {
            Write-Warning "MITM Proxy not listening on port 9696"
        }
    }
    catch {
        Write-Warning "Cannot test MITM Proxy port 9696"
    }
    
    # Check for mitmproxy processes with detailed info
    if ($Detailed -or $MITMStatus) {
        Write-Info "Detailed MITM Process Information:"
        
        $mitmProcesses = Get-Process -Name "*mitm*" -ErrorAction SilentlyContinue
        if ($mitmProcesses) {
            foreach ($process in $mitmProcesses) {
                $processInfo = "    [>] $($process.ProcessName) (PID: $($process.Id))"
                if ($process.StartTime) {
                    $runtime = (Get-Date) - $process.StartTime
                    $processInfo += " - Running for $([math]::Floor($runtime.TotalMinutes)) minutes"
                }
                Write-Host $processInfo -ForegroundColor $Colors.Muted
                
                # Try to get memory usage
                try {
                    $memoryMB = [math]::Round($process.WorkingSet / 1MB, 1)
                    Write-Host "        Memory: $memoryMB MB" -ForegroundColor $Colors.Muted
                }
                catch { }
            }
        } else {
            Write-Warning "    [>] No MITM processes found"
        }
        
        # Check for integration script
        Write-Info "MITM Integration Script Status:"
        if (Test-Path "mitm_koh_integration.py") {
            Write-Success "    [>] Integration script exists: mitm_koh_integration.py"
            
            # Check if the script is currently running
            $pythonProcesses = Get-Process -Name "python*" -ErrorAction SilentlyContinue
            $integrationRunning = $false
            
            if ($pythonProcesses) {
                foreach ($proc in $pythonProcesses) {
                    try {
                        if ($proc.CommandLine -like "*mitm_koh_integration*") {
                            Write-Success "    [>] Integration script is running (PID: $($proc.Id))"
                            $integrationRunning = $true
                            break
                        }
                    }
                    catch { }
                }
            }
            
            if (-not $integrationRunning) {
                Write-Warning "    [>] Integration script not currently running"
            }
        } else {
            Write-Warning "    [>] Integration script not found: mitm_koh_integration.py"
        }
        
        # Check captures directory for MITM captures
        Write-Info "MITM Capture Status:"
        $capturesPaths = @("agent/captures", "captures")
        $mitmCapturesFound = $false
        
        foreach ($capturesPath in $capturesPaths) {
            if (Test-Path $capturesPath) {
                $recentCaptures = Get-ChildItem $capturesPath -Filter "*.koh" -ErrorAction SilentlyContinue | 
                    Sort-Object LastWriteTime -Descending | Select-Object -First 10
                
                if ($recentCaptures) {
                    $mitmCapturesFound = $true
                    Write-Success "    [>] Recent captures found in $capturesPath : $($recentCaptures.Count)"
                    
                    # Show recent captures
                    $recentCaptures | Select-Object -First 3 | ForEach-Object {
                        $age = (Get-Date) - $_.LastWriteTime
                        $ageStr = if ($age.TotalMinutes -lt 60) { 
                            "$([math]::Floor($age.TotalMinutes)) minutes ago" 
                        } else { 
                            "$([math]::Floor($age.TotalHours)) hours ago" 
                        }
                        Write-Host "        - $($_.Name) ($ageStr)" -ForegroundColor $Colors.Muted
                    }
                }
            }
        }
        
        if (-not $mitmCapturesFound) {
            Write-Warning "    [>] No recent .koh capture files found"
        }
    }
    
    Write-Host ""
}

function Test-APIHealth {
    Write-Host "API Health:" -ForegroundColor $Colors.Title
    
    # Check if port 8000 is listening first
    $portCheck = netstat -ano | findstr ":8000.*LISTENING" 2>$null
    if (-not $portCheck) {
        Write-Error "API Server not listening on port 8000"
        
        # Check for alternative ports
        $altPorts = @(8001, 8002, 8003)
        foreach ($port in $altPorts) {
            $altCheck = netstat -ano | findstr ":$port.*LISTENING" 2>$null
            if ($altCheck) {
                Write-Warning "Found server on alternate port $port"
                try {
                    $altResponse = Invoke-WebRequest -Uri "http://localhost:$port/health" -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
                    if ($altResponse.StatusCode -eq 200) {
                        Write-Success "API Server healthy on port $port (HTTP 200)"
                        return
                    }
                }
                catch {
                    Write-Info "Port $port is listening but not responding to health check"
                }
            }
        }
        return
    }
    
    try {
        Write-Info "Testing API server health endpoint..."
        $healthResponse = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 10 -ErrorAction SilentlyContinue
        
        if ($healthResponse.StatusCode -eq 200) {
            Write-Success "API Server healthy (HTTP 200)"
            
            if ($Detailed) {
                try {
                    $healthData = $healthResponse.Content | ConvertFrom-Json
                    Write-Host "    [>] Status: $($healthData.status)" -ForegroundColor $Colors.Muted
                    Write-Host "    [>] Timestamp: $($healthData.timestamp)" -ForegroundColor $Colors.Muted
                    
                    # Show service status if available
                    if ($healthData.services) {
                        foreach ($service in $healthData.services.PSObject.Properties) {
                            $serviceStatus = $service.Value
                            if ($serviceStatus -eq "healthy") {
                                Write-Success "    [>] $($service.Name): $serviceStatus"
                            } elseif ($serviceStatus -like "*unhealthy*") {
                                Write-Warning "    [>] $($service.Name): $serviceStatus"
                            } else {
                                Write-Info "    [>] $($service.Name): $serviceStatus"
                            }
                        }
                    }
                }
                catch {
                    Write-Host "    [>] Health response received but JSON parsing failed" -ForegroundColor $Colors.Muted
                    if ($Verbose) {
                        Write-Host "    [>] Raw response: $($healthResponse.Content)" -ForegroundColor $Colors.Muted
                    }
                }
            }
            
            # Test captures endpoint specifically
            Write-Info "Testing captures endpoint..."
            try {
                $capturesResponse = Invoke-WebRequest -Uri "http://localhost:8000/captures?limit=5" -UseBasicParsing -TimeoutSec 5 -ErrorAction SilentlyContinue
                if ($capturesResponse.StatusCode -eq 200) {
                    $capturesData = $capturesResponse.Content | ConvertFrom-Json
                    $captureCount = 0
                    if ($capturesData.captures) {
                        $captureCount = $capturesData.captures.Count
                    } elseif ($capturesData.total) {
                        $captureCount = $capturesData.total
                    }
                    Write-Success "Captures endpoint working ($captureCount captures available)"
                    
                    if ($Verbose -and $captureCount -gt 0) {
                        Write-Host "    [>] Recent captures found:" -ForegroundColor $Colors.Muted
                        if ($capturesData.captures) {
                            $capturesData.captures | Select-Object -First 3 | ForEach-Object {
                                $domain = if ($_.domain) { $_.domain } else { "unknown" }
                                $method = if ($_.method) { $_.method } else { "GET" }
                                Write-Host "        - $method $domain" -ForegroundColor $Colors.Muted
                            }
                        }
                    }
                } else {
                    Write-Warning "Captures endpoint returned HTTP $($capturesResponse.StatusCode)"
                }
            }
            catch {
                Write-Error "Captures endpoint not responding"
                if ($Verbose) {
                    Write-Host "    [>] Captures error: $($_.Exception.Message)" -ForegroundColor $Colors.Muted
                }
            }
            
        } else {
            Write-Warning "API Server responded with HTTP $($healthResponse.StatusCode)"
            if ($Verbose) {
                Write-Host "    [>] Response: $($healthResponse.Content)" -ForegroundColor $Colors.Muted
            }
        }
    }
    catch {
        Write-Error "API Server not responding to health check"
        if ($Verbose) {
            Write-Host "    [>] Error details: $($_.Exception.Message)" -ForegroundColor $Colors.Muted
        }
        
        # Additional diagnostics
        Write-Info "Running diagnostics..."
        
        # Check for Python processes
        $pythonProcs = Get-Process python* -ErrorAction SilentlyContinue
        if ($pythonProcs) {
            Write-Info "    [>] Found $($pythonProcs.Count) Python processes running"
            if ($Verbose) {
                foreach ($proc in $pythonProcs) {
                    Write-Host "        - PID $($proc.Id): $($proc.ProcessName)" -ForegroundColor $Colors.Muted
                }
            }
        } else {
            Write-Warning "    [>] No Python processes found"
        }
        
        # Check for uvicorn processes specifically
        $uvicornProcs = Get-Process | Where-Object { $_.ProcessName -like "*uvicorn*" -or $_.CommandLine -like "*uvicorn*" } -ErrorAction SilentlyContinue
        if ($uvicornProcs) {
            Write-Info "    [>] Found uvicorn processes"
        }
        
        # Check PowerShell jobs
        $runningJobs = Get-Job -State Running -ErrorAction SilentlyContinue
        if ($runningJobs) {
            Write-Info "    [>] Found $($runningJobs.Count) running PowerShell jobs"
            if ($Verbose) {
                $runningJobs | ForEach-Object {
                    Write-Host "        - Job $($_.Id): $($_.Name)" -ForegroundColor $Colors.Muted
                }
            }
        }
    }
    
    # Test additional endpoints if detailed and server is responding
    if ($Detailed -and $healthResponse -and $healthResponse.StatusCode -eq 200) {
        Write-Info "Testing additional API endpoints..."
        $endpoints = @(
            @{Path="/docs"; Name="API Documentation"},
            @{Path="/openapi.json"; Name="OpenAPI Schema"}
        )
        
        foreach ($endpoint in $endpoints) {
            try {
                $response = Invoke-WebRequest -Uri "http://localhost:8000$($endpoint.Path)" -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
                if ($response.StatusCode -eq 200) {
                    Write-Success "    [>] $($endpoint.Name) accessible"
                }
            }
            catch {
                Write-Warning "    [>] $($endpoint.Name) not accessible"
            }
        }
    }
    
    Write-Host ""
}

function Test-FileSystem {
    Write-Host "File System:" -ForegroundColor $Colors.Title
    
    # Check important directories
    $directories = @(
        @{ Path = "agent"; Name = "IAST Agent" }
        @{ Path = "server"; Name = "API Server" }
        @{ Path = "captures"; Name = "Captures Directory" }
    )
    
    foreach ($dir in $directories) {
        if (Test-Path $dir.Path) {
            Write-Success "$($dir.Name) directory exists"
        } else {
            Write-Warning "$($dir.Name) directory missing"
        }
    }
    
    # Check capture files
    if (Test-Path "captures") {
        $captureFiles = Get-ChildItem "captures" -Filter "*.koh" -ErrorAction SilentlyContinue
        if ($captureFiles) {
            Write-Success "Capture files found: $($captureFiles.Count)"
            if ($Detailed) {
                $totalSize = ($captureFiles | Measure-Object -Property Length -Sum).Sum
                Write-Host "    [>] Total size: $([math]::Round($totalSize / 1KB, 2)) KB" -ForegroundColor $Colors.Muted
                
                # Show recent files
                $recentFiles = $captureFiles | Sort-Object LastWriteTime -Descending | Select-Object -First 3
                Write-Host "    [>] Recent files:" -ForegroundColor $Colors.Muted
                $recentFiles | ForEach-Object {
                    Write-Host "        - $($_.Name) ($($_.LastWriteTime))" -ForegroundColor $Colors.Muted
                }
            }
        } else {
            Write-Warning "No capture files found"
        }
    }
    
    # Check configuration files
    $configFiles = @("agent/config.yaml", "server/config.yaml", "dark-theme.css", "dashboard-dark.html")
    foreach ($configFile in $configFiles) {
        if (Test-Path $configFile) {
            Write-Success "Config: $configFile exists"
        } else {
            Write-Warning "Config: $configFile missing"
        }
    }
    
    Write-Host ""
}

function Get-SystemResources {
    if ($Detailed) {
        Write-Host "System Resources:" -ForegroundColor $Colors.Title
        
        try {
            # CPU Usage
            $cpu = Get-Counter "\Processor(_Total)\% Processor Time" -SampleInterval 1 -MaxSamples 2 -ErrorAction SilentlyContinue
            if ($cpu) {
                $cpuUsage = [math]::Round(($cpu.CounterSamples | Select-Object -Last 1).CookedValue, 1)
                if ($cpuUsage -lt 50) {
                    Write-Success "CPU Usage: $cpuUsage%"
                } elseif ($cpuUsage -lt 80) {
                    Write-Warning "CPU Usage: $cpuUsage%"
                } else {
                    Write-Error "CPU Usage: $cpuUsage% (High)"
                }
            }
            
            # Memory Usage
            $memory = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
            if ($memory) {
                $totalMemory = [math]::Round($memory.TotalVisibleMemorySize / 1MB, 1)
                $freeMemory = [math]::Round($memory.FreePhysicalMemory / 1MB, 1)
                $usedMemory = $totalMemory - $freeMemory
                $memoryPercent = [math]::Round(($usedMemory / $totalMemory) * 100, 1)
                
                if ($memoryPercent -lt 70) {
                    Write-Success "Memory Usage: $memoryPercent% ($usedMemory GB / $totalMemory GB)"
                } elseif ($memoryPercent -lt 85) {
                    Write-Warning "Memory Usage: $memoryPercent% ($usedMemory GB / $totalMemory GB)"
                } else {
                    Write-Error "Memory Usage: $memoryPercent% ($usedMemory GB / $totalMemory GB) (High)"
                }
            }
            
            # Disk Space
            $disk = Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | Where-Object { $_.DeviceID -eq "C:" } -ErrorAction SilentlyContinue
            if ($disk) {
                $totalSpace = [math]::Round($disk.Size / 1GB, 1)
                $freeSpace = [math]::Round($disk.FreeSpace / 1GB, 1)
                $usedSpace = $totalSpace - $freeSpace
                $diskPercent = [math]::Round(($usedSpace / $totalSpace) * 100, 1)
                
                if ($diskPercent -lt 80) {
                    Write-Success "Disk Usage: $diskPercent% ($usedSpace GB / $totalSpace GB)"
                } elseif ($diskPercent -lt 90) {
                    Write-Warning "Disk Usage: $diskPercent% ($usedSpace GB / $totalSpace GB)"
                } else {
                    Write-Error "Disk Usage: $diskPercent% ($usedSpace GB / $totalSpace GB) (High)"
                }
            }
        }
        catch {
            Write-Warning "Could not retrieve system resource information"
        }
        
        Write-Host ""
    }
}

function Get-ComponentVersions {
    if ($Detailed) {
        Write-Host "Component Versions:" -ForegroundColor $Colors.Title
        
        # Check Python version
        try {
            $pythonVersion = & python --version 2>$null
            Write-Success "Python: $pythonVersion"
        }
        catch {
            Write-Warning "Python not available"
        }
        
        # Check mitmproxy version
        try {
            $mitmVersion = & mitmweb --version 2>$null
            if ($mitmVersion) {
                Write-Success "mitmproxy: $mitmVersion"
            } else {
                $mitmVersionAlt = & mitmdump --version 2>$null
                if ($mitmVersionAlt) {
                    Write-Success "mitmproxy: $mitmVersionAlt"
                }
            }
        }
        catch {
            Write-Warning "mitmproxy not available"
        }
        
        # Check Go version
        try {
            $goVersion = & go version 2>$null
            Write-Success "Go: $goVersion"
        }
        catch {
            Write-Warning "Go not available"
        }
        
        # Check Node.js version
        try {
            $nodeVersion = & node --version 2>$null
            Write-Success "Node.js: $nodeVersion"
        }
        catch {
            Write-Warning "Node.js not available"
        }
        
        # Check PowerShell version
        Write-Success "PowerShell: $($PSVersionTable.PSVersion)"
        
        Write-Host ""
    }
}

function Show-StatusSummary {
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host "                STATUS SUMMARY" -ForegroundColor $Colors.Success
    Write-Host "=======================================================" -ForegroundColor $Colors.Primary
    Write-Host ""
    Write-Host "Quick Links:" -ForegroundColor $Colors.Title
    Write-Host "  [>] Dashboard:    http://localhost:3000/dashboard-dark.html" -ForegroundColor $Colors.Secondary
    Write-Host "  [>] API Health:   http://localhost:8000/health" -ForegroundColor $Colors.Secondary
    Write-Host "  [>] API Docs:     http://localhost:8000/docs" -ForegroundColor $Colors.Secondary
    Write-Host "  [>] MITM Web UI:  http://localhost:8081" -ForegroundColor $Colors.Secondary
    Write-Host ""
    Write-Host "Proxy Configuration:" -ForegroundColor $Colors.Title
    Write-Host "  [>] HTTPS Proxy:  127.0.0.1:9696 (MITM)" -ForegroundColor $Colors.Info
    Write-Host "  [>] HTTP Proxy:   127.0.0.1:6969 (Agent)" -ForegroundColor $Colors.Info
    Write-Host ""
    Write-Host "Management:" -ForegroundColor $Colors.Title
    Write-Host "  [>] Start System: .\kohStart.ps1 -UseMITM" -ForegroundColor $Colors.Info
    Write-Host "  [>] Stop System:  .\kohKill.ps1" -ForegroundColor $Colors.Info
    Write-Host "  [>] MITM Status:  .\kohStatus.ps1 -MITMStatus" -ForegroundColor $Colors.Info
    Write-Host "  [>] Live Monitor: .\kohStatus.ps1 -Continuous" -ForegroundColor $Colors.Info
    Write-Host ""
}

function Get-JsonStatus {
    $status = @{
        timestamp = Get-Date -Format "yyyy-MM-ddTHH:mm:ss"
        theme = $Theme
        processes = @{
            python_running = $null -ne (Get-Process -Name "python*" -ErrorAction SilentlyContinue)
            node_running = $null -ne (Get-Process -Name "node*" -ErrorAction SilentlyContinue)
            agent_running = $null -ne (Get-Process -Name "*koh*", "*agent*" -ErrorAction SilentlyContinue)
            mitmweb_running = $null -ne (Get-Process -Name "mitmweb*" -ErrorAction SilentlyContinue)
            mitmdump_running = $null -ne (Get-Process -Name "mitmdump*" -ErrorAction SilentlyContinue)
        }
        ports = @{
            api_server = $null -ne (Test-NetConnection -ComputerName "localhost" -Port 8000 -InformationLevel Quiet -WarningAction SilentlyContinue 2>$null)
            dashboard = $null -ne (Test-NetConnection -ComputerName "localhost" -Port 3000 -InformationLevel Quiet -WarningAction SilentlyContinue 2>$null)
            agent_proxy = $null -ne (Test-NetConnection -ComputerName "localhost" -Port 6969 -InformationLevel Quiet -WarningAction SilentlyContinue 2>$null)
            mitm_proxy = $null -ne (Test-NetConnection -ComputerName "localhost" -Port 9696 -InformationLevel Quiet -WarningAction SilentlyContinue 2>$null)
            mitm_web_ui = $null -ne (Test-NetConnection -ComputerName "localhost" -Port 8081 -InformationLevel Quiet -WarningAction SilentlyContinue 2>$null)
        }
        api_health = $false
        mitm_status = @{
            proxy_accessible = $false
            web_ui_accessible = $false
        }
    }
    
    # Test API health
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
        $status.api_health = $response.StatusCode -eq 200
    }
    catch {
        $status.api_health = $false
    }
    
    # Test MITM proxy status
    try {
        $mitmWebResponse = Invoke-WebRequest -Uri "http://localhost:8081" -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
        $status.mitm_status.web_ui_accessible = $mitmWebResponse.StatusCode -eq 200
    }
    catch {
        $status.mitm_status.web_ui_accessible = $false
    }
    
    $status.mitm_status.proxy_accessible = $status.ports.mitm_proxy
    
    return $status | ConvertTo-Json -Depth 3
}

# Main execution
if ($Json) {
    Write-Output (Get-JsonStatus)
    exit 0
}

do {
    if ($Continuous) {
        Clear-Host
    }
    
    Show-StatusBanner
    Test-ProcessStatus
    Test-PortStatus
    
    # Always show basic MITM status, detailed if requested
    if ($MITMStatus -or $Detailed) {
        Test-MITMProxyStatus
    } else {
        # Basic MITM status check
        Write-Host "MITM Proxy Status:" -ForegroundColor $Colors.Title
        $mitmWebCheck = Test-NetConnection -ComputerName "localhost" -Port 8081 -InformationLevel Quiet -WarningAction SilentlyContinue 2>$null
        $mitmProxyCheck = Test-NetConnection -ComputerName "localhost" -Port 9696 -InformationLevel Quiet -WarningAction SilentlyContinue 2>$null
        
        if ($mitmWebCheck -and $mitmProxyCheck) {
            Write-Success "MITM Proxy system operational (ports 8081, 9696)"
        } elseif ($mitmWebCheck -or $mitmProxyCheck) {
            Write-Warning "MITM Proxy partially operational (use -MITMStatus for details)"
        } else {
            Write-Warning "MITM Proxy not detected (use -MITMStatus for details)"
        }
        Write-Host ""
    }
    
    Test-APIHealth
    Test-FileSystem
    Get-SystemResources
    Get-ComponentVersions
    
    if (-not $Continuous) {
        Show-StatusSummary
        break
    } else {
        Write-Host "Press Ctrl+C to exit continuous monitoring..." -ForegroundColor $Colors.Muted
        Start-Sleep -Seconds 5
    }
} while ($Continuous)

# Contact & Support
# Project Maintainer: kohrasheed@gmail.com | Discord: Selmorion#5455