<template>
  <!-- 中1区域 - 显示默认流（主视角） -->
  <section class="center1">
    <div class="video-node">
      主视角
      <div class="quality-selector">
        <select 
          :value="getCurrentStreamQuality('default')" 
          @change="onChangeStreamQuality('default', $event.target.value)"
          class="quality-select"
        >
          <option 
            v-for="option in qualityOptions" 
            :key="option.value" 
            :value="option.value"
          >
            {{ option.label }} {{ getCurrentStreamQuality('default') === option.value ? '(当前)' : '' }}
          </option>
        </select>
      </div>
    </div>
    <div class="video-container">
      <WebrtcPlayer
        v-if="defaultStream"
        v-show="defaultStream && showMainStream"
        :stream-url="getStreamUrl(defaultStream, getCurrentStreamQuality('default'))"
        :options="getStreamOptions(defaultStream)"
        :title="getStreamUrl(defaultStream, getCurrentStreamQuality('default')).video || defaultStream.title"
        no-title
        :quality="getCurrentStreamQuality('default')"
        :show="showMainStream"
        :key="'main-stream-' + (defaultStream ? defaultStream.id || defaultStream.video : 'none') + '-' + getCurrentStreamQuality('default') + '-' + streamUpdateKey"
      />
    </div>
  </section>

  <!-- 右1区域 -->
  <section class="right1">
    <!-- 第一行：单个大窗口 - 前门摄像头流（前视视角） -->
    <div class="video-window-large">
      <div class="video-window-title">
        前视视角
        <div class="quality-selector">
          <select 
            :value="getCurrentStreamQuality('frontDoor')" 
            @change="onChangeStreamQuality('frontDoor', $event.target.value)"
            class="quality-select"
          >
            <option 
              v-for="option in qualityOptions" 
              :key="option.value" 
              :value="option.value"
            >
              {{ option.label }} {{ getCurrentStreamQuality('frontDoor') === option.value ? '(当前)' : '' }}
            </option>
          </select>
        </div>
      </div>
      <div class="video-container">
        <WebrtcPlayer
            v-if="frontDoorStream"
            v-show="frontDoorStream && showSideStreams"
            :stream-url="getStreamUrl(frontDoorStream, getCurrentStreamQuality('frontDoor'))"
            :options="getStreamOptions(frontDoorStream)"
            :title="getStreamUrl(frontDoorStream, getCurrentStreamQuality('frontDoor')).video || frontDoorStream.title"
            no-title
            :quality="getCurrentStreamQuality('frontDoor')"
            :show="showSideStreams"
            :key="'front-door-stream-' + (frontDoorStream ? frontDoorStream.id || frontDoorStream.video : 'none') + '-' + getCurrentStreamQuality('frontDoor') + '-' + streamUpdateKey"
          />
      </div>
    </div>

    <!-- 第二行：两个小窗口 -->
    <div class="video-small-container">
      <div class="video-window-small">
        <div class="video-window-title">
          {{ isReversing ? '右视角' : '左视角' }}
          <div class="quality-selector">
            <select 
              :value="getCurrentStreamQuality(isReversing ? 'garden' : 'backDoor')" 
              @change="onChangeStreamQuality(isReversing ? 'garden' : 'backDoor', $event.target.value)"
              class="quality-select"
            >
              <option 
                v-for="option in qualityOptions" 
                :key="option.value" 
                :value="option.value"
              >
                {{ option.label }} {{ getCurrentStreamQuality(isReversing ? 'garden' : 'backDoor') === option.value ? '(当前)' : '' }}
              </option>
            </select>
          </div>
        </div>
        <div class="video-container">
          <WebrtcPlayer
            v-if="isReversing ? gardenStream : backDoorStream"
            v-show="(isReversing ? gardenStream : backDoorStream) && showSideStreams"
            :stream-url="getStreamUrl(isReversing ? gardenStream : backDoorStream, getCurrentStreamQuality(isReversing ? 'garden' : 'backDoor'))"
            :options="getStreamOptions(isReversing ? gardenStream : backDoorStream)"
            :title="getStreamUrl(isReversing ? gardenStream : backDoorStream, getCurrentStreamQuality(isReversing ? 'garden' : 'backDoor')).video || (isReversing ? gardenStream : backDoorStream).title"
            no-title
            :quality="getCurrentStreamQuality(isReversing ? 'garden' : 'backDoor')"
            :show="showSideStreams"
            :key="'back-door-stream-' + (isReversing ? (gardenStream ? gardenStream.id || gardenStream.video : 'none') : (backDoorStream ? backDoorStream.id || backDoorStream.video : 'none')) + '-' + getCurrentStreamQuality(isReversing ? 'garden' : 'backDoor') + '-' + streamUpdateKey"
          />
        </div>
      </div>
      <div class="video-window-small">
        <div class="video-window-title">
          {{ isReversing ? '左视角' : '右视角' }}
          <div class="quality-selector">
            <select 
              :value="getCurrentStreamQuality(isReversing ? 'backDoor' : 'garden')" 
              @change="onChangeStreamQuality(isReversing ? 'backDoor' : 'garden', $event.target.value)"
              class="quality-select"
            >
              <option 
                v-for="option in qualityOptions" 
                :key="option.value" 
                :value="option.value"
              >
                {{ option.label }} {{ getCurrentStreamQuality(isReversing ? 'backDoor' : 'garden') === option.value ? '(当前)' : '' }}
              </option>
            </select>
          </div>
        </div>
        <div class="video-container">
          <WebrtcPlayer
            v-if="isReversing ? backDoorStream : gardenStream"
            v-show="(isReversing ? backDoorStream : gardenStream) && showSideStreams"
            :stream-url="getStreamUrl(isReversing ? backDoorStream : gardenStream, getCurrentStreamQuality(isReversing ? 'backDoor' : 'garden'))"
            :options="getStreamOptions(isReversing ? backDoorStream : gardenStream)"
            :title="getStreamUrl(isReversing ? backDoorStream : gardenStream, getCurrentStreamQuality(isReversing ? 'backDoor' : 'garden')).video || (isReversing ? backDoorStream : gardenStream).title"
            no-title
            :quality="getCurrentStreamQuality(isReversing ? 'backDoor' : 'garden')"
            :show="showSideStreams"
            :key="'garden-stream-' + (isReversing ? (backDoorStream ? backDoorStream.id || backDoorStream.video : 'none') : (gardenStream ? gardenStream.id || gardenStream.video : 'none')) + '-' + getCurrentStreamQuality(isReversing ? 'backDoor' : 'garden') + '-' + streamUpdateKey"
          />
        </div>
      </div>
    </div>
  </section>
