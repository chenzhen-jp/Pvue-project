#!/usr/bin/env python3
"""
图像接收模块 - 用于接收设备图像数据
通过端口5559接收图像数据
"""

import zmq
import json
import time
import threading
from typing import Dict, Optional, Callable
import logging
import sys
import numpy as np
import cv2
from datetime import datetime
import base64

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ImageReceiver:
    """
    设备图像接收器 - 使用端口5559
    """
    
    def __init__(self, ip: str = "192.168.10.251", img_port: int = 5559):
        """
        初始化设备图像接收器
        
        Args:
            ip: 设备服务器IP地址
            img_port: 图像端口（设备图像数据端口为5559）
        """
        self.ip = ip
        self.img_port = img_port
        self.context = zmq.Context()
        self.img_socket = None
        self.running = False
        self.receiver_thread = None
        self.image_count = 0
        self.last_image_time = None
        self.image_callbacks = []
        
        # 初始化SUB套接字用于图像
        self._initialize_socket()
    
    def _initialize_socket(self):
        """初始化ZMQ SUB套接字用于图像"""
        try:
            # 创建SUB套接字
            self.img_socket = self.context.socket(zmq.SUB)
            img_addr = f"tcp://{self.ip}:{self.img_port}"
            self.img_socket.connect(img_addr)
            
            # 订阅所有消息
            self.img_socket.setsockopt(zmq.SUBSCRIBE, b"")  # 订阅所有主题
            
            # 设置接收超时（毫秒）
            self.img_socket.setsockopt(zmq.RCVTIMEO, 1000)
            
            logger.info(f"设备图像接收器已连接到 {img_addr}")
            
        except Exception as e:
            logger.error(f"初始化设备图像接收器ZMQ套接字失败: {str(e)}")
            raise
    
    def add_callback(self, callback: Callable[[np.ndarray], None]):
        """添加图像回调函数"""
        self.image_callbacks.append(callback)
    
    def start_receiving(self):
        """开始接收设备图像数据（在新线程中运行）"""
        self.running = True
        self.receiver_thread = threading.Thread(target=self._image_receive_loop)
        self.receiver_thread.daemon = True
        self.receiver_thread.start()
        logger.info("开始接收设备图像数据...")
    
    def stop_receiving(self):
        """停止接收设备图像数据"""
        self.running = False
        if self.receiver_thread:
            self.receiver_thread.join(timeout=2)
        logger.info("已停止接收设备图像数据")
    
    def _image_receive_loop(self):
        """接收设备图像数据的主循环"""
        while self.running:
            try:
                # 尝试接收图像数据（可能是序列化的图像数据或base64编码）
                message_data = self.img_socket.recv(flags=zmq.NOBLOCK)
                
                # 尝试解码图像
                try:
                    # 首先尝试作为JSON消息处理
                    message = json.loads(message_data.decode('utf-8'))
                    
                    # 根据实际消息格式查找图像数据
                    # 检查是否是预期的图像消息格式: {"content":{"data":"base64..."}}
                    if 'content' in message and 'data' in message['content']:
                        image_data = message['content']['data']
                        if isinstance(image_data, str):
                            # 解码base64图像
                            image_bytes = base64.b64decode(image_data)
                            nparr = np.frombuffer(image_bytes, np.uint8)
                            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                        else:
                            logger.warning("消息中的图像数据不是字符串格式")
                            image = None
                    elif 'image' in message:
                        # 兼容旧格式: {"image":"base64..."}
                        if isinstance(message['image'], str):
                            # 解码base64图像
                            image_bytes = base64.b64decode(message['image'])
                            nparr = np.frombuffer(image_bytes, np.uint8)
                            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                        else:
                            # 假设是numpy数组格式
                            image = np.array(message['image'])
                    else:
                        # 尝试直接解码为图像
                        nparr = np.frombuffer(message_data, np.uint8)
                        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                except json.JSONDecodeError:
                    # 如果不是JSON格式，直接尝试解码为图像
                    nparr = np.frombuffer(message_data, np.uint8)
                    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                except Exception as e:
                    logger.error(f"解码图像数据时出错: {str(e)}")
                    image = None
                
                if image is not None and image.size > 0:
                    # 更新统计信息
                    self.image_count += 1
                    self.last_image_time = datetime.now()
                    
                    # 执行所有图像回调函数
                    for callback in self.image_callbacks:
                        try:
                            callback(image)
                        except Exception as e:
                            logger.error(f"执行设备图像回调函数时出错: {str(e)}")
                else:
                    logger.warning("无法解码接收到的图像数据")
                        
            except zmq.Again:
                # 没有消息可接收，继续循环
                continue
            except Exception as e:
                if self.running:  # 只在不是主动停止时记录错误
                    logger.error(f"接收设备图像数据时出错: {str(e)}")
                time.sleep(0.1)  # 避免忙等待
    
    def receive_single_image(self, timeout: int = 5000) -> Optional[np.ndarray]:
        """
        接收单张图像
        
        Args:
            timeout: 超时时间（毫秒）
            
        Returns:
            接收到的图像，如果超时则返回None
        """
        try:
            # 临时设置超时
            original_timeout = self.img_socket.getsockopt(zmq.RCVTIMEO)
            self.img_socket.setsockopt(zmq.RCVTIMEO, timeout)
            
            message_data = self.img_socket.recv(flags=zmq.NOBLOCK)
            
            # 恢复原始超时设置
            self.img_socket.setsockopt(zmq.RCVTIMEO, original_timeout)
            
            # 尝试解码图像
            try:
                # 首先尝试作为JSON消息处理
                message = json.loads(message_data.decode('utf-8'))
                
                # 根据实际消息格式查找图像数据
                # 检查是否是预期的图像消息格式: {"content":{"data":"base64..."}}
                if 'content' in message and 'data' in message['content']:
                    image_data = message['content']['data']
                    if isinstance(image_data, str):
                        # 解码base64图像
                        image_bytes = base64.b64decode(image_data)
                        nparr = np.frombuffer(image_bytes, np.uint8)
                        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    else:
                        logger.warning("消息中的图像数据不是字符串格式")
                        image = None
                elif 'image' in message:
                    # 兼容旧格式: {"image":"base64..."}
                    if isinstance(message['image'], str):
                        # 解码base64图像
                        image_bytes = base64.b64decode(message['image'])
                        nparr = np.frombuffer(image_bytes, np.uint8)
                        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    else:
                        image = np.array(message['image'])
                else:
                    # 尝试直接解码为图像
                    nparr = np.frombuffer(message_data, np.uint8)
                    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            except json.JSONDecodeError:
                # 如果不是JSON格式，直接尝试解码为图像
                nparr = np.frombuffer(message_data, np.uint8)
                image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            except Exception as e:
                logger.error(f"解码图像数据时出错: {str(e)}")
                image = None
            
            return image
        except zmq.Again:
            logger.info(f"在{timeout/1000}秒内未收到设备图像数据")
            return None
        except Exception as e:
            logger.error(f"接收单张图像时出错: {str(e)}")
            return None
    
    def get_statistics(self) -> Dict:
        """获取图像接收统计信息"""
        return {
            "image_count": self.image_count,
            "last_image_time": self.last_image_time.isoformat() if self.last_image_time else None,
            "running": self.running
        }
    
    def close(self):
        """关闭图像套接字和上下文"""
        self.running = False
        if self.img_socket:
            self.img_socket.close()
        if self.context:
            self.context.term()
        logger.info("已关闭设备图像接收器ZMQ连接")


