"""Modbus Serial Reader for Joystick Data"""

import serial
import time
from pymodbus.client import ModbusSerialClient
from typing import Optional, Dict, Any
from threading import Thread, Event
import logging

logger = logging.getLogger(__name__)

class JoystickModbusReader:
    """Reads joystick data from serial port using Modbus protocol"""
    
    def __init__(self, port: str = 'COM1', baudrate: int = 9600, parity: str = 'N', 
                 data_bits: int = 8, stop_bits: int = 1, timeout: int = 1):
        """
        Initialize the Modbus serial reader
        
        Args:
            port: Serial port name (e.g., 'COM1', '/dev/ttyUSB0')
            baudrate: Communication baud rate
            parity: Parity setting ('N', 'E', 'O')
            data_bits: Number of data bits
            stop_bits: Number of stop bits
            timeout: Communication timeout in seconds
        """
        self.port = port
        self.baudrate = baudrate
        self.parity = parity
        self.data_bits = data_bits
        self.stop_bits = stop_bits
        self.timeout = timeout
        self.client = None
        self.is_connected = False
        self._stop_event = Event()
        self._thread = None
        
    def connect(self) -> bool:
        """Connect to the serial port"""
        try:
            self.client = ModbusSerialClient(
                method='rtu',
                port=self.port,
                baudrate=self.baudrate,
                parity=self.parity,
                stopbits=self.stop_bits,
                bytesize=self.data_bits,
                timeout=self.timeout
            )
            
            connected = self.client.connect()
            if connected:
                self.is_connected = True
                logger.info(f"Successfully connected to joystick via {self.port}")
            else:
                logger.error(f"Failed to connect to joystick via {self.port}")
                
            return connected
            
        except Exception as e:
            logger.error(f"Error connecting to joystick: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the serial port"""
        if self.client:
            self.client.close()
            self.is_connected = False
            logger.info("Disconnected from joystick")
    
    def read_joystick_data(self) -> Optional[Dict[str, Any]]:
        """
        Read joystick data from Modbus registers
        
        Returns:
            Dictionary containing joystick data or None if error
        """
        if not self.is_connected or not self.client:
            logger.warning("Not connected to joystick")
            return None
        
        try:
            # Read 20 holding registers starting from address 0
            # This matches the original C++ implementation
            result = self.client.read_holding_registers(address=0, count=20, slave=1)
            
            if result.isError():
                logger.error(f"Modbus error reading registers: {result}")
                return None
            
            registers = result.registers
            
            # Parse the data according to the original C++ protocol
            # X axis: register 9 and 10 (high byte + low byte)
            # Y axis: register 11 and 12 (high byte + low byte) 
            # Function buttons: register 7 and 8 (high byte + low byte)
            
            if len(registers) >= 20:
                # Raw values from Modbus registers
                x_raw = registers[9]  # X coordinate (high byte)
                y_raw = registers[10]  # Y coordinate (low byte) 
                f_raw = registers[7]  # Function buttons (high byte)
                
                # According to original C++ code, the values are combined differently
                # Let's reconstruct based on the original algorithm
                x_value = (registers[9] << 8) | registers[10]  # Combine high and low bytes
                y_value = (registers[11] << 8) | registers[12]  # Combine high and low bytes
                f_value = (registers[7] << 8) | registers[8]   # Button flags
                
                return {
                    'x': x_value,
                    'y': y_value,
                    'button_flags': f_value,
                    'raw_registers': registers[:20],
                    'timestamp': time.time()
                }
            else:
                logger.error("Insufficient registers returned")
                return None
                
        except Exception as e:
            logger.error(f"Error reading joystick data: {e}")
            return None
    
    def start_continuous_reading(self, callback_func, interval: float = 0.05):
        """
        Start continuous reading in a separate thread
        
        Args:
            callback_func: Function to call with each read result
            interval: Time interval between reads in seconds
        """
        if self._thread and self._thread.is_alive():
            logger.warning("Continuous reading already running")
            return
        
        self._stop_event.clear()
        
        def reading_loop():
            while not self._stop_event.is_set():
                if self.is_connected:
                    data = self.read_joystick_data()
                    if data:
                        try:
                            callback_func(data)
                        except Exception as e:
                            logger.error(f"Error in callback function: {e}")
                
                time.sleep(interval)
        
        self._thread = Thread(target=reading_loop, daemon=True)
        self._thread.start()
        logger.info("Started continuous joystick reading")
    
    def stop_continuous_reading(self):
        """Stop continuous reading"""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.0)
        logger.info("Stopped continuous joystick reading")


