<template>
  <aside class="sidebar">
    <div class="sidebar-title">设备列表</div>
    
    <div 
      v-for="device in devices" 
      :key="device.id" 
      class="device-item" 
      :class="{ active: selectedDeviceId === device.id }"
      @click="selectDevice(device.id)"
    >
      <div class="device-name">{{ device.name }}</div>
      <div class="network-status" :class="device.status"></div>
    </div>
  </aside>
</template>

<script>
export default {
  name: 'SidebarSection',
  props: {
    devices: {
      type: Array,
      required: true
    },
    selectedDeviceId: {
      type: Number,
      required: true
    }
  },
  emits: ['select-device'],
  methods: {
    selectDevice(deviceId) {
      this.$emit('select-device', deviceId);
    }
  }
}
</script>

<style scoped>
/* 左侧菜单栏样式 */
.sidebar {
  width: 280px; /* 固定宽度以匹配容器的第一列 */
  background-color: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  padding: 25px 15px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  overflow-y: auto;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  position: absolute;
  left: 0;
  top: 140px; /* 顶部标题栏高度 */
  height: calc(100vh - 180px); /* 计算高度以适应屏幕 */
  z-index: 1000; /* 确保显示在最前面 */
}

/* 侧边栏标题 */
.sidebar-title {
  font-size: 24px;
  font-weight: 600;
  color: var(--primary-color);
  margin-bottom: 10px;
  text-align: center;
  padding-bottom: 15px;
  border-bottom: 1px solid var(--border-color);
  display: none; /* 根据简洁界面偏好隐藏标题 */
}

/* 设备列表项样式 */
.device-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 15px;
  background-color: #1a2238;
  border-radius: 10px;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all 0.3s ease;
  margin-bottom: 12px;
}

/* 设备列表项悬停效果 */
.device-item:hover {
  border-color: var(--primary-color);
  background-color: #222c45;
}

/* 设备列表项选中状态 */
.device-item.active {
  border-color: var(--primary-color);
  background-color: #1e2a47;
  box-shadow: 0 0 12px rgba(0, 212, 255, 0.3);
}

/* 设备名称样式 */
.device-name {
  font-size: 22px;
  font-weight: 500;
  color: var(--text-primary);
}

/* 网络状态指示器样式 */
.network-status {
  width: 20px;
  height: 20px;
  border-radius: 50%;
}

/* 网络状态正常（绿色） */
.status-normal {
  background-color: var(--success-color);
  box-shadow: 0 0 8px var(--success-color);
}

/* 网络状态通信不佳（橙色） */
.status-poor {
  background-color: var(--warning-color);
  box-shadow: 0 0 8px var(--warning-color);
}

/* 网络状态断开（红色） */
.status-disconnected {
  background-color: var(--danger-color);
  box-shadow: 0 0 8px var(--danger-color);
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

/* 隐藏滚动条但保留功能 */
.sidebar::-webkit-scrollbar {
  width: 8px;
}

.sidebar::-webkit-scrollbar-track {
  background: #1a2238;
  border-radius: 10px;
}

.sidebar::-webkit-scrollbar-thumb {
  background: var(--primary-color);
  border-radius: 10px;
}
</style>