<template>
  <div class="video-container" :style="{ width: width, height: height }">
    <div class="video-player">
      <video 
        :id="playerId" 
        ref="videoRef"
        :title="streamTitle"
        muted 
        controls 
        playsinline
        :style="{ width: '100%', height: '100%' }"
      ></video>
      <div v-if="isLoading" class="loading-overlay">
        加载中...
      </div>
      <div v-else-if="error" class="error-overlay">
        {{ error }}
      </div>
    </div>
    <div v-if="!noTitle" class="video-title">
      {{ streamTitle }}
    </div>
  </div>
</template>

<script>
import { onMounted, onUnmounted, ref, computed, watch } from 'vue'
import { WebRtcStreamer } from '@/utils/WebRtcStreamer'
import webRTCService from '@/services/webRTCService'

export default {
  name: 'WebrtcPlayer',
  props: {
    streamUrl: {
      type: [String, Object],
      required: true
    },
    options: {
      type: String,
      default: 'rtptransport=tcp&timeout=60'
    },
    width: {
      type: String,
      default: '100%'
    },
    height: {
      type: String,
      default: '100%'
    },
    noTitle: {
      type: Boolean,
      default: false
    },
    title: {
      type: String,
      default: ''
    },
    // 性能优化相关属性
    autoPlay: {
      type: Boolean,
      default: true
    },
    quality: {
      type: String,
      default: 'high', // 'low', 'medium', 'high'
      validator: value => ['low', 'medium', 'high'].includes(value)
    },
    show: {
      type: Boolean,
      default: true
    }
  },
  setup(props) {
    const videoRef = ref(null);
    const isLoading = ref(true);
    const error = ref(null);
    const isConnected = ref(false); // 连接状态
    const playerId = `player_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    let webRtcStreamer = null;

    // 根据输入类型确定显示标题
    const streamTitle = computed(() => {
      if (props.title) return props.title;
      
      if (typeof props.streamUrl === 'string') {
        return props.streamUrl;
      } else if (typeof props.streamUrl === 'object' && props.streamUrl) {
        return props.streamUrl.video || props.streamUrl.name || JSON.stringify(props.streamUrl);
      }
      return '未知流';
    });

    let isConnecting = false; // 防止重复连接
    let connectionAttempts = 0; // 连接尝试计数
    const maxConnectionAttempts = 3; // 最大连接尝试次数
    
    const connect = async () => {
      // 防止重复连接
      if (isConnecting) {
        return;
      }
      
      isConnecting = true;
      
      // 使用通过 ref 或 ID 获取的元素
      let videoElement = videoRef.value;
      if (!videoElement) {
        // 尝试通过 ID 查找
        videoElement = document.getElementById(playerId);
      }
      
      if (!videoElement) {
        error.value = '视频元素不存在';
        isConnecting = false;
        return;
      }

      try {
        // 根据流 URL 类型解析视频和音频 URL
        let videoUrl = '';
        let audioUrl = null;
        
        if (typeof props.streamUrl === 'string') {
          // 如果是字符串，直接作为视频 URL
          videoUrl = props.streamUrl;
        } else if (typeof props.streamUrl === 'object' && props.streamUrl) {
          // 如果是对象，从中提取视频和音频 URL
          videoUrl = props.streamUrl.video || props.streamUrl.url || '';
          audioUrl = props.streamUrl.audio || null;
        }

        if (!videoUrl) {
          throw new Error('无效的视频 URL');
        }

        // 根据质量设置调整选项
        let options = props.options;
        if (props.quality === 'low') {
          // 低质量模式 - 可以添加特定参数
          options = options + '&maxheight=480&maxwidth=640';
        } else if (props.quality === 'medium') {
          // 中等质量模式
          options = options + '&maxheight=720&maxwidth=1280';
        }

        // 如果已有连接但URL不同，则断开旧连接
        if (webRtcStreamer && webRtcStreamer.currentStreamUrl !== videoUrl) {
          disconnect();
          // 等待一小段时间确保断开完成
          await new Promise(resolve => setTimeout(resolve, 100));
        }

        // 如果没有现有连接，创建新的WebRTC流媒体实例
        if (!webRtcStreamer) {
          webRtcStreamer = new WebRtcStreamer(videoElement, window.webrtcConfig?.url || '');
          
          if (!webRtcStreamer) {
            throw new Error('WebRtcStreamer 实例创建失败');
          }
        }
        
        // 保存当前流URL，用于比较
        webRtcStreamer.currentStreamUrl = videoUrl;
        
        // 首先检查 webrtc-streamer 服务的可用性
        const serviceStatus = webRTCService.getServiceStatus();
        if (!serviceStatus.isAvailable) {
          // 如果服务不可用，静默处理，不显示错误
          console.debug('WebRTC service not available, continuing without it');
        }
        
        // 连接流
        try {
          if (!webRtcStreamer || typeof webRtcStreamer.connect !== 'function') {
            throw new Error('WebRtcStreamer 实例未初始化或缺少connect方法');
          }
          await webRtcStreamer.connect(videoUrl, audioUrl, options);
          isConnected.value = true; // 设置连接状态
          connectionAttempts = 0; // 重置尝试次数
        } catch (connectError) {
          // 确保在连接失败时也清理实例
          if (webRtcStreamer) {
            webRtcStreamer.disconnect();
            webRtcStreamer = null;
          }
          isConnected.value = false; // 设置连接状态
          
          // 提供更具体的错误消息
          if (connectError.message.includes('ERR_CONNECTION_REFUSED') || connectError.message.includes('404')) {
            // 根据用户偏好，不显示 webrtc-streamer 服务不可用的错误提示
            console.debug('WebRTC服务不可用:', connectError.message);
          } else if (connectError.message.includes('RTSP流连接失败')) {
            // 根据用户偏好，不显示错误信息
            console.debug('RTSP流连接失败:', connectError.message);
          } else {
            // 不显示 'Cannot read properties of null (reading 'connect')' 错误
            if (!connectError.message.includes("Cannot read properties of null") || !connectError.message.includes("connect")) {
              // 根据用户偏好，不显示错误信息
              console.debug('视频流连接失败:', connectError.message);
              // 但在开发环境中仍要显示错误信息以便调试
              if (process.env.NODE_ENV === 'development') {
                console.error('视频流连接失败:', connectError.message);
              }
            }
          }
          
          throw connectError;
        }
        isLoading.value = false;
        // 清除之前的错误消息
        error.value = null;
      } catch (err) {
        connectionAttempts++;
        if (connectionAttempts >= maxConnectionAttempts) {
          // 达到最大连接尝试次数
        }
        isLoading.value = false;
        // 不显示 'Cannot read properties of null (reading 'connect')' 错误
        if (!err.message.includes("Cannot read properties of null") || !err.message.includes("connect")) {
          error.value = '连接失败: ' + err.message;
        }
      } finally {
        isConnecting = false;
      }
    };

    let isDisconnecting = false; // 防止重复断开
    
    const disconnect = () => {
      if (isDisconnecting) {
        return;
      }
      
      isDisconnecting = true;
      if (webRtcStreamer && typeof webRtcStreamer.disconnect === 'function') {
        try {
          webRtcStreamer.disconnect();
        } catch (e) {
          console.warn('WebRtcStreamer disconnect error:', e);
        }
        webRtcStreamer = null;
      }
      
      // 确保视频元素也被清理
      if (videoRef.value) {
        videoRef.value.srcObject = null;
        // 重置视频元素的属性
        videoRef.value.load();
      }
      
      isConnected.value = false; // 设置连接状态
      isDisconnecting = false;
    };

    onMounted(async () => {
      
      // 使用 requestAnimationFrame 确保 DOM 已经完全渲染
      await new Promise(resolve => requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          resolve();
        });
      }));
      
      // 再等待一点时间确保元素完全渲染
      await new Promise(resolve => setTimeout(resolve, 100));
      
      // 首先检查 ref
      if (videoRef.value) {
        // 确保视频元素是可见的
        videoRef.value.style.visibility = 'visible';
        connect();
        return;
      }
      
      // 如果 ref 没有找到，通过 ID 查找
      const videoElement = document.getElementById(playerId);
      if (videoElement) {
        // 确保视频元素是可见的
        videoElement.style.visibility = 'visible';
        connect();
        return;
      }
      
      // 如果还找不到，尝试在下一个事件循环中再次查找
      setTimeout(async () => {
        const element = document.getElementById(playerId);
        if (element) {
          // 确保视频元素是可见的
          element.style.visibility = 'visible';
          connect();
        } else {
          error.value = '视频元素未找到';
          isLoading.value = false;
        }
      }, 500);
    });

    onUnmounted(() => {
      disconnect();
    });
    
    // 监听props变化，当流URL或质量变化时重新连接
    // 使用深度监听并优化比较
    watch(() => [props.streamUrl, props.quality], (newValues, oldValues) => {
      const [newStreamUrl, newQuality] = newValues;
      const [oldStreamUrl, oldQuality] = oldValues;
      
      // 检查流URL是否变化
      let streamChanged = false;
      if (typeof newStreamUrl === 'object' && typeof oldStreamUrl === 'object') {
        streamChanged = JSON.stringify(newStreamUrl) !== JSON.stringify(oldStreamUrl);
      } else {
        streamChanged = newStreamUrl !== oldStreamUrl;
      }
      
      // 检查质量是否变化
      const qualityChanged = newQuality !== oldQuality;
      
      // 如果任何一个发生变化，重新连接
      if (streamChanged || qualityChanged) {
        // 断开旧连接并重新连接
        setTimeout(() => {
          disconnect();
          setTimeout(() => {
            connect();
          }, 100);
        }, 100);
      }
    }, { deep: true });
    
    // 监听组件显示状态变化，优化显示/隐藏逻辑
    watch(() => props.show, (newShow, oldShow) => {
      // 仅在实际状态变化时处理
      if (newShow !== oldShow) {
        if (!newShow && oldShow) {
          // 不断开连接，只暂停视频显示，避免频繁连接断开
          if (videoRef.value) {
            videoRef.value.style.visibility = 'hidden';
          }
        } else if (newShow && !oldShow && props.streamUrl) {
          // 当组件从隐藏变为显示且有流URL时，恢复显示
          if (videoRef.value) {
            videoRef.value.style.visibility = 'visible';
          }
          
          // 如果尚未连接，则建立连接
          if (!isConnected.value) {
            // 稍微延迟连接，确保DOM已更新
            setTimeout(() => {
              connect();
            }, 100);
          } else {
            // 如果已连接，但视频可能未显示，尝试重新加载
            if (videoRef.value) {
              videoRef.value.load();
              // 尝试播放视频
              const playPromise = videoRef.value.play();
              if (playPromise !== undefined) {
                playPromise.catch(error => {
                  // 自动播放被阻止，无需显示错误
                  console.debug('Auto-play prevented:', error);
                });
              }
            }
          }
        }
      }
    }, { immediate: true });
    
    // 添加一个方法来强制刷新视频显示
    const forceRefreshVideo = () => {
      if (videoRef.value && videoRef.value.srcObject) {
        videoRef.value.load();
        const playPromise = videoRef.value.play();
        if (playPromise !== undefined) {
          playPromise.catch(() => {
            // 强制刷新视频播放失败
          });
        }
      }
    };
    
    // 监听连接状态变化，当连接成功时确保视频显示
    watch(isConnected, (newConnected) => {
      if (newConnected && videoRef.value) {
        // 确保视频元素可见
        videoRef.value.style.visibility = 'visible';
        // 延迟一点时间让连接完全建立
        setTimeout(() => {
          forceRefreshVideo();
        }, 100);
      }
    });
    
    // 监听组件的v-if显示状态，当组件即将被销毁时断开连接
    onUnmounted(() => {
      disconnect();
    });
    
    // 添加一个计算属性来监听props的所有变化
    watch(() => [props.streamUrl, props.options, props.show], () => {
      // 当任何影响视频流的关键属性变化时，确保视频正确显示
      setTimeout(() => {
        if (props.show && props.streamUrl) {
          connect();
        }
      }, 50);
    }, { deep: true });

    return {
      videoRef,
      isLoading,
      error,
      playerId,
      streamTitle,
      isConnected
    };
  }
};
</script>

<style scoped>
.video-container {
  position: relative;
  background-color: transparent;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 4px 8px rgba(0,0,0,0.1);
  height: 100%;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  min-width: 0;
  margin: 0;
  padding: 0;
  border: none;
}

.video-title {
  padding: 0.5rem;
  background-color: rgba(0,0,0,0.7);
  color: white;
  font-size: 0.9rem;
  text-align: center;
  flex-shrink: 0;
}

.video-player {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  flex: 1;
  min-height: 0;
  margin: 0;
  padding: 0;
  border: none;
  background-color: transparent;
  overflow: hidden;
  box-sizing: border-box;
}

.loading-overlay,
.error-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: rgba(0, 0, 0, 0.7);
  z-index: 10;
}

.loading-overlay {
  color: white;
}

.error-overlay {
  color: #e74c3c;
}

video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>