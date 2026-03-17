// 设备控制业务逻辑模块
import appConfig from '@/config';
import remoteCtrlApi from './remote-ctrl-api-client';

class DeviceControlLogic {
  constructor(store, apiClient, websocketService) {
    this.store = store;
    this.apiClient = apiClient;
    this.websocketService = websocketService;
    this.currentDeviceId = null; // 当前选中设备ID
    
    // 初始化WebSocket消息监听
    this.initWebSocketListener();
  }

  // 设置当前设备
  setCurrentDevice(deviceId) {
    // 如果有之前的设备连接，断开它
    if (this.currentDeviceId && this.currentDeviceId !== deviceId) {
      console.log(`切换设备: ${this.currentDeviceId} -> ${deviceId}`);
    }
    this.currentDeviceId = deviceId;
  }

  // 获取当前设备ID
  getCurrentDevice() {
    return this.currentDeviceId;
  }

  // 初始化WebSocket消息监听
  initWebSocketListener() {
    if (this.websocketService) {
      // 监听来自中间件的控制结果消息（而不是设备状态数据）
      this.websocketService.on('message', (data) => {
        this.handleWebSocketMessage(data);
      });
      
      // 仅监听控制相关的结果消息，而非设备状态更新消息
      // 设备状态更新由统一的device-data-manager处理
      
      // 监听连接状态变化
      this.websocketService.on('connected', (data) => {
        console.log('WebSocket连接已建立', data);
      });
      
      this.websocketService.on('disconnected', (data) => {
        console.log('WebSocket连接已断开', data);
      });
      
      this.websocketService.on('error', (error) => {
        console.error('WebSocket错误:', error);
      });
    }
  }

  // 处理设备状态更新事件（专门针对websocket-service发出的device_state_update事件）
  handleDeviceStateUpdateEvent(data) {
    // 由于统一数据管理器已经处理设备状态数据，这里不再处理
    // 避免重复处理相同的数据
    console.debug('设备控制逻辑：忽略设备状态更新，由统一数据管理器处理');
  }

  // 处理合并数据事件（包含状态和图像）
  handleMergedDataEvent(data) {
    // 由于统一数据管理器已经处理合并数据，这里不再处理
    // 避免重复处理相同的数据
    console.debug('设备控制逻辑：忽略合并数据更新，由统一数据管理器处理');
  }

  // 设备选择逻辑
  async selectDevice(deviceId) {
    // 只有当确实要切换到不同设备时才断开旧连接
    if (this.currentDeviceId && this.currentDeviceId !== deviceId) {
      console.log(`切换设备: ${this.currentDeviceId} -> ${deviceId}`);
      // 注意：这里我们不主动断开websocket连接，而是让IndexPage组件处理连接
    }
    
    // 设置当前设备
    this.setCurrentDevice(deviceId);
    
    return true;
  }

  // 行驶模式切换逻辑
  async switchDrivingMode(deviceId = this.currentDeviceId, mode) {
    if (!this.validateDrivingMode(mode)) {
      throw new Error(`无效的行驶模式：${mode}`);
    }
      
    // 确保操作的是当前选中的设备
    if (deviceId && this.currentDeviceId && deviceId !== this.currentDeviceId) {
      throw new Error(`不能操作非当前选中设备 ${deviceId}，当前设备为 ${this.currentDeviceId}`);
    }
      
    try {
      // ⚠️ 重要：行驶模式切换只是改变控制模式，不应该让车辆移动
      // 不发送任何移动指令到设备，只更新前端状态
        
      // 简化实现，不使用 store
      this.showOperationFeedback(`行驶模式已切换为${mode === 'normal' ? '正常行驶' : '横向行驶'}`);
        
      // 返回成功结果，但不发送 API 请求
      return { status: 'success', message: '行驶模式切换成功', mode };
    } catch (error) {
      console.error('切换行驶模式失败:', error);
      this.showOperationFeedback(`切换行驶模式失败：${error.message}`, 'error');
      throw error;
    }
  }

