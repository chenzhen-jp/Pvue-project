<template>
  <section class="center2">
    <!-- 安全状态指示器 -->
    <div class="security-status">
      <div class="security-indicator" :class="{ 'active': isControlActive && controlMode === 'manual' }">
        <span class="indicator-dot"></span>
        <span class="indicator-text">
          {{ isControlActive && controlMode === 'manual' ? '安全控制已就绪' : '请获取控制权并切换到手动模式' }}
        </span>
      </div>
    </div>
    
    <!-- 操作提示信息 -->
    <div class="operation-hint" id="operationHint">{{ operationHint }}</div>
    
    <!-- 操作区内容容器 -->
    <div class="operation-content">
      <!-- 行驶方式+控制方式按钮 -->
      <div class="control-group">
        <!-- 行驶方式 -->
        <div class="mode-switch">
          <div 
            class="mode-btn" 
            :class="{ active: drivingMode === 'normal' }"
            @click="$emit('switch-driving-mode', 'normal')"
          >
            正常行驶
          </div>
          <div 
            class="mode-btn" 
            :class="{ active: drivingMode === 'lateral' }"
            @click="$emit('switch-driving-mode', 'lateral')"
          >
            横向行驶
          </div>
        </div>
        
        <!-- 控制方式 -->
        <div class="mode-switch">
          <div 
            class="mode-btn" 
            :class="{ active: controlMode === 'auto' }"
            @click="$emit('switch-control-mode', 'auto')"
          >
            自动作业
          </div>
          <div 
            class="mode-btn" 
            :class="{ active: controlMode === 'manual' }"
            @click="$emit('switch-control-mode', 'manual')"
          >
            手动操控
          </div>
        </div>
      </div>
      
      <!-- 续航里程+行驶速度仪表盘 -->
      <div class="gauge-container">
        <div class="gauge">
          <div class="gauge-value-row">
            <span class="gauge-value">{{ batteryRange }}</span>
            <span class="gauge-unit">km</span>
          </div>
          <div class="gauge-name">续航里程</div>
        </div>
        
        <div class="gauge">
          <div class="gauge-value-row">
            <span class="gauge-value">{{ speed }}</span>
            <span class="gauge-unit">km/h</span>
          </div>
          <div class="gauge-name">行驶速度</div>
        </div>
      </div>
      
      <!-- 八方向控制按钮 -->
      <div class="directional-pad">
        <!-- 方向按钮布局：十字形 -->
        <div class="direction-row top-row">
          <button 
            class="direction-btn diagonal-btn" 
            :class="{ active: isActiveDirection(-1, -1) }"
            @mousedown="setDirection(-1, -1)"
            @mouseup="resetDirection"
            @mouseleave="resetDirection"
            @touchstart="setDirection(-1, -1)"
            @touchend="resetDirection"
          >
            <div class="btn-icon">↖</div>
            <div class="btn-label">左前</div>
          </button>
          <button 
            class="direction-btn vertical-btn" 
            :class="{ active: isActiveDirection(0, 1) }"
            @mousedown="setDirection(0, 1)"
            @mouseup="resetDirection"
            @mouseleave="resetDirection"
            @touchstart="setDirection(0, 1)"
            @touchend="resetDirection"
          >
            <div class="btn-icon">↑</div>
            <div class="btn-label">前</div>
          </button>
          <button 
            class="direction-btn diagonal-btn" 
            :class="{ active: isActiveDirection(1, -1) }"
            @mousedown="setDirection(1, -1)"
            @mouseup="resetDirection"
            @mouseleave="resetDirection"
            @touchstart="setDirection(1, -1)"
            @touchend="resetDirection"
          >
            <div class="btn-icon">↗</div>
            <div class="btn-label">右前</div>
          </button>
        </div>
        <div class="direction-row middle-row">
          <button 
            class="direction-btn horizontal-btn" 
            :class="{ active: isActiveDirection(-1, 0) }"
            @mousedown="setDirection(-1, 0)"
            @mouseup="resetDirection"
            @mouseleave="resetDirection"
            @touchstart="setDirection(-1, 0)"
            @touchend="resetDirection"
          >
            <div class="btn-icon">←</div>
            <div class="btn-label">左</div>
          </button>
          <button 
            class="direction-btn center-btn" 
            @mousedown="resetDirection"
            @mouseup="resetDirection"
            @mouseleave="resetDirection"
            @touchstart="resetDirection"
            @touchend="resetDirection"
          >
            <div class="btn-icon">·</div>
            <div class="btn-label">停</div>
          </button>
          <button 
            class="direction-btn horizontal-btn" 
            :class="{ active: isActiveDirection(1, 0) }"
            @mousedown="setDirection(1, 0)"
            @mouseup="resetDirection"
            @mouseleave="resetDirection"
            @touchstart="setDirection(1, 0)"
            @touchend="resetDirection"
          >
            <div class="btn-icon">→</div>
            <div class="btn-label">右</div>
          </button>
        </div>
        <div class="direction-row bottom-row">
          <button 
            class="direction-btn diagonal-btn" 
            :class="{ active: isActiveDirection(-1, 1) }"
            @mousedown="setDirection(-1, 1)"
            @mouseup="resetDirection"
            @mouseleave="resetDirection"
            @touchstart="setDirection(-1, 1)"
            @touchend="resetDirection"
          >
            <div class="btn-icon">↙</div>
            <div class="btn-label">左后</div>
          </button>
          <button 
            class="direction-btn vertical-btn" 
            :class="{ active: isActiveDirection(0, -1) }"
            @mousedown="setDirection(0, -1)"
            @mouseup="resetDirection"
            @mouseleave="() => resetDirection(false)"
            @touchstart="setDirection(0, -1)"
            @touchend="resetDirection"
          >
            <div class="btn-icon">↓</div>
            <div class="btn-label">后</div>
          </button>
          <button 
            class="direction-btn diagonal-btn" 
            :class="{ active: isActiveDirection(1, 1) }"
            @mousedown="setDirection(1, 1)"
            @mouseup="resetDirection"
            @mouseleave="() => resetDirection(false)"
            @touchstart="setDirection(1, 1)"
            @touchend="resetDirection"
          >
            <div class="btn-icon">↘</div>
            <div class="btn-label">右后</div>
          </button>
        </div>
      </div>
      
      <!-- 作业流程图 - 位置保持不变 -->
      <div class="workflow">
        <div class="workflow-step">
          <div class="step-info" :class="{ current: workflowStep === 0 }">驶入作业区</div>
          <div class="step-hint" :class="{ current: workflowStep === 0 }">上一步</div>
        </div>
        <div class="workflow-step">
          <div class="step-info current">物料装载</div>
          <div class="step-hint current">当前</div>
        </div>
        <div class="workflow-step">
          <div class="step-info" :class="{ current: workflowStep === 2 }">运输至目标</div>
          <div class="step-hint" :class="{ current: workflowStep === 2 }">下一步</div>
        </div>
      </div>
      
      <!-- 急停按钮/释放急停+控制权按钮 -->
      <div class="emergency-container">
        <div class="emergency-row">
          <div 
            class="emergency-stop" 
            @click="$emit('trigger-emergency-stop')"
            :style="{ opacity: emergencyStopOpacity }"
            :class="{ disabled: !isControlActive }"
            :disabled="!isControlActive"
          >
            急停
          </div>
          <div 
            class="release-emergency" 
            @click="$emit('release-emergency-stop')"
            :class="{ active: isEmergencyStopped, disabled: !isControlActive }"
            :style="{ opacity: releaseEmergencyOpacity }"
            :disabled="!isControlActive"
          >
            释放急停
          </div>
        </div>
        <div 
          class="control-btn" 
          :class="{ active: isControlActive }"
          @click="$emit('toggle-control')"
        >
          {{ isControlActive ? '控制权（点击释放）' : '控制权（点击获取）' }}
        </div>
        

      </div>
    </div>
  </section>
