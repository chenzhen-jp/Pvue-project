"""Configuration parser for ini file"""

import configparser
import os
from typing import Dict, List
from pydantic import BaseModel


class DeviceConfig(BaseModel):
    """Device configuration model"""
    name: str
    caption: str
    devtype: str
    ip: str
    req_port: int
    sub_port: int
    img_port: int
    state_port: int
    netlist: List[Dict[str, str]] = []


class ConfigParser:
    def __init__(self, config_file: str = None):
        self.config = configparser.ConfigParser()
        
        # 如果没有指定配置文件，尝试多个可能的位置
        if config_file is None:
            possible_paths = [
                "config/config.ini",
                "remote_ctrl_api/config/config.ini",
                os.path.join(os.path.dirname(__file__), "config.ini"),
                os.path.join(os.getcwd(), "remote_ctrl_api", "config", "config.ini")
            ]
            
            config_loaded = False
            for path in possible_paths:
                if os.path.exists(path):
                    self.config.read(path, encoding='utf-8')
                    config_loaded = True
                    print(f"配置文件已加载: {path}")
                    break
            
            if not config_loaded:
                print("警告: 无法找到配置文件，使用默认配置")
                # 创建基本配置
                self._create_default_config()
        else:
            self.config.read(config_file, encoding='utf-8')

    @property
    def server_host(self):
        return self.config.get('Server', 'host', fallback='0.0.0.0')

    @property
    def server_port(self):
        return self.config.getint('Server', 'port', fallback=8000)

    @property
    def server_debug(self):
        return self.config.getboolean('Server', 'debug', fallback=False)

    @property
    def cors_origins(self):
        origins_str = self.config.get('Server', 'cors_origins', fallback='*')
        return [origin.strip() for origin in origins_str.split(',')]

    @property
    def zmq_timeout(self):
        return self.config.getint('Communication', 'zmq_timeout', fallback=5000)

    @property
    def heartbeat_interval(self):
        return self.config.getint('Communication', 'heartbeat_interval', fallback=200)

    @property
    def img_default_port(self):
        return self.config.getint('Image', 'img_default_port', fallback=5559)

    @property
    def forward_quality(self):
        return self.config.getint('Image', 'forward_quality', fallback=90)

    @property
    def supported_formats(self):
        formats_str = self.config.get('Image', 'supported_formats', fallback='jpeg,jpg,png')
        return [fmt.strip() for fmt in formats_str.split(',')]

    @property
    def max_width(self):
        return self.config.getint('Image', 'max_width', fallback=1920)

    @property
    def max_height(self):
        return self.config.getint('Image', 'max_height', fallback=1080)

    @property
    def log_level(self):
        return self.config.get('Logging', 'log_level', fallback='INFO')

    @property
    def enable_debug_logging(self):
        return self.config.getboolean('Logging', 'enable_debug_logging', fallback=False)

    @property
    def device_id_mapping(self):
        mapping = {}
        for i in range(1, 7):  # Devices 1 to 6
            device_id = self.config.get(f'DeviceMapping', f'device_id_{i}', fallback=f'device{i}')
            mapping[i] = device_id
        return mapping

    @property
    def device_image_ports(self):
        ports = {}
        devices = ['truck1', 'truck2', 'truck3', 'truck4', 'truck5', 'hoist1']
        for device in devices:
            port = self.config.getint('DeviceImagePorts', f'{device}_port', fallback=5559)
            ports[device] = port
        return ports

    def get_device_config(self, device_number: int):
        section = f'Device{device_number}'
        if not self.config.has_section(section):
            return None
        
        return DeviceConfig(
            name=self.config.get(section, 'name'),
            caption=self.config.get(section, 'caption'),
            devtype=self.config.get(section, 'devtype'),
            ip=self.config.get(section, 'ip'),
            req_port=self.config.getint(section, 'req_port'),
            sub_port=self.config.getint(section, 'sub_port'),
            img_port=self.config.getint(section, 'img_port'),
            state_port=self.config.getint(section, 'state_port')
        )

    def _create_default_config(self):
        """Create default configuration when config file is not found"""
        # Add default sections
        sections = ['Server', 'Communication', 'Image', 'Logging', 'DeviceMapping', 'DeviceImagePorts']
        for section in sections:
            if not self.config.has_section(section):
                self.config.add_section(section)
        
        # Set default values
        self.config.set('Server', 'host', '0.0.0.0')
        self.config.set('Server', 'port', '8000')
        self.config.set('Server', 'debug', 'false')
        self.config.set('Server', 'cors_origins', '*')
        
        self.config.set('Communication', 'zmq_timeout', '5000')
        self.config.set('Communication', 'heartbeat_interval', '200')
        
        self.config.set('Image', 'img_default_port', '5559')
        self.config.set('Image', 'forward_quality', '90')
        self.config.set('Image', 'supported_formats', 'jpeg,jpg,png')
        self.config.set('Image', 'max_width', '1920')
        self.config.set('Image', 'max_height', '1080')
        
        self.config.set('Logging', 'log_level', 'INFO')
        self.config.set('Logging', 'enable_debug_logging', 'false')
        
        # Device mappings
        for i in range(1, 7):
            self.config.set('DeviceMapping', f'device_id_{i}', f'device{i}')
        
        # Device image ports
        devices = ['truck1', 'truck2', 'truck3', 'truck4', 'truck5', 'hoist1']
        for device in devices:
            self.config.set('DeviceImagePorts', f'{device}_port', '5559')
        
        # Default devices
        default_devices = [
            ('Device1', 'truck1', '运输车1号', 'Truck', '192.168.10.251'),
            ('Device2', 'truck2', '运输车2号', 'Truck', '192.168.10.57'),
            ('Device3', 'truck3', '运输车3号', 'Truck', '192.168.10.253'),
            ('Device4', 'truck4', '挖掘机1号', 'Excavator', '192.168.10.254'),
            ('Device5', 'truck5', '挖掘机2号', 'Excavator', '192.168.10.255'),
            ('Device6', 'hoist1', '推土机1号', 'Bulldozer', '192.168.10.250')
        ]
        
        for section, name, caption, devtype, ip in default_devices:
            self.config.add_section(section)
            self.config.set(section, 'name', name)
            self.config.set(section, 'caption', caption)
            self.config.set(section, 'devtype', devtype)
            self.config.set(section, 'ip', ip)
            self.config.set(section, 'req_port', '6555')
            self.config.set(section, 'sub_port', '6556')
            self.config.set(section, 'img_port', '5559')
            self.config.set(section, 'state_port', '6556')

    @property
    def all_devices(self):
        devices = []
        for i in range(1, 7):  # Devices 1 to 6
            device_config = self.get_device_config(i)
            if device_config:
                devices.append(device_config)
        return devices


# Global configuration instance
config_parser = ConfigParser()