class JoystickDataManager:
    """Manages joystick data from Modbus reader and integrates with device manager"""
    
    def __init__(self, device_manager):
        self.device_manager = device_manager
        self.modbus_reader = None
        self.current_joystick_data = {}
        self.enabled_devices = set()
        
        # Add support for keyboard joystick data
        self.keyboard_joystick_data = {}
    
    def initialize_modbus_reader(self, port: str = 'COM1', **kwargs) -> bool:
        """Initialize the Modbus reader"""
        self.modbus_reader = JoystickModbusReader(port=port, **kwargs)
        return self.modbus_reader.connect()
    
    def enable_for_device(self, device_name: str, port: str = 'COM1', **kwargs) -> bool:
        """Enable Modbus reading for a specific device"""
        if device_name not in self.enabled_devices:
            if not self.modbus_reader:
                if not self.initialize_modbus_reader(port, **kwargs):
                    return False
            
            self.enabled_devices.add(device_name)
            logger.info(f"Enabled Modbus joystick reading for device: {device_name}")
            return True
        return True
    
    def disable_for_device(self, device_name: str) -> bool:
        """Disable Modbus reading for a specific device"""
        if device_name in self.enabled_devices:
            self.enabled_devices.discard(device_name)
            logger.info(f"Disabled Modbus joystick reading for device: {device_name}")
            
            # If no devices are enabled, disconnect the reader
            if not self.enabled_devices and self.modbus_reader:
                self.modbus_reader.disconnect()
                self.modbus_reader = None
            return True
        return False
    
    def process_joystick_data(self, device_name: str, data: Dict[str, Any]):
        """Process joystick data and update device state"""
        if device_name in self.enabled_devices and self.device_manager.is_control_acquired(device_name):
            # Update current data
            self.current_joystick_data[device_name] = data
            
            # Process the data using the same algorithm as the original C++
            result = self.device_manager.update_joystick_data(
                device_name, 
                joystick_data=self.device_manager.JoystickData(
                    x=data['x'],
                    y=data['y'], 
                    button_flags=data['button_flags']
                )
            )
            
            logger.info(f"Processed joystick data for {device_name}: {result}")
            return result
        else:
            logger.debug(f"Ignoring joystick data for {device_name} (not enabled or no control)")
            return None
    
    # Add method to process keyboard joystick data
    def process_keyboard_joystick_data(self, device_name: str, data: Dict[str, Any]):
        """Process keyboard joystick data and update device state"""
        # Store keyboard data
        self.keyboard_joystick_data[device_name] = data
        
        # Process the data using the same algorithm as the original joystick
        result = self.device_manager.update_joystick_data(
            device_name, 
            joystick_data=self.device_manager.JoystickData(
                x=data['x'],
                y=data['y'], 
                button_flags=data.get('button_flags', 0)
            )
        )
        
        logger.info(f"Processed keyboard joystick data for {device_name}: {result}")
        return result
    
    def start_continuous_reading(self, device_name: str, callback_interval: float = 0.05):
        """Start continuous reading for a device"""
        if self.modbus_reader and device_name in self.enabled_devices:
            def callback(data):
                self.process_joystick_data(device_name, data)
            
            self.modbus_reader.start_continuous_reading(callback, callback_interval)
            return True
        return False
    
    def stop_continuous_reading(self, device_name: str):
        """Stop continuous reading for a device"""
        if self.modbus_reader:
            self.modbus_reader.stop_continuous_reading()
            return True
        return False
    
    def get_current_joystick_data(self, device_name: str) -> Optional[Dict[str, Any]]:
        """Get the most recent joystick data for a device"""
        return self.current_joystick_data.get(device_name)
    
    def get_current_keyboard_joystick_data(self, device_name: str) -> Optional[Dict[str, Any]]:
        """Get the most recent keyboard joystick data for a device"""
        return self.keyboard_joystick_data.get(device_name)


# Global instance
joystick_data_manager = None