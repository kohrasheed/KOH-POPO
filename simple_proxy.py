#!/usr/bin/env python3
"""
Simple HTTP(S) proxy server for Koh-Popo
Alternative to mitmproxy when it's not working properly
"""

import socket
import threading
import ssl
import json
import os
import time
from datetime import datetime
from urllib.parse import urlparse

class SimpleProxy:
    def __init__(self, host='localhost', port=9696):
        self.host = host
        self.port = port
        self.capture_dir = "captures"
        
        # Create captures directory if it doesn't exist
        os.makedirs(self.capture_dir, exist_ok=True)
        
    def start(self):
        """Start the proxy server"""
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server.bind((self.host, self.port))
            server.listen(5)
            print(f"🚀 Simple Proxy Server started on {self.host}:{self.port}")
            print(f"📁 Captures will be saved to: {os.path.abspath(self.capture_dir)}")
            print("🔗 Configure your browser to use this proxy for HTTP/HTTPS traffic")
            print("⛔ To stop: Press Ctrl+C")
            
            while True:
                client, addr = server.accept()
                thread = threading.Thread(target=self.handle_client, args=(client, addr))
                thread.daemon = True
                thread.start()
                
        except KeyboardInterrupt:
            print("\n🛑 Proxy server stopped")
        except Exception as e:
            print(f"❌ Error starting proxy: {e}")
        finally:
            server.close()
    
    def handle_client(self, client, addr):
        """Handle client connection"""
        try:
            # Receive the initial request
            request = client.recv(4096).decode('utf-8')
            
            if not request:
                client.close()
                return
            
            # Parse the request
            lines = request.split('\n')
            if not lines:
                client.close()
                return
                
            first_line = lines[0]
            method, url, protocol = first_line.split()
            
            # Handle CONNECT method (HTTPS)
            if method == 'CONNECT':
                self.handle_https_connect(client, url)
            else:
                self.handle_http_request(client, request, method, url)
                
        except Exception as e:
            print(f"⚠️  Error handling client {addr}: {e}")
        finally:
            try:
                client.close()
            except:
                pass
    
    def handle_https_connect(self, client, url):
        """Handle HTTPS CONNECT requests"""
        try:
            host, port = url.split(':')
            port = int(port)
            
            # Connect to the target server
            target = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target.connect((host, port))
            
            # Send OK response to client
            client.send(b"HTTP/1.1 200 Connection established\r\n\r\n")
            
            # Relay data between client and server
            def relay(source, destination, direction):
                try:
                    while True:
                        data = source.recv(4096)
                        if not data:
                            break
                        destination.send(data)
                        
                        # Log HTTPS traffic (encrypted, so just log metadata)
                        if direction == "client->server":
                            self.log_https_traffic(host, port, len(data))
                            
                except:
                    pass
            
            # Start relay threads
            thread1 = threading.Thread(target=relay, args=(client, target, "client->server"))
            thread2 = threading.Thread(target=relay, args=(target, client, "server->client"))
            
            thread1.daemon = True
            thread2.daemon = True
            
            thread1.start()
            thread2.start()
            
            thread1.join()
            thread2.join()
            
        except Exception as e:
            print(f"❌ HTTPS Connect error: {e}")
        finally:
            try:
                target.close()
            except:
                pass
    
    def handle_http_request(self, client, request, method, url):
        """Handle regular HTTP requests"""
        try:
            # Parse URL
            if url.startswith('http://'):
                parsed = urlparse(url)
                host = parsed.hostname
                port = parsed.port or 80
                path = parsed.path or '/'
                if parsed.query:
                    path += '?' + parsed.query
            else:
                # Relative URL, extract host from headers
                host = None
                port = 80
                path = url
                for line in request.split('\n'):
                    if line.lower().startswith('host:'):
                        host = line.split(':', 1)[1].strip()
                        if ':' in host:
                            host, port = host.split(':')
                            port = int(port)
                        break
            
            if not host:
                client.send(b"HTTP/1.1 400 Bad Request\r\n\r\n")
                return
            
            # Connect to target server
            target = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target.connect((host, port))
            
            # Forward the request
            target.send(request.encode('utf-8'))
            
            # Get response
            response = b""
            while True:
                data = target.recv(4096)
                if not data:
                    break
                response += data
                if b"\r\n\r\n" in response and (b"content-length:" not in response.lower() or len(response.split(b"\r\n\r\n", 1)) > 1):
                    # Simple check for complete response
                    break
            
            # Send response to client
            client.send(response)
            
            # Log the traffic
            self.log_http_traffic(method, f"http://{host}:{port}{path}", request, response.decode('utf-8', errors='ignore'))
            
        except Exception as e:
            print(f"❌ HTTP request error: {e}")
        finally:
            try:
                target.close()
            except:
                pass
    
    def log_http_traffic(self, method, url, request, response):
        """Log HTTP traffic to capture file"""
        try:
            timestamp = int(time.time() * 1000)
            parsed_url = urlparse(url)
            
            # Create capture data
            capture_data = {
                "id": f"simple_proxy_{timestamp}",
                "timestamp": datetime.now().isoformat(),
                "method": method,
                "url": url,
                "domain": parsed_url.hostname,
                "path": parsed_url.path,
                "request_headers": self.parse_headers(request),
                "request_body": self.extract_body(request),
                "response_headers": self.parse_headers(response),
                "response_body": self.extract_body(response),
                "proxy_type": "simple_python"
            }
            
            # Save to file
            filename = f"simple_proxy_capture_{timestamp}.koh"
            filepath = os.path.join(self.capture_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(capture_data, f, indent=2)
            
            print(f"📝 Captured: {method} {parsed_url.hostname}{parsed_url.path}")
            
        except Exception as e:
            print(f"⚠️  Error logging traffic: {e}")
    
    def log_https_traffic(self, host, port, data_size):
        """Log HTTPS traffic metadata"""
        try:
            timestamp = int(time.time() * 1000)
            
            capture_data = {
                "id": f"simple_proxy_https_{timestamp}",
                "timestamp": datetime.now().isoformat(),
                "method": "CONNECT",
                "url": f"https://{host}:{port}",
                "domain": host,
                "path": "/",
                "request_headers": {"Host": f"{host}:{port}"},
                "request_body": f"[HTTPS Encrypted - {data_size} bytes]",
                "response_headers": {},
                "response_body": "[HTTPS Encrypted Response]",
                "proxy_type": "simple_python"
            }
            
            filename = f"simple_proxy_https_{timestamp}.koh"
            filepath = os.path.join(self.capture_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(capture_data, f, indent=2)
                
        except Exception as e:
            print(f"⚠️  Error logging HTTPS traffic: {e}")
    
    def parse_headers(self, http_data):
        """Parse HTTP headers from request/response"""
        headers = {}
        try:
            lines = http_data.split('\n')
            for line in lines[1:]:  # Skip first line
                if ':' in line and line.strip():
                    key, value = line.split(':', 1)
                    headers[key.strip()] = value.strip()
        except:
            pass
        return headers
    
    def extract_body(self, http_data):
        """Extract body from HTTP request/response"""
        try:
            if '\r\n\r\n' in http_data:
                return http_data.split('\r\n\r\n', 1)[1]
            elif '\n\n' in http_data:
                return http_data.split('\n\n', 1)[1]
        except:
            pass
        return ""

if __name__ == "__main__":
    proxy = SimpleProxy()
    proxy.start()