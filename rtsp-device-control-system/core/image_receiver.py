# coding=utf-8
"""图像接收器 - 用于接收设备图像数据"""

import zmq
import json
import time
import threading
from typing import Dict, Optional, Callable, List
import logging
import numpy as np
import cv2
from datetime import datetime
import base64

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)  # 显式设置日志级别为 DEBUG


class ImageReceiver:
    """设备图像接收器"""
    
    def __init__(self, ip: str = "192.168.10.251", img_port: int = 5559):
        """
        初始化设备图像接收器
        
        Args:
            ip: 设备服务器 IP 地址
            img_port: 图像端口（默认 5559）
        """
        self.ip = ip
        self.img_port = img_port
        self.context = zmq.Context()
        self.img_socket = None
        self.running = False
        self.receiver_thread = None
        self.image_count = 0
        self.last_image_time = None
        self.image_callbacks: List[Callable[[np.ndarray], None]] = []
        
        # 初始化 SUB 套接字用于图像
        self._initialize_socket()
    
    def _initialize_socket(self):
        """初始化 ZMQ SUB 套接字用于图像"""
        try:
            # 创建 SUB 套接字
            self.img_socket = self.context.socket(zmq.SUB)
            img_addr = f"tcp://{self.ip}:{self.img_port}"
            self.img_socket.connect(img_addr)
            
            # 订阅所有消息
            self.img_socket.setsockopt(zmq.SUBSCRIBE, b"")
            
            # 设置接收超时（毫秒）
            self.img_socket.setsockopt(zmq.RCVTIMEO, 1000)
            
            logger.info(f"图像接收器已连接到 {img_addr}")
            
        except Exception as e:
            logger.error(f"初始化图像接收器 ZMQ 套接字失败：{str(e)}")
            raise
    
    def add_callback(self, callback: Callable[[np.ndarray], None]):
        """添加图像回调函数"""
        self.image_callbacks.append(callback)
        logger.info(f"已添加图像回调函数，当前回调数：{len(self.image_callbacks)}")
    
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
                # 尝试接收图像数据
                message_data = self.img_socket.recv(flags=zmq.NOBLOCK)
                
                # 尝试解码图像
                image = None
                try:
                    # 首先尝试作为 JSON 消息处理
                    message = json.loads(message_data.decode('utf-8'))
                    
                    # 根据实际消息格式查找图像数据
                    if 'content' in message and 'data' in message['content']:
                        image_data = message['content']['data']
                        if isinstance(image_data, str):
                            # 解码 base64 图像
                            image_bytes = base64.b64decode(image_data)
                            nparr = np.frombuffer(image_bytes, np.uint8)
                            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                        else:
                            logger.warning("消息中的图像数据不是字符串格式")
                    elif 'image' in message:
                        if isinstance(message['image'], str):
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
                    # 如果不是 JSON 格式，直接尝试解码为图像
                    nparr = np.frombuffer(message_data, np.uint8)
                    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                except Exception as e:
                    logger.error(f"解码图像数据时出错：{str(e)}")
                
                if image is not None and image.size > 0:
                    # 更新统计信息
                    self.image_count += 1
                    self.last_image_time = datetime.now()
                    
                    # 执行所有图像回调函数
                    for callback in self.image_callbacks:
                        try:
                            callback(image)
                        except Exception as e:
                            logger.error(f"执行图像回调函数时出错：{str(e)}")
                else:
                    logger.warning("无法解码接收到的图像数据")
                        
            except zmq.Again:
                # 没有消息可接收，继续循环
                continue
            except Exception as e:
                if self.running:
                    logger.error(f"接收图像数据时出错：{str(e)}")
                time.sleep(0.1)
    
    def get_status(self) -> dict:
        """获取接收器状态"""
        return {
            "running": self.running,
            "image_count": self.image_count,
            "last_image_time": self.last_image_time.strftime("%Y-%m-%d %H:%M:%S") if self.last_image_time else None,
            "callbacks_count": len(self.image_callbacks)
        }
