
// 从配置文件导入API基础URL
import config from '@/config';

class WebSocketService {
  constructor() {
    // 日志工具方法
    this.logger = {
      debug: (message, data = null) => {
        console.debug(`[WebSocketService DEBUG] ${message}`, data || '');
      },
      info: (message, data = null) => {
        console.info(`[WebSocketService INFO] ${message}`, data || '');
      },
      warn: (message, data = null) => {
        console.warn(`[WebSocketService WARN] ${message}`, data || '');
      },
      error: (message, data = null) => {
        console.error(`[WebSocketService ERROR] ${message}`, data || '');
      }
    };
    // 分别存储状态和图像的WebSocket连接
    this.stateWs = null;
    this.imageWs = null;
    
    // 连接统计信息
    this.connectionStats = {
      state: { attempts: 0, successes: 0, failures: 0, reconnects: 0 },
      image: { attempts: 0, successes: 0, failures: 0, reconnects: 0 }
    };
    
    // 消息统计信息
    this.messageStats = {
      state: { received: 0, processed: 0, errors: 0 },
      image: { received: 0, processed: 0, errors: 0 }
    };
    this.reconnectAttempts = { state: 0, image: 0 };
    this.maxReconnectAttempts = 5;
    this.reconnectInterval = 5000;
    
    // 记录连接开始时间
    this.connectionStartTime = { state: null, image: null };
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
    this.logger.info(`开始连接设备: ${deviceId}`, {
      previousDeviceId: this.currentDeviceId,
      currentState: this.connectionStatus.state,
      currentImage: this.connectionStatus.image
    });
    
    // 如果当前已经是该设备的连接且已连接，则无需重复连接
    if (this.currentDeviceId === deviceId && 
        this.connectionStatus.state === 'connected' && 
        this.connectionStatus.image === 'connected' &&
        this.stateWs && this.stateWs.readyState === WebSocket.OPEN &&
        this.imageWs && this.imageWs.readyState === WebSocket.OPEN) {
      this.logger.debug(`设备 ${deviceId} 已经连接，跳过重复连接`);
      return;
    }
    
    // 保存当前设备ID
    const previousDeviceId = this.currentDeviceId;
    this.currentDeviceId = deviceId;
    
    this.logger.info(`设备切换: ${previousDeviceId || '无'} -> ${deviceId}`);
    
    // 如果已有连接且WebSocket处于活动状态，先取消订阅旧设备
    if (previousDeviceId && previousDeviceId !== deviceId) {
      this.logger.debug(`取消订阅旧设备: ${previousDeviceId}`);
      this.unsubscribeFromDevice(previousDeviceId);
    }
    
    // 如果已有WebSocket连接但状态不是CLOSED，先断开
    if (this.stateWs && this.stateWs.readyState !== WebSocket.CLOSED && this.stateWs.readyState !== WebSocket.CONNECTING) {
      this.logger.debug('关闭现有状态WebSocket连接');
      this.stateWs.close();
    }
    if (this.imageWs && this.imageWs.readyState !== WebSocket.CLOSED && this.imageWs.readyState !== WebSocket.CONNECTING) {
      this.logger.debug('关闭现有图像WebSocket连接');
      this.imageWs.close();
    }
    
    // 从全局配置获取WebSocket URL
    const wsConfig = window.appConfig?.websocket || {};
    // 使用环境变量或配置，对于本地开发通常使用ws协议
    const protocol = 'ws:';
    const host = wsConfig.HOST || process.env.VUE_APP_WS_HOST || '192.168.17.202';
    const port = wsConfig.PORT || process.env.VUE_APP_WS_PORT || 8000;
    
    // 连接到状态WebSocket端点
    const stateUrl = `${protocol}//${host}:${port}/ws/device-state`;
    this.logger.info(`创建状态WebSocket连接: ${stateUrl}`);
    this.connectionStats.state.attempts++;
    this.connectionStartTime.state = Date.now();
    this.stateWs = new WebSocket(stateUrl);

    this.stateWs.onopen = () => {
      const connectTime = Date.now() - this.connectionStartTime.state;
      this.reconnectAttempts.state = 0;
      this.connectionStats.state.successes++;
      this.connectionStatus.state = 'connected';
      this.logger.info(`✅ 状态WebSocket连接成功建立`, {
        deviceId: this.currentDeviceId,
        connectTime: `${connectTime}ms`,
        url: stateUrl,
        readyState: this.stateWs.readyState
      });
      
      // 添加连接健康检查
      console.log('🔌 WebSocket连接健康检查:', {
        url: stateUrl,
        readyState: this.stateWs.readyState,
        bufferedAmount: this.stateWs.bufferedAmount,
        extensions: this.stateWs.extensions,
        protocol: this.stateWs.protocol
      });
      
      // 连接成功后，订阅特定设备的状态更新
      this.subscribeToDevice(this.currentDeviceId, 'state');
      // 发送连接状态更新事件
      this.emit('connected', { deviceId: this.currentDeviceId, type: 'state' });
    };

    this.stateWs.onmessage = (event) => {
      try {
        this.messageStats.state.received++;
        
        // 添加消息接收时间戳
        const receiveTime = Date.now();
        const message = JSON.parse(event.data);
        
        this.logger.debug(`📥 收到状态WebSocket消息[${this.messageStats.state.received}]`, {
          type: message.type,
          device: message.device,
          timestamp: message.timestamp,
          dataSize: event.data.length,
          receiveTime: new Date(receiveTime).toISOString(),
          processingDelay: message.timestamp ? receiveTime - message.timestamp : 'unknown'
        });
        
        // 添加详细的消息内容日志
        console.log('📋 状态WebSocket消息详情:', {
          messageId: this.messageStats.state.received,
          messageType: message.type,
          messageDevice: message.device,
          messageKeys: Object.keys(message),
          hasData: !!message.data,
          hasContent: !!message.content,
          rawDataPreview: event.data.substring(0, 200) + (event.data.length > 200 ? '...' : '')
        });
        
        // 改进的过滤逻辑 - 放宽消息类型检查以兼容后端实际发送的格式
        const isForCurrentDevice = this.isMessageForCurrentDevice(message);
        // 支持多种消息类型：status_update, device_state_update, subscription_confirmed, 或者包含 content/data 字段的消息
        const isValidType = message.type === 'status_update' || 
                           message.type === 'device_state_update' ||
                           message.type === 'state_update' ||
                           message.type === 'subscription_confirmed' ||  // 添加订阅确认消息
                           !!message.content ||  // 后端实际发送的格式
                           !!message.data;       // 兼容其他格式
        const isConnected = this.connectionStatus.state === 'connected';
                
        console.log('🔍 消息处理决策:', {
          isForCurrentDevice,
          isValidType,
          isConnected,
          messageType: message.type,
          hasContent: !!message.content,
          hasData: !!message.data,
          messageDevice: message.device,
          currentDeviceId: this.currentDeviceId,
          willProcess: isForCurrentDevice && isValidType && isConnected
        });
        
        // 如果消息被拒绝，输出详细原因
        if (!(isForCurrentDevice && isValidType && isConnected)) {
          console.log('❌ 消息被拒绝，详细原因:');
          console.log('  - isForCurrentDevice:', isForCurrentDevice, '(设备 ID 匹配检查结果)');
          console.log('  - isValidType:', isValidType, '(消息类型检查结果)');
          console.log('  - isConnected:', isConnected, '(连接状态检查结果)');
          console.log('  - 消息完整内容:', JSON.stringify(message, null, 2));
        }
        
        if (isForCurrentDevice && isValidType && isConnected) {
          this.handleStateMessage(message);
        } else {
          this.logger.debug('🔄 忽略非当前设备或非状态更新消息', {
            messageType: message.type,
            messageDevice: message.device,
            currentDevice: this.currentDeviceId,
            connectionStatus: this.connectionStatus.state,
            reason: !isForCurrentDevice ? '设备不匹配' : 
                   !isValidType ? '消息类型不匹配' : 
                   !isConnected ? '连接状态未就绪' : '未知原因'
          });
        }
      } catch (error) {
        this.messageStats.state.errors++;
        this.logger.error('❌ 状态WebSocket消息解析失败', {
          error: error.message,
          stack: error.stack,
          rawData: event.data.substring(0, 500) + (event.data.length > 500 ? '...' : ''),
          rawDataLength: event.data.length
        });
        this.emit('error', { type: 'parse_error', message: error.message, source: 'state' });
      }
    };

    this.stateWs.onclose = (event) => {
      const connectionDuration = this.connectionStartTime.state ? 
        Date.now() - this.connectionStartTime.state : 0;
      this.connectionStats.state.failures++;
      this.connectionStatus.state = 'disconnected';
      this.logger.info(`状态WebSocket连接关闭`, {
        deviceId: this.currentDeviceId,
        code: event.code,
        reason: event.reason,
        duration: `${connectionDuration}ms`
      });
      
      this.emit('disconnected', { deviceId: this.currentDeviceId, type: 'state', event });

      if (this.reconnectAttempts.state < this.maxReconnectAttempts && this.currentDeviceId !== null) {
        this.reconnectAttempts.state++;
        this.connectionStats.state.reconnects++;
        this.logger.warn(`状态WebSocket尝试重连 (${this.reconnectAttempts.state}/${this.maxReconnectAttempts})`);
        setTimeout(() => {
          // 确保只对当前设备重连，且当前设备ID不为null
          if (this.currentDeviceId !== null && this.currentDeviceId !== undefined) {
            this.connectState(this.currentDeviceId);
          }
        }, this.reconnectInterval);
        this.emit('reconnecting', { deviceId: this.currentDeviceId, type: 'state' });
      } else {
        this.logger.error(`状态WebSocket达到最大重连次数 (${this.maxReconnectAttempts})`);
        this.emit('max_reconnect_attempts', { deviceId: this.currentDeviceId, type: 'state' });
      }
    };

    this.stateWs.onerror = (error) => {
      this.logger.error('状态WebSocket连接错误', {
        deviceId: this.currentDeviceId,
        error: error.message
      });
      this.emit('error', { type: 'connection_error', message: error.message, deviceId: this.currentDeviceId, source: 'state' });
    };
    
    // 连接到图像WebSocket端点
    const imageUrl = `${protocol}//${host}:${port}/ws/device-image`;
    this.logger.info(`创建图像WebSocket连接: ${imageUrl}`);
    this.connectionStats.image.attempts++;
    this.connectionStartTime.image = Date.now();
    this.imageWs = new WebSocket(imageUrl);

    this.imageWs.onopen = () => {
      const connectTime = Date.now() - this.connectionStartTime.image;
      this.reconnectAttempts.image = 0;
      this.connectionStats.image.successes++;
      this.connectionStatus.image = 'connected';
      this.logger.info(`✅ 图像WebSocket连接成功建立`, {
        deviceId: this.currentDeviceId,
        connectTime: `${connectTime}ms`,
        url: imageUrl,
        readyState: this.imageWs.readyState
      });
      
      // 添加连接健康检查
      console.log('🔌 图像WebSocket连接健康检查:', {
        url: imageUrl,
        readyState: this.imageWs.readyState,
        bufferedAmount: this.imageWs.bufferedAmount,
        extensions: this.imageWs.extensions,
        protocol: this.imageWs.protocol
      });
      
      // 连接成功后，订阅特定设备的图像更新
      this.subscribeToDevice(this.currentDeviceId, 'image');
      // 发送连接状态更新事件
      this.emit('connected', { deviceId: this.currentDeviceId, type: 'image' });
    };

    this.imageWs.onmessage = (event) => {
      try {
        this.messageStats.image.received++;
        
        // 添加消息接收时间戳
        const receiveTime = Date.now();
        const message = JSON.parse(event.data);
        
        this.logger.debug(`📥 收到图像WebSocket消息[${this.messageStats.image.received}]`, {
          type: message.type,
          device: message.device,
          timestamp: message.timestamp,
          dataSize: event.data.length,
          receiveTime: new Date(receiveTime).toISOString()
        });
        
        // 添加详细的图像消息日志
        console.log('🖼️ 图像WebSocket消息详情:', {
          messageId: this.messageStats.image.received,
          messageType: message.type,
          messageDevice: message.device,
          hasImageData: !!(message.data?.image),
          imageSize: message.data?.image?.data ? message.data.image.data.length : 0,
          imageFormat: message.data?.image?.format
        });
        
        // 改进的图像消息过滤逻辑 - 放宽消息类型检查
        const isForCurrentDevice = this.isMessageForCurrentDevice(message);
        // 支持多种消息类型：image_update, device_image_update, subscription_confirmed, 或者包含 image 字段的消息
        const isValidType = message.type === 'image_update' || 
                           message.type === 'device_image_update' ||
                           message.type === 'subscription_confirmed' ||  // 添加订阅确认消息
                           !!(message.data?.image) ||  // 只要有图像数据就处理
                           !!message.image;            // 兼容其他格式
        const isConnected = this.connectionStatus.image === 'connected';
                
        console.log('🔍 图像消息处理决策:', {
          isForCurrentDevice,
          isValidType,
          isConnected,
          messageType: message.type,
          hasImageData: !!(message.data?.image),
          messageDevice: message.device,
          currentDeviceId: this.currentDeviceId,
          willProcess: isForCurrentDevice && isValidType && isConnected
        });
        
        // 如果消息被拒绝，输出详细原因
        if (!(isForCurrentDevice && isValidType && isConnected)) {
          console.log('❌ 图像消息被拒绝，详细原因:');
          console.log('  - isForCurrentDevice:', isForCurrentDevice, '(设备 ID 匹配检查结果)');
          console.log('  - isValidType:', isValidType, '(消息类型检查结果)');
          console.log('  - isConnected:', isConnected, '(连接状态检查结果)');
          console.log('  - 消息完整内容:', JSON.stringify(message, null, 2));
        }
        
        if (isForCurrentDevice && isValidType && isConnected) {
          this.handleImageMessage(message);
        } else {
          this.logger.debug('🔄 忽略非当前设备或非图像更新消息', {
            messageType: message.type,
            messageDevice: message.device,
            currentDevice: this.currentDeviceId,
            connectionStatus: this.connectionStatus.image,
            reason: !isForCurrentDevice ? '设备不匹配' : 
                   !isValidType ? '消息类型不匹配' : 
                   !isConnected ? '连接状态未就绪' : '未知原因'
          });
        }
      } catch (error) {
        this.messageStats.image.errors++;
        this.logger.error('❌ 图像WebSocket消息解析失败', {
          error: error.message,
          stack: error.stack,
          rawData: event.data.substring(0, 500) + (event.data.length > 500 ? '...' : ''),
          rawDataLength: event.data.length
        });
        this.emit('error', { type: 'parse_error', message: error.message, source: 'image' });
      }
    };

    this.imageWs.onclose = (event) => {
      const connectionDuration = this.connectionStartTime.image ? 
        Date.now() - this.connectionStartTime.image : 0;
      this.connectionStats.image.failures++;
      this.connectionStatus.image = 'disconnected';
      this.logger.info(`图像WebSocket连接关闭`, {
        deviceId: this.currentDeviceId,
        code: event.code,
        reason: event.reason,
        duration: `${connectionDuration}ms`
      });
      
      this.emit('disconnected', { deviceId: this.currentDeviceId, type: 'image', event });

      if (this.reconnectAttempts.image < this.maxReconnectAttempts && this.currentDeviceId !== null) {
        this.reconnectAttempts.image++;
        this.connectionStats.image.reconnects++;
        this.logger.warn(`图像WebSocket尝试重连 (${this.reconnectAttempts.image}/${this.maxReconnectAttempts})`);
        setTimeout(() => {
          // 确保只对当前设备重连，且当前设备ID不为null
          if (this.currentDeviceId !== null && this.currentDeviceId !== undefined) {
            this.connectImage(this.currentDeviceId);
          }
        }, this.reconnectInterval);
        this.emit('reconnecting', { deviceId: this.currentDeviceId, type: 'image' });
      } else {
        this.logger.error(`图像WebSocket达到最大重连次数 (${this.maxReconnectAttempts})`);
        this.emit('max_reconnect_attempts', { deviceId: this.currentDeviceId, type: 'image' });
      }
    };

    this.imageWs.onerror = (error) => {
      this.logger.error('图像WebSocket连接错误', {
        deviceId: this.currentDeviceId,
        error: error.message
      });
      this.emit('error', { type: 'connection_error', message: error.message, deviceId: this.currentDeviceId, source: 'image' });
    };
  }
  
