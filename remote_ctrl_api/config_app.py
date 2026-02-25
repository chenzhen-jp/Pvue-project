"""应用配置模块 - 整合所有配置项"""

import os
from typing import Dict, List
from pydantic import BaseModel


class DeviceConfig(BaseModel):
    """设备配置模型"""
    name: str
    caption: str
    devtype: str
    ip: str
    req_port: int
    sub_port: int
    img_port: int = 5559  # 图像端口
    state_port: int = 6556  # 状态端口
    netlist: List[Dict[str, str]] = []


class ServerConfig:
    """服务器配置"""
    HOST: str = os.getenv("REMOTE_CTRL_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("REMOTE_CTRL_PORT", "8000"))
    DEBUG: bool = os.getenv("REMOTE_CTRL_DEBUG", "false").lower() == "true"
    CORS_ORIGINS: List[str] = os.getenv("CORS_ORIGINS", "*").split(",")


class CommunicationConfig:
    """通信配置"""
    ZMQ_TIMEOUT: int = int(os.getenv("ZMQ_TIMEOUT", "5000"))  # 毫秒
    HEARTBEAT_INTERVAL: int = int(os.getenv("HEARTBEAT_INTERVAL", "200"))  # 毫秒


class ImageConfig:
    """图像处理配置"""
    IMG_DEFAULT_PORT: int = int(os.getenv("IMG_DEFAULT_PORT", "5559"))
    FORWARD_QUALITY: int = int(os.getenv("IMAGE_FORWARD_QUALITY", "90"))
    SUPPORTED_FORMATS: List[str] = ["jpeg", "jpg", "png"]
    MAX_WIDTH: int = int(os.getenv("MAX_IMAGE_WIDTH", "1920"))
    MAX_HEIGHT: int = int(os.getenv("MAX_IMAGE_HEIGHT", "1080"))


class LoggingConfig:
    """日志配置"""
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    ENABLE_DEBUG_LOGGING: bool = os.getenv("ENABLE_DEBUG_LOGGING", "false").lower() == "true"


class DeviceMappingConfig:
    """设备ID映射配置"""
    DEVICE_ID_MAPPING = {
        1: "truck1",
        2: "truck2",
        3: "truck3",
        4: "truck4",
        5: "truck5",
        6: "hoist1",
    }

    # 设备图像端口映射 - 所有设备使用相同的图像端口(5559)，但IP不同
    DEVICE_IMAGE_PORTS = {
        "truck1": 5559,
        "truck2": 5559,
        "truck3": 5559,
        "truck4": 5559,
        "truck5": 5559,
        "hoist1": 5559,
    }


class AppConfig:
    """应用程序配置 - 整合所有配置"""
    
    def __init__(self):
        # 包含所有配置类
        self.server = ServerConfig()
        self.communication = CommunicationConfig()
        self.image = ImageConfig()
        self.logging = LoggingConfig()
        self.device_mapping = DeviceMappingConfig()
        
        # 默认设备配置
        self.DEFAULT_DEVICES = [
            DeviceConfig(
                name="truck1",
                caption="运输车1号",
                devtype="Truck",
                ip="192.168.10.251",  # 更新的PDS服务IP
                req_port=6555,  # 更新的PDS REQ端口
                sub_port=6556,  # 更新的PDS SUB端口
                img_port=5559,  # 图像端口
                state_port=6556,  # 状态端口
                netlist=[{"name": "net1"}, {"name": "video_front"}]
            ),
            DeviceConfig(
                name="truck2", 
                caption="运输车2号",
                devtype="Truck",
                ip="192.168.10.57",  # truck2的不同IP
                req_port=6555,  # 更新的PDS REQ端口
                sub_port=6556,  # 更新的PDS SUB端口
                img_port=5559,  # 图像端口
                state_port=6556,  # 状态端口
                netlist=[{"name": "net2"}, {"name": "video_front"}]
            ),
            DeviceConfig(
                name="truck3", 
                caption="运输车3号",
                devtype="Truck",
                ip="192.168.10.253",  # truck3的不同IP
                req_port=6555,  # 更新的PDS REQ端口
                sub_port=6556,  # 更新的PDS SUB端口
                img_port=5559,  # 图像端口
                state_port=6556,  # 状态端口
                netlist=[{"name": "net3"}, {"name": "video_front"}]
            ),
            DeviceConfig(
                name="truck4", 
                caption="挖掘机1号",
                devtype="Excavator",
                ip="192.168.10.254",  # truck4的不同IP
                req_port=6555,  # 更新的PDS REQ端口
                sub_port=6556,  # 更新的PDS SUB端口
                img_port=5559,  # 图像端口
                state_port=6556,  # 状态端口
                netlist=[{"name": "net4"}, {"name": "video_front"}]
            ),
            DeviceConfig(
                name="truck5", 
                caption="挖掘机2号",
                devtype="Excavator",
                ip="192.168.10.255",  # truck5的不同IP
                req_port=6555,  # 更新的PDS REQ端口
                sub_port=6556,  # 更新的PDS SUB端口
                img_port=5559,  # 图像端口
                state_port=6556,  # 状态端口
                netlist=[{"name": "net5"}, {"name": "video_front"}]
            ),
            DeviceConfig(
                name="hoist1", 
                caption="推土机1号",
                devtype="Bulldozer",
                ip="192.168.10.250",  # hoist1的不同IP
                req_port=6555,  # 更新的PDS REQ端口
                sub_port=6556,  # 更新的PDS SUB端口
                img_port=5559,  # 图像端口
                state_port=6556,  # 状态端口
                netlist=[{"name": "net6"}, {"name": "video_front"}]
            )
        ]

    # 为向后兼容提供直接访问属性
    @property
    def HOST(self):
        return self.server.HOST

    @property
    def PORT(self):
        return self.server.PORT

    @property
    def DEBUG(self):
        return self.server.DEBUG

    @property
    def CORS_ORIGINS(self):
        return self.server.CORS_ORIGINS

    @property
    def ZMQ_TIMEOUT(self):
        return self.communication.ZMQ_TIMEOUT

    @property
    def HEARTBEAT_INTERVAL(self):
        return self.communication.HEARTBEAT_INTERVAL


# 全局配置实例
config = AppConfig()