</template>

<script>
export default {
  name: 'ControlSection',
  props: {
    operationHint: {
      type: String,
      required: true
    },
    drivingMode: {
      type: String,
      required: true
    },
    controlMode: {
      type: String,
      required: true
    },
    batteryRange: {
      type: Number,
      required: true
    },
    speed: {
      type: Number,
      required: true
    },
    steeringPosition: {
      type: Object,
      required: true
    },
    workflowStep: {
      type: Number,
      required: true
    },
    hasControl: {
      type: Boolean,
      required: true
    },
    isEmergencyStopped: {
      type: Boolean,
      required: true
    },
    emergencyStopOpacity: {
      type: Number,
      required: true
    },
    releaseEmergencyOpacity: {
      type: Number,
      required: true
    },
    isTogglingControl: {
      type: Boolean,
      default: false
    },
    currentDeviceStatus: {
      type: Object,
      default: () => ({})
    }
  },
  emits: [
    'switch-driving-mode', 
    'switch-control-mode',
    'trigger-emergency-stop',
    'release-emergency-stop',
    'toggle-control',
    'steering-move'
  ],
  data() {
    return {
      currentActiveDirection: { x: 0, y: 0 }, // 跟踪当前激活的方向
      activeKeys: {}, // 跟踪当前按下的键
      lastSendTime: 0, // 上次发送事件的时间
      throttleDelay: 30, // 减少节流延迟至30ms，确保与50ms定时器配合良好
      isMouseDown: false, // 跟踪鼠标是否按下
      mouseHoldInterval: null // 长按定时器
    }
  },
  computed: {
    // 计算控制权是否真正激活（基于设备状态中的控制模式字段）
    isControlActive() {
      console.log('🔍 isControlActive 计算属性执行');
      console.log('🔍 currentDeviceStatus:', this.currentDeviceStatus);
      console.log('🔍 currentDeviceStatus 类型:', typeof this.currentDeviceStatus);
      console.log('🔍 hasControl:', this.hasControl);
      
      // 首先检查设备是否已连接
      const isDeviceConnected = this.currentDeviceStatus && 
                               Object.keys(this.currentDeviceStatus).length > 0 &&
                               this.currentDeviceStatus.dispstatus !== undefined;
      
      if (!isDeviceConnected) {
        console.log('❌ 设备未连接，控制权无效');
        return false;
      }
      
      // 检查设备状态中是否有控制模式信息
      if (this.currentDeviceStatus && typeof this.currentDeviceStatus === 'object') {
        // 支持更多字段名称和值的匹配
        const controlFields = [
          'control_mode',
          'ctrl_permission', 
          'controlMode',
          'mode',
          'ctrlMode',
          'control_permission'
        ];
        
        // 特殊处理：优先检查 ctrl_permission 字段
        const ctrlPermission = this.currentDeviceStatus.ctrl_permission;
        if (ctrlPermission !== undefined && ctrlPermission !== null) {
          const ctrlPermStr = String(ctrlPermission).toLowerCase().trim();
          // 只有 RMT/REMOTE/JOYSTICK 才表示有效的远摇控制权限
          const activePermissionValues = ['rmt', 'remote', 'joystick', '手动', '手動'];
          // PAD/PLC/LOCAL 都表示无远摇控制权限
          const inactivePermissionValues = ['pad', 'plc', 'local', 'none', '无', '無'];
                
          if (activePermissionValues.includes(ctrlPermStr)) {
            console.log('✅ ctrl_permission 检测到有效远摇控制权限:', ctrlPermStr);
            return true;
          }
                
          if (inactivePermissionValues.includes(ctrlPermStr)) {
            console.log('❌ ctrl_permission 检测到无远摇控制权限:', ctrlPermStr);
            return false;
          }
        }
              
        let controlModeValue = undefined;
        let foundField = '';
              
        // 查找第一个存在的控制字段（排除 ctrl_permission，因为已经检查过）
        const otherControlFields = ['control_mode', 'controlMode', 'mode'];
        for (const field of otherControlFields) {
          if (this.currentDeviceStatus[field] !== undefined && 
              this.currentDeviceStatus[field] !== null) {
            controlModeValue = this.currentDeviceStatus[field];
            foundField = field;
            break;
          }
        }
        
        console.log('🔍 控制权限字段检查:', {
          foundField: foundField,
          controlModeValue: controlModeValue,
          allFields: {
            control_mode: this.currentDeviceStatus.control_mode,
            ctrl_permission: this.currentDeviceStatus.ctrl_permission,
            controlMode: this.currentDeviceStatus.controlMode,
            mode: this.currentDeviceStatus.mode
          }
        });
        
        // 如果找到了控制字段
        if (controlModeValue !== undefined) {
          const controlValueStr = String(controlModeValue).toLowerCase().trim();
          
          console.log('🔧 控制权限值处理:', {
            originalValue: controlModeValue,
            processedValue: controlValueStr,
            hasControl: this.hasControl
          });
          
          // 支持多种表示"有远摇控制权限"的值 - 优先支持远摇模式
          const activeValues = ['rmt', 'remote', 'joystick', 'manual', 'enabled', 'true', '1', '手動', '手动'];
          // PAD/PLC/LOCAL 都表示无远摇控制权限
          const inactiveValues = ['pad', 'plc', 'local', 'none', 'disabled', 'false', '0', '', '無', '无'];
          
          // 检查是否是有控制权限的状态
          if (activeValues.includes(controlValueStr)) {
            console.log('✅ 检测到有效控制权限:', controlValueStr);
            return true;
          }
          
          // 检查是否是无控制权限的状态
          if (inactiveValues.includes(controlValueStr)) {
            console.log('❌ 检测到无控制权限:', controlValueStr);
            return false;
          }
          
          // 如果是数字类型，非零表示有控制权限
          if (typeof controlModeValue === 'number' && controlModeValue !== 0) {
            console.log('✅ 检测到数字形式的有效控制权限:', controlModeValue);
            return true;
          }
          
          // 如果是布尔类型
          if (typeof controlModeValue === 'boolean') {
            console.log('🔧 检测到布尔形式的控制权限:', controlModeValue);
            return controlModeValue;
          }
          
          console.log('⚠️ 未知的控制权限值，使用默认判断:', controlValueStr);
        } else {
          console.log('⚠️ 未找到任何控制权限字段');
          
          // 特殊处理：如果连接状态良好但没有控制字段，可以根据设备状态判断
          if (this.currentDeviceStatus && Object.keys(this.currentDeviceStatus).length > 5) {
            console.log('💡 检测到设备状态数据丰富但无控制字段');
            // 根据设备的实际运行状态来判断是否应该有控制权限
            const isDeviceRunning = this.currentDeviceStatus.vehicle_left_running === 1 || 
                                  this.currentDeviceStatus.vehicle_right_running === 1;
            
            if (isDeviceRunning) {
              console.log('💡 设备正在运行，假设具有基本控制权限');
              return true;
            } else {
              console.log('💡 设备未运行，无控制权限');
              return false;
            }
          }
        }
      }
      
      // 如果没有找到控制模式信息，或者数据为空，回退到hasControl状态
      const fallbackResult = this.hasControl && isDeviceConnected;
      console.log('🔧 使用回退控制权状态:', fallbackResult);
      
      return fallbackResult;
    }
  },
  watch: {
    currentDeviceStatus: {
      handler(newVal, oldVal) {
        console.log('👀 currentDeviceStatus 变化:', {
          oldValue: oldVal,
          newValue: newVal,
          control_mode: newVal?.control_mode
        });
      },
      deep: true
    }
  },
  mounted() {
    // 添加键盘事件监听器
    window.addEventListener('keydown', this.handleKeyDown);
    window.addEventListener('keyup', this.handleKeyUp);
    
    // 添加调试日志，监控键盘事件
    console.log('ControlSection mounted - 键盘事件监听器已添加');
  },
  beforeUnmount() {
    // 移除键盘事件监听器
    window.removeEventListener('keydown', this.handleKeyDown);
    window.removeEventListener('keyup', this.handleKeyUp);
    
    // 彻底清理定时器和状态
    this.stopMouseHoldSending();
    this.resetDirection();
    
    // 清理所有活跃的键盘会话
    // 注意：这里可能需要传递会话ID，但在组件销毁时清理所有会话是合理的
    
    // 添加调试日志
    console.log('ControlSection beforeUnmount - 键盘事件监听器已移除，状态已清理');
  },
  methods: {
    // 设置指定方向
    setDirection(x, y) {
      // 严格的安全检查：必须同时拥有控制权和处于手动模式
      if (!this.isControlActive) {
        this.showControlWarning('请先获取控制权');
        return;
      }
      
      if (this.controlMode !== 'manual') {
        this.showControlWarning('请切换到手动操控模式');
        return;
      }
      
      // 先停止之前的定时器，避免累积
      this.stopMouseHoldSending();
      
      this.currentActiveDirection = { x, y };
      this.sendSteeringEvent(x, y);
      
      // 设置鼠标按下状态
      this.isMouseDown = true;
      
      // 启动新的长按定时器
      this.startMouseHoldSending(x, y);
    },
    
    // 开始长按发送
    startMouseHoldSending(x, y) {
      // 立即发送第一次指令
      this.sendSteeringEvent(x, y);
      
      // 每50ms发送一次指令，提高响应连续性
      this.mouseHoldInterval = setInterval(() => {
        if (this.isMouseDown) {
          this.sendSteeringEvent(x, y);
        } else {
          // 如果鼠标已释放，立即停止
          this.stopMouseHoldSending();
        }
      }, 50); // 缩短到50ms提高连续性
    },
    
    // 停止长按发送
    stopMouseHoldSending() {
      console.log('🛑 停止长按发送');
      if (this.mouseHoldInterval) {
        clearInterval(this.mouseHoldInterval);
        this.mouseHoldInterval = null;
        console.log('✅ 定时器已清除');
      }
      // 确保鼠标状态也被重置
      this.isMouseDown = false;
      console.log('✅ 鼠标状态已重置');
    },
    
    // 重置方向（回到中心）
    resetDirection(sendStopCommand = true) {
      // 立即停止定时器
      this.stopMouseHoldSending();
      
      // 重置鼠标状态
      this.isMouseDown = false;
      
      // 重置方向
      this.currentActiveDirection = { x: 0, y: 0 };
      
      // 只有在需要时才发送停止指令
      if (sendStopCommand) {
        // 发送归中事件，但不发送 API 调用，由父组件决定是调用 stop 还是 move(0)
        this.$emit('steering-move', {
          x: 50,
          y: 50,
          normalizedX: 0,
          normalizedY: 0,
          rawX: 50,
          rawY: 50,
          isStopCommand: true  // 标记这是停止命令
        });
      }
    },
    
    // 检查指定方向是否激活
    isActiveDirection(x, y) {
      return this.currentActiveDirection.x === x && this.currentActiveDirection.y === y;
    },
    
    // 发送方向盘事件
    sendSteeringEvent(x, y) {
      const now = Date.now();
      console.log(`📡 发送方向盘事件：x=${x}, y=${y}, 时间间隔=${now - this.lastSendTime}ms`);
          
      // 应用节流机制
      if (now - this.lastSendTime < this.throttleDelay) {
        console.log(`⏳ 节流中，跳过发送`);
        return; // 如果未超过节流时间，则返回
      }
          
      // 将 -1,0,1 坐标转换为百分比坐标 (0-100)
      // 注意：Y 轴需要反转，因为 UI 上的"上"（y=-1）对应车辆前进，应该发送较大的 Y 值
      const percentX = Math.round(((x + 1) / 2) * 100);
      const percentY = Math.round(((-y + 1) / 2) * 100); // 反转 Y 轴
          
      // 发送事件给父组件
      this.$emit('steering-move', {
        x: percentX,
        y: percentY,
        normalizedX: x,
        normalizedY: y,
        rawX: percentX,
        rawY: percentY
      });
          
      // 更新最后发送的时间
      this.lastSendTime = now;
    },
    
    // 处理键盘按下事件
    handleKeyDown(event) {
      // 紧急修复：详细记录键盘事件信息
      console.log('🚨 键盘按下事件触发:', {
        keyCode: event.code,
        key: event.key,
        hasControl: this.hasControl,
        isControlActive: this.isControlActive,
        controlMode: this.controlMode,
        timestamp: new Date().toISOString(),
        activeKeysCount: Object.keys(this.activeKeys).length,
        userAgent: navigator.userAgent
      });
      
      // 添加更详细的控制权状态诊断
      console.log('🔍 控制权状态诊断:', {
        hasControl_prop: this.hasControl,
        isControlActive_computed: this.isControlActive,
        currentDeviceStatus: this.currentDeviceStatus,
        control_mode: this.currentDeviceStatus?.control_mode,
        ctrl_permission: this.currentDeviceStatus?.ctrl_permission
      });
      
      // 第一层安全检查：使用统一的控制权判断逻辑
      if (!this.isControlActive) {
        console.warn('❌ 拒绝键盘操作：未获取控制权');
        // 显示提示信息
        this.showControlWarning('请先获取控制权才能进行键盘操作');
        return;
      }
      
      // 第二层安全检查：必须处于手动控制模式
      if (this.controlMode !== 'manual') {
        console.warn('❌ 拒绝键盘操作：未处于手动控制模式');
        this.showControlWarning('请切换到手动操控模式');
        return;
      }
      
      // 第三层安全检查：只允许特定的控制键
      const allowedKeys = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'KeyW', 'KeyS', 'KeyA', 'KeyD'];
      if (!allowedKeys.includes(event.code)) {
        // 允许其他功能键正常工作
        return;
      }
      
      // 防止重复触发同一按键
      if (this.activeKeys[event.code]) {
        console.log('重复按键，忽略:', event.code);
        return;
      }
      
      // 记录按键激活
      this.activeKeys[event.code] = true;
      
      // 记录手动操作开始
      console.log('✅ 授权键盘操作开始:', event.code);
      
      // 根据按键设置方向
      this.updateDirectionByKeyboard();
      
      // 阻止默认行为（如方向键滚动页面）
      event.preventDefault();
      event.stopPropagation();
    },
    
    // 处理键盘释放事件
    handleKeyUp(event) {
      // 添加调试日志
      console.log('键盘释放事件:', event.code);
      
      this.activeKeys[event.code] = false;
      
      // 检查是否还有其他按键被按下
      const hasActiveKeys = Object.values(this.activeKeys).some(active => active);
      
      // 如果没有其他按键被按下，则归中
      if (!hasActiveKeys) {
        // 更新UI状态
        this.currentActiveDirection = { x: 0, y: 0 };
        console.log('🎮 键盘控制UI同步: 归零方向状态');
        this.resetDirection();
      }
      
      // 阻止默认行为
      if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'KeyW', 'KeyS', 'KeyA', 'KeyD'].includes(event.code)) {
        event.preventDefault();
      }
    },
    
    // 根据键盘按键更新方向
    updateDirectionByKeyboard() {
      let targetX = 0; // 默认中心X
      let targetY = 0; // 默认中心Y
      
      // WASD键控制
      if (this.activeKeys['KeyW']) {
        targetY = -1; // 向上
      }
      if (this.activeKeys['KeyS']) {
        targetY = 1; // 向下
      }
      if (this.activeKeys['KeyA']) {
        targetX = -1; // 向左
      }
      if (this.activeKeys['KeyD']) {
        targetX = 1; // 向右
      }
      
      // 方向键控制
      if (this.activeKeys['ArrowUp']) {
        targetY = -1; // 向上
      }
      if (this.activeKeys['ArrowDown']) {
        targetY = 1; // 向下
      }
      if (this.activeKeys['ArrowLeft']) {
        targetX = -1; // 向左
      }
      if (this.activeKeys['ArrowRight']) {
        targetX = 1; // 向右
      }
      
      // 处理对角方向
      if ((this.activeKeys['KeyW'] || this.activeKeys['ArrowUp']) && (this.activeKeys['KeyA'] || this.activeKeys['ArrowLeft'])) {
        targetX = -1; // 左上
        targetY = -1;
      } else if ((this.activeKeys['KeyW'] || this.activeKeys['ArrowUp']) && (this.activeKeys['KeyD'] || this.activeKeys['ArrowRight'])) {
        targetX = 1; // 右上
        targetY = -1;
      } else if ((this.activeKeys['KeyS'] || this.activeKeys['ArrowDown']) && (this.activeKeys['KeyA'] || this.activeKeys['ArrowLeft'])) {
        targetX = -1; // 左下
        targetY = 1;
      } else if ((this.activeKeys['KeyS'] || this.activeKeys['ArrowDown']) && (this.activeKeys['KeyD'] || this.activeKeys['ArrowRight'])) {
        targetX = 1; // 右下
        targetY = 1;
      }
      
      // 发送控制指令
      if (targetX !== 0 || targetY !== 0) {
        // 更新UI状态以同步键盘操作
        this.currentActiveDirection = { x: targetX, y: targetY };
        this.setDirection(targetX, targetY);
      }
    },
    switchDrivingMode(mode) {
      this.$emit('switch-driving-mode', mode);
    },
    switchControlMode(mode) {
      this.$emit('switch-control-mode', mode);
    },
    toggleControl() {
      this.$emit('toggle-control');
    },
    triggerEmergencyStop() {
      // 安全检查：必须拥有控制权才能触发急停
      if (!this.isControlActive) {
        this.showControlWarning('请先获取控制权才能触发急停');
        return;
      }
      
      this.$emit('trigger-emergency-stop');
    },
    releaseEmergencyStop() {
      // 安全检查：必须拥有控制权才能释放急停
      if (!this.isControlActive) {
        this.showControlWarning('请先获取控制权才能释放急停');
        return;
      }
      
      this.$emit('release-emergency-stop');
    },
    
    // 显示控制权警告信息
    showControlWarning(message) {
      console.warn('⚠️ 控制权警告:', message);
      // 这里可以调用全局的通知服务或者更新操作提示
      this.$emit('show-warning', message);
      // 同时更新操作提示文本
      const operationHintElement = document.getElementById('operationHint');
      if (operationHintElement) {
        operationHintElement.textContent = message;
        // 3秒后恢复默认提示
        setTimeout(() => {
          operationHintElement.textContent = this.operationHint;
        }, 3000);
      }
    },
  }
}
</script>


