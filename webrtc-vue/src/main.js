import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import store from './store'

// 导入全局样式
import './assets/styles.css'

// 导入Cesium相关样式（如果需要）
// import 'cesium/Widgets/widgets.css'

// 创建Vue应用实例
const app = createApp(App)

// 使用路由和store
app.use(store)
app.use(router)

// 挂载应用
app.mount('#app')

// 导出app实例以供其他模块使用（如果需要）
export { app }

// 导入 WebRTC 配置并设置为全局
import FRONTEND_CONFIG from './config/frontend-config.js'
window.FRONTEND_CONFIG = FRONTEND_CONFIG

// 导入 WebRTC 服务
import webRTCService from './services/webRTCService.js'

// 在应用启动后开始检查 webrtc-streamer 服务
window.addEventListener('load', () => {
  // 启动 webrtc-streamer 服务检查，但不显示错误提示
  webRTCService.startServiceCheck();
  
  // 为了保持界面简洁，不显示 webrtc-streamer 服务不可用的提示
  // 可以通过控制台检查服务状态
  console.log('WebRTC service check initiated');
});

// 在页面卸载前停止检查
window.addEventListener('beforeunload', () => {
  webRTCService.stopServiceCheck();
  // 可选：导出日志用于调试
  // console.log('应用日志:', logManager.exportLogs());
});