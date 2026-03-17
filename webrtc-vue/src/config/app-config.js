/**
 * 应用程序统一配置文件
 * 整合所有配置项，提供统一的配置访问接口
 */

import { APP_ENV } from './env/environment.js';
import { webrtcConfig, streamConfig } from './webrtc-config.js';
import devicesConfig from './devices.js';
import deviceStreamConfig from './stream-config.js';

// WebSocket配置（前端专用）
const WEBSOCKET_CONFIG = {
  PROTOCOL: APP_ENV.WEBSOCKET.PROTOCOL || (typeof window !== 'undefined' ? (window.location.protocol === 'https:' ? 'wss:' : 'ws:') : 'ws:'),
  HOST: APP_ENV.WEBSOCKET.HOST,
  PORT: APP_ENV.WEBSOCKET.PORT,
  ENDPOINT: APP_ENV.WEBSOCKET.ENDPOINT,
  IMAGE_ENDPOINT: '/ws/image-feed',  // 图像数据WebSocket端点
  RECONNECT_INTERVAL: APP_ENV.WEBSOCKET.RECONNECT_INTERVAL,
  MAX_RECONNECT_ATTEMPTS: APP_ENV.WEBSOCKET.MAX_RECONNECT_ATTEMPTS
};

// 障碍检测配置
const OBSTACLE_DETECTION_CONFIG = {
  CANVAS_WIDTH: APP_ENV.OBSTACLE.CANVAS_WIDTH,
  CANVAS_HEIGHT: APP_ENV.OBSTACLE.CANVAS_HEIGHT,
  CONTAINER_WIDTH: APP_ENV.OBSTACLE.CONTAINER_WIDTH,
  CONTAINER_HEIGHT: APP_ENV.OBSTACLE.CONTAINER_HEIGHT,
  ENABLE_PROCESSING: true,
  MAX_IMAGE_SIZE: APP_ENV.IMAGE.MAX_FILE_SIZE,
  REFRESH_RATE: APP_ENV.OBSTACLE.REFRESH_RATE,
  IMAGE_LOADING_TIMEOUT: APP_ENV.OBSTACLE.IMAGE_LOADING_TIMEOUT
};

// 日志配置
const LOG_CONFIG = {
  ENABLE_DEBUG: APP_ENV.UI.THEME === 'light' ? true : false, // 在light主题下启用调试
  ENABLE_INFO: true,
  ENABLE_ERROR: true
};

// API 配置
const API_CONFIG = {
  BASE_URL: APP_ENV.API.BASE_URL,
  TIMEOUT: APP_ENV.API.TIMEOUT,
  RETRY_COUNT: APP_ENV.API.RETRY_COUNT,
  RETRY_DELAY: APP_ENV.API.RETRY_DELAY,
  REMOTE_CTRL_API_URL: APP_ENV.API.REMOTE_CTRL_API_URL
};

// 图像配置
const IMAGE_PROCESSING_CONFIG = {
  DEFAULT_QUALITY: APP_ENV.IMAGE.DEFAULT_QUALITY,
  SUPPORTED_FORMATS: APP_ENV.IMAGE.SUPPORTED_FORMATS,
  MAX_FILE_SIZE: APP_ENV.IMAGE.MAX_FILE_SIZE,
  OBJECT_FIT: APP_ENV.IMAGE.OBJECT_FIT
};

// UI 配置
const UI_CONFIG = {
  ANIMATION_DURATION: APP_ENV.UI.ANIMATION_DURATION,
  LOADING_INDICATOR: APP_ENV.UI.LOADING_INDICATOR,
  THEME: APP_ENV.UI.THEME
};

// 合并所有配置
const appConfig = {
  // API 配置
  api: API_CONFIG,
  
  // WebRTC 配置
  webrtc: {
    ...webrtcConfig,
    streams: {
      ...streamConfig
    }
  },
  
  // 设备配置
  devices: {
    ...devicesConfig
  },
  
  // 设备视频流配置
  deviceStreams: deviceStreamConfig,
  
  // WebSocket配置
  websocket: WEBSOCKET_CONFIG,
  
  // 障碍检测配置
  obstacleDetection: OBSTACLE_DETECTION_CONFIG,
  
  // 图像处理配置
  imageProcessing: IMAGE_PROCESSING_CONFIG,
  
  // UI配置
  ui: UI_CONFIG,
  
  // 日志配置
  log: LOG_CONFIG,
  
  // 环境配置
  env: APP_ENV
};

// 同时设置到 window 对象（兼容旧代码）
if (typeof window !== 'undefined') {
  window.appConfig = appConfig;
  window.API_CONFIG = API_CONFIG;
  window.WEBSOCKET_CONFIG = WEBSOCKET_CONFIG;
  window.OBSTACLE_DETECTION_CONFIG = OBSTACLE_DETECTION_CONFIG;
  window.LOG_CONFIG = LOG_CONFIG;
  window.IMAGE_PROCESSING_CONFIG = IMAGE_PROCESSING_CONFIG;
  window.UI_CONFIG = UI_CONFIG;
}

export default appConfig;
export { 
  API_CONFIG, 
  WEBSOCKET_CONFIG, 
  OBSTACLE_DETECTION_CONFIG, 
  LOG_CONFIG, 
  IMAGE_PROCESSING_CONFIG, 
  UI_CONFIG,
  webrtcConfig, 
  streamConfig, 
  devicesConfig, 
  APP_ENV 
};