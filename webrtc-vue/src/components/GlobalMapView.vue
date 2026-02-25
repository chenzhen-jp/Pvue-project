<template>
  <div class="global-map-container" id="cesiumGlobalContainer">
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import {
  ensureCesiumLoaded,
  initializeCesiumViewer,
  addImageryLayers,
  createDeviceLabelElement,
  updateLabelPosition,
  addCameraEventListeners,
  highlightSelectedDevice
} from '@/utils/cesiumUtils'

export default {
  name: 'GlobalMapView',
  props: {
    globalDevices: {
      type: Array,
      default: () => []
    },
    // 当前选中的设备ID
    selectedDeviceId: {
      type: Number,
      default: null
    }
  },
  setup(props) {
    // 响应式数据
    const loadingVisible = ref(false)
    const loadingInfo = ref('')
    const progressBarWidth = ref(0)
    
    // 组件是否已销毁标志
    let isComponentDestroyed = false
    
    // 保存事件处理器引用，以便在卸载时移除
    let resizeHandler = null;
    const deviceEventHandlers = []; // 存储设备相关的事件处理器

    // Cesium相关
    let viewer = null

    // 初始化Cesium
    const initializeCesium = async () => {
      try {
        // 等待Cesium库加载完成
        const Cesium = await ensureCesiumLoaded();
        
        console.log('Cesium库已加载');

        // 确保DOM元素已渲染
        await nextTick();
        
        // 延迟一段时间以确保DOM完全渲染
        await new Promise(resolve => setTimeout(resolve, 100));

        // 确认DOM元素存在
        const containerElement = document.getElementById('cesiumGlobalContainer');
        if (!containerElement) {
          throw new Error('Cesium容器元素不存在');
        }

        loadingInfo.value = '正在初始化Cesium Viewer...'

        // 初始化viewer
        viewer = initializeCesiumViewer('cesiumGlobalContainer');
        
        // 初始化视角控制标志
        viewer._initialFocusDone = false;
        
        // 创建影像提供者
        const baseImageryProvider = new Cesium.UrlTemplateImageryProvider({
          url: "/map/{z}/{x}/{reverseY}.jpg",
          tilingScheme: new Cesium.GeographicTilingScheme({
            numberOfLevelZeroTilesX: 2,
            numberOfLevelZeroTilesY: 1,
            rectangle: Cesium.Rectangle.fromDegrees(-180.0, -90.0, 180.0, 90.0)
          }),
          fileExtension: 'jpg',
          minimumLevel: 0,
          maximumLevel: 7, // 根据tilemapresource.xml文件，最大级别为7
          flipY: true, // TMS瓦片需要翻转Y轴
          requestTimeout: 30000
        })
        
        // 创建局部区域影像提供者（如果需要叠加局部影像）
        const localAreaImageryProvider = new Cesium.UrlTemplateImageryProvider({
          url: "/data_map2/{z}/{x}/{y}.png", // 局部区域影像
          tilingScheme: new Cesium.WebMercatorTilingScheme(),
          fileExtension: 'png',
          minimumLevel: 0,
          maximumLevel: 24,
          flipY: false, // PNG瓦片通常不需要翻转Y轴
          requestTimeout: 30000,
          rectangle: Cesium.Rectangle.fromDegrees(
            87.61151193334942, // west
            44.60041287697412, // south
            87.61988798888761, // east
            44.606265725047834  // north
          )
        })
        
        // 确保局部影像层在基础影像层之上
        localAreaImageryProvider.enableLighting = false;

        // 添加影像层
        addImageryLayers(viewer, [baseImageryProvider, localAreaImageryProvider]);



        // 确保场景完全填充容器
        if (viewer && viewer.scene) {
          // 确保场景画布填充整个容器
          const canvas = viewer.canvas;
          canvas.style.width = '100%';
          canvas.style.height = '100%';
          canvas.style.display = 'block';
          
          // 确保场景的渲染区域填充整个画布
          viewer.scene.postRender.addEventListener(function() {
            viewer.resolutionScale = window.devicePixelRatio;
          });
          
          // 设置场景以完全填充容器
          viewer.scene.screenSpaceCameraController.maximumZoomDistance = 10000000;
          viewer.scene.screenSpaceCameraController.minimumZoomDistance = 1000;
          
          // 确保场景相机控制范围适合全局显示
          viewer.scene.screenSpaceCameraController.enableCollisionDetection = false;
        }

        // 确保在组件完全渲染后调整Cesium容器大小
        setTimeout(() => {
          if (viewer && viewer.container) {
            // 手动触布布局更新
            viewer.resize();
            
            // 设置相机到data_map区域中心位置，确保球体居中显示
            const centerX = (87.61151193334942 + 87.61988798888761) / 2;
            const centerY = (44.60041287697412 + 44.606265725047834) / 2;
            
            // 只有在初次加载时才设置默认视角
            if (!viewer._initialFocusDone) {
              // 设置2D地图视图
              viewer.camera.setView({
                destination: Cesium.Rectangle.fromDegrees(
                  centerX - 0.1, // west
                  centerY - 0.1, // south
                  centerX + 0.1, // east
                  centerY + 0.1  // north
                )
              });
              
              // 确保球体始终居中
              setTimeout(() => {
                if (viewer && viewer.container) {
                  // 再次强制设置视角确保居中
                  viewer.camera.setView({
                    destination: Cesium.Rectangle.fromDegrees(
                      centerX - 0.1, // west
                      centerY - 0.1, // south
                      centerX + 0.1, // east
                      centerY + 0.1  // north
                    )
                  });
                  
                  // 强制刷新视图
                  viewer.scene.requestRender();
                }
              }, 100);
            }
            
            // 再次确保容器大小正确
            setTimeout(() => {
              if (viewer && viewer.container) {
                viewer.resize();
              }
            }, 500);
          }
        }, 300); // 延迟执行，确保DOM完全渲染

        // 加载KML文件
        loadKmlFile(Cesium);

        console.log('Cesium全局视图初始化完成')
        loadingInfo.value = 'Cesium全局视图初始化完成'

        // 监听props变化并更新设备标记
        watch(() => props.globalDevices, (newDevices) => {
          console.log('全局设备数据发生变化，数量:', newDevices?.length || 0);
          if (viewer && window.Cesium) {
            updateDeviceMarkers(window.Cesium);
            
            // 设备位置更新后强制刷新场景以确保标签显示
            setTimeout(() => {
              if (viewer && viewer.scene) {
                viewer.scene.requestRender();
                
                // 额外的渲染调用
                setTimeout(() => {
                  viewer.scene.requestRender();
                }, 200);
              }
            }, 100);
          }
        }, { deep: true })
        
        // 在初始化完成后，触发一次数据更新，确保如果有数据则立即显示
        setTimeout(() => {
          if (props.globalDevices && props.globalDevices.length > 0 && viewer && window.Cesium) {
            updateDeviceMarkers(window.Cesium);
            
            // 只有在首次加载时才自动聚焦到设备位置，后续不自动重置视角
            if (!viewer._initialFocusDone) {
              setTimeout(() => {
                try {
                  // 获取所有设备实体
                  const deviceEntities = [];
                  viewer.entities.values.forEach(entity => {
                    if (entity.id && entity.id.startsWith && entity.id.startsWith('device-')) {
                      deviceEntities.push(entity);
                    }
                  });
                  
                  if (deviceEntities.length > 0) {
                    viewer.zoomTo(deviceEntities);
                    viewer._initialFocusDone = true; // 标记已完成初始聚焦
                  }
                } catch (e) {
                  console.log('无法自动缩放到设备位置，使用默认视图');
                }
              }, 100);
            }
          }
        }, 100);

        // 强制刷新场景以确保标签显示
        setTimeout(() => {
          if (viewer && viewer.scene) {
            viewer.scene.requestRender();
            
            // 额外的刷新调用
            setTimeout(() => {
              viewer.scene.requestRender();
            }, 200);
          }
        }, 100);

        // 隐藏加载遮罩
        setTimeout(() => {
          loadingVisible.value = false
        }, 500)

      } catch (error) {
        console.error('Cesium全局视图初始化失败:', error)
        loadingInfo.value = 'Cesium全局视图初始化失败: ' + error.message
        setTimeout(() => {
          loadingVisible.value = false
        }, 500)
      }
    }

    // 加载KML文件的函数
    const loadKmlFile = async (Cesium) => {
      try {
        if (!viewer) {
          console.error('Cesium viewer not initialized');
          return;
        }

        // 检查KML文件是否存在
        const response = await fetch('/kml_file/roadmap_south.kml');
        if (!response.ok) {
          console.warn('KML文件不存在，跳过加载:', response.status);
          return;
        }

        // 加载KML文件
        const kmlDataSource = await Cesium.KmlDataSource.load('/kml_file/roadmap_south.kml', {
          camera: viewer.scene.camera,
          canvas: viewer.scene.canvas
        });

        // 添加数据源到viewer
        viewer.dataSources.add(kmlDataSource);

        console.log('KML文件加载成功');
      } catch (error) {
        console.warn('KML文件加载失败，跳过加载:', error.message); // 使用warn而不是error，因为这不是致命错误
      }
    };



    // 更新设备标记
    const updateDeviceMarkers = (Cesium) => {
      if (!viewer || isComponentDestroyed) return;
      
      // 清除现有的设备标记 - 遍历并删除所有以'device-'开头的实体
      if (viewer.entities) {
        const entitiesToRemove = [];
        viewer.entities.values.forEach(entity => {
          if (entity.id && entity.id.startsWith && entity.id.startsWith('device-')) {
            // 移除旧实体的事件监听器
            if (entity._moveHandler) {
              viewer.camera.moveStart.removeEventListener(entity._moveHandler);
              viewer.camera.moveEnd.removeEventListener(entity._moveHandler);
            }
            if (entity._preRenderHandler) {
              viewer.scene.preRender.removeEventListener(entity._preRenderHandler);
            }
            entitiesToRemove.push(entity);
          }
        });
        
        // 删除所有设备相关的实体
        entitiesToRemove.forEach(entity => {
          viewer.entities.remove(entity);
        });
      }
      
      // 清除之前添加的自定义标签HTML元素
      const existingLabels = document.querySelectorAll('.custom-device-label');
      existingLabels.forEach(el => el.remove());
      
      // 添加新的设备标记
      const addedEntities = [];
      props.globalDevices.forEach((device, index) => {
        if (isComponentDestroyed) return; // 在循环中也要检查组件是否已销毁
        
        // 确保设备有经纬度信息，适配IndexPage.vue传递的实际数据结构
        let longitude, latitude;
        
        // 首先检查是否是 { position: { longitude, latitude } } 结构（与mapview兼容）
        if (device.position && typeof device.position === 'object' && device.position.longitude !== undefined && device.position.latitude !== undefined) {
          longitude = device.position.longitude;
          latitude = device.position.latitude;
          console.log(`设备 ${device.id || device.name || index} 使用 position.lng/lat 结构: ${longitude}, ${latitude}`);
        } 
        // 然后检查是否是 { longitude, latitude } 结构（IndexPage实际传递的）
        else if (device.longitude !== undefined && device.latitude !== undefined) {
          longitude = device.longitude;
          latitude = device.latitude;
          console.log(`设备 ${device.id || device.name || index} 使用 lng/lat 结构: ${longitude}, ${latitude}`);
        } 
        // 再检查是否是 { position: { lng, lat } } 结构（另一种常见格式）
        else if (device.position && typeof device.position === 'object' && device.position.lng !== undefined && device.position.lat !== undefined) {
          longitude = device.position.lng;
          latitude = device.position.lat;
          console.log(`设备 ${device.id || device.name || index} 使用 position.lng/lat 结构: ${longitude}, ${latitude}`);
        }
        // 最后检查是否是 { lng, lat } 结构
        else if (device.lng !== undefined && device.lat !== undefined) {
          longitude = device.lng;
          latitude = device.lat;
          console.log(`设备 ${device.id || device.name || index} 使用 lng/lat 结构: ${longitude}, ${latitude}`);
        }
        // 如果以上结构都不匹配，则跳过设备
        else {
          console.log(`设备 ${device.id || device.name || index} 缺少经纬度信息，跳过显示`, device);
          console.log('可用的设备属性:', Object.keys(device));
          return;
        }
        
        // 确保经纬度是有效的数字
        if (isNaN(Number(longitude)) || isNaN(Number(latitude))) {
          console.log(`设备 ${device.id} 的经纬度无效，跳过显示: longitude=${longitude}, latitude=${latitude}`);
          return;
        }
        
        const entityId = `device-${device.id || index}`;
        
        // 确保实体ID唯一，避免重复添加
        let existingEntity = viewer.entities.getById(entityId);
        if (existingEntity) {
          viewer.entities.remove(existingEntity);
        }
        
        // 使用共享工具函数创建标签元素
        const labelElement = createDeviceLabelElement(device, index);
        
        // 添加到Cesium容器中
        const cesiumContainer = document.getElementById('cesiumGlobalContainer');
        if (isComponentDestroyed) return; // 确保在添加元素前组件未被销毁
        cesiumContainer.appendChild(labelElement);
        
        // 添加Cesium实体使用透明点用于坐标定位，与mapview.vue保持一致
        const entity = viewer.entities.add({
          id: entityId,
          name: device.name || `设备${index + 1}`,
          position: Cesium.Cartesian3.fromDegrees(
            longitude, 
            latitude, 
            (device.position && device.position.height) || 0
          ),
          point: {
            pixelSize: 1, // 使用透明点用于坐标定位，与mapview.vue保持一致
            color: Cesium.Color.TRANSPARENT, // 透明，与mapview.vue保持一致
            outlineColor: Cesium.Color.TRANSPARENT, // 透明边框，与mapview.vue保持一致
            outlineWidth: 0,
            heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
            show: true // 确保点标记是可见的，与mapview.vue保持一致
          }
        });
        
        // 存储标签元素引用以便后续更新
        entity._customLabelElement = labelElement;
        
        // 创建更新标签位置的函数
        const updateLabelPositionFn = () => {
          updateLabelPosition(viewer, longitude, latitude, labelElement, isComponentDestroyed);
        };
        
        // 初始更新位置
        setTimeout(() => {
          if (!isComponentDestroyed) {
            updateLabelPositionFn();
          }
        }, 100); // 延迟执行以确保场景已初始化
        
        // 添加相机事件监听器
        const handlers = addCameraEventListeners(viewer, updateLabelPositionFn);
        
        // 将事件处理器存储到实体上，以便后续清理
        entity._moveHandler = handlers.moveHandler;
        entity._preRenderHandler = handlers.preRenderHandler;
        
        

        
        console.log(`设备标签已添加: ${entityId}, 位置: (${longitude}, ${latitude}), 名称: ${device.name || `设备${index + 1}`}`);
        
        // 确保实体已添加
        setTimeout(() => {
          if (viewer && viewer.entities && viewer.entities.getById(entityId)) {
            console.log(`实体 ${entityId} 已成功添加到viewer`);
          } else {
            console.log(`实体 ${entityId} 添加失败`);
          }
        }, 500);
        
        addedEntities.push(entity);
      });
      
      // 如果添加了设备实体，并且尚未进行初始缩放，则调整视图以包含所有设备
      if (addedEntities.length > 0 && !viewer._initialFocusDone) {
        setTimeout(() => {
          try {
            viewer.zoomTo(addedEntities);
            viewer._initialFocusDone = true; // 标记已完成初始聚焦
            
            // 强制刷新场景以确保标签显示
            if (viewer && viewer.scene) {
              viewer.scene.requestRender();
            }
          } catch (e) {
            console.log('无法自动缩放到设备位置，使用默认视图');
          }
        }, 100);
      }
    }

    // 组件挂载后执行
    onMounted(async () => {
      console.log('全局地图视图加载完成，开始初始化...')
      await initializeCesium()
      
      // 添加窗口大小变化监听器，确保地图响应式
      resizeHandler = () => {
        if (viewer && viewer.container) {
          viewer.resize();
        }
      };
      window.addEventListener('resize', resizeHandler);
      

    })

    // 组件卸载前执行
    onBeforeUnmount(() => {
      // 设置组件销毁标志
      isComponentDestroyed = true;
      
      // 移除窗口resize事件监听器
      if (resizeHandler) {
        window.removeEventListener('resize', resizeHandler);
        resizeHandler = null;
      }
      
      // 清理所有可能存在的事件监听器
      if (viewer) {
        // 移除所有设备相关的事件监听器
        deviceEventHandlers.forEach(handlerObj => {
          if (handlerObj.moveStart && viewer.camera && viewer.camera.moveStart) {
            viewer.camera.moveStart.removeEventListener(handlerObj.moveStart.handler);
          }
          if (handlerObj.moveEnd && viewer.camera && viewer.camera.moveEnd) {
            viewer.camera.moveEnd.removeEventListener(handlerObj.moveEnd.handler);
          }
          if (handlerObj.preRender && viewer.scene && viewer.scene.preRender) {
            viewer.scene.preRender.removeEventListener(handlerObj.preRender.handler);
          }
        });
        deviceEventHandlers.length = 0; // 清空数组
        
        // 清理设备实体的事件监听器
        if (viewer.entities) {
          viewer.entities.values.forEach(entity => {
            if (entity._moveHandler) {
              viewer.camera.moveStart.removeEventListener(entity._moveHandler);
              viewer.camera.moveEnd.removeEventListener(entity._moveHandler);
            }
            if (entity._preRenderHandler) {
              viewer.scene.preRender.removeEventListener(entity._preRenderHandler);
            }
          });
        }
        
        try {
          viewer.destroy();
          viewer = null;
        } catch(e) {
          console.warn('Cesium viewer destroy error:', e);
        }
      }
      
      // 清除之前添加的自定义标签HTML元素
      const existingLabels = document.querySelectorAll('.custom-device-label');
      existingLabels.forEach(el => el.remove());
    })


    
    // 高亮选中的设备图标
    const highlightSelectedDeviceFunc = (deviceId) => {
      highlightSelectedDevice(viewer, deviceId);
    };
    
    // 监听props.selectedDeviceId的变化
    watch(() => props.selectedDeviceId, (newSelectedDeviceId) => {
      console.log('全局视图选中设备ID变化:', newSelectedDeviceId);
      if (viewer && window.Cesium && !isComponentDestroyed) {
        // 高亮选中的设备
        highlightSelectedDeviceFunc(newSelectedDeviceId);
      }
    });
    
    // 添加测试标签的方法
    const addTestLabel = (longitude, latitude, content) => {
      if (!viewer || isComponentDestroyed) {
        console.error('Cesium viewer not initialized or component destroyed');
        return;
      }
      
      // 确保Cesium已加载
      if (!window.Cesium) {
        console.error('Cesium is not loaded');
        return;
      }
      const Cesium = window.Cesium;
      
      // 默认使用绿色（作业中）作为测试标签颜色
      const pointColor = '#4CAF50';
      const borderColor = '#2E7D32';
      
      // 创建独立的HTML元素作为标签，以确保其始终可见
      const labelElement = document.createElement('div');
      labelElement.className = 'custom-device-label';
      labelElement.innerHTML = `
        <div class="label-point" style="width: 15px; height: 15px; background-color: ${pointColor}; border: 2px solid ${borderColor}; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 10px; color: white; font-weight: bold;">?</div>
        <div class="label-text" style="color: white; background: rgba(0,0,0,0.6); padding: 4px 8px; border-radius: 4px; font-size: 14px; font-family: monospace; margin-top: 5px;">${content}</div>
      `;
      labelElement.style.position = 'absolute';
      labelElement.style.zIndex = '1000';
      labelElement.style.pointerEvents = 'none'; // 允许鼠标事件穿透
      labelElement.style.transform = 'translate(-50%, -100%)'; // 居中对齐并位于坐标点上方
      labelElement.style.display = 'flex';
      labelElement.style.flexDirection = 'column';
      labelElement.style.alignItems = 'center';
      
      // 添加到Cesium容器中
      const cesiumContainer = document.getElementById('cesiumGlobalContainer');
      cesiumContainer.appendChild(labelElement);
      
      // 添加Cesium实体使用透明点用于坐标定位，与mapview.vue保持一致
      if (!viewer || !viewer.entities) {
        console.error('Cesium viewer not initialized or entities not available');
        return;
      }
      
      const entity = viewer.entities.add({
        position: Cesium.Cartesian3.fromDegrees(longitude, latitude),
        point: {
          pixelSize: 1, // 使用透明点用于坐标定位，与mapview.vue保持一致
          color: Cesium.Color.TRANSPARENT, // 透明，与mapview.vue保持一致
          outlineColor: Cesium.Color.TRANSPARENT, // 透明边框，与mapview.vue保持一致
          outlineWidth: 0,
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
          show: true // 确保点标记是可见的，与mapview.vue保持一致
        }
      });
      
      // 存储标签元素引用以便后续更新
      entity._customLabelElement = labelElement;
      
      // 更新标签位置的函数
      const updateLabelPositionFn = () => {
        if (isComponentDestroyed || !viewer || !entity || !labelElement) return;
        
        try {
          // 将世界坐标转换为窗口坐标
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
      };
      
      // 初始更新位置
      setTimeout(() => {
        if (!isComponentDestroyed) {
          updateLabelPositionFn();
        }
      }, 100); // 延迟执行以确保场景已初始化
      
      // 添加相机事件监听器
      const handlers = addCameraEventListeners(viewer, updateLabelPositionFn);
      
      // 将事件处理器存储到实体上，以便后续清理
      entity._moveHandler = handlers.moveHandler;
      entity._preRenderHandler = handlers.preRenderHandler;
      
      // 保存事件处理器引用，以便稍后移除（用于测试标签）
      deviceEventHandlers.push({
        moveStart: { handler: handlers.moveHandler, event: 'moveStart' },
        moveEnd: { handler: handlers.moveHandler, event: 'moveEnd' },
        preRender: { handler: handlers.preRenderHandler, event: 'preRender' }
      });
      
      // 强制刷新场景以确保标签立即显示
      if (!isComponentDestroyed) {
        viewer.scene.requestRender();
      }
      
      // 飞到新添加的标签位置
      setTimeout(() => {
        if (isComponentDestroyed) return;
        try {
          viewer.flyTo(entity, {
            duration: 2, // 飞行时间2秒
            offset: {
              heading: 0,
              pitch: -45, // 45度俯视角
              range: 3000 // 距离地面3公里
            }
          });
          
          // 强制刷新场景
          if (!isComponentDestroyed) {
            viewer.scene.requestRender();
          }
        } catch (error) {
          console.warn('飞行到标签位置失败:', error);
          viewer.zoomTo(entity);
        }
      }, 100);
      
      console.log(`测试标签已添加: ${content} (${longitude}, ${latitude})`);
      return entity;
    };
    
    // 提供一个定位到指定坐标的全局方法
    window.flyToLocation = (longitude, latitude) => {
      if (!viewer || !window.Cesium) {
        console.error('Cesium viewer not initialized');
        return;
      }
      
      const Cesium = window.Cesium;
      const position = Cesium.Cartesian3.fromDegrees(longitude, latitude);
      
      viewer.camera.flyTo({
        destination: position,
        orientation: {
          heading: 0, // 正北方向
          pitch: -45, // 45度俯视角
          roll: 0
        },
        duration: 2 // 飞行时间2秒
      });
      
      console.log(`正在飞往坐标: (${longitude}, ${latitude})`);
    };
    
    return {
      // 数据
      loadingVisible,
      loadingInfo,
      progressBarWidth,
      // 方法
      addTestLabel
    }
  }
}
</script>

<style scoped>
/* 导入共享的Cesium地图样式 */
@import '../styles/cesium-map-styles.css';
</style>

<style scoped>
.global-map-container {
  width: 100%;
  height: 100%;
  position: relative;
  overflow: hidden;
}

/* 高亮设备标签样式 */
.custom-device-label.highlighted .device-point {
  background-color: yellow !important;
  border-color: orange !important;
  box-shadow: 0 0 15px yellow !important;
  transform: scale(1.2) !important;
  transition: all 0.3s ease !important;
}
/* 确保地图组件能正确适应容器 */
:deep(.cesium-viewer),
:deep(.cesium-widget),
:deep(.cesium-scene),
:deep(canvas) {
  width: 100% !important;
  height: 100% !important;
  min-width: 100% !important;
  min-height: 100% !important;
  max-width: 100% !important;
  max-height: 100% !important;
  display: block !important;
  position: absolute !important;
  top: 0 !important;
  left: 0 !important;
  right: 0 !important;
  bottom: 0 !important;
}

/* 确保Cesium内部元素也能占满空间 */
:deep(.cesium-viewer-canvas),
:deep(.cesium-scene-canvas) {
  width: 100% !important;
  height: 100% !important;
  min-width: 100% !important;
  min-height: 100% !important;
  max-width: 100% !important;
  max-height: 100% !important;
  position: absolute !important;
  top: 0 !important;
  left: 0 !important;
  right: 0 !important;
  bottom: 0 !important;
  outline: none !important;
}

/* 隐藏Cesium的默认UI元素 */
:deep(.cesium-navigation-help) {
  display: none !important;
}

:deep(.cesium-navigation-button) {
  display: none !important;
}

:deep(.cesium-infoBox) {
  display: none !important;
}

:deep(.cesium-performanceDisplay-defaultContainer) {
  display: none !important;
}

:deep(.cesium-credit-container) {
  display: none !important;
}

:deep(.cesium-credit-logoContainer) {
  display: none !important;
}

:deep(.cesium-credit-textContainer) {
  display: none !important;
}

:deep(.cesium-attribution) {
  display: none !important;
}

:deep(.cesium-baseLayerPicker-dropDown) {
  display: none !important;
}

:deep(.cesium-viewer-bottom) {
  display: none !important;
}

:deep(.cesium-viewer-toolbar) {
  display: none !important;
}

:deep(.cesium-button) {
  display: none !important;
}

:deep(.cesium-viewer-animationContainer) {
  display: none !important;
}

:deep(.cesium-viewer-timelineContainer) {
  display: none !important;
}

:deep(.cesium-viewer-fullscreenContainer) {
  display: none !important;
}

:deep(.cesium-viewer-infoBoxContainer) {
  display: none !important;
}

:deep(.cesium-viewer-selectionIndicatorContainer) {
  display: none !important;
}

:deep(.cesium-icon) {
  display: none !important;
}

:deep(.cesium-compass) {
  display: none !important;
}

:deep(.cesium-zoom-controls) {
  display: none !important;
}

:deep(.cesium-viewer-geocoderContainer) {
  display: none !important;
}

#loadingOverlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.7);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  z-index: 10000;
  color: white;
  font-family: Arial, sans-serif;
  transition: opacity 0.5s ease-out;
}

