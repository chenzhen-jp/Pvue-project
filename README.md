<<<<<<< HEAD
# RTSP设备控制系统

## 项目简介

这是一个完整的RTSP设备控制系统，包含后端API服务、设备控制模块和前端Web界面。

## 项目结构

```
├── config/                  # 配置管理模块
├── device_control_system/   # 设备控制系统后端 (FastAPI)
├── remote_ctrl_api/         # 远程控制API服务 (FastAPI)
└── webrtc-vue/             # 前端Vue.js应用
```

## 技术栈

### 后端
- **Python 3.8+**
- **FastAPI** - 高性能Web框架
- **WebSocket** - 实时通信
- **Modbus** - 工业设备通信协议
- **ZeroMQ** - 消息队列通信

### 前端
- **Vue.js 2.x**
- **Cesium** - 3D地图可视化
- **WebRTC** - 实时视频流传输
- **Element UI** - 组件库

## 功能特性

- 🎮 多种控制方式：键盘、摇杆、触摸屏
- 📡 实时设备状态监控
- 🎥 WebRTC视频流传输
- 🗺️ 3D地图可视化展示
- ⚡ WebSocket实时通信
- 🔧 Modbus设备控制
- 📊 数据统计与分析

## 快速开始

### 环境要求
- Python 3.8+
- Node.js 14+
- Git

### 后端启动

```bash
# 进入后端目录
cd device_control_system

# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

### 前端启动

```bash
# 进入前端目录
cd webrtc-vue

# 安装依赖
npm install

# 启动开发服务器
npm run serve
```

## 跨平台启动脚本

项目提供了跨平台的一键启动脚本：

- **Windows**: `run.bat`
- **Linux/Mac**: `run.sh`

## API文档

后端服务启动后，可通过以下地址访问API文档：
- Device Control API: http://localhost:8000/docs
- Remote Control API: http://localhost:8001/docs

## 配置说明

所有配置文件位于 `config/` 目录下，支持环境变量覆盖。

## 开发指南

### 代码规范
- Python: 遵循PEP 8规范
- JavaScript: 使用ESLint检查
- Vue: 遵循Vue官方风格指南

### 测试
```bash
# 运行后端测试
cd device_control_system
pytest tests/

# 运行前端测试
cd webrtc-vue
npm run test
```

## 部署说明

### 生产环境部署
1. 构建前端静态文件
2. 配置Nginx反向代理
3. 设置环境变量
4. 启动后端服务

### Docker部署
```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d
```

## 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 联系方式

如有问题或建议，请提交 Issue 或联系开发者。
=======
# rtsp-device-control-system
>>>>>>> 4ed75b32653e33bbc59aa56181e9edabf5bda812
