/**
 * 前端配置文件 - 为兼容旧代码而创建
 * 实际配置来自 app-config.js
 */

// 导入主配置
import appConfig from '@/config/app-config';

// 导出所需的配置项
export const IMAGE_CONFIG = {
  OBSTACLE_DETECTION: {
    CANVAS_WIDTH: appConfig.obstacleDetection.CANVAS_WIDTH || 370,
    CANVAS_HEIGHT: appConfig.obstacleDetection.CANVAS_HEIGHT || 410
  }
};

export const LOG_CONFIG = {
  ENABLE_DEBUG: appConfig.log.ENABLE_DEBUG || false
};