"""
Modbus Joystick Simulator for Testing

This module provides a simulator for a joystick device that communicates using Modbus protocol over serial port.
It's designed to work with the existing JoystickModbusReader in the system.
"""

import time
import threading
import random
from typing import Dict, Optional, Callable
import logging

logger = logging.getLogger(__name__)


class ModbusJoystickSimulator:
    """
    A Modbus joystick simulator that mimics a physical joystick device.
    This simulator maintains internal state for X/Y coordinates and button flags,
    and can be queried by the existing JoystickModbusReader.
    """
    
    def __init__(self, initial_x: int = 2048, initial_y: int = 2048):
        """
        Initialize the joystick simulator
        
        Args:
            initial_x: Initial X position (0-4095)
            initial_y: Initial Y position (0-4095)
        """
        self.x_position = max(0, min(4095, initial_x))
        self.y_position = max(0, min(4095, initial_y))
        self.button_flags = 0   # Button states as bit flags
        self._lock = threading.Lock()
        self._callbacks = []    # Callbacks for state changes
        self._running = False
        self._auto_movement_thread = None
    
    def update_joystick_state(self, x: Optional[int] = None, y: Optional[int] = None, button_flags: Optional[int] = None):
        """
        Update the joystick state
        
        Args:
            x: X position (0-4095), where 0 is left, 2048 is center, 4095 is right
            y: Y position (0-4095), where 0 is bottom, 2048 is center, 4095 is top
            button_flags: Button states as bit flags
        """
        with self._lock:
            if x is not None:
                self.x_position = max(0, min(4095, int(x)))
            if y is not None:
                self.y_position = max(0, min(4095, int(y)))
            if button_flags is not None:
                self.button_flags = int(button_flags) & 0xFFFF
            
            # Call any registered callbacks
            state = self.get_joystick_state()
            for callback in self._callbacks:
                try:
                    callback(state)
                except Exception as e:
                    logger.error(f"Error in joystick state callback: {e}")
    
    def get_joystick_state(self) -> Dict[str, int]:
        """Get the current joystick state"""
        with self._lock:
            return {
                'x': self.x_position,
                'y': self.y_position,
                'button_flags': self.button_flags
            }
    
    def register_state_callback(self, callback: Callable[[Dict[str, int]], None]):
        """Register a callback to be called when joystick state changes"""
        self._callbacks.append(callback)
    
    def simulate_joystick_data(self) -> Dict[str, int]:
        """
        Simulate reading data from the joystick device in the same format
        as the real JoystickModbusReader.read_joystick_data() method
        """
        state = self.get_joystick_state()
        
        # Create the same response format as the real Modbus reader
        # Based on the original implementation in joystick_modbus.py
        return {
            'x': state['x'],
            'y': state['y'],
            'button_flags': state['button_flags'],
            'raw_registers': self._get_raw_registers(),  # Simulated raw register values
            'timestamp': time.time()
        }
    
    def _get_raw_registers(self) -> list:
        """
        Get simulated raw register values in the same format as real Modbus device
        Based on the original C++ implementation register mapping:
        - Address 7,8: Button flags (high byte, low byte)
        - Address 9,10: X position (high byte, low byte)
        - Address 11,12: Y position (high byte, low byte)
        """
        state = self.get_joystick_state()
        
        # Create 20 registers worth of data (as expected by the original code)
        registers = [0] * 20
        
        # Set the important registers
        x_high = (state['x'] >> 8) & 0xFF
        x_low = state['x'] & 0xFF
        y_high = (state['y'] >> 8) & 0xFF
        y_low = state['y'] & 0xFF
        btn_high = (state['button_flags'] >> 8) & 0xFF
        btn_low = state['button_flags'] & 0xFF
        
        registers[7] = btn_high  # Button high byte
        registers[8] = btn_low   # Button low byte
        registers[9] = x_high    # X high byte
        registers[10] = x_low    # X low byte
        registers[11] = y_high   # Y high byte
        registers[12] = y_low    # Y low byte
        
        return registers
    
    def start_auto_movement(self, interval: float = 0.1):
        """
        Start automatic movement simulation
        
        Args:
            interval: Time interval between position updates in seconds
        """
        if self._running:
            return
        
        self._running = True
        
        def movement_loop():
            while self._running:
                # Simulate slight random movement around center
                center_x, center_y = 2048, 2048
                variation = 50  # Small random variation
                
                new_x = center_x + random.randint(-variation, variation)
                new_y = center_y + random.randint(-variation, variation)
                
                # Occasionally press a button randomly
                if random.random() < 0.1:  # 10% chance per interval
                    new_btn = random.randint(0, 0xFFFF)
                    self.update_joystick_state(x=new_x, y=new_y, button_flags=new_btn)
                else:
                    self.update_joystick_state(x=new_x, y=new_y)
                
                time.sleep(interval)
        
        self._auto_movement_thread = threading.Thread(target=movement_loop, daemon=True)
        self._auto_movement_thread.start()
        logger.info("Auto movement simulation started")
    
    def stop_auto_movement(self):
        """Stop automatic movement simulation"""
        self._running = False
        if self._auto_movement_thread:
            self._auto_movement_thread.join(timeout=1.0)
        logger.info("Auto movement simulation stopped")


