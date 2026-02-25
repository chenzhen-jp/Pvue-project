/**
 * Cesium 地图组件工具函数
 * 用于减少 GlobalMapView.vue 和 mapview.vue 之间的重复代码
 */

/**
 * 创建设备标签元素
 * @param {Object} device - 设备对象
 * @param {number} index - 设备索引
 * @returns {HTMLElement} 标签元素
 */
export function createDeviceLabelElement(device, index) {
  // 根据设备状态确定标记颜色
  let pointColor, borderColor;
  // 将状态文本转换为小写并去除空格，以便更灵活匹配
  const status = String(device.status).toLowerCase().trim();

  if (status.includes('作业中') || status.includes('working') || status.includes('工作中') || status.includes('active')) {
    pointColor = '#4CAF50'; // 绿色
    borderColor = '#2E7D32';
  } else if (status.includes('待命') || status.includes('standby') || status.includes('空闲') || status.includes('ready') || status.includes('待命中')) {
    pointColor = '#FFEB3B'; // 黄色
    borderColor = '#F57F17';
  } else if (status.includes('维修') || status.includes('maintenance') || status.includes('故障') || status.includes('repair')) {
    pointColor = '#F44336'; // 红色
    borderColor = '#D32F2F';
  } else {
    // 如果状态不符合上述任何一种，根据状态文字特征判断
    pointColor = '#4CAF50'; // 默认为绿色（作业中）
    borderColor = '#2E7D32';
  }

  // 创建独立的HTML元素作为标签，以确保其始终可见
  const labelElement = document.createElement('div');
  labelElement.className = 'custom-device-label';
  labelElement.innerHTML = `
    <div class="device-point" style="width: 15px; height: 15px; background-color: ${pointColor}; border: 2px solid ${borderColor}; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 10px; color: white; font-weight: bold;">${device.id || index + 1}</div>
    <div class="device-text" style="color: white; background: rgba(0,0,0,0.6); padding: 4px 8px; border-radius: 4px; font-size: 14px; font-family: monospace; margin-top: 5px;">${device.name || '设备' + (index + 1)}<br>${device.status || '未知状态'}</div>
  `;
  labelElement.style.position = 'absolute';
  labelElement.style.zIndex = '1000';
  labelElement.style.pointerEvents = 'none'; // 允许鼠标事件穿透
  labelElement.style.transform = 'translate(-50%, -100%)'; // 居中对齐并位于坐标点上方
  labelElement.style.display = 'flex';
  labelElement.style.flexDirection = 'column';
  labelElement.style.alignItems = 'center';

  return labelElement;
}

/**
 * 创建设备标签元素（固定颜色）
 * @param {Object} device - 设备对象
 * @param {number} index - 设备索引
 * @param {string} deviceId - 设备ID
 * @returns {HTMLElement} 标签元素
 */
export function createDeviceLabelElementFixedColor(device, index, deviceId) {
  // 创建独立的HTML元素作为标签，以确保其始终可见
  const labelElement = document.createElement('div');
  labelElement.className = 'custom-device-label';
  labelElement.dataset.deviceId = deviceId || device.id || index; // 添加设备ID标识
  labelElement.innerHTML = `
    <div class="device-point" style="width: 15px; height: 15px; background-color: lightgreen; border: 2px solid green; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 10px; color: white; font-weight: bold;">${device.id || index + 1}</div>
    <div class="device-text" style="color: white; background: rgba(0,0,0,0.6); padding: 4px 8px; border-radius: 4px; font-size: 14px; font-family: monospace; margin-top: 5px;">${device.name || '设备' + (index + 1)}<br>${device.status || '未知状态'}</div>
  `;
  labelElement.style.position = 'absolute';
  labelElement.style.zIndex = '1000';
  labelElement.style.pointerEvents = 'none'; // 允许鼠标事件穿透
  labelElement.style.transform = 'translate(-50%, -100%)'; // 居中对齐并位于坐标点上方
  labelElement.style.display = 'flex';
  labelElement.style.flexDirection = 'column';
  labelElement.style.alignItems = 'center';

  return labelElement;
}

