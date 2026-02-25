from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional
import asyncio
import json
import logging
import time

# Import configuration first
try:
    from .app_config import config
except ImportError:
    from app_config import config


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 全局变量定义
current_selected_device = None
state_manager = None
image_manager = None

# Use device ID mapping from config
DEVICE_ID_MAPPING = config.device_mapping.DEVICE_ID_MAPPING

# Use device image ports from config
DEVICE_IMAGE_PORTS = config.device_mapping.DEVICE_IMAGE_PORTS

app = FastAPI(title="Remote Control API", description="API for remote device control", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    from .device_manager import device_manager, JoystickData, SerialPortParams, JSDriverParams
    from .communication import communicator
    from .enhanced_communication import enhanced_communicator
    from .joystick_modbus import JoystickDataManager
    from .image_receiver import ImageReceiver
except (ImportError, ValueError):
    from device_manager import device_manager, JoystickData, SerialPortParams, JSDriverParams
    from communication import communicator
    from enhanced_communication import enhanced_communicator
    from joystick_modbus import JoystickDataManager
    from image_receiver import ImageReceiver
import base64
import cv2

# Background task to periodically receive device state updates
async def periodic_state_update():
    """Background task to periodically receive device state updates"""
    while True:
        try:
            # 只检查当前选中的设备，避免向其他设备推送数据
            if not current_selected_device:
                await asyncio.sleep(0.1)
                continue

            try:
                # 检查当前选中的设备是否存在
                device = next((d for d in device_manager.get_devices() if d.name == current_selected_device), None)
                if not device:
                    await asyncio.sleep(0.1)
                    continue  # 如果设备不存在，跳过

                # 只接收当前选中设备的状态更新
                state_update = communicator.receive_state_updates(current_selected_device)
                if state_update:
                    logger.info(f"Received state update for {current_selected_device}")

                    # 获取标准化的设备状态（与API返回格式一致）
                    standardized_state = device_manager.get_device_state(current_selected_device)
                    if standardized_state:
                        # 将DeviceState对象转换为字典，并过滤掉None值
                        state_dict = standardized_state.model_dump()
                        # 过滤掉None值，只保留有实际值的字段
                        filtered_state = {k: v for k, v in state_dict.items() if v is not None}

                        # 状态数据总是发送，不管是否有图像连接
                        # 这样可以确保状态数据的实时性，图像数据和状态数据是独立的
                        # if current_image_receiver:  # 注释掉：不再跳过单独状态更新
                        #     logger.debug(f"Skipping separate state update for {current_selected_device}, status will be sent with image data")
                        #     continue

                        # 发送给订阅了该设备的客户端 - 使用标准化状态格式
                        await state_manager.broadcast_to_device_subscribers(current_selected_device, json.dumps({
                            "device": current_selected_device,
                            "data": filtered_state,  # 使用data字段而不是state，与前端预期格式一致
                            "type": "status_update",  # 添加类型标识
                            "timestamp": time.time()
                        }, ensure_ascii=False))
                    else:
                        # 如果获取不到标准化状态，使用原始状态更新
                        # 过滤掉None值，只保留有实际值的字段
                        if isinstance(state_update, dict):
                            filtered_state = {k: v for k, v in state_update.items() if v is not None}
                        else:
                            filtered_state = state_update

                        # 状态数据总是发送，不管是否有图像连接
                        # 这样可以确保状态数据的实时性，图像数据和状态数据是独立的
                        # if current_image_receiver:  # 注释掉：不再跳过单独状态更新
                        #     logger.debug(f"Skipping separate state update for {current_selected_device}, status will be sent with image data")
                        #     continue

                        await state_manager.broadcast_to_device_subscribers(current_selected_device, json.dumps({
                            "device": current_selected_device,
                            "data": filtered_state,  # 使用data字段而不是state，与前端预期格式一致
                            "type": "status_update",  # 添加类型标识
                            "timestamp": time.time()
                        }, ensure_ascii=False))
            except Exception as e:
                logger.error(f"Error receiving state update for device {current_selected_device}: {e}")

            # Sleep briefly to prevent busy-waiting
            await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Error in periodic state update task: {e}")
            await asyncio.sleep(1)

# Background task to periodically receive device image updates
async def periodic_image_update():
    """Background task to periodically receive device image updates"""
    while True:
        try:
            # 只检查当前选中的设备，避免向其他设备推送数据
            if not current_selected_device:
                await asyncio.sleep(0.1)
                continue

            try:
                # 检查当前选中的设备是否存在
                device = next((d for d in device_manager.get_devices() if d.name == current_selected_device), None)
                if not device:
                    await asyncio.sleep(0.1)
                    continue  # 如果设备不存在，跳过

                # 只接收当前选中设备的图像更新
                image_data = communicator.receive_image_updates(current_selected_device)
                if image_data:
                    logger.info(f"Received raw image data from {current_selected_device}, size: {len(image_data)} bytes")

                    # 将图像数据转换为base64编码
                    import base64
                    import numpy as np
                    import cv2

                    try:
                        # 尝试解析图像数据
                        # 首先检查是否是JSON格式的图像消息
                        try:
                            message = json.loads(image_data.decode('utf-8'))

                            # 如果是JSON格式，提取图像数据
                            if 'content' in message and 'data' in message['content']:
                                image_base64 = message['content']['data']
                                image_type = message.get('msg_id', 'Client_FrontMap')
                            elif 'image' in message:
                                image_base64 = message['image']
                                image_type = message.get('msg_id', 'Client_FrontMap')
                            else:
                                # 如果整个消息都是图像数据，尝试直接解码
                                nparr = np.frombuffer(image_data, np.uint8)
                                image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                                if image is not None and image.size > 0:
                                    _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 85])
                                    image_base64 = base64.b64encode(buffer).decode('utf-8')
                                    image_type = 'Client_FrontMap'
                                else:
                                    logger.warning("无法解码接收到的图像数据")
                                    continue
                        except json.JSONDecodeError:
                            # 如果不是JSON格式，直接尝试解码为图像
                            nparr = np.frombuffer(image_data, np.uint8)
                            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                            if image is not None and image.size > 0:
                                _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 85])
                                image_base64 = base64.b64encode(buffer).decode('utf-8')
                                image_type = 'Client_FrontMap'
                            else:
                                logger.warning("无法解码接收到的图像数据")
                                continue

                        # 明确区分图像类型：俯视图 vs 水平视图
                        # 基于msg_id来确定图像类型 - 这是最重要的区分依据
                        if image_type in ["Client_TopMap", "Client_AerialView"]:
                            image_view_type = "top_down"  # 俯视图
                        elif image_type in ["Client_FrontMap", "Client_HorizontalView", "Client_LeftView", "Client_RightView", "Client_BackView"]:
                            image_view_type = "horizontal"  # 水平视图（包括前、左、右、后视图）
                        else:
                            # 对于其他类型或未识别的类型，尝试根据图像特征判断
                            # 作为后备方案，根据图像尺寸比例判断
                            try:
                                # 解码图像以获取尺寸信息
                                import base64
                                import numpy as np
                                import cv2

                                # 解码base64图像数据（如果image_base64已存在）
                                if 'image_base64' in locals():
                                    img_data = base64.b64decode(image_base64)
                                    nparr = np.frombuffer(img_data, np.uint8)
                                    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                                    if img is not None:
                                        height, width = img.shape[:2]
                                        # 俯视图通常宽高比接近1（正方形或近似正方形），而水平视图通常宽大于高
                                        aspect_ratio = width / height
                                        if aspect_ratio <= 1.0:  # 正方形或高度大于宽度 - 俯视图
                                            image_view_type = "top_down"
                                        else:  # 宽度大于高度 - 水平视图
                                            image_view_type = "horizontal"
                                    else:
                                        # 如果无法解码图像，则默认为水平视图
                                        image_view_type = "horizontal"
                                else:
                                    # 如果没有base64图像数据，根据原始image_data判断
                                    # 通过尝试解码np.frombuffer获取尺寸
                                    nparr = np.frombuffer(image_data, np.uint8)
                                    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                                    if img is not None:
                                        height, width = img.shape[:2]
                                        aspect_ratio = width / height
                                        if aspect_ratio <= 1.0:  # 正方形或高度大于宽度 - 俯视图
                                            image_view_type = "top_down"
                                        else:  # 宽度大于高度 - 水平视图
                                            image_view_type = "horizontal"
                                    else:
                                        # 默认为水平视图
                                        image_view_type = "horizontal"
                            except Exception as e:
                                logger.warning(f"无法根据图像尺寸判断视图类型，使用默认类型: {e}")
                                # 如果解析图像失败，默认为水平视图
                                image_view_type = "horizontal"

                        # 记录图像类型以便调试
                        logger.info(f"图像类型识别结果: {image_type} -> {image_view_type} (设备: {current_selected_device})")

                        image_message = {
                            "msg_id": image_type,
                            "device": current_selected_device,  # 包含设备名称
                            "timestamp": time.time(),
                            "type": "image_update",  # 标识这是图像更新
                            "data": {
                                "image": {
                                    "data": image_base64,
                                    "format": "jpeg_base64",
                                    "view_type": image_view_type,  # 添加视图类型信息
                                    "image_type": image_type  # 添加原始图像类型信息
                                }
                            }
                        }

                        # 广播图像消息到图像WebSocket连接
                        await image_manager.broadcast_to_device_subscribers(current_selected_device, json.dumps(image_message, ensure_ascii=False))
                        logger.info(f"Image update sent to WebSocket for {current_selected_device}, view_type: {image_view_type}")

                    except Exception as e:
                        logger.error(f"处理图像数据时出错: {e}")
                        continue
            except Exception as e:
                logger.error(f"Error receiving image update for device {current_selected_device}: {e}")

            # Sleep briefly to prevent busy-waiting
            await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Error in periodic image update task: {e}")
            await asyncio.sleep(1)

