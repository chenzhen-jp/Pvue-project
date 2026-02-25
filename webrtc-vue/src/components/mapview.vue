<template>
  <div class="content-card right2">
    <div class="area-visualization">
      <div id="cesiumContainer"></div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import {
  ensureCesiumLoaded,
  createDeviceLabelElementFixedColor,
  updateLabelPosition,
  addCameraEventListeners,
  highlightSelectedDevice
} from '@/utils/cesiumUtils'

export default {
  name: 'MapView',
  props: {
    // 局部区域配置参数
    localRegion: {
      type: Object,
      default: () => ({
        enabled: false, // 是否启用局部区域模式
        center: {       // 区域中心点
          longitude: 121.4737, // 默认上海坐标
          latitude: 31.2304,
          height: 10000  // 高度
        },
        bounds: {       // 区域边界
          west: 121.3,
          south: 31.1,
          east: 121.6,
          north: 31.4
        },
        imageryProvider: null // 自定义影像提供者
      })
    },
    // 设备位置信息
    deviceLocations: {
      type: Array,
      default: () => []
    },
    // 当前选中的设备ID
    selectedDeviceId: {
      type: Number,
      default: null
    }
  },
  setup(props) {  // 添加props参数
    // 响应式数据
    const loadingVisible = ref(false)
    const loadingInfo = ref('')
    const progressBarWidth = ref(0)

    // Cesium相关
    let viewer = null
    
    // 局部区域相关
    let localImageryProvider = null
    let isLocalMapUsed = false

    // 更新设备位置
    const updateDevicePositions = (Cesium) => {
      if (!viewer || !viewer.entities || !props.deviceLocations || !Array.isArray(props.deviceLocations)) return;
      
      // 清除现有的设备标记 - 遍历并删除所有以'device-'开头的实体
      const entitiesToRemove = [];
      viewer.entities.values.forEach(entity => {
        if (entity.id && entity.id.startsWith && entity.id.startsWith('device-')) {
          entitiesToRemove.push(entity);
        }
      });
      
      // 删除所有设备相关的实体
      entitiesToRemove.forEach(entity => {
        viewer.entities.remove(entity);
      });
      
      // 清除之前添加的自定义标签HTML元素
      const existingLabels = document.querySelectorAll('.custom-device-label');
      existingLabels.forEach(el => el.remove());
      
      // 添加每个设备的位置标记
      const addedEntities = [];
      props.deviceLocations.forEach((device, index) => {
        if (device.position && device.position.longitude && device.position.latitude) {
          const entityId = `device-${device.id || index}`;
          
          // 确保实体ID唯一，避免重复添加
          let existingEntity = viewer.entities.getById(entityId);
          if (existingEntity) {
            viewer.entities.remove(existingEntity);
          }
          
          // 使用共享工具函数创建标签元素
          const labelElement = createDeviceLabelElementFixedColor(device, index, device.id || index);
          
          // 添加到Cesium容器中
          const cesiumContainer = document.getElementById('cesiumContainer');
          if (cesiumContainer) {
            cesiumContainer.appendChild(labelElement);
          }
          
          const entity = viewer.entities.add({
            id: entityId,
            name: device.name || `设备${index + 1}`,
            position: Cesium.Cartesian3.fromDegrees(
              device.position.longitude, 
              device.position.latitude, 
              device.position.height || 0
            ),
            point: {
              pixelSize: 10, // 增大点尺寸
              color: Cesium.Color.LIGHTGREEN, // 默认颜色
              outlineColor: Cesium.Color.GREEN, // 边框颜色
              outlineWidth: 2,
              heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
              show: true // 确保点标记是可见的
            }
          });
          
          // 存储标签元素引用以便后续更新
          entity._customLabelElement = labelElement;
          
          // 创建更新标签位置的函数
          const updateLabelPositionFn = () => {
            if (viewer && viewer.entities) {
              updateLabelPosition(viewer, device.position.longitude, device.position.latitude, labelElement);
            }
          };
          
          // 初始更新位置
          setTimeout(() => {
            updateLabelPositionFn();
          }, 100); // 延迟执行以确保场景已初始化
          
          // 添加相机事件监听器
          const handlers = addCameraEventListeners(viewer, updateLabelPositionFn);
          
          // 将事件处理器存储到实体上，以便后续清理
          entity._moveHandler = handlers.moveHandler;
          entity._preRenderHandler = handlers.preRenderHandler;
          
          console.log(`设备标签已添加: ${entityId}, 位置: (${device.position.longitude}, ${device.position.latitude}), 名称: ${device.name || `设备${index + 1}`}`);
          
          // 确保实体已添加
          setTimeout(() => {
            if (viewer && viewer.entities && viewer.entities.getById(entityId)) {
              console.log(`实体 ${entityId} 已成功添加到viewer`);
            } else {
              console.log(`实体 ${entityId} 添加失败`);
            }
          }, 500);
          
          addedEntities.push(entity);
        }
      });
      
      // 如果添加了设备实体，调整视图以包含所有设备
      if (addedEntities.length > 0 && viewer && viewer.entities) {
        setTimeout(() => {
          try {
            viewer.zoomTo(addedEntities);
            // 稍后再次调用goToDeviceLocations以确保正确的视角
            setTimeout(() => {
              goToDeviceLocations();
              
              // 强制刷新场景以确保标签显示
              if (viewer && viewer.scene) {
                viewer.scene.requestRender();
              }
            }, 500);
          } catch (e) {
            console.log('无法自动缩放到设备位置，使用默认视图');
            // 如果zoomTo失败，尝试使用goToDeviceLocations
            setTimeout(() => {
              goToDeviceLocations();
              
              // 强制刷新场景以确保标签显示
              if (viewer && viewer.scene) {
                viewer.scene.requestRender();
              }
            }, 500);
          }
        }, 100);
      }
    };

    // 初始化Cesium
    const initializeCesium = async () => {
      try {
        // 等待Cesium库加载完成
        const Cesium = await ensureCesiumLoaded();
        console.log('Cesium库已加载');

        loadingInfo.value = '正在初始化Cesium Viewer...'
        
        // 禁用Cesium Ion相关功能
        if (Cesium && Cesium.Ion) {
          Cesium.Ion.defaultAccessToken = ''
          Cesium.Ion.defaultServer = null
          Cesium.Ion.dropAssetFromCache = true
        }
        
        // 创建viewer实例 - 不预先设置imageryProvider，稍后添加图层（参考GlobalMapView）
        viewer = new Cesium.Viewer('cesiumContainer', {
          infoBox: false,  // 隐藏信息框
          selectionIndicator: false,  // 隐藏选择指示器
          // 使用椭圆体作为地形，避免访问在线资源
          terrainProvider: new Cesium.EllipsoidTerrainProvider(),
          // 使用默认的本地影像提供者而不是默认的在线资源
          imageryProvider: new Cesium.TileMapServiceImageryProvider({
            url: Cesium.buildModuleUrl('Assets/Textures/NaturalEarthII'),
            enablePickFeatures: false
          }),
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
          // 确保Cesium Viewer占满整个容器
          scene: {
            showRenderTime: false,
            showFrameRate: false
          },
          useBrowserRecommendedResolution: true, // 使用浏览器推荐分辨率
          requestRenderMode: true, // 使用请求渲染模式，提高性能
          maximumRenderTimeChange: Infinity, // 禁用最大渲染时间变化，提高稳定性
          // 启用标签和标记显示
          orderIndependentTranslucency: true,
          automaticallyTrackDataSourceClocks: false,
          // 优化标签渲染性能
          depthTestAgainstTerrain: false
        })
        
        // 立即移除所有影像层，准备添加自定义影像层
        viewer.scene.imageryLayers.removeAll()

        // 检查是否需要加载局部区域
        if (props.localRegion && props.localRegion.enabled) {
          isLocalMapUsed = true
          
          // 创建局部区域影像提供者 - 参考GlobalMapView的配置
          localImageryProvider = props.localRegion.imageryProvider || new Cesium.UrlTemplateImageryProvider({
            url: props.localRegion.url || "/data_map2/{z}/{x}/{y}.png", // 使用data_map2作为数据源
            tilingScheme: new Cesium.WebMercatorTilingScheme(),
            fileExtension: 'png',
            minimumLevel: props.localRegion.minZoom || 0,
            maximumLevel: props.localRegion.maxZoom || 24, // 使用更高的缩放级别
            flipY: false, // PNG瓦片通常不需要翻转Y轴，与GlobalMapView保持一致
            requestTimeout: 30000,
            rectangle: Cesium.Rectangle.fromDegrees(
              87.61151193334942, // west - 使用与GlobalMapView相同的边界
              44.60041287697412, // south
              87.61988798888761, // east
              44.606265725047834  // north
            )
          })
        }
        
        // 根据配置选择影像提供者
        const imageryProviderToUse = isLocalMapUsed ? localImageryProvider : new Cesium.UrlTemplateImageryProvider({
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

        // 根据配置添加影像层
        if (isLocalMapUsed) {
          // 添加基础全球影像层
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
          
          // 添加tile加载失败事件处理 - 对基础影像提供者进行处理
          if (baseImageryProvider.tileLoadError && typeof baseImageryProvider.tileLoadError.addEventListener === 'function') {
            baseImageryProvider.tileLoadError.addEventListener((tileProvider, tile, error) => {
              // 忽略404错误，这是正常的（当地图瓦片不存在时）
              if (error && error.statusCode !== 404) {
                console.warn('基础地图瓦片加载失败:', error)
              }
            })
          }
          
          // 添加基础全球影像层
          const baseLayer = viewer.imageryLayers.addImageryProvider(baseImageryProvider)
          baseLayer.alpha = 1.0

          // 添加tile加载失败事件处理 - 对局部影像提供者进行处理
          if (localImageryProvider.tileLoadError && typeof localImageryProvider.tileLoadError.addEventListener === 'function') {
            localImageryProvider.tileLoadError.addEventListener((tileProvider, tile, error) => {
              // 忽略404错误，这是正常的（当地图瓦片不存在时）
              if (error && error.statusCode !== 404) {
                console.warn('局部区域地图瓦片加载失败:', error)
              }
            })
          }
          
          // 添加局部区域影像层（叠加在基础影像之上）
          const localLayer = viewer.imageryLayers.addImageryProvider(localImageryProvider)
          localLayer.alpha = 1.0
        } else {
          // 添加tile加载失败事件处理 - 对全局影像提供者进行处理
          if (imageryProviderToUse.tileLoadError && typeof imageryProviderToUse.tileLoadError.addEventListener === 'function') {
            imageryProviderToUse.tileLoadError.addEventListener((tileProvider, tile, error) => {
              // 忽略404错误，这是正常的（当地图瓦片不存在时）
              if (error && error.statusCode !== 404) {
                console.warn('地图瓦片加载失败:', error)
              }
            })
          }
          
          // 如果不是局部区域模式，则只添加全局影像
          const globalLayer = viewer.imageryLayers.addImageryProvider(imageryProviderToUse)
          globalLayer.alpha = 1.0
        }

        viewer.scene.globe.enableLighting = false
        viewer.scene.globe.depthTestAgainstTerrain = false
        
        // 增强标签和点标记渲染设置
        viewer.scene.globe.show = true;
        viewer.scene.requestRender(); // 请求场景渲染
        
        // 确保标签和点标记正确显示
        viewer.scene.labelCollection = new Cesium.LabelCollection()
        viewer.scene.primitives.add(viewer.scene.labelCollection)
        
        // 设置场景渲染参数以确保标签可见
        viewer.scene.globe.undergroundColor = Cesium.Color.BLUE.withAlpha(0.5)
        viewer.scene.globe.undergroundColorAlphaByDistance.nearValue = 0.5
        viewer.scene.globe.undergroundColorAlphaByDistance.farValue = 0.0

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
            // 手动触发布局更新
            viewer.resize();
            
            // 设置相机位置，根据是否启用局部区域模式决定
            if (isLocalMapUsed) {
              // 如果启用了局部区域模式，设置相机到data_map区域中心位置，参考GlobalMapView
              const centerX = (87.61151193334942 + 87.61988798888761) / 2;
              const centerY = (44.60041287697412 + 44.606265725047834) / 2;
              
              // 设置2D地图视图
              viewer.camera.setView({
                destination: Cesium.Rectangle.fromDegrees(
                  centerX - 0.1, // west
                  centerY - 0.1, // south
                  centerX + 0.1, // east
                  centerY + 0.1  // north
                )
              });
              
              // 确保局部区域始终居中
              setTimeout(() => {
                if (viewer && viewer.container) {
                  // 再次设置视角确保居中
                  viewer.camera.setView({
                    destination: Cesium.Rectangle.fromDegrees(
                      centerX - 0.05, // west
                      centerY - 0.05, // south
                      centerX + 0.05, // east
                      centerY + 0.05  // north
                    )
                  });
                  
                  // 强制刷新视图
                  viewer.scene.requestRender();
                }
              }, 100);
            } else {
              // 否则使用默认视角（全局视角）
              // 设置2D地图视图
              viewer.camera.setView({
                destination: Cesium.Rectangle.fromDegrees(
                  73.0,   // west - 中国西部边界
                  18.0,   // south - 中国南部边界
                  135.0,  // east - 中国东部边界
                  54.0    // north - 中国北部边界
                )
              });
              
              // 确保球体始终居中
              setTimeout(() => {
                if (viewer && viewer.container) {
                  // 再次强制设置视角确保居中
                  viewer.camera.setView({
                    destination: Cesium.Rectangle.fromDegrees(
                      73.0,   // west - 中国西部边界
                      18.0,   // south - 中国南部边界
                      135.0,  // east - 中国东部边界
                      54.0    // north - 中国北部边界
                    )
                  });
                  
                  // 强制刷新视图
                  viewer.scene.requestRender();
                }
              }, 100);
            }
            
            // 加载KML文件
            loadKmlFile(Cesium);
            
            // 再次确保容器大小正确
            setTimeout(() => {
              if (viewer && viewer.container) {
                viewer.resize();
              }
            }, 500);
          }
        }, 300); // 延迟执行，确保DOM完全渲染

        console.log('Cesium初始化完成')
        loadingInfo.value = 'Cesium初始化完成'

        // 隐藏加载遮罩
        setTimeout(() => {
          loadingVisible.value = false
        }, 500)

        // 监听设备位置变化
        // 在初始化完成后立即更新设备位置
        updateDevicePositions(Cesium);
        
        // 稍后切换到设备坐标视图
        setTimeout(() => {
          if (viewer) { // 确保viewer仍然存在
            goToDeviceLocations();
            
            // 再次确保设备标签可见
            setTimeout(() => {
              if (viewer && viewer.entities) {
                viewer.zoomTo(viewer.entities);
                
                // 强制刷新场景以确保标签显示
                viewer.scene.requestRender();
              }
              
              // 再次强制刷新整个场景
              setTimeout(() => {
                if (viewer && viewer.scene) {
                  viewer.scene.requestRender();
                  
                  // 添加额外的刷新以确保标签渲染
                  viewer.render();
                }
              }, 500);
            }, 1000);
          }
        }, 800); // 增加延迟时间，确保地图完全加载

      } catch (error) {
        console.error('Cesium初始化失败:', error)
        loadingInfo.value = 'Cesium初始化失败: ' + error.message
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

        // 加载KML文件
        const kmlDataSource = await Cesium.KmlDataSource.load('/kml_file/roadmap_south.kml', {
          camera: viewer.scene.camera,
          canvas: viewer.scene.canvas
        });

        // 添加数据源到viewer
        viewer.dataSources.add(kmlDataSource);

        console.log('KML文件加载成功');
      } catch (error) {
        console.error('KML文件加载失败:', error);
      }
    };

    // 切换到局部区域视图的方法
    const goToLocalRegion = async (regionConfig = null) => {
      if (!viewer) {
        console.error('Cesium viewer not initialized');
        return;
      }
      
      try {
        const Cesium = await ensureCesiumLoaded();
        
        // 使用传入的配置或组件的props配置
        const config = regionConfig || props.localRegion;
        
        if (config && config.center) {
          // 飞到指定的局部区域
          viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(
              config.center.longitude,
              config.center.latitude,
              config.center.height || 5000
            ),
            orientation: {
              heading: 0.0,
              pitch: -1.5,
              roll: 0.0
            },
            duration: 2.0
          });
          
          console.log('已切换到局部区域视图');
        }
      } catch (error) {
        console.error('切换到局部区域失败:', error);
      }
    };
    
    // 切换到全局视图的方法
    const goToGlobalView = async () => {
      if (!viewer) {
        console.error('Cesium viewer not initialized');
        return;
      }
      
      try {
        const Cesium = await ensureCesiumLoaded();
        
        // 飞到全局视图
        viewer.camera.flyTo({
          destination: Cesium.Cartesian3.fromDegrees(
            108.93, // 中国中心经度
            34.42,  // 中国中心纬度
            8000000 // 距离
          ),
          orientation: {
            heading: 0.0,
            pitch: -1.5,
            roll: 0.0
          },
          duration: 2.0
        });
        
        console.log('已切换到全局视图');
      } catch (error) {
        console.error('切换到全局视图失败:', error);
      }
    };

    // 监听props变化并更新设备位置
    const handleDeviceLocationChange = () => {
      if (viewer && window.Cesium) {
        updateDevicePositions(window.Cesium);
      }
    };
    
    // 切换到设备坐标视图
    const goToDeviceLocations = () => {
      if (!viewer || !props.deviceLocations || !window.Cesium) {
        return;
      }
      
      try {
        if (props.selectedDeviceId) {
          // 如果指定了选中的设备ID，只定位到该设备的位置
          const selectedDevice = props.deviceLocations.find(device => device.id === props.selectedDeviceId);
          
          if (selectedDevice && selectedDevice.position && selectedDevice.position.longitude && selectedDevice.position.latitude) {
            // 飞到选中设备的位置
            viewer.camera.flyTo({
              destination: window.Cesium.Cartesian3.fromDegrees(
                selectedDevice.position.longitude,
                selectedDevice.position.latitude,
                500 // 高度100米
              ),
              orientation: {
                heading: 0.0,
                pitch: -1.5,
                roll: 0.0
              },
              duration: 1.5 // 飞行时间1.5秒
            });
          }
        } else {
          // 如果没有指定选中的设备，创建包含所有设备位置的矩形区域
          const positions = [];
          props.deviceLocations.forEach(device => {
            if (device.position && device.position.longitude && device.position.latitude) {
              positions.push(window.Cesium.Cartesian3.fromDegrees(
                device.position.longitude,
                device.position.latitude,
                device.position.height || 0
              ));
            }
          });
          
          if (positions.length > 0 && viewer.entities) {
            // 计算包围所有点的边界框
            const boundingSphere = window.Cesium.BoundingSphere.fromPoints(positions);
            
            // 飞到包含所有设备的视图
            viewer.camera.flyTo({
              destination: window.Cesium.Cartesian3.fromRadians(
                boundingSphere.center.x,
                boundingSphere.center.y,
                Math.max(boundingSphere.radius * 5.0, 1000.0) // 使用边界球半径的5倍或最小1000米作为高度，确保所有设备可见
              ),
              orientation: {
                heading: 0.0,
                pitch: -1.5,
                roll: 0.0
              },
              duration: 1.5 // 飞行时间1.5秒
            }).catch(() => {
              // 如果上述方法失败，使用zoomTo方法
              if (viewer && viewer.entities) {
                viewer.zoomTo(viewer.entities);
              }
            });
          }
        }
      } catch (error) {
        console.log('切换到设备坐标视图失败，使用默认方法');
        // 备用方法：如果指定了选中设备，尝试定位到该设备
        if (props.selectedDeviceId && viewer && viewer.entities) {
          const entity = viewer.entities.getById(`device-${props.selectedDeviceId}`);
          if (entity) {
            viewer.flyTo(entity);
          } else {
            // 如果找不到指定设备实体，缩放到所有实体
            if (viewer && viewer.entities) {
              viewer.zoomTo(viewer.entities);
            }
          }
        } else if (viewer && viewer.entities) {
          viewer.zoomTo(viewer.entities);
        }
      }
    };
    
    // 监听props.deviceLocations的变化
    watch(() => props.deviceLocations, (newDeviceLocations) => {
      console.log('设备位置发生变化，数量:', newDeviceLocations?.length || 0);
      if (viewer && window.Cesium) {
        updateDevicePositions(window.Cesium);
        
        // 设备位置更新后切换到设备坐标视图
        setTimeout(() => {
          if (viewer) { // 确保viewer仍然存在
            goToDeviceLocations();
            
            // 强制刷新场景以确保标签显示
            if (viewer && viewer.scene) {
              viewer.scene.requestRender();
              
              // 额外的渲染调用
              setTimeout(() => {
                if (viewer && viewer.scene) {
                  viewer.scene.requestRender();
                }
              }, 200);
            }
          }
        }, 100);
      }
    }, { deep: true });
    
    // 高亮选中的设备图标
    const highlightSelectedDeviceFunc = (deviceId) => {
      if (viewer) {
        highlightSelectedDevice(viewer, deviceId);
      }
    };
    
    // 监听props.selectedDeviceId的变化
    watch(() => props.selectedDeviceId, (newSelectedDeviceId) => {
      console.log('选中设备ID变化:', newSelectedDeviceId);
      if (viewer && window.Cesium) {
        // 高亮选中的设备
        highlightSelectedDeviceFunc(newSelectedDeviceId);
        
        // 选中设备变化后切换到对应设备坐标视图
        setTimeout(() => {
          if (viewer) { // 确保viewer仍然存在
            goToDeviceLocations();
            
            // 强制刷新标签显示
            if (viewer && viewer.entities) {
              viewer.entities.suspendEvents();
              viewer.entities.resumeEvents();
              viewer.scene.requestRender();
              
              // 额外的渲染调用
              setTimeout(() => {
                if (viewer && viewer.scene) {
                  viewer.scene.requestRender();
                }
              }, 200);
            }
            
            // 再次确保场景刷新
            setTimeout(() => {
              if (viewer && viewer.scene) {
                viewer.scene.requestRender();
              }
            }, 300);
          }
        }, 100);
      }
    });

    // 组件挂载后执行
    onMounted(async () => {
      console.log('页面加载完成，开始初始化...')
      await initializeCesium()
      
      // 添加窗口大小变化监听器，确保地图响应式
      window.addEventListener('resize', () => {
        if (viewer && viewer.container) {
          viewer.resize();
        }
      });
    })

    // 组件卸载前执行
    onBeforeUnmount(() => {
      // 移除事件监听器
      window.removeEventListener('resize', () => {});
      
      // 清理资源
      if (viewer) {
        try {
          viewer.destroy();
          viewer = null;
        } catch(e) {
          console.warn('Cesium viewer destroy error:', e);
        }
      }
    })

    return {
      // 数据
      loadingVisible,
      loadingInfo,
      progressBarWidth,
      // 方法
      goToLocalRegion,
      goToGlobalView,
      handleDeviceLocationChange,
      goToDeviceLocations
    }
  }
}
</script>

