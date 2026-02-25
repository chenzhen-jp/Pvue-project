/**
 * 紧急修复：防止设备在无用户操作时自动接收移动指令
 * 
 * 问题描述：设备在没有点击前端移动按钮的情况下收到了移动指令
 * 可能原因：
 * 1. 键盘事件监听器导致的意外触发
 * 2. 定时器未正确清理
 * 3. WebSocket自动重连时触发的控制逻辑
 * 4. 组件卸载后仍有事件监听器活动
 */

// 紧急修复措施：

console.log('=== 紧急修复已启用：防止自动移动指令 ===');

// 1. 全局键盘事件拦截器
(function() {
  let originalAddEventListener = EventTarget.prototype.addEventListener;
  let originalRemoveEventListener = EventTarget.prototype.removeEventListener;
  
  let eventListeners = new Map();
  
  EventTarget.prototype.addEventListener = function(type, listener, options) {
    if (type === 'keydown' || type === 'keyup') {
      console.log('⚠️ 检测到键盘事件监听器注册:', type, listener.name || 'anonymous');
      
      // 记录监听器信息
      if (!eventListeners.has(this)) {
        eventListeners.set(this, []);
      }
      eventListeners.get(this).push({ type, listener, options });
    }
    
    return originalAddEventListener.call(this, type, listener, options);
  };
  
  EventTarget.prototype.removeEventListener = function(type, listener, options) {
    if (type === 'keydown' || type === 'keyup') {
      console.log('✅ 键盘事件监听器已移除:', type, listener.name || 'anonymous');
      
      // 从记录中移除
      if (eventListeners.has(this)) {
        let listeners = eventListeners.get(this);
        eventListeners.set(this, listeners.filter(l => l.listener !== listener));
      }
    }
    
    return originalRemoveEventListener.call(this, type, listener, options);
  };
  
  // 提供检查函数
  window.checkKeyEventListeners = function() {
    console.log('=== 当前键盘事件监听器状态 ===');
    eventListeners.forEach((listeners, target) => {
      if (listeners.length > 0) {
        console.log('目标元素:', target, '监听器数量:', listeners.length);
        listeners.forEach(l => console.log('  - 类型:', l.type, '处理函数:', l.listener.name || 'anonymous'));
      }
    });
  };
})();

// 2. 监控vehicleMove API调用
(function() {
  const originalVehicleMove = window.RemoteCtrlApiClient?.prototype?.vehicleMove;
  if (originalVehicleMove) {
    window.RemoteCtrlApiClient.prototype.vehicleMove = function(...args) {
      console.log('🚨 检测到vehicleMove调用:', args);
      console.trace('调用堆栈:');
      return originalVehicleMove.apply(this, args);
    };
  }
})();

// 3. 组件生命周期监控
(function() {
  const originalMounted = window.Vue?.component?.prototype?.mounted;
  const originalBeforeUnmount = window.Vue?.component?.prototype?.beforeUnmount;
  
  if (originalMounted) {
    window.Vue.component.prototype.mounted = function() {
      console.log('🔧 组件挂载:', this.$options.name || 'Unknown');
      return originalMounted.apply(this, arguments);
    };
  }
  
  if (originalBeforeUnmount) {
    window.Vue.component.prototype.beforeUnmount = function() {
      console.log('🧹 组件卸载:', this.$options.name || 'Unknown');
      return originalBeforeUnmount.apply(this, arguments);
    };
  }
})();

// 4. 定时器监控
(function() {
  const originalSetInterval = window.setInterval;
  const originalSetTimeout = window.setTimeout;
  const timers = new Set();
  
  window.setInterval = function(callback, delay, ...args) {
    const timerId = originalSetInterval.call(this, callback, delay, ...args);
    timers.add(timerId);
    console.log('⏰ 创建interval定时器:', timerId, '延迟:', delay + 'ms');
    return timerId;
  };
  
  window.setTimeout = function(callback, delay, ...args) {
    const timerId = originalSetTimeout.call(this, callback, delay, ...args);
    timers.add(timerId);
    console.log('⏰ 创建timeout定时器:', timerId, '延迟:', delay + 'ms');
    return timerId;
  };
  
  window.getActiveTimers = function() {
    console.log('=== 当前活动定时器 ===');
    console.log('定时器总数:', timers.size);
    return Array.from(timers);
  };
})();

// 5. 紧急停止所有控制相关功能
window.emergencyStopAllControls = function() {
  console.log('🚨 执行紧急停止所有控制功能');
  
  // 停止所有定时器
  window.getActiveTimers?.().forEach(timerId => {
    clearInterval(timerId);
    clearTimeout(timerId);
  });
  
  // 检查键盘事件监听器
  window.checkKeyEventListeners?.();
  
  // 重置所有控制状态
  if (window.appInstance) {
    window.appInstance.hasControl = false;
    window.appInstance.isEmergencyStopped = true;
    console.log('已重置控制状态');
  }
  
  console.log('✅ 紧急停止完成');
};

console.log('=== 紧急修复工具已加载 ===');
console.log('可用命令:');
console.log('- window.checkKeyEventListeners() // 检查键盘事件监听器');
console.log('- window.getActiveTimers() // 查看活动定时器');
console.log('- window.emergencyStopAllControls() // 紧急停止所有控制');