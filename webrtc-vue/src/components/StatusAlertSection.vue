<template>
  <section class="content-card left1">
    <h2 class="content-title">设备运行状态</h2>
    <!-- 状态指标网格 -->
    <div class="status-grid">
      <div
        v-for="status in mappedDeviceStatus"
        :key="status.id"
        class="status-item"
        :style="{
          backgroundColor: status.color || '#151b2d',
          borderLeftColor: status.color || '#00d4ff'
        }"
      >
        <div class="status-name">{{ status.name }}</div>
        <div 
          class="status-value"
          :style="{ color: status.value && status.value.includes('异常') ? '#ff4757' : '#e0e0e0' }"
        >
          {{ status.value }}
        </div>
      </div>
    </div>
    
    <h2 class="content-title">报警信息</h2>
    <!-- 报警信息网格 -->
    <div class="alert-section-wrapper">
      <div v-if="shouldShowNoAlerts" class="no-alerts">
        暂无故障信息
      </div>
      <div v-else class="alert-grid">
        <div
          v-for="alert in convertedAlerts"
          :key="alert.id"
          class="alert-item"
          :style="{ borderLeftColor: getAlertColor(alert.severity) }"
        >
          <div class="status-name">{{ alert.name }}</div>
          <div class="status-value">{{ alert.value }}</div>
        </div>
      </div>
    </div>
  </section>
</template>

<script>
import { FIXED_DEVICE_STATUS_FIELDS, FIXED_ALERT_FIELDS } from '@/config/device-status-config';
import deviceDataManager from '@/services/device-data-manager'; // 导入统一数据管理器

