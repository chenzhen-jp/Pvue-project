# RTSP 设备控制系统 - 完整文档

## 📋 项目概述

这是一个全功能的 RTSP 设备远程控制系统，集成了后端 API服务、实时设备控制、WebRTC 视频传输和前端可视化界面。

### 核心功能
- 🎮 **多种控制方式**: 键盘、物理摇杆、触摸屏
- 📡 **实时监控**: 设备状态、视频流、位置信息
- 🎥 **WebRTC 视频**: 低延迟高清视频传输
- 🗺️ **3D 可视化**: Cesium 地图集成
- ⚡ **实时通信**: WebSocket + ZeroMQ
- 🔧 **工业协议**: Modbus TCP/RTU 支持

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        用户层                                │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  Web 前端   │  │  移动端      │  │  调试工具    │       │
│  └──────┬──────┘  └──────┬───────┘  └──────┬───────┘       │
└─────────┼────────────────┼──────────────────┼──────────────┘
          │                │                  │
┌─────────┼────────────────┼──────────────────┼──────────────┐
│         │  HTTP/WebSocket│  WebRTC          │              │
│  ┌──────▼────────────────▼──────────────────▼───────┐     │
│  │        设备控制系统 (rtsp-device-control-system) │     │
│  │  - FastAPI 框架 (端口：8000)                     │     │
│  │  - 设备管理、权限控制                            │     │
│  │  - WebSocket 状态推送                           │     │
│  │  - 图像数据处理                                  │     │
│  │  - ZMQ 通信 (端口：6555/6556)                    │     │
│  │  - Modbus 控制器                                │     │
│  │  - SMC60 手柄读取                               │     │
│  └───────────────────┬──────────────────────────────┘     │
└──────────────────────┼─────────────────────────────────────┘
                       │
┌──────────────────────▼─────────────────────────────────────┐
│                    设备层                                   │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  运输车    │  │  挖掘机      │  │  推土机      │      │
│  │  truck1-3  │  │  truck4-5    │  │  hoist1      │      │
│  └─────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 项目结构

```
test_rtsp/
├── config/                          # 配置管理中心 ✨
│   ├── unified-device-config.json   # 统一配置源
│   ├── config_manager.py           # 配置生成工具
│   ├── validate_configs.py         # 配置验证工具
│   └── CONFIG_MANAGEMENT.md        # 配置管理文档
│
├── rtsp-device-control-system/      # 设备控制系统 🎮
│   ├── core/
│   │   ├── device_manager.py       # 设备管理器
│   │   ├── joystick_device_controller.py  # 摇杆控制器
│   │   ├── modbus_controller.py    # Modbus 控制
│   │   ├── smc60_reader.py         # SMC60 数据读取
│   │   └── zmq_communicator.py     # ZMQ 通信
│   ├── api/
│   │   ├── control_routes.py       # 控制API 路由
│   │   ├── device_routes.py        # 设备 API 路由
│   │   └── routes.py               # 主路由
│   ├── models/
│   │   └── device_models.py        # 数据模型
│   ├── mywebsocket/
│   │   └── connection_manager.py   # WebSocket 管理
│   ├── utils/
│   │   └── config_loader.py        # 配置加载
│   ├── main.py                     # 主入口
│   └── config.py                   # 系统配置
│
├── webrtc-vue/                      # Vue.js 前端应用 🎨
│   ├── src/
│   │   ├── views/
│   │   │   └── IndexPage.vue       # 主页面
│   │   ├── components/
│   │   │   ├── ControlSection.vue  # 控制面板
│   │   │   └── ...                 # 其他组件
│   │   ├── services/
│   │   │   ├── device-control-logic.js   # 控制逻辑
│   │   │   ├── remote-ctrl-api-client.js # API 客户端
│   │   │   └── device-data-manager.js    # 数据管理
│   │   ├── utils/
│   │   │   ├── keyboard-security.js      # 键盘安全
│   │   │   └── ...                       # 工具函数
│   │   ├── config/
│   │   │   └── app-config.js       # 应用配置
│   │   ├── router/
│   │   │   └── index.js            # 路由配置
│   │   ├── store/
│   │   │   └── index.js            # 状态管理
│   │   ├── App.vue                 # 根组件
│   │   └── main.js                 # 入口文件
│   ├── public/
│   │   ├── devices-config.json     # 设备配置
│   │   └── index.html              # HTML 模板
│   ├── package.json                # Node 依赖
│   └── vue.config.js               # Vue 配置
│
├── INTEGRATED_README.md             # 本文档
└── README.md                        # 原始 README
```

