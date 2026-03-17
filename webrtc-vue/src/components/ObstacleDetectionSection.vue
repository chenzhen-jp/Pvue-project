<template>
  <section class="content-card left2">
    <!-- 左障碍监测窗口 - 俯视图像 -->
    <div class="obstacle-window">
      <div class="window-title">障碍监测-俯视</div>
      <img 
        v-show="topDownImage && !topDownCanvasImage" 
        :src="topDownImage" 
        alt="俯视图像" 
        class="obstacle-image"
        @load="onTopDownImageLoad"
      />
      <canvas 
        v-show="topDownCanvasImage" 
        ref="topDownCanvasRef" 
        :width="canvasWidth" 
        :height="canvasHeight" 
        class="obstacle-canvas"
      />
      <div v-show="!topDownImage && !topDownCanvasImage" class="no-obstacle-placeholder">
        <div v-if="isTopDownLoading" class="loading-message">加载中...</div>
        <div v-else>暂无俯视图像数据</div>
      </div>
    </div>
    
    <!-- 右障碍监测窗口 - 水平图像 -->
    <div class="obstacle-window">
      <div class="window-title">障碍监测-水平</div>
      <img 
        v-show="horizontalImage && !horizontalCanvasImage" 
        :src="horizontalImage" 
        alt="水平图像" 
        class="obstacle-image"
        @load="onHorizontalImageLoad"
      />
      <canvas 
        v-show="horizontalCanvasImage" 
        ref="horizontalCanvasRef" 
        :width="canvasWidth" 
        :height="canvasHeight" 
        class="obstacle-canvas"
      />
      <div v-show="!horizontalImage && !horizontalCanvasImage" class="no-obstacle-placeholder">
        <div v-if="isHorizontalLoading" class="loading-message">加载中...</div>
        <div v-else>暂无水平图像数据</div>
      </div>
    </div>
  </section>
</template>

<script>
import { IMAGE_CONFIG, LOG_CONFIG } from '@/config/frontend-config.js';
import deviceDataManager from '@/services/device-data-manager'; // 导入统一数据管理器

