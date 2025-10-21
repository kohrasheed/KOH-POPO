# 🛡️ Koh-Popo IAST Agent - Enhanced Production Version

The **Interactive Application Security Testing (IAST) Agent** is the core component that captures HTTP traffic and generates detailed security analysis data for the Koh-Popo framework.

## 🚀 **What's New in This Version**

### ✨ **Enhanced Features**
- **🔄 Auto-Upload**: Automatically uploads .koh files to the server
- **🎯 Smart Signal Handling**: Graceful shutdown with CTRL+C
- **⚡ Background Workers**: Concurrent file processing and cleanup  
- **🔒 Enhanced Security**: Better redaction and privacy controls
- **📊 Production Logging**: JSON structured logging with file output
- **🔧 Flexible Configuration**: Comprehensive YAML configuration
- **💪 Error Resilience**: Retry logic and robust error handling

### 🆕 **New Capabilities**
- **Real-time Upload**: Files automatically uploaded to server as captured
- **Upload Queue Management**: Buffered processing prevents data loss
- **File Lifecycle Tracking**: Knows which files have been uploaded
- **Configuration Hot-reload**: Changes take effect on restart
- **Enhanced Proxy**: Better domain filtering and traffic management

## 📁 **File Structure**

```
agent/
├── main.go                 # Enhanced IAST agent with production features
├── enhanced_features.go    # Auto-upload and worker management
├── config.yaml            # Complete configuration template
├── go.mod                 # Go dependencies with latest versions
├── go.sum                 # Dependency checksums (auto-generated)
└── captures/              # Output directory for .koh files
    ├── *.koh              # Capture files
    └── *.uploaded         # Upload tracking markers
```

## ⚙️ **Installation & Setup**

