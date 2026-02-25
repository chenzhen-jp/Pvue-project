"""Configuration module for Remote Control API - Updated to use INI file"""

import os
from typing import Dict, List
from pydantic import BaseModel
from config.config_parser import config_parser, DeviceConfig


class ServerConfig:
    """Server configuration"""
    HOST = config_parser.server_host
    PORT = config_parser.server_port
    DEBUG = config_parser.server_debug
    CORS_ORIGINS = config_parser.cors_origins


class CommunicationConfig:
    """Communication settings"""
    ZMQ_TIMEOUT = config_parser.zmq_timeout
    HEARTBEAT_INTERVAL = config_parser.heartbeat_interval


class ImageConfig:
    """Image processing configuration"""
    IMG_DEFAULT_PORT = config_parser.img_default_port
    FORWARD_QUALITY = config_parser.forward_quality
    SUPPORTED_FORMATS = config_parser.supported_formats
    MAX_WIDTH = config_parser.max_width
    MAX_HEIGHT = config_parser.max_height


class LoggingConfig:
    """Logging configuration"""
    LOG_LEVEL = config_parser.log_level
    ENABLE_DEBUG_LOGGING = config_parser.enable_debug_logging


class DeviceMappingConfig:
    """Device ID mapping configuration"""
    DEVICE_ID_MAPPING = config_parser.device_id_mapping
    
    # Device image port mapping - all devices use the same image port (5559), but different IPs
    DEVICE_IMAGE_PORTS = config_parser.device_image_ports


class AppConfig:
    """Application configuration - combines all configurations"""
    
    # Include all configuration classes
    server = ServerConfig
    communication = CommunicationConfig
    image = ImageConfig
    logging = LoggingConfig
    device_mapping = DeviceMappingConfig
    
    # Make some properties accessible at the top level for backward compatibility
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

    # Default devices configuration
    @property
    def DEFAULT_DEVICES(self):
        # Return devices as-is since they match the expected structure
        return config_parser.all_devices


# Global configuration instance
config = AppConfig()