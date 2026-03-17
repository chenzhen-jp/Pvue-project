# coding=utf-8
"""设备数据模型定义"""

from typing import Optional
from pydantic import BaseModel
from dataclasses import dataclass

@dataclass
class DeviceState:
    """设备状态数据类"""
    # 基本信息
    devtype: Optional[str] = None
    device_id: Optional[int] = None
    device_name: Optional[str] = None
    
    # 运行状态
    vehicle_left_running: Optional[int] = None
    vehicle_right_running: Optional[int] = None
    vehicle_vel_left: Optional[int] = None
    vehicle_vel_right: Optional[int] = None
    lv_speed_left: Optional[int] = None
    lv_speed_right: Optional[int] = None
    
    # 报警信息
    alarm_info1: Optional[int] = None
    alarm_info2: Optional[int] = None
    plc_driving_err: Optional[int] = None  # PLC 驱动错误状态 (0=正常，1=异常)
    strDanger: Optional[str] = None
    strLeftTurn: Optional[str] = None
    strRightTurn: Optional[str] = None
    
    # 控制权限
    ctrl_permission: Optional[str] = None  # RMT, PAD, PLC
    remote_ctrl_mode: Optional[str] = None
    
    # 自动运行状态
    AutoRunning: Optional[int] = None
    dispstatus: Optional[str] = None
    ctr_mod_remote: Optional[str] = None
    
    # GPS 信息
    gps4326_lat: Optional[float] = None
    gps4326_lon: Optional[float] = None
    gps4326_alt: Optional[float] = None
    
    # 其他状态
    engineRpm: Optional[int] = None
    fuelLevel: Optional[int] = None
    hydraulicOilTemp: Optional[int] = None
    
    # 扩展状态字段（与 remote_ctrl_api 保持一致）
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
    cageswaplock: Optional[str] = None
    cageswaplock_id: Optional[str] = None
    ctr_mod_auto: Optional[int] = None
    ctr_mod_local: Optional[int] = None
    ctr_mod_manual: Optional[int] = None
    ctr_on_state: Optional[int] = None
    current_process: Optional[str] = None
    current_scene: Optional[str] = None
    epsg32645_x: Optional[float] = None
    epsg32645_y: Optional[float] = None
    epsg32645_z: Optional[float] = None
    gps4538_x: Optional[float] = None
    gps4538_y: Optional[float] = None
    gps4538_z: Optional[float] = None
    gps_valid: Optional[int] = None
    pitch: Optional[float] = None
    plcCheckData: Optional[str] = None
    plcCtrlMode: Optional[int] = None
    plc_conn_err: Optional[int] = None
    plc_hard_stop_states: Optional[int] = None
    plc_set_speed_left: Optional[int] = None
    plc_set_speed_right: Optional[int] = None
    rawplc: Optional[dict] = None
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

class DeviceRequest(BaseModel):
    """设备请求模型"""
    deviceName: str

class DeviceSelectRequest(BaseModel):
    """设备选择请求模型"""
    deviceName: str

class ControlRequest(BaseModel):
    """控制请求基类"""
    deviceName: str

class MoveRequest(ControlRequest):
    """移动控制请求"""
    direction: str  # forward, backward, left, right, forward_left, forward_right, backward_left, backward_right
    speed: Optional[int] = None
    left_speed: Optional[int] = None
    right_speed: Optional[int] = None

class TurnRequest(ControlRequest):
    """转向控制请求"""
    direction: str  # left, right
    angle: Optional[int] = None

class EmergencyRequest(ControlRequest):
    """急停请求"""
    action: str  # stop, release

class StopRequest(ControlRequest):
    """停止请求"""
    pass  # 不需要额外参数

class ControlPermissionRequest(ControlRequest):
    """控制权限请求"""
    action: str  # acquire, release

class ModbusWriteRequest(ControlRequest):
    """Modbus写入请求"""
    register_type: str  # coil, holding_register
    address: int
    value: int
    count: Optional[int] = 1  # 用于多个寄存器写入