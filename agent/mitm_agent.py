"""
Koh-Popo MITM Agent
Security-focused proxy agent for capturing and analyzing HTTP/HTTPS traffic
"""

import json
import os
from datetime import datetime
from mitmproxy import http
from mitmproxy import ctx


class KohPopoAgent:
    def __init__(self):
        self.capture_dir = "captures"
        # Create capture directory if it doesn't exist
        os.makedirs(self.capture_dir, exist_ok=True)
        ctx.log.info("🚀 Koh-Popo MITM Agent initialized")
        ctx.log.info(f"📁 Captures will be saved to: {os.path.abspath(self.capture_dir)}")

    def request(self, flow: http.HTTPFlow) -> None:
        """Called when a request is received"""
        ctx.log.info(f"📤 Request: {flow.request.method} {flow.request.pretty_host}{flow.request.path}")

    def response(self, flow: http.HTTPFlow) -> None:
        """Called when a response is received"""
        try:
            # Log the response
            ctx.log.info(f"📥 Response: {flow.response.status_code} {flow.request.pretty_host}{flow.request.path}")
            
            # Save capture
            self.save_capture(flow)
            
        except Exception as e:
            ctx.log.error(f"❌ Error processing response: {e}")

    def save_capture(self, flow: http.HTTPFlow) -> None:
        """Save the HTTP flow as a capture file"""
        try:
            timestamp = int(datetime.now().timestamp() * 1000)
            
            # Extract request data
            request_headers = dict(flow.request.headers)
            request_body = flow.request.get_text() or ""
            
            # Extract response data
            response_headers = dict(flow.response.headers)
            response_body = flow.response.get_text() or ""
            
            # Create capture data
            capture_data = {
                "id": f"mitm_cap_{timestamp}_{flow.response.status_code}",
                "capture_id": f"mitm_cap_{timestamp}_{flow.response.status_code}",
                "timestamp": datetime.now().isoformat(),
                "method": flow.request.method,
                "url": flow.request.pretty_url,
                "domain": flow.request.pretty_host,
                "path": flow.request.path,
                "request_headers": request_headers,
                "request_body": request_body,
                "response_headers": response_headers,
                "response_body": response_body,
                "status_code": flow.response.status_code,
                "proxy_type": "mitmproxy",
                "content_type": response_headers.get("content-type", ""),
                "size": len(response_body.encode('utf-8')) if response_body else 0
            }
            
            # Generate filename
            domain_safe = flow.request.pretty_host.replace(".", "_")
            filename = f"mitm_{domain_safe}_cap_{timestamp}_{flow.response.status_code}.koh"
            filepath = os.path.join(self.capture_dir, filename)
            
            # Save to file
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(capture_data, f, indent=2)
            
            ctx.log.info(f"💾 Saved capture: {filename}")
            
        except Exception as e:
            ctx.log.error(f"❌ Error saving capture: {e}")


# Create the addon instance
addons = [KohPopoAgent()]