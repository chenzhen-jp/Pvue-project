# coding=utf-8
"""SMC60 手柄设备控制器 - 将手柄输入转换为设备控制指令"""

import asyncio
import logging
from typing import Dict, Any, Optional
import time
import aiohttp
from core.smc60_reader import get_smc60_data

logger = logging.getLogger(__name__)


class JoystickDeviceController:
    """
    手柄设备控制器
    
    功能:
    1. 读取手柄数据
    2. 转换为设备控制参数 (左右轮速度)
    3. 调用设备控制 API 控制设备移动
    4. 处理按钮事件 (急停、释放等)
    """
    
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        """
        初始化手柄控制器
        
        Args:
            api_base_url: 后端 API 基础 URL
        """
        self.api_base_url = api_base_url
        self.control_active = False
        self.device_name: Optional[str] = None
        
        # 控制参数配置
        self.max_speed = 3450          # 最大速度
        self.dead_zone = 0.1           # 摇杆死区阈值
        self.command_interval = 0.05   # 命令发送间隔 (秒), 20Hz
        self.last_command_time = 0
        
        # 状态标志
        self.emergency_active = False
        self.control_acquired = False
        
        logger.info(f"手柄控制器已初始化，API 地址：{api_base_url}")
    
    async def enable_and_control(self, device_name: str, joystick_port: str = "COM4", 
                                  joystick_baud: int = 115200) -> bool:
        """
        启用手柄并开始控制设备
        
        Args:
            device_name: 设备名称
            joystick_port: 手柄串口号
            joystick_baud: 手柄波特率
            
        Returns:
            bool: 是否成功启用
        """
        self.device_name = device_name
        
        try:
            # 1. 启用手柄
            logger.info(f"[步骤 1] 启用手柄...")
            if not await self._enable_joystick(joystick_port, joystick_baud):
                logger.error("启用手柄失败")
                return False
            
            # 2. 连接设备
            logger.info(f"[步骤 2] 连接设备 {device_name}...")
            if not await self._connect_device(device_name):
                logger.error("连接设备失败")
                return False
            
            # 3. 获取控制权
            logger.info(f"[步骤 3] 获取控制权...")
            if not await self._acquire_control(device_name):
                logger.error("获取控制权失败")
                return False
            
            # 4. 启动控制循环
            logger.info(f"[步骤 4] 启动控制循环...")
            self.control_active = True
            
            logger.info(f"✓ 手柄控制已启动，设备：{device_name}")
            return True
            
        except Exception as e:
            logger.error(f"启用控制失败：{e}")
            return False
    
    async def disable_and_stop(self):
        """禁用手柄并停止控制"""
        logger.info("正在停止手柄控制...")
        
        # 1. 停止控制循环
        self.control_active = False
        
        # 2. 停止设备移动
        if self.device_name:
            await self._stop_vehicle()
            
            # 3. 释放控制权
            await self._release_control()
        
        # 4. 禁用手柄
        await self._disable_joystick()
        
        logger.info("✓ 手柄控制已停止")
    
    async def control_loop(self):
        """主控制循环 - 持续读取手柄并控制设备"""
        logger.info("控制循环已启动")
        
        while self.control_active:
            try:
                # 1. 获取手柄数据
                joystick_data = get_smc60_data()
                
                if not joystick_data:
                    logger.debug("等待手柄数据...")
                    await asyncio.sleep(0.1)
                    continue
                
                # 2. 检查紧急状态
                if self.emergency_active:
                    logger.warning("紧急停止激活，暂停控制")
                    await asyncio.sleep(0.1)
                    continue
                
                # 3. 解析摇杆数据
                x_axis = joystick_data['axes']['X']['normalized']
                y_axis = joystick_data['axes']['Y']['normalized']
                
                # 应用死区
                if abs(x_axis) < self.dead_zone:
                    x_axis = 0.0
                if abs(y_axis) < self.dead_zone:
                    y_axis = 0.0
                
                # 4. 生成控制指令
                current_time = time.time()
                if current_time - self.last_command_time >= self.command_interval:
                    await self._send_movement_command(x_axis, y_axis)
                    self.last_command_time = current_time
                
                # 5. 处理按钮事件
                await self._handle_buttons(joystick_data['buttons'])
                
                await asyncio.sleep(0.05)  # 20Hz 更新率
                
            except Exception as e:
                logger.error(f"控制循环错误：{e}")
                await asyncio.sleep(0.5)
    
    async def _send_movement_command(self, x: float, y: float):
        """
        发送移动指令到设备
        
        Args:
            x: X 轴归一化值 (-1.0 ~ 1.0)
            y: Y 轴归一化值 (-1.0 ~ 1.0)
        """
        # 如果摇杆回中，停止移动
        # 使用更严格的阈值来检测归零 (死区内的微小波动也视为归零)
        JOYSTICK_ZERO_THRESHOLD = 0.01  # 归零检测阈值
        if abs(x) < JOYSTICK_ZERO_THRESHOLD and abs(y) < JOYSTICK_ZERO_THRESHOLD:
            logger.info(f"🛑 手柄归零检测：x={x:.4f}, y={y:.4f} - 下发停止指令")
            await self._stop_vehicle()
            return
        
        # 计算左右轮速度 (差速转向)
        left_speed = int((y + x) * self.max_speed)
        right_speed = int((y - x) * self.max_speed)
        
        # 限制速度范围
        left_speed = max(-self.max_speed, min(self.max_speed, left_speed))
        right_speed = max(-self.max_speed, min(self.max_speed, right_speed))
        
        # 调用移动 API
        await self._move_vehicle(left_speed, right_speed)
        
        # 显示当前状态
        direction = ""
        if y > 0.01:
            direction += "前进"
        elif y < -0.01:
            direction += "后退"
        if x > 0.01:
            direction += "右转"
        elif x < -0.01:
            direction += "左转"
        
        if direction:
            logger.info(f"🎮 控制中：{direction:<8} | 左：{left_speed:>5} 右：{right_speed:>5}")
    
    async def _move_vehicle(self, left_speed: int, right_speed: int):
        """调用移动 API"""
        url = f"{self.api_base_url}/control/move"
        
        payload = {
            "deviceName": self.device_name,
            "direction": "forward",  # 方向由左右速度决定
            "speed": self.max_speed,
            "left_speed": left_speed,
            "right_speed": right_speed
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    
                    if response.status == 200:
                        logger.debug(f"移动指令成功：{result}")
                    else:
                        logger.error(f"移动指令失败：{result}")
                        
        except Exception as e:
            logger.error(f"调用移动 API 失败：{e}")
    
    async def _stop_vehicle(self):
        """调用停止 API"""
        url = f"{self.api_base_url}/control/stop"
        
        payload = {
            "deviceName": self.device_name
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    logger.debug(f"停止指令：{result}")
                    
        except Exception as e:
            logger.error(f"调用停止 API 失败：{e}")
    
    async def _handle_buttons(self, buttons_data: Dict[str, Any]):
        """
        处理按钮操作
        
        BTN_1: 急停
        BTN_2: 释放急停
        BTN_3: 获取控制权
        BTN_4: 释放控制权
        """
        buttons = buttons_data.get('buttons', {})
        
        # BTN_1: 急停
        if buttons.get('BTN_1', {}).get('pressed'):
            logger.warning("⚠️ BTN_1 按下 - 触发急停!")
            await self._emergency_stop()
            await asyncio.sleep(0.5)  # 防抖
        
        # BTN_2: 释放急停
        if buttons.get('BTN_2', {}).get('pressed'):
            logger.info("✅ BTN_2 按下 - 释放急停!")
            await self._emergency_release()
            await asyncio.sleep(0.5)
        
        # BTN_3: 获取控制权
        if buttons.get('BTN_3', {}).get('pressed'):
            logger.info("🔓 BTN_3 按下 - 获取控制权!")
            await self._acquire_control(self.device_name)
            await asyncio.sleep(0.5)
        
        # BTN_4: 释放控制权
        if buttons.get('BTN_4', {}).get('pressed'):
            logger.info("🔒 BTN_4 按下 - 释放控制权!")
            await self._release_control()
            await asyncio.sleep(0.5)
    
    async def _emergency_stop(self):
        """调用急停 API"""
        url = f"{self.api_base_url}/control/emergency"
        
        payload = {
            "deviceName": self.device_name,
            "action": "stop"
        }
        
        self.emergency_active = True
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    logger.info(f"急停指令：{result}")
                    
        except Exception as e:
            logger.error(f"调用急停 API 失败：{e}")
    
    async def _emergency_release(self):
        """调用急停释放 API"""
        url = f"{self.api_base_url}/control/emergency"
        
        payload = {
            "deviceName": self.device_name,
            "action": "release"
        }
        
        self.emergency_active = False
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    logger.info(f"急停释放指令：{result}")
                    
        except Exception as e:
            logger.error(f"调用急停释放 API 失败：{e}")
    
    async def _acquire_control(self, device_name: str) -> bool:
        """调用获取控制权 API"""
        url = f"{self.api_base_url}/control/acquire"
        
        payload = {
            "deviceName": device_name
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    
                    if result.get('status') == 'success':
                        self.control_acquired = True
                        logger.info(f"✓ 控制权已获取：{device_name}")
                        return True
                    else:
                        logger.error(f"获取控制权失败：{result.get('message')}")
                        return False
                        
        except Exception as e:
            logger.error(f"调用获取控制权 API 失败：{e}")
            return False
    
    async def _release_control(self) -> bool:
        """调用释放控制权 API"""
        url = f"{self.api_base_url}/control/release"
        
        payload = {
            "deviceName": self.device_name
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    
                    if result.get('status') == 'success':
                        self.control_acquired = False
                        logger.info(f"✓ 控制权已释放：{self.device_name}")
                        return True
                    else:
                        logger.error(f"释放控制权失败：{result.get('message')}")
                        return False
                        
        except Exception as e:
            logger.error(f"调用释放控制权 API 失败：{e}")
            return False
    
    async def _enable_joystick(self, port: str, baudrate: int) -> bool:
        """调用启用手柄 API"""
        url = f"{self.api_base_url}/control/joystick/enable"
        
        payload = {
            "port": port,
            "baudrate": baudrate
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    
                    if result.get('status') == 'success':
                        logger.info(f"✓ 手柄已启用：{port}@{baudrate}")
                        return True
                    else:
                        logger.error(f"启用手柄失败：{result.get('message')}")
                        return False
                        
        except Exception as e:
            logger.error(f"调用启用手柄 API 失败：{e}")
            return False
    
    async def _disable_joystick(self) -> bool:
        """调用禁用手柄 API"""
        url = f"{self.api_base_url}/control/joystick/disable"
        
        payload = {
            "deviceName": "any"  # 占位符
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    
                    if result.get('status') == 'success':
                        logger.info(f"✓ 手柄已禁用")
                        return True
                    else:
                        logger.error(f"禁用手柄失败：{result.get('message')}")
                        return False
                        
        except Exception as e:
            logger.error(f"调用禁用手柄 API 失败：{e}")
            return False
    
    async def _connect_device(self, device_name: str) -> bool:
        """调用连接设备 API"""
        url = f"{self.api_base_url}/device/connect"
        
        payload = {
            "deviceName": device_name
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    
                    if result.get('status') == 'success':
                        logger.info(f"✓ 设备已连接：{device_name}")
                        return True
                    else:
                        logger.error(f"连接设备失败：{result.get('message')}")
                        return False
                        
        except Exception as e:
            logger.error(f"调用连接设备 API 失败：{e}")
            return False


# 全局控制器实例
_joystick_controller: Optional[JoystickDeviceController] = None


def get_controller(api_base_url: str = "http://localhost:8000") -> JoystickDeviceController:
    """获取或创建全局控制器实例"""
    global _joystick_controller
    if _joystick_controller is None:
        _joystick_controller = JoystickDeviceController(api_base_url)
    return _joystick_controller


async def start_joystick_control(device_name: str, joystick_port: str = "COM4", 
                                  joystick_baud: int = 115200,
                                  api_base_url: str = "http://localhost:8000"):
    """
    便捷函数：启动手柄控制
    
    Usage:
        await start_joystick_control("device1", "COM4", 115200)
    """
    controller = get_controller(api_base_url)
    
    success = await controller.enable_and_control(device_name, joystick_port, joystick_baud)
    if not success:
        logger.error("启动手柄控制失败")
        return
    
    try:
        await controller.control_loop()
    except KeyboardInterrupt:
        logger.info("用户中断")
    finally:
        await controller.disable_and_stop()
