# coding=utf-8
"""控制相关 API 路由"""

from fastapi import APIRouter
from pydantic import BaseModel
import logging
import asyncio
from core.device_manager import device_manager
from core.zmq_communicator import zmq_communicator
from core.modbus_controller import modbus_controller
from config import DEVICE_ID_MAPPING
from models.device_models import (
    ControlPermissionRequest, 
    MoveRequest, 
    TurnRequest, 
    EmergencyRequest,
    StopRequest,
    ModbusWriteRequest
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)  # 显式设置日志级别为 DEBUG
router = APIRouter(prefix="/control", tags=["设备控制"])

# 设备请求模型
class DeviceRequest(BaseModel):
    """设备请求"""
    deviceName: str

class JoystickEnableRequest(BaseModel):
    """手柄启用请求"""
    port: str = 'COM4'
    baudrate: int = 115200

class JoystickControlRequest(BaseModel):
    """手柄控制请求"""
    deviceName: str
    port: str = 'COM4'
    baudrate: int = 115200
    maxSpeed: int = 3450
    deadZone: float = 0.1

class JoystickAxisRequest(BaseModel):
    """手柄轴数据请求"""
    axis: str  # X, Y, Z, R

@router.post("/permission")
async def control_permission(request: ControlPermissionRequest):
    """控制权限管理（兼容旧接口）"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    if request.action == "acquire":
        result = await device_manager.acquire_control(device_name)
    elif request.action == "release":
        result = await device_manager.release_control(device_name)
    else:
        return {"status": "error", "message": f"无效的操作：{request.action}"}
    
    return result

@router.post("/acquire")
async def acquire_control(request: DeviceRequest):
    """获取控制权（新接口） - 对应 EVT_RMTCTRLMODE_ENABLE"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查设备连接状态
    if not device_manager.is_device_connected(device_name):
        return {"status": "error", "message": f"设备未连接：{device_name}"}
    
    # 实现状态重置机制：先释放再获取
    logger.info(f"准备获取 {device_name} 的控制权（远摇 RMT 模式），执行状态重置")
    
    # 如果已获取控制权，先释放以清除锁定状态
    if device_manager.is_control_acquired(device_name):
        logger.info(f"检测到已获取控制权，先释放再重新获取：{device_name}")
        await device_manager.release_control(device_name)
        zmq_communicator.send_command(device_name, "RELEASE_CTRL", {
            "ctrl_mode": "remote",
            "request_type": "release"
        })
        await asyncio.sleep(2)  # 等待设备处理释放命令
    
    # 获取控制权
    result = await device_manager.acquire_control(device_name)
    
    if result.get("status") == "success":
        # 发送命令到实际设备 - 使用与设备端 C++ 代码兼容的命令
        # ACQUIRE_CTRL 对应 EVT_RMTCTRLMODE_ENABLE
        command_result = zmq_communicator.send_command(device_name, "ACQUIRE_CTRL", {
            "ctrl_mode": "remote",
            "request_type": "acquire"
        })
        
        # 如果命令超时（常见于仿真环境），仍然返回成功，因为本地状态已更新
        if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
            logger.warning(f"命令 ACQUIRE_CTRL 超时：{device_name}，但控制权已在本地获取")
            return {"status": "success", "message": f"控制权获取成功：{device_name}", "device": device_name}
        
        return command_result
    else:
        return result