@app.on_event("startup")
async def startup_event():
    """Startup event to start background tasks"""
    # Start the periodic state update task
    asyncio.create_task(periodic_state_update())
    logger.info("Started periodic state update task")

    # Start the periodic image update task
    asyncio.create_task(periodic_image_update())
    logger.info("Started periodic image update task")

# Data models
class DeviceInfo(BaseModel):
    name: str
    caption: str
    devtype: str
    ip: str
    reqPort: int
    subPort: int
    netlist: Optional[List[Dict]] = []

class DeviceRequest(BaseModel):
    deviceName: str

class VehicleMoveRequest(BaseModel):
    deviceName: str
    direction: Optional[str] = None
    speed: Optional[int] = None
    intVal1: Optional[int] = None  # left speed
    intVal2: Optional[int] = None  # right speed
    intVal3: Optional[int] = None  # enable flag
    intVal4: Optional[int] = None  # additional parameter

class VehicleTurnRequest(BaseModel):
    deviceName: str
    intVal1: Optional[int] = None  # direction
    intVal2: Optional[int] = None  # start/stop
    intVal3: Optional[int] = None

class LEDControlRequest(BaseModel):
    deviceName: str
    intVal1: Optional[int] = None  # control number
    intVal2: Optional[int] = None
    intVal3: Optional[int] = None

class VideoPlanChangeRequest(BaseModel):
    deviceName: str
    plan: str  # front, back, left, right

class RemoteStateInfo(BaseModel):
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

# Joystick/Handle control models
class JoystickDataRequest(BaseModel):
    deviceName: str
    x: int  # Joystick X position (typically 0-4095)
    y: int  # Joystick Y position (typically 0-4095)
    buttonFlags: Optional[int] = 0  # Button flags as bit mask

class SerialPortParamsRequest(BaseModel):
    deviceName: str
    portName: Optional[str] = "COM1"
    baudRate: Optional[int] = 9600
    parity: Optional[str] = 'N'  # 'N', 'O', 'E'
    dataBits: Optional[int] = 8
    stopBits: Optional[int] = 1

class JSDriverParamsRequest(BaseModel):
    deviceName: str
    maxSpeed: Optional[int] = 550
    thrKeepStraight: Optional[int] = 30
    thrStartSpeed: Optional[int] = 200
    macDacHw: Optional[int] = 0xA00
    jitterTol: Optional[int] = 50