---

## 🛠️ 技术栈

### 后端技术

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.8+ | 主要编程语言 |
| FastAPI | 最新 | Web API 框架 |
| ZeroMQ | 最新 | 高性能消息队列 |
| Modbus | TCP/RTU | 工业设备通信 |
| WebSocket | - | 实时双向通信 |
| Pydantic | v2 | 数据验证 |

### 前端技术

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue.js | 3.x | 前端框架 |
| Cesium | 最新 | 3D 地图引擎 |
| WebRTC | - | 实时视频传输 |
| Element Plus | 最新 | UI 组件库 |
| Axios | 最新 | HTTP 客户端 |
| Vuex | 4.x | 状态管理 |

### 通信协议

```
┌──────────────┐
│   客户端     │
└──────┬───────┘
       │ HTTP/HTTPS (RESTful API)
       │ WebSocket (实时状态)
       │ WebRTC (视频流)
┌──────▼───────┐
│  API服务器  │
└──────┬───────┘
       │ ZeroMQ (设备通信)
       │ Modbus TCP (设备控制)
┌──────▼───────┐
│   设备端     │
└──────────────┘
```

---

## 🚀 快速开始

### 环境准备

**系统要求**:
- Python 3.8+
- Node.js 16+
- Git

**安装步骤**:

```bash
# 1. 克隆项目
git clone <repository-url>
cd test_rtsp

# 2. 安装后端依赖
cd rtsp-device-control-system
pip install -r requirements.txt

# 3. 安装前端依赖
cd ../webrtc-vue
npm install
```

### 配置同步

```bash
# 从统一配置生成各子系统配置
cd ..
py -3 config\config_manager.py --sync-all

# 验证配置一致性
py -3 config\validate_configs.py
```

### 启动服务

#### 方式一：分别启动

```bash
# 终端 1 - 设备控制系统 (唯一后端)
cd rtsp-device-control-system
python main.py
# 运行在 http://localhost:8000

# 终端 2 - 前端开发服务器
cd webrtc-vue
npm run serve
# 运行在 http://localhost:8080
```

#### 方式二：一键启动脚本

```bash
# Windows
start_system.bat

# Linux/Mac
./start_system.sh
```

---

## 📖 使用指南

### 1. 设备连接与控制

```javascript
// 前端示例代码
import { remoteCtrlApi } from '@/services/remote-ctrl-api-client'

// 1. 连接设备
await remoteCtrlApi.connectDevice('truck1')

// 2. 获取控制权 (远摇模式)
await remoteCtrlApi.acquireControl('truck1')

// 3. 启用手柄
await remoteCtrlApi.enableJoystick('truck1', {
  portName: 'COM1',
  baudRate: 9600
})

// 4. 控制移动
await remoteCtrlApi.moveVehicle('truck1', {
  leftSpeed: 100,
  rightSpeed: 100
})

// 5. 停止
await remoteCtrlApi.stopVehicle('truck1')

// 6. 释放控制权
await remoteCtrlApi.releaseControl('truck1')
```

### 2. 键盘控制 (带安全验证)