/**
 * 更新标签位置的函数
 * @param {Object} viewer - Cesium viewer 实例
 * @param {number} longitude - 经度
 * @param {number} latitude - 纬度
 * @param {HTMLElement} labelElement - 标签元素
 * @param {boolean} isComponentDestroyed - 组件是否已销毁
 */
export function updateLabelPosition(viewer, longitude, latitude, labelElement, isComponentDestroyed = false) {
  if (isComponentDestroyed || !viewer || !labelElement) return;

  try {
    // 将世界坐标转换为窗口坐标
    const Cesium = window.Cesium;
    const position = Cesium.Cartesian3.fromDegrees(longitude, latitude);
    const windowPosition = viewer.scene.cartesianToCanvasCoordinates(position);

    if (windowPosition && !isNaN(windowPosition.x) && !isNaN(windowPosition.y)) {
      // 设置标签位置
      labelElement.style.left = `${windowPosition.x}px`;
      labelElement.style.top = `${windowPosition.y}px`;
      labelElement.style.display = 'flex'; // 显示标签
    } else {
      // 如果坐标转换失败，尝试使用相机距离估算位置
      const camera = viewer.scene.camera;
      
      // 检查点是否在可视区域内
      const cullingVolume = viewer.scene.camera.computeCullingVolume(camera.position, camera.direction, camera.up);
      const visibility = cullingVolume.computeVisibility(
        Cesium.BoundingSphere.fromPoints([position])
      );

      if (visibility !== Cesium.Intersect.OUTSIDE) {
        // 如果点在相机视野内，尝试计算屏幕坐标
        const computedPosition = viewer.scene.cartesianToCanvasCoordinates(position);
        if (computedPosition) {
          labelElement.style.left = `${computedPosition.x}px`;
          labelElement.style.top = `${computedPosition.y}px`;
          labelElement.style.display = 'flex';
        } else {
          labelElement.style.display = 'none';
        }
      } else {
        labelElement.style.display = 'none'; // 隐藏标签（如果不在视野内）
      }
    }
  } catch (e) {
    console.warn('更新标签位置失败:', e);
    // 发生错误时仍然尝试显示标签
    try {
      const Cesium = window.Cesium;
      const position = Cesium.Cartesian3.fromDegrees(longitude, latitude);
      const computedPosition = viewer.scene.cartesianToCanvasCoordinates(position);
      if (computedPosition) {
        labelElement.style.left = `${computedPosition.x}px`;
        labelElement.style.top = `${computedPosition.y}px`;
        labelElement.style.display = 'flex';
      } else {
        labelElement.style.display = 'none';
      }
    } catch (e2) {
      labelElement.style.display = 'none';
    }
  }
}

/**
 * 添加相机事件监听器以更新标签位置
 * @param {Object} viewer - Cesium viewer 实例
 * @param {Function} updateLabelPositionFn - 更新标签位置的函数
 * @returns {Object} 包含事件处理器的对象
 */
export function addCameraEventListeners(viewer, updateLabelPositionFn) {
  // 监听相机移动事件以更新标签位置
  const moveHandler = () => {
    updateLabelPositionFn();
  };

  viewer.camera.moveStart.addEventListener(moveHandler);
  viewer.camera.moveEnd.addEventListener(moveHandler);

  // 监听帧渲染事件以更新标签位置
  const preRenderHandler = () => {
    updateLabelPositionFn();
  };
  viewer.scene.preRender.addEventListener(preRenderHandler);

  return {
    moveHandler,
    preRenderHandler
  };
}

/**
 * 移除相机事件监听器
 * @param {Object} viewer - Cesium viewer 实例
 * @param {Object} handlers - 包含事件处理器的对象
 */
export function removeCameraEventListeners(viewer, handlers) {
  if (handlers.moveHandler) {
    viewer.camera.moveStart.removeEventListener(handlers.moveHandler);
    viewer.camera.moveEnd.removeEventListener(handlers.moveHandler);
  }
  if (handlers.preRenderHandler) {
    viewer.scene.preRender.removeEventListener(handlers.preRenderHandler);
  }
}

