<template>
  <!-- 右2区域 -->
  <section class="content-card right2">
    <div class="map-container">
      <!-- 设备位置图标 -->
      <div
        v-for="device in devices"
        :key="`map-${device.id}`"
        class="device-icon"
        :class="{ active: selectedDeviceId === device.id }"
        :style="{ top: device.position?.top || '0%', left: device.position?.left || '0%' }"
        @click="onSelectDevice(device.id)"
      >
        {{ device.id }}
        <div class="device-label">{{ device.name }}</div>
      </div>
    </div>
  </section>

  <!-- 全局页面地图 -->
  <div class="global-map-container" id="globalMap">
    <!-- 全局设备统计 -->
    <div class="global-device-stats">
      设备总数: <span class="stats-number">{{ globalStats.total }}</span> |
      作业中: <span class="stats-number">{{ globalStats.working }}</span> |
      待命: <span class="stats-number">{{ globalStats.standby }}</span> |
      维修: <span class="stats-number">{{ globalStats.maintenance }}</span>
    </div>

    <!-- 全局设备 -->
    <div
      v-for="device in globalDevices"
      :key="`global-${device?.id || Math.random().toString(36).substr(2, 9)}`"
      class="global-device-icon"
      :style="{
        top: device?.position?.top ? (typeof device.position.top === 'string' ? device.position.top : `${device.position.top}%`) : '0%',
        left: device?.position?.left ? (typeof device.position.left === 'string' ? device.position.left : `${device.position.left}%`) : '0%'
      }"
    >
      {{ device?.id || '未知ID' }}
      <div class="global-device-label">
        <div class="device-label-name">{{ device?.name || '未知设备' }}</div>
        <div class="device-label-status">{{ device?.status || '未知状态' }}</div>
        <div class="device-label-process">{{ device?.process || '未知进程' }}</div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'MapSection',
  props: {
    devices: {
      type: Array,
      default: () => []
    },
    selectedDeviceId: {
      type: Number,
      required: true
    },
    globalStats: {
      type: Object,
      default: () => ({
        total: 0,
        working: 0,
        standby: 0,
        maintenance: 0
      })
    },
    globalDevices: {
      type: Array,
      default: () => []
    },
    isGlobalView: {
      type: Boolean,
      required: true
    }
  },
  emits: ['select-device'],
  methods: {
    onSelectDevice(deviceId) {
      this.$emit('select-device', deviceId);
    }
  }
}
</script>

<style scoped>
.content-card {
  background-color: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  padding: 25px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  overflow: hidden;
  position: relative;
}

.right2 {
  grid-column: 4;
  grid-row: 3;
  position: relative;
  overflow: hidden;
  padding: 0;
}

.map-container {
  width: 100%;
  height: 100%;
  background-color: #1a2238;
  border-radius: 12px;
  position: relative;
  overflow: hidden;
  background-image: url('https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=2070&q=80');
  background-size: cover;
  background-position: center;
  background-blend-mode: overlay;
  background-color: rgba(26, 34, 56, 0.8);
}

.device-icon {
  position: absolute;
  width: 30px;
  height: 30px;
  background-color: var(--primary-color);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--dark-bg);
  font-weight: bold;
  font-size: 16px;
  cursor: pointer;
  box-shadow: 0 0 10px var(--primary-color);
  transition: all 0.3s ease;
  z-index: 5;
}

/* 设备图标悬停效果 */
.device-icon:hover,
.global-device-icon:hover {
  transform: scale(1.3);
  z-index: 20;
}

/* 当前设备图标样式 */
.device-icon.active {
  background-color: var(--secondary-color);
  box-shadow: 0 0 15px var(--secondary-color);
  width: 40px;
  height: 40px;
}

/* 设备名称标签样式 */
.device-label {
  position: absolute;
  top: -40px;
  left: 50%;
  transform: translateX(-50%);
  background-color: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 5px 12px;
  border-radius: 6px;
  font-size: 18px;
  white-space: nowrap;
  border: 1px solid var(--primary-color);
  display: none;
  z-index: 10;
  font-weight: 600;
}

