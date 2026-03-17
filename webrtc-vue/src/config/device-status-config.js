// 设备状态固定字段配置（按用户指定的三行布局）
export const FIXED_DEVICE_STATUS_FIELDS = [
  // 第一行：4个字段
  { id: 'left_wheel_rotation', name: '左轮转动', value: '停止', type: 'rotation', color: '#151b2d' },
  { id: 'right_wheel_rotation', name: '右轮转动', value: '停止', type: 'rotation', color: '#151b2d' },
  { id: 'left_wheel_speed', name: '左轮转速', value: '0 rpm', type: 'speed', color: '#151b2d' },
  { id: 'right_wheel_speed', name: '右轮转速', value: '0 rpm', type: 'speed', color: '#151b2d' },
  
  // 第二行：4个字段
  { id: 'left_steering', name: '左轮转向', value: '直行', type: 'steering', color: '#151b2d' },
  { id: 'right_steering', name: '右轮转向', value: '直行', type: 'steering', color: '#151b2d' },
  { id: 'system_status', name: '系统状态', value: '正常', type: 'system', color: '#151b2d' },
  { id: 'control_mode', name: '控制模式', value: '自动', type: 'control', color: '#151b2d' },
  
  // 第三行：1个字段
  { id: 'external_hazard', name: '外界危险源', value: '无', type: 'hazard', color: '#151b2d' }
];

// 报警信息固定字段配置
export const FIXED_ALERT_FIELDS = [
  { id: 'alert1', name: '系统报警', value: '暂无报警信息', severity: 'info' }
];