<style scoped>
/* 中2区域样式 - 只保留最外侧框线，内容居中 */
.center2 {
  grid-column: 3;
  grid-row: 3;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px 25px;
  position: relative;
  border: 2px solid var(--border-color);
  border-radius: 12px;
  background-color: var(--card-bg);
}

/* 操作区内容容器 - 水平居中、纵向居中 */
.operation-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  height: 100%;
}

/* 安全状态指示器 */
.security-status {
  position: absolute;
  top: 10px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 2;
}

.security-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 20px;
  background-color: rgba(255, 71, 87, 0.2);
  border: 1px solid rgba(255, 71, 87, 0.3);
  transition: all 0.3s ease;
}

.security-indicator.active {
  background-color: rgba(46, 213, 115, 0.2);
  border-color: rgba(46, 213, 115, 0.3);
}

.indicator-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background-color: #ff4757;
  transition: all 0.3s ease;
}

.security-indicator.active .indicator-dot {
  background-color: #2ed573;
  box-shadow: 0 0 8px #2ed573;
}

.indicator-text {
  font-size: 14px;
  font-weight: 500;
  color: #ff4757;
  transition: all 0.3s ease;
}

.security-indicator.active .indicator-text {
  color: #2ed573;
}

/* 操作提示信息区域 */
.operation-hint {
  position: absolute;
  bottom: 10px;
  left: 50%;
  transform: translateX(-50%);
  width: 90%;
  text-align: center;
  font-size: 20px;
  color: var(--secondary-color);
  background-color: rgba(0, 0, 0, 0.3);
  padding: 8px 15px;
  border-radius: 8px;
  border: 1px solid rgba(0, 212, 255, 0.1);
  z-index: 1;
}

