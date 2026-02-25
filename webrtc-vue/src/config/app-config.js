/**
 * 应用配置文件
 * 提供向后兼容的应用级配置访问
 */

import FRONTEND_CONFIG from './frontend-config.js';
import { webrtcConfig, streamConfig } from './webrtc-config.js';

// 构建应用配置对象，保持向后兼容性
const appConfig = {
  // WebRTC 配置
  webrtc: webrtcConfig,
  
  // 流配置
  stream: streamConfig,
  
  // 设备流配置（从生成的配置中获取）
  deviceStreams: FRONTEND_CONFIG.STREAM.STREAMS || {},
  
  // API 配置
  api: {
    baseUrl: FRONTEND_CONFIG.API.BASE_URL,
    timeout: FRONTEND_CONFIG.API.TIMEOUT,
    remoteCtrlApiUrl: FRONTEND_CONFIG.API.REMOTE_CTRL_API_URL
  },
  
  // WebSocket 配置
  websocket: {
    protocol: FRONTEND_CONFIG.WEBSOCKET.PROTOCOL,
    host: FRONTEND_CONFIG.WEBSOCKET.HOST,
    port: FRONTEND_CONFIG.WEBSOCKET.PORT,
    endpoint: FRONTEND_CONFIG.WEBSOCKET.ENDPOINT,
    reconnectInterval: FRONTEND_CONFIG.WEBSOCKET.RECONNECT_INTERVAL
  },
  
  // 设备配置
  devices: {
    pollingInterval: FRONTEND_CONFIG.DEVICE.POLLING_INTERVAL,
    telemetryPollingInterval: FRONTEND_CONFIG.DEVICE.TELEMETRY_POLLING_INTERVAL,
    list: FRONTEND_CONFIG.DEVICE.LIST,
    mapping: FRONTEND_CONFIG.DEVICE.MAPPING
  },
  
  // UI 配置
  ui: {
    theme: FRONTEND_CONFIG.UI.THEME,
    colors: FRONTEND_CONFIG.UI.COLORS,
    animationDuration: FRONTEND_CONFIG.UI.ANIMATION_DURATION
  },
  
  // 图像配置
  image: {
    processing: FRONTEND_CONFIG.IMAGE.PROCESSING,
    obstacleDetection: FRONTEND_CONFIG.IMAGE.OBSTACLE_DETECTION
  },
  
  // 日志配置
  log: FRONTEND_CONFIG.LOG
};

// 同时导出到 window 对象以支持全局访问
if (typeof window !== 'undefined') {
  window.appConfig = appConfig;
}

export default appConfig;

// 为了向后兼容，也导出各个配置部分
export { 
  webrtcConfig as webrtc,
  streamConfig as stream
};