export default {
  name: 'StatusAlertSection',
  // 移除所有props，使用统一数据管理器
  data() {
    return {
      // 从统一数据管理器获取的数据
      currentDeviceStatus: {},
      currentAlerts: [],
      currentConnectionStatus: {
        isConnected: false,
        zmqConnected: false,
        imageConnected: false
      },
      // 关键修复：添加缺失的currentDeviceId属性
      currentDeviceId: null,
      // 用于取消订阅的函数
      unsubscribeStatus: null,
      unsubscribeAlerts: null,
      unsubscribeConnection: null
    }
  },
  computed: {
    // 将API返回的设备状态数据映射到固定的9个字段中
    mappedDeviceStatus() {
      // 强制刷新计算属性 - 解决Vue响应式问题
      const forceUpdate = this.currentDeviceStatus && this.currentConnectionStatus ? Date.now() : 0;
      
      // 添加详细的连接状态诊断信息
      console.log('🔍 StatusAlertSection 连接状态诊断:', {
        forceUpdate,
        isConnected: this.currentConnectionStatus.isConnected,
        zmqConnected: this.currentConnectionStatus.zmqConnected,
        imageConnected: this.currentConnectionStatus.imageConnected,
        hasDeviceStatus: !!this.currentDeviceStatus,
        deviceStatusKeys: this.currentDeviceStatus ? Object.keys(this.currentDeviceStatus) : [],
        currentDeviceId: this.currentDeviceId
      });
      
      // 优先检查设备连接状态：如果设备未连接，显示"无信号"
      if (!this.currentConnectionStatus.isConnected) {
        return [
          // 第一行：4个字段
          { 
            id: 'connection_status', 
            name: '连接状态', 
            value: '无信号', 
            type: 'connection', 
            color: '#151b2d' 
          },
          { 
            id: 'left_wheel_rotation', 
            name: '左轮转动', 
            value: '无信号', 
            type: 'rotation', 
            color: '#151b2d' 
          },
          { 
            id: 'right_wheel_rotation', 
            name: '右轮转动', 
            value: '无信号', 
            type: 'rotation', 
            color: '#151b2d' 
          },
          { 
            id: 'left_wheel_speed', 
            name: '左轮转速', 
            value: '无信号', 
            type: 'speed', 
            color: '#151b2d' 
          },
          
          // 第二行：4个字段
          { 
            id: 'right_wheel_speed', 
            name: '右轮转速', 
            value: '无信号', 
            type: 'speed', 
            color: '#151b2d' 
          },
          { 
            id: 'left_steering', 
            name: '左轮转向', 
            value: '无信号', 
            type: 'steering', 
            color: '#151b2d' 
          },
          { 
            id: 'right_steering', 
            name: '右轮转向', 
            value: '无信号', 
            type: 'steering', 
            color: '#151b2d' 
          },
          { 
            id: 'system_status', 
            name: '系统状态', 
            value: '无信号', 
            type: 'system', 
            color: '#151b2d' 
          },
          
          // 第三行：1 个字段
          { 
            id: 'control_mode', 
            name: '控制模式', 
            value: '无信号', 
            type: 'control', 
            color: '#151b2d' 
          },
          {
            id: 'external_hazard',
            name: '外界危险源',
            value: '无信号',
            type: 'hazard',
            color: '#151b2d'
          }
        ];
      }
        
      // 检查设备是否已连接但还没有有效的设备状态数据
      // 在设备切换期间，可能会暂时出现这种情况，此时显示"等待数据"而不是"无信号"
      if (this.currentConnectionStatus.isConnected && 
          this.currentDeviceStatus && 
          Object.keys(this.currentDeviceStatus).length === 0 &&
          // 只有当连接状态是最近更新的（比如在几秒内），才显示等待状态
          this.currentConnectionStatus.isConnected) {
        // 显示"等待数据"而不是"无信号"，表示正在等待新设备的数据
        return [
          // 第一行：4个字段
          { 
            id: 'connection_status', 
            name: '连接状态', 
            value: '已连接', 
            type: 'connection', 
            color: '#151b2d' 
          },
          { 
            id: 'left_wheel_rotation', 
            name: '左轮转动', 
            value: '等待数据', 
            type: 'rotation', 
            color: '#151b2d' 
          },
          { 
            id: 'right_wheel_rotation', 
            name: '右轮转动', 
            value: '等待数据', 
            type: 'rotation', 
            color: '#151b2d' 
          },
          { 
            id: 'left_wheel_speed', 
            name: '左轮转速', 
            value: '等待数据', 
            type: 'speed', 
            color: '#151b2d' 
          },
          
          // 第二行：4个字段
          { 
            id: 'right_wheel_speed', 
            name: '右轮转速', 
            value: '等待数据', 
            type: 'speed', 
            color: '#151b2d' 
          },
          { 
            id: 'left_steering', 
            name: '左轮转向', 
            value: '等待数据', 
            type: 'steering', 
            color: '#151b2d' 
          },
          { 
            id: 'right_steering', 
            name: '右轮转向', 
            value: '等待数据', 
            type: 'steering', 
            color: '#151b2d' 
          },
          { 
            id: 'system_status', 
            name: '系统状态', 
            value: '等待数据', 
            type: 'system', 
            color: '#151b2d' 
          },
          
          // 第三行：1 个字段
          { 
            id: 'control_mode', 
            name: '控制模式', 
            value: '等待数据', 
            type: 'control', 
            color: '#151b2d' 
          },
          {
            id: 'external_hazard',
            name: '外界危险源',
            value: '等待数据',
            type: 'hazard',
            color: '#151b2d'
          }
        ];
      }

      // 调试：输出接收到的完整数据
      console.log('DEBUG: currentDeviceStatus received:', this.currentDeviceStatus);
      
      // 改进的数据提取逻辑 - 更加健壮地处理不同数据结构
      const extractValue = (fieldName) => {
        // 尝试多种路径获取数据
        return this.currentDeviceStatus.content?.[fieldName] || 
               this.currentDeviceStatus[fieldName] || 
               this.currentDeviceStatus.data?.[fieldName] ||
               '无信号';
      };
      
      console.log('📊 数据提取诊断:', {
        vehicle_left_running: extractValue('vehicle_left_running'),
        vehicle_right_running: extractValue('vehicle_right_running'),
        vehicle_vel_left: extractValue('vehicle_vel_left'),
        vehicle_vel_right: extractValue('vehicle_vel_right'),
        strLeftTurn: extractValue('strLeftTurn'),
        strRightTurn: extractValue('strRightTurn'),
        Sys_error_status: extractValue('Sys_error_status'),
        ctrl_permission: extractValue('ctrl_permission'),
        strDanger: extractValue('strDanger')
      });
      
      // 设备已连接且有数据时，显示实际状态数据
      console.log('🔍 最终映射结果:', {
        connection_status: '已连接',
        left_wheel_rotation: extractValue('vehicle_left_running'),
        right_wheel_rotation: extractValue('vehicle_right_running'),
        left_wheel_speed: extractValue('vehicle_vel_left'),
        right_wheel_speed: extractValue('vehicle_vel_right'),
        left_steering: extractValue('strLeftTurn'),
        right_steering: extractValue('strRightTurn'),
        system_status: extractValue('Sys_error_status'),
        control_mode: extractValue('ctrl_permission'),
        external_hazard: extractValue('strDanger')
      });
      
      return [
        // 第一行：4个字段
        { 
          id: 'connection_status', 
          name: '连接状态', 
          value: '已连接', 
          type: 'connection', 
          color: '#151b2d' 
        },
        { 
          id: 'left_wheel_rotation', 
          name: '左轮转动', 
          value: this.getStatusValue('vehicle_left_running', extractValue('vehicle_left_running'), '无信号'), 
          type: 'rotation', 
          color: '#151b2d' 
        },
        { 
          id: 'right_wheel_rotation', 
          name: '右轮转动', 
          value: this.getStatusValue('vehicle_right_running', extractValue('vehicle_right_running'), '无信号'), 
          type: 'rotation', 
          color: '#151b2d' 
        },
        { 
          id: 'left_wheel_speed', 
          name: '左轮转速', 
          value: this.getStatusValue('vehicle_vel_left', extractValue('vehicle_vel_left'), '无信号'), 
          type: 'speed', 
          color: '#151b2d' 
        },
          
        // 第二行：4个字段
        { 
          id: 'right_wheel_speed', 
          name: '右轮转速', 
          value: this.getStatusValue('vehicle_vel_right', extractValue('vehicle_vel_right'), '无信号'), 
          type: 'speed', 
          color: '#151b2d' 
        },
        { 
          id: 'left_steering', 
          name: '左轮转向', 
          value: this.getStatusValue('strLeftTurn', extractValue('strLeftTurn'), '无信号'), 
          type: 'steering', 
          color: '#151b2d' 
        },
        { 
          id: 'right_steering', 
          name: '右轮转向', 
          value: this.getStatusValue('strRightTurn', extractValue('strRightTurn'), '无信号'), 
          type: 'steering', 
          color: '#151b2d' 
        },
        { 
          id: 'system_status', 
          name: '系统状态', 
          value: this.getStatusValue('Sys_error_status', extractValue('Sys_error_status'), 0),
          type: 'system', 
          color: '#151b2d' 
        },
          
        // 第三行：1 个字段
        { 
          id: 'control_mode', 
          name: '控制模式', 
          value: this.getStatusValue('ctrl_permission', extractValue('ctrl_permission'), '无信号'), 
          type: 'control', 
          color: '#151b2d' 
        },
        {
          id: 'external_hazard',
          name: '外界危险源',
          value: this.getStatusValue('strDanger', extractValue('strDanger'), '无信号'),
          type: 'hazard',
          color: '#151b2d'
        }
      ];
    },
    
    // 将API返回的报警数据转换为前端显示格式
    convertedAlerts() {
      // 如果设备未连接，显示"无信号"
      if (!this.currentConnectionStatus.isConnected) {
        return [{ id: 1, name: '系统', value: '无信号', severity: 'info' }];
      }
      
      // 如果有当前报警数据，直接使用
      if (this.currentAlerts && this.currentAlerts.length > 0) {
        return this.currentAlerts;
      }
      
      // 如果都没有，返回空数组（表示没有报警）
      return [];
    },
    
    shouldShowNoAlerts() {
      // 如果设备未连接，显示无信号状态，不需要特殊处理
      if (!this.currentConnectionStatus.isConnected) {
        return false; // 设备未连接时，显示无信号而不是暂无报警信息
      }
      
      // 如果convertedAlerts为空数组，表示没有报警信息
      const effectiveAlerts = this.convertedAlerts;
      return effectiveAlerts.length === 0;
    }
  },
  mounted() {
    // 订阅统一数据管理器的数据更新
    this.unsubscribeStatus = deviceDataManager.subscribeToStatus((status, connectionStatus) => {
      console.log('StatusAlertSection - 收到状态更新:', status, connectionStatus);
      this.currentDeviceStatus = status;
      this.currentConnectionStatus = connectionStatus;
    });
    
    this.unsubscribeAlerts = deviceDataManager.subscribeToAlerts((alerts) => {
      console.log('StatusAlertSection - 收到报警更新:', alerts);
      this.currentAlerts = alerts;
    });
    
    this.unsubscribeConnection = deviceDataManager.subscribeToConnectionStatus((connectionStatus) => {
      console.log('StatusAlertSection - 收到连接状态更新:', connectionStatus);
      this.currentConnectionStatus = connectionStatus;
    });
  },
  beforeUnmount() {
    // 取消订阅以防止内存泄漏
    if (this.unsubscribeStatus) {
      this.unsubscribeStatus();
    }
    if (this.unsubscribeAlerts) {
      this.unsubscribeAlerts();
    }
    if (this.unsubscribeConnection) {
      this.unsubscribeConnection();
    }
  },
  methods: {
    // 根据字段类型和值确定显示文本
    getStatusValue(field, value, defaultValue) {
      // 首先检查是否有完整的设备状态数据可用
      const fullDeviceStatus = this.currentDeviceStatus || {};
          
      // 增强的空值检查 - 处理可能的双重包装
      let actualValue = value;
          
      // 如果value是对象且包含data字段，尝试从data中获取
      if (typeof value === 'object' && value !== null && value.data) {
        actualValue = value.data[field] || value[field];
      }
          
      // 如果actualValue仍然是undefined或null，尝试从fullDeviceStatus中获取
      if (actualValue === undefined || actualValue === null) {
        actualValue = fullDeviceStatus[field] || 
                     fullDeviceStatus.content?.[field] || 
                     fullDeviceStatus.data?.[field];
      }
          
      // 如果还是没有值，使用默认值
      if (actualValue === undefined || actualValue === null) {
        // 特殊处理：检查完整的currentDeviceStatus中是否有Sys_error_status字段
        if (field === 'strDanger' && fullDeviceStatus.Sys_error_status === 1) {
          return '异常';
        }
        // 如果是转速字段且有数值，确保显示正确
        if ((field === 'vehicle_vel_left' || field === 'vehicle_vel_right') && 
            fullDeviceStatus[field] !== undefined && fullDeviceStatus[field] !== null) {
          const speedValue = Number(fullDeviceStatus[field]);
          return !isNaN(speedValue) ? `${speedValue} rpm` : defaultValue;
        }
        return defaultValue;
      }
          
      // 根据字段类型格式化值
      switch (field) {
        case 'vehicle_left_running':
        case 'vehicle_right_running':
          return value === 1 ? '运行' : '停止';
        case 'lv_speed_left':
        case 'lv_speed_right':
          // 确保数值不为null或undefined
          const speedValue = Number(value);
          return !isNaN(speedValue) && speedValue !== null ? `${speedValue} rpm` : defaultValue;
        case 'alarm_info1':
        case 'alarm_info2':
          return value !== 0 ? '异常' : '正常';
        case 'Sys_error_status':
          // 【系统状态】0=正常，1=异常
        if (value === 0 || value === '0' || value === false) {
            return '正常';
          } else if (value === 1 || value === '1' || value === true) {
            return '异常';
          }
          return value !== 0 ? '异常' : '正常';
        case 'plc_driving_err':
          return value !== 0 ? '异常' : '正常';
        case 'ctrl_permission':
          if (value === 'RMT') return '远遥';
          if (value === 'PAD') return 'PAD';
          if (value === 'PLC') return '控制盒子';
          if (value === 'NONE') return '暂无';
          return value || '暂无';
        case 'strDanger':
          // 如果strDanger为null但Sys_error_status为1，返回"异常"
          if (value === null && fullDeviceStatus.Sys_error_status === 1) {
            return '异常';
          }
          // 如果strDanger为正常但Sys_error_status为1，说明有系统错误
          if (value === '正常' && fullDeviceStatus.Sys_error_status === 1) {
            return '异常';
          }
          return value || defaultValue;
        case 'strLeftTurn':
        case 'strRightTurn':
          return value || defaultValue;
        case 'dispstatus':
          // 处理显示状态字段
          if (value === 'idle') return '待命';
          if (value === 'working') return '作业中';
          if (value === 'maintenance') return '维修中';
          return value || defaultValue;
        case 'AutoRunning':
          // 处理自动运行状态
          return value === 1 ? '自动运行' : '手动控制';
        case 'gps_valid':
          // 处理GPS有效性
          return value === 1 ? '有效' : '无效';
        default:
          return value !== undefined && value !== null ? value.toString() : defaultValue;
      }
    },
    
    getAlertColor(severity) {
      switch(severity) {
        case 'error': return '#ff4757';  // 错误级别 - 红色
        case 'warning': return '#ffa502'; // 警告级别 - 橙色
        case 'info': return '#00d4ff';    // 信息级别 - 蓝色
        case 'no-signal': return '#808080'; // 无信号状态 - 灰色
        default: return '#00d4ff';
      }
    }
  }
}
</script>

