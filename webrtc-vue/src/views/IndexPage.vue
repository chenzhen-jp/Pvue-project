·<template>
  <div id="app">
    <div class="container" :class="isGlobalView ? 'global-view-mode' : 'normal-view-mode'">
      <!-- 顶部标题栏组件 -->
      <HeaderSection
        :current-time="currentTime"
        :is-global-view="isGlobalView"
        @switch-to-single="switchToSingleControl"
        @switch-to-global="switchToGlobal"
      />

      <!-- 正常视图内容 -->
      <template v-if="!isGlobalView">
        <!-- 设备列表组件 -->
        <DeviceListSection
          :devices="enhancedDevices"
          :selected-device-id="selectedDeviceId"
          @select-device="selectDevice"
        />

        <!-- 设备状态和报警信息组件 -->
        <!-- 设备状态和报警信息组件 -->
        <StatusAlertSection :key="keyForStatusAlert" />

        <!-- 障碍监测组件 -->
        <ObstacleDetectionSection :key="keyForObstacleDetection" :current-device-id="selectedDeviceId" />

        <!-- 视频流组件 -->
        <VideoStreamSection
          :selected-device-id="selectedDeviceId"
          :default-stream="defaultStream"
          :front-door-stream="frontDoorStream"
          :back-door-stream="backDoorStream"
          :garden-stream="gardenStream"
          :setup-available-streams="setupAvailableStreams"
          :show-main-stream="showMainStream"
          :show-side-streams="showSideStreams"
          :stream-update-key="streamUpdateKey"
          :stream-quality="streamQuality"
          :current-direction="currentDirection"
          @change-stream-quality="changeStreamQuality"
        />

        <!-- 控制组件 -->
        <ControlSection
            :operation-hint="operationHint"
            :driving-mode="drivingMode"
            :control-mode="controlMode"
            :battery-range="batteryRange"
            :speed="speed"
            :steering-position="steeringPosition"
            :workflow-step="workflowStep"
            :has-control="hasControl"
            :is-emergency-stopped="isEmergencyStopped"
            :emergency-stop-opacity="emergencyStopOpacity"
            :release-emergency-opacity="releaseEmergencyOpacity"
            :is-toggling-control="isTogglingControl"
            :current-device-status="currentDeviceStatus"
            @switch-driving-mode="switchDrivingMode"
            @switch-control-mode="switchControlMode"
            @trigger-emergency-stop="triggerEmergencyStop"
            @release-emergency-stop="releaseEmergencyStop"
            @toggle-control="toggleControl"
            @steering-move="handleSteeringMove"
          />

        <!-- 地图组件 -->
        <mapview :local-region="localRegionConfig" :device-locations="devicePositions" :selected-device-id="selectedDeviceId" ref="mapviewRef" />

        <!-- 隐藏的div用于存储当前方向盘状态 -->
        <div style="display: none;">
          <div ref="steeringState"></div>
        </div>


      </template>
      
      <!-- 全局视图内容 - 只显示全局地图 -->
      <template v-if="isGlobalView">
        <!-- 全局地图视图覆盖整个内容区域 -->
        <div class="global-map-area">
          <div class="global-map-content">
            <div class="global-device-stats-overlay">
              设备总数: <span class="stats-number">{{ globalStats.total }}</span> |
              作业中: <span class="stats-number">{{ globalStats.working }}</span> |
              待命: <span class="stats-number">{{ globalStats.standby }}</span> |
              维修: <span class="stats-number">{{ globalStats.maintenance }}</span>
            </div>
            <GlobalMapView :globalDevices="globalDevices" :selectedDeviceId="selectedDeviceId" />
          </div>
        </div>
        
        <!-- 所有其他组件都被隐藏 -->
      </template>
      

    </div>
  </div>
</template>

<script>
// 导入组件
import HeaderSection from '@/components/HeaderSection.vue'
import ControlSection from '@/components/ControlSection.vue'
import StatusAlertSection from '@/components/StatusAlertSection.vue'
import ObstacleDetectionSection from '@/components/ObstacleDetectionSection.vue'
import VideoStreamSection from '@/components/VideoStreamSection.vue'
import mapview from '@/components/mapview.vue'
import GlobalMapView from '@/components/GlobalMapView.vue'
import DeviceListSection from '@/components/DeviceListSection.vue'

// 导入服务和状态管理
import websocketService from '@/services/websocket-service';
import deviceDataManager from '@/services/device-data-manager';  // 导入统一数据管理器
import DeviceControlLogic from '@/services/device-control-logic';
import FRONTEND_CONFIG from '@/config/frontend-config.js';
import appConfig from '@/config/app-config.js';  // 导入应用配置
import RemoteCtrlApiClient from '@/services/remote-ctrl-api-client';  // 添加API客户端导入

// 导入固定设备状态配置
import { FIXED_DEVICE_STATUS_FIELDS } from '@/config/device-status-config';

// 已通过 appConfig 导入所需配置

// 辅助函数：将报警位转换为报警信息数组
function convertAlarmBitsToAlerts(backendState) {
  if (!backendState) return [];
  
  const alarms = [];
  
  // 处理alarm_info1 (低16位报警信息)
  if (backendState.alarm_info1 !== undefined && backendState.alarm_info1 !== 0) {
    for (let i = 0; i < 16; i++) {
      if ((backendState.alarm_info1 >> i) & 1) {
        alarms.push({
          id: i + 1,
          name: `报警${i + 1}`,
          value: `报警${i + 1}触发`,
          severity: 'error'
        });
      }
    }
  }
  
  // 处理 alarm_info2 (高 16 位报警信息)
  if(backendState.alarm_info2 !== undefined && backendState.alarm_info2 !== 0) {
    for(let i= 0; i < 16; i++) {
      if ((backendState.alarm_info2 >> i) & 1) {
        alarms.push({
          id: i + 17,
          name: `报警${i + 17}`,
          value: `报警${i + 17}触发`,
          severity: 'warning'
        });
      }
    }
  }
  
  // 检查是否有Sys_error_status字段
  if (backendState.Sys_error_status === 1) {
    alarms.push({
      id: 'sys_error',
      name: '系统错误',
      value: '系统错误状态',
      severity: 'error'
    });
  }
  
  // 检查是否有其他报警相关字段
  if (backendState.plc_driving_err === 1) {
    alarms.push({
      id: 'plc_driving_err',
      name: 'PLC异常',
      value: 'PLC异常状态',
      severity: 'error'
    });
  }
  
  // 如果没有任何报警位被设置，返回空数组
  return alarms;
}