export default {
  name: 'ObstacleDetectionSection',
  props: {
    currentDeviceId: {
      type: [String, Number],
      default: null
    }
  },
  data() {
    return {
      // 俯视图像数据
      topDownImage: null,
      topDownCanvasImage: null,
      
      // 水平图像数据
      horizontalImage: null,
      horizontalCanvasImage: null,
      
      // 加载状态
      isTopDownLoading: false,
      isHorizontalLoading: false,
      
      // 画布尺寸 - 从配置中获取
      canvasWidth: IMAGE_CONFIG.OBSTACLE_DETECTION.CANVAS_WIDTH,
      canvasHeight: IMAGE_CONFIG.OBSTACLE_DETECTION.CANVAS_HEIGHT,
      
      // 取消订阅函数
      unsubscribeObstacleData: null,
      unsubscribeConnection: null,
      
      // 数据接收超时计时器
      dataTimeoutTimer: null
    }
  },
  mounted() {
    // 订阅统一数据管理器的障碍检测数据
    this.unsubscribeObstacleData = deviceDataManager.subscribeToObstacleData(this.handleMergedData.bind(this));
    
    // 订阅连接状态变化
    this.unsubscribeConnection = deviceDataManager.subscribeToConnectionStatus((connectionStatus) => {
      if (!connectionStatus.isConnected) {
        // 设备断开连接时，重置图像数据
        this.resetForDeviceChange();
      }
    });
    
    // 设置初始加载状态
    this.isTopDownLoading = true;
    this.isHorizontalLoading = true;
    
    if (LOG_CONFIG.ENABLE_DEBUG) {
      console.log('障碍检测组件已挂载，当前设备ID:', this.currentDeviceId);
    }
    
    // 确保组件准备好接收当前设备的数据
    this.$nextTick(() => {
      this.ensureReadyForCurrentDevice();
    });
  },
  beforeUnmount() {
    // 移除数据管理器的订阅
    if (this.unsubscribeObstacleData) {
      this.unsubscribeObstacleData();
    }
    if (this.unsubscribeConnection) {
      this.unsubscribeConnection();
    }
    
    // 清除数据接收超时计时器
    if (this.dataTimeoutTimer) {
      clearTimeout(this.dataTimeoutTimer);
      this.dataTimeoutTimer = null; // 添加这一行确保计时器被清理
    }
  },
  watch: {
    // 监听设备ID变化，清除旧的图像数据并重新订阅新设备
    currentDeviceId: {
      handler(newDeviceId, oldDeviceId) {
        if (newDeviceId !== oldDeviceId) {
          // 设备切换时重置组件状态
          this.resetForDeviceChange();
          
          if (LOG_CONFIG.ENABLE_DEBUG) {
            console.log('障碍检测组件：设备ID已切换，已重置状态以接收新设备数据', { oldDeviceId, newDeviceId });
          }
          
          // 为新设备重新设置数据接收超时提醒
          this.$nextTick(() => {
            this.ensureReadyForCurrentDevice();
          });
        }
      },
      immediate: true,
      // 使用深度监听以确保变化被捕捉到
      deep: true
    }
  },
  methods: {
    // 在设备ID更改后重置组件状态
    resetForDeviceChange() {
      // 清空所有图像数据
      this.topDownImage = null;
      this.topDownCanvasImage = null;
      this.horizontalImage = null;
      this.horizontalCanvasImage = null;
      
      // 重置加载状态
      this.isTopDownLoading = true;
      this.isHorizontalLoading = true;
      
      if (LOG_CONFIG.ENABLE_DEBUG) {
        console.log('障碍检测组件：已为设备切换重置状态');
      }
    },
    
    // 确保组件准备好接收当前设备的数据
    ensureReadyForCurrentDevice() {
      if (LOG_CONFIG.ENABLE_DEBUG) {
        console.log('障碍检测组件：确保为当前设备做好准备', this.currentDeviceId);
      }
      
      // 为当前设备设置数据接收超时提醒
      this.setDataTimeoutForCurrentDevice();
    },
    
    // 重置数据接收超时计时器
    resetDataTimeoutTimer() {
      // 清除现有的超时计时器
      if (this.dataTimeoutTimer) {
        clearTimeout(this.dataTimeoutTimer);
      }
      
      // 设置新的超时计时器，如果在一定时间内没有收到数据则提醒
      this.dataTimeoutTimer = setTimeout(() => {
        if (LOG_CONFIG.ENABLE_DEBUG) {
          console.log('障碍检测组件：在规定时间内未收到当前设备的图像数据', this.currentDeviceId);
        }
      }, 10000); // 10秒超时
    },
    
    // 为当前设备设置数据接收超时提醒
    setDataTimeoutForCurrentDevice() {
      // 清除现有的超时计时器
      if (this.dataTimeoutTimer) {
        clearTimeout(this.dataTimeoutTimer);
      }
      
      // 设置新的超时计时器，如果在一定时间内没有收到当前设备的数据则提醒
      this.dataTimeoutTimer = setTimeout(() => {
        if (LOG_CONFIG.ENABLE_DEBUG) {
          console.log('障碍检测组件：在规定时间内未收到当前设备的图像数据', this.currentDeviceId);
        }
      }, 10000); // 10秒超时
    },

    // 处理统一数据管理器的合并数据
    handleMergedData(obstacleData, connectionStatus) {
      // 处理数据结构兼容性：支持新旧格式
      const actualData = obstacleData.data || obstacleData;
      
      if (LOG_CONFIG.ENABLE_DEBUG) {
        console.log('障碍检测 - 收到合并数据:', obstacleData);
        console.log('实际处理数据:', actualData);
        console.log('当前组件关注的设备ID:', this.currentDeviceId);
        console.log('消息所属设备ID:', obstacleData.device);
      }
      
      try {
        // 检查是否有图像数据
        if (actualData.image && actualData.image.data) {
          // 验证消息是否属于当前设备（由于deviceDataManager已经处理了设备过滤，这里不需要再次过滤）
          // 但我们可以额外验证以确保数据完整性
          const deviceIdMatches = this.isDeviceMatch(actualData.device || obstacleData.device, this.currentDeviceId);
          
          if (deviceIdMatches) {
            this.processImageMessage(actualData);
          } else {
            if (LOG_CONFIG.ENABLE_DEBUG) {
              console.log('障碍检测组件：忽略不属于当前设备的数据', { 
                expected: this.currentDeviceId, 
                received: obstacleData.device 
              });
            }
          }
        }
      } catch (error) {
        console.error('处理合并数据时出错:', error);
        console.error('错误的消息内容:', obstacleData);
      }
    },
    
    // 辅助方法：检查设备ID是否匹配
    isDeviceMatch(receivedDeviceId, expectedDeviceId) {
      if (!expectedDeviceId || !receivedDeviceId) {
        return false;
      }
      
      const expectedStr = String(expectedDeviceId);
      const receivedStr = String(receivedDeviceId);
      
      // 完全匹配
      if (expectedStr === receivedStr) {
        return true;
      }
      
      // 使用统一的设备ID映射配置
      const appConfig = window.appConfig || {};
      const deviceMapping = appConfig.deviceMapping || {};
      const deviceIdToNameMap = deviceMapping.deviceIdToNameMap || {};
      const deviceNameToIdMap = deviceMapping.deviceNameToIdMap || {};
      
      // 如果没有配置，使用本地备用映射
      const localDeviceIdMap = {
        '1': 'truck1',
        '2': 'truck2',
        '3': 'truck3',
        '4': 'truck4',
        '5': 'truck5',
        '6': 'hoist1'
      };
      
      const localDeviceNameMap = {
        'truck1': '1',
        'truck2': '2',
        'truck3': '3',
        'truck4': '4',
        'truck5': '5',
        'hoist1': '6'
      };
      
      const deviceIdMap = Object.keys(deviceIdToNameMap).length > 0 ? deviceIdToNameMap : localDeviceIdMap;
      const deviceNameMap = Object.keys(deviceNameToIdMap).length > 0 ? deviceNameToIdMap : localDeviceNameMap;
      
      // 检查映射关系
      if (deviceIdMap[expectedStr] === receivedStr || deviceNameMap[expectedStr] === receivedStr) {
        return true;
      }
      
      // 检查包含关系
      if (receivedStr.includes(expectedStr) || expectedStr.includes(receivedStr)) {
        return true;
      }
      
      return false;
    },
    
    // 处理具体的图像消息
    processImageMessage(data) {
      // 检查图像数据是否存在
      if (!data.image || !data.image.data) {
        if (LOG_CONFIG.ENABLE_DEBUG) {
          console.log('障碍检测组件：收到的消息中没有图像数据', data);
        }
        return;
      }
      
      // 使用合并数据中的图像信息
      const imageData = `data:image/jpeg;base64,${data.image.data}`;
      
      // 优先根据图像类型信息判断，如果没有类型信息则根据图像尺寸判断
      let isTopDownImage = false;
      
      // 检查是否有view_type信息
      if (data.image.view_type) {
        isTopDownImage = (data.image.view_type === 'top_down');
      } else {
        // 如果没有view_type信息，根据图像尺寸判断
        isTopDownImage = (data.image.height > data.image.width);  // 高度大于宽度通常是俯视图
      }
      
      if (isTopDownImage) {  // 俯视图
        if (LOG_CONFIG.ENABLE_DEBUG) {
          console.log('俯视图像 - 检测到图像数据，格式: jpeg_base64, 数据长度:', data.image.data ? data.image.data.length : 'N/A');
        }
        // 只有当图像确实是俯视类型时才更新俯视图像
        this.topDownImage = imageData;
        this.isTopDownLoading = false;
        
        if (LOG_CONFIG.ENABLE_DEBUG) {
          console.log('收到俯视图像');
        }
      } else {  // 水平图
        if (LOG_CONFIG.ENABLE_DEBUG) {
          console.log('水平图像 - 检测到图像数据，格式: jpeg_base64, 数据长度:', data.image.data ? data.image.data.length : 'N/A');
        }
        // 只有当图像确实是水平类型时才更新水平图像
        this.horizontalImage = imageData;
        this.isHorizontalLoading = false;
        
        if (LOG_CONFIG.ENABLE_DEBUG) {
          console.log('收到水平图像');
        }
      }
      
      if (LOG_CONFIG.ENABLE_DEBUG) {
        console.log('障碍检测组件：处理图像消息完成', { device: data.device, imageType: data.image ? (data.image.view_type || (data.image.height > data.image.width ? 'topDown' : 'horizontal')) : 'unknown' });
      }
      
      // 重置数据接收超时计时器
      this.resetDataTimeoutTimer();
    },
    
    // 清空图像数据
    clearImageData() {
      this.topDownImage = null;
      this.topDownCanvasImage = null;
      this.horizontalImage = null;
      this.horizontalCanvasImage = null;
      
      // 重置加载状态
      this.isTopDownLoading = true;
      this.isHorizontalLoading = true;
      
      if (LOG_CONFIG.ENABLE_DEBUG) {
        console.log('障碍检测组件：已清空图像数据');
      }
    },

    onTopDownImageLoad(event) {
      // 俯视图像加载完成
      if (LOG_CONFIG.ENABLE_DEBUG) {
        console.log('俯视图像加载完成');
      }
    },
    onHorizontalImageLoad(event) {
      // 水平图像加载完成
      if (LOG_CONFIG.ENABLE_DEBUG) {
        console.log('水平图像加载完成');
      }
    }
  }
}
</script>