.custom-label-element {
  position: absolute;
  z-index: 1000;
  pointer-events: none;
  transform: translate(-50%, -100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  font-family: monospace;
  font-size: 14px;
  user-select: none;
  -webkit-user-select: none;
  -moz-user-select: none;
  -ms-user-select: none;
}

.custom-label-element .label-point {
  width: 15px;
  height: 15px;
  background-color: lightgreen;
  border: 2px solid green;
  border-radius: 50%;
}

.custom-label-element .label-text {
  color: white;
  background: rgba(0,0,0,0.6);
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 14px;
  font-family: monospace;
  margin-top: 5px;
}

/* 自定义设备标签样式 */
.custom-device-label {
  position: absolute;
  z-index: 1000;
  pointer-events: none; /* 允许鼠标事件穿透 */
  transform: translate(-50%, -100%); /* 居中对齐并位于坐标点上方 */
  display: flex;
  flex-direction: column;
  align-items: center;
}

/* 设备标记点 */
.device-point {
  width: 15px;
  height: 15px;
  background-color: #4CAF50; /* 绿色背景 */
  border: 2px solid #2E7D32; /* 深绿色边框 */
  border-radius: 50%; /* 圆形 */
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  color: white;
  font-weight: bold;
  box-shadow: 0 0 4px rgba(0, 0, 0, 0.5); /* 添加阴影提升视觉效果 */
}

/* 设备标签文字 */
.device-text {
  color: white;
  background: rgba(0, 0, 0, 0.6); /* 半透明黑色背景 */
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 14px;
  font-family: monospace;
  margin-top: 5px;
  white-space: nowrap; /* 防止文字换行 */
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.3); /* 添加阴影提升视觉效果 */
}

