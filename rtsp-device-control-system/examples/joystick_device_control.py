#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
手柄控制设备示例
演示如何使用 SMC60 手柄数据来控制设备
"""

import sys
import os
import time
import asyncio

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.device_manager import device_manager
from core.smc60_reader import get_smc60_data, initialize_smc60, start_smc60_reading, cleanup_smc60
from core.zmq_communicator import zmq_communicator


class JoystickDeviceController:
    """手柄设备控制器 - 将手柄输入转换为设备控制指令"""
    
    def __init__(self, device_name: str):
        self.device_name = device_name
        self.control_active = False
        self.last_command_time = 0
        self.command_interval = 0.1  # 命令发送间隔 (秒)
        
        # 死区设置
        self.dead_zone = 0.1  # 摇杆死区
        
        # 最大速度
        self.max_speed = 3450
    
    async def handle_joystick_input(self):
        """处理手柄输入"""
        while self.control_active:
            try:
                # 获取最新手柄数据
                data = get_smc60_data()
                
                if not data:
                    print("等待手柄数据...")
                    await asyncio.sleep(0.1)
                    continue
                
                # 检查是否已获取控制权
                if not device_manager.is_control_acquired(self.device_name):
                    print(f"未获取控制权，正在获取：{self.device_name}")
                    result = await device_manager.acquire_control(self.device_name)
                    if result.get('status') != 'success':
                        print(f"获取控制权失败：{result.get('message')}")
                        await asyncio.sleep(1)
                        continue
                
                # 解析摇杆数据
                x_axis = data['axes']['X']['normalized']
                y_axis = data['axes']['Y']['normalized']
                
                # 应用死区
                if abs(x_axis) < self.dead_zone:
                    x_axis = 0.0
                if abs(y_axis) < self.dead_zone:
                    y_axis = 0.0
                
                # 根据摇杆位置生成控制指令
                current_time = time.time()
                if current_time - self.last_command_time >= self.command_interval:
                    await self.send_movement_command(x_axis, y_axis)
                    self.last_command_time = current_time
                
                # 检查按钮状态
                await self.handle_buttons(data['buttons'])
                
                await asyncio.sleep(0.05)  # 20Hz 更新率
                
            except Exception as e:
                print(f"手柄控制错误：{e}")
                await asyncio.sleep(0.5)
    
    async def send_movement_command(self, x: float, y: float):
        """发送移动指令"""
        if abs(x) < 0.01 and abs(y) < 0.01:
            # 摇杆回中，停止移动
            print("\r🛑 停止移动          ", end='', flush=True)
            zmq_communicator.send_command(self.device_name, "VEHICLE_STOP", {})
            return
        
        # 计算左右轮速度
        left_speed = int((y + x) * self.max_speed)
        right_speed = int((y - x) * self.max_speed)
        
        # 限制速度范围
        left_speed = max(-self.max_speed, min(self.max_speed, left_speed))
        right_speed = max(-self.max_speed, min(self.max_speed, right_speed))
        
        # 发送移动指令
        params = {
            "left_speed": left_speed,
            "right_speed": right_speed
        }
        
        zmq_communicator.send_command(self.device_name, "VEHICLE_MOVE_CHK", params)
        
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
        
        print(f"\r🎮 控制中：{direction:<8} | 左：{left_speed:>5} 右：{right_speed:>5}", end='', flush=True)
    
    async def handle_buttons(self, buttons_data):
        """处理按钮操作"""
        buttons = buttons_data['buttons']
        
        # BTN_1: 急停
        if buttons.get('BTN_1', {}).get('pressed'):
            print("\n⚠️ BTN_1 按下 - 触发急停!")
            zmq_communicator.send_command(self.device_name, "EMERGENCY_STOP", {})
            await asyncio.sleep(0.5)  # 防抖
        
        # BTN_2: 释放急停
        if buttons.get('BTN_2', {}).get('pressed'):
            print("\n✅ BTN_2 按下 - 释放急停!")
            zmq_communicator.send_command(self.device_name, "EMERGENCY_RELEASE", {})
            await asyncio.sleep(0.5)
        
        # BTN_3: 获取控制权
        if buttons.get('BTN_3', {}).get('pressed'):
            print("\n🔓 BTN_3 按下 - 获取控制权!")
            result = await device_manager.acquire_control(self.device_name)
            print(f"结果：{result.get('message')}")
            await asyncio.sleep(0.5)
        
        # BTN_4: 释放控制权
        if buttons.get('BTN_4', {}).get('pressed'):
            print("\n🔒 BTN_4 按下 - 释放控制权!")
            result = await device_manager.release_control(self.device_name)
            print(f"结果：{result.get('message')}")
            await asyncio.sleep(0.5)
    
    def stop(self):
        """停止控制"""
        self.control_active = False


async def main():
    """主函数"""
    print("="*70)
    print("SMC60 手柄设备控制示例")
    print("="*70)
    
    # 配置参数
    DEVICE_NAME = "device1"  # 设备名称
    JOYSTICK_PORT = "COM4"   # 手柄串口
    JOYSTICK_BAUD = 115200  # 手柄波特率
    
    print(f"\n配置:")
    print(f"  设备：{DEVICE_NAME}")
    print(f"  手柄端口：{JOYSTICK_PORT}@{JOYSTICK_BAUD}")
    print("="*70)
    
    try:
        # 1. 连接设备
        print(f"\n[步骤 1] 连接设备：{DEVICE_NAME}")
        connect_result = await device_manager.connect_device(DEVICE_NAME)
        if connect_result.get('status') != 'success':
            print(f"❌ 连接设备失败：{connect_result.get('message')}")
            return
        
        print(f"✓ 设备已连接")
        
        # 2. 启用手柄
        print(f"\n[步骤 2] 启用手柄")
        joystick_result = device_manager.enable_joystick(port=JOYSTICK_PORT, baudrate=JOYSTICK_BAUD)
        if joystick_result.get('status') != 'success':
            print(f"❌ 启用手柄失败：{joystick_result.get('message')}")
            return
        
        print(f"✓ 手柄已启用")
        
        # 等待手柄数据
        print(f"\n[步骤 3] 等待手柄数据...")
        for i in range(30):  # 等待最多 3 秒
            data = get_smc60_data()
            if data:
                print(f"✓ 收到手柄数据")
                break
            await asyncio.sleep(0.1)
        else:
            print(f"⚠️ 未收到手柄数据，请检查连接")
        
        # 4. 创建控制器并开始控制
        print(f"\n[步骤 4] 开始手柄控制")
        print(f"提示:")
        print(f"  - 推动摇杆控制设备移动")
        print(f"  - BTN_1: 急停")
        print(f"  - BTN_2: 释放急停")
        print(f"  - BTN_3: 获取控制权")
        print(f"  - BTN_4: 释放控制权")
        print(f"  - 按 Ctrl+C 停止\n")
        
        controller = JoystickDeviceController(DEVICE_NAME)
        controller.control_active = True
        
        # 启动控制循环
        await controller.handle_joystick_input()
        
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n错误：{e}")
    finally:
        # 清理
        print("\n\n[清理资源]")
        
        # 停止移动
        if DEVICE_NAME in device_manager.connected_devices:
            zmq_communicator.send_command(DEVICE_NAME, "VEHICLE_STOP", {})
            await device_manager.release_control(DEVICE_NAME)
        
        # 禁用手柄
        device_manager.disable_joystick()
        
        # 断开设备
        await device_manager.disconnect_device(DEVICE_NAME)
        
        print("✓ 资源已释放")


if __name__ == '__main__':
    asyncio.run(main())