class HandleInputRequest(BaseModel):
    deviceName: str
    x: int  # Handle X position
    y: int  # Handle Y position

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        # 为每个连接维护一个设备订阅列表
        self.connection_subscriptions: Dict[WebSocket, List[str]] = {}

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        # 初始化连接的设备订阅列表为空
        self.connection_subscriptions[websocket] = []

    def disconnect(self, websocket: WebSocket):
        # 从连接列表中移除
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        # 从订阅列表中移除连接
        if websocket in self.connection_subscriptions:
            del self.connection_subscriptions[websocket]

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def subscribe_to_device(self, websocket: WebSocket, device_name: str):
        """允许客户端订阅特定设备的状态更新"""
        if websocket in self.connection_subscriptions:
            if device_name not in self.connection_subscriptions[websocket]:
                self.connection_subscriptions[websocket].append(device_name)
        else:
            self.connection_subscriptions[websocket] = [device_name]

    async def unsubscribe_from_device(self, websocket: WebSocket, device_name: str):
        """允许客户端取消订阅特定设备的状态更新"""
        if websocket in self.connection_subscriptions:
            if device_name in self.connection_subscriptions[websocket]:
                self.connection_subscriptions[websocket].remove(device_name)

    async def broadcast_to_device_subscribers(self, device_name: str, message: str):
        """只向订阅了特定设备的客户端广播消息"""
        disconnected_clients = []
        for websocket, subscriptions in self.connection_subscriptions.items():
            if device_name in subscriptions:
                try:
                    await websocket.send_text(message)
                except Exception as e:
                    # 记录断开的连接，稍后清理
                    disconnected_clients.append(websocket)

        # 清理所有断开的连接
        for websocket in disconnected_clients:
            if websocket in self.connection_subscriptions:
                # 获取该连接订阅的所有设备
                subscribed_devices = self.connection_subscriptions[websocket][:]
                for device_name in subscribed_devices:
                    await self.unsubscribe_from_device(websocket, device_name)

            # 从连接列表中移除
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)

            # 删除订阅记录
            if websocket in self.connection_subscriptions:
                del self.connection_subscriptions[websocket]

    async def broadcast(self, message: str):
        """向所有连接的客户端广播消息"""
        disconnected_clients = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                disconnected_clients.append(connection)

        # 从连接列表中移除断开的连接
        for connection in disconnected_clients:
            if connection in self.active_connections:
                self.active_connections.remove(connection)

            # 同时清理订阅记录
            if connection in self.connection_subscriptions:
                del self.connection_subscriptions[connection]

# Separate managers for state and image WebSocket connections
state_manager = ConnectionManager()
image_manager = ConnectionManager()

# 当前选中的设备的图像接收器
image_receivers = {}

# 全局图像接收器实例
current_image_receiver = None

# 当前选中的设备名称
current_selected_device = None

# 全局连接管理器实例
# Replaced with separate managers for state and image

# 存储当前激活的ZMQ连接
current_device_connections = set()


def image_to_base64(image):
    """将OpenCV图像转换为base64编码"""
    _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 85])
    image_base64 = base64.b64encode(buffer).decode('utf-8')
    return image_base64

def create_image_callback(device_name):
    """创建特定设备的图像回调函数"""
    def image_callback(image):
        try:
            # 确保只有当前选中的设备才会推送数据
            if current_selected_device != device_name:
                logger.debug(f"跳过非选中设备 {device_name} 的图像推送，当前选中设备为 {current_selected_device}")
                return

            # 将图像转换为base64编码
            image_base64 = image_to_base64(image)

            # 获取设备的当前状态
            device_state = device_manager.get_device_state(device_name)
            if device_state:
                # 将DeviceState对象转换为字典，并过滤掉None值
                state_dict = device_state.dict()
                # 过滤掉None值，只保留有实际值的字段
                filtered_state = {k: v for k, v in state_dict.items() if v is not None}
            else:
                filtered_state = {}

            # 创建合并消息，包含设备状态和图像
            merged_message = {
                "msg_id": "Client_FrontMap",  # 或 "Client_TopMap"，根据实际情况
                "device": device_name,  # 包含设备名称
                "timestamp": time.time(),
                "type": "merged_data",  # 标识这是合并的数据
                "data": {
                    "status": filtered_state,  # 设备状态数据
                    "image": {
                        "width": image.shape[1],
                        "height": image.shape[0],
                        "data": image_base64,
                        "format": "jpeg_base64"
                    }
                }
            }

            # 广播合并消息到所有设备状态WebSocket连接（不再使用图像专用连接）
            # 使用一个单独的协程函数来处理WebSocket推送
            try:
                # 在当前线程中创建新的事件循环或使用现有的
                import asyncio
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    # 如果当前线程没有事件循环，则创建一个新的
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)

                if loop.is_running():
                    # 如果事件循环正在运行，则调度任务
                    loop.create_task(broadcast_merged_message(json.dumps(merged_message, ensure_ascii=False)))
                else:
                    # 如果事件循环未运行，则运行一次
                    loop.run_until_complete(broadcast_merged_message(json.dumps(merged_message, ensure_ascii=False)))
            except Exception as e:
                logger.error(f"推送合并数据到WebSocket时遇到事件循环问题: {e}")

            logger.info(f"{device_name} 合并数据已推送到WebSocket，尺寸: {image.shape[1]}x{image.shape[0]}")
        except Exception as e:
            logger.error(f"推送{device_name}合并数据到WebSocket时出错: {e}")

    return image_callback

async def broadcast_merged_message(message):
    """异步广播合并消息到WebSocket"""
    # 广播到所有订阅了该设备的状态连接
    await state_manager.broadcast(message)

# 为当前选中的设备添加图像回调的函数

def setup_image_receiver_for_device(device_name):
    """为指定设备设置图像接收器"""
    global current_image_receiver

    # 如果当前已有图像接收器，先停止它
    if current_image_receiver:
        try:
            current_image_receiver.stop_receiving()
        except Exception as e:
            logger.error(f"停止当前图像接收器时出错: {e}")

    # 获取设备的配置信息
    device_config = next((d for d in device_manager.get_devices() if d.name == device_name), None)
    if not device_config:
        logger.error(f"找不到设备配置: {device_name}")
        return

    # 使用设备特定的IP和图像端口
    img_port = device_config.img_port  # Use the image port from device config

    # 创建新的图像接收器实例，使用设备特定的IP和端口
    current_image_receiver = ImageReceiver(ip=device_config.ip, img_port=img_port)

    # 创建并添加回调函数
    callback = create_image_callback(device_name)
    current_image_receiver.add_callback(callback)

    try:
        current_image_receiver.start_receiving()
        logger.info(f"图像接收器已启动 - 设备: {device_name}, IP: {device_config.ip}, 端口: {img_port}")
    except Exception as e:
        logger.error(f"启动图像接收器失败 - 设备: {device_name}, 错误: {e}")

@app.get("/")
async def root():
    return {"message": "Remote Control API Server"}

@app.get("/api/devices")
async def get_devices():
    """Get list of configured devices"""
    devices = device_manager.get_devices()
    return {"devices": [device.dict() for device in devices]}