<style scoped>
/* 与原MapSection组件保持一致的样式 */
.content-card {
  /* ... existing code ... */
}

/* 导入共享的Cesium地图样式 */
@import '../styles/cesium-map-styles.css';

/* 与原MapSection组件保持一致的样式 */
.content-card {
  background-color: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  padding: 0; /* 重要：设置为0以最大化可用空间 */
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  overflow: hidden;
  position: relative;
  width: 100%;
  height: 100%;
}

.right2 {
  grid-column: 4;
  grid-row: 3;
  position: relative;
  overflow: hidden;
  padding: 0; /* 与原MapSection组件保持一致 */
}

.area-visualization {
  width: 100%;
  height: 100%;
  margin: 0;
  padding: 0; /* 移除额外的内边距 */
  overflow: hidden;
  position: relative;
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-height: 0; /* 防止flex项溢出 */
  min-width: 0; /* 防止flex项溢出 */
}

#cesiumContainer {
  width: 100% !important;
  height: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
  flex: 1 1 auto !important; /* 使用flex属性确保占满可用空间 */
  min-height: 0 !important; /* 防止flex项溢出 */
  min-width: 0 !important; /* 防止flex项溢出 */
  position: relative !important;
  display: flex !important;
  align-items: stretch !important;
  justify-content: stretch !important;
  min-height: 100% !important;
  min-width: 100% !important;
}

/* 确保地图组件能正确适应Grid布局 */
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

/* 仅针对Cesium容器进行样式设置 */
:deep(#cesiumContainer) {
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
</style>