"""
设备控制器 - 统一管理三个端口的设备通信
- 端口6556：设备状态接收
- 端口5559：设备图像接收
- 端口6555：指令发送
"""

import threading
import time
from typing import Dict, Optional, Callable
import logging
import numpy as np

from remote_ctrl_api.communication import communicator
from device_manager import device_manager
from image_receiver import ImageReceiver

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DeviceController:
    """
    综合设备控制器 - 统一管理设备的三种通信端口
    """
    
    def __init__(self, ip: str = "192.168.10.251"):
        """
        初始化设备控制器
        
        Args:
            ip: 设备服务器IP地址
        """
        self.ip = ip
        self.status_port = 6556  # 状态端口
        self.image_port = 5559   # 图像端口
        self.command_port = 6555 # 指令端口
        
        # 初始化各端口组件
        self.image_receiver = ImageReceiver(ip=ip, img_port=self.image_port)
        
        # 图像回调函数列表
        self.image_callbacks = []
        self.state_callbacks = []
        
        # 状态接收统计
        self.state_count = 0
        self.last_state_time = None
        
        logger.info(f"设备控制器已初始化 - IP: {ip}")
        logger.info(f"状态端口: {self.status_port}, 图像端口: {self.image_port}, 指令端口: {self.command_port}")
    
    def add_image_callback(self, callback: Callable[[np.ndarray], None]):
        """添加图像回调函数"""
        self.image_receiver.add_callback(callback)
        self.image_callbacks.append(callback)
    
    def add_state_callback(self, callback: Callable[[Dict], None]):
        """添加状态回调函数"""
        self.state_callbacks.append(callback)
    
    def connect_device(self, device_name: str) -> bool:
        """
        连接设备 - 初始化通信
        
        Args:
            device_name: 设备名称
            
        Returns:
            是否连接成功
        """
        logger.info(f"正在连接设备: {device_name}")
        
        # 获取设备配置
        device = next((d for d in device_manager.get_devices() if d.name == device_name), None)
        if not device:
            logger.error(f"设备不存在: {device_name}")
            return False
        
        # 初始化通信套接字
        success = communicator.initialize_device_socket(
            device_name, 
            device.ip, 
            self.command_port,  # 指令端口
            self.status_port,   # 状态端口
            self.image_port     # 图像端口
        )
        
        if success:
            # 连接设备到设备管理器
            device_manager.connect_device(device_name)
            logger.info(f"设备连接成功: {device_name}")
        else:
            logger.error(f"设备连接失败: {device_name}")
        
        return success
    
    def disconnect_device(self, device_name: str):
        """
        断开设备连接
        
        Args:
            device_name: 设备名称
        """
        device_manager.disconnect_device(device_name)
        communicator.cleanup_device_sockets(device_name)
        logger.info(f"已断开设备连接: {device_name}")
    
    def start_image_receiving(self):
        """开始接收图像数据"""
        self.image_receiver.start_receiving()
        logger.info("已开始接收设备图像数据")
    
    def stop_image_receiving(self):
        """停止接收图像数据"""
        self.image_receiver.stop_receiving()
        logger.info("已停止接收设备图像数据")
    
    def start_state_monitoring(self):
        """开始监控设备状态（在后台线程中运行）"""
        thread = threading.Thread(target=self._state_monitoring_loop)
        thread.daemon = True
        thread.start()
        logger.info("已开始监控设备状态")
    
    def _state_monitoring_loop(self):
        """状态监控主循环"""
        while True:
            try:
                # 获取所有连接的设备
                connected_devices = [d.name for d in device_manager.get_devices() if device_manager.is_connected(d.name)]
                
                for device_name in connected_devices:
                    try:
                        # 接收状态更新
                        state_update = communicator.receive_state_updates(device_name)
                        if state_update:
                            # 更新统计信息
                            self.state_count += 1
                            self.last_state_time = time.time()
                            
                            # 执行所有状态回调函数
                            for callback in self.state_callbacks:
                                try:
                                    callback(state_update)
                                except Exception as e:
                                    logger.error(f"执行设备状态回调函数时出错: {str(e)}")
                    except Exception as e:
                        logger.error(f"接收设备 {device_name} 状态时出错: {str(e)}")
                
                # 短暂休眠避免忙等待
                time.sleep(0.1)
                
            except Exception as e:
                logger.error(f"状态监控循环出错: {str(e)}")
                time.sleep(1)
    
    def send_command(self, device_name: str, command: str, params: Dict) -> Dict:
        """
        发送指令到设备
        
        Args:
            device_name: 设备名称
            command: 指令类型
            params: 指令参数
            
        Returns:
            指令执行结果
        """
        if not device_manager.is_connected(device_name):
            logger.error(f"设备未连接: {device_name}")
            return {"status": "error", "message": "Device not connected"}
        
        # 发送命令
        result = communicator.send_command(device_name, command, params)
        
        if result["status"] == "success":
            logger.info(f"指令发送成功 - 设备: {device_name}, 指令: {command}")
        else:
            logger.error(f"指令发送失败 - 设备: {device_name}, 指令: {command}, 错误: {result['message']}")
        
        return result
    
    def receive_single_image(self, timeout: int = 5000) -> Optional[np.ndarray]:
        """
        接收单张图像
        
        Args:
            timeout: 超时时间（毫秒）
            
        Returns:
            接收到的图像，如果超时则返回None
        """
        return self.image_receiver.receive_single_image(timeout=timeout)
    
    def get_statistics(self) -> Dict:
        """获取设备通信统计信息"""
        return {
            "image_stats": self.image_receiver.get_statistics(),
            "state_count": self.state_count,
            "last_state_time": self.last_state_time,
            "image_callbacks_count": len(self.image_callbacks),
            "state_callbacks_count": len(self.state_callbacks)
        }
    
    def close(self):
        """关闭所有连接和资源"""
        # 停止图像接收
        self.image_receiver.stop_receiving()
        
        # 关闭图像接收器
        self.image_receiver.close()
        
        # 关闭所有通信
        communicator.close_all()
        
        logger.info("已关闭设备控制器所有资源")