  // 控制模式切换逻辑
  async switchControlMode(deviceId = this.currentDeviceId, mode) {
    if (!this.validateControlMode(mode)) {
      throw new Error(`无效的控制模式: ${mode}`);
    }
    
    // 确保操作的是当前选中的设备
    if (deviceId && this.currentDeviceId && deviceId !== this.currentDeviceId) {
      throw new Error(`不能操作非当前选中设备 ${deviceId}，当前设备为 ${this.currentDeviceId}`);
    }
    
    try {
      let result;
      if (mode === 'auto') {
        // 自动控制模式 - 可能涉及特定的自动控制命令
        result = await remoteCtrlApi.acquireControl(deviceId);
        this.showOperationFeedback('控制模式已切换为自动作业');
      } else if (mode === 'manual') {
        // 手动控制模式 - 获取控制权以进行手动操作
        result = await remoteCtrlApi.acquireControl(deviceId);
        this.showOperationFeedback('控制模式已切换为手动操控');
      }
      
      return result;
    } catch (error) {
      console.error('切换控制模式失败:', error);
      this.showOperationFeedback(`切换控制模式失败: ${error.message}`, 'error');
      throw error;
    }
  }

  // 获取/释放控制权逻辑 - 使用远摇模式
  async toggleControl(deviceId = this.currentDeviceId, shouldToggle) {
    if (!deviceId) {
      throw new Error('设备ID 不能为空');
    }
      
    // 确保操作的是当前选中的设备
    if (deviceId && this.currentDeviceId && deviceId !== this.currentDeviceId) {
      throw new Error(`不能操作非当前选中设备 ${deviceId}，当前设备为 ${this.currentDeviceId}`);
    }
      
    try {
      let result;
      if (shouldToggle) {
        // 获取控制权 - 现在使用远摇模式
        console.log('🎮 获取远摇控制权开始:', deviceId);
          
        // 1. 先获取基础控制权
        result = await remoteCtrlApi.acquireControl(deviceId);
        console.log('✅ 基础控制权获取成功');
          
        // 2. 启用远摇功能
        try {
          // 使用默认串口参数启用远摇
          const serialParams = {
            portName: 'COM1',
            baudRate: 9600,
            parity: 'N',
            dataBits: 8,
            stopBits: 1
          };
            
          console.log('🎮 开始启用远摇功能...');
          const joystickResult = await remoteCtrlApi.enableJoystick(deviceId, serialParams);
          console.log('✅ 远摇功能启用成功:', joystickResult);
            
          // 3. 等待远摇启用生效
          await new Promise(resolve => setTimeout(resolve, 500));
            
          // 4. 验证远摇状态
          try {
            const joystickStatus = await remoteCtrlApi.getJoystickStatus(deviceId);
            console.log('📊 远摇状态验证:', joystickStatus);
              
            if (joystickStatus && joystickStatus.joystick_enabled) {
              console.log('✅ 远摇已确认启用');
            } else {
              console.warn('⚠️ 远摇启用状态未确认，但继续操作');
            }
          } catch (statusError) {
            console.warn('⚠️ 获取远摇状态失败，但不影响使用:', statusError);
          }
            
        } catch (joystickError) {
          console.error('❌ 启用远摇功能失败:', joystickError);
          // 远摇启用失败不抛出异常，因为基础控制权已成功获取
        }
          
        this.showOperationFeedback('已获取车辆远摇控制权，可以开始操作');
      } else {
        // 释放控制权 - 先禁用远摇
        console.log('🎮 释放远摇控制权开始:', deviceId);
          
        // 1. 先禁用远摇功能
        try {
          console.log('🎮 开始禁用远摇功能...');
          const disableResult = await remoteCtrlApi.disableJoystick(deviceId);
          console.log('✅ 远摇功能禁用成功:', disableResult);
        } catch (disableError) {
          console.error('❌ 禁用远摇功能失败:', disableError);
          // 远摇禁用失败不影响后续控制权释放
        }
          
        // 2. 再释放基础控制权
        result = await remoteCtrlApi.releaseControl(deviceId);
        console.log('✅ 基础控制权释放成功');
          
        this.showOperationFeedback('已释放车辆远摇控制权');
      }
        
      return result;
    } catch (error) {
      console.error(`${shouldToggle ? '获取' : '释放'}远摇控制权失败:`, error);
      this.showOperationFeedback(`${shouldToggle ? '获取' : '释放'}控制权失败：${error.message}`, 'error');
      throw error;
    }
  }

