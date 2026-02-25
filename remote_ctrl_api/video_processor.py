"""
视频处理器模块
负责视频流的处理和摄像头控制
"""

import json
from enum import Enum
from typing import Optional, Dict, Any


class VideoViewPlan(Enum):
    """视频视角枚举"""
    FRONT = "front"  # 前视角
    BACK = "back"    # 后视角
    LEFT = "left"    # 左视角
    RIGHT = "right"  # 右视角


class VideoProcessor:
    """
    视频处理器类
    负责视频流的处理和摄像头控制
    """
    
    def __init__(self):
        # 导入配置
        try:
            from .app_config import config
        except (ImportError, ValueError):
            from app_config import config
        self.enable_debug_logging = config.logging.ENABLE_DEBUG_LOGGING
        self.supported_plans = [plan.value for plan in VideoViewPlan]

    def validate_video_plan(self, plan: str) -> bool:
        """
        验证视频计划是否有效
        Args:
            plan: 视频计划名称
        Returns:
            是否有效
        """
        return plan.lower() in self.supported_plans

    def process_video_plan_change(self, device_name: str, plan: str) -> Optional[Dict[str, Any]]:
        """
        处理视频计划变更
        Args:
            device_name: 设备名称
            plan: 视频计划
        Returns:
            处理结果
        """
        if not self.validate_video_plan(plan):
            if self.enable_debug_logging:
                print(f"Invalid video plan: {plan}")
            return {
                "status": "error",
                "message": f"Unsupported video plan: {plan}. Supported plans: {self.supported_plans}"
            }

        try:
            # 构建视频计划变更消息
            plan_suffix = f"_{plan.lower()}"
            destination = f"{device_name}{plan_suffix}"
            
            # 返回处理结果
            result = {
                "status": "success",
                "device": device_name,
                "plan": plan.lower(),
                "destination": destination,
                "timestamp": json.dumps({"timestamp": __import__('time').time()})
            }
            
            if self.enable_debug_logging:
                print(f"Video plan change processed for {device_name}: {plan} -> {destination}")
            
            return result
            
        except Exception as e:
            if self.enable_debug_logging:
                print(f"Error processing video plan change: {e}")
            return {
                "status": "error",
                "message": str(e)
            }

    def get_supported_plans(self) -> list:
        """
        获取支持的视频计划列表
        Returns:
            支持的视频计划列表
        """
        return self.supported_plans