  // 专门连接状态WebSocket的方法
  connectState(deviceId) {
    this.logger.debug(`单独连接状态WebSocket: ${deviceId}`);
    if (this.stateWs && this.stateWs.readyState !== WebSocket.CLOSED && this.stateWs.readyState !== WebSocket.CONNECTING) {
      this.logger.debug('关闭现有状态连接');
      this.stateWs.close();
    }
    
    const wsConfig = window.appConfig?.websocket || {};
    const protocol = 'ws:';
    const host = wsConfig.HOST || process.env.VUE_APP_WS_HOST || '192.168.17.202';
    const port = wsConfig.PORT || process.env.VUE_APP_WS_PORT || 8000;
    const stateUrl = `${protocol}//${host}:${port}/ws/device-state`;
    
    this.connectionStats.state.attempts++;
    this.connectionStartTime.state = Date.now();
    this.stateWs = new WebSocket(stateUrl);
    
    this.stateWs.onopen = () => {
      const connectTime = Date.now() - this.connectionStartTime.state;
      this.reconnectAttempts.state = 0;
      this.connectionStats.state.successes++;
      this.connectionStatus.state = 'connected';
      this.logger.info(`状态WebSocket重连成功`, {
        deviceId,
        connectTime: `${connectTime}ms`
      });
      this.subscribeToDevice(deviceId, 'state');
      this.emit('connected', { deviceId, type: 'state' });
    };
    
    this.stateWs.onmessage = (event) => {
      try {
        // 最基础的调试 - 确认是否进入onmessage
        console.log('🔔 状态WebSocket收到消息!');
        
        const message = JSON.parse(event.data);
        
        // 添加醒目的调试标记
        console.log('=== WebSocket调试信息 START ===');
        console.log('原始消息:', message);
        console.log('消息类型:', message.type);
        console.log('设备ID:', message.device);
        console.log('是否有content:', !!message.content);
        console.log('是否有data:', !!message.data);
        console.log('当前设备ID:', this.currentDeviceId);
        console.log('连接状态:', this.connectionStatus.state);
        
        this.logger.debug('收到状态WebSocket原始消息', {
          rawMessage: message,
          messageType: message.type,
          messageDevice: message.device,
          currentDeviceId: this.currentDeviceId,
          connectionStatus: this.connectionStatus.state,
          hasDataField: !!message.data,
          dataKeys: message.data ? Object.keys(message.data) : [],
          hasContentField: !!message.content,
          contentKeys: message.content ? Object.keys(message.content) : []
        });
        
        // 详细的消息过滤检查
        const isForCurrentDevice = this.isMessageForCurrentDevice(message);
        const isValidMessageType = (message.type === 'status_update' || message.type === 'device_state_update');
        const isConnected = this.connectionStatus.state === 'connected';
        
        this.logger.debug('消息过滤检查详情', {
          isForCurrentDevice: isForCurrentDevice,
          messageType: message.type,
          isValidType: isValidMessageType,
          isConnected: isConnected,
          connectionStatus: this.connectionStatus.state,
          currentDeviceId: this.currentDeviceId,
          messageDeviceId: message.device
        });
        
        // 改进的过滤逻辑 - 即使连接状态不是'connected'也记录消息
        if (isForCurrentDevice && isValidMessageType) {
          if (isConnected) {
            console.log('>>> ✅ 消息通过过滤，准备处理 <<<');
            this.handleStateMessage(message);
          } else {
            console.log('>>> ⚠️  消息匹配但连接状态未就绪，仍记录消息 <<<');
            // 即使连接状态不是'connected'，也尝试处理消息以确保不会丢失
            this.handleStateMessage(message);
          }
        } else {
          console.log('>>> ❌ 消息被过滤 <<<');
          console.log('过滤原因:');
          if (!isForCurrentDevice) console.log('  - 不是当前设备的消息');
          if (!isValidMessageType) console.log('  - 消息类型不匹配');
          if (!isConnected) console.log('  - 连接状态未就绪');
        }
        
        console.log('=== WebSocket调试信息 END ===');
      } catch (error) {
        console.error('WebSocket消息处理错误:', error);
        console.error('原始数据:', event.data);
        this.emit('error', { type: 'parse_error', message: error.message, source: 'state' });
      }
    };
    
    this.stateWs.onclose = (event) => {
      const connectionDuration = this.connectionStartTime.state ? 
        Date.now() - this.connectionStartTime.state : 0;
      this.connectionStats.state.failures++;
      this.connectionStatus.state = 'disconnected';
      this.logger.info(`状态WebSocket连接关闭(重连)`, {
        deviceId,
        code: event.code,
        reason: event.reason,
        duration: `${connectionDuration}ms`
      });
      
      this.emit('disconnected', { deviceId, type: 'state', event });
      
      if (this.reconnectAttempts.state < this.maxReconnectAttempts) {
        this.reconnectAttempts.state++;
        this.connectionStats.state.reconnects++;
        this.logger.warn(`状态WebSocket重连尝试 (${this.reconnectAttempts.state}/${this.maxReconnectAttempts})`);
        setTimeout(() => {
          if (this.currentDeviceId) {
            this.connectState(this.currentDeviceId);
          }
        }, this.reconnectInterval);
        this.emit('reconnecting', { deviceId, type: 'state' });
      } else {
        this.logger.error(`状态WebSocket重连失败，达到最大重连次数`);
      }
    };
    
    this.stateWs.onerror = (error) => {
      this.logger.error('状态WebSocket重连错误', {
        deviceId,
        error: error.message
      });
      this.emit('error', { type: 'connection_error', message: error.message, deviceId, source: 'state' });
    };
  }
  
