/**
 * 统一设备数据管理器
 * 用于管理WebSocket连接和为所有组件提供统一的数据处理逻辑
 */

import websocketService from './websocket-service';

class DeviceDataManager {
  constructor() {
    console.log('DeviceDataManager - 初始化');
    // 存储所有组件的回调函数
    this.statusCallbacks = new Set();
    this.alertCallbacks = new Set();
    this.imageCallbacks = new Set();
    this.obstacleCallbacks = new Set();
    this.connectionStatusCallbacks = new Set();
    this.mergedDataCallbacks = new Set();
    this.disconnectionCallbacks = new Set();
    
    // 当前设备状态数据
    this.currentDeviceStatus = {};
    this.currentAlerts = [];
    this.currentImages = {};
    this.currentConnectionStatus = {
      isConnected: false,
      zmqConnected: false,
      imageConnected: false
    };
    
    // 当前连接的设备ID
    this.currentDeviceId = null;
    
    // 用于合并状态和图像数据的对象
    this.mergedDataCache = {
      status: null,
      image: null,
      lastUpdate: null
    };
    
    // 是否已初始化监听器
    this.isInitialized = false;
    
    this.init();
    console.log('DeviceDataManager - 初始化完成');
  }
  
  init() {
    if (this.isInitialized) return;
    
    console.log('DeviceDataManager - 初始化WebSocket事件监听');
    
    // 移除旧的事件监听器，避免重复注册
    if (websocketService.off) {
      websocketService.off('device_state_update');
      websocketService.off('device_image_update');
      websocketService.off('device_merged_data');
      websocketService.off('connected');
      websocketService.off('disconnected');
      websocketService.off('error');
      websocketService.off('message');
      websocketService.off('reconnecting');
      websocketService.off('max_reconnect_attempts');
    }
    
    // 监听状态WebSocket的设备状态更新事件
    websocketService.on('device_state_update', (data) => {
      console.log('DeviceDataManager - 收到device_state_update事件:', data);
      this.handleDeviceStateUpdate(data);
    });
    
    // 监听图像WebSocket的设备图像更新事件
    websocketService.on('device_image_update', (data) => {
      console.log('DeviceDataManager - 收到device_image_update事件:', data);
      this.handleDeviceImageUpdate(data);
    });
    
    // 监听合并数据事件
    websocketService.on('device_merged_data', (data) => {
      console.log('DeviceDataManager - 收到device_merged_data事件:', data);
      this.handleMergedData(data);
    });
    
    // 监听连接状态变化
    websocketService.on('connected', (data) => {
      console.log('DeviceDataManager - 收到connected事件:', data);
      this.handleConnection(data);
    });
    
    websocketService.on('disconnected', (data) => {
      console.log('DeviceDataManager - 收到disconnected事件:', data);
      this.handleDisconnection(data);
    });
    
    // 监听WebSocket错误
    websocketService.on('error', (error) => {
      console.log('DeviceDataManager - WebSocket错误:', error);
    });
    
    // 监听WebSocket消息
    websocketService.on('message', (message) => {
      console.log('DeviceDataManager - 收到WebSocket消息:', message);
    });
    
    // 监听重新连接事件
    websocketService.on('reconnecting', (data) => {
      console.log('DeviceDataManager - WebSocket正在重新连接:', data);
    });
    
    // 监听最大重连尝试事件
    websocketService.on('max_reconnect_attempts', (data) => {
      console.log('DeviceDataManager - WebSocket达到最大重连尝试:', data);
    });
    
    this.isInitialized = true;
    console.log('DeviceDataManager - WebSocket事件监听初始化完成');
  }
  
