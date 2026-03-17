# coding=utf-8
"""主应用文件"""

import uvicorn
import asyncio
import logging
import json
import time
import base64
import numpy as np
import cv2
import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Dict, Optional

from config import APP_CONFIG
from api.routes import api_router
from api.device_routes import compatibility_router  # 导入兼容性路由（不带/api 前缀）
from core.device_manager import device_manager
from core.zmq_communicator import zmq_communicator
from mywebsocket.connection_manager import state_manager, image_manager
from core.image_receiver import ImageReceiver
from models.device_models import DeviceRequest

# 配置日志 - 基于环境变量
log_level = os.getenv("LOG_LEVEL", "INFO").upper()
enable_debug = os.getenv("ENABLE_DEBUG_LOGGING", "false").lower() == "true"

# If debug logging is enabled, use DEBUG level, otherwise use configured level
if enable_debug:
    log_level = "DEBUG"

logging.basicConfig(
    level=getattr(logging, log_level, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全局变量定义
current_selected_device: Optional[str] = None
current_image_receiver: Optional[ImageReceiver] = None
image_receivers: Dict[str, ImageReceiver] = {}


def image_to_base64(image) -> str:
    """将 OpenCV 图像转换为 base64 编码"""
    _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 85])
    image_base64 = base64.b64encode(buffer).decode('utf-8')
    return image_base64


def create_image_callback(device_name: str):
    """创建特定设备的图像回调函数"""
    def image_callback(image):
        try:
            # 确保只有当前选中的设备才会推送数据
            if current_selected_device != device_name:
                logger.debug(f"跳过非选中设备 {device_name} 的图像推送，当前选中设备为 {current_selected_device}")
                return
            
            # 将图像转换为 base64 编码
            image_base64 = image_to_base64(image)
            
            # 获取设备的当前状态
            device_state = device_manager.get_device_state(device_name)
            if device_state:
                # 转换为字典并过滤 None 值
                state_dict = {k: v for k, v in device_state.__dict__.items() if v is not None}
            else:
                state_dict = {}
            
            # 创建合并消息，包含设备状态和图像
            merged_message = {
                "msg_id": "Client_FrontMap",
                "device": device_name,
                "timestamp": time.time(),
                "type": "merged_data",
                "data": {
                    "status": state_dict,
                    "image": {
                        "width": image.shape[1],
                        "height": image.shape[0],
                        "data": image_base64,
                        "format": "jpeg_base64"
                    }
                }
            }
            
            # 广播合并消息到所有设备状态 WebSocket 连接
            asyncio.create_task(broadcast_merged_message(json.dumps(merged_message, ensure_ascii=False)))
            
            logger.info(f"{device_name} 合并数据已推送到 WebSocket，尺寸：{image.shape[1]}x{image.shape[0]}")
        except Exception as e:
            logger.error(f"推送{device_name}合并数据到 WebSocket 时出错：{e}")
    
    return image_callback


async def broadcast_merged_message(message: str):
    """异步广播合并消息到 WebSocket"""
    # 广播到所有订阅了该设备的状态连接
    await state_manager.broadcast(message)


