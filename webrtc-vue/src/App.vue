<template>
  <div id="app">
    <!-- WebRTC服务状态提示 - 注释掉以隐藏错误提示 -->
    <!-- <div v-if="!isWebRTCServiceAvailable" class="service-status-warning">
      <span class="warning-icon">⚠️</span>
      <span class="warning-text">webrtc-streamer 服务不可用，请检查服务是否正在运行</span>
      <span class="service-url">({{ serviceUrl }})</span>
    </div> -->
    
    <router-view />
  </div>
</template>

<script>
import webRTCService from '@/services/webRTCService'
import { ref, onMounted, onUnmounted } from 'vue'

export default {
  name: 'App',
  setup() {
    const isWebRTCServiceAvailable = ref(true)
    const serviceUrl = ref('')
    
    // 监听服务状态变化
    const updateServiceStatus = () => {
      const status = webRTCService.getServiceStatus()
      isWebRTCServiceAvailable.value = status.isAvailable
      serviceUrl.value = status.serviceUrl
    }
    
    onMounted(() => {
      // 初始检查
      updateServiceStatus()
      
      // 每秒检查一次服务状态
      setInterval(updateServiceStatus, 1000)
    })
    
    onUnmounted(() => {
      // 清理定时器（如果有的话）
    })
    
    return {
      isWebRTCServiceAvailable,
      serviceUrl
    }
  }
}
</script>

<style>
#app {
  font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-align: center;
  color: #e0e0e0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #0a0e17;
  overflow: auto;
  position: relative;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  padding: 20px;
}

.service-status-warning {
  position: fixed;
  top: 10px;
  left: 50%;
  transform: translateX(-50%);
  background-color: var(--danger-color);
  color: white;
  padding: 10px 20px;
  border-radius: 4px;
  z-index: 9999;
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.3);
}

.warning-icon {
  font-size: 18px;
}

.warning-text {
  font-weight: bold;
}

.service-url {
  opacity: 0.8;
  font-size: 12px;
  margin-left: 10px;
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