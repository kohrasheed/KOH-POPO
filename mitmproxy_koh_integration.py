# mitmproxy_koh_integration.py
# HTTPS Traffic Integration for Koh-Popo via mitmproxy
from mitmproxy import http
import requests
import json
import uuid
from datetime import datetime
import threading
import time

class KohPopoIntegration:
    def __init__(self):
        self.api_url = "http://localhost:8000"
        self.capture_queue = []
        self.queue_lock = threading.Lock()
        
        # Start background thread for batched uploads
        self.upload_thread = threading.Thread(target=self.batch_upload_worker, daemon=True)
        self.upload_thread.start()
        
        print("🛡️ Koh-Popo mitmproxy integration started")
        print(f"📡 API URL: {self.api_url}")
        
    def request(self, flow: http.HTTPFlow) -> None:
        """Capture HTTP requests"""
        try:
            # Extract request details
            capture = {
                "id": str(uuid.uuid4()),
                "method": flow.request.method,
                "url": flow.request.pretty_url,
                "headers": dict(flow.request.headers),
                "body": self.safe_decode(flow.request.content),
                "timestamp": datetime.now().isoformat(),
                "source": "mitmproxy-https",
                "intercepted": True,
                "remote_addr": getattr(flow.client_conn, 'address', ['unknown', 0])[0]
            }
            
            # Add to queue for batch processing
            with self.queue_lock:
                self.capture_queue.append(capture)
                
            print(f"📨 Queued: {flow.request.method} {flow.request.pretty_url}")
            
        except Exception as e:
            print(f"❌ Error capturing request: {e}")

    def response(self, flow: http.HTTPFlow) -> None:
        """Capture HTTP responses"""
        try:
            # Find the corresponding request capture and update it
            url = flow.request.pretty_url
            
            # Create response capture
            response_data = {
                "id": str(uuid.uuid4()),
                "method": flow.request.method,
                "url": url,
                "headers": dict(flow.request.headers),
                "body": self.safe_decode(flow.request.content),
                "response_status": flow.response.status_code,
                "response_headers": dict(flow.response.headers),
                "response_body": self.safe_decode(flow.response.content),
                "timestamp": datetime.now().isoformat(),
                "source": "mitmproxy-https",
                "intercepted": True,
                "remote_addr": getattr(flow.client_conn, 'address', ['unknown', 0])[0]
            }
            
            # Add to queue
            with self.queue_lock:
                self.capture_queue.append(response_data)
                
            print(f"📩 Response: {flow.response.status_code} {url}")
            
        except Exception as e:
            print(f"❌ Error capturing response: {e}")

    def safe_decode(self, content):
        """Safely decode binary content to string"""
        if not content:
            return ""
        
        try:
            return content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                return content.decode('latin-1')
            except:
                return f"<binary data: {len(content)} bytes>"

    def batch_upload_worker(self):
        """Background worker to upload captures in batches"""
        while True:
            try:
                time.sleep(2)  # Upload every 2 seconds
                
                with self.queue_lock:
                    if not self.capture_queue:
                        continue
                    
                    # Get batch of captures
                    batch = self.capture_queue[:10]  # Max 10 at a time
                    self.capture_queue = self.capture_queue[10:]
                
                # Upload batch
                for capture in batch:
                    try:
                        response = requests.post(
                            f"{self.api_url}/captures", 
                            json=capture, 
                            timeout=5
                        )
                        
                        if response.status_code == 200:
                            print(f"✅ Uploaded: {capture['method']} {capture['url']}")
                        else:
                            print(f"⚠️ Upload failed ({response.status_code}): {capture['url']}")
                            
                    except requests.exceptions.RequestException as e:
                        print(f"🔌 API connection error: {e}")
                        # Re-queue failed captures
                        with self.queue_lock:
                            self.capture_queue.insert(0, capture)
                        break
                        
            except Exception as e:
                print(f"❌ Batch upload error: {e}")
                time.sleep(5)  # Wait longer on error

# Create the addon instance
addons = [KohPopoIntegration()]