/**
 * 高亮选中的设备
 * @param {Object} viewer - Cesium viewer 实例
 * @param {number} deviceId - 设备ID
 */
export function highlightSelectedDevice(viewer, deviceId) {
  if (!viewer || !window.Cesium) return;

  // 遍历所有设备实体，重置颜色
  viewer.entities.values.forEach(entity => {
    if (entity.id && entity.id.startsWith && entity.id.startsWith('device-')) {
      // 重置标签样式
      const labelElement = entity._customLabelElement;
      if (labelElement) {
        labelElement.classList.remove('highlighted');
        // 重置默认样式
        const devicePoint = labelElement.querySelector('.device-point');
        if (devicePoint) {
          devicePoint.style.backgroundColor = devicePoint.dataset.originalBgColor || 'lightgreen';
          devicePoint.style.borderColor = devicePoint.dataset.originalBorderColor || 'green';
          devicePoint.style.boxShadow = 'none';
          devicePoint.style.transform = 'scale(1)';
        }
      }
    }
  });

  // 高亮选中的设备
  if (deviceId !== null && deviceId !== undefined) {
    const entityId = `device-${deviceId}`;
    const entity = viewer.entities.getById(entityId);

    if (entity) {
      // 高亮标签样式
      const labelElement = entity._customLabelElement;
      if (labelElement) {
        labelElement.classList.add('highlighted');
        const devicePoint = labelElement.querySelector('.device-point');
        if (devicePoint) {
          // 保存原始颜色
          if (!devicePoint.dataset.originalBgColor) {
            const originalStyle = window.getComputedStyle(devicePoint);
            devicePoint.dataset.originalBgColor = originalStyle.backgroundColor;
            devicePoint.dataset.originalBorderColor = originalStyle.borderColor;
          }
          devicePoint.style.backgroundColor = 'yellow';
          devicePoint.style.borderColor = 'orange';
          devicePoint.style.boxShadow = '0 0 10px yellow';
          devicePoint.style.transform = 'scale(1.2)';
        }
      }
    }
  }

  // 强制刷新场景
  viewer.scene.requestRender();
}

/**
 * 确保Cesium库已加载的函数
 * @returns {Promise} Cesium对象的Promise
 */
export function ensureCesiumLoaded() {
  return new Promise((resolve, reject) => {
    const checkCesium = () => {
      if (window.Cesium) {
        resolve(window.Cesium);
      } else if (document.querySelector('#cesiumScript')) {
        // 如果脚本已插入但未加载完成，继续等待
        setTimeout(checkCesium, 100);
      } else {
        // 动态插入Cesium库脚本
        const script = document.createElement('script');
        script.id = 'cesiumScript';
        script.src = './cesium/Cesium.js';  // 使用相对路径
        script.onload = () => {
          if (window.Cesium) {
            resolve(window.Cesium);
          } else {
            reject(new Error('Cesium object not found after loading'));
          }
        };
        script.onerror = () => {
          reject(new Error('Failed to load Cesium script'));
        };
        document.head.appendChild(script);
      }
    };
    checkCesium();
  });
}

/**
 * 初始化Cesium Viewer的通用配置
 * @param {string} containerId - 容器ID
 * @param {Object} options - 配置选项
 * @returns {Object} Cesium Viewer实例
 */
