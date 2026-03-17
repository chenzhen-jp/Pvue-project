// WebRTC 统一配置文件
const webrtcConfig = {
  // WebRTC Streamer 服务配置
  url: "http://192.168.17.202:9000",  // 更新为服务器IP地址
  options: "rtptransport=tcp&timeout=60",
  layoutextraoptions: "&width=320&height=0",
  defaultvideostream: "Bunny"
};

// 视频流配置 - 已迁移到专门的 stream-config.js 文件
const streamConfig = {
  streams: []  // 空数组，实际配置在 stream-config.js 中
};

// 导出配置对象
export { webrtcConfig, streamConfig };

// 同时设置到 window 对象（兼容旧代码）
if (typeof window !== 'undefined') {
  window.webrtcConfig = webrtcConfig;
  window.streamConfig = streamConfig;
}