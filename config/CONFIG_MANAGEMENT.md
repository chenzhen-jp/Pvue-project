# 项目配置管理规范

## 概述

本文档描述了项目的统一配置管理体系，旨在解决配置分散、重复和不一致的问题。

## 配置架构

```
项目根目录/
├── config/                          # 统一配置中心
│   ├── unified-device-config.json   # 核心统一配置文件
│   ├── config_manager.py           # 配置生成工具
│   └── validate_configs.py         # 配置验证工具
├── device_control_system/          # 设备控制系统
│   └── config/
│       └── device_info_config.json # 自动生成
├── remote_ctrl_api/               # 远程控制API
│   └── config/
│       ├── config.ini             # 自动生成
│       └── enhanced_config.ini    # 自动生成
└── webrtc-vue/                    # 前端系统
    ├── public/
    │   └── devices-config.json    # 自动生成
    └── src/config/
        └── generated-stream-config.js # 自动生成
```

## 统一配置文件结构

### unified-device-config.json

这是整个项目的配置中心，包含所有设备和系统配置信息。

```json
{
  "version": "1.0.0",
  "metadata": {
    "created": "2026-02-24",
    "description": "统一设备配置中心",
    "last_updated": "2026-02-24"
  },
  "devices": {
    "设备英文名": {
      "id": 数字ID,
      "name": "设备英文名",
      "display_name": "设备显示名称",
      "device_type": "设备类型",
      "network": {
        "ip": "IP地址",
        "ports": {
          "req": 请求端口,
          "state": 状态端口,
          "image": 图像端口
        }
      },
      "frontend": {
        "websocket": {
          "ip": "WebSocket IP",
          "port": WebSocket端口
        },
        "position": {
          "top": "顶部位置%",
          "left": "左侧位置%"
        },
        "status": "初始状态"
      },
      "video_streams": [
        {
          "id": "流ID",
          "type": "流类型",
          "url": "RTSP URL",
          "title": "流标题"
        }
      ]
    }
  },
  "system_config": {
    "server": { /* 服务器配置 */ },
    "communication": { /* 通信配置 */ },
    "image": { /* 图像配置 */ },
    "logging": { /* 日志配置 */ }
  }
}
```

## 配置管理工具

### config_manager.py

用于从统一配置生成各个子系统的配置文件。

#### 使用方法：

```bash
# 同步所有配置文件
python config/config_manager.py --sync-all

# 生成特定配置文件
python config/config_manager.py --generate-device-control
python config/config_manager.py --generate-remote-ctrl
python config/config_manager.py --generate-frontend-devices
python config/config_manager.py --generate-frontend-streams
```

### validate_configs.py

用于验证配置文件的一致性和完整性。

#### 使用方法：

```bash
# 验证所有配置
python config/validate_configs.py
```

## 配置更新流程

### 1. 添加新设备

1. 在 `config/unified-device-config.json` 中添加设备信息
2. 运行配置同步工具：
   ```bash
   python config/config_manager.py --sync-all
   ```
3. 验证配置一致性：
   ```bash
   python config/validate_configs.py
   ```

### 2. 修改设备配置

1. 修改 `config/unified-device-config.json` 中的相关配置
2. 同步配置到各子系统
3. 验证配置一致性

### 3. 部署流程

```bash
# 1. 验证当前配置
python config/validate_configs.py

# 2. 如果需要，同步配置
python config/config_manager.py --sync-all

# 3. 再次验证
python config/validate_configs.py

# 4. 部署各子系统
```

## 配置一致性保证

### 设备命名规范

- **英文名**：用于系统内部通信和标识（如 truck1, truck2）
- **显示名**：用于前端界面显示（如 运输车1号, 挖掘机1号）
- **数字ID**：用于数据库和索引（1, 2, 3...）

### 端口分配规范

```
请求端口 (req_port):   6555
状态端口 (state_port): 6556  
图像端口 (image_port): 5559
```

### 视频流命名规范

```
设备名-type
例如：truck1-default, truck1-front, truck1-back, truck1-garden
```

## 最佳实践

### 1. 配置修改原则

- ✅ 所有配置修改应在统一配置文件中进行
- ✅ 禁止直接修改自动生成的配置文件
- ✅ 每次修改后都要运行验证工具

### 2. 版本控制

- 统一配置文件应纳入版本控制
- 记录重要的配置变更
- 定期备份配置文件

### 3. 错误处理

- 配置验证失败时停止部署
- 保留配置变更的历史记录
- 建立配置回滚机制

## 常见问题

### Q: 为什么要有统一配置中心？

A: 避免配置分散导致的不一致问题，提高维护效率，确保各系统配置同步。

### Q: 如何处理紧急配置修改？

A: 
1. 临时修改可在各子系统中直接调整
2. 事后必须同步到统一配置中心
3. 运行验证工具确保一致性

### Q: 配置验证失败怎么办？

A:
1. 检查错误信息定位问题
2. 修正统一配置文件
3. 重新同步所有配置
4. 再次验证直到通过

## 附录

### 设备类型对照表

| 英文类型 | 中文类型 | 用途 |
|---------|---------|------|
| Truck | 运输车 | 货物运输 |
| Excavator | 挖掘机 | 土方作业 |
| Bulldozer | 推土机 | 平整作业 |
| Hoist | 吊车 | 起重作业 |

### 状态类型对照表

| 状态代码 | 显示文本 | 含义 |
|---------|---------|------|
| status-normal | 正常 | 设备运行正常 |
| status-poor | 欠佳 | 设备性能下降 |
| status-disconnected | 断开 | 设备连接断开 |
| status-warning | 警告 | 设备有警告信息 |
| status-error | 错误 | 设备出现错误 |

---
*文档版本：1.0.0*
*最后更新：2026-02-24*