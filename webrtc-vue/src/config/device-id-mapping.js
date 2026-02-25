// 设备ID与设备名称映射配置
// 统一管理所有组件中的设备ID转换逻辑

// 数字ID到设备英文名的映射
export const deviceIdToNameMap = {
  '1': 'truck1',
  '2': 'truck2', 
  '3': 'truck3',
  '4': 'truck4',
  '5': 'truck5',
  '6': 'hoist1'
};

// 设备英文名到数字ID的映射
export const deviceNameToIdMap = {
  'truck1': '1',
  'truck2': '2',
  'truck3': '3', 
  'truck4': '4',
  'truck5': '5',
  'hoist1': '6'
};

// 获取设备名称（数字ID转英文名）
export function getDeviceName(deviceId) {
  const deviceIdStr = String(deviceId);
  return deviceIdToNameMap[deviceIdStr] || deviceIdStr;
}

// 获取设备ID（英文名转数字ID）
export function getDeviceId(deviceName) {
  return deviceNameToIdMap[deviceName] || deviceName;
}

// 验证设备ID是否存在
export function isValidDeviceId(deviceId) {
  const deviceIdStr = String(deviceId);
  return deviceIdToNameMap.hasOwnProperty(deviceIdStr);
}

// 验证设备名称是否存在
export function isValidDeviceName(deviceName) {
  return deviceNameToIdMap.hasOwnProperty(deviceName);
}

// 获取所有设备ID列表
export function getAllDeviceIds() {
  return Object.keys(deviceIdToNameMap);
}

// 获取所有设备名称列表
export function getAllDeviceNames() {
  return Object.keys(deviceNameToIdMap);
}

// 获取设备显示名称（用于界面显示）
export function getDeviceDisplayName(deviceId) {
  const deviceNames = {
    'truck1': '运输车1号',
    'truck2': '运输车2号',
    'truck3': '运输车3号',
    'truck4': '挖掘机1号',
    'truck5': '挖掘机2号',
    'hoist1': '推土机1号'
  };
  const deviceName = getDeviceName(deviceId);
  return deviceNames[deviceName] || deviceName;
}

export default {
  deviceIdToNameMap,
  deviceNameToIdMap,
  getDeviceName,
  getDeviceId,
  getDeviceDisplayName,
  isValidDeviceId,
  isValidDeviceName,
  getAllDeviceIds,
  getAllDeviceNames
};