/* 当前设备名称标签显示 */
.device-icon.active .device-label {
  display: block;
}

/* 全局页面地图容器 */
.global-map-container {
  display: none;
  position: absolute;
  top: 180px; /* 标题栏高度+间距 */
  left: 20px; /* 左边距20px */
  width: 3800px; /* 精确宽度 */
  height: 1420px; /* 精确高度 */
  background-image: url('https://images.unsplash.com/photo-1568605114967-8130f3a36994?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=2070&q=80'); /* 地图背景图片 */
  background-size: cover;
  background-position: center;
  background-color: rgba(10, 14, 23, 0.9); /* 深蓝黑色调背景 */
  z-index: 100;
  border-radius: 12px;
  border: 2px solid var(--border-color);
  box-shadow: 0 0 30px rgba(0, 0, 0, 0.5);
}

/* 全局设备标签样式 - 与HTML原型保持一致 */
.global-device-label {
  position: absolute;
  top: -75px; /* 位置与HTML原型一致 */
  left: -10px; /* 位置与HTML原型一致 */
  background-color: rgba(0, 0, 0, 0.8); /* 与HTML原型一致 */
  color: white;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 16px; /* 与HTML原型一致 */
  white-space: nowrap;
  border: 1px solid var(--primary-color); /* 与HTML原型一致 */
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  min-width: 150px;
  z-index: 15;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

/* 全局设备标签名称 - 与HTML原型一致 */
.global-device-label .device-label-name {
  font-weight: 600;
  font-size: 18px; /* 与HTML原型一致 */
  color: var(--primary-color); /* 使用与HTML原型相同的颜色变量 */
}

/* 全局设备标签状态 - 与HTML原型一致 */
.global-device-label .device-label-status {
  font-size: 14px; /* 与HTML原型一致 */
  color: var(--success-color); /* 使用与HTML原型相同的颜色变量 */
}

/* 全局设备标签流程 - 与HTML原型一致 */
.global-device-label .device-label-process {
  font-size: 14px; /* 与HTML原型一致 */
  color: var(--text-secondary); /* 使用与HTML原型相同的颜色变量 */
}

/* 全局设备统计信息 - 与HTML原型一致 */
.global-device-stats {
  position: absolute;
  top: 20px;
  right: 20px; /* 与HTML原型一致，位于右侧 */
  font-size: 24px; /* 与HTML原型一致 */
  color: var(--text-primary); /* 使用与HTML原型相同的颜色变量 */
  z-index: 150;
  background-color: rgba(0, 0, 0, 0.6); /* 与HTML原型一致 */
  padding: 10px 20px;
  border-radius: 8px;
  border: 1px solid var(--border-color);
}

/* 设备统计数字 - 与HTML原型一致 */
.stats-number {
  color: var(--primary-color); /* 使用与HTML原型相同的颜色变量 */
  font-weight: bold;
}

/* 全局设备图标样式 - 与HTML原型一致 */
.global-device-icon {
  position: absolute;
  width: 40px; /* 与HTML原型一致 */
  height: 40px; /* 与HTML原型一致 */
  background-color: var(--primary-color); /* 与HTML原型一致 */
  border-radius: 50%; /* 与HTML原型一致 */
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--dark-bg); /* 与HTML原型一致 */
  font-weight: bold;
  font-size: 18px; /* 与HTML原型一致 */
  cursor: pointer;
  box-shadow: 0 0 15px var(--primary-color); /* 与HTML原型一致 */
  transition: all 0.3s ease;
  z-index: 10;
}

/* 全局页面显示时 */
.global-view .global-map-container {
  display: block;
}

/* 隐藏单机控制的内容 - 与HTML原型一致 */
.global-view .sidebar,
.global-view .left1,
.global-view .left2,
.global-view .center1,
.global-view .center2,
.global-view .right1,
.global-view .right2 {
  display: none; /* 与HTML原型一致 */
}

/* 全局页面显示时，标题栏依然显示 - 与HTML原型一致 */
.global-view .header {
  display: flex; /* 与HTML原型一致 */
  z-index: 200; /* 与HTML原型一致 */
  position: relative; /* 与HTML原型一致 */
}
</style>