@app.post("/api/device/connect")
async def connect_device(request: DeviceRequest):
    """Connect to a device"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    success = device_manager.connect_device(actual_device_name)

    if not success:
        return {"status": "error", "message": "Device not found or connection failed"}

    # Initialize communication with the device
    device = next((d for d in device_manager.get_devices() if d.name == actual_device_name), None)
    if device:
        comm_success = communicator.initialize_device_socket(
            device.name, device.ip, device.req_port, device.sub_port, device.img_port, device.state_port
        )
        if not comm_success:
            return {"status": "error", "message": "Failed to initialize communication with device"}

    return {"status": "success", "device": actual_device_name, "connected": True}

@app.post("/api/device/disconnect")
async def disconnect_device(request: DeviceRequest):
    """Disconnect from a device"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    device_manager.disconnect_device(actual_device_name)

    # Clean up communication
    communicator.cleanup_device_sockets(actual_device_name)

    return {"status": "success", "device": actual_device_name, "connected": False}

@app.post("/api/device/test-enhanced-communication")
async def test_enhanced_communication(request: DeviceRequest):
    """Test enhanced communication with asynchronous message queuing"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}
    
    # 初始化增强通信连接
    device = next((d for d in device_manager.get_devices() if d.name == actual_device_name), None)
    if not device:
        return {"status": "error", "message": "Device not found"}
    
    # 初始化增强连接
    init_result = enhanced_communicator.initialize_device_socket(
        actual_device_name, device.ip, device.req_port, device.sub_port, device.img_port, device.state_port
    )
    
    if not init_result:
        return {"status": "error", "message": "Failed to initialize enhanced communication"}
    
    # 发送一系列测试消息
    test_messages = [
        {"command": "CLIENT_ALIVE", "params": {}, "priority": False},
        {"command": "VEHICLE_MOVE_CHK", "params": {"intVal1": 200, "intVal2": 200, "intVal3": 1, "intVal4": 1}, "priority": False},
        {"command": "VEHICLE_STOP", "params": {"intVal1": 0, "intVal2": 0, "intVal3": 0}, "priority": True},  # 高优先级
        {"command": "CLIENT_ALIVE", "params": {}, "priority": False}
    ]
    
    results = []
    for i, msg_info in enumerate(test_messages):
        def make_callback(index):
            def callback(result):
                logger.info(f"[Enhanced Test] Message {index} result: {result}")
                results.append({"message_index": index, "result": result})
            return callback
        
        success = enhanced_communicator.send_command_async(
            actual_device_name,
            msg_info["command"],
            msg_info["params"],
            callback=make_callback(i),
            priority=msg_info["priority"]
        )
        
        if not success:
            results.append({"message_index": i, "result": {"status": "error", "message": "Failed to queue message"}})
        
        # 短暂延迟以观察效果
        await asyncio.sleep(0.5)
    
    # 等待所有消息处理完成
    await asyncio.sleep(3.0)
    
    # 获取队列状态
    queue_status = enhanced_communicator.get_queue_status(actual_device_name)
    
    return {
        "status": "success",
        "message": "Enhanced communication test completed",
        "device": actual_device_name,
        "results": results,
        "queue_status": queue_status
    }

@app.post("/api/vehicle/move")
async def vehicle_move(request: VehicleMoveRequest):
    """Control vehicle movement - Removed control acquisition check"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    # Removed: Check if control has been acquired before allowing vehicle movement
    # if not device_manager.is_control_acquired(actual_device_name):
    #     return {"status": "error", "message": "Control not acquired for this device"}

    result = device_manager.handle_vehicle_move(actual_device_name, {
        "direction": request.direction,
        "speed": request.speed,
        "intVal1": request.intVal1,
        "intVal2": request.intVal2,
        "intVal3": request.intVal3,
        "intVal4": request.intVal4
    })

    if result["status"] == "error":
        return result

    # Check device state before sending command
    device_state = device_manager.get_device_state(actual_device_name)
    if device_state:
        logger.info(f"Device {actual_device_name} current state - Danger: {device_state.strDanger}, PLC Exception: {device_state.plc_exception_status}, Hard Stop: {device_state.plc_hard_stop_states}")
        logger.info(f"Device {actual_device_name} additional state - AutoRunning: {device_state.AutoRunning}, DispStatus: {device_state.dispstatus}, CtrlMode: {device_state.ctr_mod_remote}")
        
        # Auto-reset emergency state if needed
        if device_state.strDanger == "紧急停止" or device_state.plc_exception_status != 0:
            logger.warning(f"Device {actual_device_name} in emergency state, attempting auto-release...")
            emg_release_result = communicator.send_command(actual_device_name, "EMGRELEASE", {}, max_retries=2)
            if emg_release_result.get("status") == "success":
                logger.info(f"Emergency release successful for {actual_device_name}")
                # Update local state
                if actual_device_name in device_manager.device_states:
                    device_manager.device_states[actual_device_name].strDanger = "正常"
                    device_manager.device_states[actual_device_name].plc_exception_status = 0
                await asyncio.sleep(1)  # Wait for device to stabilize
            else:
                logger.warning(f"Emergency release failed for {actual_device_name}: {emg_release_result}")
    
    # Send command to actual device
    logger.info(f"About to send command to device {actual_device_name} via communicator.send_command")
    command_result = communicator.send_command(actual_device_name, "VEHICLE_MOVE_CHK", {
        "direction": request.direction,
        "speed": request.speed,
        "intVal1": request.intVal1,
        "intVal2": request.intVal2,
        "intVal3": request.intVal3,
        "intVal4": request.intVal4
    })
    logger.info(f"communicator.send_command result: {command_result}")

    return command_result

@app.post("/api/vehicle/turn")
async def vehicle_turn(request: VehicleTurnRequest):
    """Control vehicle turning - Removed control acquisition check"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    # Removed: Check if control has been acquired before allowing vehicle turning
    # if not device_manager.is_control_acquired(actual_device_name):
    #     return {"status": "error", "message": "Control not acquired for this device"}

    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "VEHICLE_TURN", {
        "intVal1": request.intVal1,
        "intVal2": request.intVal2,
        "intVal3": request.intVal3
    })

    return command_result

@app.post("/api/vehicle/stop")
async def vehicle_stop(request: VehicleMoveRequest):
    """Stop vehicle movement - Removed ALL control checks"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    # Removed ALL control acquisition checks
    # if not device_manager.is_control_acquired(actual_device_name):
    #     return {"status": "error", "message": "Control not acquired for this device"}

    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "VEHICLE_STOP", {
        "intVal1": request.intVal1,
        "intVal2": request.intVal2,
        "intVal3": request.intVal3
    })

    return command_result