  /**
   * 处理设备状态更新
   */
  handleDeviceStateUpdate(data) {
    console.log('DeviceDataManager - 收到设备状态更新:', data);
    console.log('DeviceDataManager - 当前设备ID:', this.currentDeviceId);
    
    // 强制更新连接状态，表明状态连接是活跃的
    this.currentConnectionStatus.isConnected = true;
    this.currentConnectionStatus.zmqConnected = true;
    console.log('DeviceDataManager - 更新连接状态为活跃:', this.currentConnectionStatus);
    
    try {
      // 添加详细的调试信息
      console.log('=== DeviceDataManager 数据处理调试 ===');
      console.log('原始数据结构:', {
        hasData: !!data.data,
        hasContent: !!(data.data && data.data.content),
        hasStatus: !!(data.data && data.data.status),
        dataKeys: data.data ? Object.keys(data.data) : [],
        contentKeys: data.data && data.data.content ? Object.keys(data.data.content) : []
      });
      
      // 更新缓存中的状态数据
      this.mergedDataCache.status = data.data;
      this.mergedDataCache.lastUpdate = data.timestamp || Date.now();
      
      // 临时存储更新后的数据，以确保所有数据同步更新
      let updatedDeviceStatus = this.currentDeviceStatus;
      let updatedConnectionStatus = this.currentConnectionStatus;
      let updatedAlerts = this.currentAlerts;
      
      // 更新当前设备状态
      // 适配不同格式的数据：处理后端发送的复杂数据结构
      if (data.data) {
        // 优先级：content > status > data本身
        if (data.data.content) {
          // 如果data包含content字段（后端新格式），使用content作为状态
          updatedDeviceStatus = { ...data.data.content };
          console.log('✅ 使用content字段作为设备状态数据');
        } else if (data.data.status) {
          // 如果data包含status字段，使用它
          updatedDeviceStatus = { ...data.data.status };
          console.log('✅ 使用status字段作为设备状态数据');
        } else {
          // 否则，整个data对象就是状态数据
          updatedDeviceStatus = { ...data.data };
          console.log('✅ 使用data对象本身作为设备状态数据');
        }
        
        // 增强设备状态数据，确保关键字段存在
        // 先合并原始数据以保留所有字段
        const mergedStatus = { ...this.currentDeviceStatus, ...updatedDeviceStatus };
        this.enhanceDeviceStatus(mergedStatus);
        updatedDeviceStatus = mergedStatus;
        
        console.log('DeviceDataManager - 更新设备状态:', updatedDeviceStatus);
        console.log('DeviceDataManager - 控制权限字段检查:', {
          ctrl_permission: updatedDeviceStatus.ctrl_permission,
          control_mode: updatedDeviceStatus.control_mode,
          controlMode: updatedDeviceStatus.controlMode,
          mode: updatedDeviceStatus.mode
        });
      }
      
      // 更新连接状态（如果提供了连接状态信息）
      if (data.data && data.data.connection_status) {
        updatedConnectionStatus = {
          isConnected: true,
          zmqConnected: data.data.connection_status.zmq_connected,
          imageConnected: data.data.connection_status.image_connected
        };
      } else {
        // 如果没有提供连接状态信息，确保连接状态为已连接
        // 这是因为我们收到了数据，说明连接是有效的
        updatedConnectionStatus = {
          isConnected: true,
          zmqConnected: true,
          imageConnected: this.currentConnectionStatus.imageConnected  // 保持当前图像连接状态
        };
      }
      
      // 生成报警信息
      updatedAlerts = this.generateAlerts(updatedDeviceStatus);
      console.log('DeviceDataManager - 生成报警信息:', updatedAlerts);
      
      // 更新实例状态（确保状态一致性）
      this.currentDeviceStatus = updatedDeviceStatus;
      this.currentConnectionStatus = updatedConnectionStatus;
      this.currentAlerts = updatedAlerts;
      
      // 通知所有状态回调
      console.log('DeviceDataManager - 通知状态回调，回调数量:', this.statusCallbacks.size);
      this.statusCallbacks.forEach(callback => {
        try {
          callback(updatedDeviceStatus, updatedConnectionStatus);
          console.log('DeviceDataManager - 通知状态回调成功');
        } catch (error) {
          console.error('Error in status callback:', error);
        }
      });
      
      // 通知所有报警回调
      console.log('DeviceDataManager - 通知报警回调，回调数量:', this.alertCallbacks.size);
      this.alertCallbacks.forEach(callback => {
        try {
          callback(updatedAlerts, updatedDeviceStatus, updatedConnectionStatus);
          console.log('DeviceDataManager - 通知报警回调成功');
        } catch (error) {
          console.error('Error in alert callback:', error);
        }
      });
      
      // 通知所有连接状态回调
      console.log('DeviceDataManager - 通知连接状态回调，回调数量:', this.connectionStatusCallbacks.size);
      this.connectionStatusCallbacks.forEach(callback => {
        try {
          // 支持device和device_name两种字段格式
          const deviceId = data.device || data.device_name || this.currentDeviceId;
          callback(updatedConnectionStatus, deviceId);
          console.log('DeviceDataManager - 通知连接状态回调成功');
        } catch (error) {
          console.error('Error in connection status callback:', error);
        }
      });
      
      // 更新WebSocket服务的连接状态，确保连接状态同步
      websocketService.emit('connected', {
        type: 'state',
        deviceId: this.currentDeviceId
      });
      
    } catch (error) {
      console.error('Error handling device state update:', error);
    }
  }
  
