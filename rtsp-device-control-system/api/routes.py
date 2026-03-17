# coding=utf-8
"""API 路由聚合"""

from fastapi import APIRouter
from .device_routes import router as device_router, compatibility_router
from .control_routes import router as control_router
from .additional_routes import router as additional_router

# 创建主 API 路由器（带/api 前缀）
api_router = APIRouter(prefix="/api")

# 包含子路由（各路由文件的前缀不带/api）
api_router.include_router(device_router)
api_router.include_router(compatibility_router)  # 兼容性路由
api_router.include_router(control_router)
api_router.include_router(additional_router)  # 附加功能路由