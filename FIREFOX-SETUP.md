# Quick Firefox Setup for Koh-Popo IAST Proxy (Port 6969)

## 🦊 **Method 1: Accept Certificate Warnings (Quickest)**

### **Step 1: Configure Firefox Proxy**
1. Open Firefox
2. Go to **Settings** (☰ menu → Settings)
3. Scroll down to **Network Settings** → Click **Settings...**
4. Select **Manual proxy configuration**
5. Enter:
   - **HTTP Proxy**: `127.0.0.1` **Port**: `6969`
   - **HTTPS Proxy**: `127.0.0.1` **Port**: `6969`
   - ✅ Check **"Use this proxy server for all protocols"**
6. Click **OK**

### **Step 2: Start Koh-Popo**
```powershell
.\kohStart.ps1
```

### **Step 3: Test with Certificate Warnings**
1. Visit any HTTPS site (e.g., `https://httpbin.org/ip`)
2. Firefox will show **"Warning: Potential Security Risk Ahead"**
3. Click **Advanced** → **Accept Risk and Continue**
4. Repeat for each new domain you test

---

## 🔐 **Method 2: Generate Custom Certificates (Recommended)**

### **Step 1: Generate Certificates**
```powershell
# Run the certificate generator
.\generate-certs.ps1
```

### **Step 2: Install CA Certificate in Firefox**
1. Open Firefox → **Settings**
2. Search for **"certificates"**
3. Click **"View Certificates"**
4. Go to **"Authorities"** tab
5. Click **"Import..."**
6. Select `certs\ca-cert.pem`
7. ✅ Check **"Trust this CA to identify websites"**
8. Click **OK**

### **Step 3: Configure Proxy (same as Method 1)**
- HTTP/HTTPS Proxy: `127.0.0.1:6969`

---

## 🚀 **Method 3: Quick Test with HTTP Only**

### **Skip HTTPS Issues Entirely**
1. Configure proxy as above
2. Test with HTTP sites only:
   - `http://httpbin.org/ip`
   - `http://httpbin.org/headers` 
   - `http://example.com`

---

## ✅ **Verification Steps**

### **Check Proxy is Working**
1. Start Koh-Popo: `.\kohStart.ps1`
2. Visit: `http://httpbin.org/ip`
3. You should see your proxy IP in the response

### **Check HTTPS Interception**
1. Visit: `https://httpbin.org/ip` (accept certificate warning)
2. Check Koh-Popo dashboard: `http://localhost:3000/dashboard-dark.html`
3. Look for captured HTTPS traffic

### **Check Agent Status**
```powershell
.\kohStatus.ps1
# Should show "IAST Agent Proxy" on port 6969
```

---

## 🛠️ **Troubleshooting**

### **"Proxy server is refusing connections"**
- Check if Koh-Popo is running: `.\kohStatus.ps1`
- Restart: `.\kohKill.ps1` then `.\kohStart.ps1`

### **Certificate errors persist**
- Clear Firefox cache: Settings → Privacy & Security → Clear Data
- Try incognito/private browsing mode

### **No traffic captured**
- Check domain patterns in `agent\config.yaml`
- Add test domains or use `"*"` to capture all

---

## 🎯 **Quick Start Commands**

```powershell
# Start the system
.\kohStart.ps1

# Check status  
.\kohStatus.ps1

# View dashboard
# Open: http://localhost:3000/dashboard-dark.html

# Test proxy
# Firefox proxy: 127.0.0.1:6969
# Visit: http://httpbin.org/ip
```

**Ready to capture traffic with Firefox on port 6969!** 🎉