  // 专门连接图像WebSocket的方法
  connectImage(deviceId) {
    this.logger.debug(`单独连接图像WebSocket: ${deviceId}`);
    if (this.imageWs && this.imageWs.readyState !== WebSocket.CLOSED && this.imageWs.readyState !== WebSocket.CONNECTING) {
      this.logger.debug('关闭现有图像连接');
      this.imageWs.close();
    }
    
    const wsConfig = window.appConfig?.websocket || {};
    const protocol = 'ws:';
    const host = wsConfig.HOST || process.env.VUE_APP_WS_HOST || '192.168.17.202';
    const port = wsConfig.PORT || process.env.VUE_APP_WS_PORT || 8000;
    const imageUrl = `${protocol}//${host}:${port}/ws/device-image`;
    
    this.connectionStats.image.attempts++;
    this.connectionStartTime.image = Date.now();
    this.imageWs = new WebSocket(imageUrl);
    
    this.imageWs.onopen = () => {
      const connectTime = Date.now() - this.connectionStartTime.image;
      this.reconnectAttempts.image = 0;
      this.connectionStats.image.successes++;
      this.connectionStatus.image = 'connected';
      this.logger.info(`图像WebSocket重连成功`, {
        deviceId,
        connectTime: `${connectTime}ms`
      });
      this.subscribeToDevice(deviceId, 'image');
      this.emit('connected', { deviceId, type: 'image' });
    };
    
    this.imageWs.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        if (this.isMessageForCurrentDevice(message) && (message.type === 'image_update' || message.type === 'device_image_update') && this.connectionStatus.image === 'connected') {
          this.handleImageMessage(message);
        }
      } catch (error) {
        this.emit('error', { type: 'parse_error', message: error.message, source: 'image' });
      }
    };
    
    this.imageWs.onclose = (event) => {
      const connectionDuration = this.connectionStartTime.image ? 
        Date.now() - this.connectionStartTime.image : 0;
      this.connectionStats.image.failures++;
      this.connectionStatus.image = 'disconnected';
      this.logger.info(`图像WebSocket连接关闭(重连)`, {
        deviceId,
        code: event.code,
        reason: event.reason,
        duration: `${connectionDuration}ms`
      });
      
      this.emit('disconnected', { deviceId, type: 'image', event });
      
      if (this.reconnectAttempts.image < this.maxReconnectAttempts) {
        this.reconnectAttempts.image++;
        this.connectionStats.image.reconnects++;
        this.logger.warn(`图像WebSocket重连尝试 (${this.reconnectAttempts.image}/${this.maxReconnectAttempts})`);
        setTimeout(() => {
          if (this.currentDeviceId) {
            this.connectImage(this.currentDeviceId);
          }
        }, this.reconnectInterval);
        this.emit('reconnecting', { deviceId, type: 'image' });
      } else {
        this.logger.error(`图像WebSocket重连失败，达到最大重连次数`);
      }
    };
    
    this.imageWs.onerror = (error) => {
      this.logger.error('图像WebSocket重连错误', {
        deviceId,
        error: error.message
      });
      this.emit('error', { type: 'connection_error', message: error.message, deviceId, source: 'image' });
    };
  }

  // 新增方法：判断消息是否属于当前设备
  isMessageForCurrentDevice(message) {
    // 对于设备状态和图像更新消息，如果设备ID为undefined，假设是当前设备的消息
    if ((message.type === 'device_state_update' || message.type === 'device_image_update' || 
         message.type === 'status_update' || message.type === 'image_update') && 
        message.device === undefined) {
      this.logger.debug('接受设备ID为undefined的消息，假设为目标设备消息', {
        messageType: message.type,
        currentDevice: this.currentDeviceId,
        connectionStatus: this.connectionStatus.state
      });
      return true;
    }
    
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
    if (message.type === 'connection' || message.type === 'subscribe' || message.type === 'unsubscribe' || 
        message.type === 'subscription_confirmed') {
      return true;
    }
    
    // 改进：如果消息包含 content 字段（后端实际推送的格式），且已设置当前设备 ID，假设是当前设备的消息
    if (message.content && this.currentDeviceId !== null && this.currentDeviceId !== undefined) {
      this.logger.debug('接受包含 content 字段的消息，假设是当前设备消息', {
        hasContent: !!message.content,
        currentDevice: this.currentDeviceId
      });
      return true;
    }
    
    // 改进：如果消息包含 data 字段，且已设置当前设备 ID，假设是当前设备的消息
    if (message.data && this.currentDeviceId !== null && this.currentDeviceId !== undefined) {
      this.logger.debug('接受包含 data 字段的消息，假设是当前设备消息', {
        hasData: !!message.data,
        currentDevice: this.currentDeviceId
      });
      return true;
    }
    
    // 默认情况下，拒绝消息
    this.logger.debug('拒绝非当前设备或非状态更新消息', {
      messageType: message.type,
      messageDevice: message.device,
      currentDevice: this.currentDeviceId,
      connectionStatus: this.connectionStatus.state
    });
    return false;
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
    
    // 检查数字 ID 与设备名之间的映射关系
    // 如果当前设备ID 是数字，检查是否与设备名匹配
    const deviceIdMap = {
      '1': 'truck1',
      '2': 'truck2',
      '3': 'excavator1',
      '4': 'bulldozer1',
      '5': 'loader1'
    };
        
    if (deviceIdMap[currentDeviceStr] === messageDeviceStr) {
      return true;
    }
        
    // 如果当前设备ID 是设备名，检查是否与数字 ID 匹配
    const deviceNameMap = {
      'truck1': '1',
      'truck2': '2',
      'excavator1': '3',
      'bulldozer1': '4',
      'loader1': '5'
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
      
      this.logger.info(`发送${type}订阅消息`, {
        deviceId: standardDeviceId,
        messageType: subscribeMessage.type,
        connectionType: type
      });
      
      if (type === 'state') {
        this.stateWs.send(JSON.stringify(subscribeMessage));
        this.deviceSubscriptions.add(`${standardDeviceId}_state`);
        this.logger.debug(`状态订阅已添加: ${standardDeviceId}_state`);
      } else if (type === 'image') {
        this.imageWs.send(JSON.stringify(subscribeMessage));
        this.deviceSubscriptions.add(`${standardDeviceId}_image`);
        this.logger.debug(`图像订阅已添加: ${standardDeviceId}_image`);
      }
    } else {
      this.logger.warn(`无法发送${type}订阅消息 - WebSocket未连接`, {
        deviceId,
        stateReadyState: this.stateWs?.readyState,
        imageReadyState: this.imageWs?.readyState,
        connectionType: type
      });
    }
  }
  
  // 将设备ID 转换为标准格式（数字转为设备名）
  convertToDeviceNameFormat(deviceId) {
    const deviceIdStr = String(deviceId);
      
    // 数字 ID 到设备名的映射
    const deviceIdMap = {
      '1': 'truck1',
      '2': 'truck2',
      '3': 'excavator1',
      '4': 'bulldozer1',
      '5': 'loader1'
    };
      
    // 如果是数字 ID，转换为设备名；否则保持原样
    return deviceIdMap[deviceIdStr] || deviceIdStr;
  }

  // 取消订阅特定设备的状态或图像更新
  unsubscribeFromDevice(deviceId, type = 'both') {
    const standardDeviceId = this.convertToDeviceNameFormat(deviceId);
    
    this.logger.debug(`取消订阅设备: ${standardDeviceId}`, { type });
    
    if (type === 'state' || type === 'both') {
      if (this.stateWs && this.stateWs.readyState === WebSocket.OPEN) {
        const unsubscribeMessage = {
          type: 'unsubscribe',
          device: standardDeviceId
        };
        this.logger.debug(`发送状态取消订阅消息`, {
          deviceId: standardDeviceId,
          messageType: unsubscribeMessage.type
        });
        this.stateWs.send(JSON.stringify(unsubscribeMessage));
        this.deviceSubscriptions.delete(`${standardDeviceId}_state`);
        this.logger.debug(`状态订阅已移除: ${standardDeviceId}_state`);
      }
    }
    
    if (type === 'image' || type === 'both') {
      if (this.imageWs && this.imageWs.readyState === WebSocket.OPEN) {
        const unsubscribeMessage = {
          type: 'unsubscribe',
          device: standardDeviceId
        };
        this.logger.debug(`发送图像取消订阅消息`, {
          deviceId: standardDeviceId,
          messageType: unsubscribeMessage.type
        });
        this.imageWs.send(JSON.stringify(unsubscribeMessage));
        this.deviceSubscriptions.delete(`${standardDeviceId}_image`);
        this.logger.debug(`图像订阅已移除: ${standardDeviceId}_image`);
      }
    }
  }

  // 处理状态消息
  handleStateMessage(message) {
    this.messageStats.state.processed++;
    
    // 调试：检查消息的实际结构
    this.logger.debug('处理状态消息 - 原始数据结构分析', {
      rawMessage: message,
      messageType: message.type,
      device: message.device,
      timestamp: message.timestamp,
      hasDataField: !!message.data,
      dataKeys: message.data ? Object.keys(message.data) : [],
      messageKeys: Object.keys(message)
    });
    
    // 适应不同的数据结构 - 根据后端实际格式优化
    let actualData = null;
    
    // 优先检查content字段（后端实际使用的字段）
    if (message.content) {
      actualData = message.content;
      this.logger.debug('使用content字段作为数据源', {
        contentKeys: Object.keys(message.content),
        sampleData: {
          ctrl_permission: message.content.ctrl_permission,
          dispstatus: message.content.dispstatus,
          engineRpm: message.content.engineRpm
        }
      });
    } 
    // 其次检查data字段
    else if (message.data) {
      actualData = message.data;
      this.logger.debug('使用data字段作为数据源');
    }
    // 最后从消息主体提取状态数据
    else if (Object.keys(message).length > 3) {
      const statusFields = Object.keys(message).filter(key => 
        !['type', 'device', 'timestamp'].includes(key)
      );
      if (statusFields.length > 0) {
        actualData = {};
        statusFields.forEach(key => {
          actualData[key] = message[key];
        });
        this.logger.debug('从消息主体提取状态数据', { extractedFields: statusFields });
      }
    }
    
    // 如果仍然没有数据，记录警告
    if (!actualData) {
      this.logger.warn('未能提取有效的状态数据', {
        messageType: message.type,
        messageKeys: Object.keys(message),
        hasContent: !!message.content,
        hasData: !!message.data
      });
    }
    
    this.logger.info(`处理状态消息[${this.messageStats.state.processed}]`, {
      device: message.device,
      messageType: message.type,
      timestamp: message.timestamp,
      hasActualData: !!actualData,
      actualDataKeys: actualData ? Object.keys(actualData) : []
    });
    
    // 检查WebSocket连接状态，只有在连接正常时才处理数据
    if (this.connectionStatus.state !== 'connected') {
      this.logger.warn('WebSocket状态连接未就绪，丢弃接收到的状态消息', {
        message,
        currentStatus: this.connectionStatus.state
      });
      return;
    }
    
    // 更新连接状态 - 收到状态消息说明状态连接正常
    this.connectionStatus.state = 'connected';
    this.connectionStatus.isConnected = true;
    
    // 发送状态更新事件
    this.emit('device_state_update', {
      device: message.device,
      data: actualData,  // 使用处理后的实际数据
      timestamp: message.timestamp
    });
    
    // 同时发送合并数据事件，但图像部分为null
    this.emit('device_merged_data', {
      device: message.device,
      status: actualData,
      image: null,
      timestamp: message.timestamp
    });
    
    // 发送连接状态更新事件，通知所有订阅者连接状态已更新
    this.emit('connected', {
      type: 'state',
      deviceId: this.currentDeviceId
    });
    
    this.logger.debug('状态消息处理完成', {
      deviceId: message.device,
      eventType: 'device_state_update'
    });
  }

  // 处理图像消息
  handleImageMessage(message) {
    this.messageStats.image.processed++;
    this.logger.info(`处理图像消息[${this.messageStats.image.processed}]`, {
      device: message.device,
      messageType: message.type,
      timestamp: message.timestamp,
      hasImageData: !!(message.data?.image),
      imageDataSize: message.data?.image ? message.data.image.length : 0
    });
    
    // 检查WebSocket连接状态，只有在连接正常时才处理数据
    if (this.connectionStatus.image !== 'connected') {
      this.logger.warn('WebSocket图像连接未就绪，丢弃接收到的图像消息', {
        message,
        currentStatus: this.connectionStatus.image
      });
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
    
    this.logger.debug('图像消息处理完成', {
      deviceId: message.device,
      eventType: 'device_image_update'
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
    const wsHost = process.env.VUE_APP_WS_HOST || '192.168.17.202';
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
    this.logger.info('收到断开连接事件', data);
    
    if (data.type === 'state') {
      this.connectionStatus.state = 'disconnected';
    } else if (data.type === 'image') {
      this.connectionStatus.image = 'disconnected';
    }
    
    this.logger.info('连接状态更新', this.connectionStatus);
    
    // 发送断开连接事件
    this.emit('disconnected', {
      type: data.type,
      deviceId: this.currentDeviceId
    });
  }
  
  // 获取连接统计信息
  getConnectionStats() {
    return {
      connections: this.connectionStats,
      messages: this.messageStats,
      currentStatus: this.connectionStatus,
      currentDeviceId: this.currentDeviceId,
      subscriptions: Array.from(this.deviceSubscriptions)
    };
  }
  
  // 重置统计信息
  resetStats() {
    this.connectionStats = {
      state: { attempts: 0, successes: 0, failures: 0, reconnects: 0 },
      image: { attempts: 0, successes: 0, failures: 0, reconnects: 0 }
    };
    this.messageStats = {
      state: { received: 0, processed: 0, errors: 0 },
      image: { received: 0, processed: 0, errors: 0 }
    };
    this.logger.info('统计信息已重置');
  }
}

// 全局实例
const websocketService = new WebSocketService();
export default websocketService;