```javascript
// 键盘事件处理
document.addEventListener('keydown', async (e) => {
  // 安全检查：确保有控制权且处于手动模式
  if (!hasControlPermission || !isManualMode) {
    console.warn('⚠️ 无权操作')
    return
  }
  
  // 映射按键到控制指令
  const keyMap = {
    'KeyW': () => moveForward(),
    'KeyS': () => moveBackward(),
    'KeyA': () => turnLeft(),
    'KeyD': () => turnRight()
  }
  
  if (keyMap[e.code]) {
    await keyMap[e.code]()
  }
})
```

### 3. WebSocket 订阅状态

```javascript
// 订阅设备状态更新
const ws = new WebSocket('ws://localhost:8000/ws/device-state')

ws.onopen = () => {
  // 订阅特定设备
  ws.send(JSON.stringify({
    type: 'subscribe',
    device: 'truck1'
  }))
}

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  console.log('设备状态更新:', data)
}
```

---

## 🎮 手柄归零检测机制

### 工作原理

当操作员松开摇杆时，系统自动检测并下发停止指令:

```
摇杆回中 → 数据检测 → 归零判定 → 下发停止 → 设备制动
```

### 双重阈值设计

#### 1. 死区阈值 (Dead Zone)
```python
dead_zone = 0.1  # 10% 的死区
# 用途：过滤微小抖动，防止误操作
```

#### 2. 归零检测阈值
```python
# 归一化值检测 (rtsp-device-control-system)
JOYSTICK_ZERO_THRESHOLD = 0.01  # 1% 精度
if abs(x) < 0.01 and abs(y) < 0.01:
    logger.info("🛑 手柄归零 - 下发停止")
    await stop_vehicle()

# 原始值检测 (范围 0-4095, 中心 2048)
JOYSTICK_DEAD_ZONE = 50  # ±50 波动容差
is_zero = (abs(x - 2048) < 50 and abs(y - 2048) < 50)
if is_zero:
    handle_vehicle_stop()
```

### 日志输出示例

```
INFO - 🎮 控制中：前进右转 | 左：2500 右：1800
INFO - 🛑 手柄归零检测：x=0.0023, y=0.0015 - 下发停止指令
INFO - 停止指令：{'status': 'success'}
```

---

## 🔐 安全机制

### 多层权限验证

```
┌────────────────────────────────────┐
│  1. 设备连接验证                   │
│     - 设备在线且可达               │
└──────────────┬─────────────────────┘
               ▼
┌────────────────────────────────────┐
│  2. 控制权验证                     │
│     - 已获取远摇(RMT)或平板 (PAD)  │
└──────────────┬─────────────────────┘
               ▼
┌────────────────────────────────────┐
│  3. 模式验证                       │
│     - 处于手动操控模式             │
└──────────────┬─────────────────────┘
               ▼
┌────────────────────────────────────┐
│  4. 急停状态检查                   │
│     - 未触发紧急停止               │
└──────────────┬─────────────────────┘
               ▼
┌────────────────────────────────────┐
│  5. PLC 通信检查                    │
│     - PLC 连接正常                  │
└──────────────┬─────────────────────┘
               ▼
┌────────────────────────────────────┐
│  6. 操作合法性验证                 │
│     - 仅允许合法控制键             │
└────────────────────────────────────┘
```

### 急停保护

- **硬件急停**: 摇杆 BTN_1 按钮触发
- **软件急停**: 前端急停按钮
- **自动急停**: 检测到危险状态自动触发

### 操作审计

所有控制操作都会记录:
- 操作时间戳
- 操作员身份
- 操作类型和参数
- 设备响应结果

---

## 📊 API 文档

### 设备管理 API

```http
# 获取设备列表
GET /api/devices

# 连接设备
POST /api/device/connect
{
  "deviceName": "truck1"
}

# 断开设备
POST /api/device/disconnect
{
  "deviceName": "truck1"
}

# 获取设备状态
GET /api/devices/status
```

### 控制权限 API

