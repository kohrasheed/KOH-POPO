"""
mitmproxy addon to integrate with Koh-Popo IAST framework
Saves captured HTTP/HTTPS traffic as .koh files for dashboard consumption
"""

import json
import time
import os
from mitmproxy import http
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KohPopoIntegration:
    def __init__(self):
        self.koh_api_url = "http://localhost:8000"
        self.capture_count = 0
        
    def request(self, flow: http.HTTPFlow) -> None:
        """Called when a request is received"""
        logger.info(f"Intercepted request: {flow.request.method} {flow.request.pretty_url}")
        
    def response(self, flow: http.HTTPFlow) -> None:
        """Called when a response is received"""
        try:
            self.capture_count += 1
            
            # Create capture data in Koh-Popo format
            capture_data = {
                "id": f"mitm_cap_{int(time.time() * 1000000)}_{self.capture_count}",
                "method": flow.request.method,
                "url": flow.request.pretty_url,
                "headers": dict(flow.request.headers),
                "body": flow.request.content.decode('utf-8', errors='ignore') if flow.request.content else "",
                "response_status": flow.response.status_code if flow.response else 0,
                "response_headers": dict(flow.response.headers) if flow.response else {},
                "response_body": flow.response.content.decode('utf-8', errors='ignore') if (flow.response and flow.response.content) else "",
                "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                "duration": flow.response.timestamp_end - flow.request.timestamp_start if (flow.response and flow.response.timestamp_end) else 0,
                "remote_addr": flow.client_conn.address[0] if flow.client_conn.address else "unknown"
            }
            
            # Save capture as .koh file (like the Go agent does)
            try:
                import os
                capture_dir = "agent/captures"
                os.makedirs(capture_dir, exist_ok=True)
                
                # Generate filename: mitm_domain_cap_epochtime.koh
                domain = flow.request.pretty_host
                epoch_time = int(time.time())
                filename = f"mitm_{domain.replace('.', '_')}_cap_{epoch_time}_{self.capture_count}.koh"
                filepath = os.path.join(capture_dir, filename)
                
                # Save as JSON file with .koh extension
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(capture_data, f, indent=2, ensure_ascii=False)
                
                logger.info(f"✅ Saved capture to {filename}")
                
            except Exception as e:
                logger.error(f"❌ Error saving capture file: {e}")
                
        except Exception as e:
            logger.error(f"❌ Error processing capture: {e}")

# Create the addon instance
addons = [KohPopoIntegration()]