  /**
   * 处理设备图像更新
   */
  handleDeviceImageUpdate(data) {
    console.log('DeviceDataManager - 收到设备图像更新:', data);
    console.log('DeviceDataManager - 当前设备ID:', this.currentDeviceId);
    
    // 强制更新连接状态，表明图像连接是活跃的
    this.currentConnectionStatus.imageConnected = true;
    this.currentConnectionStatus.isConnected = true;
    console.log('DeviceDataManager - 更新连接状态为活跃:', this.currentConnectionStatus);
    
    try {
      // 更新缓存中的图像数据 - 适配后端发送的图像数据格式
      // 后端发送格式: { "device": "device_name", "timestamp": time.time(), "type": "image_update", "data": { "image": { "data": "base64...", "format": "jpeg_base64" } } }
      this.mergedDataCache.image = data.data?.image || data.image;
      this.mergedDataCache.lastUpdate = data.timestamp || Date.now();
      
      // 临时存储更新后的图像数据
      let updatedImages = this.currentImages;
      
      // 更新当前图像数据 - 适配不同格式的图像数据
      if (data.data && data.data.image) {
        // 如果图像数据在data.image中（后端新格式）
        updatedImages = { ...data.data.image };
      } else if (data.image) {
        // 如果图像数据直接在image字段中（旧格式）
        updatedImages = { ...data.image };
      } else {
        console.log('DeviceDataManager - 图像数据格式不匹配:', data);
        return; // 如果没有图像数据，直接返回
      }
      
      console.log('DeviceDataManager - 更新图像数据:', updatedImages);
      
      // 更新实例状态
      this.currentImages = updatedImages;
      
      // 通知所有图像回调
      console.log('DeviceDataManager - 通知图像回调，回调数量:', this.imageCallbacks.size);
      this.imageCallbacks.forEach(callback => {
        try {
          // 支持device和device_name两种字段格式
          const deviceId = data.device || data.device_name || this.currentDeviceId;
          callback(updatedImages, deviceId, this.currentConnectionStatus);
          console.log('DeviceDataManager - 通知图像回调成功');
        } catch (error) {
          console.error('Error in image callback:', error);
        }
      });
      
      // 通知所有障碍检测回调
      console.log('DeviceDataManager - 通知障碍检测回调，回调数量:', this.obstacleCallbacks.size);
      this.obstacleCallbacks.forEach(callback => {
        try {
          // 支持device和device_name两种字段格式
          const deviceId = data.device || data.device_name || this.currentDeviceId;
          callback({
            image: updatedImages,
            device: deviceId,
            status: this.currentDeviceStatus
          }, this.currentConnectionStatus);
          console.log('DeviceDataManager - 通知障碍检测回调成功', {
            image: updatedImages,
            device: deviceId,
            status: this.currentDeviceStatus
          });
        } catch (error) {
          console.error('Error in obstacle callback:', error);
        }
      });
      
      // 通知所有连接状态回调，确保组件知道连接状态已更新
      console.log('DeviceDataManager - 通知连接状态回调，回调数量:', this.connectionStatusCallbacks.size);
      this.connectionStatusCallbacks.forEach(callback => {
        try {
          callback(this.currentConnectionStatus, data.device);
          console.log('DeviceDataManager - 通知连接状态回调成功（图像更新）');
        } catch (error) {
          console.error('Error in connection status callback:', error);
        }
      });
      
      // 触发WebSocket服务的连接事件，确保连接状态被正确记录
      websocketService.emit('connected', {
        type: 'image',
        deviceId: this.currentDeviceId
      });
      
    } catch (error) {
      console.error('Error handling device image update:', error);
    }
  }
  
  /**
   * 处理合并的设备数据（用于兼容旧格式）
   */
  handleMergedData(data) {
    console.log('DeviceDataManager - 收到合并数据:', data);
    console.log('DeviceDataManager - 当前设备ID:', this.currentDeviceId);
    
    // 确认消息是针对当前设备的
    if (!this.isMessageForCurrentDevice(data.device)) {
      console.log('DeviceDataManager - 忽略非当前设备数据:', data.device);
      return;
    }
    
    // 更新连接状态，表明至少有一个连接是活跃的
    this.currentConnectionStatus.isConnected = true;
    this.currentConnectionStatus.imageConnected = true;
    
    try {
      // 临时存储更新后的数据，以确保所有数据同步更新
      let updatedDeviceStatus = this.currentDeviceStatus;
      let updatedConnectionStatus = this.currentConnectionStatus;
      let updatedImages = this.currentImages;
      let updatedAlerts = this.currentAlerts;
      
      // 更新当前设备状态
      if (data.data && data.data.status) {
        updatedDeviceStatus = { ...data.data.status };
        console.log('DeviceDataManager - 更新设备状态:', updatedDeviceStatus);
      }
      
      // 处理连接状态
      if (data.data && data.data.connection_status) {
        updatedConnectionStatus = {
          isConnected: true,
          zmqConnected: data.data.connection_status.zmq_connected,
          imageConnected: data.data.connection_status.image_connected
        };
        console.log('DeviceDataManager - 更新连接状态:', updatedConnectionStatus);
      } else {
        // 如果没有连接状态信息，但收到了数据，说明连接是正常的
        updatedConnectionStatus = {
          isConnected: true,
          zmqConnected: this.currentConnectionStatus.zmqConnected || true,
          imageConnected: this.currentConnectionStatus.imageConnected || true
        };
      }
      
      // 处理图像数据
      if (data.data && data.data.has_image && data.data.image) {
        updatedImages = { ...data.data.image };
        console.log('DeviceDataManager - 更新图像数据:', updatedImages);
        
        // 通知所有图像回调
        this.imageCallbacks.forEach(callback => {
          try {
            callback(updatedImages, data.device, updatedConnectionStatus);
            console.log('DeviceDataManager - 通知图像回调');
          } catch (error) {
            console.error('Error in image callback:', error);
          }
        });
        
        // 通知所有障碍检测回调
        this.obstacleCallbacks.forEach(callback => {
          try {
            callback({
              image: updatedImages,
              device: data.device,
              status: updatedDeviceStatus
            }, updatedConnectionStatus);
            console.log('DeviceDataManager - 通知障碍检测回调');
          } catch (error) {
            console.error('Error in obstacle callback:', error);
          }
        });
      }
      
      // 生成报警信息
      updatedAlerts = this.generateAlerts(updatedDeviceStatus);
      console.log('DeviceDataManager - 生成报警信息:', updatedAlerts);
      
      // 更新实例状态（确保状态一致性）
      this.currentDeviceStatus = updatedDeviceStatus;
      this.currentConnectionStatus = updatedConnectionStatus;
      this.currentImages = updatedImages;
      this.currentAlerts = updatedAlerts;
      
      // 通知所有状态回调
      this.statusCallbacks.forEach(callback => {
        try {
          callback(updatedDeviceStatus, updatedConnectionStatus);
          console.log('DeviceDataManager - 通知状态回调');
        } catch (error) {
          console.error('Error in status callback:', error);
        }
      });
      
      // 通知所有报警回调
      this.alertCallbacks.forEach(callback => {
        try {
          callback(updatedAlerts, updatedDeviceStatus, updatedConnectionStatus);
          console.log('DeviceDataManager - 通知报警回调');
        } catch (error) {
          console.error('Error in alert callback:', error);
        }
      });
      
      // 通知所有连接状态回调
      this.connectionStatusCallbacks.forEach(callback => {
        try {
          callback(updatedConnectionStatus, data.device);
          console.log('DeviceDataManager - 通知连接状态回调');
        } catch (error) {
          console.error('Error in connection status callback:', error);
        }
      });
      
    } catch (error) {
      console.error('Error handling merged data:', error);
    }
  }
  
