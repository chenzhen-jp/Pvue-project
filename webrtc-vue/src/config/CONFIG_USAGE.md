# 前端配置系统使用指南 (精简版)

## 📋 当前配置文件结构

```
src/config/
├── frontend-config.js          # 统一配置入口文件（推荐使用）
├── env/
│   └── environment.js          # 环境变量配置
├── device-id-mapping.js        # 设备ID映射配置
├── devices.js                  # 设备列表配置
├── device-status-config.js     # 设备状态字段配置
├── webrtc-config.js            # WebRTC配置
├── generated-stream-config.js  # 视频流配置（自动生成）
└── cesium-config.js            # 地图配置
```

## 🚀 推荐使用方式

### 1. 统一配置入口（推荐）

```javascript
// 导入统一配置
import FRONTEND_CONFIG from '@/config/frontend-config.js';

// 或者导入特定配置模块
import { API_CONFIG, DEVICE_CONFIG, STREAM_CONFIG } from '@/config/frontend-config.js';

// 使用示例
console.log(FRONTEND_CONFIG.API.BASE_URL);
console.log(FRONTEND_CONFIG.DEVICE.MAPPING.getName(1)); // 获取设备名称
```

### 2. 设备相关配置

```javascript
import { 
  getDeviceName, 
  getDeviceId, 
  getDeviceDisplayName,
  isValidDeviceId,
  getAllDeviceIds 
} from '@/config/frontend-config.js';

// 设备ID转换
const deviceName = getDeviceName(1); // 'truck1'
const deviceId = getDeviceId('truck1'); // '1'
const displayName = getDeviceDisplayName(1); // '运输车1号'
```

### 3. 视频流配置

```javascript
import { STREAM_CONFIG } from '@/config/frontend-config.js';

// 使用自动生成的视频流配置
const deviceStreams = STREAM_CONFIG.STREAMS[1]; // 获取设备1的流配置
```

## ⚠️ 已移除的配置文件

以下文件已被清理，不再使用：
- `app-config.js` - 已弃用的旧配置文件
- `index.js` - 旧的配置入口文件  
- `stream-config.js` - 手动维护的视频流配置（使用 generated-stream-config.js 替代）
- `USAGE.md` - 旧的使用说明文档

## 📝 最佳实践

1. **优先使用统一配置**：使用 `frontend-config.js` 作为主要配置入口
2. **使用自动生成的流配置**：视频流配置应使用 `generated-stream-config.js`
3. **避免硬编码**：所有配置值都应从配置系统获取

---
*文档版本：2.0.0*
*最后更新：2026-02-24*