/* 控制按钮组样式 - 修改：向上移动40px */
.control-group {
  display: flex;
  flex-direction: column;
  gap: 40px;
  width: 400px;
  height: 200px;
  justify-content: center;
  margin-left: 20px;
  margin-top: -40px; /* 向上移动40px */
}

/* 模式切换按钮样式 - 字体增加2号 */
.mode-switch {
  display: flex;
  background-color: #1a2238;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--border-color);
  width: 400px;
  height: 80px;
}

/* 单个模式按钮样式 - 字体增加2号 */
.mode-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 28px; /* 增加2号 */
  transition: all 0.3s ease;
  color: var(--text-secondary);
}

/* 模式按钮选中状态 */
.mode-btn.active {
  background-color: var(--primary-color);
  color: var(--dark-bg);
  font-weight: 600;
}

/* 仪表盘容器样式 - 修改：向上移动40px */
.gauge-container {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  width: 180px;
  height: 280px;
  gap: 20px;
  margin-left: 40px;
  margin-top: -40px; /* 向上移动40px */
}

/* 单个仪表盘样式 - 去掉框线 */
.gauge {
  width: 150px;
  height: 120px;
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

/* 仪表盘数值显示 - 突出显示 */
.gauge-value {
  font-size: 42px;
  font-weight: 700;
  color: var(--primary-color);
  line-height: 1;
}

/* 仪表盘单位 - 弱化显示 */
.gauge-unit {
  font-size: 20px;
  color: var(--text-secondary);
  margin-left: 5px;
}

/* 仪表盘名称 - 弱化显示 */
.gauge-name {
  font-size: 18px;
  color: var(--text-secondary);
  margin-top: 8px;
  text-align: center;
}

/* 仪表盘数值行 */
.gauge-value-row {
  display: flex;
  align-items: baseline;
  justify-content: center;
}

/* 八方向控制按钮区域样式 - 替代原来的方向盘 */
.directional-pad {
  width: 450px;
  height: 280px;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: -40px; /* 向上移动40px */
  flex-direction: column;
  gap: 5px;
}

/* 方向按钮行样式 */
.direction-row {
  display: flex;
  gap: 5px;
  width: 100%;
  justify-content: center;
}

/* 方向按钮基础样式 */
.direction-btn {
  width: 80px;
  height: 80px;
  border-radius: 10px;
  border: 2px solid var(--border-color);
  background-color: #1a2238;
  color: var(--text-secondary);
  font-size: 20px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  user-select: none;
  padding: 5px;
}

/* 方向按钮内部图标样式 */
.btn-icon {
  font-size: 24px;
  line-height: 1;
  margin-bottom: 2px;
}

/* 方向按钮标签样式 */
.btn-label {
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1;
}

/* 方向按钮悬停效果 */
.direction-btn:hover {
  background-color: #2a3655;
  transform: scale(1.05);
}

/* 方向按钮激活状态 */
.direction-btn.active {
  background-color: var(--primary-color);
  color: var(--dark-bg);
  box-shadow: 0 0 20px var(--primary-color);
  transform: scale(1.05);
}

/* 方向按钮激活状态标签 */
.direction-btn.active .btn-label {
  color: var(--dark-bg);
}

/* 垂直方向按钮（上下） */
.vertical-btn {
  width: 80px;
  height: 80px;
}

/* 水平方向按钮（左右） */
.horizontal-btn {
  width: 80px;
  height: 80px;
}

/* 对角方向按钮（四个角落） */
.diagonal-btn {
  width: 80px;
  height: 80px;
}

/* 中心按钮 */
.center-btn {
  width: 80px;
  height: 80px;
  background-color: #0a0e17;
  border: 2px dashed var(--border-color);
}

/* 中心按钮悬停效果 */
.center-btn:hover {
  background-color: #1a2238;
  border-style: solid;
}

/* 中心按钮激活样式 */
.center-btn.active {
  background-color: var(--primary-color);
  color: var(--dark-bg);
  box-shadow: 0 0 20px var(--primary-color);
}

/* 中心按钮标签样式 */
.center-btn .btn-label {
  font-size: 12px;
}

/* 作业流程图样式 - 位置保持不变 */
.workflow {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  width: 180px;
  height: 380px;
  border-radius: 10px;
  padding: 10px;
  margin-right: 40px;
}

/* 流程步骤样式 - 去掉内容框背景 */
.workflow-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  flex: 1;
  position: relative;
  width: 100%;
}

