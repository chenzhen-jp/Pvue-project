<template>
  <header class="header">
    <div class="company-info">
      <div class="logo">B</div>
      <div class="company-details">
        <div class="company-name">上海博珖机器人有限公司</div>
        <div class="time-display">{{ currentTime }}</div>
      </div>
    </div>
    
    <div class="app-title">BoLight远程辅助驾驶系统</div>
    
<!--    <div class="header-info">-->
<!--      <div class="system-status">-->
<!--        <span class="status-indicator online"></span>-->
<!--        <span class="status-text">系统在线</span>-->
<!--      </div>-->
<!--      <div class="version-info">版本: v1.0.0</div>-->
<!--    </div>-->
    
    <div class="primary-menu">
      <div 
        class="menu-btn" 
        :class="{ active: !isGlobalView }" 
        @click="switchToSingleControl"
      >
        单机控制
      </div>
      <div 
        class="menu-btn" 
        :class="{ active: isGlobalView }" 
        @click="switchToGlobal"
      >
        全局
      </div>
    </div>
  </header>
</template>

<script>
export default {
  name: 'HeaderSection',
  props: {
    currentTime: String,
    isGlobalView: Boolean,

  },
  emits: ['switch-to-single', 'switch-to-global'],
  methods: {
    switchToSingleControl() {
      this.$emit('switch-to-single');
    },
    switchToGlobal() {
      this.$emit('switch-to-global');
    }
  }
}
</script>

<style scoped>
/* 顶部标题栏样式 */
.header {
  grid-column: 1 / span 4;
  grid-row: 1;
  background-color: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 30px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  position: relative;
  overflow: hidden;
}

/* 标题栏的科技感装饰线 */
.header::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 3px;
  background: linear-gradient(90deg, var(--primary-color), var(--secondary-color));
}

/* 公司logo和名称区域 */
.company-info {
  display: flex;
  align-items: center;
  gap: 15px;
  min-width: 600px;
}

/* 公司logo样式 - 圆形logo */
.logo {
  width: 60px;
  height: 60px;
  background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 30px;
  color: var(--dark-bg);
  font-weight: bold;
  box-shadow: 0 0 15px rgba(0, 212, 255, 0.5);
}

/* 公司详情信息 */
.company-details {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

/* 公司名称样式 */
.company-name {
  font-size: 28px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: 1px;
}

/* 时间显示区域 */
.time-display {
  font-size: 24px;
  color: var(--primary-color);
  font-weight: 500;
}

/* 头部信息区域 */
.header-info {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
  min-width: 200px;
}

/* 系统状态样式 */
.system-status {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 状态指示器 */
.status-indicator {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  display: inline-block;
}

.status-indicator.online {
  background-color: var(--success-color);
  box-shadow: 0 0 8px var(--success-color);
}

.status-indicator.offline {
  background-color: var(--danger-color);
  box-shadow: 0 0 8px var(--danger-color);
}

/* 状态文本 */
.status-text {
  font-size: 20px;
  color: var(--text-secondary);
}

/* 版本信息 */
.version-info {
  font-size: 20px;
  color: var(--text-secondary);
  font-weight: 500;
}

/* 应用名称样式，视觉突出，居中显示 */
.app-title {
  font-size: 42px;
  font-weight: 800;
  background: linear-gradient(to right, var(--primary-color), var(--secondary-color));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  letter-spacing: 2px;
  text-shadow: 0 0 15px rgba(0, 212, 255, 0.5);
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
}

/* 一级菜单样式 - 增加间距和大小 */
.primary-menu {
  display: flex;
  gap: 30px;
  min-width: 320px;
  justify-content: flex-end;
}

/* 一级菜单按钮样式 - 增加大小 */
.menu-btn {
  padding: 16px 32px;
  background-color: #1e2a47;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  color: var(--text-primary);
  font-size: 26px;
  cursor: pointer;
  transition: all 0.3s ease;
  font-weight: 500;
}

/* 一级菜单按钮悬停效果 */
.menu-btn:hover {
  background-color: #2a3a5e;
  border-color: var(--primary-color);
}

/* 一级菜单按钮选中状态 */
.menu-btn.active {
  background-color: var(--primary-color);
  color: var(--dark-bg);
  font-weight: 600;
  box-shadow: 0 0 15px rgba(0, 212, 255, 0.5);
}

:root {
  --primary-color: #00d4ff;
  --secondary-color: #00ffaa;
  --danger-color: #ff4757;
  --warning-color: #ffa502;
  --success-color: #2ed573;
  --dark-bg: #0a0e17;
  --card-bg: #151b2d;
  --border-color: #2a3655;
  --text-primary: #e0e0e0;
  --text-secondary: #a0aec0;
  --spacing: 20px;
}
</style>