  /**
   * 生成报警信息
   */
  generateAlerts(deviceStatus) {
    const alerts = [];
    
    // 检查各种异常状态
    if (deviceStatus.plc_driving_err && deviceStatus.plc_driving_err !== 0) {
      alerts.push({
        id: 'plc_driving_err',
        name: 'PLC异常',
        value: 'PLC异常状态',
        severity: 'error'
      });
    }
    
    if (deviceStatus.Sys_error_status && deviceStatus.Sys_error_status === 1) {
      alerts.push({
        id: 'sys_error',
        name: '系统错误',
        value: '系统错误状态',
        severity: 'error'
      });
    }
    
    if (deviceStatus.alarm_info1 && deviceStatus.alarm_info1 !== 0) {
      // 处理alarm_info1 (低16位报警信息)
      for (let i = 0; i < 16; i++) {
        if ((deviceStatus.alarm_info1 >> i) & 1) {
          alerts.push({
            id: i + 1,
            name: `报警${i + 1}`,
            value: `报警${i + 1}触发`,
            severity: 'error'
          });
        }
      }
    }
    
    if (deviceStatus.alarm_info2 && deviceStatus.alarm_info2 !== 0) {
      // 处理alarm_info2 (高16位报警信息)
      for (let i = 0; i < 16; i++) {
        if ((deviceStatus.alarm_info2 >> i) & 1) {
          alerts.push({
            id: i + 17,
            name: `报警${i + 17}`,
            value: `报警${i + 17}触发`,
            severity: 'error'
          });
        }
      }
    }
    
    if (deviceStatus.strDanger && deviceStatus.strDanger !== '正常') {
      alerts.push({
        id: 'danger_detected',
        name: '危险源检测',
        value: deviceStatus.strDanger || '未知危险',
        severity: 'warning'
      });
    }
    
    return alerts;
  }
  
