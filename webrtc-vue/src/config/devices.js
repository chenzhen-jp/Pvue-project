// 设备列表配置文件
// 注意：此配置主要用于前端界面显示，实际设备信息以统一配置为准
const devicesConfig = {
  // 默认WebSocket连接配置
  default_websocket: {
    ip: '192.168.10.64',
    port: 8080
  },
  
  // 设备列表（界面显示用）
  devices: [
    { id: 1, name: '运输车1号', status: 'status-normal', connected: false, position: { top: '30%', left: '35%' }, websocket: { ip: '192.168.10.64', port: 8080 } },
    { id: 2, name: '运输车2号', status: 'status-poor', connected: false, position: { top: '60%', left: '50%' }, websocket: { ip: '192.168.10.64', port: 8081 } },
    { id: 3, name: '运输车3号', status: 'status-normal', connected: false, position: { top: '40%', left: '70%' }, websocket: { ip: '192.168.10.64', port: 8082 } },
    { id: 4, name: '挖掘机1号', status: 'status-disconnected', connected: false, position: { top: '70%', left: '25%' }, websocket: { ip: '192.168.10.64', port: 8083 } },
    { id: 5, name: '挖掘机2号', status: 'status-normal', connected: false, position: { top: '20%', left: '60%' }, websocket: { ip: '192.168.10.64', port: 8084 } },
    { id: 6, name: '推土机1号', status: 'status-normal', connected: false, position: { top: '50%', left: '15%' }, websocket: { ip: '192.168.10.64', port: 8085 } }
  ]
};

export default devicesConfig;