"""
Script to simulate device data updates for testing WebSocket functionality
"""
import zmq
import time


def simulate_device_data():
    """Simulate sending device data to the PUB socket"""
    context = zmq.Context()
    
    # Create a publisher socket to mimic device data
    pub_socket = context.socket(zmq.PUB)
    pub_socket.bind("tcp://*:6556")  # Using the same port as in config
    
    print("Starting device data simulator on tcp://*:6556...")
    print("This will send simulated device data every 2 seconds.")
    
    try:
        counter = 0
        while True:
            # Simulate device data similar to the example provided by the user
            device_data = {
                "head_id": "Truck",
                "msg_id": "DeviceStateUpdate",
                "src": "Device",
                "result": 0,
                "context": "",
                "serial": str(counter),
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "token": "mmc",
                "content": {
                    "devtype": "truck",
                    "vehicle_left_running": 0,
                    "vehicle_right_running": 0,
                    "vehicle_vel_left": 0,
                    "vehicle_vel_right": 0,
                    "lv_speed_left": 10 + counter,  # Incrementing to see changes
                    "lv_speed_right": 10 + counter,  # Incrementing to see changes
                    "alarm_info1": 2,
                    "alarm_info2": 128,
                    "plc_exception_status": 0,
                    "strDanger": "正常" if counter % 4 != 3 else "异常",  # Alternate danger state
                    "strLeftTurn": "正常",
                    "strRightTurn": "正常",
                    "ctrl_permission": "NONE",
                    "remote_ctrl_mode": None,
                    "Sys_error_status": 1 if counter % 4 == 3 else 0,  # Set error status periodically
                    "lv_speed_left_sw": 0,
                    "lv_speed_right_sw": 0,
                    "nMoveUnlock": None,
                    "nTurnStart": None,
                    "nKey_fb": None,
                    "nTurnOnLeftLed": None,
                    "nTurnOnRightLed": None,
                    "nSpeed_Left": None,
                    "nSpeed_Right": None,
                    "AutoRunning": 0,
                    "cageswaplock": None,
                    "cage swaplock_id": None,
                    "ctr_mod_auto": 0,
                    "ctr_mod_local": 0,
                    "ctr_mod_manual": 0,
                    "ctr_mod_remote": 0,
                    "ctr_on_state": 0,
                    "current_process": "TBD",
                    "current_scene": "NONE",
                    "dispstatus": "idle",
                    "engineRpm": 0,
                    "epsg32645_x": 548968.1,
                    "epsg32645_y": 4938750.0,
                    "epsg32645_z": 0.0,
                    "fuelLevel": 0,
                    "gps4326_lat": 0.0,
                    "gps4326_lon": 0.0,
                    "gps4326_alt": 0.0,
                    "gps4538_x": 0.0,
                    "gps4538_y": 0.0,
                    "gps4538_z": 0.0,
                    "gps_valid": 1,
                    "hydraulicOilTemp": 0,
                    "pitch": 0.0,
                    "plcCheckData": None,
                    "plcCtrlMode": 0,
                    "plc_conn_err": 1,
                    "plc_hard_stop_states": 1,
                    "plc_set_speed_left": 0,
                    "plc_set_speed_right": 0,
                    "rawplc": None,
                    "roll": 0.0,
                    "sensor_pump_leftbackward": 0,
                    "sensor_pump_leftforward": 0,
                    "sensor_pump_rightbackward": 0,
                    "sensor_pump_rightforward": 0,
                    "task_devname": "",
                    "task_id": "",
                    "task_info": "",
                    "task_msg": "",
                    "task_name": "",
                    "task_pathtype": "",
                    "task_status": "",
                    "task_type": "",
                    "vehicle_left_status": -1,
                    "vehicle_left_torque": 10,
                    "vehicle_pos_left": 0.0,
                    "vehicle_pos_right": 0.0,
                    "vehicle_right_status": -1,
                    "vehicle_right_torque": 10,
                    "vel_pitch": 0.0,
                    "vel_roll": 0.0,
                    "vel_x": 0.0,
                    "vel_y": 0.0,
                    "vel_z": 0.0,
                    "vel_yaw": 0.0,
                    "yaw": 0.0
                }
            }
            
            # Send the data
            pub_socket.send_json(device_data)
            print(f"Sent simulated device data #{counter}: lv_speed_left={10 + counter}, lv_speed_right={10 + counter}, Sys_error_status={1 if counter % 4 == 3 else 0}")
            
            counter += 1
            time.sleep(2)  # Send data every 2 seconds
            
    except KeyboardInterrupt:
        print("\nStopping simulator...")
    finally:
        pub_socket.close()
        context.term()

if __name__ == "__main__":
    simulate_device_data()