/* 流程步骤之间的箭头 - 纵向箭头 */
.workflow-step:not(:last-child)::after {
  content: '↓';
  position: absolute;
  bottom: -10px;
  left: 50%;
  transform: translateX(-50%);
  font-size: 24px;
  color: var(--primary-color);
}

/* 流程信息 - 去掉背景框 */
.step-info {
  font-size: 20px;
  color: var(--text-primary);
  text-align: center;
  min-height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 5px;
}

/* 步骤提示 - 弱化显示 */
.step-hint {
  font-size: 18px;
  color: var(--text-secondary);
  text-align: center;
}

/* 当前步骤提示突出显示 - 始终高亮显示，不变化 */
.step-hint.current {
  color: var(--primary-color);
  font-weight: 600;
}

/* 当前流程信息高亮显示 */
.step-info.current {
  color: var(--primary-color);
  font-weight: 600;
}

/* 急停按钮容器 - 修改：向上移动40px */
.emergency-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 40px;
  width: 420px;
  height: 200px;
  margin-right: 20px;
  margin-top: -40px; /* 向上移动40px */
}

/* 急停按钮行 */
.emergency-row {
  display: flex;
  gap: 20px;
}

/* 急停按钮样式 - 字体增加2号 */
.emergency-stop {
  width: 200px;
  height: 80px;
  border-radius: 10px;
  background-color: var(--danger-color);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 28px; /* 增加2号 */
  font-weight: 600;
  cursor: pointer;
  border: 3px solid #ff6b81;
  box-shadow: 0 0 15px rgba(255, 71, 87, 0.7);
  transition: all 0.3s ease;
  user-select: none;
}