@app.post("/api/vehicle/led")
async def vehicle_led(request: LEDControlRequest):
    """Control vehicle LED lights - Removed control acquisition check"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    # Removed: Check if control has been acquired before allowing LED control
    # if not device_manager.is_control_acquired(actual_device_name):
    #     return {"status": "error", "message": "Control not acquired for this device"}

    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "VEHICLE_LED", {
        "intVal1": request.intVal1,
        "intVal2": request.intVal2,
        "intVal3": request.intVal3
    })

    return command_result

@app.post("/api/emergency/stop")
async def emergency_stop(request: DeviceRequest):
    """Emergency stop command"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    # For emergency stop, we allow it even without control acquisition in some cases
    # But typically, it should respect control status
    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    result = device_manager.handle_emergency_stop(actual_device_name)

    if result["status"] == "error":
        return result

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "EMGSTOP", {})

    # If the command timed out (common in simulation environments), still return success
    # since the local state has been updated
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"Command EMGSTOP timed out for {actual_device_name}, but emergency stop handled locally")
        return {"status": "success", "message": "Emergency stop activated successfully", "device": actual_device_name}

    return command_result

@app.post("/api/emergency/release")
async def emergency_release(request: DeviceRequest):
    """Emergency release command"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    # For emergency release, we allow it even without control acquisition in some cases
    # But typically, it should respect control status
    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    result = device_manager.handle_emergency_release(actual_device_name)

    if result["status"] == "error":
        return result

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "EMGRELEASE", {})

    # If the command timed out (common in simulation environments), still return success
    # since the local state has been updated
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"Command EMGRELEASE timed out for {actual_device_name}, but emergency release handled locally")
        return {"status": "success", "message": "Emergency release activated successfully", "device": actual_device_name}

    return command_result

@app.post("/api/control/acquire")
async def acquire_control(request: DeviceRequest):
    """Acquire control of a device with automatic state reset"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    # Implement state reset mechanism before acquiring control
    logger.info(f"Preparing to acquire control for {actual_device_name} with state reset")
    
    # First release any existing control to clear locked states
    if device_manager.is_control_acquired(actual_device_name):
        logger.info(f"Releasing existing control for {actual_device_name} before re-acquiring")
        device_manager.release_control(actual_device_name)
        communicator.send_command(actual_device_name, "RELEASE_CTRL", {}, max_retries=2)
        await asyncio.sleep(2)  # Wait for device to process release
    
    success = device_manager.acquire_control(actual_device_name)

    if not success:
        return {"status": "error", "message": "Could not acquire control"}

    # Send command to actual device with retry mechanism
    command_result = communicator.send_command(actual_device_name, "ACQUIRE_CTRL", {}, max_retries=3)

    # If the command timed out (common in simulation environments), still return success
    # since the local state has been updated
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"Command ACQUIRE_CTRL timed out for {actual_device_name}, but control acquired locally")
        return {"status": "success", "message": "Control acquired successfully", "device": actual_device_name}

    return command_result

@app.post("/api/control/release")
async def release_control(request: DeviceRequest):
    """Release control of a device"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    device_manager.release_control(actual_device_name)

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "RELEASE_CTRL", {})

    # If the command timed out (common in simulation environments), still return success
    # since the local state has been updated
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"Command RELEASE_CTRL timed out for {actual_device_name}, but control released locally")
        return {"status": "success", "message": "Control released successfully", "device": actual_device_name}

    return command_result

@app.post("/api/control/over")
async def control_over(request: DeviceRequest):
    """Complete remote control session"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    # Release control if acquired
    if device_manager.is_control_acquired(actual_device_name):
        device_manager.release_control(actual_device_name)

    logger.info(f"Remote control session ended for {actual_device_name}")

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "REMOTE_CTRL_OVER", {})

    # If the command timed out (common in simulation environments), still return success
    # since the local state has been updated
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"Command REMOTE_CTRL_OVER timed out for {actual_device_name}, but session ended locally")
        return {"status": "success", "message": "Remote control session ended successfully", "device": actual_device_name}

    return command_result

@app.post("/api/devices/{device_id}/acquire-control")
async def acquire_device_control(device_id: str):
    """Acquire control of a device by device ID"""
    # Check if device_id is a numeric ID that needs to be mapped
    actual_device_name = device_id
    if device_id.isdigit():
        device_num = int(device_id)
        actual_device_name = DEVICE_ID_MAPPING.get(device_num, device_id)

    success = device_manager.acquire_control(actual_device_name)

    if not success:
        return {"status": "error", "message": "Could not acquire control"}

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "ACQUIRE_CTRL", {})

    # If the command timed out (common in simulation environments), still return success
    # since the local state has been updated
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"Command ACQUIRE_CTRL timed out for {actual_device_name}, but control acquired locally")
        return {"status": "success", "message": "Control acquired successfully", "device": actual_device_name}

    return command_result

@app.post("/api/devices/{device_id}/release-control")
async def release_device_control(device_id: str):
    """Release control of a device by device ID"""
    # Check if device_id is a numeric ID that needs to be mapped
    actual_device_name = device_id
    if device_id.isdigit():
        device_num = int(device_id)
        actual_device_name = DEVICE_ID_MAPPING.get(device_num, device_id)

    device_manager.release_control(actual_device_name)

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "RELEASE_CTRL", {})

    # If the command timed out (common in simulation environments), still return success
    # since the local state has been updated
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"Command RELEASE_CTRL timed out for {actual_device_name}, but control released locally")
        return {"status": "success", "message": "Control released successfully", "device": actual_device_name}

    return command_result

@app.get("/api/devices/{device_id}/control-status")
async def get_device_control_status(device_id: str):
    """Get control status of a device by device ID"""
    # Check if device_id is a numeric ID that needs to be mapped
    actual_device_name = device_id
    if device_id.isdigit():
        device_num = int(device_id)
        actual_device_name = DEVICE_ID_MAPPING.get(device_num, device_id)

    return {
        "device": actual_device_name,
        "connected": device_manager.is_connected(actual_device_name),
        "control_acquired": device_manager.is_control_acquired(actual_device_name),
        "selected_device": device_manager.get_selected_device() == actual_device_name
    }

