/**
 * 前端环境配置文件
 * 用于管理不同环境下的配置变量
 */

// 从环境变量获取配置，如果没有则使用默认值
const getEnvVar = (name, defaultValue) => {
  // 优先从 process.env 获取（构建时注入）
  if (process.env[name]) {
    return process.env[name];
  }
  
  // 其次从 window.APP_ENV 获取（运行时注入）
  if (typeof window !== 'undefined' && window.APP_ENV && window.APP_ENV[name]) {
    return window.APP_ENV[name];
  }
  
  // 最后使用默认值
  return defaultValue;
};

// API 相关配置
export const API_CONFIG = {
  BASE_URL: getEnvVar('VUE_APP_API_BASE_URL', 'http://192.168.10.64:8000/api'),
  TIMEOUT: parseInt(getEnvVar('VUE_APP_API_TIMEOUT', '10000'), 10),
  RETRY_COUNT: parseInt(getEnvVar('VUE_APP_API_RETRY_COUNT', '3'), 10),
  RETRY_DELAY: parseInt(getEnvVar('VUE_APP_API_RETRY_DELAY', '1000'), 10),
  REMOTE_CTRL_API_URL: getEnvVar('VUE_APP_REMOTE_CTRL_API_URL', 'http://192.168.10.64:8000/api')
};

// WebSocket 相关配置
export const WS_CONFIG = {
  PROTOCOL: getEnvVar('VUE_APP_WS_PROTOCOL', ''),
  HOST: getEnvVar('VUE_APP_WS_HOST', '192.168.10.64'),
  PORT: parseInt(getEnvVar('VUE_APP_WS_PORT', '8000'), 10),
  ENDPOINT: getEnvVar('VUE_APP_WS_ENDPOINT', '/ws/device-state'),
  RECONNECT_INTERVAL: parseInt(getEnvVar('VUE_APP_WS_RECONNECT_INTERVAL', '5000'), 10),
  MAX_RECONNECT_ATTEMPTS: parseInt(getEnvVar('VUE_APP_WS_MAX_RECONNECT_ATTEMPTS', '10'), 10)
};

// 图像处理相关配置
export const IMAGE_CONFIG = {
  DEFAULT_QUALITY: parseInt(getEnvVar('VUE_APP_IMAGE_DEFAULT_QUALITY', '90'), 10),
  SUPPORTED_FORMATS: getEnvVar('VUE_APP_IMAGE_SUPPORTED_FORMATS', 'jpeg,jpg,png,gif').split(','),
  MAX_FILE_SIZE: parseInt(getEnvVar('VUE_APP_IMAGE_MAX_FILE_SIZE', '10485760'), 10), // 10MB
  OBJECT_FIT: getEnvVar('VUE_APP_IMAGE_OBJECT_FIT', 'contain')
};

// 障碍检测相关配置
export const OBSTACLE_CONFIG = {
  CANVAS_WIDTH: parseInt(getEnvVar('VUE_APP_OBSTACLE_CANVAS_WIDTH', '300'), 10),
  CANVAS_HEIGHT: parseInt(getEnvVar('VUE_APP_OBSTACLE_CANVAS_HEIGHT', '250'), 10),
  CONTAINER_WIDTH: parseInt(getEnvVar('VUE_APP_OBSTACLE_CONTAINER_WIDTH', '370'), 10),
  CONTAINER_HEIGHT: parseInt(getEnvVar('VUE_APP_OBSTACLE_CONTAINER_HEIGHT', '410'), 10),
  REFRESH_RATE: parseInt(getEnvVar('VUE_APP_OBSTACLE_REFRESH_RATE', '30'), 10),
  IMAGE_LOADING_TIMEOUT: parseInt(getEnvVar('VUE_APP_OBSTACLE_IMAGE_LOADING_TIMEOUT', '10000'), 10)
};

// UI 相关配置
export const UI_CONFIG = {
  ANIMATION_DURATION: parseInt(getEnvVar('VUE_APP_UI_ANIMATION_DURATION', '300'), 10),
  LOADING_INDICATOR: getEnvVar('VUE_APP_UI_LOADING_INDICATOR', 'spinner'),
  THEME: getEnvVar('VUE_APP_THEME', 'dark')  // 默认使用深色主题（符合用户偏好）
};

// 整合所有配置
export const APP_ENV = {
  API: API_CONFIG,
  WEBSOCKET: WS_CONFIG,
  IMAGE: IMAGE_CONFIG,
  OBSTACLE: OBSTACLE_CONFIG,
  UI: UI_CONFIG
};

// 为浏览器环境提供全局访问（兼容旧代码）
if (typeof window !== 'undefined') {
  window.APP_ENV = APP_ENV;
  window.API_CONFIG = API_CONFIG;
  window.WEBSOCKET_CONFIG = WS_CONFIG;
  window.IMAGE_CONFIG = IMAGE_CONFIG;
  window.OBSTACLE_CONFIG = OBSTACLE_CONFIG;
  window.UI_CONFIG = UI_CONFIG;
  
  // 向后兼容旧的命名
  window.WS_CONFIG = WS_CONFIG;
}

export default APP_ENV;