def setup_image_receiver_for_device(device_name: str):
    """为指定设备设置图像接收器"""
    global current_image_receiver
    
    # 如果当前已有图像接收器，先停止它
    if current_image_receiver:
        try:
            current_image_receiver.stop_receiving()
        except Exception as e:
            logger.error(f"停止当前图像接收器时出错：{e}")
    
    # 获取设备的配置信息
    device_config = device_manager.devices.get(device_name)
    if not device_config:
        logger.error(f"找不到设备配置：{device_name}")
        return
    
    # 使用设备特定的 IP 和图像端口
    img_port = device_config.image_port
    
    # 创建新的图像接收器实例，使用设备特定的 IP 和端口
    current_image_receiver = ImageReceiver(ip=device_config.ip, img_port=img_port)
    
    # 创建并添加回调函数
    callback = create_image_callback(device_name)
    current_image_receiver.add_callback(callback)
    
    try:
        current_image_receiver.start_receiving()
        logger.info(f"图像接收器已启动 - 设备：{device_name}, IP: {device_config.ip}, 端口：{img_port}")
    except Exception as e:
        logger.error(f"启动图像接收器失败 - 设备：{device_name}, 错误：{e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("启动设备控制系统...")
    
    # 启动后台任务
    try:
        # 启动状态更新任务
        state_update_task = asyncio.create_task(periodic_state_update())
        logger.info("状态更新任务已启动")
        
        # 启动图像更新任务
        image_update_task = asyncio.create_task(periodic_image_update())
        logger.info("图像更新任务已启动")
        
    except Exception as e:
        logger.error(f"后台任务启动失败：{e}")
    
    yield
    
    # 应用关闭时的清理工作
    logger.info("关闭设备控制系统...")
    
    # 清理 ZMQ 连接
    zmq_communicator.cleanup()
    
    # 停止图像接收器
    global current_image_receiver
    if current_image_receiver:
        try:
            current_image_receiver.stop_receiving()
        except Exception as e:
            logger.error(f"停止图像接收器时出错：{e}")
    
    # 注意：当前版本暂未启用 Modbus 控制器
    # await modbus_controller.cleanup()
    
    logger.info("系统关闭完成")


async def periodic_state_update():
    """后台任务：定期接收设备状态更新并推送"""
    logger.info("状态更新任务已启动")
    while True:
        try:
            # 只检查当前选中的设备，避免向其他设备推送数据
            if not current_selected_device:
                await asyncio.sleep(0.1)
                continue
            
            try:
                # 检查当前选中的设备是否存在
                device = next((d for d in device_manager.get_device_list() if d['name'] == current_selected_device), None)
                if not device:
                    await asyncio.sleep(0.1)
                    continue  # 如果设备不存在，跳过
                
                # 接收状态更新
                state_update = zmq_communicator.receive_state_updates(current_selected_device)
                if state_update:
                    logger.debug(f"收到设备 {current_selected_device} 的状态更新")
                    
                    # 更新设备管理器中的状态
                    device_manager.update_device_state(current_selected_device, state_update)
                    
                    # 获取标准化的设备状态
                    standardized_state = device_manager.get_device_state(current_selected_device)
                    if standardized_state:
                        # 转换为字典并过滤 None 值
                        state_dict = {k: v for k, v in standardized_state.__dict__.items() if v is not None}
                        
                        # 调试：输出推送的数据
                        logger.info(f"推送设备状态到 WebSocket: {current_selected_device}")
                        logger.info(f"推送的数据包含 {len(state_dict)} 个字段")
                        logger.info(f"关键字段值：vehicle_left_running={state_dict.get('vehicle_left_running')}, vehicle_right_running={state_dict.get('vehicle_right_running')}, lv_speed_left={state_dict.get('lv_speed_left')}, lv_speed_right={state_dict.get('lv_speed_right')}")
                        
                        # 发送状态更新到 WebSocket
                        state_message = {
                            "device": current_selected_device,
                            "data": state_dict,
                            "type": "status_update",
                            "timestamp": time.time()
                        }
                        
                        await state_manager.broadcast(json.dumps(state_message, ensure_ascii=False))
                        logger.debug(f"状态已推送到 WebSocket: {current_selected_device}")
                
                await asyncio.sleep(0.1)  # 100ms 更新间隔
                
            except Exception as e:
                logger.error(f"接收设备 {current_selected_device} 状态更新时出错：{e}")
        
        except Exception as e:
            logger.error(f"状态更新任务出错：{e}")
            await asyncio.sleep(1)


async def periodic_image_update():
    """后台任务：定期接收设备图像更新"""
    while True:
        try:
            # 只检查当前选中的设备，避免向其他设备推送数据
            if not current_selected_device:
                await asyncio.sleep(0.1)
                continue
            
            try:
                # 检查当前选中的设备是否存在
                device = next((d for d in device_manager.get_device_list() if d['name'] == current_selected_device), None)
                if not device:
                    await asyncio.sleep(0.1)
                    continue  # 如果设备不存在，跳过
                
                # 图像接收器会在后台线程中自动接收图像并通过回调推送
                # 这里只需要保持循环运行即可
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.error(f"接收设备 {current_selected_device} 图像更新时出错：{e}")
        
        except Exception as e:
            logger.error(f"图像更新任务出错：{e}")
            await asyncio.sleep(1)

# 创建 FastAPI 应用
app = FastAPI(
    title="设备控制系统",
    description="支持多设备管理、ZMQ 通信、WebSocket 推送的工业设备控制系统",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 添加 CORS 中间件 (必须在 include_router 之前)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境应该指定具体来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含 API 路由（带/api 前缀）
app.include_router(api_router)

# 包含兼容性路由（不带/api 前缀，直接与前端保持一致）
app.include_router(compatibility_router)

@app.websocket("/ws/device-state")
async def websocket_device_state(websocket: WebSocket):
    """WebSocket端点用于实时设备状态更新"""
    try:
        logger.info("设备状态WebSocket连接已建立")
        
        # 添加到连接管理器
        await state_manager.connect(websocket)
        
        while True:
            # 检查是否有来自客户端的消息（如订阅/取消订阅请求）
            try:
                # 使用短超时检查是否有消息
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                message = json.loads(data)

                # 处理订阅/取消订阅消息
                if message.get('type') == 'subscribe':
                    device_name = message.get('device')
                    if device_name:
                        state_manager.subscribe_to_device(websocket, device_name)
                        logger.info(f"客户端订阅设备 {device_name} 状态更新")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "subscribed"
                        }, ensure_ascii=False))
                elif message.get('type') == 'unsubscribe':
                    device_name = message.get('device')
                    if device_name:
                        state_manager.unsubscribe_from_device(websocket, device_name)
                        logger.info(f"客户端取消订阅设备 {device_name} 状态更新")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "unsubscribed"
                        }, ensure_ascii=False))
            except asyncio.TimeoutError:
                # 没有收到消息，继续
                pass
            except WebSocketDisconnect:
                # 客户端断开连接，退出循环
                logger.info("客户端断开设备状态WebSocket连接")
                break
            except Exception as e:
                logger.error(f"处理WebSocket消息时出错: {e}")
                break

            # 等待一小段时间再检查下一次客户端消息
            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        logger.info("设备状态WebSocket连接断开")
    except Exception as e:
        logger.error(f"设备状态WebSocket处理过程中发生错误: {e}")
    finally:
        # 客户端断开连接时，取消对该设备的所有订阅
        try:
            if websocket in state_manager.connection_subscriptions:
                subscribed_devices = list(state_manager.connection_subscriptions[websocket])
                for device_name in subscribed_devices:
                    state_manager.unsubscribe_from_device(websocket, device_name)
        except Exception as e:
            logger.error(f"处理WebSocket断开连接时出错: {e}")
        finally:
            state_manager.disconnect(websocket)