</template>

<script>
import WebrtcPlayer from "@/components/WebrtcPlayer.vue";

export default {
  name: 'VideoStreamSection',
  components: {
    WebrtcPlayer
  },
  props: {
    selectedDeviceId: {
      type: Number,
      required: true
    },
    defaultStream: {
      type: Object,
      default: null
    },
    frontDoorStream: {
      type: Object,
      default: null
    },
    backDoorStream: {
      type: Object,
      default: null
    },
    gardenStream: {
      type: Object,
      default: null
    },
    setupAvailableStreams: {
      type: Array,
      default: () => []
    },
    showMainStream: {
      type: Boolean,
      required: true
    },
    showSideStreams: {
      type: Boolean,
      required: true
    },
    streamUpdateKey: {
      type: Number,
      required: true
    },
    // 添加 streamQuality prop 来接收来自父组件的数据
    streamQuality: {
      type: Object,
      default: () => ({
        default: 'medium',
        frontDoor: 'medium',
        backDoor: 'medium',
        garden: 'medium'
      })
    },
    // 添加当前方向信息的prop
    currentDirection: {
      type: Object,
      default: () => ({ x: 0, y: 0 })
    }
  },
  emits: ['change-stream-quality'],
  data() {
    return {
      qualityOptions: [
        { value: 'high', label: '主码流', description: '高清晰度' },
        { value: 'low', label: '子码流', description: '低清晰度' }
      ]
    }
  },
  computed: {
    isReversing() {
      // 根据当前方向判断是否处于倒车状态
      // 当y轴方向为正时（向后），认为是倒车状态
      return this.currentDirection && this.currentDirection.y > 0;
    }
  },
  methods: {
    onChangeStreamQuality(streamType, quality) {
      this.$emit('change-stream-quality', streamType, quality);
    },
    // 根据当前方向和摄像头类型确定码流质量
    getCurrentStreamQuality(streamType) {
      // 如果当前方向是向前 (y < 0)，则主视角为主码流，其他为子码流
      if (this.currentDirection.y < 0) { // 向前
        if (streamType === 'default') { // 主视角
          return 'high'; // 主码流
        } else { // 其他视角
          return 'low'; // 子码流
        }
      } 
      // 如果当前方向是向后 (y > 0)，则前视角为主码流，其他为子码流
      else if (this.currentDirection.y > 0) { // 向后
        if (streamType === 'frontDoor') { // 前视角
          return 'high'; // 主码流
        } else { // 其他视角
          return 'low'; // 子码流
        }
      }
      // 如果没有移动（静止状态）或横向移动，主视角为主码流，其他为子码流
      else { // 静止或横向移动
        if (streamType === 'default') { // 主视角
          return 'high'; // 主码流
        } else { // 其他视角
          return 'low'; // 子码流
        }
      }
    },
    getStreamUrl(stream, quality) {
      if (!stream) {
        return '';
      }
      
      let videoUrl = stream.video || '';
      
      // 根据质量级别调整URL中的通道号
      // 保持通道号的前缀（第一个数字）不变，只修改后缀（后两位）表示码流类型
      // 例如：101(主码流), 102(子码流); 201(主码流), 202(子码流)
      if (videoUrl && quality) {
        // 匹配通道号模式 /Streaming/Channels/XXX
        const channelPattern = /(\/Streaming\/Channels\/)(\d{3})/;
        if (channelPattern.test(videoUrl)) {
          // 提取原始通道号
          const match = videoUrl.match(channelPattern);
          const originalChannel = match[2];
          // 提取通道前缀（第一个数字）
          const channelPrefix = originalChannel.charAt(0);
          // 根据质量级别确定新的后缀
          let newSuffix = '01'; // 默认主码流
          
          if (quality === 'low') {
            newSuffix = '02'; // 子码流
          }
          
          // 构建新的通道号，保持前缀不变
          const newChannel = channelPrefix + newSuffix;
          
          // 替换通道号
          videoUrl = videoUrl.replace(channelPattern, `$1${newChannel}`);
        }
      }
      
      if (videoUrl) {
        return {
          video: videoUrl,
          audio: stream.audio
        }
      }
      
      return videoUrl || '';
    },
    getStreamOptions(stream) {
      if (!stream) {
        return 'rtptransport=tcp&timeout=60';
      }
      return stream.options || 'rtptransport=tcp&timeout=60'
    }
  }
}
</script>