  /**
   * 增强设备状态数据，确保关键字段存在
   * 特别是控制权限相关字段，为前端组件提供更好的支持
   */
  enhanceDeviceStatus(deviceStatus) {
    if (!deviceStatus || typeof deviceStatus !== 'object') {
      return;
    }
    
    console.log('DeviceDataManager - 开始增强设备状态数据');
    console.log('DeviceDataManager - 原始设备状态字段:', Object.keys(deviceStatus));
    
    // 确保控制权限相关字段存在
    const controlPermissionFields = [
      'ctrl_permission',
      'control_mode', 
      'controlMode',
      'mode'
    ];
    
    // 检查是否已存在控制权限字段
    const hasControlField = controlPermissionFields.some(field => 
      deviceStatus[field] !== undefined && deviceStatus[field] !== null
    );
    
    console.log('DeviceDataManager - 是否存在控制权限字段:', hasControlField);
    
    // 如果没有任何控制权限字段，根据连接状态智能推断
    if (!hasControlField) {
      console.log('DeviceDataManager - 检测到缺少控制权限字段，正在进行智能推断');
      
      // 检查是否有其他可能的控制相关字段
      const possibleControlFields = Object.keys(deviceStatus).filter(key => 
        key.toLowerCase().includes('control') || 
        key.toLowerCase().includes('mode') ||
        key.toLowerCase().includes('permission')
      );
      
      console.log('DeviceDataManager - 发现可能的控制相关字段:', possibleControlFields);
      
      // 如果设备已连接且状态数据不为空，可以假设具有基本控制权限
      if (this.currentConnectionStatus.isConnected && 
          Object.keys(deviceStatus).length > 5) { // 简单判断：如果有足够多的状态字段
        
        // 设置默认的控制权限值 - 现在默认为远摇模式
        deviceStatus.ctrl_permission = 'RMT'; // 远摇 (Remote/Joystick)
        deviceStatus.control_mode = 'manual'; // 默认手动模式
        
        console.log('DeviceDataManager - 已为设备状态添加默认控制权限字段:', {
          ctrl_permission: deviceStatus.ctrl_permission,
          control_mode: deviceStatus.control_mode
        });
      } else {
        // 设备未连接或状态数据很少，设置为无控制权限
        deviceStatus.ctrl_permission = 'NONE';
        deviceStatus.control_mode = 'none';
        
        console.log('DeviceDataManager - 设备未连接，设置无控制权限');
      }
    } else {
      // 如果已有控制字段，确保它们的值是标准化的
      console.log('DeviceDataManager - 检测到现有控制权限字段:', {
        ctrl_permission: deviceStatus.ctrl_permission,
        control_mode: deviceStatus.control_mode,
        controlMode: deviceStatus.controlMode,
        mode: deviceStatus.mode
      });
      
      // 标准化控制权限值 - PAD 和 RMT 都是远摇模式
      if (deviceStatus.ctrl_permission) {
        const permValue = String(deviceStatus.ctrl_permission).toUpperCase();
        // PAD、REMOTE、RMT、JOYSTICK 都转换为 RMT(远摇模式)
        if (['PAD', 'REMOTE', 'RMT', 'JOYSTICK'].includes(permValue)) {
          deviceStatus.ctrl_permission = 'RMT'; // 统一使用 RMT 表示远摇
        } else if (['LOCAL'].includes(permValue)) {
          // LOCAL 转换为 NONE (无控制权限)
          deviceStatus.ctrl_permission = 'NONE';
        }
        // 注意：PLC 不再转换为 NONE，保留原始值以便前端正确显示"控制盒子"
      }
      
      // 标准化控制模式值
      if (deviceStatus.control_mode || deviceStatus.controlMode || deviceStatus.mode) {
        const modeValue = String(deviceStatus.control_mode || deviceStatus.controlMode || deviceStatus.mode).toLowerCase();
        if (['manual', '手動', '手動操作'].includes(modeValue)) {
          deviceStatus.control_mode = 'manual';
        } else if (['auto', '自動', '自动'].includes(modeValue)) {
          deviceStatus.control_mode = 'auto';
        } else if (['none', '無', '无'].includes(modeValue)) {
          deviceStatus.control_mode = 'none';
        }
      }
      
      console.log('DeviceDataManager - 标准化后的控制权限字段:', {
        ctrl_permission: deviceStatus.ctrl_permission,
        control_mode: deviceStatus.control_mode
      });
    }
    
    // 确保其他重要字段存在 - 扩展字段映射以支持更多设备状态
    const essentialFields = {
      'vehicle_left_running': 0,
      'vehicle_right_running': 0,
      'vehicle_vel_left': 0,
      'vehicle_vel_right': 0,
      'strLeftTurn': '直行',
      'strRightTurn': '直行',
      'plc_driving_err': 0,
      'ctrl_permission': 'NONE',
      'control_mode': 'none',
      'strDanger': '正常',
      'dispstatus': 'idle',
      'Sys_error_status': 0,
      'alarm_info1': 0,
      'alarm_info2': 0
    };
    
    Object.keys(essentialFields).forEach(field => {
      if (deviceStatus[field] === undefined) {
        deviceStatus[field] = essentialFields[field];
      }
    });
    
    console.log('DeviceDataManager - 设备状态增强完成:', deviceStatus);
  }
  
  /**
   * 标准化设备ID格式
   */
  normalizeDeviceId(deviceId) {
    if (!deviceId) return null;
    
    const deviceIdStr = String(deviceId).toLowerCase();
    
    // 数字 ID 映射到设备名
    const deviceIdMap = {
      '1': 'truck1',
      '2': 'truck2',
      '3': 'excavator1',
      '4': 'bulldozer1',
      '5': 'loader1'
    };
        
    // 设备名映射到数字 ID
    const deviceNameMap = {
      'truck1': '1',
      'truck2': '2',
      'excavator1': '3',
      'bulldozer1': '4',
      'loader1': '5'
    };
    
    // 如果是数字ID，返回对应的设备名
    if (deviceIdMap[deviceIdStr]) {
      return deviceIdMap[deviceIdStr];
    }
    
    // 如果是设备名，返回标准化的设备名
    if (deviceNameMap[deviceIdStr]) {
      return deviceIdStr;
    }
    
    // 处理可能的设备名变体（如带前缀或后缀）
    for (const [key, value] of Object.entries(deviceNameMap)) {
      if (deviceIdStr.includes(key)) {
        return key;
      }
    }
    
    // 处理可能的数字ID变体
    for (const [key, value] of Object.entries(deviceIdMap)) {
      if (deviceIdStr.includes(key)) {
        return value;
      }
    }
    
    return deviceIdStr;
  }
  
  /**
   * 检查消息是否针对当前设备
   */
  isMessageForCurrentDevice(messageDeviceId) {
    console.log('DeviceDataManager - 检查消息设备ID:', {
      currentDeviceId: this.currentDeviceId,
      messageDeviceId: messageDeviceId
    });
    
    // 总是允许数据处理，确保设备切换时数据不会丢失
    console.log('DeviceDataManager - 允许所有数据处理，确保设备切换时数据不会丢失');
    return true;
  }
  
