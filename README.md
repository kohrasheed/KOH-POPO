# 🛡️ Koh-Popo Security Framework

**Interactive Application Security Testing (IAST) Framework with Dark Theme Support**

![Koh-Popo Banner](https://img.shields.io/badge/Koh--Popo-Security%20Framework-blueviolet?style=for-the-badge&logo=shield)
![Version](https://img.shields.io/badge/version-3.0.0-green?style=for-the-badge)
![Theme](https://img.shields.io/badge/theme-Dark%20%7C%20Light-purple?style=for-the-badge)
![MITM](https://img.shields.io/badge/MITM-Enabled-red?style=for-the-badge)
![Security](https://img.shields.io/badge/OWASP%20Top%2010-Integrated-orange?style=for-the-badge)

---

## 🌟 **What is Koh-Popo?**

Koh-Popo is a comprehensive **Interactive Application Security Testing (IAST)** framework designed for real-time web application security analysis. It captures HTTP/HTTPS traffic through a Go-based proxy agent, processes data via a Python FastAPI server, and provides an intuitive dark-themed dashboard for monitoring and analysis.

### **🎨 Key Features**
- **🤖 Advanced IAST Agent**: Go-based HTTP/HTTPS proxy with intelligent traffic filtering
- **� MITM HTTPS Interception**: Full mitmproxy integration for secure traffic analysis
- **🧠 AI Security Analysis**: OpenAI-powered OWASP Top 10 vulnerability detection
- **⚔️ Live Penetration Testing**: Real-target POC generation and exploit validation
- **�🚀 High-Performance API**: FastAPI server with real-time capture processing
- **🌙 Enhanced Dark UI**: Modern tabbed dashboard with security analysis panels
- **⚙️ Smart PowerShell Management**: Automated MITM system management with themed output
- **📊 Real-time Monitoring**: Live traffic capture with viewed indicators and status tracking
- **🔧 Zero-Config Setup**: Automated installation and dependency management

---

## 🏗️ **Architecture Overview**

```mermaid
graph TB
    A[Web Browser/App] -->|HTTPS Proxy 9696| B[mitmproxy MITM]
    A -->|HTTP Proxy 6969| C[koh-agent.exe]
    B -->|HTTPS Captures| D[mitmweb :8081]
    B -->|Intercepts HTTPS| E[Target HTTPS Servers]
    C -->|HTTP Captures| F[agent/captures/*.koh]
    C -->|Forwards HTTP| G[Target HTTP Servers]
    F -->|File Reading| H[FastAPI Server :8000]
    H -->|REST API| I[Enhanced Dashboard :3000]
    I -->|AI Analysis| J[OpenAI GPT-4]
    I -->|Penetration Testing| K[Live Exploit Validation]
    
    L[PowerShell Scripts] -->|Manages MITM| B
    L -->|Manages| C
    L -->|Manages| H
    L -->|Manages| I
```

### **Core Components**

| Component | Purpose | Port | Technology | Status |
|-----------|---------|------|------------|---------|
| 🔒 **mitmproxy MITM** | HTTPS traffic interception | 9696 | Python 3.8+ | ✅ Active |
| 🌐 **mitmweb UI** | MITM proxy web interface | 8081 | Python/React | ✅ Active |
| 🤖 **koh-agent** | HTTP traffic capture & proxy | 6969 | Go 1.21+ | ✅ Active |
| 🐍 **FastAPI Server** | REST API & data processing | 8000 | Python 3.8+ | ✅ Active |
| � **Enhanced Dashboard** | Security analysis & penetration testing UI | 3000 | HTML/CSS/JS | ✅ Active |
| ⚙️ **PowerShell Scripts** | MITM system management & automation | - | PowerShell 5.1+ | ✅ Active |

---

## 📦 **Component Details**

---

### **🔒 mitmproxy MITM System**
**Technology:** Python 3.8+ | **Ports:** 9696 (proxy), 8081 (web UI) | **Version:** 12.2.0

Complete Man-in-the-Middle proxy system for HTTPS traffic interception and analysis.

**Key Features:**
- 🔐 **HTTPS Interception**: Full SSL/TLS traffic capture with certificate spoofing
- 🌐 **Web Interface**: Real-time traffic monitoring via mitmweb on port 8081
- 📜 **Certificate Management**: Automatic CA certificate generation and installation
- ⚡ **High Performance**: Asyncio-based proxy with minimal latency overhead
- 🔧 **Scriptable**: Python addon support for custom traffic modification
- 🛡️ **Security Focused**: Designed specifically for security testing workflows

**MITM Configuration:**
- **Proxy Port**: 9696 (configure in browser/application)
- **Web Interface**: http://localhost:8081 (mitmweb dashboard)
- **Certificate**: Auto-generated CA cert requires browser trust
- **Traffic Types**: HTTP, HTTPS, WebSocket support

**Usage:**
```bash
# Started automatically with MITM mode
.\kohStart.ps1 -UseMITM

# Manual mitmweb startup
mitmweb --web-port 8081 --listen-port 9696

# View real-time traffic
# Navigate to http://localhost:8081
```

**Integration with Koh-Popo:**
- **Dual Proxy Setup**: Works alongside koh-agent for comprehensive coverage
- **Certificate Trust**: Required for HTTPS interception functionality
- **Dashboard Integration**: MITM status monitored in main dashboard
- **PowerShell Management**: Full lifecycle management via kohStart.ps1/kohKill.ps1

---

### **🧠 AI Security Analysis Engine**
**Technology:** OpenAI GPT-4 | **Integration:** Real-time analysis | **Coverage:** OWASP Top 10

Advanced AI-powered vulnerability detection and security analysis system.

**Key Features:**
- 🤖 **GPT-4 Integration**: Latest OpenAI model for sophisticated threat detection
- 🛡️ **OWASP Top 10 Coverage**: Complete coverage of critical web vulnerabilities
- ⚡ **Real-time Analysis**: Instant security assessment for each captured request
- 📊 **Risk Scoring**: High/Medium/Low risk classification with detailed explanations
- 💡 **Remediation Guidance**: AI-generated fix recommendations and best practices
- 🔍 **Pattern Recognition**: Advanced heuristics for zero-day vulnerability detection

**Supported Vulnerability Types:**
1. **SQL Injection** - Union-based, blind, error-based detection
2. **Cross-Site Scripting (XSS)** - Reflected, stored, DOM-based variants
3. **Cross-Site Request Forgery (CSRF)** - Token validation and bypass detection
4. **Broken Authentication** - Session management and credential analysis
5. **Sensitive Data Exposure** - PII, credentials, API keys in traffic
6. **XML External Entities (XXE)** - XML processing vulnerability detection
7. **Broken Access Control** - Authorization bypass and privilege escalation
8. **Security Misconfiguration** - Server headers, CORS, CSP analysis
9. **Insecure Deserialization** - Object injection and RCE detection
10. **Known Vulnerable Components** - Outdated libraries and frameworks

**Analysis Workflow:**
```javascript
// Automatic analysis triggered for each capture
performSecurityAnalysis(captureId) {
    1. Extract request/response data
    2. Send to OpenAI GPT-4 for analysis
    3. Parse vulnerability findings
    4. Classify risk levels
    5. Generate remediation recommendations
    6. Display in dashboard Security Analysis tab
}
```

**AI Prompt Engineering:**
- **Contextual Analysis**: Request/response context provided to AI
- **OWASP Framework**: Analysis structured around OWASP Top 10 methodology
- **Code Examples**: AI generates specific exploit examples and fixes
- **False Positive Reduction**: Advanced prompting to minimize false alerts

---

### **⚔️ Live Penetration Testing Suite**
**Technology:** JavaScript/Python | **Target:** Real systems | **Validation:** Live exploit testing

Automated penetration testing framework with real-target proof-of-concept generation.

**Key Features:**
- 🎯 **Real-Target Testing**: Tests actual target systems, not simulations
- 💻 **POC Generation**: Automated proof-of-concept code creation
- 🧪 **Live Validation**: Executes exploits against real endpoints
- 🔒 **Safe Encoding**: Base64 and URL encoding for payload safety
- 📊 **Success Tracking**: Real-time exploit success/failure reporting
- 🛡️ **Ethical Testing**: Designed for authorized penetration testing only

**Supported Attack Vectors:**

#### **SQL Injection Testing**
```javascript
// UNION-based SQL injection
generateSQLInjectionPOC(url, parameter) {
    - Union select payload generation
    - Database fingerprinting attempts
    - Data extraction validation
    - Error-based injection testing
}
```

#### **Cross-Site Scripting (XSS)**
```javascript
// DOM and reflected XSS testing
executeXSSTest(url, parameter) {
    - Payload: <script>alert('XSS-TEST-' + Math.random())</script>
    - DOM manipulation verification
    - Cookie extraction attempts
    - Session hijacking simulation
}
```

#### **CSRF Token Testing**
```javascript
// Authentication bypass attempts
testCSRFProtection(url, tokenParam) {
    - Token validation bypass
    - Referer header manipulation
    - Origin header spoofing
    - State-changing request replication
}
```

**Penetration Testing Workflow:**
1. **Target Identification**: Extract vulnerable parameters from captures
2. **Payload Generation**: Create attack-specific payloads
3. **Safe Encoding**: Base64 encode payloads to prevent XSS in dashboard
4. **Live Execution**: Send crafted requests to actual target systems
5. **Response Analysis**: Parse responses for exploitation success indicators
6. **POC Documentation**: Generate detailed proof-of-concept reports

**Safety Features:**
- **Authorization Required**: Only tests authorized targets
- **Non-Destructive**: Read-only operations, no data modification
- **Payload Encoding**: All payloads safely encoded to prevent self-XSS
- **Rate Limiting**: Controlled request frequency to avoid DoS
- **Logging**: Complete audit trail of all penetration testing activities

---

### **🌙 Enhanced Dashboard UI**
**Technology:** HTML5/CSS3/JavaScript | **Port:** 3000 | **Theme:** Dark/Light | **Features:** Tabbed analysis

Modern security-focused dashboard with comprehensive analysis capabilities.

**Key Features:**
- 🎨 **Tabbed Modal System**: Organized Details/Security Analysis/Scan Options
- 👁️ **Viewed Indicators**: Green dot tracking for processed captures  
- 🔍 **Interactive Analysis**: Expandable vulnerability reports with remediation
- ⚔️ **Penetration Testing UI**: Live POC execution with real-time results
- 📊 **Enhanced Metrics**: Real-time capture, scan, and finding statistics
- 🌙 **Dark Theme Optimized**: Security professional-friendly interface

**Dashboard Sections:**

#### **📊 Main Dashboard**
- **Real-time Statistics**: Captures, scans, findings counters
- **System Health**: API, MITM, agent status monitoring  
- **Quick Actions**: Refresh, theme toggle, system controls
- **Live Updates**: Auto-refreshing capture feed

#### **🔍 Capture Details Modal**
**Tab 1: Details**
- HTTP method, URL, headers, body
- Response status, headers, content
- Timing information and metadata

**Tab 2: Security Analysis**  
- AI-powered OWASP Top 10 assessment
- Vulnerability classification and risk scoring
- Detailed remediation recommendations
- Code examples and fix suggestions

**Tab 3: Scan Options**
- README.md-based scanning configuration
- Custom payload testing options
- Target selection and attack vector choice

#### **⚔️ Penetration Testing Interface**
- **POC Generation**: Automated proof-of-concept creation
- **Live Testing**: Real-target exploit execution  
- **Result Visualization**: Success/failure indicators with detailed output
- **Safe Display**: Base64-encoded payloads prevent dashboard XSS

**Enhanced JavaScript Functions:**
```javascript
// Core dashboard functionality
showCaptureDetails(captureId)     // Enhanced modal with tabs
performSecurityAnalysis(capture)   // AI-powered vulnerability analysis  
generateSQLInjectionPOC(params)   // SQL injection POC creation
executeXSSTest(url, param)         // Live XSS testing
markCaptureAsViewed(captureId)     // Viewed indicator management
```

---

### **🤖 koh-agent (IAST Proxy Agent)**
**Technology:** Go 1.21+ | **Port:** 6969 (updated) | **Binary:** `koh-agent.exe`

The core traffic interception engine built in Go for high performance and reliability.

**Key Features:**
- 🔄 **HTTP/HTTPS Proxy**: Full transparent proxy with CONNECT method support
- 📊 **Intelligent Filtering**: Configurable domain patterns for targeted capture
- ⚡ **Connection Pooling**: Optimized HTTP client with connection reuse
- 🔐 **SSL/TLS Support**: Secure HTTPS tunneling and certificate handling
- 📁 **File-Based Storage**: JSON capture files with timestamp organization
- 🎯 **Selective Capture**: Only captures traffic matching configured patterns
- 🔧 **Command Line Interface**: `--port` and `--help` flags supported

**Configuration Files:**
- `agent/config.yaml` - Main configuration
- `agent/config-enhanced.yaml` - Advanced settings  
- `agent/debug_config.yaml` - Debug configuration

**Usage:**
```bash
koh-agent                    # Start with default config (port 6969)
koh-agent --port 9090        # Start on custom port
koh-agent --help             # Show help information
```

**MITM Integration:**
- **HTTP Traffic**: koh-agent handles HTTP on port 6969
- **HTTPS Traffic**: mitmproxy handles HTTPS on port 9696  
- **Dual Proxy Setup**: Both proxies work together for complete coverage
- **Certificate Management**: mitmproxy CA cert required for HTTPS interception

**Capture Strategy:**
- **Default Behavior**: Forwards all traffic, captures only configured domains
- **Domain Patterns**: Supports wildcards (`*.example.com`, `example.*`, `*`)
- **Performance**: Minimal overhead for non-captured traffic
- **Storage**: Captures saved as `capture_<id>.koh` files in `agent/captures/`

---

### **🐍 FastAPI Server (Data Processing Engine)**
**Technology:** Python 3.8+ | **Port:** 8000 | **Entry:** `server/main.py`

High-performance async API server for capture processing and dashboard integration.

**Key Features:**
- 🚀 **FastAPI Framework**: Modern async Python web framework
- 📁 **File-Based Reading**: Direct access to agent capture files
- 🌐 **Public Endpoints**: `/captures` endpoint accessible without authentication
- 📊 **Real-time Processing**: Live parsing of capture files
- 🔍 **Intelligent Discovery**: Auto-detects capture directory locations
- 🏥 **Health Monitoring**: Comprehensive `/health` endpoint
- 📚 **Auto Documentation**: Interactive API docs at `/docs`

**Key Endpoints:**
```
GET  /health                  # System health and status
GET  /captures                # List captured traffic (public)
GET  /docs                    # Interactive API documentation  
POST /api/v1/upload           # Upload capture files
GET  /api/v1/captures         # Authenticated captures endpoint
```

**Capture Discovery:**
The server automatically searches for captures in:
1. `agent/captures/` (primary location)
2. `captures/` (fallback location)
3. `./agent/captures/` (relative path)
4. `./captures/` (relative fallback)

**Enhanced JSON Response:**
```json
{
  "captures": [...],
  "total": 150,
  "status": "success", 
  "message": "Found 150 captures from IAST agent"
}
```

---

### **🌐 Web Dashboard (Security Monitoring UI)**
**Technology:** HTML5/CSS3/JavaScript | **Port:** 3000 | **Entry:** `dashboard-dark.html`

Modern responsive web interface with dark theme for security monitoring.

**Key Features:**
- 🌙 **Dark Theme**: Elegant dark UI with purple/blue accents
- 🎨 **Theme Toggle**: Instant dark/light mode switching
- 📱 **Responsive Design**: Mobile-friendly adaptive layout
- 📊 **Real-time Updates**: Auto-refreshing capture data
- 🔗 **API Integration**: Connects to `/captures` endpoint
- ⚡ **Fast Loading**: Optimized for performance

**Dashboard Files:**
- `dashboard-dark.html` - Main dark theme dashboard
- `dark-theme.css` - Dark theme styling
- `ui/` - Additional UI components

---

### **⚙️ PowerShell Management Scripts**
**Technology:** PowerShell 5.1+ | **Platform:** Windows | **Theme Support:** ✅

Comprehensive system management with enhanced theming and error handling.

#### **🚀 kohStart.ps1 - Enhanced System Startup**

**New Features:**
- ✅ **Improved Server Startup**: Better process management and error handling
- ✅ **Dependency Auto-Install**: Automatic Python package installation
- ✅ **Port Conflict Resolution**: Intelligent cleanup of conflicting processes
- ✅ **Health Verification**: Tests both `/health` and `/captures` endpoints
- ✅ **Extended Timeout**: 60-second startup timeout with progress updates
- ✅ **Better Diagnostics**: Detailed error reporting and job monitoring

**Usage:**
```powershell
.\kohStart.ps1                      # Start all components (dark theme)
.\kohStart.ps1 -AgentOnly           # Start only koh-agent
.\kohStart.ps1 -ServerOnly          # Start only server components
.\kohStart.ps1 -Theme light         # Use light theme
.\kohStart.ps1 -Port 9090           # Custom agent port
.\kohStart.ps1 -EnableProxy         # Configure system proxy
.\kohStart.ps1 -Verbose             # Show detailed output
```

#### **📊 kohStatus.ps1 - Enhanced System Monitoring**

**New Features:**
- ✅ **Captures Endpoint Testing**: Specifically tests `/captures` functionality
- ✅ **Enhanced Diagnostics**: PowerShell job monitoring and process analysis
- ✅ **Capture Statistics**: Shows recent capture information
- ✅ **Better Error Reporting**: Detailed failure analysis
- ✅ **Job State Monitoring**: Tracks background PowerShell jobs

**Usage:**
```powershell
.\kohStatus.ps1                     # Standard status check
.\kohStatus.ps1 -Detailed           # Comprehensive system info
.\kohStatus.ps1 -Continuous         # Real-time monitoring
.\kohStatus.ps1 -Verbose            # Show detailed diagnostics
.\kohStatus.ps1 -Json               # JSON output for automation
```

#### **🛑 kohKill.ps1 - Enhanced System Shutdown**

**Features:**
- ✅ **Port-Based Cleanup**: Improved process termination by port usage
- ✅ **Process Verification**: Confirms successful shutdown
- ✅ **Proxy Cleanup**: Disables system proxy settings
- ✅ **Temp File Cleanup**: Removes build artifacts and temporary files
- ✅ **Enhanced Diagnostics**: Better error reporting and troubleshooting

**Usage:**
```powershell
.\kohKill.ps1                       # Graceful shutdown all
.\kohKill.ps1 -Force -NoConfirm     # Immediate force shutdown
.\kohKill.ps1 -AgentOnly            # Stop only koh-agent
.\kohKill.ps1 -ServerOnly           # Stop only servers
.\kohKill.ps1 -DisableProxy         # Only disable proxy settings
.\kohKill.ps1 -Verbose              # Show detailed output
```

---

## 📋 **Changelog & Version History**

### **🚀 Version 3.0.0 - MITM Security Enhancement Release** 
**Release Date:** *October 20, 2025*  
**Development Period:** *October 20, 2025 (Single-day intensive development)*  
**Codename:** *"Prometheus"* - AI-powered security analysis

**Major Features Added:**

#### **🔒 MITM HTTPS Interception System**
- **✅ mitmproxy Integration**: Complete MITM proxy system using mitmproxy 12.2.0
- **✅ HTTPS Traffic Capture**: Full SSL/TLS interception capabilities on port 9696
- **✅ Certificate Management**: Automatic CA certificate installation and trust
- **✅ Web Interface**: mitmweb interface accessible at port 8081
- **✅ Dual Proxy Architecture**: Original agent (6969) + MITM proxy (9696) configuration

#### **🧠 AI-Powered Security Analysis**
- **✅ OpenAI Integration**: GPT-4 powered vulnerability detection
- **✅ OWASP Top 10 Analysis**: Automated security assessment for each capture
- **✅ Vulnerability Classification**: SQL Injection, XSS, CSRF, and 7 other categories
- **✅ Risk Scoring**: High/Medium/Low risk assessment with detailed explanations
- **✅ Remediation Suggestions**: AI-generated fix recommendations

#### **⚔️ Live Penetration Testing Suite**
- **✅ Real-Target POC Generation**: Automated proof-of-concept creation
- **✅ SQL Injection Testing**: Live UNION-based and boolean-blind attack vectors
- **✅ XSS Exploitation**: DOM and reflected XSS payload generation and testing
- **✅ CSRF Token Bypass**: Authentication bypass attempt automation
- **✅ Exploit Validation**: Live testing against actual target systems
- **✅ Base64 Payload Encoding**: Security-hardened payload delivery

#### **🌙 Enhanced Dashboard UI**
- **✅ Tabbed Modal System**: Details/Security Analysis/Scan Options organization
- **✅ Viewed Capture Indicators**: Green dot tracking for processed captures
- **✅ Interactive Security Reports**: Expandable vulnerability details
- **✅ Penetration Test Results**: Live POC execution with success/failure indicators
- **✅ Enhanced Status Cards**: Real-time system health monitoring

#### **⚙️ MITM System Management**
- **✅ Enhanced PowerShell Scripts**: Full MITM lifecycle management
- **✅ kohStart.ps1 MITM Mode**: `-UseMITM` flag for MITM proxy startup
- **✅ Automatic Process Management**: Intelligent process cleanup and restart
- **✅ Port Conflict Resolution**: Automatic cleanup of conflicting services
- **✅ MITM Status Monitoring**: Dedicated health checks for proxy system

**Technical Improvements:**

#### **🔧 API & Backend Enhancements**
- **✅ Enhanced Error Handling**: Graceful degradation for missing endpoints
- **✅ API Compatibility Layer**: Backward compatibility with original server
- **✅ Performance Optimizations**: Reduced API call overhead
- **✅ Debug Logging**: Comprehensive console debugging for troubleshooting

#### **🛡️ Security Hardening**
- **✅ XSS Prevention**: Base64 encoding for all dynamic payloads
- **✅ Safe String Handling**: Elimination of direct HTML injection
- **✅ Input Sanitization**: Secure parameter handling in penetration tests
- **✅ Content Security Policy**: Enhanced CSP headers for dashboard

#### **📁 File Structure Optimizations**
- **✅ MITM Integration Files**: mitmproxy configuration and script files
- **✅ Enhanced Configuration**: Extended config files for MITM settings
- **✅ Backup Management**: Automatic backup creation for critical configurations
- **✅ Cleanup Automation**: Smart file cleanup for temporary artifacts

**Bug Fixes & Compatibility:**

#### **🐛 Dashboard Loading Issues**
- **✅ Fixed API Endpoint Conflicts**: Resolved 404 errors on /api/v1/scans and /api/v1/findings
- **✅ Promise.all() Optimization**: Prevented hanging on non-existent endpoints
- **✅ Modal Display Compatibility**: Fixed showCaptureDetails() function errors
- **✅ JavaScript Error Handling**: Enhanced error reporting and fallback mechanisms

#### **🔧 PowerShell Script Fixes**
- **✅ kohStatus.ps1 Syntax Error**: Fixed missing closing brace in Show-StatusBanner function
- **✅ Process Detection Logic**: Improved mitmweb and mitmdump process identification
- **✅ Port Testing Reliability**: Enhanced TCP connection testing for MITM ports
- **✅ Error Output Formatting**: Better error message formatting and debugging

**Migration Notes:**
- **Browser Proxy**: Update proxy settings to use port 9696 for HTTPS interception
- **Certificate Trust**: Install mitmproxy CA certificate for HTTPS capture
- **Configuration**: MITM mode requires `-UseMITM` flag when starting system
- **Port Usage**: New port allocation - 6969 (agent), 8000 (API), 3000 (dashboard), 9696 (MITM), 8081 (mitmweb)

**Compatibility:**
- **Backward Compatible**: All original features maintained
- **Enhanced Mode**: MITM features available via flag activation
- **Graceful Degradation**: System functions without MITM if not configured

---

### **🔄 Version 2.1.0 - Dashboard Enhancement Release**
**Release Date:** *September 15, 2025*  
**Development Period:** *September 10-15, 2025*  
**Codename:** *"Aurora"* - Dark theme revolution

**Features:**
- Enhanced dark theme dashboard with responsive design
- Improved PowerShell management scripts with better error handling
- Better API integration with FastAPI server optimizations
- Responsive UI components with mobile-friendly layouts
- Auto-refresh capabilities and real-time updates
- Theme toggle functionality (dark/light mode switching)

---

### **🎯 Version 2.0.0 - PowerShell Automation Release**
**Release Date:** *August 22, 2025*  
**Development Period:** *August 15-22, 2025*  
**Codename:** *"Titan"* - Complete automation overhaul

**Features:**
- Complete PowerShell script automation (kohStart.ps1, kohStatus.ps1, kohKill.ps1)
- Automated dependency management and installation
- Enhanced error handling and diagnostics
- Health monitoring and system status checks
- Port conflict resolution and process management
- Themed output with color-coded status messages

---

### **⚡ Version 1.5.0 - FastAPI Integration Release**
**Release Date:** *July 10, 2025*  
**Development Period:** *July 5-10, 2025*  
**Codename:** *"Velocity"* - High-performance API layer

**Features:**
- FastAPI server implementation for REST API endpoints
- Real-time capture processing and JSON response formatting
- Interactive API documentation with Swagger UI
- Health monitoring endpoints and system diagnostics
- Async processing for improved performance
- File-based capture reading with intelligent discovery

---

### **🛡️ Version 1.0.0 - Foundation Release**
**Release Date:** *June 1, 2025*  
**Development Period:** *May 15 - June 1, 2025*  
**Codename:** *"Genesis"* - Initial framework establishment

**Features:**
- Go-based koh-agent HTTP proxy implementation
- Basic traffic capture and file storage system
- Domain pattern filtering for selective capture
- Simple web dashboard with basic traffic viewing
- Configuration management with YAML files
- Cross-platform compatibility (Windows focus)

---

## 📋 **System Requirements**

### **🖥️ Operating System**
- **Primary Platform:** Windows 10/11 (x64)
- **PowerShell:** Version 5.1 or higher
- **Architecture:** 64-bit (x64) required
- **Privileges:** Administrator rights recommended

### **💻 Software Dependencies**

| Software | Version | Purpose | Auto-Install |
|----------|---------|---------|--------------|
| **Go** | 1.21+ | koh-agent compilation | ❌ Manual |
| **Python** | 3.8+ | FastAPI server | ❌ Manual |
| **PowerShell** | 5.1+ | Management scripts | ✅ Built-in |

### **🐍 Python Packages (Auto-Installed)**
- `fastapi>=0.104.0` - Web framework
- `uvicorn[standard]>=0.24.0` - ASGI server with extras
- `python-multipart>=0.0.6` - File upload support
- `sqlalchemy>=2.0.0` - Database ORM
- `pydantic>=2.0.0` - Data validation
- `structlog>=23.0.0` - Structured logging
- `httpx>=0.25.0` - HTTP client
- `mitmproxy>=12.2.0` - MITM proxy system for HTTPS interception
- `openai>=1.0.0` - AI-powered security analysis (optional)
- `requests>=2.25.0` - HTTP library for penetration testing

### **🔧 Hardware Requirements**

#### **Minimum Requirements**
- **CPU:** 2 cores, 2.0 GHz
- **RAM:** 4 GB
- **Storage:** 2 GB free space
- **Network:** 100 Mbps

#### **Recommended Requirements**
- **CPU:** 4+ cores, 3.0+ GHz
- **RAM:** 8+ GB
- **Storage:** 10+ GB SSD
- **Network:** 1 Gbps

---

## 🚀 **Quick Installation & Setup**

### **📋 Pre-Installation Checklist**

Ensure your system has:
- ✅ **Windows 10/11** (64-bit)
- ✅ **Go 1.21+** ([Download](https://golang.org/dl/))
- ✅ **Python 3.8+** ([Download](https://python.org/downloads/))
- ✅ **Administrator privileges**
- ✅ **2+ GB free disk space**

### **⚡ One-Command Setup (MITM Mode)**

```powershell
# Clone and start with MITM HTTPS interception
git clone https://github.com/your-org/koh-popo.git
cd koh-popo
.\kohStart.ps1 -UseMITM
```

### **⚡ Traditional Setup (HTTP Only)**

```powershell
# Clone and start traditional HTTP proxy
git clone https://github.com/your-org/koh-popo.git
cd koh-popo
.\kohStart.ps1
```

### **✅ Verification Steps**

1. **Check System Status**
   ```powershell
   .\kohStatus.ps1 -Detailed
   ```

2. **Access Dashboard**
   ```
   http://localhost:3000/dashboard-dark.html
   ```

3. **Test API Health**
   ```
   http://localhost:8000/health
   ```

4. **Test Captures Endpoint**
   ```
   http://localhost:8000/captures
   ```

---

## 🎯 **Quick Start Guide**

### **🚀 5-Minute Setup**

1. **Download and Start**
   ```powershell
   git clone https://github.com/your-org/koh-popo.git
   cd koh-popo
   .\kohStart.ps1
   ```

2. **Access Interfaces**
   ```
   � Dashboard: http://localhost:3000/dashboard-dark.html
   📚 API Docs:  http://localhost:8000/docs
   ❤️ Health:    http://localhost:8000/health
   📊 Captures:  http://localhost:8000/captures
   🔒 MITM Web:  http://localhost:8081 (if MITM enabled)
   ```

3. **Configure Browser Proxy**
   - **HTTPS (MITM):** Set proxy to `127.0.0.1:9696` for HTTPS interception
   - **HTTP Only:** Set proxy to `127.0.0.1:6969` for HTTP traffic
   - **Certificate:** Install mitmproxy CA cert for HTTPS (auto-prompted)

4. **Start Security Testing**
   - Browse websites normally with configured proxy
   - HTTPS traffic captured via MITM (port 9696)
   - HTTP traffic captured via agent (port 6969)
   - View results with AI analysis in real-time dashboard
   - Execute penetration tests directly from capture modals

### **⚡ Quick Commands**

| Action | Command | Description |
|--------|---------|-------------|
| � **Start MITM** | `.\kohStart.ps1 -UseMITM` | Start with HTTPS interception |
| 🚀 **Start HTTP** | `.\kohStart.ps1` | Start traditional HTTP proxy |
| 📊 **Status** | `.\kohStatus.ps1` | Check system health |
| 🛑 **Stop All** | `.\kohKill.ps1` | Stop all components |
| 🔧 **Build** | `.\build-agent.ps1` | Build koh-agent binary |
| � **Dashboard** | Open `http://localhost:3000/dashboard-dark.html` | Enhanced security analysis interface |
| 🔒 **MITM Web** | Open `http://localhost:8081` | Real-time HTTPS traffic viewer |
| 📚 **API Docs** | Open `http://localhost:8000/docs` | Interactive API documentation |

---

## 🔧 **Configuration**

### **🤖 IAST Agent Configuration**

Edit `agent/config.yaml`:
```yaml
# Basic settings
port: 8080
server_url: "http://localhost:8000"
capture_dir: "./captures"

# Domain filtering - only capture these patterns
domain_patterns:
  - "example.com"        # Exact match
  - "*.test.local"       # Wildcard subdomain
  - "api.*"              # Wildcard TLD
  - "*"                  # Capture everything (use carefully)

# Performance tuning
performance:
  batch_size: 50
  worker_threads: 4
  compression_level: 6

# Security
redacted_headers:
  - "authorization"
  - "cookie"
  - "x-api-key"
```

### **🎨 Theme Configuration**

Themes auto-detect based on time:
- **6 AM - 6 PM:** Light theme
- **6 PM - 6 AM:** Dark theme

Override with:
```powershell
.\kohStart.ps1 -Theme dark      # Force dark theme
.\kohStart.ps1 -Theme light     # Force light theme
.\kohStart.ps1 -Theme auto      # Auto-detect (default)
```

---

## 🔍 **Traffic Capture Strategy**

### **🎯 Intelligent Filtering**

The koh-agent uses intelligent filtering to minimize performance impact:

1. **Forward Everything**: All traffic is proxied regardless of configuration
2. **Capture Selectively**: Only traffic matching `domain_patterns` is captured
3. **Minimal Overhead**: Non-captured traffic has minimal processing overhead

### **📊 Capture Workflow**

```mermaid
graph LR
    A[Browser Request] --> B[koh-agent :8080]
    B --> C{Domain Match?}
    C -->|Yes| D[Capture & Forward]
    C -->|No| E[Forward Only]
    D --> F[Save to .koh file]
    D --> G[Target Server]
    E --> G
    G --> H[Response]
    H --> B
    B --> A
```

### **📁 File Structure**

```
agent/captures/
├── capture_cap_1634567890123.koh    # Request to example.com
├── capture_cap_1634567891456.koh    # Another captured request
└── capture_cap_1634567892789.koh    # Most recent capture
```

Each `.koh` file contains:
```json
{
  "id": "cap_1634567890123",
  "method": "GET",
  "url": "https://example.com/api/data",
  "headers": {...},
  "body": "...",
  "response_status": 200,
  "response_headers": {...},
  "response_body": "...",
  "timestamp": "2025-10-18T14:30:00.000Z",
  "duration": 0.234,
  "remote_addr": "192.168.1.100:51234"
}
```

---

## 🐛 **Troubleshooting**

### **Common Issues & Solutions**

#### **� MITM Proxy Issues**
```powershell
# Check mitmproxy installation
python -m pip show mitmproxy

# Test MITM proxy connectivity
Test-NetConnection -ComputerName 127.0.0.1 -Port 9696

# Check certificate installation
certlm.msc  # Look for mitmproxy CA certificate

# View MITM web interface
Start-Process "http://localhost:8081"

# Manual MITM startup for debugging
mitmweb --web-port 8081 --listen-port 9696 --verbose
```

#### **🧠 AI Security Analysis Issues**
```powershell
# Check OpenAI API configuration
# Verify API key in environment or configuration

# Test AI analysis functionality
# Check browser console for API call errors

# Fallback without AI
# Dashboard works without OpenAI, shows basic vulnerability patterns
```

#### **⚔️ Penetration Testing Issues**
```powershell
# Check target accessibility
Test-NetConnection -ComputerName target-domain.com -Port 443

# Verify payload encoding
# All payloads should be base64 encoded for safety

# Review browser console
# Check for JavaScript errors in penetration testing functions
```

#### **�🚫 koh-agent Won't Start**
```powershell
# Check Go installation
go version

# Rebuild agent
cd agent
go build -o koh-agent.exe main.go

# Check port availability
Test-NetConnection -ComputerName 127.0.0.1 -Port 8080
```

#### **❌ FastAPI Server Issues**
```powershell
# Check Python and packages
python --version
python -m pip list | findstr fastapi

# View detailed startup logs
.\kohStart.ps1 -Verbose

# Check server health
Invoke-WebRequest -Uri "http://localhost:8000/health"
```

#### **📡 Captures Not Showing**
```powershell
# Check capture directory
Get-ChildItem agent\captures -Filter "*.koh" | Measure-Object

# Test captures endpoint directly
Invoke-WebRequest -Uri "http://localhost:8000/captures?limit=5"

# Verify domain patterns in config
Get-Content agent\config.yaml
```

#### **🌐 Dashboard Not Loading**
```powershell
# Check if dashboard server is running
Test-NetConnection -ComputerName 127.0.0.1 -Port 3000

# View system status
.\kohStatus.ps1 -Detailed

# Restart dashboard only
.\kohKill.ps1 -ServerOnly
.\kohStart.ps1 -ServerOnly
```

### **🔧 Debug Commands**
```powershell
# Full system diagnostic
.\kohStatus.ps1 -Detailed -Verbose

# Check all related processes
Get-Process | Where-Object {$_.Name -like "*python*" -or $_.Name -like "*node*" -or $_.Name -like "*koh*"}

# Monitor PowerShell background jobs
Get-Job | Format-Table -AutoSize

# Test individual components
Invoke-WebRequest -Uri "http://localhost:8000/health"
Invoke-WebRequest -Uri "http://localhost:8000/captures"
Test-NetConnection -ComputerName 127.0.0.1 -Port 8080
```

---

## 🧹 **Cleanup & File Management**

### **📁 Files You Can Remove**

The following files can be safely deleted to clean up your workspace:

#### **Backup Files**
- `agent/config-enhanced.yaml.backup`
- `agent/enhanced_features.go.backup`

#### **Test Files**
- `test_uploads/` (entire directory with 50+ test captures)
- `test_cli_upload.koh`
- `test_capture.koh`
- `findings_export_*.json`

#### **Development/Debug Files**
- `comprehensive-debug.html`
- `dashboard-test.html`
- `debug-dashboard.html`
- `system-status.html`
- `api-test.html`

#### **Unused Scripts**
- `Monitor-Traffic.ps1`
- `Test-Proxy.ps1`
- `start_server.py`
- `cli_test.py`
- `test_integration.py`
- `test_kohp.db`

### **🧹 Cleanup Script**
```powershell
# Remove backup files
Remove-Item "agent\*.backup" -Force -ErrorAction SilentlyContinue

# Remove test uploads
Remove-Item "test_uploads" -Recurse -Force -ErrorAction SilentlyContinue

# Remove debug files
Remove-Item "*debug*.html", "*test*.html", "*test*.koh" -Force -ErrorAction SilentlyContinue

# Remove old exports
Remove-Item "findings_export_*.json" -Force -ErrorAction SilentlyContinue
```

---

## 📈 **Performance & Monitoring**

### **📊 Performance Metrics**

Monitor system performance with:
```powershell
.\kohStatus.ps1 -Detailed
```

**Key Metrics:**
- **CPU Usage**: < 50% recommended
- **Memory Usage**: < 70% recommended  
- **Capture File Count**: Monitored automatically
- **API Response Time**: < 1 second typical
- **Agent Proxy Latency**: < 100ms additional

### **🔧 Performance Tuning**

**For High Traffic:**
```yaml
# agent/config.yaml
performance:
  batch_size: 100        # Larger batches
  worker_threads: 8      # More workers
  compression_level: 1   # Lower compression
```

**For Low Resources:**
```yaml
# agent/config.yaml  
performance:
  batch_size: 25         # Smaller batches
  worker_threads: 2      # Fewer workers
  compression_level: 9   # Higher compression
```

---

## 🚀 **Advanced Usage**

### **🔧 Custom Port Configuration**
```powershell
# Start agent on different port
.\kohStart.ps1 -Port 9090

# Or set in config
# agent/config.yaml: port: 9090
```

### **🌐 Remote Access Setup**
```powershell
# Start server on all interfaces (be careful with security)
# Modify server/main.py: host="0.0.0.0"
```

### **📊 API Integration**
```python
import requests

# Get captures programmatically
response = requests.get("http://localhost:8000/captures?limit=100")
captures = response.json()

# Process capture data
for capture in captures['captures']:
    print(f"{capture['method']} {capture['domain']} -> {capture['status_code']}")
```

---

## 🔗 **Quick Links & Resources**

### **🌐 Local Access Points**
- **🌙 Dark Dashboard**: [http://localhost:3000/dashboard-dark.html](http://localhost:3000/dashboard-dark.html)
- **📚 API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **❤️ Health Check**: [http://localhost:8000/health](http://localhost:8000/health)
- **📊 Captures API**: [http://localhost:8000/captures](http://localhost:8000/captures)
- **🔧 Agent Health**: [http://localhost:8080/health](http://localhost:8080/health)

### **📖 Documentation**
- [Go Installation Guide](https://golang.org/dl/)
- [Python Installation Guide](https://python.org/downloads/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [OWASP Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)

### **⚙️ Management Commands**
```powershell
.\kohStart.ps1           # Start all components
.\kohStatus.ps1          # Check system status
.\kohKill.ps1            # Stop all components
.\build-agent.ps1        # Build koh-agent binary
```

---

## � **Complete Version History**

### **🗓️ Release Timeline**

| Version | Release Date | Codename | Major Features | Development Days |
|---------|-------------|----------|----------------|------------------|
| **3.0.0** | Oct 20-21, 2025 | *Prometheus* | MITM HTTPS, AI Analysis, Penetration Testing | 2 days (intensive) |
| **2.1.0** | Sep 15, 2025 | *Aurora* | Dark Theme, Enhanced Dashboard | 5 days |
| **2.0.0** | Aug 22, 2025 | *Titan* | PowerShell Automation, System Management | 7 days |
| **1.5.0** | Jul 10, 2025 | *Velocity* | FastAPI Integration, REST API | 5 days |
| **1.0.0** | Jun 1, 2025 | *Genesis* | Foundation Framework, Go Agent | 17 days |

### **📊 Development Statistics**

**Total Development Time:** 36 days across 5 major releases  
**Most Intensive Release:** Version 3.0.0 (complete MITM overhaul in 2 days)  
**Longest Development:** Version 1.0.0 (foundation establishment - 17 days)  
**Framework Evolution:** HTTP Proxy → API Integration → UI Enhancement → Automation → MITM Security

### **🔄 Version Feature Matrix**

| Feature Category | v1.0.0 | v1.5.0 | v2.0.0 | v2.1.0 | v3.0.0 |
|------------------|--------|--------|--------|--------|--------|
| **HTTP Proxy** | ✅ Basic | ✅ Enhanced | ✅ Automated | ✅ Themed | ✅ Advanced |
| **HTTPS MITM** | ❌ | ❌ | ❌ | ❌ | ✅ Full |
| **Web Dashboard** | ✅ Basic | ✅ API-Connected | ✅ Managed | ✅ Dark Theme | ✅ AI-Enhanced |
| **PowerShell Automation** | ❌ | ❌ | ✅ Full | ✅ Enhanced | ✅ MITM-Integrated |
| **REST API** | ❌ | ✅ FastAPI | ✅ Health Checks | ✅ Optimized | ✅ Compatible |
| **AI Security Analysis** | ❌ | ❌ | ❌ | ❌ | ✅ OWASP Top 10 |
| **Penetration Testing** | ❌ | ❌ | ❌ | ❌ | ✅ Live POC |
| **Certificate Management** | ❌ | ❌ | ❌ | ❌ | ✅ Auto-Install |

### **🎯 Release Milestones**

#### **🛡️ Security Milestones**
- **v1.0.0:** Basic traffic interception established
- **v2.1.0:** Security-focused dark theme UI implemented  
- **v3.0.0:** Complete security testing framework with MITM and AI analysis

#### **🚀 Performance Milestones**
- **v1.5.0:** Async FastAPI server for high-performance processing
- **v2.0.0:** Automated system management reducing manual overhead
- **v3.0.0:** Dual-proxy architecture for comprehensive traffic coverage

#### **🎨 User Experience Milestones**
- **v1.0.0:** Command-line interface with basic configuration
- **v2.1.0:** Modern dark theme dashboard with responsive design
- **v3.0.0:** Tabbed modal interface with real-time penetration testing

### **🔮 Future Roadmap**

#### **Planned Version 3.1.0 - "Atlas"** *(Q4 2025)*
- **API Security Testing**: REST API endpoint vulnerability scanning
- **Authentication Testing**: JWT, OAuth, session management analysis
- **Automated Reporting**: PDF/HTML security assessment reports
- **Team Collaboration**: Multi-user dashboard with role-based access

#### **Planned Version 4.0.0 - "Phoenix"** *(Q1 2026)*  
- **Cloud Integration**: AWS/Azure/GCP security testing capabilities
- **Container Security**: Docker/Kubernetes penetration testing
- **Mobile App Testing**: iOS/Android application security analysis
- **Machine Learning**: Advanced AI threat detection beyond OWASP Top 10

---

## 📝 **Detailed Version History & Changelog**

### **Version 3.0.0 - "Prometheus"** 🔥
**Release Date:** October 20-21, 2025  
**Development Time:** 2 days (intensive development)  
**Major Release - MITM Security Framework**

#### **🆕 New Features**
- **MITM HTTPS Interception**: Complete mitmproxy integration for HTTPS traffic analysis
- **AI-Powered Security Analysis**: OpenAI integration for OWASP Top 10 vulnerability detection  
- **Live Penetration Testing**: Real-time POC generation and exploit validation
- **Enhanced PowerShell Scripts**: kohStart, kohStatus, kohKill with MITM support
- **Certificate Management**: Automatic mitmproxy CA certificate handling
- **Dual-Proxy Architecture**: HTTP (Go agent) + HTTPS (mitmproxy) comprehensive coverage
- **Advanced Dashboard Modal**: Tabbed interface for captures, analysis, and scanning
- **Clear All Captures**: Bulk capture management functionality

#### **🔧 Technical Improvements**
- **Python MITM Agent**: Custom `agent/mitm_agent.py` for traffic capture
- **Enhanced Server API**: New endpoints for capture clearing and analysis
- **Robust Process Management**: Improved start/stop/status detection
- **Project Launcher**: `start_mitm_proxy.py` for reliable mitmproxy startup
- **Cross-Platform Compatibility**: Windows PowerShell and Python integration

#### **🎨 UI/UX Enhancements**
- **Security-Focused Interface**: Dark theme optimized for security professionals
- **Real-Time Analysis Display**: Live vulnerability assessment in modal windows
- **Enhanced Status Reporting**: Detailed process and port status information
- **Professional Logging**: Structured console output with timestamps and icons

#### **📦 Files Added/Modified (October 20-21, 2025)**
- ✅ `agent/mitm_agent.py` - New MITM proxy agent
- ✅ `start_mitm_proxy.py` - New launcher script
- ✅ `start_koh_system.py` - Combined system launcher
- 🔄 `enhanced_server.py` - Added capture clearing API
- 🔄 `dashboard-dark.html` - Enhanced with Clear All functionality
- 🔄 `kohStart.ps1` - MITM integration and default enablement
- 🔄 `kohStatus.ps1` - Enhanced MITM detection and reporting
- 🔄 `kohKill.ps1` - Improved process cleanup for MITM components
- 🔄 `README.md` - Comprehensive documentation updates

---

### **Version 2.1.0 - "Aurora"** 🌟  
**Release Date:** September 15, 2025  
**Development Time:** 5 days  
**UI Enhancement Release**

#### **🆕 New Features**
- **Dark Theme Dashboard**: Professional security-focused interface
- **Enhanced Visual Design**: Modern color scheme and typography
- **Responsive Layout**: Improved mobile and tablet compatibility
- **Theme Configuration**: Configurable light/dark/auto theme modes

#### **🔧 Technical Improvements**
- **CSS Architecture**: Modular styling system
- **Performance Optimization**: Reduced dashboard load times
- **Cross-Browser Compatibility**: Enhanced support for Firefox, Chrome, Edge

---

### **Version 2.0.0 - "Titan"** ⚡  
**Release Date:** August 22, 2025  
**Development Time:** 7 days  
**Automation & Management Release**

#### **🆕 New Features**
- **PowerShell Automation Suite**: Complete system management scripts
- **Health Monitoring**: Comprehensive system status checking
- **Automated Startup**: One-command system initialization
- **Process Management**: Intelligent start/stop/restart capabilities

#### **🔧 Technical Improvements**
- **Background Job Management**: Reliable service orchestration
- **Error Handling**: Robust failure detection and recovery
- **Port Conflict Resolution**: Automatic port availability checking
- **System Integration**: Windows service-like behavior

#### **📦 Files Added**
- ✅ `kohStart.ps1` - System startup automation
- ✅ `kohStatus.ps1` - Health monitoring and status reporting  
- ✅ `kohKill.ps1` - Graceful system shutdown

---

### **Version 1.5.0 - "Velocity"** 🚀  
**Release Date:** July 10, 2025  
**Development Time:** 5 days  
**API Integration Release**

#### **🆕 New Features**
- **FastAPI Backend**: High-performance async web server
- **REST API Endpoints**: Standardized HTTP API for captures and analysis
- **JSON Data Processing**: Structured capture format and manipulation
- **Health Check System**: API endpoint monitoring

#### **🔧 Technical Improvements**
- **Async Architecture**: Non-blocking request processing
- **Data Validation**: Pydantic models for request/response validation
- **API Documentation**: Auto-generated OpenAPI/Swagger docs

#### **📦 Files Added**
- ✅ `enhanced_server.py` - FastAPI backend server
- ✅ `/api/*` endpoints - RESTful API structure

---

### **Version 1.0.0 - "Genesis"** 🌱  
**Release Date:** June 1, 2025  
**Development Time:** 17 days  
**Foundation Release**

#### **🆕 New Features**
- **Go-Based HTTP Proxy**: Core traffic interception engine
- **Basic Web Dashboard**: HTML interface for capture viewing
- **Capture System**: HTTP request/response logging
- **Configuration Management**: YAML-based settings

#### **🔧 Technical Foundation**
- **Go Proxy Agent**: High-performance HTTP traffic capture
- **File-Based Storage**: Local capture persistence
- **Basic Analytics**: Request/response analysis
- **Cross-Platform Support**: Windows, Linux, macOS compatibility

#### **📦 Initial Project Structure**
- ✅ `agent/` - Go proxy implementation
- ✅ `captures/` - Capture storage directory
- ✅ `dashboard.html` - Basic web interface
- ✅ `config.yaml` - Configuration file

---

## 📞 **Support & Contributing**

### **🆘 Getting Help**
- 📧 **Email**: support@koh-popo.com
- 🐛 **Issues**: [GitHub Issues](https://github.com/your-org/koh-popo/issues)
- 📖 **Wiki**: [Project Wiki](https://github.com/your-org/koh-popo/wiki)

### **🤝 Contributing**
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `.\kohStatus.ps1 -Detailed`
5. Submit a pull request

### **📄 License**
MIT License - see LICENSE file for details

---

<div align="center">

**🛡️ Secure your applications with Koh-Popo's intelligent IAST framework! 🔒**

*Now featuring MITM HTTPS interception, AI-powered security analysis, and live penetration testing capabilities*

[![GitHub stars](https://img.shields.io/github/stars/your-org/koh-popo?style=social)](https://github.com/your-org/koh-popo)
[![MITM](https://img.shields.io/badge/MITM-HTTPS%20Ready-red)](https://github.com/your-org/koh-popo)
[![AI Powered](https://img.shields.io/badge/AI-OWASP%20Analysis-blue)](https://github.com/your-org/koh-popo)

Made with 💜 by the Koh-Popo Security Team

*Last Updated: October 21, 2025 - Version 3.0.0 MITM Release*

</div>

---

## 📧 **Contact & Support**

**Project Maintainer:**
- **Email**: [kohrasheed@gmail.com](mailto:kohrasheed@gmail.com)
- **Discord**: Selmorion#5455

For technical support, feature requests, or security inquiries, please reach out via email or Discord.