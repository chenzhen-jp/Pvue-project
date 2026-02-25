"""System startup script for Remote Control API"""

import subprocess
import sys
import os
import time

def start_backend():
    """Start the backend server"""
    import uvicorn
    from api.app_factory import create_app
    
    app = create_app()
    
    # Run the server with specific configuration for WebSocket
    # Using different uvicorn parameters that are more permissive for WebSocket
    uvicorn.run(
        app,
        host="0.0.0.0",  # Allow external connections
        port=8000,
        ws_max_size=1024*1024*10,  # Increase max WebSocket size
        ws_max_queue=32,  # Max queue size for WebSocket messages
        ws_ping_interval=20,  # WebSocket ping interval
        ws_ping_timeout=20,   # WebSocket ping timeout
        ws_per_message_deflate=False,  # Disable compression to avoid issues
        log_level="info",
        # Additional settings that may help with WebSocket connections
        forwarded_allow_ips='*',
        proxy_headers=True
    )


if __name__ == "__main__":
    print("Starting Remote Control API Server...")
    start_backend()