# 项目结构调整说明

## 📋 变更概述

已将双后端架构调整为单后端架构。

### 删除的模块
- ❌ `remote_ctrl_api` - 远程控制 API 服务 (已删除)

### 保留的模块
- ✅ `rtsp-device-control-system` - 设备控制系统 (唯一后端)
- ✅ `webrtc-vue` - 前端应用
- ✅ `config` - 配置管理

## 🔄 架构变化

### 之前 (双后端)
```
前端 → remote_ctrl_api (端口 8000) → rtsp-device-control-system (端口 8001)
```

### 现在 (单后端)
```
前端 → rtsp-device-control-system (端口 8000)
       └─ 直接处理设备控制、WebSocket、图像等所有功能
```

## 📝 主要修改

### 1. 文件删除
- 删除了整个 `remote_ctrl_api/` 目录及其所有内容

### 2. 文档更新
- 更新 `INTEGRATED_README.md`:
  - 移除双后端架构图
  - 简化为单后端结构说明
  - 更新启动说明 (只需启动一个后端)
  - 修正 WebSocket 连接地址为 `ws://localhost:8000`
  
- 创建新的 `README.md`:
  - 简短介绍项目
  - 链接到完整文档 `INTEGRATED_README.md`

### 3. 前端配置
- 前端配置文件保持不变 (`VUE_APP_REMOTE_CTRL_API_URL=http://192.168.17.202:8000`)
- 由于两个后端使用相同的 API 路径，前端无需修改

## 🎯 功能完整性

所有功能都已保留在 `rtsp-device-control-system` 中:

- ✅ 设备连接与管理
- ✅ 控制权获取/释放
- ✅ 车辆移动控制
- ✅ 紧急停止/释放
- ✅ 手柄数据读取 (SMC60)
- ✅ 手柄归零检测
- ✅ WebSocket 状态推送
- ✅ 图像数据传输
- ✅ Modbus 通信
- ✅ ZeroMQ 设备通信

## 🚀 启动方式

### 开发环境
```bash
# 终端 1 - 后端
cd rtsp-device-control-system
python main.py

# 终端 2 - 前端
cd webrtc-vue
npm run serve
```

### 生产环境
参考 [INTEGRATED_README.md](../INTEGRATED_README.md) 的部署说明。

## ⚠️ 注意事项

1. **端口占用**: 确保端口 8000 未被占用
2. **API 兼容性**: 前端调用的后端 API 路径完全兼容，无需修改
3. **配置文件**: 统一配置系统保持不变

## 📞 迁移帮助

如有任何问题或需要回滚，请参考 Git 历史记录。

---

*调整完成时间：2026-03-17*
*调整后版本：v2.0-single-backend*
