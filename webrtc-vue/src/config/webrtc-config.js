// WebRTC 统一配置文件
const webrtcConfig = {
  // WebRTC Streamer 服务配置
  url: "http://192.168.10.64:9000",  // WebRTC Streamer服务地址
  options: "rtptransport=tcp&timeout=60",
  layoutextraoptions: "&width=320&height=0",
  defaultvideostream: "Bunny",
  // 连接超时配置
  connectionTimeout: 10000,
  // 重试配置
  maxRetries: 3,
  retryDelay: 2000
};

// 视频流通用配置
const streamConfig = {
  // 默认流配置
  default: {
    quality: 'medium',
    resolution: '720p',
    fps: 30
  },
  // 质量选项
  qualities: {
    low: { bitrate: '500k', resolution: '480p' },
    medium: { bitrate: '1000k', resolution: '720p' },
    high: { bitrate: '2000k', resolution: '1080p' }
  },
  // 支持的编解码器
  codecs: ['H264', 'VP8', 'VP9']
};

// 导出配置对象
export { webrtcConfig, streamConfig };

// 同时设置到 window 对象（兼容旧代码）
if (typeof window !== 'undefined') {
  window.WEBRTC_CONFIG = webrtcConfig;
  window.STREAM_OPTIONS = streamConfig;
  // 向后兼容
  window.webrtcConfig = webrtcConfig;
  window.streamConfig = streamConfig;
}