  /**
   * 处理连接事件
   */
  handleConnection(data) {
    console.log('DeviceDataManager - 处理连接事件:', data);
    
    if (data.type === 'state') {
      console.log('DeviceDataManager - 状态连接已建立');
      this.currentConnectionStatus.isConnected = true;
      this.currentConnectionStatus.zmqConnected = true; // ZMQ状态连接
    } else if (data.type === 'image') {
      console.log('DeviceDataManager - 图像连接已建立');
      this.currentConnectionStatus.imageConnected = true;
      // 确保整体连接状态为已连接
      this.currentConnectionStatus.isConnected = true;
    }
    
    console.log('DeviceDataManager - 更新后的连接状态:', this.currentConnectionStatus);
    
    // 更新设备ID，如果尚未设置
    if (!this.currentDeviceId && data.deviceId) {
      console.log('DeviceDataManager - 更新设备ID:', data.deviceId);
      this.currentDeviceId = data.deviceId;
    }
    
    // 通知所有连接状态回调
    console.log('DeviceDataManager - 通知连接状态回调');
    this.connectionStatusCallbacks.forEach(callback => {
      try {
        callback(this.currentConnectionStatus, data.deviceId || this.currentDeviceId);
        console.log('DeviceDataManager - 连接状态回调通知成功');
      } catch (error) {
        console.error('Error in connection callback:', error);
      }
    });
    
    // 通知断开连接回调（如果有的话）
    if (this.disconnectionCallbacks) {
      this.disconnectionCallbacks.forEach(callback => {
        try {
          callback({
            type: data.type,
            deviceId: data.deviceId || this.currentDeviceId,
            isConnected: this.currentConnectionStatus.isConnected,
            zmqConnected: this.currentConnectionStatus.zmqConnected,
            imageConnected: this.currentConnectionStatus.imageConnected
          });
        } catch (error) {
          console.error('Error in disconnection callback:', error);
        }
      });
    }
  }
  
  /**
   * 处理断开连接事件
   */
  handleDisconnection(data) {
    console.log('DeviceDataManager: 收到断开连接事件', data);
    
    if (data.type === 'state') {
      this.currentConnectionStatus.isConnected = false;
    } else if (data.type === 'image') {
      this.currentConnectionStatus.imageConnected = false;
    }
    
    // 如果两个连接都断开了，重置整个连接状态
    if (!this.currentConnectionStatus.isConnected && !this.currentConnectionStatus.imageConnected) {
      this.currentConnectionStatus.zmqConnected = false;
      // 只在两个连接都断开时才重置设备ID
      this.currentDeviceId = null;
    }
    
    console.log('DeviceDataManager: 连接状态更新为', this.currentConnectionStatus);
    
    // 通知所有连接状态回调
    this.connectionStatusCallbacks.forEach(callback => {
      try {
        callback(this.currentConnectionStatus, this.currentDeviceId);
      } catch (error) {
        console.error('Error in connection callback:', error);
      }
    });
    
    // 通知断开连接回调
    if (this.disconnectionCallbacks) {
      this.disconnectionCallbacks.forEach(callback => {
        try {
          callback({
            type: data.type,
            deviceId: this.currentDeviceId,
            isConnected: this.currentConnectionStatus.isConnected,
            zmqConnected: this.currentConnectionStatus.zmqConnected,
            imageConnected: this.currentConnectionStatus.imageConnected
          });
        } catch (error) {
          console.error('Error in disconnection callback:', error);
        }
      });
    }
  }
  
  /**
   * 连接到指定设备
   */
  connectToDevice(deviceId) {
    console.log('DeviceDataManager - 连接到设备:', deviceId);
    
    // 更新当前设备ID
    this.currentDeviceId = deviceId;
    console.log('DeviceDataManager - 当前设备ID已更新:', this.currentDeviceId);
    
    // 重置设备状态
    this.currentDeviceStatus = {};
    this.currentAlerts = [];
    this.currentImages = {};
    
    // 重置连接状态
    this.currentConnectionStatus = {
      isConnected: true,
      zmqConnected: true,
      imageConnected: true
    };
    console.log('DeviceDataManager - 连接状态已重置:', this.currentConnectionStatus);
    
    // 重置数据缓存
    this.mergedDataCache = {
      status: null,
      image: null,
      lastUpdate: null
    };
    
    // 重新初始化WebSocket事件监听器
    this.isInitialized = false;
    this.init();
    
    // 通知所有连接状态回调，确保组件知道设备已切换
    console.log('DeviceDataManager - 通知连接状态回调（设备切换）');
    this.connectionStatusCallbacks.forEach(callback => {
      try {
        callback(this.currentConnectionStatus, this.currentDeviceId);
        console.log('DeviceDataManager - 连接状态回调通知成功（设备切换）');
      } catch (error) {
        console.error('Error in connection callback:', error);
      }
    });
    
    // 通知所有状态回调，确保组件知道设备已切换
    console.log('DeviceDataManager - 通知状态回调（设备切换）');
    this.statusCallbacks.forEach(callback => {
      try {
        callback(this.currentDeviceStatus, this.currentConnectionStatus);
        console.log('DeviceDataManager - 状态回调通知成功（设备切换）');
      } catch (error) {
        console.error('Error in status callback:', error);
      }
    });
    
    // 通知所有报警回调，确保组件知道设备已切换
    console.log('DeviceDataManager - 通知报警回调（设备切换）');
    this.alertCallbacks.forEach(callback => {
      try {
        callback(this.currentAlerts, this.currentDeviceStatus, this.currentConnectionStatus);
        console.log('DeviceDataManager - 报警回调通知成功（设备切换）');
      } catch (error) {
        console.error('Error in alert callback:', error);
      }
    });
    
    // 通知所有图像回调，确保组件知道设备已切换
    console.log('DeviceDataManager - 通知图像回调（设备切换）');
    this.imageCallbacks.forEach(callback => {
      try {
        callback(this.currentImages, this.currentDeviceId, this.currentConnectionStatus);
        console.log('DeviceDataManager - 图像回调通知成功（设备切换）');
      } catch (error) {
        console.error('Error in image callback:', error);
      }
    });
    
    // 通知所有障碍检测回调，确保组件知道设备已切换
    console.log('DeviceDataManager - 通知障碍检测回调（设备切换）');
    this.obstacleCallbacks.forEach(callback => {
      try {
        callback({
          image: this.currentImages,
          device: this.currentDeviceId,
          status: this.currentDeviceStatus
        }, this.currentConnectionStatus);
        console.log('DeviceDataManager - 障碍检测回调通知成功（设备切换）');
      } catch (error) {
        console.error('Error in obstacle callback:', error);
      }
    });
    
    // 触发WebSocket服务的连接事件，确保连接状态被正确记录
    websocketService.emit('connected', {
      type: 'both',
      deviceId: this.currentDeviceId
    });
    
    return true;
  }
  