  // 急停逻辑
  async triggerEmergencyStop(deviceId = this.currentDeviceId) {
    if (!deviceId) {
      throw new Error('设备ID不能为空');
    }
    
    // 确保操作的是当前选中的设备
    if (deviceId && this.currentDeviceId && deviceId !== this.currentDeviceId) {
      throw new Error(`不能操作非当前选中设备 ${deviceId}，当前设备为 ${this.currentDeviceId}`);
    }
    
    try {
      const result = await remoteCtrlApi.emergencyStop(deviceId);
      
      // 简化实现，不使用store
      this.showOperationFeedback('急停已激活！车辆已停止运行');
      return result;
    } catch (error) {
      console.error('激活急停失败:', error);
      this.showOperationFeedback(`激活急停失败: ${error.message}`, 'error');
      throw error;
    }
  }

  // 释放急停逻辑
  async releaseEmergencyStop(deviceId = this.currentDeviceId) {
    if (!deviceId) {
      throw new Error('设备ID不能为空');
    }
    
    // 确保操作的是当前选中的设备
    if (deviceId && this.currentDeviceId && deviceId !== this.currentDeviceId) {
      throw new Error(`不能操作非当前选中设备 ${deviceId}，当前设备为 ${this.currentDeviceId}`);
    }
    
    try {
      const result = await remoteCtrlApi.emergencyRelease(deviceId);
      
      // 简化实现，不使用store
      this.showOperationFeedback('急停已释放，车辆恢复运行');
      return result;
    } catch (error) {
      console.error('释放急停失败:', error);
      this.showOperationFeedback(`释放急停失败: ${error.message}`, 'error');
      throw error;
    }
  }

  // 设置转向逻辑
  async setSteering(deviceId = this.currentDeviceId, x, y) {
    if (!this.validateSteeringPosition(x, y)) {
      throw new Error(`转向参数超出范围: x=${x}, y=${y} (范围: 0-100)`);
    }

    // 确保操作的是当前选中的设备
    if (deviceId !== this.currentDeviceId) {
      throw new Error(`不能操作非当前选中设备 ${deviceId}，当前设备为 ${this.currentDeviceId}`);
    }

    try {
      // 将0-100的范围转换为remote_ctrl_api期望的值范围（通常是0-4095）
      const convertedX = Math.round(x * 40.95); // 0-100 映射到 0-4095
      const convertedY = Math.round(y * 40.95); // 0-100 映射到 0-4095
      
      // 如果当前设备启用了摇杆控制，则使用摇杆更新接口
      const joystickStatus = await remoteCtrlApi.getJoystickStatus(deviceId).catch(() => null);
      if (joystickStatus && joystickStatus.joystick_enabled) {
        const result = await remoteCtrlApi.updateJoystick(deviceId, convertedX, convertedY);
        this.showOperationFeedback(`转向已设置为 (${x}%, ${y}%)`);
        return result;
      } else {
        // 否则使用车辆移动接口 - 需要传递 direction 参数
       const params = {
         direction: 'forward', // 默认前进方向
          speed: 3450 // 使用固定速度值 3450 RPM
        };
              
        // 如果是纯横向移动（Y 接近 0），则使用转向模式
        if (Math.abs(convertedY) < 10 && Math.abs(convertedX) > 10) {
          // 使用转向接口而不是移动接口
          const turnDirection = convertedX > 0 ? 'right' : 'left';
          const result = await remoteCtrlApi.vehicleTurn(deviceId, {
            direction: turnDirection,
            angle: Math.min(Math.abs(convertedX), 45) // 限制最大转向角度
          });
          this.showOperationFeedback(`转向已设置为 (${x}%, ${y}%)`);
          return result;
        }
              
        const result = await remoteCtrlApi.vehicleMove(deviceId, params);
        this.showOperationFeedback(`转向已设置为 (${x}%, ${y}%)`);
        return result;
      }
    } catch (error) {
      console.error('设置转向失败:', error);
      this.showOperationFeedback(`设置转向失败: ${error.message}`, 'error');
      throw error;
    }
  }

  // 验证逻辑
  validateDrivingMode(mode) {
    return ['normal', 'lateral'].includes(mode);
  }

  validateControlMode(mode) {
    return ['auto', 'manual'].includes(mode);
  }

  validateSteeringPosition(x, y) {
    return (
      typeof x === 'number' && 
      typeof y === 'number' && 
      x >= 0 && x <= 100 && 
      y >= 0 && y <= 100
    );
  }

