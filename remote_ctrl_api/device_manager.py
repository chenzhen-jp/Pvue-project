"""Device Manager for Remote Control API"""

from typing import Dict, List, Optional, Any
try:
    from .app_config import DeviceConfig, config
except (ImportError, ValueError):
    from app_config import DeviceConfig, config
from pydantic import BaseModel
import logging

# Import the joystick modbus reader
try:
    from remote_ctrl_api.joystick_modbus import JoystickDataManager
except ImportError:
    from joystick_modbus import JoystickDataManager
try:
    from remote_ctrl_api.image_processor import ImageProcessor
except ImportError:
    from image_processor import ImageProcessor
try:
    from remote_ctrl_api.video_processor import VideoProcessor, VideoViewPlan
except ImportError:
    try:
        from remote_ctrl_api.video_processor import VideoProcessor, VideoViewPlan
    except ImportError:
        from video_processor import VideoProcessor, VideoViewPlan

logger = logging.getLogger(__name__)

class DeviceState(BaseModel):
    """Device state model"""
    devtype: Optional[str] = None
    vehicle_left_running: Optional[int] = None
    vehicle_right_running: Optional[int] = None
    vehicle_vel_left: Optional[int] = None
    vehicle_vel_right: Optional[int] = None
    lv_speed_left: Optional[int] = None
    lv_speed_right: Optional[int] = None
    alarm_info1: Optional[int] = None
    alarm_info2: Optional[int] = None
    plc_exception_status: Optional[int] = None
    strDanger: Optional[str] = None
    strLeftTurn: Optional[str] = None
    strRightTurn: Optional[str] = None
    ctrl_permission: Optional[str] = None  # RMT, PAD, PLC
    remote_ctrl_mode: Optional[str] = None
    # Additional fields that may be reported by devices
    Sys_error_status: Optional[int] = None
    lv_speed_left_sw: Optional[int] = None
    lv_speed_right_sw: Optional[int] = None
    nMoveUnlock: Optional[int] = None
    nTurnStart: Optional[int] = None
    nKey_fb: Optional[int] = None
    nTurnOnLeftLed: Optional[int] = None
    nTurnOnRightLed: Optional[int] = None
    nSpeed_Left: Optional[int] = None
    nSpeed_Right: Optional[int] = None
    # Fields from actual device reports
    AutoRunning: Optional[int] = None
    cageswaplock: Optional[str] = None
    cageswaplock_id: Optional[str] = None
    ctr_mod_auto: Optional[int] = None
    ctr_mod_local: Optional[int] = None
    ctr_mod_manual: Optional[int] = None
    ctr_mod_remote: Optional[int] = None
    ctr_on_state: Optional[int] = None
    current_process: Optional[str] = None
    current_scene: Optional[str] = None
    dispstatus: Optional[str] = None
    engineRpm: Optional[int] = None
    epsg32645_x: Optional[float] = None
    epsg32645_y: Optional[float] = None
    epsg32645_z: Optional[float] = None
    fuelLevel: Optional[int] = None
    gps4326_alt: Optional[float] = None
    gps4326_lat: Optional[float] = None
    gps4326_lon: Optional[float] = None
    gps4538_x: Optional[float] = None
    gps4538_y: Optional[float] = None
    gps4538_z: Optional[float] = None
    gps_valid: Optional[int] = None
    hydraulicOilTemp: Optional[int] = None
    pitch: Optional[float] = None
    plcCheckData: Optional[str] = None
    plcCtrlMode: Optional[int] = None
    plc_conn_err: Optional[int] = None
    plc_hard_stop_states: Optional[int] = None
    plc_set_speed_left: Optional[int] = None
    plc_set_speed_right: Optional[int] = None
    rawplc: Optional[Dict[str, Any]] = None
    roll: Optional[float] = None
    sensor_pump_leftbackward: Optional[int] = None
    sensor_pump_leftforward: Optional[int] = None
    sensor_pump_rightbackward: Optional[int] = None
    sensor_pump_rightforward: Optional[int] = None
    task_devname: Optional[str] = None
    task_id: Optional[str] = None
    task_info: Optional[str] = None
    task_msg: Optional[str] = None
    task_name: Optional[str] = None
    task_pathtype: Optional[str] = None
    task_status: Optional[str] = None
    task_type: Optional[str] = None
    vehicle_left_status: Optional[int] = None
    vehicle_left_torque: Optional[int] = None
    vehicle_pos_left: Optional[float] = None
    vehicle_pos_right: Optional[float] = None
    vehicle_right_status: Optional[int] = None
    vehicle_right_torque: Optional[int] = None
    vel_pitch: Optional[float] = None
    vel_roll: Optional[float] = None
    vel_x: Optional[float] = None
    vel_y: Optional[float] = None
    vel_z: Optional[float] = None
    vel_yaw: Optional[float] = None
    yaw: Optional[float] = None