@router.post("/release")
async def release_control(request: DeviceRequest):
    """释放控制权（新接口） - 对应 EVT_RMTCTRLMODE_DISABLE"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查设备连接状态
    if not device_manager.is_device_connected(device_name):
        return {"status": "error", "message": f"设备未连接：{device_name}"}
    
    logger.info(f"准备释放 {device_name} 的控制权")
    
    # 释放控制权
    result = await device_manager.release_control(device_name)
    
    if result.get("status") == "success":
        # 发送命令到实际设备 - 使用与设备端 C++ 代码兼容的命令
        # RELEASE_CTRL 对应 EVT_RMTCTRLMODE_DISABLE
        command_result = zmq_communicator.send_command(device_name, "RELEASE_CTRL", {
            "ctrl_mode": "remote",
            "request_type": "release"
        })
        
        # 如果命令超时（常见于仿真环境），仍然返回成功，因为本地状态已更新
        if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
            logger.warning(f"命令 RELEASE_CTRL 超时：{device_name}，但控制权已在本地释放")
            return {"status": "success", "message": f"控制权释放成功：{device_name}", "device": device_name}
        
        return command_result
    else:
        return result

@router.post("/move")
async def move_control(request: MoveRequest):
    """移动控制 - 使用设备端兼容的指令格式"""
    request.speed = 3450
    logger.info(f"[API] 收到移动控制请求：device={request.deviceName}, direction={request.direction}, speed={request.speed}")
    
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查控制权限
    if not device_manager.is_control_acquired(device_name):
        logger.error(f"[API] 未获取控制权：{device_name}")
        return {"status": "error", "message": f"未获取控制权：{device_name}"}
    
    # 准备移动参数 - 转换为设备端期望的格式
    params = {}
    
    # 根据方向设置左右速度
    if request.left_speed is not None and request.right_speed is not None:
        # 直接使用左右速度
        params["left_speed"] = request.left_speed
        params["right_speed"] = request.right_speed
    elif request.speed is not None:
        # 单一速度值，根据方向分配
        direction_speed_map = {
            "forward": (request.speed, request.speed),
            "backward": (-request.speed, -request.speed),
            "left": (0, request.speed),
            "right": (request.speed, 0),
            "forward_left": (request.speed, request.speed * 0.8),
            "forward_right": (request.speed * 0.8, request.speed),
            "backward_left": (-request.speed, -request.speed * 0.8),
            "backward_right": (-request.speed * 0.8, -request.speed)
        }
        left_spd, right_spd = direction_speed_map.get(request.direction, (request.speed, request.speed))
        params["left_speed"] = left_spd
        params["right_speed"] = right_spd
    
    # 映射方向到具体命令 - 使用与设备端 C++ 代码兼容的命令
    direction_mapping = {
        "forward": "VEHICLE_MOVE_CHK",
        "backward": "VEHICLE_MOVE_CHK", 
        "left": "VEHICLE_MOVE_CHK",
        "right": "VEHICLE_MOVE_CHK",
        "forward_left": "VEHICLE_MOVE_CHK",
        "forward_right": "VEHICLE_MOVE_CHK",
        "backward_left": "VEHICLE_MOVE_CHK",
        "backward_right": "VEHICLE_MOVE_CHK"
    }
    
    command = direction_mapping.get(request.direction)
    if not command:
        logger.error(f"[API] 无效的方向：{request.direction}")
        return {"status": "error", "message": f"无效的方向：{request.direction}"}
    
    logger.info(f"[API] 准备发送指令到 ZMQ: device={device_name}, command={command}, params={params}")
    result = zmq_communicator.send_command(device_name, command, params)
    logger.info(f"[API] ZMQ 返回结果：{result}")
    
    # 下发移动指令时，同时下发心跳事件
    logger.info(f"[API] 下发移动指令时，同时下发心跳事件：device={device_name}")
    zmq_communicator.send_command(device_name, "CLIENT_ALIVE", {})
    
    return result

@router.post("/stop")
async def stop_vehicle(request: StopRequest):
    """停止大车移动"""
    logger.info(f"[API] 收到停止控制请求：device={request.deviceName}")
    
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查设备连接状态
    if not device_manager.is_device_connected(device_name):
       return {"status": "error", "message": f"设备未连接：{device_name}"}
    
    # 发送停止指令 - 使用与设备端 C++ 代码兼容的命令
    logger.info(f"[API] 准备发送指令到 ZMQ: device={device_name}, command=VEHICLE_STOP")
    result = zmq_communicator.send_command(device_name, "VEHICLE_STOP", {})
    logger.info(f"[API] ZMQ 返回结果：{result}")
    return result

@router.post("/turn")
async def turn_control(request: TurnRequest):
    """转向控制"""
    logger.info(f"[API] 收到转向控制请求：device={request.deviceName}, direction={request.direction}")
    
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查控制权限
    if not device_manager.is_control_acquired(device_name):
        logger.error(f"[API] 未获取控制权：{device_name}")
        return {"status": "error", "message": f"未获取控制权：{device_name}"}
    
    # 准备转向参数
    params = {}
    if request.angle is not None:
        params["angle"] = request.angle
    
    # 映射方向到具体命令
    direction_mapping = {
        "left": "TURN_LEFT",
        "right": "TURN_RIGHT"
    }
    
    command = direction_mapping.get(request.direction)
    if not command:
        logger.error(f"[API] 无效的方向：{request.direction}")
        return {"status": "error", "message": f"无效的方向：{request.direction}"}
    
    logger.info(f"[API] 准备发送指令到 ZMQ: device={device_name}, command={command}, params={params}")
    result = zmq_communicator.send_command(device_name, command, params)
    logger.info(f"[API] ZMQ 返回结果：{result}")
    return result

@router.post("/emergency")
async def emergency_control(request: EmergencyRequest):
    """急停控制"""
    logger.info(f"[API] 收到急停控制请求：device={request.deviceName}, action={request.action}")
    
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 急停操作不需要控制权限检查
    
    if request.action == "stop":
        command = "EMERGENCY_STOP"
    elif request.action == "release":
        command = "EMERGENCY_RELEASE"
    else:
        logger.error(f"[API] 无效的操作：{request.action}")
        return {"status": "error", "message": f"无效的操作：{request.action}"}
    
    logger.info(f"[API] 准备发送指令到 ZMQ: device={device_name}, command={command}")
    result = zmq_communicator.send_command(device_name, command)
    logger.info(f"[API] ZMQ 返回结果：{result}")
    return result

@router.post("/modbus/write")
async def modbus_write(request: ModbusWriteRequest):
    """Modbus写入操作"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查Modbus连接
    if not modbus_controller.is_connected(device_name):
        return {"status": "error", "message": f"Modbus未连接: {device_name}"}
    
    try:
        if request.register_type == "coil":
            success = await modbus_controller.write_coil(device_name, request.address, bool(request.value))
        elif request.register_type == "holding_register":
            if request.count > 1:
                # 写入多个寄存器
                values = [request.value] * request.count
                success = await modbus_controller.write_registers(device_name, request.address, values)
            else:
                # 写入单个寄存器
                success = await modbus_controller.write_register(device_name, request.address, request.value)
        else:
            return {"status": "error", "message": f"无效的寄存器类型: {request.register_type}"}
        
        if success:
            return {"status": "success", "message": f"Modbus写入成功: {device_name}"}
        else:
            return {"status": "error", "message": f"Modbus写入失败: {device_name}"}
            
    except Exception as e:
        logger.error(f"Modbus写入异常 {device_name}: {e}")
        return {"status": "error", "message": f"Modbus写入异常: {str(e)}"}