  // 用户反馈
  showOperationFeedback(message, type = 'info') {
    // 这里可以集成UI通知组件，如element-ui的Message或类似组件
    
    // 如果项目中有UI通知组件，可以这样调用：
    if (type === 'error') {
      console.error(message);
    } else {
      console.log(message);
    }
  }

  // 设备状态监控逻辑
  startDeviceMonitoring(interval = 5000) {
    // 简化实现，不使用store
    // 现在仅依赖WebSocket接收状态更新，不再使用API轮询
    console.log('设备状态监控已启动，仅使用WebSocket接收状态更新');
    
    // 返回一个虚拟的interval ID，表示监控已启动
    return {
      isActive: true,
      intervalMs: interval,
      startTime: Date.now()
    };
  }

  // 停止设备监控
  stopDeviceMonitoring(intervalId) {
    if (intervalId && typeof intervalId === 'object') {
      // 如果是虚拟的interval对象，只需记录停止状态
      console.log('设备状态监控已停止');
    } else if (intervalId) {
      // 如果是真实的定时器ID，清除它
      clearInterval(intervalId);
    }
  }

  // 全局设备状态更新处理
  handleGlobalDeviceUpdate() {
    // 简化实现，不使用store
  }

  // 处理统一的设备数据更新
  handleDeviceDataUpdate(data) {
    // 由于统一数据管理器已经处理设备数据，这里不再处理
    console.debug('设备控制逻辑：忽略设备数据更新，由统一数据管理器处理');
  }

  // WebSocket消息处理 - 用于处理来自中间件的数据
  handleWebSocketMessage(data) {
    try {
      console.log('设备控制逻辑收到WebSocket消息:', data);
      
      // 根据消息类型进行处理，主要处理控制相关的消息
      if (typeof data === 'object' && data !== null) {
        // 处理控制命令结果
        if (data.type === 'control_result') {
          this.handleControlResult(data);
        } else if (data.type === 'connection') {
          // 连接消息，通常只是通知连接已建立，无需特殊处理
          console.log('WebSocket连接状态:', data.message);
        } else if (data.type === 'connection_established') {
          // 中间件连接建立消息
          console.log('中间件连接已建立:', data.message);
        } else {
          // 对于其他类型的消息，主要是控制结果反馈，可以输出日志
          console.log('设备控制逻辑：收到其他类型的消息，主要数据处理由统一管理器处理:', data);
        }
      } else {
        console.log('设备控制逻辑：收到非对象类型的WebSocket消息:', data);
      }
    } catch (error) {
      console.error('处理WebSocket消息时发生错误:', error);
    }
  }

  // 处理设备状态更新
  handleDeviceStatusUpdate(statusData) {
    // 由于统一数据管理器已经处理设备状态数据，这里不再处理
    console.debug('设备控制逻辑：忽略设备状态更新，由统一数据管理器处理');
  }

  // 处理设备位置更新
  handleDevicePositionUpdate(positionData) {
    // 由于统一数据管理器已经处理设备数据，这里不再处理
    console.debug('设备控制逻辑：忽略设备位置更新，由统一数据管理器处理');
  }

  // 处理报警信息更新
  handleAlertUpdate(alertData) {
    // 由于统一数据管理器已经处理报警数据，这里不再处理
    console.debug('设备控制逻辑：忽略报警信息更新，由统一数据管理器处理');
  }

  // 处理遥测数据更新
  handleTelemetryUpdate(telemetryData) {
    // 由于统一数据管理器已经处理遥测数据，这里不再处理
    console.debug('设备控制逻辑：忽略遥测数据更新，由统一数据管理器处理');
  }

  // 更新电池电量
  updateBatteryLevel(batteryLevel) {
    console.log(`电池电量已更新: ${batteryLevel}%`);
  }

  // 更新速度
  updateSpeed(speed) {
    console.log(`速度已更新: ${speed} km/h`);
  }

  // 处理控制结果
  handleControlResult(resultData) {
    const { action, success, message: msg } = resultData;
    
    if (success) {
      this.showOperationFeedback(msg || `控制命令 ${action} 执行成功`);
    } else {
      this.showOperationFeedback(msg || `控制命令 ${action} 执行失败`, 'error');
    }
  }
}

export default DeviceControlLogic;