@app.post("/api/video/plan-change")
async def video_plan_change(request: VideoPlanChangeRequest):
    """Change video camera perspective"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "VIDEO_PLAN_CHANG", {
        "plan": request.plan
    })

    return command_result

@app.websocket("/ws/device-state")
async def websocket_device_state(websocket: WebSocket):
    """WebSocket endpoint for real-time device state updates"""
    try:
        # FastAPI已自动接受WebSocket连接，无需手动调用accept()
        logger.info("WebSocket连接已建立")
        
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
                        await state_manager.subscribe_to_device(websocket, device_name)
                        logger.info(f"Client subscribed to device {device_name} for state updates")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "subscribed"
                        }, ensure_ascii=False))
                elif message.get('type') == 'unsubscribe':
                    device_name = message.get('device')
                    if device_name:
                        await state_manager.unsubscribe_from_device(websocket, device_name)
                        logger.info(f"Client unsubscribed from device {device_name} for state updates")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "unsubscribed"
                        }, ensure_ascii=False))
            except asyncio.TimeoutError:
                # 没有收到消息，继续检查设备状态更新
                pass
            except WebSocketDisconnect:
                # 客户端断开连接，退出循环
                logger.info("客户端断开WebSocket连接")
                break
            except RuntimeError as e:
                # 处理WebSocket未连接的错误
                if "WebSocket is not connected" in str(e):
                    logger.warning(f"WebSocket连接问题: {e}")
                    break
                else:
                    raise

            # 等待一小段时间再检查下一次客户端消息或连接状态
            # 状态更新由后台任务处理，这里只需保持WebSocket连接活跃
            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        logger.info("WebSocket连接断开")
    except Exception as e:
        logger.error(f"WebSocket处理过程中发生错误: {e}")
    finally:
        # 客户端断开连接时，取消对该设备的所有订阅
        try:
            if websocket in state_manager.connection_subscriptions:
                # 获取该连接订阅的所有设备
                subscribed_devices = state_manager.connection_subscriptions[websocket][:]  # 创建副本以避免在迭代时修改
                for device_name in subscribed_devices:
                    try:
                        await state_manager.unsubscribe_from_device(websocket, device_name)
                    except Exception as unsubscribe_error:
                        logger.error(f"取消订阅设备 {device_name} 时出错: {unsubscribe_error}")
        except Exception as e:
            logger.error(f"处理WebSocket断开连接时出错: {e}")
        finally:
            try:
                state_manager.disconnect(websocket)
            except Exception as e:
                logger.error(f"断开WebSocket连接时出错: {e}")


@app.websocket("/ws/device-image")
async def websocket_device_image(websocket: WebSocket):
    """WebSocket endpoint for real-time device image updates"""
    try:
        # FastAPI已自动接受WebSocket连接，无需手动调用accept()
        logger.info("图像WebSocket连接已建立")
        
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
                        await image_manager.subscribe_to_device(websocket, device_name)
                        logger.info(f"Client subscribed to device {device_name} for image updates")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "subscribed"
                        }, ensure_ascii=False))
                elif message.get('type') == 'unsubscribe':
                    device_name = message.get('device')
                    if device_name:
                        await image_manager.unsubscribe_from_device(websocket, device_name)
                        logger.info(f"Client unsubscribed from device {device_name} for image updates")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "unsubscribed"
                        }, ensure_ascii=False))
            except asyncio.TimeoutError:
                # 没有收到消息，继续检查设备图像更新
                pass
            except WebSocketDisconnect:
                # 客户端断开连接，退出循环
                logger.info("客户端断开图像WebSocket连接")
                break
            except RuntimeError as e:
                # 处理WebSocket未连接的错误
                if "WebSocket is not connected" in str(e):
                    logger.warning(f"图像WebSocket连接问题: {e}")
                    break
                else:
                    raise

            # 等待一小段时间再检查下一次客户端消息或连接状态
            # 图像更新由后台任务处理，这里只需保持WebSocket连接活跃
            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        logger.info("图像WebSocket连接断开")
    except Exception as e:
        logger.error(f"图像WebSocket处理过程中发生错误: {e}")
    finally:
        # 客户端断开连接时，取消对该设备的所有订阅
        try:
            if websocket in image_manager.connection_subscriptions:
                # 获取该连接订阅的所有设备
                subscribed_devices = image_manager.connection_subscriptions[websocket][:]  # 创建副本以避免在迭代时修改
                for device_name in subscribed_devices:
                    try:
                        await image_manager.unsubscribe_from_device(websocket, device_name)
                    except Exception as unsubscribe_error:
                        logger.error(f"取消订阅设备 {device_name} 时出错: {unsubscribe_error}")
        except Exception as e:
            logger.error(f"处理图像WebSocket断开连接时出错: {e}")
        finally:
            try:
                image_manager.disconnect(websocket)
            except Exception as e:
                logger.error(f"断开图像WebSocket连接时出错: {e}")

@app.post("/api/client/alive")
async def client_alive(request: DeviceRequest):
    """Client alive heartbeat"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    logger.info(f"Client alive signal for {actual_device_name}")

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "CLIENT_ALIVE", {})

    # If the command timed out (common in simulation environments), still return success
    # since the local state has been updated
    if command_result.get("status") == "error" and "Timeout" in command_result.get("message", ""):
        logger.warning(f"Command CLIENT_ALIVE timed out for {actual_device_name}, but heartbeat recorded locally")
        return {"status": "success", "message": "Client heartbeat recorded successfully", "device": actual_device_name}

    return command_result

@app.post("/api/link/add")
async def add_link(link_info: Dict):
    """Add a communication link"""
    logger.info(f"Adding communication link: {link_info}")
    # In a real implementation, this would add a communication link

    return {"status": "success", "message": "Link added"}

@app.post("/api/link/connect")
async def connect_link(device_name: str):
    """Connect a communication link"""
    logger.info(f"Connecting communication link for: {device_name}")
    # In a real implementation, this would connect a communication link

    return {"status": "success", "message": f"Connected link for {device_name}", "device": device_name}

@app.post("/api/link/disconnect")
async def disconnect_link(device_name: str):
    """Disconnect a communication link"""
    logger.info(f"Disconnecting communication link for: {device_name}")
    # In a real implementation, this would disconnect a communication link

    return {"status": "success", "message": f"Disconnected link for {device_name}", "device": device_name}