@app.websocket("/ws/device-image")
async def websocket_device_image(websocket: WebSocket):
    """WebSocket端点用于实时设备图像更新"""
    try:
        logger.info("设备图像WebSocket连接已建立")
        
        # 添加到连接管理器
        await image_manager.connect(websocket)
        
        while True:
            # 检查是否有来自客户端的消息（如订阅/取消订阅请求）
            try:
                # 使用短超时检查是否有消息
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                message = json.loads(data)

                # 处理订阅/取消订阅消息
                if message.get('type') == 'subscribe':
                    device_name = message.get('device')
                    if device_name:
                        image_manager.subscribe_to_device(websocket, device_name)
                        logger.info(f"客户端订阅设备 {device_name} 图像更新")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "subscribed"
                        }, ensure_ascii=False))
                elif message.get('type') == 'unsubscribe':
                    device_name = message.get('device')
                    if device_name:
                        image_manager.unsubscribe_from_device(websocket, device_name)
                        logger.info(f"客户端取消订阅设备 {device_name} 图像更新")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "unsubscribed"
                        }, ensure_ascii=False))
            except asyncio.TimeoutError:
                # 没有收到消息，继续
                pass
            except WebSocketDisconnect:
                # 客户端断开连接，退出循环
                logger.info("客户端断开设备图像WebSocket连接")
                break
            except Exception as e:
                logger.error(f"处理图像WebSocket消息时出错: {e}")
                break

            # 等待一小段时间再检查下一次客户端消息
            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        logger.info("设备图像WebSocket连接断开")
    except Exception as e:
        logger.error(f"设备图像WebSocket处理过程中发生错误: {e}")
    finally:
        # 客户端断开连接时，取消对该设备的所有订阅
        try:
            if websocket in image_manager.connection_subscriptions:
                subscribed_devices = list(image_manager.connection_subscriptions[websocket])
                for device_name in subscribed_devices:
                    image_manager.unsubscribe_from_device(websocket, device_name)
        except Exception as e:
            logger.error(f"处理图像WebSocket断开连接时出错: {e}")
        finally:
            image_manager.disconnect(websocket)

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "设备控制系统 API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "connected_devices": len(device_manager.connected_devices),
        "selected_device": device_manager.selected_device
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=APP_CONFIG.host,
        port=APP_CONFIG.port,
        reload=True,
        log_level="info"
    )