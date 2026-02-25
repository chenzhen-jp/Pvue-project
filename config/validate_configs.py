#!/usr/bin/env python3
"""
配置文件验证工具
检查各个配置文件的一致性和完整性
"""

import json
import configparser
from pathlib import Path
from typing import Dict, List, Any, Tuple

class ConfigValidator:
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.errors = []
        self.warnings = []
    
    def validate_unified_config(self, config_path: str = "config/unified-device-config.json") -> bool:
        """验证统一配置文件"""
        config_file = self.project_root / config_path
        
        if not config_file.exists():
            self.errors.append(f"统一配置文件不存在: {config_file}")
            return False
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 验证基本结构
            required_keys = ['version', 'metadata', 'devices', 'system_config']
            for key in required_keys:
                if key not in config:
                    self.errors.append(f"统一配置缺少必需字段: {key}")
            
            # 验证设备配置
            devices = config.get('devices', {})
            if not devices:
                self.errors.append("统一配置中没有设备信息")
                return False
            
            device_ids = set()
            device_names = set()
            
            for device_name, device_info in devices.items():
                # 验证设备基本信息
                required_device_fields = ['id', 'name', 'display_name', 'device_type', 'network']
                for field in required_device_fields:
                    if field not in device_info:
                        self.errors.append(f"设备 {device_name} 缺少字段: {field}")
                
                # 检查ID唯一性
                if device_info['id'] in device_ids:
                    self.errors.append(f"设备ID重复: {device_info['id']}")
                device_ids.add(device_info['id'])
                
                # 检查名称一致性
                if device_info['name'] != device_name:
                    self.errors.append(f"设备名称不一致: {device_name} vs {device_info['name']}")
                device_names.add(device_name)
                
                # 验证网络配置
                network = device_info.get('network', {})
                required_network_fields = ['ip', 'ports']
                for field in required_network_fields:
                    if field not in network:
                        self.errors.append(f"设备 {device_name} 网络配置缺少字段: {field}")
                
                ports = network.get('ports', {})
                required_ports = ['req', 'state', 'image']
                for port in required_ports:
                    if port not in ports:
                        self.errors.append(f"设备 {device_name} 端口配置缺少: {port}")
            
            print(f"✓ 统一配置验证通过 ({len(devices)} 个设备)")
            return True
            
        except json.JSONDecodeError as e:
            self.errors.append(f"统一配置文件格式错误: {e}")
            return False
        except Exception as e:
            self.errors.append(f"验证统一配置时发生错误: {e}")
            return False
    
    def validate_device_control_config(self) -> bool:
        """验证设备控制系统配置"""
        config_file = self.project_root / "device_control_system" / "config" / "device_info_config.json"
        
        if not config_file.exists():
            self.warnings.append("设备控制系统配置文件不存在")
            return True
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                devices = json.load(f)
            
            if not isinstance(devices, list):
                self.errors.append("设备控制系统配置格式错误：应为数组")
                return False
            
            device_names = [d.get('name') for d in devices if isinstance(d, dict)]
            print(f"✓ 设备控制系统配置验证通过 ({len(device_names)} 个设备): {', '.join(device_names)}")
            return True
            
        except Exception as e:
            self.errors.append(f"验证设备控制系统配置时发生错误: {e}")
            return False
    
    def validate_remote_ctrl_config(self) -> bool:
        """验证远程控制API配置"""
        config_files = [
            self.project_root / "remote_ctrl_api" / "config" / "config.ini",
            self.project_root / "remote_ctrl_api" / "config" / "enhanced_config.ini"
        ]
        
        validation_results = []
        
        for config_file in config_files:
            if not config_file.exists():
                self.warnings.append(f"远程控制配置文件不存在: {config_file}")
                continue
            
            try:
                config = configparser.ConfigParser()
                config.read(config_file, encoding='utf-8')
                
                # 检查基本section
                required_sections = ['Server', 'Communication', 'DeviceMapping']
                missing_sections = [sec for sec in required_sections if sec not in config.sections()]
                
                if missing_sections:
                    self.errors.append(f"{config_file.name} 缺少sections: {missing_sections}")
                    validation_results.append(False)
                else:
                    device_count = sum(1 for sec in config.sections() if sec.startswith('Device'))
                    print(f"✓ {config_file.name} 验证通过 ({device_count} 个设备配置)")
                    validation_results.append(True)
                    
            except Exception as e:
                self.errors.append(f"验证 {config_file.name} 时发生错误: {e}")
                validation_results.append(False)
        
        return all(validation_results) if validation_results else True
    
    def validate_frontend_configs(self) -> bool:
        """验证前端配置"""
        # 验证设备配置JSON
        devices_config = self.project_root / "webrtc-vue" / "public" / "devices-config.json"
        if devices_config.exists():
            try:
                with open(devices_config, 'r', encoding='utf-8') as f:
                    devices = json.load(f)
                device_names = [d.get('name') for d in devices if isinstance(d, dict)]
                print(f"✓ 前端设备配置验证通过 ({len(device_names)} 个设备): {', '.join(device_names)}")
            except Exception as e:
                self.errors.append(f"验证前端设备配置时发生错误: {e}")
                return False
        else:
            self.warnings.append("前端设备配置文件不存在")
        
        # 验证JS配置文件
        js_configs = [
            "webrtc-vue/src/config/devices.js",
            "webrtc-vue/src/config/device-id-mapping.js",
            "webrtc-vue/src/config/stream-config.js"
        ]
        
        for js_config in js_configs:
            config_file = self.project_root / js_config
            if config_file.exists():
                try:
                    with open(config_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    if "export" in content and ("const" in content or "function" in content):
                        print(f"✓ {js_config} 格式验证通过")
                    else:
                        self.warnings.append(f"{js_config} 可能不是有效的JS模块")
                except Exception as e:
                    self.errors.append(f"验证 {js_config} 时发生错误: {e}")
                    return False
            else:
                self.warnings.append(f"前端JS配置文件不存在: {js_config}")
        
        return True
    
    def check_config_consistency(self) -> bool:
        """检查配置之间的一致性"""
        # 加载统一配置
        unified_config_file = self.project_root / "config" / "unified-device-config.json"
        if not unified_config_file.exists():
            self.errors.append("无法检查一致性：统一配置文件不存在")
            return False
        
        try:
            with open(unified_config_file, 'r', encoding='utf-8') as f:
                unified_config = json.load(f)
            
            unified_devices = set(unified_config['devices'].keys())
            
            # 检查设备控制系统配置一致性
            device_control_file = self.project_root / "device_control_system" / "config" / "device_info_config.json"
            if device_control_file.exists():
                with open(device_control_file, 'r', encoding='utf-8') as f:
                    device_control_config = json.load(f)
                device_control_devices = {d['name'] for d in device_control_config}
                
                if unified_devices != device_control_devices:
                    diff_unified = unified_devices - device_control_devices
                    diff_control = device_control_devices - unified_devices
                    if diff_unified:
                        self.errors.append(f"设备控制系统缺少设备: {diff_unified}")
                    if diff_control:
                        self.errors.append(f"设备控制系统有多余设备: {diff_control}")
            
            # 检查前端配置一致性
            frontend_config_file = self.project_root / "webrtc-vue" / "public" / "devices-config.json"
            if frontend_config_file.exists():
                with open(frontend_config_file, 'r', encoding='utf-8') as f:
                    frontend_config = json.load(f)
                frontend_devices = {d['name'] for d in frontend_config}
                
                # 前端使用的是英文设备名
                if unified_devices != frontend_devices:
                    diff_unified = unified_devices - frontend_devices
                    diff_frontend = frontend_devices - unified_devices
                    if diff_unified:
                        self.errors.append(f"前端配置缺少设备: {diff_unified}")
                    if diff_frontend:
                        self.errors.append(f"前端配置有多余设备: {diff_frontend}")
            
            if not self.errors:
                print("✓ 所有配置文件一致性检查通过")
                return True
            else:
                return False
                
        except Exception as e:
            self.errors.append(f"检查配置一致性时发生错误: {e}")
            return False
    
    def run_validation(self) -> Tuple[bool, List[str], List[str]]:
        """运行完整的配置验证"""
        print("开始配置验证...")
        print("=" * 50)
        
        validations = [
            ("统一配置", self.validate_unified_config),
            ("设备控制系统配置", self.validate_device_control_config),
            ("远程控制API配置", self.validate_remote_ctrl_config),
            ("前端配置", self.validate_frontend_configs),
            ("配置一致性", self.check_config_consistency)
        ]
        
        all_passed = True
        for name, validator in validations:
            print(f"\n验证 {name}...")
            try:
                passed = validator()
                if not passed:
                    all_passed = False
                    print(f"✗ {name} 验证失败")
                else:
                    print(f"✓ {name} 验证通过")
            except Exception as e:
                self.errors.append(f"{name} 验证过程中发生异常: {e}")
                all_passed = False
                print(f"✗ {name} 验证异常")
        
        print("\n" + "=" * 50)
        if self.warnings:
            print("警告:")
            for warning in self.warnings:
                print(f"  ⚠ {warning}")
            print()
        
        if self.errors:
            print("错误:")
            for error in self.errors:
                print(f"  ✗ {error}")
            print()
            print("✗ 配置验证失败")
        else:
            print("✓ 所有配置验证通过!")
        
        return all_passed, self.errors, self.warnings

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='配置文件验证工具')
    parser.add_argument('--project-root', '-p', default='.',
                       help='项目根目录路径')
    
    args = parser.parse_args()
    
    validator = ConfigValidator(args.project_root)
    success, errors, warnings = validator.run_validation()
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())