export function initializeCesiumViewer(containerId, options = {}) {
  const Cesium = window.Cesium;
  
  // 禁用Cesium Ion相关功能
  if (Cesium && Cesium.Ion) {
    Cesium.Ion.defaultAccessToken = '';
    Cesium.Ion.defaultServer = null;
    Cesium.Ion.dropAssetFromCache = true;
  }

  // 创建viewer实例
  const viewer = new Cesium.Viewer(containerId, {
    infoBox: false,  // 隐藏信息框
    selectionIndicator: false,  // 隐藏选择指示器
    terrainProvider: new Cesium.EllipsoidTerrainProvider(), // 使用椭球体地形
    imageryProvider: false, // 稍后添加自定义图层
    baseLayerPicker: false,
    geocoder: false,
    navigationHelpButton: false,
    shouldAnimate: false,
    homeButton: false,
    sceneModePicker: false,
    timeline: false,
    animation: false,
    fullscreenButton: false,
    vrButton: false,
    shadows: false,
    skyAtmosphere: false,
    fog: false,
    creditContainer: undefined,
    sceneMode: Cesium.SceneMode.SCENE2D,  // 设置为2D模式
    scene: {
      showRenderTime: false,
      showFrameRate: false,
      orderIndependentTranslucency: true // 确保标签正确渲染
    },
    useBrowserRecommendedResolution: true, // 使用浏览器推荐分辨率
    requestRenderMode: true, // 使用请求渲染模式，提高性能
    maximumRenderTimeChange: Infinity, // 禁用最大渲染时间变化，提高稳定性
    automaticallyTrackDataSourceClocks: false,
    depthTestAgainstTerrain: false, // 优化标签渲染性能
    ...options.viewerOptions // 允许覆盖默认选项
  });

  // 确保标签总是可见
  viewer.scene.globe.depthTestAgainstTerrain = false;
  viewer.scene.preRender.addEventListener(function() {
    viewer.scene.eyeSeparation = 0.0;
  });

  return viewer;
}

/**
 * 添加影像图层
 * @param {Object} viewer - Cesium viewer 实例
 * @param {Array} imageryProviders - 影像提供者数组
 */
export function addImageryLayers(viewer, imageryProviders) {
  // 首先移除所有默认图层
  viewer.scene.imageryLayers.removeAll();

  // 添加提供的影像图层
  imageryProviders.forEach(provider => {
    const layer = viewer.imageryLayers.addImageryProvider(provider);
    layer.alpha = 1.0;
  });

  // 确保光照设置正确
  viewer.scene.globe.enableLighting = false;
  viewer.scene.globe.depthTestAgainstTerrain = false;
}

/**
 * 创建影像提供者
 * @param {Object} config - 影像提供者配置
 * @returns {Object} 影像提供者实例
 */
export function createImageryProvider(config) {
  const Cesium = window.Cesium;
  
  // 根据tilingScheme类型创建适当的切片方案
  let tilingScheme;
  if (config.tilingScheme === 'WebMercatorTilingScheme') {
    tilingScheme = new Cesium.WebMercatorTilingScheme();
  } else {
    tilingScheme = new Cesium.GeographicTilingScheme({
      numberOfLevelZeroTilesX: config.numberOfLevelZeroTilesX || 2,
      numberOfLevelZeroTilesY: config.numberOfLevelZeroTilesY || 1,
      rectangle: Cesium.Rectangle.fromDegrees(-180.0, -90.0, 180.0, 90.0)
    });
  }
  
  // 创建影像提供者
  const provider = new Cesium.UrlTemplateImageryProvider({
    url: config.url,
    tilingScheme: tilingScheme,
    fileExtension: config.fileExtension || 'jpg',
    minimumLevel: config.minimumLevel || 0,
    maximumLevel: config.maximumLevel || 18,
    flipY: config.flipY !== undefined ? config.flipY : true,
    requestTimeout: config.requestTimeout || 30000,
    rectangle: config.rectangle // 直接在构造函数中设置rectangle
  });
  
  // 添加tile加载失败事件处理
  if (provider.tileLoadError && typeof provider.tileLoadError.addEventListener === 'function') {
    provider.tileLoadError.addEventListener((tileProvider, tile, error) => {
      // 忽略404错误，这是正常的（当地图瓦片不存在时）
      if (error && error.statusCode !== 404) {
        console.warn('地图瓦片加载失败:', error);
      }
    });
  }
  
  return provider;
}

/**
 * 创建多个影像提供者
 * @param {Array} configs - 影像提供者配置数组
 * @returns {Array} 影像提供者实例数组
 */
export function createMultipleImageryProviders(configs) {
  return configs.map(config => createImageryProvider(config));
}