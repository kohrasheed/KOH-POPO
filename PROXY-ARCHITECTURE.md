# 🛡️ Koh-Popo IAST Proxy Architecture Explained

## 📊 System Architecture Diagram

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│                 │    │                  │    │                 │
│   🌐 Browser    │    │  🛡️ IAST Agent   │    │ 🌍 Target Site  │
│   (Chrome/Edge) │    │  (Port 8080)     │    │ (httpbin.org)   │
│                 │    │                  │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                        │                        │
         │ 1. HTTP Request        │ 2. Proxy Forward      │
         │ via System Proxy       │                        │
         │ ──────────────────────▶│ ──────────────────────▶│
         │                        │                        │
         │ 4. HTTP Response       │ 3. HTTP Response      │
         │ ◀──────────────────────│ ◀──────────────────────│
         │                        │                        │
                                  │
                                  │ 5. Store & Upload
                                  ▼
                        ┌──────────────────┐
                        │  📊 FastAPI      │
                        │  Server          │
                        │  (Port 8000)     │
                        └──────────────────┘
                                  │
                                  │ 6. API Data
                                  ▼
                        ┌──────────────────┐
                        │  🎨 Dashboard    │
                        │  (Port 3000)     │
                        └──────────────────┘
```

## 🔄 Traffic Flow Breakdown

### Step 1: Browser Request Setup
```
Browser Settings:
├── System Proxy: ENABLED
├── Proxy Server: 127.0.0.1:8080
└── Bypass List: localhost, *.microsoft.com, etc.
```

### Step 2: Request Interception
```go
// In main.go - proxyHandler function
func proxyHandler(w http.ResponseWriter, r *http.Request) {
    // 🔍 Intercept ALL HTTP requests
    
    if r.Method == "CONNECT" {
        // 🔒 Handle HTTPS tunneling
        connectHandler(w, r)
        return
    }
    
    // 📝 Create capture record
    capture := HTTPCapture{
        ID:         "cap_" + timestamp,
        Method:     r.Method,           // GET, POST, etc.
        URL:        r.URL.String(),     // Full URL
        Headers:    extractHeaders(r),  // All headers
        Body:       readBody(r),        // Request body
        Timestamp:  time.Now(),
        RemoteAddr: r.RemoteAddr,
    }
}
```

### Step 3: Request Forwarding
```go
// Build target URL for proxy requests
var targetURL string
if r.URL.IsAbs() {
    // ✅ Browser sends: http://httpbin.org/get
    targetURL = r.URL.String()
} else {
    // ❌ Relative URL, build absolute
    targetURL = "http://" + r.Host + r.RequestURI
}

// 🚀 Forward to real destination
client := &http.Client{...}
resp, err := client.Do(newRequest)
```

### Step 4: Response Capture
```go
// 📥 Capture response details
capture.ResponseStatus = resp.StatusCode    // 200, 404, etc.
capture.ResponseHeaders = extractHeaders(resp)
capture.ResponseBody = readResponseBody(resp)
capture.Duration = time.Since(startTime).Seconds()

// 💾 Store in memory buffer
captures = append(captures, capture)
```

### Step 5: Data Upload
```go
// ⏰ Every 30 seconds (configurable)
func uploadCaptures() {
    for _, capture := range captures {
        // 💾 Save to file
        filename := "capture_" + capture.ID + ".koh"
        saveToFile(capture, filename)
        
        // 📤 Upload to FastAPI server
        uploadURL := "http://localhost:8000/captures"
        http.Post(uploadURL, "application/json", captureData)
    }
}
```

## 🏗️ Component Details

### 🛡️ IAST Agent (Port 8080)
```yaml
# config.yaml
port: 8080                    # Proxy port
server_url: http://localhost:8000  # FastAPI endpoint
capture_dir: ./captures       # Local storage
debug: true                   # Verbose logging
redacted_headers:            # Security
  - authorization
  - cookie
domain_patterns: ["*"]       # Capture all domains
```

**Functions:**
- ✅ HTTP Proxy Server
- ✅ Traffic Interception
- ✅ Request/Response Capture
- ⚠️ HTTPS Tunneling (CONNECT)
- ✅ Data Persistence
- ✅ Automatic Upload

### 📊 FastAPI Server (Port 8000)
**Endpoints:**
```python
POST /captures              # Receive capture data
GET  /captures              # List all captures  
GET  /api/v1/scans          # Security scan results
GET  /api/v1/findings       # Security findings
GET  /health                # Server status
```

**Database Storage:**
```sql
CREATE TABLE captures (
    id INTEGER PRIMARY KEY,
    filename TEXT,
    file_size INTEGER,
    uploaded_at TIMESTAMP
);
```

### 🎨 Dashboard (Port 3000)
**Features:**
- Real-time capture display
- Traffic analysis
- Security scan results
- System health monitoring

## 🔒 HTTP vs HTTPS Handling

### ✅ HTTP Traffic (Working)
```
Browser → IAST Agent → Target Server
   │           │            │
   │  Direct   │  Direct    │
   │  Proxy    │  Forward   │
   │           │            │
   └───── Full Capture ─────┘
```

### ⚠️ HTTPS Traffic (Partial)
```
Browser ──CONNECT──▶ IAST Agent ──TCP Tunnel──▶ Target Server
   │                      │                          │
   │                      │                          │
   └──── Encrypted Tunnel (Limited Capture) ────────┘
```

**HTTPS Challenge:**
- CONNECT request establishes TCP tunnel
- Encrypted data flows through tunnel
- IAST agent sees connection metadata only
- Cannot inspect encrypted content without SSL termination

## 🎯 Current Capabilities

### ✅ What Works Now:
1. **HTTP Traffic Capture**: Complete request/response logging
2. **System Proxy Integration**: Automatic traffic routing
3. **Real-time Monitoring**: Dashboard display
4. **Security Analysis**: Scan integration
5. **Data Persistence**: Local and server storage

### ⚠️ Limitations:
1. **HTTPS Content**: Encrypted payload not captured
2. **SSL Termination**: Would require certificate management
3. **WebSocket**: Not currently supported
4. **Binary Content**: Limited to text analysis

## 🚀 Usage Scenarios

### 🔧 Development Testing
```bash
# Start system
.\kohStart.ps1 -EnableProxy

# Test API endpoints
curl http://api.example.com/users
# ✅ Captured: Method, URL, headers, response

# View captures
http://localhost:3000
```

### 🛡️ Security Analysis
```bash
# Enable comprehensive capture
.\Set-SystemProxy.ps1 -Action Enable

# Browse target application
# ✅ All HTTP traffic captured automatically

# Analyze findings
http://localhost:8000/api/v1/findings
```

This architecture provides comprehensive HTTP traffic analysis while maintaining system performance and security! 🎉