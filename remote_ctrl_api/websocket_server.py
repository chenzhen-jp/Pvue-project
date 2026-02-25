"""Separate WebSocket server to handle real-time communication"""

import asyncio
import websockets
import json
import logging
from typing import Dict, Set
from services.websocket_service import state_manager, image_manager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Track connections by device
device_state_connections: Dict[str, Set[websockets.WebSocketServerProtocol]] = {}
device_image_connections: Dict[str, Set[websockets.WebSocketServerProtocol]] = {}


class WebSocketManager:
    """Manage WebSocket connections separately from FastAPI"""
    
    def __init__(self):
        self.state_connections: Dict[str, Set] = {}  # device -> connections
        self.image_connections: Dict[str, Set] = {}  # device -> connections
        
    def register_state_connection(self, device_name: str, websocket):
        """Register a WebSocket connection for state updates"""
        if device_name not in self.state_connections:
            self.state_connections[device_name] = set()
        self.state_connections[device_name].add(websocket)
        logger.info(f"Registered state connection for device {device_name}, total: {len(self.state_connections[device_name])}")
    
    def unregister_state_connection(self, device_name: str, websocket):
        """Unregister a WebSocket connection for state updates"""
        if device_name in self.state_connections:
            self.state_connections[device_name].discard(websocket)
            if not self.state_connections[device_name]:  # Remove empty sets
                del self.state_connections[device_name]
            logger.info(f"Unregistered state connection for device {device_name}")
    
    def register_image_connection(self, device_name: str, websocket):
        """Register a WebSocket connection for image updates"""
        if device_name not in self.image_connections:
            self.image_connections[device_name] = set()
        self.image_connections[device_name].add(websocket)
        logger.info(f"Registered image connection for device {device_name}, total: {len(self.image_connections[device_name])}")
    
    def unregister_image_connection(self, device_name: str, websocket):
        """Unregister a WebSocket connection for image updates"""
        if device_name in self.image_connections:
            self.image_connections[device_name].discard(websocket)
            if not self.image_connections[device_name]:  # Remove empty sets
                del self.image_connections[device_name]
            logger.info(f"Unregistered image connection for device {device_name}")
    
    async def broadcast_state_to_device(self, device_name: str, message: str):
        """Broadcast state update to all connections for a specific device"""
        if device_name in self.state_connections:
            disconnected = set()
            for websocket in self.state_connections[device_name]:
                try:
                    await websocket.send(message)
                except websockets.exceptions.ConnectionClosed:
                    disconnected.add(websocket)
            
            # Clean up disconnected connections
            for websocket in disconnected:
                self.unregister_state_connection(device_name, websocket)
    
    async def broadcast_image_to_device(self, device_name: str, message: str):
        """Broadcast image update to all connections for a specific device"""
        if device_name in self.image_connections:
            disconnected = set()
            for websocket in self.image_connections[device_name]:
                try:
                    await websocket.send(message)
                except websockets.exceptions.ConnectionClosed:
                    disconnected.add(websocket)
            
            # Clean up disconnected connections
            for websocket in disconnected:
                self.unregister_image_connection(device_name, websocket)


# Global WebSocket manager instance
ws_manager = WebSocketManager()


async def handle_state_websocket(websocket, path):
    """Handle device state WebSocket connections"""
    logger.info(f"New state WebSocket connection from {websocket.remote_address}")
    device_name = None
    
    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                msg_type = data.get('type')
                
                if msg_type == 'subscribe':
                    # Register this connection for the specified device
                    device_name = data.get('device')
                    if device_name:
                        ws_manager.register_state_connection(device_name, websocket)
                        # Send confirmation
                        await websocket.send(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "subscribed"
                        }))
                        logger.info(f"Subscribed to device {device_name} for state updates")
                
                elif msg_type == 'unsubscribe':
                    # Unregister this connection for the specified device
                    device_name = data.get('device')
                    if device_name:
                        ws_manager.unregister_state_connection(device_name, websocket)
                        logger.info(f"Unsubscribed from device {device_name} for state updates")
                        
            except json.JSONDecodeError:
                logger.error(f"Invalid JSON received: {message}")
            except Exception as e:
                logger.error(f"Error processing message: {e}")
    
    except websockets.exceptions.ConnectionClosed:
        logger.info(f"State WebSocket connection closed for {device_name or 'unknown'}")
    except Exception as e:
        logger.error(f"State WebSocket error: {e}")
    finally:
        # Ensure cleanup on disconnect
        if device_name:
            ws_manager.unregister_state_connection(device_name, websocket)


async def handle_image_websocket(websocket, path):
    """Handle device image WebSocket connections"""
    logger.info(f"New image WebSocket connection from {websocket.remote_address}")
    device_name = None
    
    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                msg_type = data.get('type')
                
                if msg_type == 'subscribe':
                    # Register this connection for the specified device
                    device_name = data.get('device')
                    if device_name:
                        ws_manager.register_image_connection(device_name, websocket)
                        # Send confirmation
                        await websocket.send(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "subscribed"
                        }))
                        logger.info(f"Subscribed to device {device_name} for image updates")
                
                elif msg_type == 'unsubscribe':
                    # Unregister this connection for the specified device
                    device_name = data.get('device')
                    if device_name:
                        ws_manager.unregister_image_connection(device_name, websocket)
                        logger.info(f"Unsubscribed from device {device_name} for image updates")
                        
            except json.JSONDecodeError:
                logger.error(f"Invalid JSON received: {message}")
            except Exception as e:
                logger.error(f"Error processing message: {e}")
    
    except websockets.exceptions.ConnectionClosed:
        logger.info(f"Image WebSocket connection closed for {device_name or 'unknown'}")
    except Exception as e:
        logger.error(f"Image WebSocket error: {e}")
    finally:
        # Ensure cleanup on disconnect
        if device_name:
            ws_manager.unregister_image_connection(device_name, websocket)


async def start_websocket_servers():
    """Start separate WebSocket servers for state and image"""
    # Start state WebSocket server on port 8001
    state_server = await websockets.serve(
        handle_state_websocket,
        "0.0.0.0",
        8001,
        ping_interval=20,
        ping_timeout=20
    )
    logger.info("State WebSocket server started on ws://0.0.0.0:8001")
    
    # Start image WebSocket server on port 8002
    image_server = await websockets.serve(
        handle_image_websocket,
        "0.0.0.0",
        8002,
        ping_interval=20,
        ping_timeout=20
    )
    logger.info("Image WebSocket server started on ws://0.0.0.0:8002")
    
    return state_server, image_server


def get_ws_manager():
    """Get the global WebSocket manager instance"""
    return ws_manager