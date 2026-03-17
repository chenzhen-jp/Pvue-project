// Remote Control API 客户端适配器
import appConfig from '@/config';

class RemoteCtrlApiClient {
  constructor() {
    // 使用 remote_ctrl_api 的端口（根据错误信息显示是 8000）
    // 注意：baseUrl 应该包含 /api 前缀，因为后端路由都是 /api/*
    this.baseUrl = process.env.VUE_APP_REMOTE_CTRL_API_URL || 'http://192.168.17.202:8000/api';
  }
  
  // 通用请求方法
  async request(endpoint, options = {}) {
    // 规范化 endpoint 处理，确保路径正确拼接
    const normalizedEndpoint = endpoint.startsWith('/') ? endpoint : '/' + endpoint;
    const url = `${this.baseUrl}${normalizedEndpoint}`;
    console.log('API请求开始:', url); // 添加请求开始的日志
    const defaultOptions = {
      headers: {
        'Content-Type': 'application/json',
      },
    };

    const requestOptions = {
      ...defaultOptions,
      ...options,
    };

    try {
      const response = await fetch(url, requestOptions);
      console.log('API响应状态:', response.status, 'URL:', url); // 添加响应状态日志
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        console.error('API请求失败响应:', errorData, 'URL:', url); // 添加失败响应日志
        throw new Error(errorData.message || `HTTP error! status: ${response.status}`);
      }
      
      const responseData = await response.json();
      console.log('API请求成功响应:', responseData, 'URL:', url); // 添加成功响应日志
      return responseData;
    } catch (error) {
      console.error(`API请求失败: ${url}`, error);
      console.error('API请求失败详情:', error.stack); // 添加错误堆栈日志
      throw error;
    }
  }

  // 获取设备列表
  async getDevices() {
    return this.request('/devices');
  }

  // 连接设备
  async connectDevice(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request('/device/connect', {
      method: 'POST',
      body: JSON.stringify({ deviceName: deviceId })
    });
  }

  // 断开设备连接
  async disconnectDevice(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request('/device/disconnect', {
      method: 'POST',
      body: JSON.stringify({ deviceName: deviceId })
    });
  }

  // 获取设备状态
  async getDeviceState(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request(`/device/state/${deviceId}`);
  }

  // 控制车辆移动 - 匹配测试脚本的参数格式
  async vehicleMove(deviceName, params) {
    // 确保设备ID 以字符串形式传递，保持与后端的一致性
   const deviceId = String(deviceName);
    // 使用正确的 API 路径：/api/control/move
    // 参数格式：{ direction: "forward", speed: 500 }
   return this.request('/control/move', {
     method: 'POST',
     body: JSON.stringify({
       deviceName: deviceId,
        direction: params.direction || params.move_direction || 'forward',
        speed: params.speed !== undefined ? params.speed: (params.move_speed || 3450)
      })
    });
  }
  
  // 控制车辆转向
  async vehicleTurn(deviceName, params) {
    // 确保设备ID 以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    // 使用正确的 API 路径：/api/control/turn
    return this.request('/control/turn', {
      method: 'POST',
      body: JSON.stringify({
        deviceName: deviceId,
        ...params
      })
    });
  }
  
  // 控制车辆停止
  async vehicleStop(deviceName, params) {
    // 确保设备ID 以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    // 使用正确的 API 路径：/api/control/stop
    return this.request('/control/stop', {
      method: 'POST',
      body: JSON.stringify({
        deviceName: deviceId,
        ...params
      })
    });
  }
  
  // 控制车辆 LED
  async vehicleLED(deviceName, params) {
    // 确保设备ID 以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    // 使用正确的 API 路径：/api/control/led
    return this.request('/control/led', {
      method: 'POST',
      body: JSON.stringify({
        deviceName: deviceId,
        ...params
      })
    });
  }

  // 紧急停止
  async emergencyStop(deviceName) {
    // 确保设备ID 以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    // 使用正确的 API 路径：/api/control/emergency，通过 action 参数区分操作
    return this.request('/control/emergency', {
      method: 'POST',
      body: JSON.stringify({ deviceName: deviceId, action: 'stop' })
    });
  }
  
  // 紧急释放
  async emergencyRelease(deviceName) {
    // 确保设备ID 以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    // 使用正确的 API 路径：/api/control/emergency，通过 action 参数区分操作
    return this.request('/control/emergency', {
      method: 'POST',
      body: JSON.stringify({ deviceName: deviceId, action: 'release' })
    });
  }

  // 获取控制权
  async acquireControl(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request('/control/acquire', {
      method: 'POST',
      body: JSON.stringify({ deviceName: deviceId })
    });
  }

  // 释放控制权
  async releaseControl(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request('/control/release', {
      method: 'POST',
      body: JSON.stringify({ deviceName: deviceId })
    });
  }

  // 获取设备控制状态
  async getControlStatus(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request(`/control/status/${deviceId}`);
  }

  // 获取设备控制权 (按设备ID)
  async acquireControlById(deviceId) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceName = String(deviceId);
    return this.request(`/devices/${deviceName}/acquire-control`, {
      method: 'POST',
      body: JSON.stringify({ deviceName })
    });
  }

  // 释放设备控制权 (按设备ID)
  async releaseControlById(deviceId) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceName = String(deviceId);
    return this.request(`/devices/${deviceName}/release-control`, {
      method: 'POST',
      body: JSON.stringify({ deviceName })
    });
  }

  // 查询设备控制状态 (按设备ID)
  async getControlStatusById(deviceId) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceName = String(deviceId);
    return this.request(`/devices/${deviceName}/control-status`);
  }

  // 完成远程控制
  async controlOver(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request('/control/over', {
      method: 'POST',
      body: JSON.stringify({ deviceName: deviceId })
    });
  }

  // 视频计划切换
  async changeVideoPlan(deviceName, plan) {
    return this.request('/video/plan-change', {
      method: 'POST',
      body: JSON.stringify({ deviceName, plan })
    });
  }

  // 客户端心跳
  async clientAlive(deviceName) {
    return this.request('/client/alive', {
      method: 'POST',
      body: JSON.stringify({ deviceName })
    });
  }

  // 摇杆启用
  async enableJoystick(deviceName, serialParams = {}) {
    return this.request('/joystick/enable', {
      method: 'POST',
      body: JSON.stringify({
        deviceName,
        portName: serialParams.portName || 'COM1',
        baudRate: serialParams.baudRate || 9600,
        parity: serialParams.parity || 'N',
        dataBits: serialParams.dataBits || 8,
        stopBits: serialParams.stopBits || 1
      })
    });
  }

  // 摇杆禁用
  async disableJoystick(deviceName) {
    return this.request('/joystick/disable', {
      method: 'POST',
      body: JSON.stringify({ deviceName })
    });
  }

  // 更新摇杆数据
  async updateJoystick(deviceName, x, y, buttonFlags = 0) {
    return this.request('/joystick/update', {
      method: 'POST',
      body: JSON.stringify({
        deviceName,
        x,
        y,
        buttonFlags
      })
    });
  }

  // 获取摇杆状态
  async getJoystickStatus(deviceName) {
    return this.request(`/joystick/status/${deviceName}`);
  }

  // 设置摇杆参数
  async setJoystickParams(deviceName, params) {
    return this.request('/joystick/params/set', {
      method: 'POST',
      body: JSON.stringify({
        deviceName,
        ...params
      })
    });
  }

  // 获取摇杆参数
  async getJoystickParams(deviceName) {
    return this.request(`/joystick/params/get/${deviceName}`);
  }

  // 启用把手控制
  async enableHandle(deviceName) {
    return this.request('/handle/enable', {
      method: 'POST',
      body: JSON.stringify({ deviceName })
    });
  }

  // 禁用把手控制
  async disableHandle(deviceName) {
    return this.request('/handle/disable', {
      method: 'POST',
      body: JSON.stringify({ deviceName })
    });
  }

  // 处理把手输入
  async processHandleInput(deviceName, x, y) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request('/handle/input', {
      method: 'POST',
      body: JSON.stringify({
        deviceName: deviceId,
        x,
        y
      })
    });
  }

  // 获取控制状态
  async getControlStatus(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request(`/control/status/${deviceId}`);
  }

  // 获取所有设备状态
  async getAllDevicesStatus() {
    return this.request('/devices/status');
  }

  // 选择设备
  async selectDevice(deviceName) {
    // 确保设备ID以字符串形式传递，保持与后端的一致性
    const deviceId = String(deviceName);
    return this.request('/device/select', {
      method: 'POST',
      body: JSON.stringify({ deviceName: deviceId })
    });
  }

}

export default new RemoteCtrlApiClient();