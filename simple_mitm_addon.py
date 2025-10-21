#!/usr/bin/env python3
"""
Simple mitmproxy addon for Koh-Popo HTTPS interception
This is a minimal implementation that focuses on reliability
"""

import json
import requests
import uuid
from datetime import datetime
from mitmproxy import http
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleKohPopoAddon:
    def __init__(self):
        self.api_url = "http://localhost:8000"
        logger.info("🛡️ Simple Koh-Popo MITM addon loaded")
        logger.info(f"📡 API URL: {self.api_url}")
        
    def request(self, flow: http.HTTPFlow) -> None:
        """Capture HTTP/HTTPS requests"""
        try:
            logger.info(f"📨 Request: {flow.request.method} {flow.request.pretty_url}")
            
            # Create capture data
            capture = {
                "id": str(uuid.uuid4()),
                "method": flow.request.method,
                "url": flow.request.pretty_url,
                "headers": dict(flow.request.headers),
                "body": self.safe_decode(flow.request.content),
                "timestamp": datetime.now().isoformat(),
                "source": "mitmproxy-https",
                "intercepted": True,
                "remote_addr": flow.client_conn.address[0] if flow.client_conn.address else "unknown"
            }
            
            # Send to Koh-Popo API
            self.send_capture(capture)
            
        except Exception as e:
            logger.error(f"❌ Error capturing request: {e}")

    def response(self, flow: http.HTTPFlow) -> None:
        """Capture HTTP/HTTPS responses"""
        try:
            logger.info(f"📩 Response: {flow.response.status_code} {flow.request.pretty_url}")
            
            # Create complete capture with response
            capture = {
                "id": str(uuid.uuid4()),
                "method": flow.request.method,
                "url": flow.request.pretty_url,
                "headers": dict(flow.request.headers),
                "body": self.safe_decode(flow.request.content),
                "response_status": flow.response.status_code,
                "response_headers": dict(flow.response.headers),
                "response_body": self.safe_decode(flow.response.content),
                "timestamp": datetime.now().isoformat(),
                "source": "mitmproxy-https",
                "intercepted": True,
                "remote_addr": flow.client_conn.address[0] if flow.client_conn.address else "unknown"
            }
            
            # Send to Koh-Popo API
            self.send_capture(capture)
            
        except Exception as e:
            logger.error(f"❌ Error capturing response: {e}")

    def safe_decode(self, content):
        """Safely decode binary content"""
        if not content:
            return ""
        
        try:
            return content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                return content.decode('latin-1')
            except:
                return f"<binary data: {len(content)} bytes>"

    def send_capture(self, capture):
        """Send capture to Koh-Popo API"""
        try:
            response = requests.post(
                f"{self.api_url}/captures",
                json=capture,
                timeout=5
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Sent: {capture['method']} {capture['url']}")
            else:
                logger.warning(f"⚠️ API error {response.status_code}: {capture['url']}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"🔌 API connection failed: {e}")

# Create addon instance
addons = [SimpleKohPopoAddon()]