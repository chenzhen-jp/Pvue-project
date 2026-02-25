<template>
  <div class="sidebar">
    <div class="sidebar-title">设备列表</div>
    <div v-if="devices.length === 0" class="no-devices">
      暂无设备
    </div>
    <div
      v-for="device in devices"
      :key="device.id"
      class="device-item"
      :class="{ active: selectedDeviceId === device.id }"
      @click="onSelectDevice(device.id)"
    >
      <div class="device-name">{{ device.name }}</div>
      <div
        class="network-status"
        :class="getStatusClass(device)"
      ></div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'DeviceListSection',
  props: {
    devices: {
      type: Array,
      default: () => []
    },
    selectedDeviceId: {
      type: Number,
      required: true
    }
  },
  emits: ['select-device'],
  methods: {
    onSelectDevice(deviceId) {
      this.$emit('select-device', deviceId);
    },
    getStatusClass(device) {
      // 根据设备故障/障碍情况确定网络状态指示器的样式
      // 注意：此方法需要父组件传入包含状态信息的设备对象
      
      // 如果设备有连接状态信息，优先使用连接状态
      if (device.connected === false) {
        // 当未连接时为灰色
        return 'status-disconnected';
      }
      
      // 检查设备是否有错误级别的报警信息
      if (device.hasAlarm === true) {
        // 当连接时有报警为红色
        return 'status-error';
      }
      
      // 检查设备是否有警告级别的报警信息
      if (device.hasWarning === true) {
        // 当连接时有警告为黄色
        return 'status-warning';
      }
      
      // 当连接无故障信息时为绿色
      return 'status-normal';
    }
  }
}
</script>

<style scoped>
.sidebar {
  grid-column: 1;
  grid-row: 2 / span 2;
  background-color: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  padding: 25px 15px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  overflow-y: auto;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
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

/* 网络状态正常（绿色） - 连接无故障信息 */
.status-normal {
  background-color: #2ecc71; /* 绿色 */
  box-shadow: 0 0 8px #2ecc71;
}

/* 网络状态警告（黄色） - 连接时有障碍 */
.status-warning {
  background-color: #f1c40f; /* 黄色 */
  box-shadow: 0 0 8px #f1c40f;
}

/* 网络状态错误（红色） - 连接时有故障 */
.status-error {
  background-color: #e74c3c; /* 红色 */
  box-shadow: 0 0 8px #e74c3c;
}

/* 网络状态断开（灰色） - 未连接 */
.status-disconnected {
  background-color: #95a5a6; /* 灰色 */
  box-shadow: 0 0 8px #95a5a6;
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

/* 火狐浏览器滚动条样式 */
.sidebar {
  scrollbar-width: thin;
  scrollbar-color: var(--primary-color) #1a2238;
}
</style>