<style scoped>
.content-card {
  background-color: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  padding: 0;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  overflow: hidden;
  position: relative;
}

.left2 {
  grid-column: 2;
  grid-row: 3;
  display: flex;
  justify-content: flex-start; /* 改为flex-start消除中间间距 */
  align-items: center;
  padding: 0;
  gap: 10px; /* 添加gap: 0确保无间隙 */
}

/* 障碍监测窗口样式 */
.obstacle-window {
  width: 370px;
  height: 410px;
  background-color: #1a2238;
  border-radius: 3px; /* 减小到3px使边框更紧凑 */
  border: 2px solid var(--border-color);
  position: relative;
  overflow: hidden;
  margin: 0;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
  /* 添加标题区域的内边距，确保标题不被内容覆盖 */
  padding-top: 30px;
  align-items: center;  /* 添加居中对齐 */
  justify-content: center;  /* 添加居中对齐 */
}

/* 标题样式 */
.window-title {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  background-color: #151b2d;
  color: #e0e0e0;
  font-size: 16px;
  font-weight: bold;
  padding: 8px 12px;
  text-align: center;
  z-index: 2;
}

/* 图像显示样式 - 修改为居中并占满区域 */
.obstacle-image {
  width: 100%;
  height: 100%;
  object-fit: contain;  /* 使用配置中的object-fit值 */
  position: absolute;
  top: 0;
  left: 0;
  display: block;
  margin: auto;  /* 居中显示 */
}

