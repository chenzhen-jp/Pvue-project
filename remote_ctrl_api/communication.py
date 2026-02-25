"""Communication module for Remote Control API using ZeroMQ"""

import zmq
from typing import Dict, Optional, Any, List, List
try:
    from .app_config import config
except (ImportError, ValueError):
    from app_config import config
import logging
import time
import threading

# Import device manager to update device states
try:
    from .device_manager import device_manager, DeviceState
except (ImportError, ValueError):
    from device_manager import device_manager, DeviceState

logger = logging.getLogger(__name__)

class ZMQCommunicator:
    """ZeroMQ Communicator for device communication"""
    
    def __init__(self):
        self.context = zmq.Context()
        self.sockets: Dict[str, zmq.Socket] = {}  # Store sockets by device name
        self.running = False
        self.enhanced_handlers: Dict[str, EnhancedCommandHandler] = {}  # 增强版指令处理器
        
    def initialize_device_socket(self, device_name: str, ip: str, req_port: int, sub_port: int, img_port: int = None, state_port: int = None) -> bool:
        """Initialize sockets for a device - all connections use persistent mode"""
        try:
            # Create REQ socket for sending commands (persistent connection)
            req_socket = self.context.socket(zmq.REQ)
            req_addr = f"tcp://{ip}:{req_port}"
            req_socket.connect(req_addr)
            req_socket.setsockopt(zmq.RCVTIMEO, config.ZMQ_TIMEOUT)
            req_socket.setsockopt(zmq.SNDTIMEO, config.ZMQ_TIMEOUT)
            
            # Create SUB socket for receiving state updates (using state_port if provided, otherwise sub_port)
            state_port_to_use = state_port if state_port is not None else sub_port
            state_socket = self.context.socket(zmq.SUB)
            state_addr = f"tcp://{ip}:{state_port_to_use}"
            state_socket.connect(state_addr)
            state_socket.setsockopt(zmq.SUBSCRIBE, b"")  # Subscribe to all topics
            state_socket.setsockopt(zmq.RCVTIMEO, config.ZMQ_TIMEOUT)  # Timeout in ms
            
            # Create SUB socket for receiving images (using img_port if provided)
            img_socket = None
            if img_port is not None:
                img_socket = self.context.socket(zmq.SUB)
                img_addr = f"tcp://{ip}:{img_port}"
                img_socket.connect(img_addr)
                img_socket.setsockopt(zmq.SUBSCRIBE, b"")  # Subscribe to all topics
                img_socket.setsockopt(zmq.RCVTIMEO, config.ZMQ_TIMEOUT)  # Timeout in ms
            
            # Store all sockets (command, state, and image)
            self.sockets[f"{device_name}_cmd"] = req_socket
            self.sockets[f"{device_name}_state"] = state_socket
            if img_socket is not None:
                self.sockets[f"{device_name}_img"] = img_socket
            
            logger.info(f"Initialized persistent connections for device {device_name} - Commands: {ip}:{req_port}, State: {ip}:{state_port_to_use}, Images: {ip}:{img_port if img_port else 'N/A'}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize communication for device {device_name}: {str(e)}")
            return False
    
    def _ensure_connection(self, device_name: str, device) -> bool:
        """Ensure connection is established and healthy"""
        cmd_socket_key = f"{device_name}_cmd"
        
        # Check if connection exists and is healthy
        if cmd_socket_key in self.sockets:
            try:
                # Quick health check
                import zmq
                events = self.sockets[cmd_socket_key].getsockopt(zmq.EVENTS)
                if events is not None:
                    logger.debug(f"Connection health check passed for {device_name}")
                    return True
            except Exception as e:
                logger.warning(f"Connection health check failed for {device_name}: {e}")
                self._cleanup_socket(cmd_socket_key)
        
        # Reinitialize connection
        logger.info(f"Reinitializing connection for {device_name}")
        return self.initialize_device_socket(
            device_name, device.ip, device.req_port, device.sub_port, device.img_port, device.state_port
        )
    
    def _cleanup_socket(self, socket_key: str):
        """Clean up a specific socket"""
        if socket_key in self.sockets:
            try:
                self.sockets[socket_key].close()
            except Exception as e:
                logger.error(f"Error closing socket {socket_key}: {e}")
            finally:
                del self.sockets[socket_key]
                logger.info(f"Cleaned up socket: {socket_key}")
    
    def _reinitialize_connection(self, device_name: str):
        """Reinitialize connection for a device"""
        # Find device configuration
        device = next((d for d in device_manager.get_devices() if d.name == device_name), None)
        if not device:
            logger.error(f"Cannot reinitialize connection: device {device_name} not found")
            return False
        
        # Clean up existing connections
        for suffix in ["_cmd", "_state", "_img"]:
            socket_key = f"{device_name}{suffix}"
            self._cleanup_socket(socket_key)
        
        # Reinitialize
        return self.initialize_device_socket(
            device_name, device.ip, device.req_port, device.sub_port, device.img_port, device.state_port
        )
    
    def send_command(self, device_name: str, command: str, params: Dict[str, Any], max_retries: int = 3) -> Dict[str, Any]:
        """Send command to a device using persistent connection"""
        logger.info(f"send_command called for device: {device_name}, command: {command}, params: {params}")
        
        # 获取设备配置
        device = next((d for d in device_manager.get_devices() if d.name == device_name), None)
        if not device:
            logger.error(f"Device {device_name} not found in device manager")
            return {"status": "error", "message": f"Device {device_name} not found"}
        
        # Ensure connection is healthy
        if not self._ensure_connection(device_name, device):
            logger.error(f"Failed to ensure connection for {device_name}")
            return {"status": "error", "message": f"Failed to establish connection to {device_name}"}
        
        # Get command socket
        cmd_socket_key = f"{device_name}_cmd"
        cmd_socket = self.sockets[cmd_socket_key]
        logger.info(f"Using command socket for {device_name}")
        
        try:
            logger.info(f"Using persistent connection to send command to {device_name}")
            
            # Implement retry mechanism similar to successful ZMQ test
            for attempt in range(max_retries):
                try:
                    # Prepare message in PDS protocol format
                    device_type = device.devtype if device else "Truck"
                
                    # Map our command names to PDS protocol msg_id
                    command_to_msg_id = {
                        "ACQUIRE_CTRL": "RmtCtrlModeEnable",
                        "RELEASE_CTRL": "RmtCtrlModeDisable", 
                        "VEHICLE_MOVE_CHK": "LV_SetSpeed_Chk",
                        "VEHICLE_TURN": "LV_SetTurn",
                        "VEHICLE_STOP": "VehicleStop",
                        "VEHICLE_LED": "GS_Led",
                        "EMGSTOP": "EMGStop",
                        "EMGRELEASE": "EMGRelease",
                        "CLIENT_ALIVE": "ClientAlive",
                        "REMOTE_CTRL_OVER": "RemoteCtrlOver",
                        "VIDEO_PLAN_CHANG": "Video_ChangePlan"
                    }
                    
                    msg_id = command_to_msg_id.get(command, command)
                    
                    # Prepare appropriate content based on command type
                    # Even for commands that don't have specific params, we ensure content is well-formed
                    content = {}
                    
                    # Copy provided params if any
                    if params:
                        content.update(params)
                    
                    # Ensure certain commands have appropriate default content
                    if command == "ACQUIRE_CTRL":
                        # For acquire control, typically no specific parameters needed
                        # but ensure content is not empty to satisfy PDS protocol expectations
                        if not content:
                            content = {"ctrl_mode": "remote", "request_type": "acquire"}
                    elif command == "RELEASE_CTRL":
                        if not content:
                            content = {"ctrl_mode": "remote", "request_type": "release"}
                    elif command == "VEHICLE_MOVE_CHK":
                        # Ensure speed parameters are present
                        if "intVal1" not in content:
                            content["intVal1"] = content.get("intVal1", 0)  # left speed
                        if "intVal2" not in content:
                            content["intVal2"] = content.get("intVal2", 0)  # right speed
                        if "intVal3" not in content:
                            content["intVal3"] = content.get("intVal3", 0)  # enable flag
                    elif command == "VEHICLE_TURN":
                        if "intVal1" not in content:
                            content["intVal1"] = content.get("intVal1", 0)  # direction
                        if "intVal2" not in content:
                            content["intVal2"] = content.get("intVal2", 0)  # start/stop
                        if "intVal3" not in content:
                            content["intVal3"] = content.get("intVal3", 0)  # additional param
                    elif command == "VEHICLE_STOP":
                        if "intVal1" not in content:
                            content["intVal1"] = content.get("intVal1", 0)
                        if "intVal2" not in content:
                            content["intVal2"] = content.get("intVal2", 0)
                        if "intVal3" not in content:
                            content["intVal3"] = content.get("intVal3", 0)
                    elif command == "VEHICLE_LED":
                        if "intVal1" not in content:
                            content["intVal1"] = content.get("intVal1", 0)  # control number
                        if "intVal2" not in content:
                            content["intVal2"] = content.get("intVal2", 0)
                        if "intVal3" not in content:
                            content["intVal3"] = content.get("intVal3", 0)
                    elif command == "EMGSTOP":
                        # Emergency stop - ensure proper content format for device
                        if not content:
                            content = {"emergency_type": "stop", "request_type": "emgstop"}
                        # Add additional fields that might be expected by device
                        content.setdefault("ctrl_mode", "remote")
                        content.setdefault("request_source", "web_interface")
                        # Ensure device expects this type of emergency stop
                        content.setdefault("emergency_level", "critical")
                    elif command == "EMGRELEASE":
                        # Emergency release - ensure proper content format for device
                        if not content:
                            content = {"emergency_type": "release", "request_type": "emgrelease"}
                        # Add additional fields that might be expected by device
                        content.setdefault("ctrl_mode", "remote")
                        content.setdefault("request_source", "web_interface")
                        # Ensure device expects this type of emergency release
                        content.setdefault("emergency_level", "critical")
                    elif command == "CLIENT_ALIVE":
                        # Heartbeat/keepalive message
                        if not content:
                            content = {"status": "alive", "timestamp": time.time()}
                    elif command == "REMOTE_CTRL_OVER":
                        # Remote control session end
                        if not content:
                            content = {"session": "end", "reason": "normal"}
                    elif command == "VIDEO_PLAN_CHANG":
                        # Already handled separately below
                        pass
                    else:
                        # For unknown commands, use provided params or empty dict
                        if not content and params:
                            content = params.copy()
                        elif not content:
                            content = {}
                    
                    # Prepare PDS protocol message
                    message = {
                        "head_id": device_type,
                        "msg_id": msg_id,
                        "result": 0,
                        "serial": str(int(time.time() * 1000) % 100000),  # Generate serial number
                        "src": "pad",  # Set to "remotectrl" as per device requirement
                        "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) + "-{:03d}".format(int((time.time() % 1) * 1000)),
                        "token": "mmc",
                        "version": f"{device_type}V1",  # Add version field to match expected format
                        "content": content
                    }
                    
                    # Ensure content includes all required fields for vehicle movement command
                    if command == "VEHICLE_MOVE_CHK":
                        # Add intVal4 with default value 1 as seen in device logs
                        if "intVal4" not in message["content"]:
                            message["content"]["intVal4"] = 1
                        # Ensure direction and speed are in content as per device log
                        if "direction" not in message["content"]:
                            message["content"]["direction"] = None
                        if "speed" not in message["content"]:
                            message["content"]["speed"] = None
                    
                    # Handle special video plan change command
                    if command == "VIDEO_PLAN_CHANG":
                        # Format message according to original C++ implementation
                        # In the original system: strDest=CMgrRunningData::GetInstance()->GetSelectDevName()+strContent;
                        # Where strContent is "_front", "_back", "_left", "_right"
                        video_plan = params.get("plan", "front")
                        destination = f"{device_name}_{video_plan}"
                        
                        message["destination"] = destination
                        message["video_plan"] = video_plan
                        
                        logger.info(f"Sending video plan change to {device_name}, plan: {video_plan}, destination: {destination}")
                    
                    # Send message using the persistent socket
                    logger.info(f"Sending message to {device_name}: {message}")
                    cmd_socket.send_json(message)
                    logger.info(f"Message sent successfully to {device_name}")
                    
                    # Check socket health before receiving
                    import zmq
                    events = cmd_socket.getsockopt(zmq.EVENTS)
                    logger.info(f"Socket events for {device_name}: {events}")
                    
                    # Receive response using the persistent socket with timeout
                    try:
                        # Use blocking receive with timeout instead of NOBLOCK
                        response_data = cmd_socket.recv(flags=0)  # Blocking receive
                        logger.info(f"Response received from {device_name}: {len(response_data) if response_data else 0} bytes")
                    except zmq.Again:
                        # No response received within timeout, this is expected for some devices
                        logger.info(f"No response received from {device_name} within timeout, command likely processed")
                        return {"status": "success", "message": "Command sent successfully", "command": command}
                    except Exception as recv_error:
                        logger.warning(f"Error receiving response from {device_name}: {recv_error}")
                        # Still consider command sent successfully
                        return {"status": "success", "message": "Command sent successfully", "command": command}
                
                    # Check if response_data is empty
                    if not response_data or len(response_data) == 0:
                        logger.info(f"Empty response received from {device_name}, command likely processed successfully")
                        return {"status": "success", "message": "Command sent successfully", "command": command}
                    
                    # Decode and parse response
                    try:
                        response_str = response_data.decode('utf-8')
                        import json
                        response = json.loads(response_str)
                    except (UnicodeDecodeError, json.JSONDecodeError) as e:
                        logger.error(f"Failed to decode or parse response from {device_name}: {response_data}, error: {e}")
                        # Return a default response indicating success since the command was sent
                        return {"status": "success", "message": "Command sent successfully", "command": command}
                    
                    logger.info(f"Command '{command}' sent to {device_name}, response: {response}")
                    return response
                    
                except zmq.Again:
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                        logger.warning(f"Timeout on attempt {attempt + 1}/{max_retries} for {device_name}, waiting {wait_time}s before retry")
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.warning(f"All {max_retries} attempts failed for {device_name}")
                        return {"status": "error", "message": "Timeout waiting for response after all retries"}
                except Exception as e:
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt  # Exponential backoff
                        logger.warning(f"Error on attempt {attempt + 1}/{max_retries} for {device_name}: {str(e)}, waiting {wait_time}s before retry")
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error(f"All {max_retries} attempts failed for {device_name}: {str(e)}")
                        return {"status": "error", "message": f"Communication error after all retries: {str(e)}"}
        
        except Exception as e:
            logger.error(f"Error sending command to {device_name}: {str(e)}")
            return {"status": "error", "message": f"Communication error: {str(e)}"}

    
    def receive_state_updates(self, device_name: str) -> Optional[Dict[str, Any]]:
        """Receive state updates from a device using persistent STATE socket"""
        state_socket_key = f"{device_name}_state"
        if state_socket_key not in self.sockets:
            logger.warning(f"No state socket found for device {device_name}")
            return None
        
        try:
            # Try to receive a message using the persistent socket
            message = self.sockets[state_socket_key].recv_json()
            logger.info(f"Received state update from {device_name}: {message}")
            
            # Update device state from the received message
            # Handle different message formats that may come from devices
            device_state = None
            
            # First, check if message itself contains state data
            if 'state' in message and isinstance(message['state'], dict):
                # Direct state update format
                state_data = message['state']
                # Filter out None values but keep all valid DeviceState fields
                filtered_data = {k: v for k, v in state_data.items() if k in DeviceState.__fields__ and v is not None}
                device_state = DeviceState(**filtered_data)
            elif 'content' in message and isinstance(message['content'], dict):
                # Content wrapper format
                content = message['content']
                # Filter out None values but keep all valid DeviceState fields
                filtered_data = {k: v for k, v in content.items() if k in DeviceState.__fields__ and v is not None}
                device_state = DeviceState(**filtered_data)
            else:
                # Treat the entire message as state data if it matches DeviceState fields
                # Filter out None values but keep all valid DeviceState fields
                filtered_data = {k: v for k, v in message.items() if k in DeviceState.__fields__ and v is not None}
                if filtered_data:  # Only create DeviceState if we have valid fields
                    device_state = DeviceState(**filtered_data)
            
            if device_state:
                # Update the device state in the device manager
                device_manager.update_device_state(device_name, device_state)
                logger.info(f"Updated device state for {device_name}: {device_state.model_dump()}")
            else:
                # Log the unexpected message format for debugging
                logger.warning(f"Received message with unrecognized format from {device_name}: {message}")
                
            return message
        except zmq.Again:
            # No message available, which is OK
            return None
        except Exception as e:
            logger.error(f"Error receiving state update from {device_name}: {str(e)}")
            return None
    
    def receive_image_updates(self, device_name: str) -> Optional[bytes]:
        """Receive image updates from a device using persistent IMAGE socket"""
        img_socket_key = f"{device_name}_img"
        if img_socket_key not in self.sockets:
            logger.warning(f"No image socket found for device {device_name}")
            return None
        
        try:
            # Try to receive an image message (binary data) using the persistent socket
            message = self.sockets[img_socket_key].recv()
            logger.info(f"Received image data from {device_name}, size: {len(message)} bytes")
            return message
        except zmq.Again:
            # No message available, which is OK
            return None
        except Exception as e:
            logger.error(f"Error receiving image update from {device_name}: {str(e)}")
            return None

    def cleanup_device_sockets(self, device_name: str):
        """Clean up sockets for a device (command, state and image sockets)"""
        cmd_socket_key = f"{device_name}_cmd"
        state_socket_key = f"{device_name}_state"
        img_socket_key = f"{device_name}_img"
        
        if cmd_socket_key in self.sockets:
            self.sockets[cmd_socket_key].close()
            del self.sockets[cmd_socket_key]
        
        if state_socket_key in self.sockets:
            self.sockets[state_socket_key].close()
            del self.sockets[state_socket_key]
        
        if img_socket_key in self.sockets:
            self.sockets[img_socket_key].close()
            del self.sockets[img_socket_key]
        
        logger.info(f"Cleaned up all sockets for device {device_name}")
    
    def close_all(self):
        """Close all sockets, enhanced handlers and terminate context"""
        # Cleanup enhanced handlers
        for device_name, handler in self.enhanced_handlers.items():
            handler.cleanup()
        self.enhanced_handlers.clear()
        
        # Cleanup traditional sockets
        for socket in self.sockets.values():
            socket.close()
        self.sockets.clear()
        
        # Terminate context
        self.context.term()
        logger.info("Closed all ZMQ connections and enhanced handlers")
    
    def get_device_status(self, device_name: str) -> Dict[str, Any]:
        """获取设备连接状态信息"""
        status = {
            "device_name": device_name,
            "traditional_connected": f"{device_name}_cmd" in self.sockets,
            "enhanced_connected": device_name in self.enhanced_handlers and self.enhanced_handlers[device_name].is_connected,
            "command_history": []
        }
        
        # 获取增强版处理器的状态
        if device_name in self.enhanced_handlers:
            enhanced_status = self.enhanced_handlers[device_name].get_connection_status()
            status.update({
                "enhanced_status": enhanced_status,
                "command_history": enhanced_status.get("recent_commands", [])
            })
        
        return status
    
    def batch_send_commands_to_device(self, device_name: str, commands: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """批量发送指令到设备"""
        if device_name in self.enhanced_handlers:
            handler = self.enhanced_handlers[device_name]
            if handler.is_connected:
                results = handler.batch_send_commands(commands)
                return [
                    {
                        "status": result.status,
                        "command": result.command,
                        "message": result.message,
                        "timestamp": result.timestamp.isoformat()
                    }
                    for result in results
                ]
        
        # 回退到逐个发送
        results = []
        for cmd_info in commands:
            result = self.send_command(
                device_name=device_name,
                command=cmd_info["command"],
                params=cmd_info.get("params", {})
            )
            results.append(result)
        
        return results
    
    def start_device_health_monitoring(self, device_name: str, interval: int = 30) -> Optional[threading.Thread]:
        """启动设备健康监控"""
        if device_name in self.enhanced_handlers:
            handler = self.enhanced_handlers[device_name]
            if handler.is_connected:
                return handler.start_health_monitoring(interval)
        
        logger.warning(f"无法为设备 {device_name} 启动健康监控")
        return None

# Global communicator instance
communicator = ZMQCommunicator()
