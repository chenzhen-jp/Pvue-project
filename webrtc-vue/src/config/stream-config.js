// 视频流配置文件
const deviceStreamConfig = {
  // 设备1的视频流配置
  1: [
    {
      id: "car1-default",
      video: "rtsp://admin:b@light2.@192.168.17.32:554/Streaming/Channels/202",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "运输车1号-默认流"
    },
    {
      id: "car1-front",
      video: "rtsp://admin:b@light2.@192.168.17.32:554/Streaming/Channels/502",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "运输车1号-前门摄像头"
    },
    {
      id: "car1-back",
      video: "rtsp://admin:b@light2.@192.168.2.122:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "运输车1号-后门摄像头"
    },
    {
      id: "car1-garden",
      video: "rtsp://admin:b@light2.@192.168.10.106:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "运输车1号-花园摄像头"
    }
  ],
  // 设备2的视频流配置
  2: [
    {
      id: "car2-default",
      video: "rtsp://admin:b@light2.@192.168.17.152:554/Streaming/Channels/202",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "运输车2号-默认流"
    },
    {
      id: "car2-front",
      video: "rtsp://admin:b@light2.@192.168.17.152:554/Streaming/Channels/502",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "运输车2号-前门摄像头"
    },
    {
      id: "car2-back",
      video: "rtsp://admin:b@light2.@192.168.17.152:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "运输车2号-后门摄像头"
    },
    {
      id: "car2-garden",
      video: "rtsp://admin:b@light2.@192.168.17.152:554/Streaming/Channels/602",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "运输车2号-花园摄像头"
    }
  ],
  // 设备3的视频流配置
  3: [
    {
      id: "excavator1-default",
      video: "rtsp://admin:b@light2.@192.168.2.21:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "挖掘机1号-默认流"
    },
    {
      id: "excavator1-front",
      video: "rtsp://admin:b@light2.@192.168.2.6:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "挖掘机1号-前门摄像头"
    },
    {
      id: "excavator1-back",
      video: "rtsp://admin:b@light2.@192.168.2.7:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "挖掘机1号-后门摄像头"
    },
    {
      id: "excavator1-garden",
      video: "rtsp://admin:b@light2.@192.168.10.108:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "挖掘机1号-花园摄像头"
    }
  ],
  // 设备4的视频流配置
  4: [
    {
      id: "bulldozer1-default",
      video: "rtsp://admin:b@light2.@192.168.2.4:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "推土机1号-默认流"
    },
    {
      id: "bulldozer1-front",
      video: "rtsp://admin:b@light2.@192.168.2.8:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "推土机1号-前门摄像头"
    },
    {
      id: "bulldozer1-back",
      video: "rtsp://admin:b@light2.@192.168.2.9:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "推土机1号-后门摄像头"
    },
    {
      id: "bulldozer1-garden",
      video: "rtsp://admin:b@light2.@192.168.10.109:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "推土机1号-花园摄像头"
    }
  ],
  // 设备5的视频流配置
  5: [
    {
      id: "loader1-default",
      video: "rtsp://admin:b@light2.@192.168.2.235:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "装载机1号-默认流"
    },
    {
      id: "loader1-front",
      video: "rtsp://admin:b@light2.@192.168.2.28:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "装载机1号-前门摄像头"
    },
    {
      id: "loader1-back",
      video: "rtsp://admin:b@light2.@192.168.2.11:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "装载机1号-后门摄像头"
    },
    {
      id: "loader1-garden",
      video: "rtsp://admin:b@light2.@192.168.10.110:554/Streaming/Channels/102",
      audio: null,
      options: "rtptransport=tcp&timeout=60",
      title: "装载机1号-花园摄像头"
    }
  ]
};

export default deviceStreamConfig;
export { deviceStreamConfig };