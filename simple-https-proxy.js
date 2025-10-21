#!/usr/bin/env node
/**
 * Simple HTTPS MITM Proxy for Koh-Popo
 * Node.js implementation that actually works
 */

const http = require('http');
const https = require('https');
const net = require('net');
const url = require('url');
const fs = require('fs');
const crypto = require('crypto');

class SimpleHTTPSProxy {
    constructor() {
        this.port = 8080;
        this.apiUrl = 'http://localhost:8000';
        this.captures = [];
        
        console.log('🛡️ Simple HTTPS MITM Proxy starting...');
        this.checkAPI();
    }
    
    async checkAPI() {
        try {
            const response = await fetch(`${this.apiUrl}/health`);
            if (response.ok) {
                console.log('✅ Koh-Popo API server is running');
                this.startProxy();
            } else {
                throw new Error(`API returned status ${response.status}`);
            }
        } catch (error) {
            console.log('❌ Koh-Popo API server not accessible');
            console.log('   Please start it first with: .\\kohStart.ps1 -NoAgent');
            process.exit(1);
        }
    }
    
    startProxy() {
        // Create the proxy server
        const server = http.createServer((req, res) => {
            this.handleHTTPRequest(req, res);
        });
        
        // Handle CONNECT method for HTTPS
        server.on('connect', (req, clientSocket, head) => {
            this.handleHTTPSConnect(req, clientSocket, head);
        });
        
        server.listen(this.port, () => {
            console.log(`✅ MITM Proxy listening on port ${this.port}`);
            console.log('');
            console.log('🔧 BROWSER CONFIGURATION:');
            console.log(`   HTTP Proxy:  127.0.0.1:${this.port}`);
            console.log(`   HTTPS Proxy: 127.0.0.1:${this.port}`);
            console.log('   ✅ Use proxy for all protocols');
            console.log('');
            console.log('🌐 Dashboard: http://localhost:3000/dashboard-dark.html');
            console.log('');
            console.log('⚠️  Note: This is basic HTTP interception + HTTPS tunneling');
            console.log('   For full HTTPS content analysis, use professional tools like:');
            console.log('   - Burp Suite Community Edition');
            console.log('   - OWASP ZAP');
            console.log('   - Fiddler Everywhere');
            console.log('');
            console.log('Press Ctrl+C to stop...');
        });
        
        // Graceful shutdown
        process.on('SIGINT', () => {
            console.log('\\n🛑 Stopping proxy...');
            server.close(() => {
                console.log('✅ Proxy stopped');
                process.exit(0);
            });
        });
    }
    
    async handleHTTPRequest(clientReq, clientRes) {
        const requestUrl = clientReq.url;
        console.log(`📨 HTTP: ${clientReq.method} ${requestUrl}`);
        
        try {
            const parsedUrl = new URL(requestUrl);
            const options = {
                hostname: parsedUrl.hostname,
                port: parsedUrl.port || (parsedUrl.protocol === 'https:' ? 443 : 80),
                path: parsedUrl.pathname + parsedUrl.search,
                method: clientReq.method,
                headers: clientReq.headers
            };
            
            // Collect request body
            let requestBody = '';
            clientReq.on('data', chunk => {
                requestBody += chunk.toString();
            });
            
            clientReq.on('end', async () => {
                const protocol = parsedUrl.protocol === 'https:' ? https : http;
                
                const proxyReq = protocol.request(options, (proxyRes) => {
                    let responseBody = '';
                    
                    // Forward status code and headers
                    clientRes.writeHead(proxyRes.statusCode, proxyRes.headers);
                    
                    proxyRes.on('data', chunk => {
                        responseBody += chunk.toString();
                        clientRes.write(chunk);
                    });
                    
                    proxyRes.on('end', () => {
                        clientRes.end();
                        
                        // Send capture to Koh-Popo API
                        this.sendCapture({
                            id: this.generateId(),
                            method: clientReq.method,
                            url: requestUrl,
                            headers: clientReq.headers,
                            body: requestBody,
                            response_status: proxyRes.statusCode,
                            response_headers: proxyRes.headers,
                            response_body: responseBody,
                            timestamp: new Date().toISOString(),
                            source: 'nodejs-mitm-http',
                            intercepted: true
                        });
                    });
                });
                
                proxyReq.on('error', (err) => {
                    console.log(`❌ HTTP request error: ${err.message}`);
                    clientRes.writeHead(500);
                    clientRes.end('Proxy Error');
                });
                
                if (requestBody) {
                    proxyReq.write(requestBody);
                }
                proxyReq.end();
            });
            
        } catch (error) {
            console.log(`❌ HTTP handling error: ${error.message}`);
            clientRes.writeHead(500);
            clientRes.end('Invalid Request');
        }
    }
    
    handleHTTPSConnect(req, clientSocket, head) {
        const [hostname, port] = req.url.split(':');
        console.log(`🔒 HTTPS CONNECT: ${hostname}:${port || 443}`);
        
        // Create tunnel to target server
        const serverSocket = net.connect(port || 443, hostname, () => {
            // Send success response to client
            clientSocket.write('HTTP/1.1 200 Connection Established\\r\\n\\r\\n');
            
            // Pipe data between client and server
            serverSocket.write(head);
            serverSocket.pipe(clientSocket, { end: false });
            clientSocket.pipe(serverSocket, { end: false });
            
            console.log(`✅ HTTPS tunnel established: ${hostname}:${port || 443}`);
        });
        
        serverSocket.on('error', (err) => {
            console.log(`❌ HTTPS tunnel error: ${err.message}`);
            clientSocket.end('HTTP/1.1 500 Connection Failed\\r\\n\\r\\n');
        });
        
        clientSocket.on('error', (err) => {
            console.log(`❌ Client socket error: ${err.message}`);
            serverSocket.destroy();
        });
        
        // Log HTTPS connection metadata (we can't see content due to encryption)
        this.sendCapture({
            id: this.generateId(),
            method: 'CONNECT',
            url: `https://${hostname}:${port || 443}`,
            headers: req.headers,
            body: '',
            response_status: 200,
            response_headers: { 'connection': 'tunnel-established' },
            response_body: 'HTTPS tunnel - content encrypted',
            timestamp: new Date().toISOString(),
            source: 'nodejs-mitm-https-tunnel',
            intercepted: false  // Just tunneled, not intercepted
        });
    }
    
    generateId() {
        return crypto.randomBytes(16).toString('hex');
    }
    
    async sendCapture(capture) {
        try {
            const response = await fetch(`${this.apiUrl}/captures`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(capture)
            });
            
            if (response.ok) {
                console.log(`✅ Captured: ${capture.method} ${capture.url}`);
            } else {
                console.log(`⚠️ API error ${response.status}: ${capture.url}`);
            }
        } catch (error) {
            console.log(`🔌 API connection failed: ${error.message}`);
            // Store locally as backup
            this.captures.push(capture);
        }
    }
}

// Start the proxy
new SimpleHTTPSProxy();