#!/usr/bin/env python3
# coding=utf-8
"""
统一配置管理工具
用于生成和同步各个子系统的配置文件
"""

import json
import os
from pathlib import Path
from typing import Dict, Any

class ConfigManager:
    def __init__(self, config_path: str = "config/unified-device-config.json"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """加载统一配置文件"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def generate_device_control_config(self, output_path: str = "device_control_system/config/device_info_config.json"):
        """生成设备控制系统配置"""
        devices = []
        for device_name, device_info in self.config['devices'].items():
            device = {
                "name": device_name,
                "device_info": {
                    "id": device_info['id'],
                    "caption": device_info['display_name'],
                    "devtype": device_info['device_type'],
                    "ip": device_info['network']['ip']
                },
                "ports": {
                    "req_port": device_info['network']['ports']['req'],
                    "state_port": device_info['network']['ports']['state'],
                    "image_port": device_info['network']['ports']['image']
                }
            }
            devices.append(device)
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(devices, f, ensure_ascii=False, indent=2)
        
        print(f"✓ 已生成设备控制系统配置: {output_path}")
    
    def generate_remote_ctrl_ini(self, output_path: str = "remote_ctrl_api/config/generated_config.ini"):
        """生成远程控制API的INI配置"""
        config_lines = []
        
        # Server section
        config_lines.extend([
            "[Server]",
            f"host = {self.config['system_config']['server']['host']}",
            f"port = {self.config['system_config']['server']['port']}",
            f"debug = {str(self.config['system_config']['server']['debug']).lower()}",
            f"cors_origins = {self.config['system_config']['server']['cors_origins']}",
            ""
        ])
        
        # Communication section
        comm = self.config['system_config']['communication']
        config_lines.extend([
            "[Communication]",
            f"zmq_timeout = {comm['zmq_timeout']}",
            f"heartbeat_interval = {comm['heartbeat_interval']}",
            ""
        ])
        
        # Image section
        img = self.config['system_config']['image']
        config_lines.extend([
            "[Image]",
            f"img_default_port = {img['default_port']}",
            f"forward_quality = {img['forward_quality']}",
            f"supported_formats = {','.join(img['supported_formats'])}",
            f"max_width = {img['max_width']}",
            f"max_height = {img['max_height']}",
            ""
        ])
        
        # Logging section
        log = self.config['system_config']['logging']
        config_lines.extend([
            "[Logging]",
            f"log_level = {log['log_level']}",
            f"enable_debug_logging = {str(log['enable_debug_logging']).lower()}",
            ""
        ])
        
        # Device mapping
        config_lines.append("[DeviceMapping]")
        for i, (device_name, device_info) in enumerate(self.config['devices'].items(), 1):
            config_lines.append(f"device_id_{i} = {device_name}")
        config_lines.append("")
        
        # Device image ports
        config_lines.append("[DeviceImagePorts]")
        for device_name in self.config['devices']:
            config_lines.append(f"{device_name}_port = {self.config['system_config']['image']['default_port']}")
        config_lines.append("")
        
        # Individual device sections
        for i, (device_name, device_info) in enumerate(self.config['devices'].items(), 1):
            config_lines.extend([
                f"[Device{i}]",
                f"name = {device_name}",
                f"caption = {device_info['display_name']}",
                f"devtype = {device_info['device_type']}",
                f"ip = {device_info['network']['ip']}",
                f"req_port = {device_info['network']['ports']['req']}",
                f"sub_port = {device_info['network']['ports']['state']}",
                f"img_port = {device_info['network']['ports']['image']}",
                f"state_port = {device_info['network']['ports']['state']}",
                ""
            ])
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(config_lines))
        
        print(f"✓ 已生成远程控制API配置: {output_path}")
    
    def generate_frontend_devices_config(self, output_path: str = "webrtc-vue/public/devices-config.json"):
        """生成前端设备配置"""
        devices = []
        for device_info in self.config['devices'].values():
            device = {
                "id": device_info['id'],
                "name": device_info['name'],
                "status": device_info['frontend']['status'],
                "position": device_info['frontend']['position'],
                "mywebsocket": device_info['frontend']['mywebsocket']
            }
            devices.append(device)
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(devices, f, ensure_ascii=False, indent=2)
        
        print(f"✓ 已生成前端设备配置: {output_path}")
    
    def generate_frontend_stream_config(self, output_path: str = "webrtc-vue/src/config/generated-stream-config.js"):
        """生成前端视频流配置"""
        stream_config = {}
        
        for device_info in self.config['devices'].values():
            if device_info['video_streams']:  # 只有有视频流的设备才添加
                stream_config[device_info['id']] = device_info['video_streams']
        
        js_content = [
            "// 自动生成的视频流配置文件",
            "// 基于统一配置中心生成，请勿手动修改",
            "",
            "const deviceStreamConfig = {"
        ]
        
        for device_id, streams in stream_config.items():
            js_content.append(f"  // 设备{device_id}的视频流配置")
            js_content.append(f"  {device_id}: [")
            
            for stream in streams:
                js_content.extend([
                    "    {",
                    f"      id: \"{stream['id']}\",",
                    f"      video: \"{stream['url']}\",",
                    "      audio: null,",
                    "      options: \"rtptransport=tcp&timeout=60\",",
                    f"      title: \"{stream['title']}\"",
                    "    },"
                ])
            
            js_content[-1] = js_content[-1][:-1]  # 移除最后一个逗号
            js_content.append("  ],")
        
        if js_content[-1].endswith(','):
            js_content[-1] = js_content[-1][:-1]  # 移除最后一个逗号
            
        js_content.extend([
            "};",
            "",
            "export default deviceStreamConfig;"
        ])
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(js_content))
        
        print(f"✓ 已生成前端视频流配置: {output_path}")
    
    def sync_all_configs(self):
        """同步所有配置文件"""
        print("开始同步所有配置文件...")
        print("=" * 50)
        
        try:
            self.generate_device_control_config()
            self.generate_remote_ctrl_ini()
            self.generate_frontend_devices_config()
            self.generate_frontend_stream_config()
            
            print("=" * 50)
            print("✓ 所有配置文件同步完成!")
            print("\n配置映射关系:")
            print("- 统一配置 → 设备控制系统配置")
            print("- 统一配置 → 远程控制API配置")
            print("- 统一配置 → 前端设备配置")
            print("- 统一配置 → 前端视频流配置")
            
        except Exception as e:
            print(f"✗ 配置同步失败: {e}")
            raise

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='统一配置管理工具')
    parser.add_argument('--config', '-c', default='config/unified-device-config.json',
                       help='统一配置文件路径')
    parser.add_argument('--sync-all', '-s', action='store_true',
                       help='同步所有配置文件')
    parser.add_argument('--generate-device-control', action='store_true',
                       help='生成设备控制系统配置')
    parser.add_argument('--generate-remote-ctrl', action='store_true',
                       help='生成远程控制API配置')
    parser.add_argument('--generate-frontend-devices', action='store_true',
                       help='生成前端设备配置')
    parser.add_argument('--generate-frontend-streams', action='store_true',
                       help='生成前端视频流配置')
    
    args = parser.parse_args()
    
    try:
        manager = ConfigManager(args.config)
        
        if args.sync_all:
            manager.sync_all_configs()
        elif args.generate_device_control:
            manager.generate_device_control_config()
        elif args.generate_remote_ctrl:
            manager.generate_remote_ctrl_ini()
        elif args.generate_frontend_devices:
            manager.generate_frontend_devices_config()
        elif args.generate_frontend_streams:
            manager.generate_frontend_stream_config()
        else:
            # 默认显示帮助信息
            parser.print_help()
            
    except Exception as e:
        print(f"错误: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())