@router.get("/status")
async def get_control_status():
    """获取控制状态"""
    control_status = {
        "selected_device": device_manager.selected_device,
        "control_permissions": device_manager.control_acquired,
        "connected_devices": list(device_manager.connected_devices)
    }
    
    return {"status": "success", "data": control_status}

@router.post("/over")
async def control_over(request: ControlPermissionRequest):
    """完成远程控制会话"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 释放控制权
    if device_manager.is_control_acquired(device_name):
        await device_manager.release_control(device_name)
    
    logger.info(f"远程控制会话已结束：{device_name}")
    return {"status": "success", "message": f"远程控制会话已结束：{device_name}"}

@router.post("/joystick/enable")
async def enable_joystick(request: JoystickEnableRequest):
    """启用手柄"""
    logger.info(f"收到启用手柄请求：port={request.port}, baudrate={request.baudrate}")
    result = device_manager.enable_joystick(port=request.port, baudrate=request.baudrate)
    return result

@router.post("/joystick/disable")
async def disable_joystick(request: DeviceRequest):
    """禁用手柄"""
    logger.info("收到禁用手柄请求")
    result = device_manager.disable_joystick()
    return result

@router.get("/joystick/data")
async def get_joystick_data():
    """获取手柄数据"""
    data = device_manager.get_joystick_data()
    if data is None:
        return {"status": "error", "message": "手柄未启用或无数据"}
    
    return {
        "status": "success",
        "data": data
    }

@router.get("/joystick/axis/{axis}")
async def get_joystick_axis(axis: str):
    """获取指定轴的数据"""
    if axis.upper() not in ['X', 'Y', 'Z', 'R']:
        return {"status": "error", "message": f"无效的轴：{axis}"}
    
    data = device_manager.get_joystick_data()
    if data is None:
        return {"status": "error", "message": "手柄未启用或无数据"}
    
    axis_data = data['axes'].get(axis.upper())
    if axis_data:
        return {
            "status": "success",
            "data": axis_data
        }
    else:
        return {"status": "error", "message": f"轴 {axis} 不存在"}

@router.get("/joystick/button/{button_num}")
async def get_joystick_button(button_num: int):
    """获取指定按钮的状态"""
    if button_num < 1 or button_num > 16:
        return {"status": "error", "message": "按钮编号必须在 1-16 之间"}
    
    data = device_manager.get_joystick_data()
    if data is None:
        return {"status": "error", "message": "手柄未启用或无数据"}
    
    btn_key = f'BTN_{button_num}'
    if btn_key in data['buttons']['buttons']:
        btn_data = data['buttons']['buttons'][btn_key]
        return {
            "status": "success",
            "data": {
                "button": btn_key,
                "pressed": btn_data['pressed'],
                "state": btn_data['state']
            }
        }
    else:
        return {"status": "error", "message": f"按钮 BTN_{button_num} 不存在"}

@router.post("/joystick/control/start")
async def start_joystick_control(request: JoystickControlRequest):
    """
    启动手柄自动控制 - 将手柄数据转换为设备控制参数并调用 API
    
    功能:
    1. 启用手柄
    2. 连接设备
    3. 获取控制权
    4. 读取手柄数据并转换为左右轮速度
    5. 调用移动 API 控制设备
    """
    logger.info(f"收到手柄自动控制请求：device={request.deviceName}, port={request.port}")
    
    try:
        # 1. 启用手柄
        joystick_result = device_manager.enable_joystick(port=request.port, baudrate=request.baudrate)
        if joystick_result.get('status') != 'success':
            return {"status": "error", "message": f"启用手柄失败：{joystick_result.get('message')}"}
        
        # 2. 连接设备
        connect_result = await device_manager.connect_device(request.deviceName)
        if connect_result.get('status') != 'success':
            return {"status": "error", "message": f"连接设备失败：{connect_result.get('message')}"}
        
        # 3. 获取控制权
        acquire_result = await device_manager.acquire_control(request.deviceName)
        if acquire_result.get('status') != 'success':
            return {"status": "error", "message": f"获取控制权失败：{acquire_result.get('message')}"}
        
        logger.info(f"✓ 手柄自动控制已启动：{request.deviceName}")
        
        return {
            "status": "success",
            "message": f"手柄自动控制已启动：{request.deviceName}",
            "config": {
                "max_speed": request.maxSpeed,
                "dead_zone": request.deadZone
            }
        }
        
    except Exception as e:
        logger.error(f"启动手柄自动控制失败：{e}")
        return {"status": "error", "message": f"启动失败：{str(e)}"}

@router.post("/joystick/control/stop")
async def stop_joystick_control(request: DeviceRequest):
    """停止手柄自动控制"""
    logger.info(f"收到停止手柄控制请求：device={request.deviceName}")
    
    try:
        # 1. 停止设备移动
        zmq_communicator.send_command(request.deviceName, "VEHICLE_STOP", {})
        
        # 2. 释放控制权
        await device_manager.release_control(request.deviceName)
        
        # 3. 禁用手柄
        device_manager.disable_joystick()
        
        logger.info(f"✓ 手柄自动控制已停止：{request.deviceName}")
        
        return {
            "status": "success",
            "message": f"手柄自动控制已停止：{request.deviceName}"
        }
        
    except Exception as e:
        logger.error(f"停止手柄控制失败：{e}")
        return {"status": "error", "message": f"停止失败：{str(e)}"}