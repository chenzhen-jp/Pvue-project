# 项目配置管理系统

## 📋 概述

本项目采用统一配置管理模式，通过单一配置源管理所有子系统的配置，确保配置的一致性和可维护性。

## 🏗️ 系统架构

```
config/                           # 配置管理中心
├── unified-device-config.json    # 核心统一配置文件 ✨
├── config_manager.py            # 配置生成工具 🔧
├── validate_configs.py          # 配置验证工具 ✅
└── CONFIG_MANAGEMENT.md         # 配置管理文档 📖

生成的配置文件：
├── device_control_system/config/device_info_config.json
├── remote_ctrl_api/config/generated_config.ini
├── webrtc-vue/public/devices-config.json
└── webrtc-vue/src/config/generated-stream-config.js
```

## 🚀 快速开始

### 1. 配置同步
```bash
# 同步所有配置文件
py -3 config\config_manager.py --sync-all

# 生成特定配置
py -3 config\config_manager.py --generate-device-control
py -3 config\config_manager.py --generate-remote-ctrl
py -3 config\config_manager.py --generate-frontend-devices
py -3 config\config_manager.py --generate-frontend-streams
```

### 2. 配置验证
```bash
# 验证所有配置一致性
py -3 config\validate_configs.py
```

## 📁 配置文件说明

### 统一配置文件 (核心)
**文件**: `config/unified-device-config.json`

包含所有设备和系统的核心配置信息，是整个配置系统的唯一真相源。

### 自动生成的配置文件

1. **设备控制系统配置**
   - 位置: `device_control_system/config/device_info_config.json`
   - 用途: 设备连接和状态管理

2. **远程控制API配置**
   - 位置: `remote_ctrl_api/config/generated_config.ini`
   - 用途: API服务器和设备通信配置

3. **前端设备配置**
   - 位置: `webrtc-vue/public/devices-config.json`
   - 用途: 前端界面设备显示

4. **前端视频流配置**
   - 位置: `webrtc-vue/src/config/generated-stream-config.js`
   - 用途: 视频流播放配置

## 🔧 管理工具

### 配置生成器 (`config_manager.py`)

自动化工具，负责：
- 从统一配置生成各子系统配置
- 保持配置格式一致性
- 减少人工配置错误

### 配置验证器 (`validate_configs.py`)

验证工具，负责：
- 检查配置文件完整性
- 验证各系统配置一致性
- 发现潜在的配置冲突

## 🔄 配置更新流程

```mermaid
graph LR
    A[修改统一配置] --> B[运行配置同步]
    B --> C[验证配置一致性]
    C --> D{验证通过?}
    D -->|是| E[部署各子系统]
    D -->|否| F[修正配置问题]
    F --> B
```

### 标准操作步骤：

1. **修改配置**: 只在 `config/unified-device-config.json` 中修改
2. **同步配置**: 运行 `config_manager.py --sync-all`
3. **验证配置**: 运行 `validate_configs.py`
4. **部署系统**: 验证通过后部署各子系统

## ⚠️ 注意事项

### 禁止操作
- ❌ 不要手动修改自动生成的配置文件
- ❌ 不要在多个地方维护相同配置
- ❌ 不要在没有验证的情况下部署

### 推荐做法
- ✅ 所有配置变更都在统一配置文件中进行
- ✅ 每次修改后都要运行验证工具
- ✅ 保持配置文件版本控制
- ✅ 定期备份重要配置

## 📊 当前配置状态

✅ **设备数量**: 6个设备
✅ **配置一致性**: 通过验证
✅ **生成文件**: 4个配置文件已同步
✅ **验证状态**: 所有检查通过

### 设备清单
- `truck1` - 运输车1号
- `truck2` - 运输车2号  
- `truck3` - 运输车3号
- `truck4` - 挖掘机1号
- `truck5` - 挖掘机2号
- `hoist1` - 推土机1号

## 🆘 故障排除

### 常见问题

**Q: 配置验证失败怎么办？**
A: 检查错误信息，修正统一配置文件，重新同步和验证

**Q: 需要紧急配置修改怎么办？**
A: 可以临时修改子系统配置，但事后必须同步到统一配置

**Q: 如何添加新设备？**
A: 在统一配置文件中添加设备信息，然后同步所有配置

### 联系支持
如有配置管理问题，请参考 `CONFIG_MANAGEMENT.md` 文档或联系项目维护者。

---
*最后更新: 2026-02-24*
*配置管理系统版本: 1.0.0*