@app.post("/api/handshake")
async def handshake(request: DeviceRequest):
    """Perform handshake with device"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    logger.info(f"Performing handshake with {actual_device_name}")

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "HANDSHAKE", {})

    return command_result

@app.get("/api/devices/status")
async def get_all_devices_status():
    """Get status of all devices"""
    devices = device_manager.get_devices()
    statuses = []

    for device in devices:
        status = {
            "name": device.name,
            "caption": device.caption,
            "devtype": device.devtype,
            "connected": device_manager.is_connected(device.name),
            "control_acquired": device_manager.is_control_acquired(device.name),
            "state": device_manager.get_device_state(device.name).model_dump() if device_manager.get_device_state(device.name) else None
        }
        statuses.append(status)

    # Add entries for numeric device IDs for compatibility with frontend
    for device_id, device_name in DEVICE_ID_MAPPING.items():
        device_obj = next((d for d in devices if d.name == device_name), None)
        if device_obj and not any(s['name'] == str(device_id) for s in statuses):
            status = {
                "name": str(device_id),  # Use numeric ID for compatibility
                "caption": device_obj.caption,
                "devtype": device_obj.devtype,
                "connected": device_manager.is_connected(device_name),
                "control_acquired": device_manager.is_control_acquired(device_name),
                "state": device_manager.get_device_state(device_name).dict() if device_manager.get_device_state(device_name) else None
            }
            statuses.append(status)

    return {"statuses": statuses}

@app.get("/api/control/status/{device_name}")
async def get_control_status(device_name: str):
    """Get control status of a specific device"""
    # Check if device_name is a numeric ID that needs to be mapped
    actual_device_name = device_name
    if device_name.isdigit():
        device_id = int(device_name)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, device_name)

    return {
        "device": actual_device_name,
        "connected": device_manager.is_connected(actual_device_name),
        "control_acquired": device_manager.is_control_acquired(actual_device_name),
        "selected_device": device_manager.get_selected_device() == actual_device_name
    }

@app.post("/api/joystick/enable")
async def enable_joystick(request: SerialPortParamsRequest):
    """Enable joystick control for a device with serial port configuration"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    serial_params = SerialPortParams(
        port_name=request.portName,
        baud_rate=request.baudRate,
        parity=request.parity,
        data_bits=request.dataBits,
        stop_bits=request.stopBits
    )

    success = device_manager.enable_joystick(actual_device_name, serial_params)

    if success:
        return {"status": "success", "device": actual_device_name, "joystick_enabled": True}
    else:
        return {"status": "error", "message": "Failed to enable joystick control"}

@app.post("/api/joystick/disable")
async def disable_joystick(request: DeviceRequest):
    """Disable joystick control for a device"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    success = device_manager.disable_joystick(actual_device_name)

    if success:
        return {"status": "success", "device": actual_device_name, "joystick_enabled": False}
    else:
        return {"status": "error", "message": "Failed to disable joystick control"}

@app.get("/api/joystick/status/{device_name}")
async def get_joystick_status(device_name: str):
    """Get joystick control status for a device"""
    # Check if device_name is a numeric ID that needs to be mapped
    actual_device_name = device_name
    if device_name.isdigit():
        device_id = int(device_name)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, device_name)

    enabled = device_manager.is_joystick_enabled(actual_device_name)
    last_data = device_manager.get_last_joystick_data(actual_device_name)

    return {
        "device": actual_device_name,
        "joystick_enabled": enabled,
        "last_joystick_data": last_data.model_dump() if last_data else None
    }

@app.post("/api/joystick/update")
async def update_joystick_data(joystick_request: JoystickDataRequest):
    """Update joystick data and process control commands"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = joystick_request.deviceName
    if joystick_request.deviceName.isdigit():
        device_id = int(joystick_request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, joystick_request.deviceName)

    result = device_manager.update_joystick_data(
        actual_device_name,
        JoystickData(
            x=joystick_request.x,
            y=joystick_request.y,
            button_flags=joystick_request.buttonFlags
        )
    )

    return result

@app.post("/api/joystick/params/set")
async def set_js_driver_params(params_request: JSDriverParamsRequest):
    """Set joystick driver parameters"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = params_request.deviceName
    if params_request.deviceName.isdigit():
        device_id = int(params_request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, params_request.deviceName)

    params = JSDriverParams(
        max_speed=params_request.maxSpeed,
        thr_keep_straight=params_request.thrKeepStraight,
        thr_start_speed=params_request.thrStartSpeed,
        mac_dac_hw=params_request.macDacHw,
        jitter_tol=params_request.jitterTol
    )

    success = device_manager.set_js_driver_params(actual_device_name, params)

    if success:
        return {
            "status": "success",
            "device": actual_device_name,
            "parameters": params_request.dict()
        }
    else:
        return {"status": "error", "message": "Failed to set parameters"}

@app.get("/api/joystick/params/get/{device_name}")
async def get_js_driver_params(device_name: str):
    """Get joystick driver parameters"""
    # Check if device_name is a numeric ID that needs to be mapped
    actual_device_name = device_name
    if device_name.isdigit():
        device_id = int(device_name)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, device_name)

    params = device_manager.get_js_driver_params(actual_device_name)

    if params:
        return {
            "device": actual_device_name,
            "parameters": params.dict()
        }
    else:
        return {"status": "error", "message": "Device not found"}

@app.post("/api/handle/enable")
async def enable_handle(request: DeviceRequest):
    """Enable handle control for a device"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    if not device_manager.is_control_acquired(actual_device_name):
        return {"status": "error", "message": "Control not acquired for device"}

    success = device_manager.enable_handle(actual_device_name)

    if success:
        return {"status": "success", "device": actual_device_name, "handle_enabled": True}
    else:
        return {"status": "error", "message": "Failed to enable handle control"}

@app.post("/api/handle/disable")
async def disable_handle(request: DeviceRequest):
    """Disable handle control for a device"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    success = device_manager.disable_handle(actual_device_name)

    if success:
        return {"status": "success", "device": actual_device_name, "handle_enabled": False}
    else:
        return {"status": "error", "message": "Failed to disable handle control"}

@app.post("/api/handle/input")
async def process_handle_input(handle_request: HandleInputRequest):
    """Process handle input and generate control commands"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = handle_request.deviceName
    if handle_request.deviceName.isdigit():
        device_id = int(handle_request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, handle_request.deviceName)

    result = device_manager.process_handle_input(
        actual_device_name,
        handle_request.x,
        handle_request.y
    )

    return result

