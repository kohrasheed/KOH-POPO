@echo off
echo 🛡️ Starting mitmproxy for HTTPS MITM...
echo.

REM Check if Koh-Popo API is running
curl -s -o nul -w "%%{http_code}" http://localhost:8000/health | findstr "200" >nul
if errorlevel 1 (
    echo ❌ Koh-Popo API server not running on port 8000
    echo    Please start it first with: .\kohStart.ps1
    pause
    exit /b 1
)

echo ✅ Koh-Popo API server is running
echo.

REM Start mitmproxy
echo 🚀 Starting mitmproxy on port 9696...
echo.
echo 🔧 BROWSER CONFIGURATION:
echo    HTTP/HTTPS Proxy: 127.0.0.1:9696  
echo    Certificate: Visit http://mitm.it
echo.
echo 🌐 Dashboard: http://localhost:3000/dashboard-dark.html
echo.
echo Press Ctrl+C to stop...
echo.

python -m mitmproxy.tools.dump -s simple_mitm_addon.py --listen-port 9696 --set confdir=.mitm --set stream_large_bodies=1

echo.
echo 🛑 mitmproxy stopped
pause