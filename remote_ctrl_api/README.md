# 综合远程设备控制系统

本系统提供了一个完整的后端解决方案，用于与远程设备进行三通道通信：

- **端口 6556**: 设备运行状态接收
- **端口 5559**: 设备图像数据接收  
- **端口 6555**: 设备控制指令发送

## 系统架构

### 核心组件

1. **DeviceController** (新) - 统一管理三个端口的综合控制器
2. **Communication** - ZeroMQ通信管理器
3. **DeviceManager** - 设备状态和连接管理
4. **ImageReceiver** - 图像数据接收处理器

### 端口功能

#### 状态端口 (6556)
- 接收设备实时运行状态
- 包括车辆速度、报警信息、PLC状态等
- 通过SUB套接字异步接收

#### 图像端口 (5559) 
- 接收设备摄像头图像数据
- 支持多种图像格式（JPEG, PNG等）
- 支持JSON和base64编码图像数据
- 提供同步和异步接收模式

#### 指令端口 (6555)
- 发送控制指令到设备
- 支持移动、转向、LED控制、紧急停止等多种指令
- 通过REQ套接字同步通信

## 安装依赖

```bash
pip install -r requirements.txt
```

## 快速开始

### 1. 启动Web API服务

```bash
cd remote_ctrl_api
python main.py
```

### 2. 使用综合控制器

```python
from device_controller import DeviceController

# 创建控制器实例
controller = DeviceController(ip="192.168.10.251")

# 添加图像回调函数
def image_callback(image):
    print(f"收到图像: {image.shape}")

controller.add_image_callback(image_callback)

# 连接设备
controller.connect_device("truck1")

# 开始接收图像
controller.start_image_receiving()

# 发送控制指令
result = controller.send_command(
    device_name="truck1",
    command="VEHICLE_MOVE_CHK", 
    params={"intVal1": 100, "intVal2": 100, "intVal3": 1}
)
```

### 3. 直接使用API

#### 连接设备
```bash
POST /api/device/connect
{
    "deviceName": "truck1"
}
```

#### 控制车辆移动
```bash
POST /api/vehicle/move
{
    "deviceName": "truck1",
    "intVal1": 100,
    "intVal2": 100,
    "intVal3": 1
}
```

#### 订阅实时状态
通过WebSocket `/ws/device-state` 订阅设备状态更新

## API端点

### 设备管理
- `GET /api/devices` - 获取所有设备列表
- `POST /api/device/connect` - 连接设备
- `POST /api/device/disconnect` - 断开设备

### 车辆控制
- `POST /api/vehicle/move` - 车辆移动控制
- `POST /api/vehicle/turn` - 车辆转向控制
- `POST /api/vehicle/stop` - 车辆停止
- `POST /api/vehicle/led` - LED控制

### 应急控制
- `POST /api/emergency/stop` - 紧急停止
- `POST /api/emergency/release` - 紧急释放

### 控制权限
- `POST /api/control/acquire` - 获取控制权
- `POST /api/control/release` - 释放控制权

### 状态查询
- `GET /api/devices/status` - 获取所有设备状态
- `WS /ws/device-state` - WebSocket实时状态更新

## WebSocket订阅

客户端可以通过WebSocket `/ws/device-state` 订阅设备状态更新：

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/device-state');

// 订阅特定设备
ws.send(JSON.stringify({type: 'subscribe', device: 'truck1'}));

// 取消订阅
ws.send(JSON.stringify({type: 'unsubscribe', device: 'truck1'}));
```

## 配置

系统支持以下环境变量配置：

- `REMOTE_CTRL_HOST` - 服务器主机 (默认: 0.0.0.0)
- `REMOTE_CTRL_PORT` - 服务器端口 (默认: 8000)
- `ZMQ_TIMEOUT` - ZeroMQ超时 (默认: 5000ms)
- `CORS_ORIGINS` - CORS允许源 (默认: *)

## 设备配置

在 `config.py` 中定义了默认设备配置：

```python
DEFAULT_DEVICES = [
    {
        "name": "truck1",
        "caption": "运输车1号", 
        "devtype": "Truck",
        "ip": "192.168.10.57",
        "req_port": 6555,  # 指令端口
        "sub_port": 6556   # 状态端口
    },
    # ...
]
```

注意：图像端口(5559)由ImageReceiver模块独立管理。

## 错误处理

系统会自动处理以下常见错误：
- 连接超时
- 设备未找到
- 无效指令
- 权限不足

## 日志

系统使用Python标准日志模块，可通过 `LOG_LEVEL` 环境变量控制日志级别。

## 扩展性

系统设计具有良好的扩展性：
- 可轻松添加新的设备类型
- 支持多种通信协议
- 模块化架构便于功能扩展
- 支持多设备并发操作