export default {
  name: 'App',
  components: {
    HeaderSection,
    ControlSection,
    StatusAlertSection,
    ObstacleDetectionSection,
    VideoStreamSection,
    mapview,
    GlobalMapView,
    DeviceListSection,

  },

  data() {
    return {
      // 定时器ID，用于在组件卸载时清理
      timeUpdateInterval: null,
      gaugesUpdateInterval: null,
      steeringUpdateInterval: null,
      statusIndicatorsUpdateInterval: null,
      networkStatusUpdateInterval: null,
      globalDeviceUpdateInterval: null,
      globalDeviceMovementInterval: null,
      deviceDataRefreshInterval: null,
      // 组件销毁状态
      isComponentDestroyed: false,
      currentTime: '2023年10月26日 星期四 14:30:45',
      isGlobalView: false,
      selectedDeviceId: parseInt(localStorage.getItem('selectedDeviceId')) || 1, // 从localStorage获取上次选中的设备ID，否则默认为1
      devices: [], // 设备列表初始化为空数组
      deviceStatus: FIXED_DEVICE_STATUS_FIELDS, // 修改为固定字段数据
      alerts: [], // 报警信息初始化为空数组
      operationHint: '系统运行正常，请保持安全驾驶',
      drivingMode: 'normal',
      controlMode: 'auto',
      batteryRange: 78,
      speed: 18,
      steeringPosition: { x: '50%', y: '50%' },
      workflowStep: 1,
      hasControl: false,
      isEmergencyStopped: false,
      emergencyStopOpacity: 1,
      releaseEmergencyOpacity: 0.7,
      // WebSocket相关数据
      receivedDataList: [], // 接收的数据列表
      reconnectInterval: 5000, // 重连间隔（毫秒）
      currentDeviceId: null, // 当前连接的设备ID
      // 从统一数据管理器获取的数据
      currentDeviceStatus: {},
      currentAlerts: [],
      currentConnectionStatus: {
        isConnected: false,
        zmqConnected: false,
        imageConnected: false
      },
      // 用于强制组件刷新的键值
      keyForStatusAlert: Date.now(),
      keyForObstacleDetection: Date.now(),
      // 用于取消订阅的函数
      unsubscribeStatus: null,
      unsubscribeAlerts: null,
      unsubscribeConnection: null,
      globalStats: {
        total: 0,
        working: 0,
        standby: 0,
        maintenance: 0
      },
      globalDevices: [
        { id: 1, name: '运输车1号', status: '作业中', process: '行外行驶', longitude: 87.612, latitude: 44.601 },
        { id: 2, name: '运输车2号', status: '待命中', process: '等待指令', longitude: 87.614, latitude: 44.602 },
        { id: 3, name: '运输车3号', status: '作业中', process: '物料装载', longitude: 87.616, latitude: 44.603 },
        { id: 4, name: '挖掘机1号', status: '维修中', process: '设备检修', longitude: 87.617, latitude: 44.604 },
        { id: 5, name: '挖掘机2号', status: '作业中', process: '土方开挖', longitude: 87.618, latitude: 44.605 },
        { id: 6, name: '推土机1号', status: '作业中', process: '场地平整', longitude: 87.613, latitude: 44.602 },
        { id: 7, name: '运输车4号', status: '作业中', process: '物料运输', longitude: 87.615, latitude: 44.604 },
        { id: 8, name: '装载机1号', status: '作业中', process: '装车作业', longitude: 87.619, latitude: 44.603 }
      ], // 全局设备列表，默认使用模拟数据
      setupAvailableStreams: [], // 从setup函数同步的流列表
      showMainStream: true,  // 控制主视频流显示
      showSideStreams: true, // 控制侧边视频流显示
      streamUpdateKey: 0,    // 用于强制更新视频流的键
      loadedStreams: {}, // 记录已加载的设备视频流
      streamUpdateTimeout: null, // 视频流更新防抖定时器
      streamQuality: { // 视频流质量设置
        default: 'medium',
        frontDoor: 'medium',
        backDoor: 'medium',
        garden: 'medium'
      },

      // 业务逻辑实例
      deviceControlLogic: null,
      // 监控定时器
      deviceMonitorInterval: null,
      // 海康威视摄像头配置
      hikvisionCameraConfig: {
        rtspUrl: appConfig.webrtc.url || 'http://localhost:9000',
        webRtcServerUrl: appConfig.webrtc.url || 'http://localhost:9000'
      },
        
      // 局部区域配置
      localRegionConfig: {
        enabled: true, // 启用局部区域模式
        center: {       // 区域中心点
          longitude: 87.6157, // 与GlobalMapView相同的区域中心点
          latitude: 44.6033,
          height: 50000  // 高度
        },
        bounds: {       // 区域边界
          west: 87.61151193334942,
          south: 44.60041287697412,
          east: 87.61988798888761,
          north: 44.606265725047834
        },
        url: "/data_map2/{z}/{x}/{y}.png", // 使用与GlobalMapView相同的局部地图瓦片地址
        minZoom: 0,
        maxZoom: 22
      },
        

        
        // 地图组件引用
        mapviewRef: null,
        // 设备位置信息
        devicePositions: [
          { id: 1, name: '运输车1号', position: { longitude: 87.612, latitude: 44.601, height: 0 }, hasAlarm: true, hasWarning: false },  // 设备1有错误级别报警
          { id: 2, name: '运输车2号', position: { longitude: 87.614, latitude: 44.602, height: 0 }, hasAlarm: false, hasWarning: true }, // 设备2有警告级别报警
          { id: 3, name: '挖掘机1号', position: { longitude: 87.616, latitude: 44.603, height: 0 }, hasAlarm: false, hasWarning: true }, // 挖掘机有警告
          { id: 4, name: '推土机1号', position: { longitude: 87.617, latitude: 44.604, height: 0 }, hasAlarm: false, hasWarning: false } // 推土机正常
        ],
        // 后端状态信息
        currentBackendState: {},
        // 设备连接状态
        isDeviceConnected: false,
        // 当前方向信息
        currentDirection: { x: 0, y: 0 },
        // 方向盘控制节流时间戳
        lastSteeringCommand: 0,
        lastSteeringUpdate: 0,
        
        // 控制权切换防重复机制
        isTogglingControl: false,
        toggleControlLock: false,

    }
  },
  computed: {

    
    // 从store获取状态
    storeDeviceStatus() {
      return this.$store.getters.currentDeviceStatus;
    },
    storeTelemetry() {
      return this.$store.getters.currentDeviceTelemetry;
    },
    
    // 增强设备列表，包含状态信息
    enhancedDevices() {
      if (!this.devices) return [];
      
      return this.devices.map(device => {
        let deviceAlerts = [];
        
        // 检查当前设备是否是选中的设备，如果是，就使用当前选中设备的报警信息
        if (device.id === this.selectedDeviceId && this.currentBackendState) {
          // 使用当前选中设备的真实报警信息
          // 如果有格式化的报警信息，直接使用
          if (this.alerts && this.alerts.length > 0) {
            deviceAlerts = this.alerts;
          } else {
            // 否则使用后端状态数据转换报警信息
            deviceAlerts = convertAlarmBitsToAlerts(this.currentBackendState);
          }
        } else {
          // 对于非当前选中的设备，暂时使用空数组
          deviceAlerts = [];
        }
        
        // 检查是否有真实报警信息（错误级别）
        const hasRealAlerts = deviceAlerts && deviceAlerts.length > 0 && 
                             deviceAlerts.some(alert => 
                               alert && 
                               alert.severity === 'error'
                             );
        
        // 检查是否有警告级别的报警信息（黄色）
        const hasWarnings = deviceAlerts && deviceAlerts.length > 0 && 
                           deviceAlerts.some(alert => 
                             alert && 
                             alert.severity === 'warning'
                           );

        // 检查设备是否被选中（反映在小圆点上）
        const isConnected = this.selectedDeviceId === device.id;
        
        // 检查设备是否连接（使用连接状态）
        const isDeviceConnected = isConnected && this.isDeviceConnected;

        return {
          ...device,
          connected: isDeviceConnected,  // 当前设备连接状态
          hasAlarm: hasRealAlerts,  // 是否有错误级别报警
          hasWarning: hasWarnings   // 是否有警告级别报警
        };
      });
    },
    

    
    // 获取当前选中设备的报警信息
    getCurrentDeviceAlerts() {
      if (!this.selectedDeviceId) {
        return [];
      }
      
      // 优先使用从API获取的真实报警信息
      if (this.alerts && this.alerts.length > 0) {
        return this.alerts;
      }
      
      // 如果没有格式化的报警信息，但有后端状态数据，转换报警位为报警信息
      if (this.currentBackendState) {
        return convertAlarmBitsToAlerts(this.currentBackendState);
      }
      
      // 作为最后的备选，返回空数组
      return [];
    },
    
    // 特定流计算属性
    
    // 特定流计算属性
    defaultStream() {
      if (!this.setupAvailableStreams || this.setupAvailableStreams.length === 0) return null;
      
      // 优先查找包含当前设备名称和'默认流'、'主视'或'主摄像头'的流，但排除前门、后门、花园摄像头
      let targetStream = this.setupAvailableStreams.find(stream => 
        stream.title.includes(this.devices.find(d => d.id === this.selectedDeviceId)?.name || '') && 
        (stream.title.includes('默认流') || stream.title.includes('主视') || stream.title.includes('主摄像头')) &&
        !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('花园摄像头'))
      );
      
      // 如果没找到，尝试查找设备ID相关的流
      if (!targetStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          stream.id.includes(this.selectedDeviceId.toString()) && 
          (stream.title.includes('默认流') || stream.title.includes('主视') || stream.title.includes('主摄像头')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('花园摄像头'))
        );
      }
      
      // 如果还是没找到，返回第一个匹配的流
      if (!targetStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          (stream.title.includes('默认流') || stream.title.includes('主视') || stream.title.includes('主摄像头')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('花园摄像头'))
        );
      }
      
      return targetStream;
    },
    frontDoorStream() {
      if (!this.setupAvailableStreams || this.setupAvailableStreams.length === 0) return null;
      
      // 优先查找包含当前设备名称和'前门摄像头'或'前视'的流
      let targetStream = this.setupAvailableStreams.find(stream => 
        stream.title.includes(this.devices.find(d => d.id === this.selectedDeviceId)?.name || '') && 
        (stream.title.includes('前门摄像头') || stream.title.includes('前视') || stream.title.includes('前进'))
      );
      
      // 如果没找到，尝试查找设备ID相关的流
      if (!targetStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          stream.id.includes(this.selectedDeviceId.toString()) && 
          (stream.title.includes('前门摄像头') || stream.title.includes('前视') || stream.title.includes('前进'))
        );
      }
      
      // 如果还是没找到，返回第一个前门摄像头流
      if (!targetStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          stream.title.includes('前门摄像头') || stream.title.includes('前视') || stream.title.includes('前进')
        );
      }
      
      // 确保不与默认流相同
      if (targetStream && this.defaultStream && targetStream.id === this.defaultStream.id) {
        // 如果与默认流相同，找下一个可用的不同流
        const availableStream = this.setupAvailableStreams.find(stream => 
          stream.id !== this.defaultStream.id &&
          (stream.title.includes('前门摄像头') || stream.title.includes('前视') || stream.title.includes('前进'))
        );
        targetStream = availableStream;
      }
      
      // 如果仍然没有找到不同的流，尝试找一个与默认流不同的任意流
      if (!targetStream && this.defaultStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          stream.id !== this.defaultStream.id
        );
      }
      
      return targetStream;
    },
    backDoorStream() {
      if (!this.setupAvailableStreams || this.setupAvailableStreams.length === 0) return null;
      
      // 优先查找包含当前设备名称和'后门摄像头'、'后视'或'后退'的流
      let targetStream = this.setupAvailableStreams.find(stream => 
        stream.title.includes(this.devices.find(d => d.id === this.selectedDeviceId)?.name || '') && 
        (stream.title.includes('后门摄像头') || stream.title.includes('后视') || stream.title.includes('后退')) &&
        !(stream.title.includes('前门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视') || stream.title.includes('花园摄像头'))
      );
      
      // 如果没找到，尝试查找设备ID相关的流
      if (!targetStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          stream.id.includes(this.selectedDeviceId.toString()) && 
          (stream.title.includes('后门摄像头') || stream.title.includes('后视') || stream.title.includes('后退')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视') || stream.title.includes('花园摄像头'))
        );
      }
      
      // 如果还是没找到，返回第一个后门摄像头流
      if (!targetStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          (stream.title.includes('后门摄像头') || stream.title.includes('后视') || stream.title.includes('后退')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视') || stream.title.includes('花园摄像头'))
        );
      }
      
      // 确保不与默认流或前门流相同
      if (targetStream && this.defaultStream && targetStream.id === this.defaultStream.id) {
        const availableStream = this.setupAvailableStreams.find(stream => 
          stream.id !== this.defaultStream.id &&
          (stream.title.includes('后门摄像头') || stream.title.includes('后视') || stream.title.includes('后退')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视') || stream.title.includes('花园摄像头'))
        );
        targetStream = availableStream;
      }
      
      if (targetStream && this.frontDoorStream && targetStream.id === this.frontDoorStream.id) {
        const availableStream = this.setupAvailableStreams.find(stream => 
          stream.id !== this.defaultStream.id &&
          stream.id !== this.frontDoorStream.id &&
          (stream.title.includes('后门摄像头') || stream.title.includes('后视') || stream.title.includes('后退')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视') || stream.title.includes('花园摄像头'))
        );
        targetStream = availableStream;
      }
      
      return targetStream;
    },
    gardenStream() {
      if (!this.setupAvailableStreams || this.setupAvailableStreams.length === 0) return null;
      
      // 优先查找包含当前设备名称和'花园摄像头'、'侧视'或'左视'的流
      let targetStream = this.setupAvailableStreams.find(stream => 
        stream.title.includes(this.devices.find(d => d.id === this.selectedDeviceId)?.name || '') && 
        (stream.title.includes('花园摄像头') || stream.title.includes('侧视') || stream.title.includes('左视')) &&
        !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视'))
      );
      
      // 如果没找到，尝试查找设备ID相关的流
      if (!targetStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          stream.id.includes(this.selectedDeviceId.toString()) && 
          (stream.title.includes('花园摄像头') || stream.title.includes('侧视') || stream.title.includes('左视')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视'))
        );
      }
      
      // 如果还是没找到，返回第一个匹配的流
      if (!targetStream) {
        targetStream = this.setupAvailableStreams.find(stream => 
          (stream.title.includes('花园摄像头') || stream.title.includes('侧视') || stream.title.includes('左视')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视'))
        );
      }
      
      // 确保不与其他流相同
      if (targetStream && this.defaultStream && targetStream.id === this.defaultStream.id) {
        const availableStream = this.setupAvailableStreams.find(stream => 
          stream.id !== this.defaultStream.id &&
          (stream.title.includes('花园摄像头') || stream.title.includes('侧视') || stream.title.includes('左视')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视'))
        );
        targetStream = availableStream;
      }
      
      if (targetStream && this.frontDoorStream && targetStream.id === this.frontDoorStream.id) {
        const availableStream = this.setupAvailableStreams.find(stream => 
          stream.id !== this.defaultStream.id &&
          stream.id !== this.frontDoorStream.id &&
          (stream.title.includes('花园摄像头') || stream.title.includes('侧视') || stream.title.includes('左视')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视'))
        );
        targetStream = availableStream;
      }
      
      if (targetStream && this.backDoorStream && targetStream.id === this.backDoorStream.id) {
        const availableStream = this.setupAvailableStreams.find(stream => 
          stream.id !== this.defaultStream.id &&
          stream.id !== this.frontDoorStream.id &&
          stream.id !== this.backDoorStream.id &&
          (stream.title.includes('花园摄像头') || stream.title.includes('侧视') || stream.title.includes('左视')) &&
          !(stream.title.includes('前门摄像头') || stream.title.includes('后门摄像头') || stream.title.includes('默认流') || stream.title.includes('主视'))
        );
        targetStream = availableStream;
      }
      
      return targetStream;
    }
  },
  mounted() {
      // 初始化业务逻辑
      this.deviceControlLogic = new DeviceControlLogic(this.$store, null, websocketService);
      
      // 设置状态更新回调 - 但不直接更新data，而是通过统一的方法更新
      this.deviceControlLogic.onStatusUpdate = (statusData) => {
        // 通过统一的方法处理状态更新，避免重复处理
        this.updateDeviceStatusFromMiddleware(statusData);
      };
      
      this.deviceControlLogic.onTelemetryUpdate = (telemetryData) => {
        this.updateTelemetryFromMiddleware(telemetryData);
      };
      
      this.deviceControlLogic.onAlertUpdate = (alertData) => {
        this.updateAlertsFromMiddleware(alertData);
      };
      
      this.deviceControlLogic.onPositionUpdate = (positionData) => {
        // 更新设备位置数据
        const updatedPositions = this.devicePositions.map(pos => {
          if (pos.id === positionData.deviceIp) {
            return {
              ...pos,
              position: positionData.position || pos.position
            };
          }
          return pos;
        });
        this.devicePositions = updatedPositions;
      };
      
      this.deviceControlLogic.onBatteryUpdate = (batteryLevel) => {
        this.batteryRange = batteryLevel;
      };
      
      this.deviceControlLogic.onSpeedUpdate = (speed) => {
        this.speed = speed;
      };

      // 订阅统一数据管理器的数据更新
      this.unsubscribeStatus = deviceDataManager.subscribeToStatus((status, connectionStatus) => {
        this.currentDeviceStatus = status;
        this.currentConnectionStatus = connectionStatus;
        // 更新组件中的状态数据
        this.deviceStatus = this.formatDeviceStatusForDisplay(status);
      });
      
      this.unsubscribeAlerts = deviceDataManager.subscribeToAlerts((alerts) => {
        this.currentAlerts = alerts;
        this.alerts = alerts;
      });
      
      this.unsubscribeConnection = deviceDataManager.subscribeToConnectionStatus((connectionStatus) => {
        this.currentConnectionStatus = connectionStatus;
        this.isDeviceConnected = connectionStatus.isConnected;
      });

      this.$nextTick(async () => {
        // 先设置当前设备ID，然后再执行其他操作
        await this.deviceControlLogic.selectDevice(this.selectedDeviceId);
        
        // 先连接设备，确保连接建立后再获取状态
        this.currentDeviceId = this.selectedDeviceId;
        // 保存当前设备ID到localStorage，确保刷新后能恢复
        localStorage.setItem('selectedDeviceId', this.selectedDeviceId);
        
        // 在连接 WebSocket 之前，先验证 API 接口是否正常并尝试连接设备
        try {
          // 尝试连接到设备 - 使用设备名称格式
          const standardDeviceId = this.convertToDeviceNameFormat(String(this.selectedDeviceId));
          const connectResult = await RemoteCtrlApiClient.connectDevice(standardDeviceId);
          if (connectResult && connectResult.status === "success") {
            console.log('设备连接成功');
            this.isDeviceConnected = true;
          } else {
            console.warn('设备连接失败:', connectResult);
            this.isDeviceConnected = false;
          }
        } catch (connectError) {
          console.error('设备连接失败:', connectError.message);
          this.isDeviceConnected = false;
        }
        
        // 通知后端连接选中的设备，管理 ZMQ 连接
        try {
          const standardDeviceId = this.convertToDeviceNameFormat(String(this.selectedDeviceId));
          const selectResult = await RemoteCtrlApiClient.selectDevice(standardDeviceId);
          console.log('设备选择成功:', selectResult);
        } catch (selectError) {
          console.error('设备选择失败:', selectError);
        }
        
        // 使用统一数据管理器连接到设备
        deviceDataManager.connectToDevice(this.selectedDeviceId);
        
        // 等待WebSocket连接建立后再加载数据
        await this.waitForConnection();
        
        // 等待连接建立后再加载数据
        await this.loadDeviceData();
        await this.loadDeviceStatus(); // 加载设备状态数据
        await this.loadGlobalDeviceData();
        
        // 加载设备位置数据
        await this.loadDevicePositions();
        
        // 从setup同步流配置
        this.syncStreamConfig();
      });

      // 初始化时间更新
      this.updateTime();
      this.timeUpdateInterval = setInterval(this.updateTime, 1000);

      // 初始化方向舵更新
      this.steeringUpdateInterval = setInterval(this.updateSteering, 3000);

      // 初始化全局设备更新
      this.globalDeviceUpdateInterval = setInterval(this.updateGlobalDeviceStatus, 15000);

      // 定期刷新设备数据，防止数据陈旧
      this.deviceDataRefreshInterval = setInterval(async () => {
        if (this.isGlobalView) {
          await this.loadGlobalDeviceData();
          // 在全局视图中，刷新所有设备的位置数据
          // 设备位置通过WebSocket实时获取，无需定期重新加载
          this.loadDevicePositions();
        } else {
          await this.loadDeviceData();
          // 在普通视图中，只刷新当前设备的位置数据
          // 设备状态和位置通过WebSocket实时获取，无需定期重新加载
          this.loadDevicePositions();
        }
      }, 30000); // 每30秒刷新一次设备数据

      // 开始监控当前设备
      this.startDeviceMonitoring();
          
      // 添加WebSocket状态变更日志记录
      this.initWebSocketLogging();
      
      // 确保在组件挂载后，当前设备ID被正确设置到设备控制逻辑中
      this.$nextTick(() => {
        if (this.deviceControlLogic && this.selectedDeviceId) {
          this.deviceControlLogic.setCurrentDevice(this.selectedDeviceId);
        }
      });

    },
    beforeUnmount() {
      // 停止监控
      this.stopDeviceMonitoring();

      // 组件卸载前断开WebSocket连接
      this.disconnectWebSocket();
      
      // 取消订阅统一数据管理器
      if (this.unsubscribeStatus) {
        this.unsubscribeStatus();
      }
      if (this.unsubscribeAlerts) {
        this.unsubscribeAlerts();
      }
      if (this.unsubscribeConnection) {
        this.unsubscribeConnection();
      }
      
      // 清理方向盘操作状态
      this.isHandlingSteering = false;
      this.lastSteeringUpdate = 0;
      
      // 清除所有定时器
      if (this.timeUpdateInterval) {
        clearInterval(this.timeUpdateInterval);
        this.timeUpdateInterval = null;
      }
      if (this.gaugesUpdateInterval) {
        clearInterval(this.gaugesUpdateInterval);
        this.gaugesUpdateInterval = null;
      }
      if (this.steeringUpdateInterval) {
        clearInterval(this.steeringUpdateInterval);
        this.steeringUpdateInterval = null;
      }
      if (this.statusIndicatorsUpdateInterval) {
        clearInterval(this.statusIndicatorsUpdateInterval);
        this.statusIndicatorsUpdateInterval = null;
      }
      if (this.networkStatusUpdateInterval) {
        clearInterval(this.networkStatusUpdateInterval);
        this.networkStatusUpdateInterval = null;
      }
      if (this.globalDeviceUpdateInterval) {
        clearInterval(this.globalDeviceUpdateInterval);
        this.globalDeviceUpdateInterval = null;
      }
      if (this.globalDeviceMovementInterval) {
        clearInterval(this.globalDeviceMovementInterval);
        this.globalDeviceMovementInterval = null;
      }
      if (this.deviceDataRefreshInterval) {
        clearInterval(this.deviceDataRefreshInterval);
        this.deviceDataRefreshInterval = null;
      }
      if (this.websocketStatsInterval) {
        clearInterval(this.websocketStatsInterval);
        this.websocketStatsInterval = null;
      }
      
      // 清理防抖定时器
      if (this.streamUpdateTimeout) {
        clearTimeout(this.streamUpdateTimeout);
        this.streamUpdateTimeout = null;
      }
      
      // 标记组件已销毁
      this.isComponentDestroyed = true;
    },
    
    // 页面可见性变化时重新加载数据
    activated() {
      console.log('页面激活，重新加载数据');
      this.refreshDataAfterReload();
    },
    
    watch: {
      // 监控currentDeviceStatus变化
      currentDeviceStatus: {
        handler(newVal, oldVal) {
          console.log('👀 IndexPage currentDeviceStatus 变化:', {
            oldValue: oldVal,
            newValue: newVal,
            control_mode: newVal?.control_mode
          });
        },
        deep: true
      },

      // 监听store中的状态变化
      storeDeviceStatus: {
        handler(newStatus) {
          if (newStatus) {
            this.deviceStatus = newStatus;
          }
        },
        deep: true
      },
      storeTelemetry: {
        handler(newTelemetry) {
          if (newTelemetry) {
            this.batteryRange = newTelemetry.battery_range || this.batteryRange;
            this.speed = newTelemetry.speed || this.speed;
            this.steeringPosition = newTelemetry.steering_position || this.steeringPosition;
          }
        },
        deep: true
      },
      // 监听控制状态变化
      '$store.state.controlState': {
        handler(newControlState) {
          this.hasControl = newControlState.hasControl;
          this.isEmergencyStopped = newControlState.isEmergencyStopped;
          this.drivingMode = newControlState.drivingMode;
          this.controlMode = newControlState.controlMode;
        },
        deep: true
      },
      // 监听设备位置变化，更新地图上的设备标记
      devicePositions: {
        handler(newPositions) {
          // 确保组件仍然存在且未被卸载
          if (this.mapviewRef && this.mapviewRef.handleDeviceLocationChange && !this.isComponentDestroyed) {
            // 使用 nextTick 确保DOM更新后再执行
            this.$nextTick(() => {
              if (this.mapviewRef && this.mapviewRef.handleDeviceLocationChange && !this.isComponentDestroyed) {
                // 调用地图组件的处理函数来更新设备位置
                this.mapviewRef.handleDeviceLocationChange();
              }
            });
          }
        },
        deep: true
      },
      // 监听选中设备ID变化，切换地图视角到该设备位置
      selectedDeviceId: {
        handler(newDeviceId, oldDeviceId) {
          // 如果设备ID发生变化，连接到新设备
          if (newDeviceId !== oldDeviceId) {
            this.connectToDevice(newDeviceId);
          }
          
          // 确保组件仍然存在且未被卸载
          if (this.mapviewRef && this.mapviewRef.goToDeviceLocations && !this.isComponentDestroyed) {
            // 使用 nextTick 确保DOM更新后再执行
            this.$nextTick(() => {
              if (this.mapviewRef && this.mapviewRef.goToDeviceLocations && !this.isComponentDestroyed) {
                // 延迟执行，确保设备位置数据已更新
                setTimeout(() => {
                  if (this.mapviewRef && this.mapviewRef.goToDeviceLocations && !this.isComponentDestroyed) { // 再次确认组件未被销毁
                    this.mapviewRef.goToDeviceLocations();
                  }
                }, 100);
              }
            });
          }
          
          // 强制更新关键组件的键值，确保它们重新渲染
          // 这有助于确保组件在设备切换时重新初始化
          // 注意：由于connectToDevice和selectDevice方法中也会触发组件刷新，
          // 这里再次触发是为了确保在任何设备ID变化的情况下都刷新组件
          this.keyForStatusAlert = Date.now();
          this.keyForObstacleDetection = Date.now();
          
          // 同时更新视频流组件的key，确保视频流也正确更新
          this.streamUpdateKey = Date.now();
        },
        deep: true
      }
    },
    methods: {




    
    // 将设备ID 转换为标准格式（数字转为设备名）
    convertToDeviceNameFormat(deviceId) {
      const deviceIdStr = String(deviceId);
          
      // 数字 ID 到设备名的映射
      const deviceIdMap = {
        '1': 'truck1',
        '2': 'truck2',
        '3': 'excavator1',
        '4': 'bulldozer1',
        '5': 'loader1'
      };
          
      // 如果是数字 ID，转换为设备名；否则保持原样
      return deviceIdMap[deviceIdStr] || deviceIdStr;
    },
    
    // 切换视频流质量
    changeStreamQuality(streamType, quality) {
      if (this.streamQuality && this.streamQuality[streamType] !== quality) {
        this.streamQuality[streamType] = quality;
        console.log(`切换${streamType}流质量为: ${quality}`);
        // 触发视频流更新
        this.streamUpdateKey++;
      }
    },

    // 获取当前流质量
    getCurrentStreamQuality(streamType) {
      return this.streamQuality && this.streamQuality[streamType] ? this.streamQuality[streamType] : 'medium';
    },
    
    // 页面刷新后重新获取数据
    async refreshDataAfterReload() {
      try {
        console.log('页面刷新后重新获取数据，当前选中设备ID:', this.selectedDeviceId);
        await this.loadDeviceData();
        
        // 确保基于当前选中的设备刷新状态和报警信息
        // 设备状态通过WebSocket实时获取，仅初始化默认状态
        this.loadDeviceStatus();
        
        await this.loadGlobalDeviceData();
        await this.syncStreamConfig();
        
        // 确保视频流配置与当前选中的设备同步
        if (this.selectedDeviceId) {
          await this.syncStreamConfig();
        }
        
        console.log('数据重新加载完成，当前选中设备ID:', this.selectedDeviceId);
      } catch (error) {
        console.error('页面刷新后重新加载数据失败:', error);
      }
    },
    
    // 同步流配置
    async syncStreamConfig() {
      const deviceKey = `device_${this.selectedDeviceId}`;
      
      // 检查是否已加载过此设备的配置
      if (this.loadedStreams[deviceKey]) {
        // 如果已加载过此设备的配置，也需要重新加载，以确保获取最新配置
        console.log(`设备 ${this.selectedDeviceId} 的视频流配置已加载，但仍需重新获取最新配置`);
      }
      
      // 使用配置文件的视频流配置
      try {
        // 从app配置中获取设备视频流配置
        const appConfig = window.appConfig || {};
        const deviceStreams = appConfig.deviceStreams || {};
        
        // 直接返回对应设备的视频流配置
        this.setupAvailableStreams = deviceStreams[this.selectedDeviceId] || deviceStreams[1] || [];
        
        // 更新此设备的配置加载状态
        this.loadedStreams[deviceKey] = true;
        
        console.log(`设备 ${this.selectedDeviceId} 的视频流配置已更新`);
      } catch (error) {
        console.error('获取设备视频流配置失败:', error);
        // 备用：使用默认空配置
        this.setupAvailableStreams = [];
      }
      
      // 延迟加载视频流，避免同时加载造成卡顿
      this.$nextTick(() => {
        setTimeout(() => {
          this.showMainStream = true;
        }, 500); // 稍微延迟主视频流的加载
        
        setTimeout(() => {
          this.showSideStreams = true;
        }, 1000); // 稍微延迟侧边视频流的加载
      });
    },
    
    // 同步流配置
    async syncStreamConfig() {
      const deviceKey = `device_${this.selectedDeviceId}`;
      
      // 检查是否已加载过此设备的配置
      if (this.loadedStreams[deviceKey]) {
        // 如果已加载过此设备的配置，也需要重新加载，以确保获取最新配置
        console.log(`设备 ${this.selectedDeviceId} 的视频流配置已加载，但仍需重新获取最新配置`);
      }
      
      // 从配置文件中获取视频流配置
      try {
        // 从app配置中获取设备视频流配置
        const appConfig = await import('@/config/app-config.js');
        const deviceStreamConfig = appConfig.default?.deviceStreams;
        
        // 直接返回对应设备的视频流配置
        this.setupAvailableStreams = deviceStreamConfig[this.selectedDeviceId] || deviceStreamConfig[1];
        
        // 更新此设备的配置加载状态
        this.loadedStreams[deviceKey] = true;
        
        console.log(`设备 ${this.selectedDeviceId} 的视频流配置已更新`);
      } catch (error) {
        console.error('获取设备视频流配置失败:', error);
        // 备用：从window对象获取配置
        try {
          const deviceStreamConfig = window.appConfig?.deviceStreams;
          this.setupAvailableStreams = deviceStreamConfig?.[this.selectedDeviceId] || deviceStreamConfig?.[1] || [];
        } catch (e) {
          console.error('备用配置加载失败:', e);
          // 最终备用配置
          this.setupAvailableStreams = [];
        }
      }
      
      // 延迟加载视频流，避免同时加载造成卡顿
      this.$nextTick(() => {
        setTimeout(() => {
          this.showMainStream = true;
        }, 500); // 稍微延迟主视频流的加载
        
        setTimeout(() => {
          this.showSideStreams = true;
        }, 1000); // 稍微延迟侧边视频流的加载
      });
    },
    
    // 切换视频流显示状态
    toggleVideoStream(streamType) {
      switch(streamType) {
        case 'main':
          this.showMainStream = !this.showMainStream;
          break;
        case 'side':
          this.showSideStreams = !this.showSideStreams;
          break;
        default:
          this.showMainStream = true;
          this.showSideStreams = true;
      }
      
      // 更新key以强制刷新视频流
      this.streamUpdateKey += 1;
    },
    

    
    // 强制更新视频流
    forceUpdateVideoStreams() {
      // 现在我们不再通过改变key来强制重新渲染，
      // 而是通过更新流URL来触发WebrtcPlayer内部的更新
      this.$nextTick(() => {
        // 只在必要时才触发更新，而不是每次都强制重新渲染
        console.log('触发视频流更新，但不强制重新渲染组件');
      });
    },
    
    updateTime() {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      const now = new Date();
      const year = now.getFullYear();
      const month = now.getMonth() + 1;
      const date = now.getDate();
      const day = now.getDay();
      const hours = now.getHours().toString().padStart(2, '0');
      const minutes = now.getMinutes().toString().padStart(2, '0');
      const seconds = now.getSeconds().toString().padStart(2, '0');

      const days = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];

      const timeString = `${year}年${month}月${date}日 ${days[day]} ${hours}:${minutes}:${seconds}`;
      this.currentTime = timeString;
    },
    switchToSingleControl() {
      this.isGlobalView = false;
      this.operationHint = '已切换到单机控制模式';
    },
    switchToGlobal() {
      this.isGlobalView = true;
      this.updateGlobalStats();
    },

    async selectDevice(deviceId) {
      try {
        // 如果当前有控制权，提示用户释放控制权
        if (this.hasControl) {
          const confirmSwitch = confirm('当前拥有设备控制权，切换设备前需要释放控制权。是否继续？');
          
          if (!confirmSwitch) {
            return; // 用户取消切换
          }

          // 释放当前设备的控制权
          try {
            await this.deviceControlLogic.toggleControl(this.selectedDeviceId, false);
            this.hasControl = false;
            this.operationHint = '已释放当前设备控制权，切换到新设备';
            
            // 如果当前是手动模式，切换回自动模式
            if (this.controlMode === 'manual') {
              try {
                // 自动切换到自动作业模式
                await this.deviceControlLogic.switchControlMode(this.selectedDeviceId, 'auto');
                this.controlMode = 'auto';
              } catch (modeError) {
                console.error('切换控制模式失败:', modeError);
              }
            }
          } catch (controlError) {
            console.error('释放控制权失败:', controlError);
            this.operationHint = '释放控制权失败，无法切换设备';
            return;
          }
        }

        // 如果是切换到不同设备
        if (this.selectedDeviceId !== deviceId) {
          // 更新选中的设备ID
          this.selectedDeviceId = deviceId;
          
          // 重要：同步更新currentDeviceId，确保API调用使用正确的设备ID
          this.currentDeviceId = deviceId;
          
          // 更新设备连接状态
          this.isDeviceConnected = false;
          
          // 保存选中的设备ID到localStorage
          localStorage.setItem('selectedDeviceId', deviceId);
          
          // 使用业务逻辑处理设备选择
          await this.deviceControlLogic.selectDevice(deviceId);
          
          // 确保设备控制逻辑中的当前设备ID也被更新
          this.deviceControlLogic.setCurrentDevice(deviceId);
          
          const device = this.devices.find(d => d.id === deviceId);
          this.operationHint = `已切换到设备：${device.name}，请开始操作`;
          
          // 在连接WebSocket之前，先连接设备并验证API接口是否正常
          try {
            // 将设备ID转换为标准格式（数字转为设备名）
            const standardDeviceId = this.convertToDeviceNameFormat(deviceId);
            // 尝试连接到新设备
            const connectResult = await RemoteCtrlApiClient.connectDevice(standardDeviceId);
            if (connectResult && connectResult.status === "success") {
              console.log('设备连接成功');
              this.isDeviceConnected = true;
            } else {
              console.warn('设备连接失败：', connectResult);
              this.isDeviceConnected = false;
            }
          } catch (connectError) {
            console.error('设备连接失败:', connectError.message);
            this.isDeviceConnected = false;
          }
          
          // 通知后端切换到选中的设备，管理ZMQ连接
          try {
            const standardDeviceId = this.convertToDeviceNameFormat(deviceId);
            const selectResult = await RemoteCtrlApiClient.selectDevice(standardDeviceId);
            console.log('设备选择成功:', selectResult);
          } catch (selectError) {
            console.error('设备选择失败:', selectError);
          }
          
          // 确保所有设备切换准备工作完成后，再执行组件刷新
          await this.$nextTick(); // 确保Vue DOM更新完成
          
          // 【增强】执行更完整的组件状态重置，更接近页面刷新效果
          await this.performFullComponentRefresh();
          
          // 再次等待DOM更新，确保刷新操作完成
          await this.$nextTick();
          
          // 【增强】更全面的组件刷新 - 更新组件key以触发重新渲染
          this.keyForStatusAlert = Date.now();
          this.keyForObstacleDetection = Date.now();
          // 同时更新视频流组件的key，确保视频流也正确更新
          this.streamUpdateKey = Date.now();
          
        }
      } catch (error) {
        console.error('选择设备失败:', error);
        this.operationHint = `选择设备失败: ${error.message}`;
      }
    },

    // 【新增】执行更完整的组件状态重置，更接近页面刷新效果
    async performFullComponentRefresh() {
      // 重置所有相关的组件状态
      this.currentDeviceStatus = {};
      this.currentAlerts = [];
      this.currentConnectionStatus = {
        isConnected: false,
        zmqConnected: false,
        imageConnected: false
      };
      this.currentBackendState = {};
      this.isDeviceConnected = false;
      
      // 重置视频流相关状态
      this.showMainStream = false;
      this.showSideStreams = false;
      this.streamUpdateKey = 0;
      
      // 重置设备监控状态
      this.stopDeviceMonitoring();
      
      // 断开现有WebSocket连接
      this.disconnectWebSocket();
      
      // 重置统一数据管理器状态
      deviceDataManager.disconnect();
      
      // 等待一小段时间确保清理完成
      await new Promise(resolve => setTimeout(resolve, 100));
      
      // 重新连接WebSocket到新设备
      await deviceDataManager.connectToDevice(this.selectedDeviceId);
      
      // 重新建立WebSocket连接
      await this.ensureWebSocketConnection(this.selectedDeviceId);
      
      // 重新订阅到当前设备
      websocketService.resubscribeToDevice(this.selectedDeviceId);
      
      // 重新加载设备数据
      await this.loadDeviceData();
      await this.loadDeviceStatus();
      await this.syncStreamConfig();
      
      // 重新启动设备监控
      this.startDeviceMonitoring();
      
      // 强制更新连接状态，确保组件能够正确显示
      this.$nextTick(() => {
        const connectionStatus = deviceDataManager.getConnectionStatus();
        console.log('强制更新连接状态:', connectionStatus);
        this.currentConnectionStatus = connectionStatus;
        this.isDeviceConnected = connectionStatus.isConnected;
        // 同时更新设备状态
        const currentStatus = deviceDataManager.getCurrentDeviceStatus();
        this.currentDeviceStatus = currentStatus;
        this.deviceStatus = this.formatDeviceStatusForDisplay(currentStatus);
      });
      
      // 重新显示视频流
      this.showMainStream = true;
      this.showSideStreams = true;
      this.streamUpdateKey++;
    },
    
    // 连接到指定设备
    async connectToDevice(deviceId) {
      try {
        // 断开当前WebSocket连接
        this.disconnectWebSocket();
        
        // 更新当前设备ID
        this.currentDeviceId = deviceId;
        
        // 尝试连接到设备
        try {
          const standardDeviceId = this.convertToDeviceNameFormat(deviceId);
          const connectResult = await RemoteCtrlApiClient.connectDevice(standardDeviceId);
          if (connectResult && connectResult.status === "success") {
            console.log(`设备 ${deviceId} 连接成功`);
            this.isDeviceConnected = true;
          } else {
            console.warn(`设备 ${deviceId} 连接失败：`, connectResult);
            this.isDeviceConnected = false;
          }
        } catch (connectError) {
          console.error(`连接到设备 ${deviceId} 时出错:`, connectError.message);
          this.isDeviceConnected = false;
        }
        
        // 通知后端切换到选中的设备，管理ZMQ连接
        try {
          const standardDeviceId = this.convertToDeviceNameFormat(deviceId);
          const selectResult = await RemoteCtrlApiClient.selectDevice(standardDeviceId);
          console.log('设备选择成功:', selectResult);
        } catch (selectError) {
          console.error('设备选择失败:', selectError);
        }
        
        // 确保所有设备切换准备工作完成后，再执行组件刷新
        await this.$nextTick(); // 确保Vue DOM更新完成
        
        // 【增强】执行更完整的组件状态重置，更接近页面刷新效果
        await this.performFullComponentRefresh();
        
        // 【关键修复】调用DeviceDataManager的connectToDevice方法，更新currentDeviceId并重置设备状态
        console.log('IndexPage - 调用DeviceDataManager.connectToDevice:', deviceId);
        deviceDataManager.connectToDevice(deviceId);
        
        // 再次等待DOM更新，确保刷新操作完成
        await this.$nextTick();
        
        // 【增强】更全面的组件刷新 - 更新组件key以触发重新渲染
        this.keyForStatusAlert = Date.now();
        this.keyForObstacleDetection = Date.now();
        // 同时更新视频流组件的key，确保视频流也正确更新
        this.streamUpdateKey = Date.now();
        
        // 【增强】强制刷新整个页面，确保所有组件都能显示新设备的数据
        // 这是一个临时解决方案，用于确保在设备切换时能够显示新设备的数据
        console.log('IndexPage - 强制刷新页面，确保显示新设备的数据');
        window.location.reload();
        
      } catch (error) {
        console.error(`连接到设备 ${deviceId} 时出错:`, error);
      }
    },
    

    

    

    async switchDrivingMode(mode) {
      if (this.drivingMode === mode) return;

      if (confirm(`确认切换行驶方式为：${mode === 'normal' ? '正常行驶' : '横向行驶'}？`)) {
        try {
          // 使用业务逻辑处理行驶模式切换
          await this.deviceControlLogic.switchDrivingMode(this.selectedDeviceId, mode);
          this.drivingMode = mode;
          this.operationHint = `行驶方式已切换为：${mode === 'normal' ? '正常行驶' : '横向行驶'}`;
        } catch (error) {
          console.error('切换行驶模式失败:', error);
        }
      }
    },
    async switchControlMode(mode) {
      if (this.controlMode === mode) return;
          
      // 如果切换到手动模式，需要检查是否已获得控制权
      // 使用 isControlActive 而不是 hasControl，确保与按钮高亮状态一致
      const hasControlPermission = this.currentDeviceStatus?.ctrl_permission === 'RMT';
      if (mode === 'manual' && !hasControlPermission) {
        this.operationHint = '请先获取设备控制权，再切换到手动操控模式';
        return;
      }
    
      // 前端模式切换，无需连接设备或调用后端 API
      this.controlMode = mode;
          
      // 🎮 手柄控制集成：根据控制模式启用/禁用手柄
      if (mode === 'manual') {
        // 切换到手动模式时启用手柄
        this.enableJoystickControl();
        this.operationHint = `控制方式已切换为：手动操控（手柄已启用）`;
      } else {
        // 切换到自动作业模式时禁用手柄
        this.disableJoystickControl();
        this.operationHint = `控制方式已切换为：自动作业（手柄已禁用）`;
      }
    },
        
    // 🎮 启用手柄控制
    async enableJoystickControl() {
      try {
        // 调用后端 API 启用手柄
        const response = await fetch(`${appConfig.webrtc.url}/api/control/joystick/enable`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            port: 'COM4',
            baudrate: 115200
          })
        });
            
        if (!response.ok) {
          console.warn('🎮 手柄启用失败:', response.status);
        }
      } catch (error) {
        console.error('🎮 启用手柄异常:', error);
      }
    },
        
    // 🎮 禁用手柄控制
    async disableJoystickControl() {
      try {
        // 调用后端 API 禁用手柄
        const response = await fetch(`${appConfig.webrtc.url}/api/control/joystick/disable`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            deviceName: 'any'
          })
        });
            
        if (!response.ok) {
          console.warn('🎮 手柄禁用失败:', response.status);
        }
      } catch (error) {
        console.error('🎮 禁用手柄异常:', error);
      }
    },

    async toggleControl() {
      // 🔒 强化的防重复点击机制
      console.log('🔐 toggleControl 调用开始');
      console.log('🔒 当前状态检查 - isTogglingControl:', this.isTogglingControl, 'toggleControlLock:', this.toggleControlLock);
      
      // 第一层防护：基础状态检查
      if (this.isTogglingControl) {
        console.warn('⚠️ 控制权切换正在进行中，请勿重复点击');
        return;
      }
      
      // 第二层防护：锁定状态检查
      if (this.toggleControlLock) {
        console.warn('⚠️ 控制权切换已被锁定');
        return;
      }
      
      // 第三层防护：立即设置锁定状态
      this.isTogglingControl = true;
      this.toggleControlLock = true;
      
      console.log('🟢 toggleControl called, hasControl:', this.hasControl, 'selectedDeviceId:', this.selectedDeviceId);
      
      try {
        // 添加额外的延迟保护，确保状态完全设置
        await new Promise(resolve => setTimeout(resolve, 50));
        
        if (!this.hasControl) {
          if (confirm('确认获取车辆远程控制权？')) {
            console.log('🟡 准备获取控制权 for device:', this.selectedDeviceId);
            // 记录操作前的状态
            const preOperationState = {
              hasControl: this.hasControl,
              controlMode: this.controlMode,
              timestamp: Date.now()
            };
                    
            // 使用业务逻辑处理获取控制权 - 现在使用远摇模式
            console.log('🔵 开始调用 deviceControlLogic.toggleControl 获取远摇控制权');
            await this.deviceControlLogic.toggleControl(this.selectedDeviceId, true);
            console.log('🟢 获取远摇控制权 API 调用完成');
                    
            // 验证状态变化
            if (this.hasControl === preOperationState.hasControl) {
              console.warn('⚠️ 控制权状态未发生变化，可能存在同步问题');
            }
                    
            // 更新控制权状态
            this.hasControl = true;
            this.operationHint = '已获取车辆远摇控制权，可以开始操作';
            console.log('🟢 远摇控制权获取成功');
          }
        } else {
          if (confirm('确认释放车辆远程控制权？')) {
            console.log('🟡 准备释放控制权 for device:', this.selectedDeviceId);
            // 记录操作前的状态
            const preOperationState = {
              hasControl: this.hasControl,
              controlMode: this.controlMode,
              timestamp: Date.now()
            };
                    
            console.log('🔵 开始调用 deviceControlLogic.toggleControl 释放远摇控制权');
            // 使用业务逻辑处理释放控制权 - 禁用远摇
            await this.deviceControlLogic.toggleControl(this.selectedDeviceId, false);
            console.log('🟢 远摇控制权释放 API 调用完成');
                    
            // 验证状态变化
            if (this.hasControl === preOperationState.hasControl) {
              console.warn('⚠️ 控制权状态未发生变化，可能存在同步问题');
            }
                    
            // 更新控制权状态
            this.hasControl = false;
                    
            // 如果当前是手动模式，前端切换回自动模式
            if (this.controlMode === 'manual') {
              console.log('_frontend_ 自动切换到自动作业模式');
              this.controlMode = 'auto';
              this.operationHint = '已释放车辆远摇控制权并切换到自动作业模式，车辆恢复自动模式';
            } else {
              this.operationHint = '已释放车辆远摇控制权，车辆恢复自动模式';
            }
            console.log('🟢 远摇控制权释放成功');
          }
        }
      } catch (error) {
        console.error('🔴 切换控制权失败:', error);
        this.operationHint = `切换控制权失败: ${error.message}`;
        // 添加额外的错误信息，帮助调试API调用
        console.error('🔴 API调用失败详情:', error.stack);
      } finally {
        // 清理正在切换标志
        setTimeout(() => {
          this.isTogglingControl = false;
          this.toggleControlLock = false;
          console.log('🔓 控制权切换锁已释放');
        }, 1500); // 延长到1.5秒确保操作完成
      }
    },
    async triggerEmergencyStop() {
      if (!this.isEmergencyStopped) {
        if (confirm('确认激活急停？车辆将立即停止运行')) {
          try {
            console.log('Attempting to trigger emergency stop for device:', this.selectedDeviceId);
            // 使用业务逻辑处理急停
            await this.deviceControlLogic.triggerEmergencyStop(this.selectedDeviceId);
            this.isEmergencyStopped = true;
            this.emergencyStopOpacity = 0.7;
            this.releaseEmergencyOpacity = 1;
            this.operationHint = '急停已激活！车辆已停止运行';
            console.log('Emergency stop triggered successfully');
          } catch (error) {
            console.error('激活急停失败:', error);
            this.operationHint = `激活急停失败: ${error.message}`;
            // 添加额外的错误信息，帮助调试API调用
            console.error('API调用失败详情:', error.stack);
          }
        }
      }
    },
    async releaseEmergencyStop() {
      if (this.isEmergencyStopped) {
        if (confirm('确认释放急停？车辆将恢复运行')) {
          try {
            console.log('Attempting to release emergency stop for device:', this.selectedDeviceId);
            // 使用业务逻辑处理急停释放
            await this.deviceControlLogic.releaseEmergencyStop(this.selectedDeviceId);
            this.isEmergencyStopped = false;
            this.emergencyStopOpacity = 1;
            this.releaseEmergencyOpacity = 0.7;
            this.operationHint = '急停已释放，车辆恢复运行';
            console.log('Emergency stop released successfully');
          } catch (error) {
            console.error('释放急停失败:', error);
            this.operationHint = `释放急停失败: ${error.message}`;
            // 添加额外的错误信息，帮助调试API调用
            console.error('API调用失败详情:', error.stack);
          }
        }
      }
    },
    



    
    updateSteering() {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      const directions = [
        { x: '50%', y: '50%', name: '中' },
        { x: '50%', y: '20%', name: '前' },
        { x: '80%', y: '20%', name: '右前' },
        { x: '80%', y: '50%', name: '右' },
        { x: '80%', y: '80%', name: '右后' },
        { x: '50%', y: '80%', name: '后' },
        { x: '20%', y: '80%', name: '左后' },
        { x: '20%', y: '50%', name: '左' },
        { x: '20%', y: '20%', name: '左前' }
      ];

      // 方向舵位置现在通过WebSocket实时获取，不需要模拟数据
      // 保持当前值不变或从真实设备数据更新
    },
    updateSteering() {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      // 方向舵位置现在通过WebSocket实时获取，不需要模拟数据
      // 保持当前值不变或从真实设备数据更新
    },
    updateStatusIndicators() {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      try {
        // 不再需要模拟数据更新，设备状态由WebSocket实时更新
        // 移除所有模拟数据更新逻辑
      } catch (error) {
        console.error('更新状态指示器时出错:', error);
        // 出错时重新加载设备状态
        this.loadDeviceStatus();
      }
    },

    updateNetworkStatus() {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      // 确保devices是数组
      if (!Array.isArray(this.devices)) {
        this.loadDeviceData();
        return;
      }

      // 不再使用随机模拟数据，设备状态应由实际数据更新
      // 保持当前设备状态不变或从真实设备数据更新
    },
    async loadDeviceData() {
      try {
        // 直接从配置文件加载设备列表，不通过API
        const response = await fetch('/devices-config.json');
        if (response.ok) {
          const devices = await response.json();
          this.devices = devices;
        } else {
          throw new Error('Failed to load devices config');
        }
        console.log('成功加载设备列表:', this.devices);
      } catch (error) {
        console.error('获取设备列表失败:', error);
        // 失败时使用默认数据
        this.devices = [
          { id: 1, name: '运输车1号', status: 'status-normal', position: { top: '30%', left: '30%' } },
          { id: 2, name: '运输车2号', status: 'status-poor', position: { top: '60%', left: '45%' } },
          { id: 3, name: '挖掘机1号', status: 'status-disconnected', position: { top: '40%', left: '65%' } },
          { id: 4, name: '推土机1号', status: 'status-normal', position: { top: '70%', left: '20%' } },
          { id: 5, name: '装载机1号', status: 'status-normal', position: { top: '15%', left: '55%' } }
        ];
      }
    },
    loadDeviceStatus() {
      try {
        if (!this.selectedDeviceId) {
          console.warn('未选择设备，跳过加载状态');
          // 未选择设备时，清空状态
          this.deviceStatus = {};
          // 设备未选择，标记为未连接
          this.isDeviceConnected = false;
          return;
        }
        
        // 现在设备状态将通过WebSocket实时推送，不需要主动获取
        // 初始化为空状态，直到WebSocket推送第一次更新
        this.deviceStatus = {};
        this.alerts = [];
        this.currentBackendState = {};
        
        console.log('设备状态将通过WebSocket实时更新');
        
        // 成功初始化，等待WebSocket推送实际数据
        this.isDeviceConnected = true;
      } catch (error) {
        console.error('初始化设备状态失败:', error);
        
        // 如果初始化也失败，则使用空数据
        this.deviceStatus = {};
        this.alerts = [];
        this.currentBackendState = {};
        
        // 初始化失败时，标记为未连接
        this.isDeviceConnected = false;
      }
    },
    // 从中间件更新设备状态
    updateDeviceStatusFromMiddleware(statusData) {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      // 根据WebSocket服务推送的数据格式处理状态更新
      let device_ip, payload, timestamp;
      
      // 兼容不同的数据格式
      if (statusData.device && statusData.data) {
        // WebSocket服务推送的统一格式: {device: "...", data: {...}, timestamp: ...}
        ({ device: device_ip, data: payload, timestamp } = statusData);
      } else if (statusData.device && statusData.state) {
        // 旧格式: {device: "...", state: {...}, timestamp: ...}
        ({ device: device_ip, state: payload, timestamp } = statusData);
      } else {
        // 如果数据格式不符合预期，尝试使用原始格式
        device_ip = statusData.device_ip || statusData.device;
        payload = statusData.state || statusData.data || statusData;
        timestamp = statusData.timestamp;
      }
      
      // 检查是否是当前选中设备的状态更新
      // 处理设备ID的多种格式（数字ID与设备名）
      if (this.selectedDeviceId && device_ip) {
        const isSelectedDevice = this.isDeviceMatch(String(this.selectedDeviceId), String(device_ip));
        if (isSelectedDevice) {
          // 提取状态和连接信息（按照统一的数据格式）
          let statusInfo, connectionStatus, hasImage;
          
          if (payload.status !== undefined) {
            // 如果payload包含了status和connection_status字段（统一格式）
            statusInfo = payload.status;
            connectionStatus = payload.connection_status;
            hasImage = payload.has_image;
          } else {
            // 否则，payload本身就是状态数据
            statusInfo = payload;
            connectionStatus = { zmq_connected: true, image_connected: false }; // 默认连接状态
            hasImage = false;
          }
          
          // 确保statusInfo是一个对象
          const normalizedStatus = statusInfo && typeof statusInfo === 'object' ? statusInfo : {};
          
          // 检查连接状态
          const zmqConnected = connectionStatus?.zmq_connected ?? true;
          const imageConnected = connectionStatus?.image_connected ?? false;
          
          // 根据连接状态更新UI
          if (zmqConnected && imageConnected) {
            this.operationHint = `设备 ${device_ip} 状态和图像已更新`;
            this.isDeviceConnected = true;
          } else if (zmqConnected && !imageConnected) {
            this.operationHint = `设备 ${device_ip} 状态已更新，图像未连接`;
            this.isDeviceConnected = true;
          } else if (!zmqConnected && imageConnected) {
            this.operationHint = `设备 ${device_ip} 仅图像连接，无ZMQ状态数据`;
            this.isDeviceConnected = false;
          } else {
            this.operationHint = `设备 ${device_ip} 无连接`;
            this.isDeviceConnected = false;
          }
          
          // 更新设备状态
          this.deviceStatus = normalizedStatus;
          // 同时更新currentBackendState以确保报警信息等也能正确更新
          this.currentBackendState = normalizedStatus;
          
          console.log(`设备 ${device_ip} 状态已更新`, normalizedStatus, 
                     `ZMQ连接: ${zmqConnected}, 图像连接: ${imageConnected}, 包含图像: ${hasImage}`);
        }
      }
    },
    // 获取设备状态对应的CSS类
    getStatusClass(status) {
      if (status === '作业中') return 'working';
      if (status === '待命中') return 'standby';
      if (status === '维修中') return 'maintenance';
      return '';
    },

    // 加载全局设备数据（从API）
    async loadGlobalDeviceData() {
      try {
        // 从API获取全局设备数据
        const response = await RemoteCtrlApiClient.getAllDevicesStatus();
        if (response && response.statuses) {
          // 将API返回的设备状态转换为全局视图所需的格式
          this.globalDevices = response.statuses.map((device, index) => {
            // 根据设备连接和控制状态确定设备状态
            let status = '待命中';
            if (device.connected && device.control_acquired) {
              status = '作业中';
            } else if (device.connected && !device.control_acquired) {
              status = '待命中';
            } else {
              status = '维修中'; // 或者其他表示离线的状态
            }
            
            // 使用设备名称和状态作为过程描述
            const process = device.state ? '设备运行中' : '待机';
            
            // 使用基于索引的固定位置，而不是随机位置
            const baseLongitude = 87.615;
            const baseLatitude = 44.603;
            // 根据设备索引分配相对固定的位置，避免设备位置随机变动
            const offset = index * 0.001; // 小偏移量，避免设备位置重叠
            
            return {
              id: device.name,
              name: device.caption || `设备${device.name}`,
              status: status,
              process: process,
              longitude: baseLongitude + offset,
              latitude: baseLatitude + offset
            };
          });
        } else {
          // 如果API返回格式不符合预期，使用空数组
          this.globalDevices = [];
        }
        this.updateGlobalStats();
      } catch (error) {
        console.error('获取全局设备数据失败:', error);
        // 失败时使用空数组，不使用模拟数据
        this.globalDevices = [];
        this.updateGlobalStats();
      }
    },
    
    updateGlobalStats() {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      try {
        // 确保globalDevices是数组
        if (!Array.isArray(this.globalDevices)) {
          console.warn('updateGlobalStats: globalDevices不是数组');
          return;
        }

        // 基于实际设备状态计算统计数据
        const workingCount = this.globalDevices.filter(device =>
          device && typeof device === 'object' && device.status === '作业中'
        ).length;

        const standbyCount = this.globalDevices.filter(device =>
          device && typeof device === 'object' && device.status === '待命中'
        ).length;

        const maintenanceCount = this.globalDevices.filter(device =>
          device && typeof device === 'object' && device.status === '维修中'
        ).length;

        // 计算总数
        const totalCount = this.globalDevices.length;

        // 更新统计数据
        this.globalStats.total = totalCount;
        this.globalStats.working = workingCount;
        this.globalStats.standby = standbyCount;
        this.globalStats.maintenance = maintenanceCount;
      } catch (error) {
        console.error('更新全局统计信息时出错:', error);
      }
    },

    // WebSocket相关方法
    // 连接WebSocket - 现在使用统一数据管理器
    connectWebSocket() {
      // 使用统一数据管理器连接到设备
      deviceDataManager.connectToDevice(this.currentDeviceId);
    },

    // 断开WebSocket连接 - 现在使用统一数据管理器
    disconnectWebSocket() {
      // 清除重连定时器
      this.clearReconnectTimer();

      // 使用统一数据管理器断开连接
      deviceDataManager.disconnect();
      
      // 更新连接状态
      this.$store.commit('SET_CONNECTION_STATUS', {
        isConnected: false,
        reconnecting: false
      });
      
      // 更新设备连接状态
      this.isDeviceConnected = false;
    },
    
    // 验证设备连接状态
    verifyDeviceConnection() {
      if (!this.currentDeviceId) {
        this.isDeviceConnected = false;
        return false;
      }
      
      // 现在通过WebSocket连接状态来验证设备连接
      const connectionStatus = websocketService.getConnectionStatus();
      this.isDeviceConnected = connectionStatus.state === 'connected' || connectionStatus.image === 'connected';
      
      if (this.isDeviceConnected) {
        console.log('设备连接验证成功');
      } else {
        console.warn('设备连接验证失败：WebSocket未连接');
      }
      
      return this.isDeviceConnected;
    },
    
    // 确保WebSocket连接到指定设备
    async ensureWebSocketConnection(deviceId) {
      const currentConnectionStatus = deviceDataManager.getConnectionStatus();
      const currentDeviceId = deviceDataManager.getCurrentDeviceId();
      
      if (currentConnectionStatus.isConnected && currentDeviceId == deviceId) {
        // 已连接到正确的设备
        console.log('已连接到目标设备:', deviceId);
        return true;
      } else {
        // 连接到指定设备
        console.log('连接到设备:', deviceId);
        deviceDataManager.connectToDevice(deviceId);
        await this.waitForConnection();
        return true;
      }
    },

    // 格式化设备状态以供显示
    formatDeviceStatusForDisplay(status) {
      // 将后端状态数据格式化为组件所需的格式
      if (!status) return FIXED_DEVICE_STATUS_FIELDS;
      
      // 返回固定格式的状态数据
      return {
        ...FIXED_DEVICE_STATUS_FIELDS,
        ...status
      };
    },

    // 启动重连定时器
    startReconnectTimer() {
      // 清除之前的定时器
      this.clearReconnectTimer();

      // 设置新的重连定时器
      this.reconnectTimer = setTimeout(() => {
        console.log('正在尝试重新连接...');
        this.connectWebSocket();
      }, this.reconnectInterval);
    },

    // 清除重连定时器
    clearReconnectTimer() {
      if (this.reconnectTimer) {
        clearTimeout(this.reconnectTimer);
        this.reconnectTimer = null;
      }
    },

    // 处理WebSocket消息 - 现在通过数据管理器处理
    handleWebSocketMessage(message) {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      try {
        // 开始处理WebSocket消息
        // 移除可能存在的"Server: "前缀（可能由FastAPI/uvicorn自动添加）
        let processedMessage = message;
        if (processedMessage.trim().startsWith('Server: ')) {
          processedMessage = processedMessage.trim().substring(8); // 移除"Server: "前缀
        }

        // 检查消息是否以{或[开头，避免解析非JSON格式的消息
        if (!processedMessage.trim().startsWith('{') && !processedMessage.trim().startsWith('[')) {
         // 收到非JSON格式消息，已忽略
          return;
        }

        const data = JSON.parse(processedMessage);
        // JSON解析成功

        // 将接收到的数据添加到列表中
        if (this.receivedDataList) {  // 确保receivedDataList存在
          const newDataItem = {
            timestamp: new Date().toISOString(),
            data: data
          };
          // 准备添加新数据项

          // 创建新数组，确保Vue能检测到数据变化
          this.receivedDataList = [newDataItem, ...this.receivedDataList];
          // 数据项已添加到列表

          // 限制数据数量，只保留最新的20条
          if (this.receivedDataList.length > 20) {
            this.receivedDataList = this.receivedDataList.slice(0, 20);
            // 限制数据数量
          }
        }

        // 统一处理设备数据消息 - 现在通过数据管理器处理
        if (data.type === 'device_data') {
          // device_data 包含设备状态、图像和连接状态信息
          this.updateDeviceStatusFromMiddleware(data);
          
          // 如果有报警信息，也进行更新
          if (data.data && data.data.status && 
              (data.data.status.alarm_info1 !== undefined || 
               data.data.status.alarm_info2 !== undefined || 
               data.data.status.alarms)) {
            // 通过更新设备状态来间接触发报警信息更新
            this.updateAlertsFromMiddleware(data);
          }
          
          // 如果有遥测数据，也进行更新
          if (data.data && data.data.status) {
            // 使用整个data对象，因为telemetry数据可能嵌套在status中
            this.updateTelemetryFromMiddleware(data);
          }
        } else if (data.type === 'status_update') {
          // 专门处理状态更新消息
          this.updateDeviceStatusFromMiddleware(data);
        } else if (data.type === 'image_update') {
          // 专门处理图像更新消息
          // 这些现在由数据管理器直接处理，不需要在这里做特殊处理
        } else if (data.type === 'alert_update') {
          this.updateAlertsFromMiddleware(data);
        } else if (data.type === 'telemetry_update') {
          this.updateTelemetryFromMiddleware(data);
        } else if (data.type === 'location_update' || data.type === 'device_update') {
          this.updateDevicePositionsFromMiddleware(data);
        } else {
          // 兼容旧格式的消息处理
          if (data.device && data.data) {
            // 检查是否有状态数据
            if (data.data.status || data.data.connection_status) {
              this.updateDeviceStatusFromMiddleware(data);
            }
            // 检查是否有报警数据
            if (data.data.alarms || (data.data.status && (data.data.status.alarm_info1 || data.data.status.alarm_info2))) {
              this.updateAlertsFromMiddleware(data);
            }
            // 检查是否有遥测数据
            if (data.data.battery_level || data.data.batteryRange || data.data.speed || data.data.steering_position) {
              this.updateTelemetryFromMiddleware(data);
            }
          } else if (data.device && data.state) {
            // 旧格式：{device: "...", state: {...}}
            this.updateDeviceStatusFromMiddleware(data);
          }
        }

        // UI将通过响应式数据自动更新
      } catch (e) {
        // 消息处理错误
        console.error('处理WebSocket消息错误:', e);
      }
    },

    // 从中间件更新设备状态
    updateDeviceStatusFromMiddleware(statusData) {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      // 根据WebSocket服务推送的数据格式处理状态更新
      let device_ip, statusInfo, timestamp, connectionType, connection_status, has_image;
      
      // 根据后端统一推送格式处理
      if (statusData.device && statusData.data) {
        // 统一格式: {device: "...", data: {status: {...}, image: {...}, connection_status: {...}, has_image: boolean}, timestamp: ...}
        device_ip = statusData.device;
        statusInfo = statusData.data.status || {};
        connection_status = statusData.data.connection_status;
        has_image = statusData.data.has_image;
        timestamp = statusData.timestamp;
      } else if (statusData.device && statusData.state) {
        // 兼容旧格式: {device: "...", state: {...}, timestamp: ...}
        device_ip = statusData.device;
        statusInfo = statusData.state;
        timestamp = statusData.timestamp;
      } else {
        // 如果数据格式不符合预期，尝试使用原始格式
        device_ip = statusData.device_ip || statusData.device;
        statusInfo = statusData.state || statusData.data || statusData;
        timestamp = statusData.timestamp;
      }
      
      // 检查是否是当前选中设备的状态更新
      // 处理设备ID的多种格式（数字ID与设备名）
      if (this.selectedDeviceId && device_ip) {
        const isSelectedDevice = this.isDeviceMatch(String(this.selectedDeviceId), String(device_ip));
        if (isSelectedDevice) {
          // 确保statusInfo是一个对象
          const normalizedStatus = statusInfo && typeof statusInfo === 'object' ? statusInfo : {};
          
          // 更新设备状态 - 直接使用后端返回的状态数据
          this.operationHint = `设备 ${device_ip} 状态已更新`;
          this.deviceStatus = normalizedStatus;
          
          // 同时更新currentBackendState以确保报警信息等也能正确更新
          this.currentBackendState = normalizedStatus;
          
          // 更新连接状态 - 从connection_status中获取更准确的信息
          if (connection_status) {
            this.isDeviceConnected = connection_status.zmq_connected || connection_status.image_connected;
          } else {
            // 如果没有连接状态信息，假设连接正常
            this.isDeviceConnected = true;
          }
          
          console.log(`设备 ${device_ip} 状态已更新`, normalizedStatus, `连接状态:`, connection_status);
        }
      }
    },
    
    // 将数字ID转换为设备名称
    convertNumericIdToDeviceName(numericId) {
      // 使用统一的设备ID映射配置
      return this.getDeviceName(numericId);
    },
    
    // 检查设备ID是否匹配
    isDeviceMatch(selectedDeviceId, receivedDeviceId) {
      // 如果完全匹配，返回true
      if (selectedDeviceId === receivedDeviceId) {
        return true;
      }
      
      // 使用统一的设备ID映射配置进行匹配
      const mappedDeviceName = this.getDeviceName(selectedDeviceId);
      const mappedDeviceId = this.getDeviceId(selectedDeviceId);
      
      if (mappedDeviceName === receivedDeviceId || mappedDeviceId === receivedDeviceId) {
        return true;
      }
      
      return false;
    },

    // 从中间件更新报警信息
    updateAlertsFromMiddleware(alertData) {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      let device_ip, alertInfo, timestamp;
      
      // 根据后端统一推送格式处理
      if (alertData.device && alertData.data) {
        // 统一格式: {device: "...", data: {...}, timestamp: ...}
        device_ip = alertData.device;
        alertInfo = alertData.data;
        timestamp = alertData.timestamp;
      } else {
        // 兼容旧格式: {device_ip: "...", data: {...}, timestamp: ...}
        device_ip = alertData.device_ip || alertData.device;
        alertInfo = alertData.data;
        timestamp = alertData.timestamp;
      }
      
      // 检查是否是当前选中设备的报警信息更新
      if (this.selectedDeviceId && device_ip) {
        const isSelectedDevice = this.isDeviceMatch(String(this.selectedDeviceId), String(device_ip));
        if (isSelectedDevice) {
          if (alertInfo.alerts && Array.isArray(alertInfo.alerts)) {
            this.alerts = alertInfo.alerts;
          } else if (Array.isArray(alertInfo)) {
            this.alerts = alertInfo;
          } else {
            // 如果报警信息格式不同，尝试适配
            console.log('收到报警信息更新:', alertInfo);
          }
          
          console.log(`设备 ${device_ip} 报警信息已更新`);
        }
      }
    },

    // 从中间件更新遥测数据
    updateTelemetryFromMiddleware(telemetryData) {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      let device_ip, telemetryInfo, timestamp;
      
      // 根据后端统一推送格式处理
      if (telemetryData.device && telemetryData.data) {
        // 统一格式: {device: "...", data: {...}, timestamp: ...}
        device_ip = telemetryData.device;
        telemetryInfo = telemetryData.data;
        timestamp = telemetryData.timestamp;
      } else {
        // 兼容旧格式: {device_ip: "...", data: {...}, timestamp: ...}
        device_ip = telemetryData.device_ip || telemetryData.device;
        telemetryInfo = telemetryData.data;
        timestamp = telemetryData.timestamp;
      }
      
      // 检查是否是当前选中设备的遥测数据更新
      if (this.selectedDeviceId && device_ip) {
        const isSelectedDevice = this.isDeviceMatch(String(this.selectedDeviceId), String(device_ip));
        if (isSelectedDevice) {
          // 更新电池电量
          if (telemetryInfo.battery_level !== undefined) {
            this.batteryRange = telemetryInfo.battery_level;
          }
          if (telemetryInfo.batteryRange !== undefined) {
            this.batteryRange = telemetryInfo.batteryRange;
          }
          
          // 更新速度
          if (telemetryInfo.speed !== undefined) {
            this.speed = telemetryInfo.speed;
          }
          
          // 更新转向位置
          if (telemetryInfo.steering_position) {
            this.steeringPosition = telemetryInfo.steering_position;
          }
          if (telemetryInfo.steeringPosition) {
            this.steeringPosition = telemetryInfo.steeringPosition;
          }
          
          console.log(`设备 ${device_ip} 遥测数据已更新:`, telemetryInfo);
        }
      }
    },
    
    // 从中间件更新设备位置
    updateDevicePositionsFromMiddleware(positionData) {
      // 检查组件是否已被销毁
      if (this.isComponentDestroyed) {
        return;
      }
      
      let devices, device, position;
      
      // 根据后端统一推送格式处理
      if (positionData.device && positionData.data) {
        // 统一格式: {device: "...", data: {position: {...}, ...}, timestamp: ...}
        device = positionData.device;
        const data = positionData.data;
        
        // 检查是否包含批量设备位置更新
        if (data.devices) {
          devices = data.devices;
        } else {
          // 单个设备位置更新
          const device_id = positionData.device;
          position = data.position || data;
          
          // 查找是否已存在该设备的位置信息
          const existingIndex = this.devicePositions.findIndex(pos => pos.id == device_id);
          
          if (existingIndex >= 0) {
            // 更新现有设备位置
            this.devicePositions[existingIndex] = {
              ...this.devicePositions[existingIndex],
              position: position
            };
          } else {
            // 添加新设备位置
            const deviceInList = this.devices.find(d => d.id == device_id);
            this.devicePositions.push({
              id: device_id,
              name: deviceInList ? deviceInList.name : `设备${device_id}`,
              position: position,
              hasAlarm: false,
              hasWarning: false
            });
          }
          
          console.log(`设备 ${device_id} 位置已更新:`, position);
        }
      } else if (positionData.devices) {
        // 兼容旧格式：批量设备位置更新
        ({ devices } = positionData);
      } else if (positionData.device && positionData.position) {
        // 兼容旧格式：单个设备位置更新
        const device_id = positionData.device;
        position = positionData.position;
        
        // 查找是否已存在该设备的位置信息
        const existingIndex = this.devicePositions.findIndex(pos => pos.id == device_id);
        
        if (existingIndex >= 0) {
          // 更新现有设备位置
          this.devicePositions[existingIndex] = {
            ...this.devicePositions[existingIndex],
            position: position
          };
        } else {
          // 添加新设备位置
          const deviceInList = this.devices.find(d => d.id == device_id);
          this.devicePositions.push({
            id: device_id,
            name: deviceInList ? deviceInList.name : `设备${device_id}`,
            position: position,
            hasAlarm: false,
            hasWarning: false
          });
        }
        
        console.log(`设备 ${device_id} 位置已更新:`, position);
      }
      
      // 处理批量设备位置更新
      if (devices) {
        // 将设备数据转换为地图组件需要的格式，并添加报警状态信息
        this.devicePositions = Object.values(devices).map(device => {
          // 优先使用真实设备状态数据来判断报警状态
          let hasRealAlerts = false;
          let hasWarnings = false;
          
          // 检查是否是当前选中的设备，如果是，使用当前设备的真实状态
          const isCurrentDevice = this.isDeviceMatch(String(this.selectedDeviceId), String(device.id));
          if (isCurrentDevice && this.currentBackendState) {
            // 使用当前设备的真实报警状态
            // 检查strDanger字段（外界危险源）
            if (this.currentBackendState.strDanger && this.currentBackendState.strDanger !== '正常') {
              hasRealAlerts = true;
            } else if (this.currentBackendState.alarm_info1 || this.currentBackendState.alarm_info2) {
              // 检查alarm_info1/alarm_info2是否有报警位被设置
              const alarm1HasError = this.currentBackendState.alarm_info1 && this.currentBackendState.alarm_info1 !== 0;
              const alarm2HasError = this.currentBackendState.alarm_info2 && this.currentBackendState.alarm_info2 !== 0;
              
              if (alarm1HasError || alarm2HasError) {
                hasRealAlerts = true;
              }
            }
          } else {
            // 如果不是当前设备，使用空数组代替模拟数据
            const deviceAlerts = [];
            
            // 使用设备状态信息来确定报警状态
            // 由于我们没有当前设备的真实报警信息，暂时使用默认值
            hasRealAlerts = false;
            hasWarnings = false;
          }
          
          return {
            id: device.id,
            name: device.name,
            position: device.position,
            hasAlarm: hasRealAlerts,  // 是否有错误级别报警
            hasWarning: hasWarnings   // 是否有警告级别报警
          };
        });
        
        console.log('批量设备位置已更新:', this.devicePositions);
      }
    },
    
    // 从WebSocket获取设备位置数据
    loadDevicePositions() {
      try {
        // 现在设备位置信息将通过WebSocket实时推送，不需要主动获取
        // 使用当前存储的设备位置数据
        
        if (this.isGlobalView) {
          // 全局视图：使用所有设备的位置数据
          // 这些数据应该已经在WebSocket更新时被更新了
          console.log('全局视图设备位置已准备就绪:', this.devicePositions);
        } else {
          // 普通视图：确保当前设备位置已初始化
          if (!this.devicePositions.some(pos => pos.id == this.selectedDeviceId)) {
            // 如果当前设备位置尚未初始化，使用默认位置
            const deviceInList = this.devices.find(d => d.id === this.selectedDeviceId);
            if (deviceInList) {
              const deviceIndex = this.devices.findIndex(d => d.id === this.selectedDeviceId);
              const positionOffset = deviceIndex >= 0 ? deviceIndex * 0.01 : 0;
              
              this.devicePositions.push({
                id: this.selectedDeviceId,
                name: deviceInList.name,
                position: {
                  longitude: 87.6 + positionOffset,
                  latitude: 44.6 + positionOffset,
                  height: 0
                },
                hasAlarm: false,
                hasWarning: false
              });
            }
          }
          
          console.log('当前设备位置已准备就绪:', this.devicePositions.find(pos => pos.id == this.selectedDeviceId));
        }
      } catch (error) {
        console.error('准备设备位置数据时发生错误:', error);
      }
    },



    // 发送控制命令到后端
    async sendControlCommand(action, params = {}) {
      try {
        // 使用业务逻辑发送控制命令
        const result = await this.deviceControlLogic.sendControlCommand({
          deviceId: this.currentDeviceId,
          action,
          params
        });
        return result;
      } catch (e) {
        // 发送控制命令错误
        this.operationHint = '发送控制命令失败，请重试';
        console.error('发送控制命令错误:', e);
        throw e;
      }
    },

    // 格式化时间
    formatTime(timestamp) {
      if (!timestamp) return '';
      return new Date(timestamp).toLocaleString();
    },

    // 开始设备监控
    startDeviceMonitoring() {
      if (this.deviceMonitorInterval) {
        this.stopDeviceMonitoring();
      }

      // 使用业务逻辑开始监控
      this.deviceMonitorInterval = this.deviceControlLogic.startDeviceMonitoring(
        this.selectedDeviceId,
        5000 // 5秒间隔
      );
    },

    // 停止设备监控
    stopDeviceMonitoring() {
      if (this.deviceMonitorInterval) {
        // 使用业务逻辑停止监控
        this.deviceControlLogic.stopDeviceMonitoring(this.deviceMonitorInterval);
        this.deviceMonitorInterval = null;
      }
    },
    
    // 等待WebSocket连接建立
    async waitForConnection(maxRetries = 20, interval = 500) {  // 减少重试次数，因为现在数据到达会更新连接状态
      return new Promise((resolve) => {
        let attempts = 0;
        let resolved = false; // 防止多次resolve
        
        // 订阅连接状态更新，一旦连接建立立即解析
        let subscription = null;
        
        const cleanup = () => {
          if (subscription) {
            subscription();
          }
        };
        
        subscription = deviceDataManager.subscribeToConnectionStatus((connectionStatus) => {
          // 检查WebSocket连接是否正常 - 至少状态或图像连接之一建立即可
          const isWebSocketConnected = connectionStatus && 
                                      (connectionStatus.isConnected || connectionStatus.imageConnected || connectionStatus.zmqConnected);
          
          if (isWebSocketConnected && !resolved) {
            console.log('WebSocket连接已建立', connectionStatus);
            resolved = true;
            cleanup(); // 取消订阅
            resolve();
          }
        });
        
        const checkConnection = () => {
          if (resolved) return; // 如果已经解析了就返回
          
          attempts++;
          
          // 检查WebSocket连接状态 - 现在需要检查双连接状态
          const connectionStatus = deviceDataManager.getConnectionStatus();
          
          // 检查WebSocket连接是否正常 - 至少状态或图像连接之一建立即可
          const isWebSocketConnected = connectionStatus && 
                                      (connectionStatus.isConnected || connectionStatus.imageConnected || connectionStatus.zmqConnected);
          
          console.log('检查WebSocket连接状态:', connectionStatus);
          
          // 检查WebSocket连接是否正常
          if (isWebSocketConnected) {
            console.log('WebSocket连接已建立', {
              isConnected: connectionStatus.isConnected,
              imageConnected: connectionStatus.imageConnected,
              zmqConnected: connectionStatus.zmqConnected
            });
            resolved = true;
            cleanup(); // 取消订阅
            resolve();
          } else if (attempts >= maxRetries && !resolved) {
            console.warn('等待WebSocket连接超时，当前状态:', connectionStatus);
            resolved = true;
            cleanup(); // 取消订阅
            resolve();
          } else if (!resolved) {
            setTimeout(checkConnection, interval);
          }
        };
        
        checkConnection();
      });
    },
    
    // 初始化WebSocket日志记录
    initWebSocketLogging() {
      console.log('[IndexPage] 初始化WebSocket状态变更日志记录');
      
      // 监听WebSocket连接状态变化
      websocketService.on('connected', (data) => {
        console.info('[WebSocket连接] 连接已建立', {
          deviceId: data.deviceId,
          connectionType: data.type,
          timestamp: new Date().toISOString()
        });
      });
      
      websocketService.on('disconnected', (data) => {
        console.warn('[WebSocket连接] 连接已断开', {
          deviceId: data.deviceId,
          connectionType: data.type,
          event: data.event,
          timestamp: new Date().toISOString()
        });
      });
      
      websocketService.on('reconnecting', (data) => {
        console.warn('[WebSocket连接] 正在重连', {
          deviceId: data.deviceId,
          connectionType: data.type,
          timestamp: new Date().toISOString()
        });
      });
      
      websocketService.on('max_reconnect_attempts', (data) => {
        console.error('[WebSocket连接] 达到最大重连次数', {
          deviceId: data.deviceId,
          connectionType: data.type,
          timestamp: new Date().toISOString()
        });
      });
      
      websocketService.on('error', (error) => {
        console.error('[WebSocket错误]', {
          errorType: error.type,
          message: error.message,
          deviceId: error.deviceId,
          source: error.source,
          timestamp: new Date().toISOString()
        });
      });
      
      // 监听设备状态更新
      deviceDataManager.on('device_state_update', (data) => {
        console.debug('[设备状态更新] 收到状态消息', {
          device: data.device,
          hasData: !!data.data,
          dataKeys: data.data ? Object.keys(data.data) : [],
          timestamp: data.timestamp,
          formattedTime: new Date(data.timestamp).toLocaleTimeString()
        });
      });
      
      // 监听设备图像更新
      deviceDataManager.on('device_image_update', (data) => {
        console.debug('[设备图像更新] 收到图像消息', {
          device: data.device,
          hasImage: !!data.image,
          imageSize: data.image ? data.image.length : 0,
          timestamp: data.timestamp,
          formattedTime: new Date(data.timestamp).toLocaleTimeString()
        });
      });
      
      // 定期输出WebSocket统计信息
      this.websocketStatsInterval = setInterval(() => {
        const stats = websocketService.getConnectionStats();
        console.info('[WebSocket统计]', {
          connections: stats.connections,
          messages: stats.messages,
          currentStatus: stats.currentStatus,
          currentDeviceId: stats.currentDeviceId,
          subscriptions: stats.subscriptions,
          timestamp: new Date().toISOString()
        });
      }, 30000); // 每30秒输出一次统计信息
      
      console.log('[IndexPage] WebSocket日志记录初始化完成');
    },
    
    // 刷新当前设备的视频流
    async refreshDeviceStreams() {
      try {
        // 重新加载当前设备的视频流配置
        await this.syncStreamConfig();
        
        // 强制刷新视频流
        this.streamUpdateKey += 1;
        
        this.operationHint = `设备${this.devices.find(d => d.id === this.selectedDeviceId)?.name}视频流已刷新`;
      } catch (error) {
        console.error('刷新视频流失败:', error);
        this.operationHint = '刷新视频流失败';
      }
    },
    
    // 处理方向盘移动事件
    async handleSteeringMove(steeringData) {
      try {
        // 紧急修复：记录所有方向盘移动事件
        console.log('🚨 方向盘移动事件触发:', {
          data: steeringData,
          hasControl: this.hasControl,
          selectedDeviceId: this.selectedDeviceId,
          isEmergencyStopped: this.isEmergencyStopped,
          isDeviceConnected: this.isDeviceConnected,
          deviceStatus: this.deviceStatus,
          timestamp: new Date().toISOString()
        });
        
        // 添加设备状态检查
        if (this.deviceStatus) {
          console.log('🔧 设备状态检查:', {
            ctrl_permission: this.deviceStatus.ctrl_permission,
            plc_conn_err: this.deviceStatus.plc_conn_err,
            plc_driving_err: this.deviceStatus.plc_driving_err,
            vehicle_vel_left: this.deviceStatus.vehicle_vel_left,
            vehicle_vel_right: this.deviceStatus.vehicle_vel_right
          });
          
          // 检查PLC连接状态
          if (this.deviceStatus.plc_conn_err === 1) {
            console.warn('❌ PLC连接错误，拒绝发送控制指令');
            this.operationHint = 'PLC连接异常，无法控制设备';
            return;
          }
          
          // 检查PLC异常状态
          if (this.deviceStatus.plc_driving_err !== 0) {
            console.warn('❌ PLC异常状态，拒绝发送控制指令');
            this.operationHint = 'PLC异常，无法控制设备';
            return;
          }
        }
        
        // 最严格的安全检查 - 必须同时拥有控制权和处于手动模式
        // 使用currentDeviceStatus检查控制权限，确保与按钮高亮状态一致
        const hasControlPermission = this.currentDeviceStatus?.ctrl_permission === 'RMT';
        if (!hasControlPermission) {
          console.warn('❌ 未获取控制权，拒绝发送方向盘指令');
          this.operationHint = '请先获取控制权';
          return;
        }
        
        if (this.controlMode !== 'manual') {
          console.warn('❌ 未处于手动模式，拒绝发送方向盘指令');
          this.operationHint = '请切换到手动操控模式';
          return;
        }
        
        if (!this.selectedDeviceId) {
          console.warn('未选择设备，拒绝发送方向盘指令');
          this.operationHint = '请选择设备';
          return;
        }
        
        // 检查是否处于急停状态
        if (this.isEmergencyStopped) {
          console.warn('设备处于急停状态，拒绝发送方向盘指令');
          this.operationHint = '设备急停中，无法控制';
          return;
        }
        
        // 检查设备连接状态
        if (!this.isDeviceConnected) {
          console.warn('设备未连接，拒绝发送方向盘指令');
          this.operationHint = '设备未连接';
          return;
        }
        
        // 检查是否是停止指令（x=50, y=50表示中心位置）
        // const isStopCommand = steeringData.x === 50 && steeringData.y === 50;
        // 检查是否是停止指令（normalizedX=0, normalizedY=0 表示中心位置，即 0 速）
        const isStopCommand = steeringData.normalizedX === 0 && steeringData.normalizedY === 0;
        console.log('🛑 停止指令检查:', {
          normalizedX: steeringData.normalizedX,
          normalizedY: steeringData.normalizedY,
          isStopCommand: isStopCommand,
          explicitStopFlag: steeringData.isStopCommand
        });

        // 如果是明确的停止命令（按钮松开），调用 stop API
        if (steeringData.isStopCommand) {
          console.log('🛑 调用停止 API');
          await RemoteCtrlApiClient.vehicleStop(String(this.selectedDeviceId), {});
          this.operationHint = '车辆已停止';
          return; // 直接返回，不再执行后续的 move 逻辑
        }

        // 如果不是停止指令，添加额外的防护检查
        if (!isStopCommand) {
          // 检查是否有正在进行的控制操作
          if (this.isHandlingSteering) {
            console.log('已有方向盘操作正在进行，跳过此次调用');
            return;
          }
          
          // 设置操作标志
          this.isHandlingSteering = true;
          
          // 设置超时清理，防止标志永远锁定
          setTimeout(() => {
            this.isHandlingSteering = false;
          }, 500);
        }
        
        // 将方向盘数据转换为后端可接受的格式
        // normalizedX 和 normalizedY 是 -1 到 1 的范围，对应 X 和 Y 方向的偏移
        // 转换为 0-4095 的范围（类似真实的摇杆数据）
        const xValue = Math.round((steeringData.normalizedX + 1) * 2047.5); // (-1,1) -> (0,4095)
        const yValue = Math.round((steeringData.normalizedY + 1) * 2047.5); // (-1,1) -> (0,4095)
        
        // 更新当前方向信息，用于视频流质量控制
        // 注意：Y 轴需要反转，因为 ControlSection 中为了适配车辆控制已经反转了一次
        // 现在需要确保视频视角切换逻辑与 UI 按钮方向一致：上=前进=前视，下=后退=后视
        this.currentDirection = {
          x: steeringData.normalizedX,
          y: -steeringData.normalizedY  // 反转 Y 轴以匹配 UI 方向
        };
        
        // 【重要修改】始终使用vehicleMove接口，而不是根据摇杆状态决定
        // 计算左轮和右轮速度 - 增加速度范围以确保设备有明显反应
        const baseSpeed = 0; // 基础速度
        const speedRange = 3450; // 使用更大的速度范围，与后端JS驱动参数一致
        
        // 计算左轮和右轮速度
        let leftSpeed = baseSpeed + (steeringData.normalizedY * speedRange);
        let rightSpeed = baseSpeed + (steeringData.normalizedY * speedRange);
        
        // 应用转向影响（根据X轴值调整左右轮差速）
        const turnFactor = steeringData.normalizedX * speedRange * 0.5;
        leftSpeed += turnFactor;
        rightSpeed -= turnFactor;
        
        // 确保速度在合理范围内，使用与后端一致的最大速度
        const maxSpeed = 3450;
        leftSpeed = Math.max(-maxSpeed, Math.min(maxSpeed, leftSpeed));
        rightSpeed = Math.max(-maxSpeed, Math.min(maxSpeed, rightSpeed));
        
        // 根据 normalizedY 值确定方向
        let direction = 'forward';
        if (steeringData.normalizedY < -0.1) {
          direction = 'backward';
        } else if (steeringData.normalizedY < 0.1 && steeringData.normalizedY > -0.1) {
          // Y 接近 0，可能是横向移动
          if (steeringData.normalizedX > 0.1) {
            direction = 'right';
          } else if (steeringData.normalizedX < -0.1) {
            direction = 'left';
          }
        }
                
        // 使用标准参数命名，与后端 MoveRequest 模型保持一致
        const params = {
          left_speed: Math.round(leftSpeed),     // 左轮速度（标准命名）
          right_speed: Math.round(rightSpeed),   // 右轮速度（标准命名）
          speed: Math.max(Math.abs(leftSpeed), Math.abs(rightSpeed)),  // 综合速度
          direction: direction  // 方向：forward, backward, left, right 等
        };
        
        console.log('准备发送车辆移动命令:', params); // 添加调试日志
        
        const response = await RemoteCtrlApiClient.vehicleMove(
          String(this.selectedDeviceId),
          params
        );
        
        console.log('车辆移动命令响应:', response); // 添加响应日志
        
        // 只在一定时间间隔内更新UI提示，避免频繁更新（节流机制）
        const now = Date.now();
        if (!this.lastSteeringUpdate || now - this.lastSteeringUpdate > 200) { // 200ms更新一次提示
          console.log('方向盘数据已发送到后端:', {
            device: this.selectedDeviceId,
            x: xValue,
            y: yValue,
            normalized: steeringData,
            calculatedSpeeds: { left: leftSpeed, right: rightSpeed },
            isStopCommand: isStopCommand
          });
          
          // 更新UI显示的方向盘位置
          this.steeringPosition = { 
            x: steeringData.x + '%', 
            y: steeringData.y + '%' 
          };
          
          this.operationHint = `方向盘控制: 左=${Math.round(leftSpeed)}, 右=${Math.round(rightSpeed)}`;
          this.lastSteeringUpdate = now;
        }
        
        // 清理操作标志（仅对非停止指令）
        if (!isStopCommand) {
          this.isHandlingSteering = false;
        }
        
      } catch (error) {
        console.error('发送方向盘数据失败:', error);
        this.operationHint = `方向盘控制失败: ${error.message}`;
        // 发生错误时也要清理操作标志
        this.isHandlingSteering = false;
      }
    },
    
    // 控制权获取后的状态检查
    postControlAcquisitionCheck(preState) {
      console.log('🔍 控制权获取后状态检查:');
      
      // 检查方向盘位置是否发生变化
      const positionChanged = (
        this.steeringPosition.x !== preState.steeringPosition.x ||
        this.steeringPosition.y !== preState.steeringPosition.y
      );
      
      if (positionChanged) {
        console.warn('⚠️ 警告：控制权获取后检测到方向盘位置自动变化');
        console.log('变化详情:', {
          before: preState.steeringPosition,
          after: this.steeringPosition
        });
      }
      
      // 检查设备状态变化
      if (this.deviceStatus && preState.deviceStatus) {
        const statusChanged = JSON.stringify(this.deviceStatus) !== JSON.stringify(preState.deviceStatus);
        if (statusChanged) {
          console.log('📊 设备状态变化:', {
            before: preState.deviceStatus,
            after: this.deviceStatus
          });
        }
      }
      
      // 检查是否有意外的转向处理
      if (this.isHandlingSteering !== preState.isHandlingSteering) {
        console.warn('⚠️ 警告：控制权获取后检测到意外的转向处理状态变化');
      }
    }
  }
}
</script>

