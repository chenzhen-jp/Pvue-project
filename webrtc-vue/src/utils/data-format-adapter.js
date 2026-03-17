
/**
 * 数据格式适配器 - 处理前后端数据格式不一致问题
 */
class DataFormatAdapter {
  /**
   * 标准化设备状态数据格式
   * @param {Object} rawData - 原始数据
   * @returns {Object} 标准化后的数据
   */
  static standardizeDeviceStatus(rawData) {
    if (!rawData || typeof rawData !== 'object') {
      return {};
    }
    
    // 处理不同的数据结构
    let statusData = {};
    
    // 情况1: 标准格式 { data: { status: {...} } }
    if (rawData.data && rawData.data.status) {
      statusData = { ...rawData.data.status };
    }
    // 情况2: 后端新格式 { data: { content: {...} } }
    else if (rawData.data && rawData.data.content) {
      statusData = { ...rawData.data.content };
    }
    // 情况3: 直接数据格式 { data: {...} }
    else if (rawData.data) {
      statusData = { ...rawData.data };
    }
    // 情况4: 最简单格式 { ... }
    else {
      statusData = { ...rawData };
    }
    
    // 确保必要的字段存在
    const standardized = {
      ctrl_permission: statusData.ctrl_permission || 'NONE',
      control_mode: statusData.control_mode || statusData.controlMode || statusData.mode || 'none',
      dispstatus: statusData.dispstatus || 'idle',
      vehicle_left_running: statusData.vehicle_left_running || 0,
      vehicle_right_running: statusData.vehicle_right_running || 0,
      lv_speed_left: statusData.lv_speed_left || 0,
      lv_speed_right: statusData.lv_speed_right || 0,
      strDanger: statusData.strDanger || '正常',
      ...statusData // 保留所有原始字段
    };
    
    return standardized;
  }
  
  /**
   * 标准化设备ID
   * @param {Object} data - 原始数据对象
   * @returns {string} 标准化设备ID
   */
  static standardizeDeviceId(data) {
    // 支持多种设备ID字段格式
    return data.device || 
           data.device_name || 
           data.deviceId || 
           data.name || 
           'unknown';
  }
  
  /**
   * 标准化连接状态
   * @param {Object} data - 原始数据对象
   * @returns {Object} 标准化连接状态
   */
  static standardizeConnectionStatus(data) {
    const connectionInfo = data.data?.connection_status || {};
    
    return {
      isConnected: data.data ? true : false,
      zmqConnected: connectionInfo.zmq_connected !== undefined ? 
                   connectionInfo.zmq_connected : true,
      imageConnected: connectionInfo.image_connected !== undefined ? 
                     connectionInfo.image_connected : false
    };
  }
}

// 导出适配器
window.DataFormatAdapter = DataFormatAdapter;