def device_state_callback(state_update: Dict):
    """设备状态回调函数示例"""
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
    if 'device' in state_update:
        print(f"[{timestamp}] 收到设备状态更新: {state_update['device']}")


def device_image_callback(image: np.ndarray):
    """设备图像回调函数示例"""
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
    height, width = image.shape[:2]
    print(f"[{timestamp}] 收到设备图像: {width}x{height}px")


def main():
    """主函数 - 演示综合设备控制器的使用"""
    import argparse
    
    parser = argparse.ArgumentParser(description='综合设备控制器 - 管理设备的三个通信端口')
    parser.add_argument('--ip', type=str, default='192.168.10.251',
                       help='设备服务器IP地址 (默认: 192.168.10.251)')
    parser.add_argument('--device', type=str, default='truck1',
                       help='要连接的设备名称 (默认: truck1)')
    
    args = parser.parse_args()
    
    controller = None
    try:
        # 创建设备控制器
        controller = DeviceController(ip=args.ip)
        
        # 添加状态和图像回调函数
        controller.add_state_callback(device_state_callback)
        controller.add_image_callback(device_image_callback)
        
        # 连接设备
        if controller.connect_device(args.device):
            print(f"成功连接到设备: {args.device}")
            
            # 开始接收图像
            controller.start_image_receiving()
            
            # 开始监控状态
            controller.start_state_monitoring()
            
            print("开始接收设备数据...")
            print("状态数据通过端口6556接收")
            print("图像数据通过端口5559接收") 
            print("指令通过端口6555发送")
            print("按 Ctrl+C 停止...")
            
            try:
                # 演示发送指令
                import time
                time.sleep(2)  # 等待连接稳定
                
                # 示例：发送一个简单的指令
                cmd_result = controller.send_command(
                    device_name=args.device,
                    command="CLIENT_ALIVE", 
                    params={}
                )
                print(f"指令发送结果: {cmd_result}")
                
                # 主循环
                while True:
                    time.sleep(1)
                    
                    # 显示统计信息
                    stats = controller.get_statistics()
                    if stats['state_count'] > 0 and stats['state_count'] % 10 == 0:
                        print(f"[统计] 状态更新: {stats['state_count']}, "
                              f"图像数量: {stats['image_stats']['image_count']}")
                        
            except KeyboardInterrupt:
                print("\n收到中断信号，正在停止...")
        else:
            print(f"连接设备 {args.device} 失败")
    
    except KeyboardInterrupt:
        print("收到中断信号")
    except Exception as e:
        logger.error(f"程序执行出错: {str(e)}")
        return 1
    finally:
        if controller:
            controller.close()
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())