def create_test_with_existing_reader():
    """
    Function to demonstrate integration with existing JoystickModbusReader
    """
    try:
        # Try to import the existing joystick reader
        from .joystick_modbus import JoystickModbusReader
        import unittest.mock as mock
        
        print("Creating simulator integrated with existing JoystickModbusReader...")
        
        # Create the simulator
        simulator = ModbusJoystickSimulator()
        
        # Create a mock for the Modbus client to return simulated data
        mock_client = mock.Mock()
        mock_client.connect.return_value = True
        
        # Mock the read_holding_registers method to return simulated data
        def mock_read_holding_registers(address, count, slave):
            # Get current simulated register values
            registers = simulator._get_raw_registers()
            # Return only the requested portion
            start_idx = address
            end_idx = min(start_idx + count, len(registers))
            selected_registers = registers[start_idx:end_idx]
            # Pad with zeros if needed
            while len(selected_registers) < count:
                selected_registers.append(0)
            
            # Create a mock result object
            result = mock.Mock()
            result.isError.return_value = False
            result.registers = selected_registers
            return result
        
        mock_client.read_holding_registers.side_effect = mock_read_holding_registers
        
        # Create the reader
        reader = JoystickModbusReader()
        
        # Replace the client with our mock
        reader.client = mock_client
        reader.is_connected = True  # Pretend we're connected
        
        print("Successfully created integrated simulator!")
        print("You can now use the reader.read_joystick_data() method to get simulated data.")
        
        # Test reading some data
        print("\nTesting simulated data reading...")
        for i in range(3):
            data = reader.read_joystick_data()
            if data:
                print(f"Read {i+1}: X={data['x']}, Y={data['y']}, Buttons=0x{data['button_flags']:04X}")
            
            # Update simulator position slightly
            simulator.update_joystick_state(
                x=simulator.x_position + random.randint(-100, 100),
                y=simulator.y_position + random.randint(-100, 100)
            )
            time.sleep(0.5)
        
        return reader, simulator
        
    except ImportError as e:
        print(f"Could not import existing JoystickModbusReader: {e}")
        print("Using standalone simulator...")
        return None, ModbusJoystickSimulator()


def main():
    """Main entry point for the simulator"""
    print("Modbus Joystick Simulator")
    print("=" * 30)
    
    print("\nOption 1: Test with existing JoystickModbusReader (if available)")
    reader, simulator = create_test_with_existing_reader()
    
    if reader is None:
        # Use standalone simulator
        print("\nOption 2: Standalone simulation")
        simulator = ModbusJoystickSimulator()
        
        print("\nStarting auto movement simulation...")
        simulator.start_auto_movement(interval=0.5)
        
        print("\nMonitoring simulated joystick data for 10 seconds...")
        for i in range(10):
            data = simulator.simulate_joystick_data()
            print(f"Time {i+1}: X={data['x']}, Y={data['y']}, Buttons=0x{data['button_flags']:04X}")
            time.sleep(1)
        
        simulator.stop_auto_movement()
        
        print("\nInteractive mode - manually control the joystick:")
        print("Commands: w/s (Y axis), a/d (X axis), b/n (buttons), q (quit)")
        
        try:
            while True:
                cmd = input("Command: ").strip().lower()
                
                if cmd == 'q':
                    break
                elif cmd == 'w':
                    current = simulator.get_joystick_state()
                    simulator.update_joystick_state(y=min(4095, current['y'] + 200))
                    print(f"Y moved up: {simulator.get_joystick_state()}")
                elif cmd == 's':
                    current = simulator.get_joystick_state()
                    simulator.update_joystick_state(y=max(0, current['y'] - 200))
                    print(f"Y moved down: {simulator.get_joystick_state()}")
                elif cmd == 'a':
                    current = simulator.get_joystick_state()
                    simulator.update_joystick_state(x=max(0, current['x'] - 200))
                    print(f"X moved left: {simulator.get_joystick_state()}")
                elif cmd == 'd':
                    current = simulator.get_joystick_state()
                    simulator.update_joystick_state(x=min(4095, current['x'] + 200))
                    print(f"X moved right: {simulator.get_joystick_state()}")
                elif cmd == 'b':
                    current = simulator.get_joystick_state()
                    simulator.update_joystick_state(button_flags=current['button_flags'] | 1)
                    print(f"Button pressed: {simulator.get_joystick_state()}")
                elif cmd == 'n':
                    current = simulator.get_joystick_state()
                    simulator.update_joystick_state(button_flags=current['button_flags'] & ~1)
                    print(f"Button released: {simulator.get_joystick_state()}")
                else:
                    print("Invalid command. Use w/s/a/d/b/n/q")
        except KeyboardInterrupt:
            print("\nExiting...")
    
    print("\nSimulator finished.")


if __name__ == "__main__":
    main()