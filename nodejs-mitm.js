#!/usr/bin/env node
/**
 * Simple MITM Proxy for Koh-Popo HTTPS Interception
 * Node.js implementation that integrates with Koh-Popo API
 */

const http = require('http');
const https = require('https');
const url = require('url');
const net = require('net');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const axios = require('axios').default;

class KohPopoMITM {
    constructor() {
        this.port = 8080;
        this.apiUrl = 'http://localhost:8000';
        this.certDir = '.mitm-certs';
        this.captures = [];
        
        // Ensure certificate directory exists
        if (!fs.existsSync(this.certDir)) {
            fs.mkdirSync(this.certDir, { recursive: true });
        }
        
        console.log('🛡️ Koh-Popo MITM Proxy initializing...');
        this.checkAPI();
    }
    
    async checkAPI() {
        try {
            const response = await axios.get(`${this.apiUrl}/health`, { timeout: 5000 });
            if (response.status === 200) {
                console.log('✅ Koh-Popo API server is running');
                this.startProxy();
            } else {
                throw new Error(`API returned status ${response.status}`);
            }
        } catch (error) {
            console.log('❌ Koh-Popo API server not accessible');
            console.log('   Please start it first with: .\\kohStart.ps1');
            process.exit(1);
        }
    }
    
    startProxy() {
        // Create HTTP proxy server
        this.server = http.createServer((req, res) => {
            this.handleHttpRequest(req, res);
        });
        
        // Handle CONNECT method for HTTPS
        this.server.on('connect', (req, clientSocket, head) => {
            this.handleHttpsConnect(req, clientSocket, head);
        });
        
        this.server.listen(this.port, () => {
            console.log(`✅ MITM Proxy listening on port ${this.port}`);
            console.log('');
            console.log('🔧 BROWSER CONFIGURATION:');
            console.log('   HTTP Proxy: 127.0.0.1:8080');
            console.log('   HTTPS Proxy: 127.0.0.1:8080');
            console.log('   ✅ Use proxy for all protocols');
            console.log('');
            console.log('🌐 Dashboard: http://localhost:3000/dashboard-dark.html');
            console.log('');
            console.log('Press Ctrl+C to stop...');
        });
        
        // Graceful shutdown
        process.on('SIGINT', () => {
            console.log('\\n🛑 Stopping MITM proxy...');
            this.server.close(() => {
                console.log('✅ MITM proxy stopped');
                process.exit(0);
            });
        });
    }
    
    handleHttpRequest(clientReq, clientRes) {
        console.log(`📨 HTTP: ${clientReq.method} ${clientReq.url}`);
        
        const parsedUrl = url.parse(clientReq.url);
        const options = {
            hostname: parsedUrl.hostname,
            port: parsedUrl.port || 80,
            path: parsedUrl.path,
            method: clientReq.method,
            headers: clientReq.headers
        };
        
        let body = '';
        clientReq.on('data', chunk => {
            body += chunk.toString();
        });
        
        clientReq.on('end', () => {
            const proxyReq = http.request(options, (proxyRes) => {
                let responseBody = '';
                
                // Forward response headers
                clientRes.writeHead(proxyRes.statusCode, proxyRes.headers);
                
                proxyRes.on('data', chunk => {
                    responseBody += chunk.toString();
                    clientRes.write(chunk);
                });
                
                proxyRes.on('end', () => {
                    clientRes.end();
                    
                    // Capture the complete request/response
                    this.captureRequest({
                        id: this.generateId(),
                        method: clientReq.method,
                        url: clientReq.url,
                        headers: clientReq.headers,
                        body: body,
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
                console.log(`❌ HTTP proxy error: ${err.message}`);
                clientRes.writeHead(500);
                clientRes.end('Proxy Error');
            });
            
            if (body) {
                proxyReq.write(body);
            }
            proxyReq.end();
        });
    }
    
    handleHttpsConnect(req, clientSocket, head) {
        const { hostname, port } = this.parseHostPort(req.url);
        console.log(`🔒 HTTPS CONNECT: ${hostname}:${port}`);
        
        // For now, do simple tunneling (no interception)
        // TODO: Implement certificate generation and TLS termination
        const serverSocket = net.connect(port || 443, hostname, () => {
            clientSocket.write('HTTP/1.1 200 Connection Established\\r\\n\\r\\n');
            serverSocket.write(head);
            serverSocket.pipe(clientSocket);
            clientSocket.pipe(serverSocket);
            
            console.log(`✅ HTTPS tunnel established: ${hostname}:${port}`);
        });
        
        serverSocket.on('error', (err) => {
            console.log(`❌ HTTPS tunnel error: ${err.message}`);
            clientSocket.end();
        });
        
        clientSocket.on('error', (err) => {
            console.log(`❌ Client socket error: ${err.message}`);
            serverSocket.end();
        });
    }
    
    parseHostPort(hostString) {
        const [hostname, port] = hostString.split(':');
        return { hostname, port: parseInt(port) || 443 };
    }
    
    generateId() {
        return crypto.randomBytes(16).toString('hex');
    }
    
    async captureRequest(capture) {
        try {
            await axios.post(`${this.apiUrl}/captures`, capture, { 
                timeout: 5000,
                headers: { 'Content-Type': 'application/json' }
            });
            console.log(`✅ Captured: ${capture.method} ${capture.url}`);
        } catch (error) {
            console.log(`⚠️ Failed to send capture: ${error.message}`);
            // Store locally as backup
            this.captures.push(capture);
        }
    }
}

// Start the MITM proxy
if (require.main === module) {
    new KohPopoMITM();
}