class JoystickData(BaseModel):
    """Joystick data model"""
    x: int
    y: int
    button_flags: int = 0  # Bit flags for buttons

class SerialPortParams(BaseModel):
    """Serial port parameters for joystick/handle control"""
    port_name: str = "COM1"
    baud_rate: int = 9600
    parity: str = 'N'  # 'N', 'O', 'E'
    data_bits: int = 8
    stop_bits: int = 1

class JSDriverParams(BaseModel):
    """Joystick driver parameters"""
    max_speed: int = 550
    thr_keep_straight: int = 30
    thr_start_speed: int = 200
    mac_dac_hw: int = 0xA00
    jitter_tol: int = 50

class DeviceConnectionManager:
    """Manages connections to remote devices"""
    
    def __init__(self):
        self.connected_devices: Dict[str, bool] = {}
        self.device_states: Dict[str, DeviceState] = {}
        self.selected_device: Optional[str] = None
        self.control_acquired: Dict[str, bool] = {}
        self.devices: List[DeviceConfig] = config.DEFAULT_DEVICES.copy()
        
        # Joystick/handle control related attributes
        self.joystick_enabled: Dict[str, bool] = {}
        self.handle_enabled: Dict[str, bool] = {}
        self.serial_params: Dict[str, SerialPortParams] = {}
        self.js_driver_params: Dict[str, JSDriverParams] = {}
        self.last_joystick_data: Dict[str, JoystickData] = {}
        
        # Initialize the joystick modbus manager
        self.joystick_modbus_manager = JoystickDataManager(self)
        
        # Initialize the image processor
        self.image_processor = ImageProcessor()
        
        # Initialize the video processor
        self.video_processor = VideoProcessor()
        
        # Initialize default states
        for device in self.devices:
            self.device_states[device.name] = DeviceState(
                devtype=device.devtype,
                vehicle_left_running=0,
                vehicle_right_running=0,
                vehicle_vel_left=0,
                vehicle_vel_right=0,
                lv_speed_left=0,
                lv_speed_right=0,
                alarm_info1=0,
                alarm_info2=0,
                plc_exception_status=0,
                strDanger="正常",
                strLeftTurn="正常",
                strRightTurn="正常",
                ctrl_permission="NONE",
                Sys_error_status=0,
                lv_speed_left_sw=0,
                lv_speed_right_sw=0,
                nMoveUnlock=0,
                nTurnStart=0,
                nKey_fb=0,
                nTurnOnLeftLed=0,
                nTurnOnRightLed=0,
                nSpeed_Left=0,
                nSpeed_Right=0,
                AutoRunning=0,
                cageswaplock="false",
                cageswaplock_id="",
                ctr_mod_auto=0,
                ctr_mod_local=0,
                ctr_mod_manual=0,
                ctr_mod_remote=0,
                ctr_on_state=0,
                current_process="TBD",
                current_scene="NONE",
                dispstatus="idle",
                engineRpm=0,
                epsg32645_x=0.0,
                epsg32645_y=0.0,
                epsg32645_z=0.0,
                fuelLevel=0,
                gps4326_alt=0.0,
                gps4326_lat=0.0,
                gps4326_lon=0.0,
                gps4538_x=0.0,
                gps4538_y=0.0,
                gps4538_z=0.0,
                gps_valid=1,
                hydraulicOilTemp=0,
                pitch=0.0,
                plcCheckData=None,
                plcCtrlMode=0,
                plc_conn_err=0,
                plc_hard_stop_states=1,
                plc_set_speed_left=0,
                plc_set_speed_right=0,
                rawplc=None,
                roll=0.0,
                sensor_pump_leftbackward=0,
                sensor_pump_leftforward=0,
                sensor_pump_rightbackward=0,
                sensor_pump_rightforward=0,
                task_devname="",
                task_id="",
                task_info="",
                task_msg="",
                task_name="",
                task_pathtype="",
                task_status="",
                task_type="",
                vehicle_left_status=-1,
                vehicle_left_torque=0,
                vehicle_pos_left=0.0,
                vehicle_pos_right=0.0,
                vehicle_right_status=-1,
                vehicle_right_torque=0,
                vel_pitch=0.0,
                vel_roll=0.0,
                vel_x=0.0,
                vel_y=0.0,
                vel_z=0.0,
                vel_yaw=0.0,
                yaw=0.0
            )
            self.joystick_enabled[device.name] = False
            self.handle_enabled[device.name] = False
            self.serial_params[device.name] = SerialPortParams()
            self.js_driver_params[device.name] = JSDriverParams()
            self.last_joystick_data[device.name] = JoystickData(x=0, y=0)
    
    def get_devices(self) -> List[DeviceConfig]:
        """Get list of all configured devices"""
        return self.devices
    
    def add_device(self, device: DeviceConfig) -> bool:
        """Add a new device to the configuration"""
        # Check if device already exists
        for existing_device in self.devices:
            if existing_device.name == device.name:
                logger.warning(f"Device {device.name} already exists, updating...")
                existing_device.caption = device.caption
                existing_device.devtype = device.devtype
                existing_device.ip = device.ip
                existing_device.req_port = device.req_port
                existing_device.sub_port = device.sub_port
                existing_device.netlist = device.netlist
                return True
        
        # Add new device
        self.devices.append(device)
        self.device_states[device.name] = DeviceState(
            devtype=device.devtype,
            vehicle_left_running=0,
            vehicle_right_running=0,
            vehicle_vel_left=0,
            vehicle_vel_right=0,
            lv_speed_left=0,
            lv_speed_right=0,
            alarm_info1=0,
            alarm_info2=0,
            plc_exception_status=0,
            strDanger="正常",
            strLeftTurn="正常",
            strRightTurn="正常",
            ctrl_permission="NONE",
            Sys_error_status=0,
            lv_speed_left_sw=0,
            lv_speed_right_sw=0,
            nMoveUnlock=0,
            nTurnStart=0,
            nKey_fb=0,
            nTurnOnLeftLed=0,
            nTurnOnRightLed=0,
            nSpeed_Left=0,
            nSpeed_Right=0,
            AutoRunning=0,
            cageswaplock="false",
            cageswaplock_id="",
            ctr_mod_auto=0,
            ctr_mod_local=0,
            ctr_mod_manual=0,
            ctr_mod_remote=0,
            ctr_on_state=0,
            current_process="TBD",
            current_scene="NONE",
            dispstatus="idle",
            engineRpm=0,
            epsg32645_x=0.0,
            epsg32645_y=0.0,
            epsg32645_z=0.0,
            fuelLevel=0,
            gps4326_alt=0.0,
            gps4326_lat=0.0,
            gps4326_lon=0.0,
            gps4538_x=0.0,
            gps4538_y=0.0,
            gps4538_z=0.0,
            gps_valid=1,
            hydraulicOilTemp=0,
            pitch=0.0,
            plcCheckData=None,
            plcCtrlMode=0,
            plc_conn_err=0,
            plc_hard_stop_states=1,
            plc_set_speed_left=0,
            plc_set_speed_right=0,
            rawplc=None,
            roll=0.0,
            sensor_pump_leftbackward=0,
            sensor_pump_leftforward=0,
            sensor_pump_rightbackward=0,
            sensor_pump_rightforward=0,
            task_devname="",
            task_id="",
            task_info="",
            task_msg="",
            task_name="",
            task_pathtype="",
            task_status="",
            task_type="",
            vehicle_left_status=-1,
            vehicle_left_torque=0,
            vehicle_pos_left=0.0,
            vehicle_pos_right=0.0,
            vehicle_right_status=-1,
            vehicle_right_torque=0,
            vel_pitch=0.0,
            vel_roll=0.0,
            vel_x=0.0,
            vel_y=0.0,
            vel_z=0.0,
            vel_yaw=0.0,
            yaw=0.0
        )
        self.joystick_enabled[device.name] = False
        self.handle_enabled[device.name] = False
        self.serial_params[device.name] = SerialPortParams()
        self.js_driver_params[device.name] = JSDriverParams()
        self.last_joystick_data[device.name] = JoystickData(x=0, y=0)
        
        logger.info(f"Added new device: {device.name}")
        return True
    
    def connect_device(self, device_name: str) -> bool:
        """Connect to a device"""
        # Disconnect previous device if connected
        if self.selected_device and self.selected_device in self.connected_devices:
            self.connected_devices[self.selected_device] = False
        
        # Validate device exists
        device_exists = any(device.name == device_name for device in self.devices)
        if not device_exists:
            logger.error(f"Attempt to connect to non-existent device: {device_name}")
            return False
        
        # Connect to new device
        self.connected_devices[device_name] = True
        self.selected_device = device_name
        
        logger.info(f"Connected to device: {device_name}")
        return True
    
    def disconnect_device(self, device_name: str) -> bool:
        """Disconnect from a device"""
        # Disable joystick/handle when disconnecting
        self.disable_joystick(device_name)
        self.disable_handle(device_name)
        
        if device_name in self.connected_devices:
            self.connected_devices[device_name] = False
            
        if self.selected_device == device_name:
            self.selected_device = None
        
        logger.info(f"Disconnected from device: {device_name}")
        return True
    
    def is_connected(self, device_name: str) -> bool:
        """Check if a device is connected"""
        return self.connected_devices.get(device_name, False)
    
    def get_selected_device(self) -> Optional[str]:
        """Get the currently selected device"""
        return self.selected_device
    
    def acquire_control(self, device_name: str) -> bool:
        """Acquire control of a device with state reset mechanism"""
        # Check if device is connected
        if not self.is_connected(device_name):
            logger.warning(f"Cannot acquire control of disconnected device: {device_name}")
            return False
        
        # Implement state reset mechanism similar to successful ZMQ test
        # First release control to clear any locked states
        logger.info(f"Resetting device state for {device_name} before acquiring control")
        self.release_control(device_name)
        
        # Wait for device to stabilize
        import time
        time.sleep(2)
        
        # Now acquire control
        self.control_acquired[device_name] = True
        
        # Update device state to show PAD control
        if device_name in self.device_states:
            state = self.device_states[device_name]
            state.ctrl_permission = "PAD"
            # Ensure other states are properly initialized after acquiring control
            if state.strDanger == "紧急停止":
                # If we're recovering from emergency stop, clear the danger status
                state.strDanger = "正常"
            
            # Reset any error states that might prevent operations
            state.plc_exception_status = 0
            state.Sys_error_status = 0
            # Clear PLC connection error
            state.plc_conn_err = 0
            
        logger.info(f"Acquired control for device: {device_name}")
        return True
    
    def release_control(self, device_name: str) -> bool:
        """Release control of a device"""
        # Also disable joystick/handle when releasing control
        self.disable_joystick(device_name)
        self.disable_handle(device_name)
        
        self.control_acquired[device_name] = False
        
        # Update device state to show no control
        if device_name in self.device_states:
            self.device_states[device_name].ctrl_permission = "NONE"
        
        logger.info(f"Released control for device: {device_name}")
        return True
    
    def is_control_acquired(self, device_name: str) -> bool:
        """Check if control is acquired for a device"""
        return self.control_acquired.get(device_name, False)
    
    def get_device_state(self, device_name: str) -> Optional[DeviceState]:
        """Get the state of a device"""
        return self.device_states.get(device_name)
    
    def update_device_state(self, device_name: str, state: DeviceState) -> bool:
        """Update the state of a device"""
        if device_name in self.device_states:
            self.device_states[device_name] = state
            logger.debug(f"Updated state for device: {device_name}")
            return True
        else:
            logger.warning(f"Attempt to update state for non-existent device: {device_name}")
            return False
    
    def handle_vehicle_move(self, device_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle vehicle movement command - Removed control acquisition check"""
        if not self.is_connected(device_name):
            return {"status": "error", "message": "Device not connected"}
        
        # Removed: Check if control has been acquired for this device
        # if not self.is_control_acquired(device_name):
        #     return {"status": "error", "message": "Control not acquired for this device"}
        
        if device_name not in self.device_states:
            return {"status": "error", "message": "Device not found"}
        
        # Update state based on movement command
        state = self.device_states[device_name]
        if params.get("intVal1") is not None:  # Left speed
            state.lv_speed_left = params["intVal1"]
        if params.get("intVal2") is not None:  # Right speed
            state.lv_speed_right = params["intVal2"]
        if params.get("intVal3") is not None:  # Enable flag
            enable = params["intVal3"]
            state.vehicle_left_running = 1 if enable else 0
            state.vehicle_right_running = 1 if enable else 0
        if params.get("intVal4") is not None:  # Additional parameter
            # intVal4 can be stored in a corresponding field in DeviceState if needed
            pass  # Currently not mapped to a specific state field
        if params.get("direction") is not None:  # Direction
            # Direction can be stored in a corresponding field in DeviceState if needed
            pass  # Currently not mapped to a specific state field
        if params.get("speed") is not None:  # Speed
            # Speed can be stored in a corresponding field in DeviceState if needed
            pass  # Currently not mapped to a specific state field
        
        logger.info(f"Vehicle move command for {device_name}: {params}")
        
        return {"status": "success", "command": params, "device": device_name}
    
    def handle_vehicle_turn(self, device_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle vehicle turning command - Removed control acquisition check"""
        if not self.is_connected(device_name):
            return {"status": "error", "message": "Device not connected"}
        
        # Removed: Check if control has been acquired for this device
        # if not self.is_control_acquired(device_name):
        #     return {"status": "error", "message": "Control not acquired for this device"}
        
        logger.info(f"Vehicle turn command for {device_name}: {params}")
        
        return {"status": "success", "command": params, "device": device_name}
    
    def handle_vehicle_stop(self, device_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle vehicle stop command - Removed ALL control checks"""
        if not self.is_connected(device_name):
            return {"status": "error", "message": "Device not connected"}
        
        # Removed ALL control acquisition checks
        # if not self.is_control_acquired(device_name):
        #     return {"status": "error", "message": "Control not acquired for this device"}
        
        if device_name in self.device_states:
            state = self.device_states[device_name]
            state.vehicle_left_running = 0
            state.vehicle_right_running = 0
            if params.get("intVal1") is not None:
                state.lv_speed_left = params["intVal1"]
            if params.get("intVal2") is not None:
                state.lv_speed_right = params["intVal2"]
        
        logger.info(f"Vehicle stop command for {device_name}: {params}")
        
        return {"status": "success", "command": params, "device": device_name}
    
    def handle_vehicle_led(self, device_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle vehicle LED control command - Removed control acquisition check"""
        if not self.is_connected(device_name):
            return {"status": "error", "message": "Device not connected"}
        
        # Removed: Check if control has been acquired for this device
        # if not self.is_control_acquired(device_name):
        #     return {"status": "error", "message": "Control not acquired for this device"}
        
        logger.info(f"Vehicle LED command for {device_name}: {params}")
        
        return {"status": "success", "command": params, "device": device_name}
    
    def handle_emergency_stop(self, device_name: str) -> Dict[str, Any]:
        """Handle emergency stop command with enhanced error handling"""
        # Disable joystick/handle when emergency stopping
        self.disable_joystick(device_name)
        self.disable_handle(device_name)
        
        # For emergency stop, we allow it even if device is not connected in some cases
        # But typically, it should check if the device is connected
        if not self.is_connected(device_name):
            logger.warning(f"Emergency stop issued for disconnected device: {device_name}")
            # Still return success as the command should be processed locally
            # Update device state even if device is not connected
            if device_name in self.device_states:
                state = self.device_states[device_name]
                state.vehicle_left_running = 0
                state.vehicle_right_running = 0
                state.lv_speed_left = 0
                state.lv_speed_right = 0
                state.strDanger = "紧急停止"
                # Set error states to indicate emergency condition
                state.plc_exception_status = 1
                state.Sys_error_status = 1
            
            logger.info(f"Emergency stop command for {device_name}")
            return {"status": "success", "command": "emergency_stop", "device": device_name}
        
        if device_name in self.device_states:
            state = self.device_states[device_name]
            state.vehicle_left_running = 0
            state.vehicle_right_running = 0
            state.lv_speed_left = 0
            state.lv_speed_right = 0
            state.strDanger = "紧急停止"
            # Set error states to indicate emergency condition
            state.plc_exception_status = 1
            state.Sys_error_status = 1
            # Reset control permission to NONE after emergency stop
            # This ensures a clean state when re-acquiring control
            state.ctrl_permission = "NONE"
        
        # Also release control after emergency stop to reset control state
        if device_name in self.control_acquired:
            self.control_acquired[device_name] = False
        
        logger.info(f"Emergency stop command for {device_name}")
        
        return {"status": "success", "command": "emergency_stop", "device": device_name}
    
    def handle_emergency_release(self, device_name: str) -> Dict[str, Any]:
        """Handle emergency release command with state reset"""
        if not self.is_connected(device_name):
            return {"status": "error", "message": "Device not connected"}
        
        if device_name in self.device_states:
            state = self.device_states[device_name]
            state.strDanger = "正常"
            # Ensure PLC error states are cleared after emergency release
            state.plc_exception_status = 0
            state.Sys_error_status = 0
            state.plc_conn_err = 0
            # Restore control permission after emergency release if needed
            if state.ctrl_permission == "NONE":
                state.ctrl_permission = "PAD"  # If we were in a state without control, restore it after emergency release
        
        # Wait a moment for device to process the release
        import time
        time.sleep(1)
        
        logger.info(f"Emergency release command for {device_name}")
        
        return {"status": "success", "command": "emergency_release", "device": device_name}
    
    def handle_video_plan_change(self, device_name: str, plan: str) -> Dict[str, Any]:
        """Handle video plan change command"""
        if not self.is_connected(device_name):
            return {"status": "error", "message": "Device not connected"}
        
        logger.info(f"Video plan change for {device_name}: {plan}")
        
        return {"status": "success", "command": "video_plan_change", "device": device_name, "plan": plan}
    
    def handle_client_alive(self, device_name: str) -> Dict[str, Any]:
        """Handle client alive heartbeat"""
        if not self.is_connected(device_name):
            return {"status": "error", "message": "Device not connected"}
        
        logger.info(f"Client alive signal for {device_name}")
        
        return {"status": "success", "device": device_name, "alive": True}
    
    # Joystick Control Methods
    def enable_joystick(self, device_name: str, serial_params: Optional[SerialPortParams] = None) -> bool:
        """Enable joystick control for a device"""
        if not self.is_control_acquired(device_name):
            logger.warning(f"Cannot enable joystick without control for device: {device_name}")
            return False
        
        if serial_params:
            self.serial_params[device_name] = serial_params
        
        # Enable modbus reading for this device
        port_params = self.serial_params[device_name]
        success = self.joystick_modbus_manager.enable_for_device(
            device_name,
            port=port_params.port_name,
            baudrate=port_params.baud_rate,
            parity=port_params.parity,
            data_bits=port_params.data_bits,
            stop_bits=port_params.stop_bits
        )
        
        if success:
            self.joystick_enabled[device_name] = True
            logger.info(f"Enabled joystick control for device: {device_name}")
            
            # Start continuous reading if possible
            self.joystick_modbus_manager.start_continuous_reading(device_name)
        else:
            logger.error(f"Failed to enable joystick modbus reading for device: {device_name}")
        
        return success
    
    def disable_joystick(self, device_name: str) -> bool:
        """Disable joystick control for a device"""
        # Stop continuous reading
        self.joystick_modbus_manager.stop_continuous_reading(device_name)
        
        # Disable modbus reading for this device
        self.joystick_modbus_manager.disable_for_device(device_name)
        
        self.joystick_enabled[device_name] = False
        logger.info(f"Disabled joystick control for device: {device_name}")
        return True
    
    def is_joystick_enabled(self, device_name: str) -> bool:
        """Check if joystick control is enabled for a device"""
        return self.joystick_enabled.get(device_name, False)
    
    def update_joystick_data(self, device_name: str, joystick_data: JoystickData) -> Dict[str, Any]:
        """Process joystick data and convert to vehicle commands"""
        if not self.is_joystick_enabled(device_name):
            return {"status": "error", "message": "Joystick control not enabled"}
        
        if not self.is_control_acquired(device_name):
            return {"status": "error", "message": "Control not acquired"}
        
        # Store the latest joystick data
        self.last_joystick_data[device_name] = joystick_data
        
        # Calculate speeds based on joystick position
        js_params = self.js_driver_params[device_name]
        
        # Normalize joystick values to speed range
        # Convert raw joystick data (0-4095) to speed values
        x_normalized = joystick_data.x * js_params.max_speed / js_params.mac_dac_hw - js_params.max_speed / 2
        y_normalized = joystick_data.y * js_params.max_speed / js_params.mac_dac_hw - js_params.max_speed / 2
        
        # Calculate left and right speeds based on X (steering) and Y (throttle)
        left_speed = int(y_normalized + x_normalized / 2)
        right_speed = int(y_normalized - x_normalized / 2)
        
        # Apply movement unlock, turn start, etc. from button flags
        move_unlock = (joystick_data.button_flags >> 6) & 1  # bit 6
        turn_start = (joystick_data.button_flags >> 0) & 1   # bit 0
        key_fb = (joystick_data.button_flags >> 1) & 1       # bit 1
        turn_on_left_led = (joystick_data.button_flags >> 2) & 1  # bit 2
        turn_on_right_led = (joystick_data.button_flags >> 3) & 1 # bit 3
        
        # Create control parameters
        ctrl_params = {
            "nMoveUnlock": move_unlock,
            "nTurnStart": turn_start,
            "nKey_fb": key_fb,
            "nTurnOnLeftLed": turn_on_left_led,
            "nTurnOnRightLed": turn_on_right_led,
            "nSpeed_Left": left_speed,
            "nSpeed_Right": right_speed
        }
        
        # Apply the control parameters to the device state
        if device_name in self.device_states:
            state = self.device_states[device_name]
            state.lv_speed_left = left_speed
            state.lv_speed_right = right_speed
            state.vehicle_left_running = 1 if abs(left_speed) > 0 else 0
            state.vehicle_right_running = 1 if abs(right_speed) > 0 else 0
        
        logger.info(f"Processed joystick data for {device_name}: left={left_speed}, right={right_speed}")
        
        # Send vehicle movement command
        move_result = self.handle_vehicle_move(device_name, {
            "intVal1": left_speed,
            "intVal2": right_speed,
            "intVal3": move_unlock
        })
        
        # Handle LED commands if needed
        if turn_on_left_led or turn_on_right_led:
            led_ctrl_num = (turn_on_left_led << 0) | ((turn_on_right_led & 1) << 1)
            self.handle_vehicle_led(device_name, {
                "intVal1": led_ctrl_num,
                "intVal2": 0,
                "intVal3": 0
            })
        
        # Handle turning if needed
        if turn_start:
            self.handle_vehicle_turn(device_name, {
                "intVal1": 0,  # direction
                "intVal2": 1,  # start
                "intVal3": 1   # additional param
            })
        else:
            # Stop turning if not active
            self.handle_vehicle_turn(device_name, {
                "intVal1": 0,
                "intVal2": 0,  # stop
                "intVal3": 1
            })
        
        return {
            "status": "success",
            "device": device_name,
            "joystick_data": joystick_data.dict(),
            "calculated_speeds": {"left": left_speed, "right": right_speed},
            "control_params": ctrl_params
        }
    
    def set_js_driver_params(self, device_name: str, params: JSDriverParams) -> bool:
        """Set joystick driver parameters for a device"""
        self.js_driver_params[device_name] = params
        logger.info(f"Updated JS driver params for device: {device_name}, params: {params.dict()}")
        return True
    
    def get_js_driver_params(self, device_name: str) -> Optional[JSDriverParams]:
        """Get joystick driver parameters for a device"""
        return self.js_driver_params.get(device_name)
    
    def get_last_joystick_data(self, device_name: str) -> Optional[JoystickData]:
        """Get last received joystick data for a device"""
        return self.last_joystick_data.get(device_name)
    
    # Handle Control Methods (similar to joystick but could be different input method)
    def enable_handle(self, device_name: str) -> bool:
        """Enable handle control for a device"""
        if not self.is_control_acquired(device_name):
            logger.warning(f"Cannot enable handle without control for device: {device_name}")
            return False
        
        self.handle_enabled[device_name] = True
        logger.info(f"Enabled handle control for device: {device_name}")
        return True
    
    def disable_handle(self, device_name: str) -> bool:
        """Disable handle control for a device"""
        self.handle_enabled[device_name] = False
        logger.info(f"Disabled handle control for device: {device_name}")
        return True
    
    def is_handle_enabled(self, device_name: str) -> bool:
        """Check if handle control is enabled for a device"""
        return self.handle_enabled.get(device_name, False)
    
    def process_handle_input(self, device_name: str, x: int, y: int) -> Dict[str, Any]:
        """Process handle input and convert to vehicle commands"""
        if not self.is_handle_enabled(device_name):
            return {"status": "error", "message": "Handle control not enabled"}
        
        if not self.is_control_acquired(device_name):
            return {"status": "error", "message": "Control not acquired"}
        
        # Similar to joystick processing but may have different sensitivity or parameters
        js_params = self.js_driver_params[device_name]
        
        # Normalize handle values to speed range
        x_normalized = x * js_params.max_speed / js_params.mac_dac_hw - js_params.max_speed / 2
        y_normalized = y * js_params.max_speed / js_params.mac_dac_hw - js_params.max_speed / 2
        
        # Calculate left and right speeds
        left_speed = int(y_normalized + x_normalized / 2)
        right_speed = int(y_normalized - x_normalized / 2)
        
        # Apply to device state
        if device_name in self.device_states:
            state = self.device_states[device_name]
            state.lv_speed_left = left_speed
            state.lv_speed_right = right_speed
            state.vehicle_left_running = 1 if abs(left_speed) > 0 else 0
            state.vehicle_right_running = 1 if abs(right_speed) > 0 else 0
        
        logger.info(f"Processed handle input for {device_name}: left={left_speed}, right={right_speed}")
        
        # Send vehicle movement command
        move_result = self.handle_vehicle_move(device_name, {
            "intVal1": left_speed,
            "intVal2": right_speed,
            "intVal3": 1  # Enable movement
        })
        
        return {
            "status": "success",
            "device": device_name,
            "input_values": {"x": x, "y": y},
            "calculated_speeds": {"left": left_speed, "right": right_speed}
        }
    
    def process_image_message(self, message: str, source_backend_index: int = 0) -> Optional[str]:
        """
        Process image messages through the image processor
        Args:
            message: Raw image message
            source_backend_index: Index of the source backend
        Returns:
            Processed image message or None if failed
        """
        return self.image_processor.process_image_message(message, source_backend_index)
    
    def process_video_plan_change(self, device_name: str, plan: str) -> Optional[Dict[str, Any]]:
        """
        Process video plan change for a device
        Args:
            device_name: Name of the device
            plan: Video plan (front, back, left, right)
        Returns:
            Processing result
        """
        return self.video_processor.process_video_plan_change(device_name, plan)
    
    def get_supported_video_plans(self) -> list:
        """
        Get list of supported video plans
        Returns:
            List of supported video plans
        """
        return self.video_processor.get_supported_plans()

    def process_keyboard_joystick(self, device_name: str, key: str, action: str, intensity: int = 100) -> Dict[str, Any]:
        """Process keyboard input as joystick control"""
        if device_name not in self.devices:
            return {"status": "error", "message": "Device not found"}
        
        if not self.is_control_acquired(device_name):
            return {"status": "error", "message": "Control not acquired for device"}
        
        # Get current keyboard joystick state
        kb_state = self.keyboard_joystick_state[device_name]
        
        # Process keyboard input
        step_size = int(4095 * intensity / 100 / 10)  # Convert intensity to movement step
        
        if action == 'press':
            if key == 'arrowup' or key == 'w':
                kb_state['y'] = max(0, kb_state['y'] - step_size)
            elif key == 'arrowdown' or key == 's':
                kb_state['y'] = min(4095, kb_state['y'] + step_size)
            elif key == 'arrowleft' or key == 'a':
                kb_state['x'] = max(0, kb_state['x'] - step_size)
            elif key == 'arrowright' or key == 'd':
                kb_state['x'] = min(4095, kb_state['x'] + step_size)
            elif key == 'space':
                kb_state['button_flags'] |= 1  # Set first button flag
            elif key == 'shift':
                kb_state['button_flags'] |= 2  # Set second button flag
            elif key.startswith('button'):  # For custom button presses
                button_num = int(key.replace('button', ''))
                kb_state['button_flags'] |= (1 << button_num)
        elif action == 'release':
            if key == 'space':
                kb_state['button_flags'] &= ~1  # Clear first button flag
            elif key == 'shift':
                kb_state['button_flags'] &= ~2  # Clear second button flag
            elif key.startswith('button'):
                button_num = int(key.replace('button', ''))
                kb_state['button_flags'] &= ~(1 << button_num)
        
        # Update the device state based on keyboard joystick
        if device_name in self.device_states:
            state = self.device_states[device_name]
            # Convert keyboard joystick position to vehicle controls
            state.lv_speed_left = int((kb_state['y'] - 2048) / 2)  # Adjust based on Y position
            state.lv_speed_right = int((kb_state['y'] - 2048) / 2)  # Adjust based on Y position
            # Differential steering based on X position
            differential = int((kb_state['x'] - 2048) / 4)
            state.lv_speed_left += differential
            state.lv_speed_right -= differential
            
            # Update running status based on speed
            state.vehicle_left_running = 1 if abs(state.lv_speed_left) > 10 else 0
            state.vehicle_right_running = 1 if abs(state.lv_speed_right) > 10 else 0
        
        logger.info(f"Processed keyboard joystick for {device_name}: X={kb_state['x']}, Y={kb_state['y']}, Buttons=0x{kb_state['button_flags']:04X}")
        
        # Trigger joystick data processing similar to real joystick
        joystick_data = JoystickData(
            x=kb_state['x'],
            y=kb_state['y'],
            button_flags=kb_state['button_flags']
        )
        
        # Process using the same logic as real joystick
        result = self.update_joystick_data(device_name, joystick_data)
        
        return {
            "status": "success",
            "device": device_name,
            "keyboard_joystick_state": kb_state,
            "joystick_processing_result": result
        }
    
    def get_keyboard_joystick_state(self, device_name: str) -> Optional[Dict[str, int]]:
        """Get current keyboard joystick state for a device"""
        return self.keyboard_joystick_state.get(device_name)

# Global device manager instance
device_manager = DeviceConnectionManager()