<style scoped>
.content-title {
  font-size: 26px;
  font-weight: 600;
  color: #00d4ff;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid #2a3655;
}

.content-card {
  background-color: #151b2d;
  border-radius: 12px;
  border: 1px solid #2a3655;
  padding: 25px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  overflow: hidden;
  position: relative;
  height: 940px; /* 固定总高度，确保尺寸固定 */
  display: flex;
  flex-direction: column;
}

.left1 {
  grid-column: 2;
  grid-row: 2;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

/* 设备运行状态网格 - 固定尺寸 */
.status-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(3, 120px); /* 固定每行高度为120px */
  gap: 15px;
  margin-bottom: 25px;
  height: 400px; /* 固定高度 */
  flex: none; /* 不伸缩 */
}

/* 状态指标标签样式 */
.status-item {
  background-color: #151b2d;
  border-radius: 10px;
  padding: 15px;
  border-left: 4px solid #00d4ff;
  transition: all 0.3s ease;
  display: flex;
  flex-direction: column;
  justify-content: center;
  height: 100%; /* 占满容器高度 */
}

/* 状态指标悬停效果 */
.status-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 212, 255, 0.2);
}

/* 状态指标名称样式 - 字体进一步调大 */
.status-name {
  font-size: 18px;
  color: #a0aec0;
  margin-bottom: 2px;
}

