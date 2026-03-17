import { WebRtcStreamer } from '@/utils/WebRtcStreamer';

class WebRTCService {
  constructor() {
    this.serviceUrl = window.webrtcConfig?.url || 'http://192.168.10.72:9000';  // 更新为服务器IP地址
    this.isServiceAvailable = false;
    this.checkInterval = null;
  }

  // 检查webrtc-streamer服务是否可用
  async checkServiceAvailability() {
    try {
      const dummyVideo = document.createElement('video');
      const testStreamer = new WebRtcStreamer(dummyVideo, this.serviceUrl);
      const isAvailable = await testStreamer.testConnection().catch(error => {
        // 为保持界面简洁，不显示 webrtc-streamer 服务不可用的错误提示
        console.debug('WebRTC service test connection failed:', error.message);
        return false;
      });
      this.isServiceAvailable = isAvailable;
      
      // 清除临时元素
      dummyVideo.remove();
      
      // 根据用户偏好，不显示 'webrtc-streamer 服务不可用，请检查服务是否正在运行' 及其相关URL的错误提示信息，保持界面简洁
      return isAvailable;
    } catch (error) {
      // 为保持界面简洁，不显示 webrtc-streamer 服务不可用的错误提示
      // 仅在控制台记录
      console.debug('WebRTC service unavailable:', error.message);
      this.isServiceAvailable = false;
      return false;
    }
  }

  // 启动服务可用性检查
  startServiceCheck(intervalMs = 10000) {
    // 先执行一次检查
    this.checkServiceAvailability();
    
    // 定期检查服务可用性
    this.checkInterval = setInterval(() => {
      this.checkServiceAvailability();
    }, intervalMs);
  }

  // 停止服务可用性检查
  stopServiceCheck() {
    if (this.checkInterval) {
      clearInterval(this.checkInterval);
      this.checkInterval = null;
    }
  }

  // 获取当前服务可用性状态
  getServiceStatus() {
    return {
      isAvailable: this.isAvailable,
      serviceUrl: this.serviceUrl
    };
  }

  // 更新服务URL
  updateServiceUrl(newUrl) {
    this.serviceUrl = newUrl;
    // 重新检查服务可用性
    this.checkServiceAvailability();
  }
}

// 创建单例
const webRTCService = new WebRTCService();
export default webRTCService;