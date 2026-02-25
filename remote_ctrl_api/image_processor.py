"""
图像处理器模块
负责图像的解码、处理和编码操作
"""

import cv2
import numpy as np
import json
import base64
import time
from typing import Optional


class ImageProcessor:
    """
    图像处理器类
    负责图像的解码、处理和编码操作
    """
    
    def __init__(self):
        # 导入配置
        try:
            from .app_config import config
        except (ImportError, ValueError):
            from app_config import config
        self.forward_quality = config.image.FORWARD_QUALITY
        self.supported_formats = config.image.SUPPORTED_FORMATS
        self.max_width = config.image.MAX_WIDTH
        self.max_height = config.image.MAX_HEIGHT
        self.enable_debug_logging = config.logging.ENABLE_DEBUG_LOGGING

    def decode_base64_image(self, base64_str: str) -> Optional[np.ndarray]:
        """
        解码Base64图像数据
        Args:
            base64_str: Base64编码的图像数据
        Returns:
            解码后的OpenCV图像，失败时返回None
        """
        try:
            # 解码Base64数据
            image_data = base64.b64decode(base64_str)
            
            # 使用OpenCV解码图像
            nparr = np.frombuffer(image_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if self.enable_debug_logging:
                print(f"Successfully decoded image with shape: {img.shape if img is not None else None}")
            
            return img
        except Exception as e:
            if self.enable_debug_logging:
                print(f"Error decoding base64 image: {e}")
            return None

    def compress_image_for_forward(self, img: np.ndarray, quality: int = None) -> str:
        """
        压缩图像用于转发
        Args:
            img: 输入图像
            quality: 压缩质量
        Returns:
            Base64编码的压缩图像数据
        """
        if quality is None:
            quality = self.forward_quality
            
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        result, encimg = cv2.imencode('.jpg', img, encode_param)
        
        if not result:
            raise ValueError("Failed to compress image for forwarding")
        
        return base64.b64encode(encimg.tobytes()).decode('utf-8')

    def resize_image_if_needed(self, img: np.ndarray) -> np.ndarray:
        """
        如果图像过大则调整大小
        Args:
            img: 输入图像
        Returns:
            调整后的图像
        """
        height, width = img.shape[:2]
        
        if width > self.max_width or height > self.max_height:
            scale = min(self.max_width / width, self.max_height / height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            
            resized_img = cv2.resize(img, (new_width, new_height))
            
            if self.enable_debug_logging:
                print(f"Resized image from {width}x{height} to {new_width}x{new_height}")
            
            return resized_img
        
        return img

    def process_image_message(self, message: str, source_backend_index: int = 0) -> Optional[str]:
        """
        处理图像消息
        Args:
            message: 接收到的消息
            source_backend_index: 来源后端索引
        Returns:
            处理后的消息字符串
        """
        try:
            # 解析JSON消息
            data = json.loads(message)
            
            # 检查是否是图像消息
            if "content" in data and "data" in data["content"]:
                if self.enable_debug_logging:
                    print(f"Processing image message - data length: {len(data['content']['data'])}")
                
                # 提取压缩图像数据
                compressed_data = data["content"]["data"]
                
                # 解码图像
                img = self.decode_base64_image(compressed_data)
                
                if img is not None:
                    # 调整图像大小（如果需要）
                    img = self.resize_image_if_needed(img)
                    
                    # 重新压缩图像用于转发
                    forwarded_data = self.compress_image_for_forward(img, self.forward_quality)
                    
                    # 更新消息内容，添加来源信息
                    processed_message = {
                        "msg_id": data.get("msg_id", "REMOTE_CTRL_API_PROCESSED"),
                        "timestamp": time.time(),
                        "source_backend": source_backend_index,  # 添加后端来源索引
                        "processing_info": {
                            "stage": "image_processed",
                            "original_compression": data.get("compression", {}),
                            "forward_compression_quality": self.forward_quality
                        },
                        "content": {
                            "width": img.shape[1],
                            "height": img.shape[0],
                            "data": forwarded_data,
                            "format": "jpeg_base64_processed"
                        }
                    }
                    
                    if self.enable_debug_logging:
                        print(f"Processed image: {img.shape[1]}x{img.shape[0]}, data length: {len(forwarded_data)}")
                    
                    return json.dumps(processed_message)
                else:
                    if self.enable_debug_logging:
                        print("Failed to decode image")
                    return None
            else:
                if self.enable_debug_logging:
                    print(f"Forwarding non-image message with type: {data.get('type', 'unknown')}")
                # 如果不是图像消息，直接返回原消息
                return message
                
        except json.JSONDecodeError:
            if self.enable_debug_logging:
                print("Error: Invalid JSON message")
            return None
        except Exception as e:
            if self.enable_debug_logging:
                print(f"Error processing image message: {e}")
            return None