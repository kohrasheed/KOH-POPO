# 🔐 HTTPS Interception Guide for Koh-Popo

## ✅ Your System is Ready!

Your Koh-Popo IAST proxy is now configured to capture **ALL HTTPS traffic** on port **6969**.

### **🚀 Quick HTTPS Setup (2 minutes)**

#### **Option 1: Accept Certificate Warnings (Easiest)**

1. **Configure Firefox Proxy:**
   - Settings → Network Settings → Manual proxy
   - HTTP Proxy: `127.0.0.1:6969`
   - HTTPS Proxy: `127.0.0.1:6969`
   - ✅ Use this proxy server for all protocols

2. **Test HTTPS Interception:**
   ```
   Visit: https://httpbin.org/ip
   ```
   - Firefox shows "Warning: Potential Security Risk Ahead"
   - Click **"Advanced"** → **"Accept Risk and Continue"**
   - ✅ Site loads and traffic is captured!

3. **Check Captured Traffic:**
   - Dashboard: http://localhost:3000/dashboard-dark.html
   - Or check: `agent\captures\` folder

#### **Option 2: Generate Proper Certificates (No Warnings)**

1. **Install OpenSSL** (if not installed):
   ```powershell
   # Via Chocolatey
   choco install openssl
   
   # Or download from: https://slproweb.com/products/Win32OpenSSL.html
   ```

2. **Generate Certificates:**
   ```powershell
   .\generate-certs-simple.ps1
   ```

3. **Install CA Certificate in Firefox:**
   - Settings → Search "certificates" 
   - View Certificates → Authorities → Import
   - Select: `certs\ca-cert.pem`
   - ✅ Check "Trust this CA to identify websites"

---

## 🧪 **Test HTTPS Interception**

### **Test Sites:**
- `https://httpbin.org/ip` - Shows your IP
- `https://httpbin.org/headers` - Shows headers  
- `https://api.github.com/user` - API test
- `https://www.google.com` - Real website

### **Verify Capture:**
```powershell
# Check captured files
Get-ChildItem agent\captures -Filter "*.koh" | Sort-Object LastWriteTime -Descending

# Check system status
.\kohStatus.ps1
```

---

## 🔍 **Current Configuration**

Your agent is configured with:
- **Port**: 6969 (HTTPS proxy)
- **Domain Patterns**: `*` (captures ALL domains)
- **Debug Mode**: Enabled (see detailed logs)
- **SSL**: Enabled for interception

### **Debug Logs:**
Watch the agent console for debug output showing HTTPS interception:
```
CONNECT tunnel to: example.com:443
Captured: GET https://example.com/ -> 200
```

---

## 🛠️ **Troubleshooting**

### **No Traffic Captured?**
1. Verify proxy settings in Firefox
2. Check agent is running: `.\kohStatus.ps1`
3. Visit HTTP first: `http://httpbin.org/ip`

### **Certificate Errors Persist?**
1. Clear Firefox cache: Settings → Privacy & Security → Clear Data
2. Try private/incognito browsing
3. Check CA certificate is properly installed

### **Agent Not Starting?**
```powershell
# Rebuild agent
cd agent
go build -o koh-agent.exe .
cd ..
.\kohStart.ps1
```

---

## 🎯 **You're Ready!**

**Your HTTPS interception is now active on port 6969!** 

Just configure Firefox proxy and start browsing HTTPS sites. Every HTTPS request will be captured and stored for security analysis.

**Happy HTTPS Security Testing!** 🛡️