<style scoped>
.center1 {
  grid-column: 3;
  grid-row: 2 / span 1;
  background-color: #000;
  border-radius: 12px;
  border: 1px solid var(--border-color);
  overflow: hidden;
  position: relative;
  display: flex;
  flex-direction: column;
}

.video-node {
  position: absolute;
  top: 20px;
  left: 20px;
  background-color: rgba(0, 0, 0, 0.5);
  color: white;
  padding: 8px 15px;
  border-radius: 8px;
  font-size: 22px;
  z-index: 10;
  border: none;
}

.video-container {
  background-color: transparent;
  border-radius: 8px;
  overflow: hidden;
  position: relative;
  height: 100%;
  margin: 0;
  padding: 0;
  border: none;
}

.right1 {
  grid-column: 4;
  grid-row: 2;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 10px;
  padding: 0;
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 10px;
  background-color: var(--card-bg);
}

/* 视频监控窗口样式 - 第一行单个窗口 */
.video-window-large {
  height: 520px;
  border-radius: 12px;
  overflow: hidden;
  position: relative;
  border: 1px solid rgba(42, 54, 85, 0.5);
}

/* 视频监控窗口样式 - 第二行两个小窗口 */
.video-window-small {
  height: 385px;
  width: calc(50% - 5px);
  border-radius: 12px;
  overflow: hidden;
  position: relative;
  border: 1px solid rgba(42, 54, 85, 0.5);
}

/* 第二行两个小窗口容器 */
.video-small-container {
  display: flex;
  justify-content: space-between;
  gap: 10px;
}

/* 视频窗口标题 - 去掉框线 */
.video-window-title {
  position: absolute;
  top: 15px;
  left: 15px;
  font-size: 20px;
  color: var(--primary-color);
  z-index: 2;
  background-color: rgba(0, 0, 0, 0.5);
  padding: 5px 10px;
  border-radius: 5px;
  border: none;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 码流质量选择器样式 */
.quality-selector {
  margin-left: 10px;
}

.quality-select {
  background-color: #2a334d;
  color: white;
  border: 1px solid var(--primary-color);
  border-radius: 4px;
  padding: 4px 8px;
  font-size: 14px;
  cursor: pointer;
}

.quality-select:hover {
  background-color: #3a4766;
}

.quality-select option {
  background-color: #1a2238;
  color: white;
}
</style>