.obstacle-canvas {
  width: 100%;
  height: 100%;
  object-fit: contain;  /* 使用配置中的object-fit值 */
  position: absolute;
  top: 0;
  left: 0;
  display: block;
  margin: auto;  /* 居中显示 */
}

/* 占位符样式 */
.no-obstacle-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  position: absolute;
  top: 0;
  left: 0;
  background-color: rgba(26, 34, 56, 0.8);
  z-index: 1;
  color: #a0aec0;
  text-align: center;
  padding: 1px; /* 减小到1px */
  box-sizing: border-box;
}

.loading-message {
  font-size: 18px;
  color: #00d4ff;
  margin-bottom: 1px; /* 减小到1px */
}

/* 旧的障碍物动画元素（可选保留，如果需要的话） */
/* .obstacle {
  position: absolute;
  width: 40px;
  height: 40px;
  background-color: var(--danger-color);
  border-radius: 50%;
  bottom: 30px;
  animation: obstacleMove 4s infinite alternate ease-in-out;
}

.obstacle-left {
  left: 50px;
  animation-delay: 0.5s;
}

.obstacle-right {
  right: 80px;
  animation-delay: 1s;
}

@keyframes obstacleMove {
  0% { transform: translateY(0px); }
  50% { transform: translateY(-150px); }
  100% { transform: translateY(0px); }
} */
</style>