/* 急停按钮悬停效果 */
.emergency-stop:hover {
  transform: scale(1.05);
  box-shadow: 0 0 25px rgba(255, 71, 87, 0.9);
}

/* 急停按钮禁用状态 */
.emergency-stop.disabled {
  background-color: #666;
  border-color: #888;
  cursor: not-allowed;
  opacity: 0.5;
  box-shadow: none;
}

.emergency-stop.disabled:hover {
  transform: none;
  box-shadow: none;
}

/* 释放急停按钮样式 - 字体增加2号 */
.release-emergency {
  width: 200px;
  height: 80px;
  border-radius: 10px;
  background-color: var(--danger-color);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 28px; /* 增加2号 */
  font-weight: 600;
  cursor: pointer;
  border: 3px solid #ff6b81;
  transition: all 0.3s ease;
  user-select: none;
  opacity: 0.7;
}

/* 释放急停按钮悬停效果 */
.release-emergency:hover {
  opacity: 1;
  box-shadow: 0 0 25px rgba(255, 71, 87, 0.9);
}

/* 释放急停按钮激活状态 */
.release-emergency.active {
  opacity: 1;
  box-shadow: 0 0 15px rgba(255, 71, 87, 0.7);
}

/* 释放急停按钮禁用状态 */
.release-emergency.disabled {
  background-color: #666;
  border-color: #888;
  cursor: not-allowed;
  opacity: 0.3 !important;
  box-shadow: none;
}

.release-emergency.disabled:hover {
  opacity: 0.3 !important;
  box-shadow: none;
}

/* 控制权按钮样式 - 字体增加2号 */
.control-btn {
  width: 420px;
  height: 80px;
  background-color: #2a3655;
  border-radius: 10px;
  font-size: 28px; /* 增加2号 */
  color: var(--text-secondary);
  text-align: center;
  cursor: pointer;
  border: 1px solid var(--border-color);
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
}

/* 控制权按钮悬停效果 */
.control-btn:hover {
  background-color: #3a4a6e;
  border-color: var(--primary-color);
}

/* 控制权按钮激活状态 */
.control-btn.active {
  background-color: var(--primary-color);
  color: var(--dark-bg);
  cursor: pointer;
}
</style>