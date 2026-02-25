# WebSocket连接错误修复说明

## 问题描述
在后端API服务器运行过程中出现了以下警告和错误：
```
# Pydantic弃用警告
DeprecationWarning: The `dict` method is deprecated; use `model_dump` instead

# ASGI协议错误
ERROR: Expected ASGI message "websocket.send" or "websocket.close", but got 'websocket.accept'
```

## 错误原因
1. **Pydantic版本兼容性**：使用了Pydantic v2.0中已弃用的`.dict()`方法
2. **WebSocket连接冲突**：FastAPI自动接受了连接，但我们又手动调用`accept()`

## 修复措施

### 1. Pydantic兼容性修复
将所有`.dict()`调用替换为`.model_dump()`：
- `device_manager.get_device_state(device.name).dict()` → `.model_dump()`
- `standardized_state.dict()` → `.model_dump()`

### 2. WebSocket连接修复
移除重复的`websocket.accept()`调用，依赖FastAPI自动处理

### 3. 保持现有功能
- 连接管理逻辑保持不变
- 订阅/取消订阅功能正常工作
- 异常处理机制完善

## 修复的文件
- `D:\test_rtsp\remote_ctrl_api\main.py`
  - 第1223行：设备状态字典转换
  - 第1237行：设备状态字典转换  
  - 第82行：标准化状态字典转换
  - WebSocket端点函数中的accept调用移除

## 验证方法
1. 重启后端API服务器
2. 观察日志应无Pydantic弃用警告
3. WebSocket连接正常建立和断开
4. 设备状态更新和图像传输功能正常

## 注意事项
- 修复后需要重启服务器使更改生效
- Pydantic v2.0的model_dump()提供了更多选项参数
- 建议在生产环境中逐步部署并监控日志