<style scoped>
@keyframes pulse {
  0% { transform: translate(-50%, -50%) scale(0.8); opacity: 0; }
  50% { transform: translate(-50%, -50%) scale(1.1); opacity: 1; }
  100% { transform: translate(-50%, -50%) scale(1); opacity: 1; }
}

.control-group {
  display: flex;
  align-items: center;
  gap: 15px;
  flex-wrap: wrap;
  margin-bottom: 15px;
  padding: 10px 0;
}

.control-group label {
  font-weight: 500;
  color: var(--text-secondary);
  min-width: 120px;
  font-size: 16px;
}

.control-group input {
  flex: 1;
  min-width: 200px;
  padding: 10px 12px;
  border: 1px solid var(--border-color);
  border-radius: 4px;
  background-color: rgba(0, 0, 0, 0.2);
  color: var(--text-primary);
  font-size: 15px;
}

.control-group input:focus {
  outline: none;
  border-color: var(--primary-color);
  box-shadow: 0 0 5px rgba(0, 212, 255, 0.3);
}

.btn {
  padding: 10px 16px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 15px;
  font-weight: 500;
  transition: all 0.2s ease;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.btn-primary {
  background-color: rgba(0, 123, 255, 0.2);
  color: #00d4ff;
  border: 1px solid rgba(0, 123, 255, 0.4);
}

.btn-primary:hover:not(:disabled) {
  background-color: rgba(0, 123, 255, 0.3);
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 123, 255, 0.2);
}

