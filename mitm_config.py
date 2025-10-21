"""
mitmproxy configuration file for stable operation
"""
import logging
from mitmproxy import http
from mitmproxy.tools.main import mitmdump

# Configure for stable operation
def addons():
    return []

# Keep the proxy alive
listen_port = 9696
web_iface = "127.0.0.1"
web_port = 8081

# Logging configuration
def configure(opts):
    opts.confdir = "~/.mitmproxy"
    opts.listen_port = 9696
    opts.web_iface = "127.0.0.1" 
    opts.web_port = 8081
    opts.stream_large_bodies = "1m"