// 前端应用配置
import { webrtcConfig, streamConfig } from './webrtc-config.js';

const config = {
  // 后端API服务器配置
  API_BASE_URL: process.env.VUE_APP_API_BASE_URL || 'http://192.168.17.202:8000',
  
  // 设备相关配置
  DEVICE_POLLING_INTERVAL: 5000, // 设备状态轮询间隔（毫秒）
  TELEMETRY_POLLING_INTERVAL: 3000, // 遥测数据轮询间隔（毫秒）
  
  // WebSocket配置
  WEBSOCKET_RECONNECT_INTERVAL: 5000, // WebSocket重连间隔（毫秒）
  WEBSOCKET_MAX_RECONNECT_ATTEMPTS: 10 // WebSocket最大重连次数
};

// 将 WebRTC 配置添加到主配置对象
config.webrtc = webrtcConfig;
config.streams = streamConfig;

export default config;
export { webrtcConfig, streamConfig };