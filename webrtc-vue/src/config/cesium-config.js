// Cesium配置文件
export const cesiumConfig = {
  // 离线地图服务配置
  offlineImagery: {
    // 如果您有本地瓦片服务，可以配置如下
    // url: '/tiles/{z}/{x}/{y}.png',  // 本地瓦片服务URL模板
    // 这里使用示例配置，您需要根据实际的离线地图服务进行调整
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', // 示例在线服务，实际使用时替换为离线服务
    maximumLevel: 18,
    minimumLevel: 0,
    rectangle: { // 中国区域的边界框
      west: 73.0,
      south: 15.0,
      east: 135.0,
      north: 54.0
    }
  },
  
  // Cesium Viewer配置
  viewerOptions: {
    animation: false, // 隐藏动画控件
    baseLayerPicker: false, // 隐藏图层选择器
    fullscreenButton: false, // 隐藏全屏按钮
    geocoder: false, // 隐藏地理编码器
    homeButton: false, // 隐藏主页按钮
    infoBox: false, // 隐藏信息框
    sceneModePicker: false, // 隐藏场景模式选择器
    selectionIndicator: false, // 隐藏选择指示器
    timeline: false, // 隐藏时间线
    navigationHelpButton: false, // 隐藏导航帮助按钮
    creditsDisplay: false, // 隐藏版权信息
    shouldAnimate: false, // 禁用动画
    scene3DOnly: false, // 支持2D/3D模式
    shadows: false, // 禁用阴影
    skyAtmosphere: false, // 禁用天空大气层
    skyBox: false, // 禁用天空盒
    useBrowserRecommendedResolution: true // 使用浏览器推荐分辨率
  },
  
  // 默认视角配置
  defaultView: {
    destination: {
      // 默认视角设置为中国中心
      x: -2626882.90510512,
      y: 4651241.37708893,
      z: 3295755.11866402
    },
    orientation: {
      heading: 0.03432913960036047,
      pitch: -0.5623772429252114,
      roll: 6.283185307179586
    }
  },
  
  // 设备标记样式
  deviceMarker: {
    pixelSize: 10,
    color: '#00d4ff', // 使用与界面一致的主色调
    outlineColor: '#ffffff',
    outlineWidth: 2,
    heightReference: 0 // Clamp to ground
  },
  
  // 高亮设备标记样式
  highlightedDeviceMarker: {
    pixelSize: 15,
    color: '#ffff00', // 黄色表示选中
    outlineColor: '#ffffff',
    outlineWidth: 3,
    heightReference: 0
  }
};