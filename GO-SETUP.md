# Go Installation and IAST Agent Setup Guide

## 🚀 Installing Go for Koh-Popo IAST Agent

### **Step 1: Download and Install Go**

1. **Download Go from official website:**
   - Visit: https://golang.org/dl/
   - Download Go 1.21+ for Windows (AMD64)
   - File: `go1.21.x.windows-amd64.msi`

2. **Install Go:**
   - Run the downloaded MSI installer
   - Accept default installation path: `C:\Program Files\Go`
   - The installer will automatically set up PATH

3. **Verify Installation:**
   ```powershell
   go version
   # Should output: go version go1.21.x windows/amd64
   ```

### **Step 2: Set Up Go Environment**

1. **Create Go workspace:**
   ```powershell
   mkdir C:\Go-Workspace
   $env:GOPATH = "C:\Go-Workspace"
   [Environment]::SetEnvironmentVariable("GOPATH", "C:\Go-Workspace", "User")
   ```

2. **Verify environment:**
   ```powershell
   go env GOPATH
   go env GOROOT
   ```

### **Step 3: Build and Run IAST Agent**

1. **Navigate to agent directory:**
   ```powershell
   cd "C:\Users\kohra\My project\koh-popo\agent"
   ```

2. **Initialize Go module:**
   ```powershell
   go mod init koh-agent
   go mod tidy
   ```

3. **Build the agent:**
   ```powershell
   go build -o koh-agent.exe main.go
   ```

4. **Run the agent:**
   ```powershell
   .\koh-agent.exe --config config.yaml
   ```

### **Step 4: Configure the Agent**

1. **Edit `config.yaml`:**
   ```yaml
   agent:
     domain_patterns:
       - "example.com"
       - "*.test.local"
       - "localhost:*"
     retention_days: 7
     redact:
       headers:
         - "authorization"
         - "cookie"
         - "x-api-key"
       body_patterns:
         - "password"
         - "token"
         - "secret"
   
   proxy:
     port: 8080
     host: "0.0.0.0"
   
   capture:
     output_dir: "./captures"
     file_prefix: "capture"
     max_file_size: "100MB"
     rotation_interval: "1h"
   
   server:
     url: "http://localhost:8000"
     auto_upload: true
     upload_interval: "5m"
     api_key: ""
   
   logging:
     level: "info"
     format: "json"
   ```

### **Step 5: Integration with Koh-Popo Server**

1. **Configure browser proxy:**
   - Set HTTP proxy to `127.0.0.1:8080`
   - Or use system proxy settings

2. **Test traffic capture:**
   - Visit websites in configured domains
   - Check `./captures` directory for .koh files
   - Verify auto-upload to server (if enabled)

### **Step 6: Production Deployment**

1. **Create Windows service (optional):**
   ```powershell
   sc create KohPopoAgent binPath= "C:\path\to\koh-agent.exe --config C:\path\to\config.yaml"
   sc start KohPopoAgent
   ```

2. **Run as background process:**
   ```powershell
   Start-Process -FilePath ".\koh-agent.exe" -ArgumentList "--config", "config.yaml" -WindowStyle Hidden
   ```

## 🔧 **Troubleshooting**

### **Common Issues:**

1. **Go not found:**
   - Restart terminal after installation
   - Check PATH: `$env:PATH -split ';' | Select-String Go`

2. **Build errors:**
   - Run `go mod tidy` to download dependencies
   - Check Go version: `go version` (need 1.21+)

3. **Permission errors:**
   - Run PowerShell as Administrator
   - Check file permissions in project directory

4. **Proxy not working:**
   - Check if port 8080 is available: `netstat -an | findstr :8080`
   - Verify firewall settings
   - Test with curl: `curl --proxy 127.0.0.1:8080 http://example.com`

### **Dependencies Used:**

The Go agent uses these libraries (automatically downloaded):
- `github.com/elazarl/goproxy` - HTTP proxy functionality  
- `github.com/google/uuid` - UUID generation
- `github.com/sirupsen/logrus` - Structured logging
- `github.com/spf13/cobra` - CLI framework
- `gopkg.in/yaml.v3` - YAML configuration

## 📊 **Agent Features**

### **Traffic Capture:**
- ✅ HTTP/HTTPS proxy intercepts all traffic
- ✅ Domain filtering with pattern matching
- ✅ Request/response body capture
- ✅ Header and parameter extraction
- ✅ Automatic .koh file generation

### **Security & Privacy:**
- ✅ Sensitive data redaction (passwords, tokens)
- ✅ Configurable header filtering
- ✅ Body content redaction with patterns
- ✅ TLS certificate handling

### **Performance:**
- ✅ Concurrent request handling
- ✅ File size limits and rotation
- ✅ Memory-efficient streaming
- ✅ Configurable retention policies

### **Integration:**
- ✅ Auto-upload to Koh-Popo server
- ✅ Configurable upload intervals
- ✅ REST API integration
- ✅ Error handling and retry logic

## 🎯 **Next Steps After Installation**

1. **Test the complete workflow:**
   ```powershell
   # Start Koh-Popo server
   .\kohStart-simple.ps1
   
   # Start IAST agent
   cd agent
   .\koh-agent.exe --config config.yaml
   
   # Generate test traffic
   # Configure browser proxy to 127.0.0.1:8080
   # Visit target websites
   
   # Check results
   .\kohStatus-simple.ps1
   ```

2. **Integrate with CI/CD pipelines**
3. **Configure for production environments**
4. **Set up monitoring and alerting**

The IAST agent is the core component that makes Koh-Popo a true Interactive Application Security Testing platform!