.btn-warning {
  background-color: rgba(255, 193, 7, 0.2);
  color: #ffc107;
  border: 1px solid rgba(255, 193, 7, 0.4);
}

.btn-warning:hover:not(:disabled) {
  background-color: rgba(255, 193, 7, 0.3);
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(255, 193, 7, 0.2);
}

.btn-secondary {
  background-color: rgba(108, 117, 125, 0.2);
  color: #adb5bd;
  border: 1px solid rgba(108, 117, 125, 0.4);
}

.btn-secondary:hover:not(:disabled) {
  background-color: rgba(108, 117, 125, 0.3);
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(108, 117, 125, 0.2);
}

.btn-info {
  background-color: rgba(23, 162, 184, 0.2);
  color: #17a2b8;
  border: 1px solid rgba(23, 162, 184, 0.4);
}

.btn-info:hover:not(:disabled) {
  background-color: rgba(23, 162, 184, 0.3);
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(23, 162, 184, 0.2);
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.status-label {
  font-weight: 500;
  color: var(--text-secondary);
  font-size: 15px;
}

.status-value {
  font-family: 'Courier New', monospace;
  font-weight: 500;
  font-size: 15px;
  color: var(--text-primary);
}

.status-value.connected {
  color: #2ed573;
  font-weight: 600;
}

.status-value.disconnected {
  color: #ff4757;
  font-weight: 600;
}




.global-device-icon {
  position: absolute;
  width: 40px;
  height: 40px;
  background-color: #00d4ff;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #0a0e17;
  font-weight: bold;
  font-size: 18px;
  cursor: pointer;
  box-shadow: 0 0 15px #00d4ff;
  transition: all 0.3s ease;
  z-index: 10;
}

.global-device-icon:hover {
  transform: scale(1.3);
  z-index: 20;
}

.global-device-label {
  position: absolute;
  top: -75px;
  left: -10px;
  background-color: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 16px;
  white-space: nowrap;
  border: 1px solid #00d4ff;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  min-width: 150px;
  z-index: 15;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

.global-device-label .device-label-name {
  font-weight: 600;
  font-size: 18px;
  color: #00d4ff;
}

.global-device-label .device-label-status {
  font-size: 14px;
  color: #2ed573;
}

.global-device-label .device-label-status.working {
  color: #2ed573; /* 绿色表示作业中 */
}

.global-device-label .device-label-status.standby {
  color: #ffa502; /* 黄色表示待命 */
}

.global-device-label .device-label-status.maintenance {
  color: #ff4757; /* 红色表示维修中 */
}

.global-device-label .device-label-process {
  font-size: 14px;
  color: #a0aec0;
}

/* 在全局视图模式下隐藏特定组件 */
.normal-view-mode .container {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: 120px repeat(3, 1fr); /* 固定第一行高度为120px，与其他行自适应 */
  gap: 20px;
  padding: 20px;
  height: 100vh;
}

.global-view-mode .container {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: 120px 1fr; /* 固定第一行为120px，第二行为剩余空间 */
  gap: 20px;
  padding: 20px;
  height: 100vh;
}

/* 全局视图模式下隐藏所有组件，只保留全局地图 */
.global-view-mode .sidebar,  /* 设备列表 */
.global-view-mode .left1,   /* 设备状态和报警信息 */
.global-view-mode .left2,   /* 障碍检测 */
.global-view-mode .center1, /* 视频流 */
.global-view-mode .center2, /* 控制组件 */
.global-view-mode .right1,  /* 视频监控 */
.global-view-mode .right2 { /* 地图 */
  display: none;
}

/* 全局地图区域样式 */
.global-map-area {
  grid-column: 1 / span 4;
  grid-row: 2 / span 3;
  width: 100%;
  height: calc(100vh - 120px); /* 计算剩余高度，减去顶部标题栏高度 */
  position: relative;
  background-color: #0a0e17;
  border-radius: 12px;
  overflow: visible; /* 确保内容不被隐藏 */
  transform: translateY(-10px); /* 微调垂直位置，与单机控制视图对齐 */
  margin-top: 10px; /* 添加一点上边距，与顶部标题栏协调 */
}



.global-map-header {
  position: absolute;
  top: 10px;
  left: 20px;
  z-index: 1001;
  background-color: rgba(21, 27, 45, 0.9);
  padding: 15px 25px;
  border-radius: 12px;
  border: 1px solid #2a3655;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

.global-map-header h2 {
  color: #e0e0e0;
  margin: 0 0 10px 0;
  font-size: 24px;
}

.global-device-stats {
  position: absolute;
  top: 20px;
  right: 20px;
  font-size: 24px;
  color: var(--text-primary);
  z-index: 200;
  background-color: rgba(0, 0, 0, 0.6);
  padding: 10px 20px;
  border-radius: 8px;
  border: 1px solid var(--border-color);
  text-align: right;
  /* 确保相对于全局地图区域定位 */
  transform: translateX(0);
}

/* 按照用户偏好，设备统计信息靠右对齐显示 */
.global-device-stats {
  text-align: right;
}

/* 地图上的设备统计信息覆盖层 */
.global-device-stats-overlay {
  position: absolute;
  top: 20px;
  right: 20px;
  font-size: 24px;
  color: var(--text-primary);
  z-index: 150;
  background-color: rgba(0, 0, 0, 0.6);
  padding: 10px 20px;
  border-radius: 8px;
  border: 1px solid var(--border-color);
  text-align: right;
  /* 按照用户偏好，设备统计信息靠右对齐显示 */
  display: flex;
  justify-content: flex-end;
  align-items: center;
  min-width: 400px;
  box-sizing: border-box;
}

.stats-number {
  color: #00d4ff;
  font-weight: bold;
}

.global-map-content {
  width: 100%;
  height: 100%;
  position: relative;
  overflow: hidden;
  background-color: #0a0e17;
}

.global-device-icon {
  position: absolute;
  width: 40px;
  height: 40px;
  background-color: #00d4ff;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #0a0e17;
  font-weight: bold;
  font-size: 18px;
  cursor: pointer;
  box-shadow: 0 0 15px #00d4ff;
  transition: all 0.3s ease;
  z-index: 10;
}

.global-device-icon:hover {
  transform: scale(1.3);
  z-index: 20;
}

.global-device-label {
  position: absolute;
  top: -75px;
  left: -10px;
  background-color: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 16px;
  white-space: nowrap;
  border: 1px solid #00d4ff;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  min-width: 150px;
  z-index: 15;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

.global-device-label .device-label-name {
  font-weight: 600;
  font-size: 18px;
  color: #00d4ff;
}

.global-device-label .device-label-status {
  font-size: 14px;
  color: #2ed573;
}

.global-device-label .device-label-status.working {
  color: #2ed573; /* 绿色表示作业中 */
}

.global-device-label .device-label-status.standby {
  color: #ffa502; /* 黄色表示待命 */
}

.global-device-label .device-label-status.maintenance {
  color: #ff4757; /* 红色表示维修中 */
}

.global-device-label .device-label-process {
  font-size: 14px;
  color: #a0aec0;
}
/* 定义CSS变量，方便颜色和尺寸管理 */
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

/* 全局样式设置 */
body {
  background-color: #0a0e17;
  color: #e0e0e0;
  overflow: auto;
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  padding: 20px;
  font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
}

/* 主布局网格容器，定义9个区域 */
.container {
  display: grid;
  grid-template-columns: 280px 780px 1920px 780px;
  grid-template-rows: 140px 940px 460px 340px;
  gap: var(--spacing);
  padding: var(--spacing);
  width: 3840px;
  height: 1600px;
  background-color: var(--dark-bg);
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
  position: relative;
}

/* 左侧菜单栏样式 */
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
  min-height: 75px; /* 确保与状态和报警项高度一致 */
  display: flex;
  flex-direction: column;
  justify-content: center;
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

/* 内容区通用标题样式 */
.content-title {
  font-size: 26px;
  font-weight: 600;
  color: var(--primary-color);
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-color);
}

/* 内容区通用卡片样式 */
.content-card {
  background-color: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  padding: 25px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  overflow: hidden;
  position: relative;
}

/* 左1区域样式 */
.left1 {
  grid-column: 2;
  grid-row: 2;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}

/* 设备运行状态网格 - 卡片间距20px */
.status-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 25px;
  flex: 1;
}

/* 状态指标标签样式 */
.status-item {
  background-color: #1a2238;
  border-radius: 10px;
  padding: 18px 15px;
  border-left: 4px solid var(--primary-color);
  transition: all 0.3s ease;
  min-height: 75px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

/* 状态指标悬停效果 */
.status-item:hover {
  transform: translateY(-3px);
  box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
}

/* 状态指标名称样式 */
.status-name {
  font-size: 16px;
  color: var(--text-secondary);
  margin-bottom: 4px;
}

/* 状态指标值样式 */
.status-value {
  font-size: 18px;
  font-weight: 500;
  color: var(--text-primary);
}

/* 报警信息网格 - 卡片间距20px，固定两行高度 */
.alert-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  grid-template-rows: repeat(2, 80px); /* 调整每行高度为80px以适应较小的卡片 */
  gap: 20px;
  flex: 0 0 auto;
  max-height: 200px; /* 调整最大高度以适应两行较小高度 */
  overflow-y: auto; /* 启用垂直滚动 */
}

/* 报警信息标签样式 */
.alert-item {
  background-color: #2a1a2c;
  border-radius: 10px;
  padding: 12px 10px; /* 缩小内边距 */
  border-left: 4px solid var(--danger-color);
  transition: all 0.3s ease;
  min-height: 60px; /* 缩小最小高度 */
  display: flex;
  flex-direction: column;
  justify-content: center;
  word-wrap: break-word; /* 防止文字溢出 */
  overflow: hidden;
}

/* 报警信息悬停效果 */
.alert-item:hover {
  transform: translateY(-3px);
  box-shadow: 0 5px 15px rgba(255, 71, 87, 0.2);
}

/* 隐藏滚动条但保留功能 */
.alert-grid::-webkit-scrollbar {
  width: 8px;
}

.alert-grid::-webkit-scrollbar-track {
  background: #1a2238;
  border-radius: 10px;
}

.alert-grid::-webkit-scrollbar-thumb {
  background: var(--danger-color);
  border-radius: 10px;
}

/* 火狐浏览器滚动条样式 */
.alert-grid {
  scrollbar-width: thin;
  scrollbar-color: var(--danger-color) #1a2238;
}

/* 左2区域样式 */
.left2 {
  grid-column: 2;
  grid-row: 3;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 25px;
}

/* 障碍监测窗口样式 */
.obstacle-window {
  width: 370px;
  height: 410px;
  background-color: #1a2238;
  border-radius: 10px;
  border: 2px solid var(--border-color);
  position: relative;
  overflow: hidden;
  margin: 0 10px;
}

/* 障碍监测窗口标题 */
.window-title {
  position: absolute;
  top: 15px;
  left: 15px;
  font-size: 20px;
  color: var(--primary-color);
  z-index: 2;
}

/* 障碍物动画元素 */
.obstacle {
  position: absolute;
  width: 40px;
  height: 40px;
  background-color: var(--danger-color);
  border-radius: 50%;
  bottom: 30px;
  animation: obstacleMove 4s infinite alternate ease-in-out;
}

/* 左窗口障碍物动画 */
.obstacle-left {
  left: 50px;
  animation-delay: 0.5s;
}

/* 右窗口障碍物动画 */
/* 右窗口障碍物动画 */
.obstacle-right {
  right: 80px;
  animation-delay: 1s;
}

/* 障碍物动画关键帧 */
@keyframes obstacleMove {
  0% { transform: translateY(0px); }
  50% { transform: translateY(-150px); }
  100% { transform: translateY(0px); }
}

/* 中1区域样式 - 去掉边界线动画效果 */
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

/* 视频节点名称样式 - 去掉框线 */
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

/* 方向舵控制区域样式 - 修改：向上移动40px */
.steering-area {
  width: 450px;
  height: 280px;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: -40px; /* 向上移动40px */
}

/* 方向舵盘样式 - 放大12% */
.steering-wheel {
  width: 270px;
  height: 270px;
  border-radius: 50%;
  border: 6px solid var(--border-color);
  position: relative;
  background: radial-gradient(circle at center, #1a2238 0%, #0a0e17 100%);
  box-shadow: 0 0 30px rgba(0, 212, 255, 0.2);
}

/* 方向舵指示器样式 */
.steering-indicator {
  position: absolute;
  width: 40px;
  height: 40px;
  background-color: var(--primary-color);
  border-radius: 50%;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  transition: all 0.5s ease;
  box-shadow: 0 0 20px var(--primary-color);
}

/* 大车正向指示箭头 */
.forward-arrow {
  position: absolute;
  top: 20px;
  left: 50%;
  transform: translateX(-50%);
  color: var(--secondary-color);
  font-size: 36px;
  z-index: 5;
  text-shadow: 0 0 10px var(--secondary-color);
}

/* 方向盘方向标注样式 - 修改：移动到方向盘外 */
.steering-direction {
  position: absolute;
  font-size: 22px;
  color: var(--text-secondary);
  font-weight: 500;
  z-index: 2;
}

/* 前方向标注 - 修改：移动到方向盘外，增加标注 */
.direction-front {
  top: -40px;
  left: 50%;
  transform: translateX(-50%);
}

/* 前方向标注小字 */
.direction-front::after {
  content: '(大车正向)';
  display: block;
  font-size: 14px;
  color: var(--text-secondary);
  text-align: center;
  margin-top: 2px;
  opacity: 0.7;
}

/* 后方向标注 - 修改：移动到方向盘外 */
.direction-back {
  bottom: -40px;
  left: 50%;
  transform: translateX(-50%);
}

/* 左方向标注 - 修改：移动到方向盘外 */
.direction-left {
  left: -40px;
  top: 50%;
  transform: translateY(-50%);
}

/* 右方向标注 - 修改：移动到方向盘外 */
.direction-right {
  right: -40px;
  top: 50%;
  transform: translateY(-50%);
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
  font-weight: 600;
  box-shadow: 0 0 15px rgba(0, 212, 255, 0.5);
}

/* 控制权按钮激活状态悬停效果 */
.control-btn.active:hover {
  background-color: #00b8e6;
}

/* 右1区域 */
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

/* 视频节点标题样式 */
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

/* 右2区域样式 */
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

/* 全局设备图标悬停效果 - 与HTML原型一致 */
.global-device-icon:hover {
  transform: scale(1.3); /* 与HTML原型一致 */
  z-index: 20;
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

/* 由于HTML文件使用固定尺寸，我们暂时简化响应式设计 */
/* 响应式设计 */
@media (max-width: 1200px) {
  .container {
    width: 100vw;
    height: 100vh;
    grid-template-columns: 1fr;
    grid-template-rows: auto 1fr;
  }

  .sidebar {
    grid-column: 1;
    grid-row: 2;
  }

  .status-section {
    grid-column: 1;
    grid-row: 3;
  }

  .video-main-area {
    grid-column: 1;
    grid-row: 4;
  }

  .control-panel {
    grid-column: 1;
    grid-row: 5;
  }

  .video-surveillance-area {
    grid-column: 1;
    grid-row: 6;
  }

  .map-area {
    grid-column: 1;
    grid-row: 7;
  }
  
  .main-actions-bar {
    grid-column: 1;
    grid-row: 8;
  }
}

@media (max-width: 900px) {
  .container {
    width: 100vw;
    height: 100vh;
    grid-template-columns: 1fr;
    grid-template-rows: auto 1fr;
  }

  .sidebar {
    grid-column: 1;
    grid-row: 2;
  }

  .status-section {
    grid-column: 1;
    grid-row: 3;
  }

  .video-main-area {
    grid-column: 1;
    grid-row: 4;
  }

  .control-panel {
    grid-column: 1;
    grid-row: 5;
  }

  .video-surveillance-area {
    grid-column: 1;
    grid-row: 6;
  }

  .map-area {
    grid-column: 1;
    grid-row: 7;
  }

  .main-actions-bar {
    grid-column: 1;
    grid-row: 8;
    flex-direction: column;
    align-items: center;
  }

  .action-buttons {
    flex-direction: column;
    align-items: center;
  }
}

@media (max-width: 600px) {
  .container {
    width: 100vw;
    height: 100vh;
    grid-template-columns: 1fr;
    grid-template-rows: auto 1fr;
  }

  .sidebar {
    grid-column: 1;
    grid-row: 2;
  }

  .status-section {
    grid-column: 1;
    grid-row: 3;
  }

  .video-main-area {
    grid-column: 1;
    grid-row: 4;
  }

  .control-panel {
    grid-column: 1;
    grid-row: 5;
  }

  .video-surveillance-area {
    grid-column: 1;
    grid-row: 6;
  }

  .map-area {
    grid-column: 1;
    grid-row: 7;
  }

  .sidebar {
    padding: 10px;
  }

  .sidebar-title {
    font-size: 18px;
    margin-bottom: 10px;
  }

  .device-item {
    padding: 10px;
    margin: 5px 0;
  }

  .status-section {
    padding: 10px;
  }

  .content-title {
    font-size: 16px;
    margin-bottom: 10px;
  }

  .streamer-controls {
    flex-direction: column;
    gap: 10px;
    padding: 10px;
  }

  .form-group {
    flex-direction: column;
    gap: 5px;
  }

  .button {
    padding: 8px 16px;
    font-size: 14px;
  }

  .streams-grid {
    grid-template-columns: 1fr;
  }

  .video-container {
    flex: 1;
    min-height: 0;
    min-width: 0;
    height: 100%;
    padding: 0;
    margin: 0;
    border: none;
    background-color: #000;
    box-sizing: border-box;
  }

  .operation-hint {
    font-size: 16px;
    padding: 5px 10px;
  }

  .main-actions-bar {
    grid-column: 1;
    grid-row: 8;
    padding: 10px;
  }

  .action-buttons {
    gap: 10px;
  }
}



/* 主应用容器样式 - 保持原有布局 */
#app {
  height: 100vh;
  width: 100vw;
  overflow: hidden;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
  font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
}
</style>