  /**
   * 订阅设备状态更新
   */
  subscribeToStatus(callback) {
    this.statusCallbacks.add(callback);
    // 立即返回当前状态
    callback(this.currentDeviceStatus, this.currentConnectionStatus);
    return () => this.unsubscribeFromStatus(callback);
  }
  
  /**
   * 取消订阅设备状态更新
   */
  unsubscribeFromStatus(callback) {
    this.statusCallbacks.delete(callback);
  }
  
  /**
   * 订阅报警信息更新
   */
  subscribeToAlerts(callback) {
    this.alertCallbacks.add(callback);
    // 立即返回当前报警信息
    callback(this.currentAlerts, this.currentDeviceStatus, this.currentConnectionStatus);
    return () => this.unsubscribeFromAlerts(callback);
  }
  
  /**
   * 取消订阅报警信息更新
   */
  unsubscribeFromAlerts(callback) {
    this.alertCallbacks.delete(callback);
  }
  
  /**
   * 订阅图像数据更新
   */
  subscribeToImages(callback) {
    this.imageCallbacks.add(callback);
    // 如果已经有图像数据，立即返回
    if (Object.keys(this.currentImages).length > 0) {
      callback(this.currentImages, this.currentDeviceId, this.currentConnectionStatus);
    }
    return () => this.unsubscribeFromImages(callback);
  }
  
  /**
   * 取消订阅图像数据更新
   */
  unsubscribeFromImages(callback) {
    this.imageCallbacks.delete(callback);
  }
  
  /**
   * 订阅障碍检测数据更新
   */
  subscribeToObstacleData(callback) {
    this.obstacleCallbacks.add(callback);
    // 如果已经有障碍检测数据，立即返回
    if (Object.keys(this.currentImages).length > 0) {
      callback({
        image: this.currentImages,
        device: this.currentDeviceId,
        status: this.currentDeviceStatus
      }, this.currentConnectionStatus);
    }
    return () => this.unsubscribeFromObstacleData(callback);
  }
  
  /**
   * 取消订阅障碍检测数据更新
   */
  unsubscribeFromObstacleData(callback) {
    this.obstacleCallbacks.delete(callback);
  }
  
  /**
   * 订阅连接状态更新
   */
  subscribeToConnectionStatus(callback) {
    this.connectionStatusCallbacks.add(callback);
    // 立即返回当前连接状态
    callback(this.currentConnectionStatus, this.currentDeviceId);
    return () => this.unsubscribeFromConnectionStatus(callback);
  }
  
  /**
   * 取消订阅连接状态更新
   */
  unsubscribeFromConnectionStatus(callback) {
    this.connectionStatusCallbacks.delete(callback);
  }
  