def image_callback(image: np.ndarray):
    """设备图像回调函数示例"""
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
    height, width = image.shape[:2]
    print(f"[{timestamp}] 收到设备图像: {width}x{height}px")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='设备图像接收器 - 通过端口5559接收图像')
    parser.add_argument('--ip', type=str, default='192.168.10.251',
                       help='设备服务器IP地址 (默认: 192.168.10.251)')
    parser.add_argument('--port', type=int, default=5559,
                       help='图像端口 (设备图像数据端口，默认: 5559)')
    parser.add_argument('--mode', choices=['continuous', 'single'], default='continuous',
                       help='运行模式: continuous(持续接收), single(接收一张后退出)')
    
    args = parser.parse_args()
    
    image_receiver = None
    try:
        # 创建图像接收器实例
        image_receiver = ImageReceiver(ip=args.ip, img_port=args.port)
        
        if args.mode == 'single':
            # 单次接收模式
            logger.info("等待单张设备图像数据...")
            image = image_receiver.receive_single_image(timeout=10000)
            if image is not None:
                height, width = image.shape[:2]
                print(f"接收到设备图像: {width}x{height}px")
                # 可以选择保存图像
                cv2.imwrite("received_image.jpg", image)
                print("图像已保存为 received_image.jpg")
            else:
                print("未在指定时间内接收到设备图像数据")
        else:
            # 持续接收模式
            logger.info("启动设备图像接收器...")
            image_receiver.add_callback(image_callback)
            image_receiver.start_receiving()
            
            logger.info("按 Ctrl+C 停止接收...")
            try:
                # 主线程等待用户中断
                while True:
                    time.sleep(1)
                    
                    # 每隔一段时间显示统计信息
                    stats = image_receiver.get_statistics()
                    if stats['image_count'] > 0 and stats['image_count'] % 5 == 0:
                        print(f"[图像统计] 已接收 {stats['image_count']} 张图像")
                        
            except KeyboardInterrupt:
                logger.info("\n收到中断信号，正在停止...")
    
    except KeyboardInterrupt:
        logger.info("收到中断信号")
    except Exception as e:
        logger.error(f"程序执行出错: {str(e)}")
        return 1
    finally:
        if image_receiver:
            image_receiver.close()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())