```http
# 获取控制权
POST /control/acquire
{
  "deviceName": "truck1"
}

# 释放控制权
POST /control/release
{
  "deviceName": "truck1"
}
```

### 车辆控制API

```http
# 移动控制
POST /control/move
{
  "deviceName": "truck1",
  "direction": "forward",
  "leftSpeed": 100,
  "rightSpeed": 100
}

# 停止
POST /control/stop
{
  "deviceName": "truck1"
}

# 转向
POST /control/turn
{
  "deviceName": "truck1",
  "direction": "left"
}

# 急停
POST /control/emergency
{
  "deviceName": "truck1",
  "action": "stop"
}

# 急停释放
POST /control/emergency
{
  "deviceName": "truck1",
  "action": "release"
}
```

### 手柄控制API

```http
# 启用手柄
POST /control/joystick/enable
{
  "port": "COM1",
  "baudrate": 9600
}

# 禁用手柄
POST /control/joystick/disable
{
  "deviceName": "truck1"
}

# 获取手柄状态
GET /control/joystick/status?deviceName=truck1

# 获取手柄数据
GET /control/joystick/data
```

---

## 🔧 配置管理

### 统一配置文件

所有设备和系统的核心配置都在 `config/unified-device-config.json`:

```json
{
  "devices": [
    {
      "name": "truck1",
      "caption": "运输车 1 号",
      "devtype": "Truck",
      "ip": "192.168.17.153",
      "ports": {
        "req_port": 6555,
        "sub_port": 6556,
        "image_port": 5559
      }
    }
    // ... 更多设备
  ]
}
```

### 配置同步命令

```bash
# 同步所有配置
py -3 config\config_manager.py --sync-all

# 生成特定配置
py -3 config\config_manager.py --generate-device-control
py -3 config\config_manager.py --generate-remote-ctrl
py -3 config\config_manager.py --generate-frontend-devices
py -3 config\config_manager.py --generate-frontend-streams
```

---

## 🧪 测试

### 后端测试

```bash
cd remote_ctrl_api
pytest tests/

cd rtsp-device-control-system
pytest tests/
```

### 前端测试

```bash
cd webrtc-vue
npm run test
npm run test:e2e  # E2E 测试
```

### 专项测试

- **键盘安全测试**: `webrtc-vue/src/utils/keyboard-security-test.html`
- **手柄模拟测试**: `remote_ctrl_api/joystick_simulator.py`

---

## 📝 开发指南

### 代码规范

**Python**:
- 遵循 PEP 8
- 使用 type hints
- 文档字符串完整

**JavaScript/Vue**:
- ESLint 检查
- Prettier 格式化
- Vue 官方风格指南

### Git 工作流

```bash
# 功能分支开发
git checkout -b feature/new-feature

# 提交更改
git commit -m "feat: add new feature"

# 推送并创建 PR
git push origin feature/new-feature
```

---

## 🐛 故障排除

### 常见问题

**Q: 键盘控制无效？**
A: 检查是否已获取控制权并处于手动模式

**Q: 手柄无响应？**
A: 检查串口连接和波特率设置

**Q: 视频流无法显示？**
A: 检查浏览器 WebRTC 支持和防火墙设置

**Q: 设备连接失败？**
A: 确认网络连通性和设备 IP 配置

### 调试技巧

1. **查看浏览器控制台** (F12)
2. **检查后端日志**
3. **监控网络请求**
4. **使用 Postman 测试 API**

---

## 📞 技术支持

### 重要文档

- [远摇控制权切换说明](./远摇控制权切换说明.md)
- [配置管理文档](./config/CONFIG_MANAGEMENT.md)
- [WebSocket 修复说明](./remote_ctrl_api/WEBSOCKET_FIX.md)

### 联系方式

如有问题请:
1. 查阅本文档
2. 搜索 Issue 列表
3. 提交新 Issue

---

## 📄 许可证

MIT License

---

*最后更新：2026-03-17*
*文档版本：v2.0*
