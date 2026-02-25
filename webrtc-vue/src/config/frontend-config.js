/**
 * 前端配置统一入口文件
 * 整合所有配置，提供统一访问接口
 */

// 核心配置模块
import { APP_ENV } from './env/environment.js';
import devicesConfig from './devices.js';
import { deviceIdToNameMap, deviceNameToIdMap, getDeviceName, getDeviceId, getDeviceDisplayName, isValidDeviceId, isValidDeviceName, getAllDeviceIds, getAllDeviceNames } from './device-id-mapping.js';

// 功能配置模块
import { webrtcConfig, streamConfig } from './webrtc-config.js';
import deviceStreamConfig from './generated-stream-config.js'; // 使用生成的配置
import { FIXED_DEVICE_STATUS_FIELDS, FIXED_ALERT_FIELDS } from './device-status-config.js';
import { cesiumConfig } from './cesium-config.js';

/**
 * API 配置
 */
const API_CONFIG = {
  BASE_URL: APP_ENV.API.BASE_URL,
  TIMEOUT: APP_ENV.API.TIMEOUT,
  RETRY_COUNT: APP_ENV.API.RETRY_COUNT,
  RETRY_DELAY: APP_ENV.API.RETRY_DELAY,
  REMOTE_CTRL_API_URL: APP_ENV.API.REMOTE_CTRL_API_URL
};

/**
 * WebSocket 配置
 */
const WEBSOCKET_CONFIG = {
  PROTOCOL: APP_ENV.WEBSOCKET.PROTOCOL || (typeof window !== 'undefined' ? (window.location.protocol === 'https:' ? 'wss:' : 'ws:') : 'ws:'),
  HOST: APP_ENV.WEBSOCKET.HOST,
  PORT: APP_ENV.WEBSOCKET.PORT,
  ENDPOINT: APP_ENV.WEBSOCKET.ENDPOINT,
  IMAGE_ENDPOINT: '/ws/image-feed',
  RECONNECT_INTERVAL: APP_ENV.WEBSOCKET.RECONNECT_INTERVAL,
  MAX_RECONNECT_ATTEMPTS: APP_ENV.WEBSOCKET.MAX_RECONNECT_ATTEMPTS
};

/**
 * 设备相关配置
 */
const DEVICE_CONFIG = {
  POLLING_INTERVAL: 5000, // 设备状态轮询间隔（毫秒）
  TELEMETRY_POLLING_INTERVAL: 3000, // 遥测数据轮询间隔（毫秒）
  STATUS_FIELDS: FIXED_DEVICE_STATUS_FIELDS,
  ALERT_FIELDS: FIXED_ALERT_FIELDS,
  // 合并设备列表和映射配置
  LIST: devicesConfig.devices,
  MAPPING: {
    idToName: deviceIdToNameMap,
    nameToId: deviceNameToIdMap,
    getName: getDeviceName,
    getId: getDeviceId,
    getDisplayName: getDeviceDisplayName,
    isValidId: isValidDeviceId,
    isValidName: isValidDeviceName,
    getAllIds: getAllDeviceIds,
    getAllNames: getAllDeviceNames
  }
};

/**
 * 视频流配置
 */
const STREAM_CONFIG = {
  WEBRTC: webrtcConfig,
  STREAMS: deviceStreamConfig, // 使用生成的配置
  OPTIONS: streamConfig
};

/**
 * 图像处理配置
 */
const IMAGE_CONFIG = {
  PROCESSING: {
    DEFAULT_QUALITY: APP_ENV.IMAGE.DEFAULT_QUALITY,
    SUPPORTED_FORMATS: APP_ENV.IMAGE.SUPPORTED_FORMATS,
    MAX_FILE_SIZE: APP_ENV.IMAGE.MAX_FILE_SIZE,
    OBJECT_FIT: APP_ENV.IMAGE.OBJECT_FIT
  },
  OBSTACLE_DETECTION: {
    CANVAS_WIDTH: APP_ENV.OBSTACLE.CANVAS_WIDTH,
    CANVAS_HEIGHT: APP_ENV.OBSTACLE.CANVAS_HEIGHT,
    CONTAINER_WIDTH: APP_ENV.OBSTACLE.CONTAINER_WIDTH,
    CONTAINER_HEIGHT: APP_ENV.OBSTACLE.CONTAINER_HEIGHT,
    REFRESH_RATE: APP_ENV.OBSTACLE.REFRESH_RATE,
    IMAGE_LOADING_TIMEOUT: APP_ENV.OBSTACLE.IMAGE_LOADING_TIMEOUT
  }
};

/**
 * UI 配置
 */
const UI_CONFIG = {
  THEME: APP_ENV.UI.THEME,
  ANIMATION_DURATION: APP_ENV.UI.ANIMATION_DURATION,
  LOADING_INDICATOR: APP_ENV.UI.LOADING_INDICATOR,
  COLORS: {
    // 深色主题配色（符合用户偏好）
    BACKGROUND: '#151b2d',
    TEXT: '#e0e0e0',
    PRIMARY: '#00d4ff',
    SUCCESS: '#4CAF50',
    WARNING: '#FFEB3B',
    ERROR: '#F44336',
    DANGER: '#ff4757'
  }
};

/**
 * 日志配置
 */
const LOG_CONFIG = {
  ENABLE_DEBUG: APP_ENV.UI.THEME === 'light',
  ENABLE_INFO: true,
  ENABLE_ERROR: true
};

/**
 * 主配置对象
 */
const FRONTEND_CONFIG = {
  // 环境配置
  ENV: APP_ENV,
  
  // 核心服务配置
  API: API_CONFIG,
  WEBSOCKET: WEBSOCKET_CONFIG,
  
  // 设备相关配置
  DEVICE: DEVICE_CONFIG,
  
  // 多媒体配置
  STREAM: STREAM_CONFIG,
  IMAGE: IMAGE_CONFIG,
  
  // 地图配置
  CESIUM: cesiumConfig,
  
  // 界面配置
  UI: UI_CONFIG,
  
  // 日志配置
  LOG: LOG_CONFIG
};

/**
 * 为浏览器环境提供全局访问（向后兼容）
 */
if (typeof window !== 'undefined') {
  window.FRONTEND_CONFIG = FRONTEND_CONFIG;
  window.DEVICE_CONFIG = DEVICE_CONFIG;
  window.STREAM_CONFIG = STREAM_CONFIG;
}

export default FRONTEND_CONFIG;

// 便捷导出常用配置
export { 
  API_CONFIG,
  WEBSOCKET_CONFIG, 
  DEVICE_CONFIG,
  STREAM_CONFIG,
  IMAGE_CONFIG,
  UI_CONFIG,
  LOG_CONFIG,
  APP_ENV
};

// 设备相关便捷导出
export { 
  getDeviceName,
  getDeviceId,
  getDeviceDisplayName,
  isValidDeviceId,
  isValidDeviceName,
  getAllDeviceIds,
  getAllDeviceNames
};