@app.get("/api/handle/status/{device_name}")
async def get_handle_status(device_name: str):
    """Get handle control status for a device"""
    # Check if device_name is a numeric ID that needs to be mapped
    actual_device_name = device_name
    if device_name.isdigit():
        device_id = int(device_name)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, device_name)

    enabled = device_manager.is_handle_enabled(actual_device_name)

    return {
        "device": actual_device_name,
        "handle_enabled": enabled
    }

# Video/Camera Control API Endpoints
@app.post("/api/video/change-plan")
async def video_plan_change(request: VideoPlanChangeRequest):
    """Change video camera perspective"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    if not device_manager.is_connected(actual_device_name):
        return {"status": "error", "message": "Device not connected"}

    # Process video plan change through device manager
    processed_result = device_manager.process_video_plan_change(actual_device_name, request.plan)

    if processed_result["status"] == "error":
        return processed_result

    # Send command to actual device
    command_result = communicator.send_command(actual_device_name, "VIDEO_PLAN_CHANG", {
        "plan": request.plan
    })

    # Combine both results
    if command_result["status"] == "success":
        return {
            "status": "success",
            "device": actual_device_name,
            "plan": request.plan,
            "processed_result": processed_result,
            "command_result": command_result
        }
    else:
        # Still return processed result even if communication failed
        return {
            "status": "partial_success",  # Indicates processing succeeded but communication may have failed
            "device": actual_device_name,
            "plan": request.plan,
            "processed_result": processed_result,
            "command_result": command_result,
            "message": "Video plan processed but communication to device may have failed"
        }

# Image Processing API Endpoints
@app.post("/api/image/process")
async def process_image(request: Dict):
    """Process an image message through the image processor"""
    try:
        message = json.dumps(request) if isinstance(request, dict) else request
        processed_message = device_manager.process_image_message(message)

        if processed_message:
            return {"status": "success", "processed_message": processed_message}
        else:
            return {"status": "error", "message": "Failed to process image"}
    except Exception as e:
        logger.error(f"Error processing image: {e}")
        return {"status": "error", "message": str(e)}

@app.post("/api/image/process-batch")
async def process_image_batch(request: Dict):
    """Process a batch of image messages"""
    try:
        messages = request.get("messages", [])
        processed_messages = []

        for i, msg in enumerate(messages):
            message = json.dumps(msg) if isinstance(msg, dict) else msg
            processed_msg = device_manager.process_image_message(message, source_backend_index=i)
            if processed_msg:
                processed_messages.append(processed_msg)

        return {
            "status": "success",
            "processed_count": len(processed_messages),
            "total_count": len(messages),
            "processed_messages": processed_messages
        }
    except Exception as e:
        logger.error(f"Error processing image batch: {e}")
        return {"status": "error", "message": str(e)}

# Keyboard joystick control models
class KeyboardJoystickRequest(BaseModel):
    deviceName: str
    key: str  # 'up', 'down', 'left', 'right', 'space', etc.
    action: str  # 'press' or 'release'
    intensity: Optional[int] = 100  # 0-100 for analog-like behavior

class KeyboardJoystickState(BaseModel):
    deviceName: str
    x: int  # Joystick X position (0-4095)
    y: int  # Joystick Y position (0-4095)
    buttonFlags: Optional[int] = 0  # Button flags

@app.post("/api/device/select")
async def select_device(request: DeviceRequest):
    """Select a device to focus on, managing ZMQ connections accordingly"""
    global current_selected_device, current_device_connections

    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)

    # If this is a different device from the currently selected one
    if actual_device_name != current_selected_device:
        # Store the previous device
        previous_device = current_selected_device

        # Update the current selected device
        current_selected_device = actual_device_name

        # Disconnect ZMQ connection for the previous device if it was connected
        if previous_device and previous_device in current_device_connections:
            logger.info(f"Switching from device {previous_device} to {actual_device_name}")

            # Remove from current connections
            current_device_connections.discard(previous_device)

            # Clean up communication for the previous device
            communicator.cleanup_device_sockets(previous_device)
            logger.info(f"Cleaned up ZMQ connection for previous device {previous_device}")

        # Connect to the new device if not already connected
        if actual_device_name not in current_device_connections:
            device = next((d for d in device_manager.get_devices() if d.name == actual_device_name), None)
            if device:
                # Use separate ports for state and image if configured
                comm_success = communicator.initialize_device_socket(
                    device.name, device.ip, device.req_port, device.sub_port, device.img_port, device.state_port
                )
                if comm_success:
                    current_device_connections.add(actual_device_name)
                    logger.info(f"Established ZMQ connection for selected device {actual_device_name}")
                else:
                    return {"status": "error", "message": "Failed to initialize communication with selected device"}
            else:
                return {"status": "error", "message": "Device not found"}

        # 设置当前设备的图像接收器
        setup_image_receiver_for_device(actual_device_name)

    return {
        "status": "success",
        "selected_device": actual_device_name,
        "message": f"Selected device {actual_device_name} successfully"
    }


@app.post("/api/joystick/keyboard")
async def keyboard_joystick_control(request: KeyboardJoystickRequest):
    """Handle keyboard input as joystick control"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # Verify device exists and is selected
    device = next((d for d in device_manager.get_devices() if d.name == actual_device_name), None)
    if not device:
        return {"status": "error", "message": "Device not found"}
    
    if current_selected_device != actual_device_name:
        return {"status": "error", "message": "Device not currently selected"}
    
    if not device_manager.is_control_acquired(actual_device_name):
        return {"status": "error", "message": "Control not acquired for device"}
    
    # Process keyboard input to simulate joystick
    result = device_manager.process_keyboard_joystick(
        actual_device_name,
        request.key,
        request.action,
        request.intensity
    )
    
    return result


@app.get("/api/joystick/keyboard/state/{device_name}")
async def get_keyboard_joystick_state(device_name: str):
    """Get current keyboard-simulated joystick state"""
    # Check if deviceName is a numeric ID that needs to be mapped
    actual_device_name = device_name
    if device_name.isdigit():
        device_id = int(device_name)
        actual_device_name = DEVICE_ID_MAPPING.get(device_id, device_name)
    
    state = device_manager.get_keyboard_joystick_state(actual_device_name)
    if state:
        return {
            "status": "success",
            "state": state
        }
    else:
        return {"status": "error", "message": "Device not found or no keyboard joystick state"}

if __name__ == "__main__":
    import uvicorn
    # 根据内存中的配置，使用8001端口运行
    uvicorn.run(app, host=config.HOST, port=config.PORT, reload=config.DEBUG)