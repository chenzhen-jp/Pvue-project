# coding=utf-8
"""设备相关 API 路由"""

from fastapi import APIRouter
from pydantic import BaseModel
import logging
from core.device_manager import device_manager
from models.device_models import DeviceRequest, DeviceSelectRequest

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)  # 显式设置日志级别为 DEBUG
router = APIRouter(prefix="/devices", tags=["设备管理"])

@router.get("/")
async def get_devices():
    """获取设备列表"""
    devices = device_manager.get_device_list()
    return {
        "status": "success",
        "devices": devices,
        "count": len(devices)
    }

@router.post("/connect")
async def connect_device(request: DeviceRequest):
    """连接设备"""
    # 支持数字ID映射（与前端保持一致）
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        from config import DEVICE_ID_MAPPING
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    result = await device_manager.connect_device(device_name)
    return result

@router.post("/disconnect")
async def disconnect_device(request: DeviceRequest):
    """断开设备连接"""
    # 支持数字ID映射（与前端保持一致）
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        from config import DEVICE_ID_MAPPING
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    result = await device_manager.disconnect_device(device_name)
    return result

@router.post("/select")
async def select_device(request: DeviceSelectRequest):
    """选择设备"""
    # 支持数字 ID 映射（与前端保持一致）
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        from config import DEVICE_ID_MAPPING
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    result = device_manager.select_device(device_name)
    
    # 如果选择成功，更新全局变量并设置图像接收器
    if result.get("status") == "success":
        # 更新 main.py 中的全局变量
        from main import current_selected_device, setup_image_receiver_for_device
        import sys
        # 通过 sys.modules 访问 main 模块的全局变量
        if 'main' in sys.modules:
            sys.modules['main'].current_selected_device = device_name
        
        # 设置图像接收器
        try:
            setup_image_receiver_for_device(device_name)
        except Exception as e:
            logger.warning(f"设置图像接收器失败：{e}")
    
    return result

@router.get("/status")
async def get_devices_status():
    """获取所有设备状态"""
    devices = device_manager.get_device_list()
    
    status_info = {
        "devices": devices,
        "selected_device": device_manager.selected_device,
        "total_count": len(devices),
        "connected_count": len(device_manager.connected_devices),
        "control_acquired_count": sum(1 for acquired in device_manager.control_acquired.values() if acquired)
    }
    
    return {"status": "success", "data": status_info}

@router.post("/{device_id}/select")
async def select_device_by_id(device_id: str):
    """通过设备 ID 选择设备"""
    # 支持数字 ID 映射（与前端保持一致）
    device_name = device_id
    if device_id.isdigit():
        device_num = int(device_id)
        from config import DEVICE_ID_MAPPING
        device_name = DEVICE_ID_MAPPING.get(device_num, device_id)
    
    result = device_manager.select_device(device_name)
    
    # 如果选择成功，更新全局变量并设置图像接收器
    if result.get("status") == "success":
        # 更新 main.py 中的全局变量
        from main import current_selected_device, setup_image_receiver_for_device
        import sys
        # 通过 sys.modules 访问 main 模块的全局变量
        if 'main' in sys.modules:
            sys.modules['main'].current_selected_device = device_name
        
        # 设置图像接收器
        try:
            setup_image_receiver_for_device(device_name)
        except Exception as e:
            logger.warning(f"设置图像接收器失败：{e}")
    
    return result

@router.get("/{device_id}/control-status")
async def get_device_control_status(device_id: str):
    """获取设备控制状态"""
    # 支持数字 ID 映射（与前端保持一致）
    device_name = device_id
    if device_id.isdigit():
        device_num = int(device_id)
        from config import DEVICE_ID_MAPPING
        device_name = DEVICE_ID_MAPPING.get(device_num, device_id)
    
    return {
        "device": device_name,
        "connected": device_manager.is_device_connected(device_name),
        "control_acquired": device_manager.is_control_acquired(device_name),
        "selected_device": device_manager.selected_device == device_name
    }

# 兼容性路由 - 保持与前端一致
compatibility_router = APIRouter(tags=["设备管理 - 兼容"])

@compatibility_router.post("/device/connect")
async def connect_device_compat(request: DeviceRequest):
    """连接设备（兼容路由）"""
    return await connect_device(request)

@compatibility_router.post("/device/disconnect")
async def disconnect_device_compat(request: DeviceRequest):
    """断开设备连接（兼容路由）"""
    return await disconnect_device(request)

@compatibility_router.post("/device/select")
async def select_device_compat(request: DeviceSelectRequest):
    """选择设备（兼容路由）"""
    # 支持数字 ID 映射（与前端保持一致）
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        from config import DEVICE_ID_MAPPING
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    result = device_manager.select_device(device_name)
    
    # 如果选择成功，更新全局变量并设置图像接收器
    if result.get("status") == "success":
        # 更新 main.py 中的全局变量
        from main import current_selected_device, setup_image_receiver_for_device
        import sys
        # 通过 sys.modules 访问 main 模块的全局变量
        if 'main' in sys.modules:
            sys.modules['main'].current_selected_device = device_name
        
        # 设置图像接收器
        try:
            setup_image_receiver_for_device(device_name)
        except Exception as e:
            logger.warning(f"设置图像接收器失败：{e}")
    
    return result

@compatibility_router.get("/state/{device_name}")
async def get_device_state_compat(device_name: str):
    """获取设备状态（兼容路由）"""
    return await get_device_state(device_name)

@router.get("/state/{device_name}")
async def get_device_state(device_name: str):
    """获取指定设备的当前状态（与前端API保持一致）"""
    # 支持数字ID映射（与前端保持一致）
    if device_name.isdigit():
        device_id = int(device_name)
        from config import DEVICE_ID_MAPPING
        device_name = DEVICE_ID_MAPPING.get(device_id, device_name)
    
    if not device_manager.is_device_connected(device_name):
        return {"status": "error", "message": f"设备未连接: {device_name}"}
    
    device_state = device_manager.get_device_state(device_name)
    if device_state:
        # 转换为字典并过滤None值
        state_dict = {k: v for k, v in device_state.__dict__.items() if v is not None}
        return {"status": "success", "device": device_name, "state": state_dict}
    else:
        return {"status": "error", "message": f"无法获取设备状态: {device_name}"}