#loadingOverlay h1 {
  font-size: 24px;
  margin-bottom: 20px;
}

#loadingInfo {
  font-size: 16px;
  text-align: center;
}

#loadingProgress {
  width: 100%;
  height: 10px;
  background: #333;
  border-radius: 5px;
  margin-top: 10px;
  overflow: hidden;
}

#progressBar {
  height: 100%;
  width: 0%;
  background: #4CAF50;
  transition: width 0.3s;
}

.debug-panel {
  position: absolute;
  top: 20px;
  right: 20px;
  width: 300px;
  background: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 15px;
  border-radius: 8px;
  z-index: 10001;
  box-shadow: 0 4px 8px rgba(0,0,0,0.3);
}

.debug-panel h3 {
  margin: 0 0 15px 0;
  padding-bottom: 10px;
  border-bottom: 1px solid #4CAF50;
}

.debug-form .form-group {
  margin-bottom: 12px;
}

.debug-form label {
  display: block;
  margin-bottom: 4px;
  font-weight: bold;
}

.debug-form input {
  width: 100%;
  padding: 6px;
  border: 1px solid #4CAF50;
  border-radius: 4px;
  background: #222;
  color: white;
  box-sizing: border-box;
}

.button-group {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}

.debug-form button {
  padding: 8px 15px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-weight: bold;
}

.add-btn {
  background: #4CAF50;
  color: white;
  flex: 1;
}

.close-btn {
  background: #f44336;
  color: white;
  flex: 1;
}

.debug-toggle-btn {
  position: absolute;
  top: 20px;
  right: 20px;
  z-index: 10001;
  padding: 8px 15px;
  background: rgba(76, 175, 80, 0.8);
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-weight: bold;
}

.debug-toggle-btn:hover {
  background: rgba(76, 175, 80, 1);
}
</style>