/* 状态指标值样式 - 字体进一步调大 */
.status-value {
  font-size: 20px;
  font-weight: 500;
  color: #e0e0e0;
}

/* 报警信息部分包装器 */
.alert-section-wrapper {
  width: 100%;
  display: flex;
  flex-direction: column;
  flex: 1; /* 剩余空间 */
}

/* 报警信息网格 - 固定尺寸 */
.alert-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  grid-template-rows: repeat(3, 100px); /* 固定每行高度为100px */
  gap: 15px;
  height: 350px; /* 固定高度 */
  flex: none; /* 不伸缩 */
  overflow-y: auto;
  opacity: 1;
  visibility: visible;
}

/* 报警信息标签样式 */
.alert-item {
  background-color: #2a1a2c;
  border-radius: 10px;
  padding: 12px;
  border-left: 4px solid #ff4757;
  transition: all 0.3s ease;
  display: flex;
  flex-direction: column;
  justify-content: center;
  word-wrap: break-word;
  overflow: hidden;
  height: 100%; /* 占满容器高度 */
}

/* 报警信息悬停效果 */
.alert-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(255, 71, 87, 0.2);
}

/* 暂无报警信息样式 - 保留红色背景 */
.no-alerts {
  display: flex;
  align-items: center;
  justify-content: center;
  color: #e0e0e0;
  font-size: 18px;
  text-align: center;
  background-color: #2a1a2c; /* 保留红色背景 */
  border-left: 4px solid #ff4757; /* 危险颜色左边框 */
  padding: 12px;
  border-radius: 10px;
  width: 100%;
  box-sizing: border-box;
  height: 250px; /* 与报警网格相同高度 */
  flex: none; /* 不伸缩 */
}

/* 滚动条样式 */
.alert-grid::-webkit-scrollbar {
  width: 6px;
}

.alert-grid::-webkit-scrollbar-track {
  background: #151b2d;
  border-radius: 10px;
}

.alert-grid::-webkit-scrollbar-thumb {
  background: #ff4757;
  border-radius: 10px;
}

/* 火狐浏览器滚动条样式 */
.alert-grid {
  scrollbar-width: thin;
  scrollbar-color: #ff4757 #151b2d;
}
</style>