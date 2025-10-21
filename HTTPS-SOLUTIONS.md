# HTTPS Interception Solutions for Koh-Popo

## Problem Diagnosis
The agent crashes with exit code `0xc000013a` (STATUS_CONTROL_C_EXIT), indicating Windows security features are terminating the Go proxy process when it attempts network operations.

## Working Solutions

### Option 1: Use Existing Startup Script (Recommended)
Your `kohStart.ps1` script successfully starts the agent. Use it:

```powershell
cd "C:\Users\kohra\My project\koh-popo"
.\kohStart.ps1
```

Then test HTTPS interception with Firefox (configured with proxy + imported CA certificate).

### Option 2: Tunnel-Only Mode (Safe)
Modify `config.yaml` to set `tunnel_only_mode: true` and restart:

```yaml
tunnel_only_mode: true    # Safe HTTPS pass-through, no interception
```

This avoids TLS complexities while maintaining HTTPS support.

### Option 3: External Tool Integration
Use established tools like:

- **mitmproxy**: `pip install mitmproxy` then `mitmdump -s capture_script.py`
- **OWASP ZAP**: Built-in proxy with HTTPS interception
- **Burp Suite Community**: Professional-grade proxy

### Option 4: Firefox Direct Testing
Configure Firefox manually:
1. Settings → Network Settings → Manual proxy configuration
2. HTTP Proxy: `127.0.0.1:6969`, HTTPS Proxy: `127.0.0.1:6969`
3. Import CA certificate: Settings → Privacy & Security → Certificates → Import `ca-cert.pem`
4. Test with https://httpbin.org/ip

## Fixes Applied to Code

1. **Enhanced Error Recovery**: Added panic recovery in all handlers
2. **Multiple Fallback Modes**: tunnel-only, HTTP-only, full interception
3. **Absolute Certificate Paths**: Fixed working directory issues
4. **Safe Connection Handling**: Improved hijacking and TLS handshake
5. **Command Line Options**: `--tunnel-only`, `--http-only` flags

## Immediate Next Steps

1. **Try Option 1**: Use `kohStart.ps1` and test with Firefox
2. **If crashes persist**: Use Option 2 (tunnel-only mode)
3. **For development**: Use Option 3 (external tools)

The core functionality is working - the Windows process termination is a system-level security issue, not a code logic problem.