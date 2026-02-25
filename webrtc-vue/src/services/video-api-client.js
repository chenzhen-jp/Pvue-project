// 视频API客户端，用于与remote_ctrl_api的视频功能交互
import remoteCtrlApi from './remote-ctrl-api-client';

class VideoApiClient {
  // 切换视频计划
  async changeVideoPlan(deviceName, plan) {
    try {
      const result = await remoteCtrlApi.changeVideoPlan(deviceName, plan);
      return result;
    } catch (error) {
      console.error('切换视频计划失败:', error);
      throw error;
    }
  }

  // 获取支持的视频计划
  async getSupportedVideoPlans() {
    // 这个功能目前需要直接返回支持的计划，因为remote_ctrl_api中没有专门的API
    return ['front', 'back', 'left', 'right'];
  }



  // 获取当前视频计划
  async getCurrentVideoPlan(deviceName) {
    // 这里需要根据实际的设备状态API来获取当前视频计划
    // 暂时返回默认值
    return {
      device: deviceName,
      currentPlan: 'front',
      supportedPlans: await this.getSupportedVideoPlans()
    };
  }
}

export default new VideoApiClient();