  /**
   * 连接到指定设备
   */
  async connectToDevice(deviceId) {
    console.log('DeviceDataManager - 开始连接到设备:', deviceId);
    // 保存之前的设备ID
    const previousDeviceId = this.currentDeviceId;
    
    // 重置当前设备状态，确保不会显示旧设备的数据
    this.currentDeviceStatus = {};
    this.currentAlerts = [];
    this.currentImages = {};
    this.currentConnectionStatus = {
      isConnected: false,
      zmqConnected: false,
      imageConnected: false
    };
    
    // 更新当前设备ID
    this.currentDeviceId = deviceId;
    console.log('DeviceDataManager - 当前设备ID已更新为:', this.currentDeviceId);
    
    // 先断开旧连接（如果存在且与新设备不同）
    if (previousDeviceId && previousDeviceId !== deviceId) {
      console.log('DeviceDataManager - 断开旧设备连接:', previousDeviceId);
      websocketService.disconnect();
      // 等待一段时间确保旧连接完全断开
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    
    // 连接到新设备
    console.log('DeviceDataManager - 连接到新设备:', deviceId);
    websocketService.connect(deviceId);
    
    // 强制重新订阅到指定设备，确保WebSocket服务正确处理设备ID
    console.log('DeviceDataManager - 重新订阅到设备:', deviceId);
    websocketService.resubscribeToDevice(deviceId);
    
    // 通知所有订阅者连接状态已更改
    console.log('DeviceDataManager - 通知订阅者连接状态已更改:', this.currentConnectionStatus);
    this.connectionStatusCallbacks.forEach(callback => {
      try {
        callback(this.currentConnectionStatus, this.currentDeviceId);
        console.log('DeviceDataManager - 连接状态回调通知成功');
      } catch (error) {
        console.error('Error in connection status callback:', error);
      }
    });
    
    // 通知所有状态订阅者设备已切换
    console.log('DeviceDataManager - 通知状态订阅者设备已切换');
    this.statusCallbacks.forEach(callback => {
      try {
        callback(this.currentDeviceStatus, this.currentConnectionStatus);
        console.log('DeviceDataManager - 状态回调通知成功');
      } catch (error) {
        console.error('Error in status callback:', error);
      }
    });
    
    // 通知所有报警订阅者设备已切换
    console.log('DeviceDataManager - 通知报警订阅者设备已切换');
    this.alertCallbacks.forEach(callback => {
      try {
        callback(this.currentAlerts, this.currentDeviceStatus, this.currentConnectionStatus);
        console.log('DeviceDataManager - 报警回调通知成功');
      } catch (error) {
        console.error('Error in alert callback:', error);
      }
    });
    
    // 通知所有图像订阅者设备已切换
    console.log('DeviceDataManager - 通知图像订阅者设备已切换');
    this.imageCallbacks.forEach(callback => {
      try {
        callback(this.currentImages, this.currentDeviceId, this.currentConnectionStatus);
        console.log('DeviceDataManager - 图像回调通知成功');
      } catch (error) {
        console.error('Error in image callback:', error);
      }
    });
    
    // 通知所有障碍检测订阅者设备已切换
    console.log('DeviceDataManager - 通知障碍检测订阅者设备已切换');
    this.obstacleCallbacks.forEach(callback => {
      try {
        callback({
          image: this.currentImages,
          device: this.currentDeviceId,
          status: this.currentDeviceStatus
        }, this.currentConnectionStatus);
        console.log('DeviceDataManager - 障碍检测回调通知成功');
      } catch (error) {
        console.error('Error in obstacle callback:', error);
      }
    });
  }
  
  /**
   * 断开连接
   */
  disconnect() {
    websocketService.disconnect();
    this.currentDeviceId = null;
  }
  
  /**
   * 获取当前连接状态
   */
  getConnectionStatus() {
    return this.currentConnectionStatus;
  }
  
  /**
   * 获取当前设备ID
   */
  getCurrentDeviceId() {
    return this.currentDeviceId;
  }
  
  /**
   * 获取当前设备状态
   */
  getCurrentDeviceStatus() {
    return this.currentDeviceStatus;
  }
  
  /**
   * 获取当前报警信息
   */
  getCurrentAlerts() {
    return this.currentAlerts;
  }
  
  /**
   * 发送控制命令
   */
  sendControlCommand(command) {
    websocketService.sendMessage(command);
  }
  
  /**
   * 注册事件监听器
   */
  on(event, callback) {
    // 将事件转发给内部的回调集合
    switch(event) {
      case 'device_state_update':
        this.statusCallbacks.add(callback);
        break;
      case 'device_image_update':
        this.imageCallbacks.add(callback);
        break;
      case 'device_merged_data':
        // 可以添加合并数据的回调集合
        if (!this.mergedDataCallbacks) {
          this.mergedDataCallbacks = new Set();
        }
        this.mergedDataCallbacks.add(callback);
        break;
      case 'connected':
        this.connectionStatusCallbacks.add(callback);
        break;
      case 'disconnected':
        if (!this.disconnectionCallbacks) {
          this.disconnectionCallbacks = new Set();
        }
        this.disconnectionCallbacks.add(callback);
        break;
      default:
        console.warn(`DeviceDataManager: 未知事件类型 ${event}`);
    }
  }
  
  /**
   * 移除事件监听器
   */
  off(event, callback) {
    switch(event) {
      case 'device_state_update':
        this.statusCallbacks.delete(callback);
        break;
      case 'device_image_update':
        this.imageCallbacks.delete(callback);
        break;
      case 'device_merged_data':
        if (this.mergedDataCallbacks) {
          this.mergedDataCallbacks.delete(callback);
        }
        break;
      case 'connected':
        this.connectionStatusCallbacks.delete(callback);
        break;
      case 'disconnected':
        if (this.disconnectionCallbacks) {
          this.disconnectionCallbacks.delete(callback);
        }
        break;
    }
  }
  
  /**
   * 等待WebSocket连接建立
   */
  async waitForConnection(timeout = 10000) {
    // 检查WebSocket服务连接状态
    const wsConnectionStatus = websocketService.getConnectionStatus();
    
    // 如果已经连接，直接返回
    if (wsConnectionStatus.isConnected || wsConnectionStatus.zmqConnected) {
      return true;
    }
    
    // 否则，等待连接建立
    return new Promise((resolve, reject) => {
      const startTime = Date.now();
      
      const checkConnection = () => {
        if (Date.now() - startTime > timeout) {
          reject(new Error(`等待WebSocket连接超时 (${timeout}ms)`));
          return;
        }
        
        const currentStatus = websocketService.getConnectionStatus();
        if (currentStatus.isConnected || currentStatus.zmqConnected) {
          resolve(true);
        } else {
          setTimeout(checkConnection, 100); // 每100ms检查一次
        }
      };
      
      checkConnection();
    });
  }
}

// 创建全局实例
const deviceDataManager = new DeviceDataManager();

export default deviceDataManager;