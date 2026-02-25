// 从配置文件导入API基础URL
import FRONTEND_CONFIG from '@/config/frontend-config.js';
import appConfig from '@/config/app-config.js';  // 导入应用配置

class WebSocketService {
  constructor() {
    // 分别存储状态和图像的WebSocket连接
    this.stateWs = null;
    this.imageWs = null;
    this.reconnectAttempts = { state: 0, image: 0 };
    this.maxReconnectAttempts = 5;
    this.reconnectInterval = 5000;
    this.messageHandlers = new Map();
    this.eventListeners = new Map();
    this.connectionStatus = { 
      state: 'disconnected', 
      image: 'disconnected',
      isConnected: false
    };
    this.currentDeviceId = null;
    this.deviceSubscriptions = new Set(); // Track which devices we're subscribed to
  }

  connect(deviceId) {
    // 如果当前已经是该设备的连接且已连接，则无需重复连接
    if (this.currentDeviceId === deviceId && 
        this.connectionStatus.state === 'connected' && 
        this.connectionStatus.image === 'connected' &&
        this.stateWs && this.stateWs.readyState === WebSocket.OPEN &&
        this.imageWs && this.imageWs.readyState === WebSocket.OPEN) {
      // 如果两个连接都已经建立，直接返回
      return;
    }
    
    // 保存当前设备ID
    const previousDeviceId = this.currentDeviceId;
    this.currentDeviceId = deviceId;
    
    // 如果已有连接且WebSocket处于活动状态，先取消订阅旧设备
    if (previousDeviceId && previousDeviceId !== deviceId) {
      this.unsubscribeFromDevice(previousDeviceId);
    }
    
    // 如果已有WebSocket连接但状态不是CLOSED，先断开
    if (this.stateWs && this.stateWs.readyState !== WebSocket.CLOSED && this.stateWs.readyState !== WebSocket.CONNECTING) {
      this.stateWs.close();
    }
    if (this.imageWs && this.imageWs.readyState !== WebSocket.CLOSED && this.imageWs.readyState !== WebSocket.CONNECTING) {
      this.imageWs.close();
    }
    
    // 从全局配置获取WebSocket URL
    const wsConfig = window.appConfig?.websocket || {};
    // 使用环境变量或配置，对于本地开发通常使用ws协议
    const protocol = 'ws:';
    const host = wsConfig.HOST || process.env.VUE_APP_WS_HOST || 'localhost';
    const port = wsConfig.PORT || process.env.VUE_APP_WS_PORT || 8000;
    
    // 连接到状态WebSocket端点
    const stateUrl = `${protocol}//${host}:${port}/ws/device-state`;
    this.stateWs = new WebSocket(stateUrl);

    this.stateWs.onopen = () => {
      this.reconnectAttempts.state = 0;
      this.connectionStatus.state = 'connected';
      // 连接成功后，订阅特定设备的状态更新
      this.subscribeToDevice(this.currentDeviceId, 'state');
      // 发送连接状态更新事件
      this.emit('connected', { deviceId: this.currentDeviceId, type: 'state' });
      console.log('WebSocket状态连接已建立:', this.currentDeviceId);
    };

    this.stateWs.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        // 只处理属于当前设备的消息，并且仅当连接状态为connected时
        if (this.isMessageForCurrentDevice(message) && message.type === 'status_update' && this.connectionStatus.state === 'connected') {
          this.handleStateMessage(message);
        }
      } catch (error) {
        this.emit('error', { type: 'parse_error', message: error.message, source: 'state' });
      }
    };

    this.stateWs.onclose = (event) => {
      this.connectionStatus.state = 'disconnected';
      this.emit('disconnected', { deviceId: this.currentDeviceId, type: 'state', event });

      if (this.reconnectAttempts.state < this.maxReconnectAttempts && this.currentDeviceId !== null) {
        this.reconnectAttempts.state++;
        setTimeout(() => {
          // 确保只对当前设备重连，且当前设备ID不为null
          if (this.currentDeviceId !== null && this.currentDeviceId !== undefined) {
            this.connectState(this.currentDeviceId);
          }
        }, this.reconnectInterval);
        this.emit('reconnecting', { deviceId: this.currentDeviceId, type: 'state' });
      } else {
        this.emit('max_reconnect_attempts', { deviceId: this.currentDeviceId, type: 'state' });
      }
    };

    this.stateWs.onerror = (error) => {
      this.emit('error', { type: 'connection_error', message: error.message, deviceId: this.currentDeviceId, source: 'state' });
    };
    
    // 连接到图像WebSocket端点
    const imageUrl = `${protocol}//${host}:${port}/ws/device-image`;
    this.imageWs = new WebSocket(imageUrl);

    this.imageWs.onopen = () => {
      this.reconnectAttempts.image = 0;
      this.connectionStatus.image = 'connected';
      // 连接成功后，订阅特定设备的图像更新
      this.subscribeToDevice(this.currentDeviceId, 'image');
      // 发送连接状态更新事件
      this.emit('connected', { deviceId: this.currentDeviceId, type: 'image' });
      console.log('WebSocket图像连接已建立:', this.currentDeviceId);
    };

    this.imageWs.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        // 只处理属于当前设备的图像消息，并且仅当连接状态为connected时
        if (this.isMessageForCurrentDevice(message) && message.type === 'image_update' && this.connectionStatus.image === 'connected') {
          this.handleImageMessage(message);
        }
      } catch (error) {
        this.emit('error', { type: 'parse_error', message: error.message, source: 'image' });
      }
    };

    this.imageWs.onclose = (event) => {
      this.connectionStatus.image = 'disconnected';
      this.emit('disconnected', { deviceId: this.currentDeviceId, type: 'image', event });

      if (this.reconnectAttempts.image < this.maxReconnectAttempts && this.currentDeviceId !== null) {
        this.reconnectAttempts.image++;
        setTimeout(() => {
          // 确保只对当前设备重连，且当前设备ID不为null
          if (this.currentDeviceId !== null && this.currentDeviceId !== undefined) {
            this.connectImage(this.currentDeviceId);
          }
        }, this.reconnectInterval);
        this.emit('reconnecting', { deviceId: this.currentDeviceId, type: 'image' });
      } else {
        this.emit('max_reconnect_attempts', { deviceId: this.currentDeviceId, type: 'image' });
      }
    };

    this.imageWs.onerror = (error) => {
      this.emit('error', { type: 'connection_error', message: error.message, deviceId: this.currentDeviceId, source: 'image' });
    };
  }
  
  // 专门连接状态WebSocket的方法
  connectState(deviceId) {
    if (this.stateWs && this.stateWs.readyState !== WebSocket.CLOSED && this.stateWs.readyState !== WebSocket.CONNECTING) {
      this.stateWs.close();
    }
    
    const wsConfig = window.appConfig?.websocket || {};
    const protocol = 'ws:';
    const host = wsConfig.HOST || process.env.VUE_APP_WS_HOST || 'localhost';
    const port = wsConfig.PORT || process.env.VUE_APP_WS_PORT || 8000;
    const stateUrl = `${protocol}//${host}:${port}/ws/device-state`;
    
    this.stateWs = new WebSocket(stateUrl);
    
    this.stateWs.onopen = () => {
      this.reconnectAttempts.state = 0;
      this.connectionStatus.state = 'connected';
      this.subscribeToDevice(deviceId, 'state');
      this.emit('connected', { deviceId, type: 'state' });
    };
    
    this.stateWs.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        if (this.isMessageForCurrentDevice(message) && message.type === 'status_update' && this.connectionStatus.state === 'connected') {
          this.handleStateMessage(message);
        }
      } catch (error) {
        this.emit('error', { type: 'parse_error', message: error.message, source: 'state' });
      }
    };
    
    this.stateWs.onclose = (event) => {
      this.connectionStatus.state = 'disconnected';
      this.emit('disconnected', { deviceId, type: 'state', event });
      
      if (this.reconnectAttempts.state < this.maxReconnectAttempts) {
        this.reconnectAttempts.state++;
        setTimeout(() => {
          if (this.currentDeviceId) {
            this.connectState(this.currentDeviceId);
          }
        }, this.reconnectInterval);
        this.emit('reconnecting', { deviceId, type: 'state' });
      }
    };
    
    this.stateWs.onerror = (error) => {
      this.emit('error', { type: 'connection_error', message: error.message, deviceId, source: 'state' });
    };
  }
  
  // 专门连接图像WebSocket的方法
  connectImage(deviceId) {
    if (this.imageWs && this.imageWs.readyState !== WebSocket.CLOSED && this.imageWs.readyState !== WebSocket.CONNECTING) {
      this.imageWs.close();
    }
    
    const wsConfig = window.appConfig?.websocket || {};
    const protocol = 'ws:';
    const host = wsConfig.HOST || process.env.VUE_APP_WS_HOST || 'localhost';
    const port = wsConfig.PORT || process.env.VUE_APP_WS_PORT || 8000;
    const imageUrl = `${protocol}//${host}:${port}/ws/device-image`;
    
    this.imageWs = new WebSocket(imageUrl);
    
    this.imageWs.onopen = () => {
      this.reconnectAttempts.image = 0;
      this.connectionStatus.image = 'connected';
      this.subscribeToDevice(deviceId, 'image');
      this.emit('connected', { deviceId, type: 'image' });
    };
    
    this.imageWs.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        if (this.isMessageForCurrentDevice(message) && message.type === 'image_update' && this.connectionStatus.image === 'connected') {
          this.handleImageMessage(message);
        }
      } catch (error) {
        this.emit('error', { type: 'parse_error', message: error.message, source: 'image' });
      }
    };
    
    this.imageWs.onclose = (event) => {
      this.connectionStatus.image = 'disconnected';
      this.emit('disconnected', { deviceId, type: 'image', event });
      
      if (this.reconnectAttempts.image < this.maxReconnectAttempts) {
        this.reconnectAttempts.image++;
        setTimeout(() => {
          if (this.currentDeviceId) {
            this.connectImage(this.currentDeviceId);
          }
        }, this.reconnectInterval);
        this.emit('reconnecting', { deviceId, type: 'image' });
      }
    };
    
    this.imageWs.onerror = (error) => {
      this.emit('error', { type: 'connection_error', message: error.message, deviceId, source: 'image' });
    };
  }

  // 新增方法：判断消息是否属于当前设备
  isMessageForCurrentDevice(message) {
    // 验证设备字段
    if (message.device) {
      // 处理设备ID的多种格式（数字ID与设备名）
      return this.isMatchingDevice(message.device);
    }
    // 如果消息包含data且data包含device，也检查是否匹配
    if (message.data && message.data.device) {
      return this.isMatchingDevice(message.data.device);
    }
    // 对于连接类型的消息，不做设备过滤
    if (message.type === 'connection' || message.type === 'subscribe' || message.type === 'unsubscribe') {
      return true;
    }
    // 默认情况下，接受消息（这可能是全局消息）
    return true;
  }

  // 检查设备ID是否匹配
  isMatchingDevice(messageDeviceId) {
    // 处理设备ID的多种格式（数字ID与设备名）
    if (!this.currentDeviceId || !messageDeviceId) {
      return false;
    }
    
    // 将设备ID转换为字符串进行比较
    const currentDeviceStr = String(this.currentDeviceId);
    const messageDeviceStr = String(messageDeviceId);
    
    // 如果完全匹配，返回true
    if (currentDeviceStr === messageDeviceStr) {
      return true;
    }
    
    // 检查数字ID与设备名之间的映射关系
    // 如果当前设备ID是数字，检查是否与设备名匹配
    const deviceIdMap = {
      '1': 'truck1',
      '2': 'truck2',
      '3': 'truck3',
      '4': 'truck4',
      '5': 'truck5',
      '6': 'hoist1'
    };
    
    if (deviceIdMap[currentDeviceStr] === messageDeviceStr) {
      return true;
    }
    
    // 如果当前设备ID是设备名，检查是否与数字ID匹配
    const deviceNameMap = {
      'truck1': '1',
      'truck2': '2',
      'truck3': '3',
      'truck4': '4',
      'truck5': '5',
      'hoist1': '6'
    };
    
    if (deviceNameMap[currentDeviceStr] === messageDeviceStr) {
      return true;
    }
    
    // 检查消息设备ID是否包含当前设备ID（如truck2包含2，或2可以匹配truck2）
    if (messageDeviceStr.includes(currentDeviceStr) || currentDeviceStr.includes(messageDeviceStr)) {
      return true;
    }
    
    console.log('WebSocketService - 设备ID不匹配:', { current: currentDeviceStr, received: messageDeviceStr });
    return false;
  }

  getCurrentDeviceId() {
    return this.currentDeviceId;
  }

  // 订阅特定设备的状态或图像更新
  subscribeToDevice(deviceId, type = 'state') {
    if ((type === 'state' && this.stateWs && this.stateWs.readyState === WebSocket.OPEN) ||
        (type === 'image' && this.imageWs && this.imageWs.readyState === WebSocket.OPEN)) {
      // 发送订阅消息到后端，使用标准设备ID格式
      const standardDeviceId = this.convertToDeviceNameFormat(deviceId);
      const subscribeMessage = {
        type: 'subscribe',
        device: standardDeviceId
      };
      
      if (type === 'state') {
        this.stateWs.send(JSON.stringify(subscribeMessage));
        this.deviceSubscriptions.add(`${standardDeviceId}_state`);
      } else if (type === 'image') {
        this.imageWs.send(JSON.stringify(subscribeMessage));
        this.deviceSubscriptions.add(`${standardDeviceId}_image`);
      }
    }
  }
  
  // 将设备ID转换为标准格式（数字转为设备名）
  convertToDeviceNameFormat(deviceId) {
    const deviceIdStr = String(deviceId);
    
    // 数字ID到设备名的映射
    const deviceIdMap = {
      '1': 'truck1',
      '2': 'truck2',
      '3': 'truck3',
      '4': 'truck4',
      '5': 'truck5',
      '6': 'hoist1'
    };
    
    // 如果是数字ID，转换为设备名；否则保持原样
    return deviceIdMap[deviceIdStr] || deviceIdStr;
  }

  // 取消订阅特定设备的状态或图像更新
  unsubscribeFromDevice(deviceId, type = 'both') {
    const standardDeviceId = this.convertToDeviceNameFormat(deviceId);
    
    if (type === 'state' || type === 'both') {
      if (this.stateWs && this.stateWs.readyState === WebSocket.OPEN) {
        const unsubscribeMessage = {
          type: 'unsubscribe',
          device: standardDeviceId
        };
        this.stateWs.send(JSON.stringify(unsubscribeMessage));
        this.deviceSubscriptions.delete(`${standardDeviceId}_state`);
      }
    }
    
    if (type === 'image' || type === 'both') {
      if (this.imageWs && this.imageWs.readyState === WebSocket.OPEN) {
        const unsubscribeMessage = {
          type: 'unsubscribe',
          device: standardDeviceId
        };
        this.imageWs.send(JSON.stringify(unsubscribeMessage));
        this.deviceSubscriptions.delete(`${standardDeviceId}_image`);
      }
    }
  }

  // 处理状态消息
  handleStateMessage(message) {
    console.log('WebSocketService - 收到状态消息:', message);
    
    // 检查WebSocket连接状态，只有在连接正常时才处理数据
    if (this.connectionStatus.state !== 'connected') {
      console.warn('WebSocket状态连接未就绪，丢弃接收到的状态消息:', message);
      return;
    }
    
    // 更新连接状态 - 收到状态消息说明状态连接正常
    this.connectionStatus.state = 'connected';
    this.connectionStatus.isConnected = true;
    
    // 发送状态更新事件
    this.emit('device_state_update', {
      device: message.device,
      data: message.data,  // 包含状态信息
      timestamp: message.timestamp
    });
    
    // 同时发送合并数据事件，但图像部分为null
    this.emit('device_merged_data', {
      device: message.device,
      status: message.data,
      image: null,
      timestamp: message.timestamp
    });
    
    // 发送连接状态更新事件，通知所有订阅者连接状态已更新
    this.emit('connected', {
      type: 'state',
      deviceId: this.currentDeviceId
    });
  }

  // 处理图像消息
  handleImageMessage(message) {
    console.log('WebSocketService - 收到图像消息:', message);
    
    // 检查WebSocket连接状态，只有在连接正常时才处理数据
    if (this.connectionStatus.image !== 'connected') {
      console.warn('WebSocket图像连接未就绪，丢弃接收到的图像消息:', message);
      return;
    }
    
    // 更新连接状态 - 收到图像消息说明图像连接正常
    this.connectionStatus.image = 'connected';
    this.connectionStatus.isConnected = true;
    
    // 发送图像更新事件
    this.emit('device_image_update', {
      device: message.device,
      image: message.data?.image,
      timestamp: message.timestamp
    });
    
    // 同时发送合并数据事件，但状态部分为null
    this.emit('device_merged_data', {
      device: message.device,
      status: null,
      image: message.data?.image,
      timestamp: message.timestamp
    });
    
    // 发送连接状态更新事件，通知所有订阅者连接状态已更新
    this.emit('connected', {
      type: 'image',
      deviceId: this.currentDeviceId
    });
  }

  handleMessage(message) {
    // 这个方法保留用于兼容旧逻辑，但现在主要使用handleStateMessage和handleImageMessage
    console.log('WebSocketService - 收到消息:', message);
    // 检查是否是包含图像的数据消息
    if (message.type === 'device_data' && message.device && message.data) {
      // 检查是否包含图像数据
      if (message.data.has_image) {
        // 这是包含状态和图像的合并数据消息
        console.log('WebSocketService - 发送设备合并数据事件:', {
          device: message.device,
          status: message.data.status,
          image: message.data.image,
          connection_status: message.data.connection_status,
          timestamp: message.timestamp
        });
        this.emit('device_merged_data', {
          device: message.device,
          status: message.data.status,
          image: message.data.image,
          connection_status: message.data.connection_status,
          timestamp: message.timestamp
        });
      } else {
        // 这是只包含状态的数据消息，但我们仍然以统一的格式发送
        // 确保即使是纯状态数据也遵循统一的数据结构
        console.log('WebSocketService - 发送设备状态更新事件（统一格式）:', {
          device: message.device,
          data: message.data,
          timestamp: message.timestamp
        });
        this.emit('device_state_update', {
          device: message.device,
          data: message.data,  // 包含status和其他信息
          timestamp: message.timestamp
        });
        
        // 同时也发送一个合并数据事件，但图像部分为null
        // 这样所有组件都能接收到统一的数据结构
        this.emit('device_merged_data', {
          device: message.device,
          status: message.data.status || message.data,
          image: null,
          connection_status: message.data.connection_status,
          timestamp: message.timestamp
        });
      }
    }
    // 兼容旧格式：如果仍有其他类型的消息
    else if (message.device && message.state) {
      // 兼容旧格式：这是一个设备状态更新消息，触发专门的事件
      console.log('WebSocketService - 发送兼容设备状态更新事件:', {
        device: message.device,
        data: message.state,
        timestamp: message.timestamp
      });
      this.emit('device_state_update', {
        device: message.device,
        data: message.state,
        timestamp: message.timestamp
      });
    } else {
      // 原有的消息处理逻辑
      const handler = this.messageHandlers.get(message.id);
      if (handler) {
        handler(message);
      } else {
        // 通用消息处理
        this.emit('message', message);
      }
    }
  }

  sendMessage(message) {
    // 根据消息类型决定发送到哪个WebSocket连接
    if (message.target === 'image' && this.imageWs && this.imageWs.readyState === WebSocket.OPEN) {
      this.imageWs.send(JSON.stringify(message));
    } else if (this.stateWs && this.stateWs.readyState === WebSocket.OPEN) {
      this.stateWs.send(JSON.stringify(message));
    } else {
      throw new Error('WebSocket未连接');
    }
  }

  onMessage(messageId, handler) {
    this.messageHandlers.set(messageId, handler);
  }

  on(event, callback) {
    if (!this.eventListeners.has(event)) {
      this.eventListeners.set(event, []);
    }
    this.eventListeners.get(event).push(callback);
  }

  off(event, callback) {
    if (this.eventListeners.has(event)) {
      const callbacks = this.eventListeners.get(event);
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    }
  }

  emit(event, data) {
    if (this.eventListeners.has(event)) {
      this.eventListeners.get(event).forEach(callback => {
        try {
          callback(data);
        } catch (error) {
          // 处理回调错误
          console.error('WebSocketService callback error:', error);
        }
      });
    }
  }

  disconnect() {
    // 在断开连接前，先取消订阅当前设备
    if (this.currentDeviceId) {
      this.unsubscribeFromDevice(this.currentDeviceId, 'both');
    }
    
    // 关闭WebSocket连接
    if (this.stateWs) {
      this.stateWs.close();
      this.stateWs = null;
    }
    if (this.imageWs) {
      this.imageWs.close();
      this.imageWs = null;
    }
    
    this.connectionStatus = { state: 'disconnected', image: 'disconnected' };
    this.currentDeviceId = null; // 重置设备ID
    this.deviceSubscriptions.clear();
    // 清空所有事件监听器
    this.eventListeners.clear();
  }
  
  // 强制重新订阅到指定设备
  resubscribeToDevice(deviceId) {
    console.log('WebSocketService: 重新订阅到设备', { previousDeviceId: this.currentDeviceId, newDeviceId: deviceId });
    
    // 更新当前设备ID
    const previousDeviceId = this.currentDeviceId;
    this.currentDeviceId = deviceId;
    
    // 如果WebSocket已连接，先取消订阅旧设备，再订阅新设备
    if (previousDeviceId && previousDeviceId !== deviceId) {
      console.log('WebSocketService: 取消订阅旧设备', previousDeviceId);
      this.unsubscribeFromDevice(previousDeviceId, 'both');
    }
    
    // 重新订阅到新设备
    if (this.stateWs && this.stateWs.readyState === WebSocket.OPEN) {
      console.log('WebSocketService: 订阅新设备状态', this.currentDeviceId);
      this.subscribeToDevice(this.currentDeviceId, 'state');
    }
    if (this.imageWs && this.imageWs.readyState === WebSocket.OPEN) {
      console.log('WebSocketService: 订阅新设备图像', this.currentDeviceId);
      this.subscribeToDevice(this.currentDeviceId, 'image');
    }
    
    // 发送连接状态更新事件，确保设备数据管理器更新连接状态
    this.emit('connected', {
      type: 'state',
      deviceId: this.currentDeviceId
    });
    
    this.emit('connected', {
      type: 'image',
      deviceId: this.currentDeviceId
    });
    
    console.log('WebSocketService: 重新订阅完成', { currentDeviceId: this.currentDeviceId });
  }

  getConnectionStatus() {
    // 返回与deviceDataManager兼容的统一连接状态格式
    return {
      isConnected: this.connectionStatus.state === 'connected',
      zmqConnected: this.connectionStatus.state === 'connected',
      imageConnected: this.connectionStatus.image === 'connected'
    };
  }
  
  // 设置连接状态
  setConnectionStatus(status) {
    this.connectionStatus = { ...this.connectionStatus, ...status };
  }

  getWebSocketUrl(isImageFeed = false) {
    // 连接到remote_ctrl_api的WebSocket端点
    // 从环境变量或配置获取WebSocket URL，如果没有则使用默认值
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsHost = process.env.VUE_APP_WS_HOST || 'localhost';
    const wsPort = process.env.VUE_APP_WS_PORT || '8000';
    const wsEndpoint = isImageFeed ? '/ws/device-image' : '/ws/device-state';
    return `${protocol}//${wsHost}:${wsPort}${wsEndpoint}`;
  }

  // 等待WebSocket连接建立的辅助方法
  waitForConnection(type = 'both', timeout = 10000) {
    return new Promise((resolve, reject) => {
      const startTime = Date.now();
      
      // 检查连接状态的内部函数
      const checkConnection = () => {
        if (Date.now() - startTime > timeout) {
          reject(new Error(`WebSocket ${type} 连接超时 (${timeout}ms)`));
          return;
        }
        
        let connected = true;
        
        if (type === 'state' || type === 'both') {
          connected = connected && this.connectionStatus.state === 'connected';
        }
        
        if (type === 'image' || type === 'both') {
          connected = connected && this.connectionStatus.image === 'connected';
        }
        
        if (connected) {
          console.log(`WebSocket ${type} 连接已建立`);
          resolve(true);
        } else {
          setTimeout(checkConnection, 100); // 每100ms检查一次
        }
      };
      
      checkConnection();
    });
  }

  // 处理断开连接事件
  handleDisconnection(data) {
    console.log('WebSocketService - 收到断开连接事件', data);
    
    if (data.type === 'state') {
      this.connectionStatus.state = 'disconnected';
    } else if (data.type === 'image') {
      this.connectionStatus.image = 'disconnected';
    }
    
    console.log('WebSocketService - 连接状态更新为', this.connectionStatus);
    
    // 发送断开连接事件
    this.emit('disconnected', {
      type: data.type,
      deviceId: this.currentDeviceId
    });
  }
}

// 全局实例
const websocketService = new WebSocketService();
export default websocketService;