### **Prerequisites**
- Go 1.21+ ([Download](https://golang.org/dl/))
- Git (for dependency management)  
- PowerShell 5.1+ (Windows)

### **Quick Start**
```powershell
# 1. Install Go (if not already installed)
# See GO-SETUP.md for detailed instructions

# 2. Navigate to agent directory
cd "C:\Users\kohra\My project\koh-popo\agent"

# 3. Initialize Go module and download dependencies
go mod init koh-agent
go mod tidy

# 4. Build the agent
go build -o koh-agent.exe main.go

# 5. Run with configuration
.\koh-agent.exe --config config.yaml
```

### **Using Enhanced PowerShell Scripts**
```powershell
# Start entire system including IAST agent
.\kohStart-enhanced.ps1

# Start only the IAST agent
.\kohStart-enhanced.ps1 -AgentOnly

# Check system status including agent
.\kohStatus-enhanced.ps1

# Detailed status with performance metrics
.\kohStatus-enhanced.ps1 -Detailed
```

## 🔧 **Configuration**

The enhanced agent uses a comprehensive YAML configuration:

```yaml
# Enhanced configuration example
agent:
  domain_patterns:
    - "*.mycompany.com"
    - "api.production.internal"
  retention_days: 30
  redact:
    headers:
      - "authorization"
      - "cookie" 
      - "x-api-key"
    body_patterns:
      - "password"
      - "secret"
      - "ssn"

proxy:
  port: 8080
  host: "0.0.0.0"

capture:
  output_dir: "./captures"
  file_prefix: "prod-capture"
  max_file_size: "50MB"
  rotation_interval: "30m"

server:
  url: "https://koh-server.mycompany.com"
  auto_upload: true
  upload_interval: "2m"
  api_key: "your-api-key-here"
  max_retries: 5
  timeout_seconds: 60

logging:
  level: "info"
  format: "json"
  file: "/var/log/koh-agent.log"
```

## 🔄 **Auto-Upload Workflow**

```mermaid
graph TD
    A[HTTP Request] --> B[Proxy Captures Traffic]
    B --> C[Generate .koh File]
    C --> D[Queue for Upload]
    D --> E[Upload Worker]
    E --> F[POST to Server API]
    F --> G[Mark as Uploaded]
    G --> H[Cleanup Worker]
```

### **Upload Features**
- **⚡ Immediate Queuing**: Files queued for upload as soon as created
- **🔄 Retry Logic**: Configurable retry attempts with backoff
- **📊 Progress Tracking**: Upload markers prevent duplicate uploads
- **🛡️ Error Handling**: Failed uploads retry automatically
- **🧹 Cleanup Integration**: Uploaded files managed by retention policy

## 🚀 **Production Deployment**

### **As Windows Service**
```powershell
# Create Windows service
sc create KohPopoAgent binPath= "C:\path\to\koh-agent.exe --config C:\path\to\config.yaml"
sc start KohPopoAgent

# Configure service startup
sc config KohPopoAgent start= auto
```

### **Docker Deployment**
```dockerfile
FROM golang:1.21-alpine AS builder
WORKDIR /app
COPY . .
RUN go mod tidy && go build -o koh-agent main.go

FROM alpine:latest
RUN apk --no-cache add ca-certificates
WORKDIR /root/
COPY --from=builder /app/koh-agent .
COPY config.yaml .
CMD ["./koh-agent", "--config", "config.yaml"]
```

### **Kubernetes Deployment**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: koh-agent
spec:
  replicas: 3
  selector:
    matchLabels:
      app: koh-agent
  template:
    metadata:
      labels:
        app: koh-agent
    spec:
      containers:
      - name: koh-agent
        image: koh-agent:latest
        ports:
        - containerPort: 8080
        env:
        - name: SERVER_URL
          value: "http://koh-server:8000"
        volumeMounts:
        - name: config
          mountPath: /config
        - name: captures
          mountPath: /captures
      volumes:
      - name: config
        configMap:
          name: koh-agent-config
      - name: captures
        persistentVolumeClaim:
          claimName: koh-captures
```

## 📊 **Monitoring & Observability**

### **Structured Logging**
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "info",
  "message": "Captured request",
  "method": "POST",
  "path": "/api/users",
  "domain": "api.example.com",
  "capture_id": "550e8400-e29b-41d4-a716-446655440000",
  "file": "capture_api_example_com_POST_users_20240115_103000.koh"
}
```

### **Performance Metrics**
- **📈 Capture Rate**: Requests processed per second
- **📤 Upload Success Rate**: Percentage of successful uploads
- **⏱️ Response Times**: Proxy latency measurements
- **💾 Storage Usage**: Capture file storage consumption
- **🔄 Queue Depth**: Upload queue backlog

### **Health Checks**
```bash
# Test proxy connectivity
curl --proxy 127.0.0.1:8080 http://httpbin.org/ip

# Check capture generation  
ls -la ./captures/*.koh

# Verify server connectivity
curl http://localhost:8000/health
```

## 🛠️ **Troubleshooting**

### **Common Issues**

**Go Build Errors:**
```powershell
# Update Go dependencies
go mod tidy
go clean -modcache
go mod download
```

**Proxy Connection Issues:**
```powershell
# Check port availability
netstat -an | findstr :8080

# Test proxy manually
curl --proxy 127.0.0.1:8080 http://example.com
```

**Upload Failures:**
```powershell
# Check server connectivity
curl http://localhost:8000/health

# Verify API key
curl -H "Authorization: Bearer YOUR_KEY" http://localhost:8000/api/captures/
```

**Performance Issues:**
```yaml
# Optimize configuration
capture:
  max_file_size: "10MB"    # Smaller files
  rotation_interval: "5m"  # More frequent rotation

server:
  upload_interval: "30s"   # Faster uploads
  timeout_seconds: 10      # Shorter timeouts
```

## 🔒 **Security Considerations**

### **Data Protection**
- **🔐 Automatic Redaction**: Sensitive headers and body content
- **🛡️ TLS Handling**: Proper certificate management  
- **🔑 API Authentication**: Secure server communication
- **📝 Audit Logging**: Complete activity tracking

### **Privacy Controls**
```yaml
redact:
  headers:
    - "authorization"
    - "cookie"
    - "x-api-key"
    - "x-auth-token"
  body_patterns:
    - "password"
    - "credit.?card"
    - "ssn"
    - "[0-9]{16}"  # Credit card numbers
```

## 🎯 **Integration Examples**

### **Browser Configuration**
```javascript
// Chrome proxy settings
{
  "mode": "fixed_servers",
  "rules": {
    "singleProxy": {
      "scheme": "http",
      "host": "127.0.0.1",
      "port": 8080
    }
  }
}
```

### **Application Testing**
```python
# Python requests with proxy
import requests

proxies = {
    'http': 'http://127.0.0.1:8080',
    'https': 'http://127.0.0.1:8080'
}

response = requests.get('https://api.example.com/data', proxies=proxies)
```

### **CI/CD Integration**
```yaml
# GitHub Actions example
- name: Start IAST Agent
  run: |
    .\koh-agent.exe --config ci-config.yaml &
    sleep 5

- name: Run Security Tests
  run: |
    export HTTP_PROXY=http://127.0.0.1:8080
    export HTTPS_PROXY=http://127.0.0.1:8080
    pytest tests/security/

- name: Upload Results
  run: |
    curl -F "file=@./captures/results.koh" \
         http://koh-server:8000/api/captures/upload
```

## 🎉 **Success Metrics**

After deployment, you should see:
- **✅ Active proxy server** on port 8080
- **✅ .koh files being generated** in captures directory  
- **✅ Automatic uploads** to the server
- **✅ Real-time traffic capture** from target applications
- **✅ Structured logging** with JSON format
- **✅ Graceful shutdown** with CTRL+C

The enhanced IAST agent transforms Koh-Popo into a true **production-ready IAST platform** with enterprise-grade capabilities! 🚀