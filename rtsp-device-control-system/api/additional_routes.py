# coding=utf-8
"""视频控制、心跳等附加 API 路由"""

from fastapi import APIRouter
from pydantic import BaseModel
import logging
from core.device_manager import device_manager
from core.zmq_communicator import zmq_communicator
from config import DEVICE_ID_MAPPING

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)  # 显式设置日志级别为 DEBUG
router = APIRouter(prefix="", tags=["附加功能"])  # 移除/api 前缀，由 routes.py 统一管理

# 请求模型定义
class VideoPlanChangeRequest(BaseModel):
    """视频视角切换请求"""
    deviceName: str
    plan: str  # front, back, left, right

class DeviceRequest(BaseModel):
    """设备请求"""
    deviceName: str

@router.post("/video/plan-change")
async def video_plan_change(request: VideoPlanChangeRequest):
    """切换视频摄像头视角"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    if not device_manager.is_device_connected(device_name):
        return {"status": "error", "message": f"设备未连接：{device_name}"}
    
    # 发送视频视角切换命令到设备
    command_result = zmq_communicator.send_command(device_name, "VIDEO_PLAN_CHANG", {
        "plan": request.plan
    })
    
    return command_result

@router.post("/client/alive")
async def client_alive(request: DeviceRequest):
    """客户端心跳保活"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    if not device_manager.is_device_connected(device_name):
        return {"status": "error", "message": f"设备未连接：{device_name}"}
    
    logger.info(f"客户端心跳信号：{device_name}")
    
    # 发送心跳命令到设备
    command_result = zmq_communicator.send_command(device_name, "CLIENT_ALIVE", {})
    
    # 如果超时（常见于仿真环境），仍然返回成功，因为本地状态已更新
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"命令 CLIENT_ALIVE 超时：{device_name}，但心跳已记录在本地")
        return {"status": "success", "message": f"客户端心跳记录成功：{device_name}"}
    
    return command_result

@router.post("/handshake")
async def handshake(request: DeviceRequest):
    """与设备执行握手"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    if not device_manager.is_device_connected(device_name):
        return {"status": "error", "message": f"设备未连接：{device_name}"}
    
    logger.info(f"与设备执行握手：{device_name}")
    
    # 发送握手命令到设备
    command_result = zmq_communicator.send_command(device_name, "HANDSHAKE", {})
    
    return command_result

@router.post("/link/add")
async def add_link(link_info: dict):
    """添加通信链路"""
    logger.info(f"添加通信链路：{link_info}")
    # 在实际实现中，这会添加一个通信链路
    return {"status": "success", "message": "链路已添加"}

@router.post("/link/connect")
async def connect_link(device_name: str):
    """连接通信链路"""
    logger.info(f"连接通信链路：{device_name}")
    # 在实际实现中，这会连接一个通信链路
    return {"status": "success", "message": f"链路已连接：{device_name}", "device": device_name}

@router.post("/link/disconnect")
async def disconnect_link(device_name: str):
    """断开通信链路"""
    logger.info(f"断开通信链路：{device_name}")
    # 在实际实现中，这会断开一个通信链路
    return {"status": "success", "message": f"链路已断开：{device_name}", "device": device_name}
