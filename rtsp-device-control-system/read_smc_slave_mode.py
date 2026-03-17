#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SMC60 操纵杆数据读取程序 - 主站模式
根据 PDF 文档实现

关键特性:
- 操纵杆作为从站，定时主动发送数据（约 20Hz/帧）
- 从站不做应答，持续广播数据
- 波特率：9600
- 数据格式：Modbus RTU
- 帧间隔：17-25ms

3 轴数据帧格式 (17 字节):
[设备地址] [功能码] [寄存器地址高] [寄存器地址低] [寄存器数量高] [寄存器数量低] 
[数据长度] [按钮高位] [按钮低位] [X 高] [X 低] [Y 高] [Y 低] [Z 高] [Z 低] [CRC 高] [CRC 低]

示例帧:
01 10 40 01 00 04 08 00 00 08 00 08 00 08 00 B1 91
"""

import serial
import time
from datetime import datetime
from typing import Dict, Any, Optional
import struct
import logging


class SMC60ProtocolParser:
    """
    SMC60 操纵杆协议解析器
    
    根据 PDF 文档定义的数据格式解析
    """
    
    # 帧结构定义
    FRAME_LENGTH_3AXIS = 17   # 3 轴数据帧长度
    FRAME_LENGTH_4AXIS = 19   # 4 轴数据帧长度
    
    # 数据范围定义 (根据 PDF)
    AXIS_MIN = 0x0060         # 最小值
    AXIS_CENTER = 0x0800      # 中心位置 (停止位)
    AXIS_MAX = 0x0FA0         # 最大值
    
    def __init__(self):
        """初始化解析器"""
        self.frame_count = 0
        self.error_count = 0
        
    def _calculate_crc16(self, data: bytes) -> int:
        """计算 CRC16 校验码 (Modbus RTU)"""
        crc = 0xFFFF
        for byte in data:
            crc ^= byte
            for _ in range(8):
                if crc & 0x0001:
                    crc >>= 1
                    crc ^= 0xA001
                else:
                    crc >>= 1
        return crc
    
    def parse_frame(self, frame_data: bytes) -> Optional[Dict[str, Any]]:
        """
        解析 SMC60 数据帧
        
        Args:
            frame_data: 原始帧数据
            
        Returns:
            dict: 解析后的数据，失败返回 None
        """
        if len(frame_data) < self.FRAME_LENGTH_3AXIS:
            return None
        
        try:
            # 解析帧头
            device_addr = frame_data[0]      # 设备地址 (站号)
            func_code = frame_data[1]        # 功能码 (0x10=写多个寄存器)
            reg_addr_high = frame_data[2]    # 寄存器地址高
            reg_addr_low = frame_data[3]     # 寄存器地址低
            reg_count_high = frame_data[4]   # 寄存器数量高
            reg_count_low = frame_data[5]    # 寄存器数量低
            data_length = frame_data[6]      # 数据长度
            
            # 验证基本参数
            if func_code != 0x10:
                print(f"[DEBUG] 非写功能码：0x{func_code:02X}")
                return None
            
            if device_addr != 0x01:
                print(f"[DEBUG] 非预期设备地址：0x{device_addr:02X}")
                return None
            
            # 解析按钮状态
            btn_high = frame_data[7]   # 按钮高位 (Bit15-Bit8)
            btn_low = frame_data[8]    # 按钮低位 (Bit7-Bit0)
            button_word = (btn_high << 8) | btn_low
            
            # 解析轴数据 (根据 PDF 文档)
            # X 轴
            x_high = frame_data[9]
            x_low = frame_data[10]
            x_raw = (x_high << 8) | x_low
            
            # Y 轴
            y_high = frame_data[11]
            y_low = frame_data[12]
            y_raw = (y_high << 8) | y_low
            
            # Z 轴
            z_high = frame_data[13]
            z_low = frame_data[14]
            z_raw = (z_high << 8) | z_low
            
            # R 轴 (如果是 4 轴版本)
            r_raw = None
            if len(frame_data) >= self.FRAME_LENGTH_4AXIS:
                r_high = frame_data[15]
                r_low = frame_data[16]
                r_raw = (r_high << 8) | r_low
                crc_received = (frame_data[18] << 8) | frame_data[17]
            else:
                # CRC 校验
                crc_received = (frame_data[16] << 8) | frame_data[15]
            
            # 计算 CRC
            crc_calculated = self._calculate_crc16(frame_data[:-2])
            
            # 验证 CRC
            crc_valid = (crc_received == crc_calculated)
            if not crc_valid:
                print(f"[DEBUG] CRC 校验失败 - 接收：0x{crc_received:04X}, 计算：0x{crc_calculated:04X}")
            
            # 解析轴位置
            x_data = self._parse_axis_value(x_raw, "X")
            y_data = self._parse_axis_value(y_raw, "Y")
            z_data = self._parse_axis_value(z_raw, "Z")
            r_data = self._parse_axis_value(r_raw, "R") if r_raw is not None else None
            
            # 解析按钮
            buttons = self._parse_buttons(button_word)
            
            # 组合所有数据
            result = {
                'timestamp': datetime.now().isoformat(),
                'device_addr': device_addr,
                'func_code': func_code,
                'button_word': button_word,
                'axes': {
                    'X': x_data,
                    'Y': y_data,
                    'Z': z_data,
                    'R': r_data
                },
                'buttons': buttons,
                'raw_values': {
                    'X': x_raw,
                    'Y': y_raw,
                    'Z': z_raw,
                    'R': r_raw
                },
                'crc_valid': crc_valid,
                'frame_length': len(frame_data),
                'success': True
            }
            
            self.frame_count += 1
            return result
            
        except Exception as e:
            print(f"[ERROR] 解析帧失败：{e}")
            self.error_count += 1
            return None
    
    def _parse_axis_value(self, raw_value: int, axis_name: str) -> Dict[str, Any]:
        """
        解析轴原始值为实际位置
        
        Args:
            raw_value: 原始值 (0x0060 - 0x0FA0)
            axis_name: 轴名称
            
        Returns:
            dict: 解析后的数据
        """
        # 根据 PDF 文档的范围映射
        center = self.AXIS_CENTER  # 0x0800 = 2048
        min_val = self.AXIS_MIN   # 0x0060 = 96
        max_val = self.AXIS_MAX   # 0x0FA0 = 4000
        
        # 计算相对于中心的偏移
        if raw_value < center:
            # 负方向（左/下/逆时针）
            offset = raw_value - center
            normalized = offset / (center - min_val)
        elif raw_value > center:
            # 正方向（右/上/顺时针）
            offset = raw_value - center
            normalized = offset / (max_val - center)
        else:
            # 中心位置
            normalized = 0.0
        
        # 限制在 -1.0 ~ 1.0 范围
        normalized = max(-1.0, min(1.0, normalized))
        
        # 计算百分比
        percentage = normalized * 100
        
        # 判断状态
        if abs(raw_value - center) <= 10:  # 死区阈值
            status = "停止"
        elif raw_value < center:
            status = "负向"
        else:
            status = "正向"
        
        return {
            'axis': axis_name,
            'raw': raw_value,
            'hex': f"0x{raw_value:04X}",
            'normalized': round(normalized, 4),
            'percentage': f"{percentage:+.1f}%",
            'status': status,
            'timestamp': datetime.now().isoformat()
        }
    
    def _parse_buttons(self, button_word: int) -> Dict[str, Any]:
        """
        解析按钮状态
        
        Args:
            button_word: 16 位按钮状态字
            
        Returns:
            dict: 每个按钮的状态
        """
        buttons = {}
        pressed_list = []
        
        for i in range(16):
            bit_mask = 1 << i
            is_pressed = bool(button_word & bit_mask)
            btn_name = f'BTN_{i+1}'
            
            buttons[btn_name] = {
                'pressed': is_pressed,
                'bit': i,
                'value': 1 if is_pressed else 0,
                'state': 'ON' if is_pressed else 'OFF'
            }
            
            if is_pressed:
                pressed_list.append(btn_name)
        
        return {
            'timestamp': datetime.now().isoformat(),
            'raw_value': button_word,
            'binary': format(button_word, '016b'),
            'buttons': buttons,
            'total_pressed': len(pressed_list),
            'pressed_list': pressed_list if pressed_list else ['无']
        }
    
    def display_data(self, data: Dict[str, Any]):
        """格式化显示数据"""
        print("\n" + "="*70)
        print(f"SMC60 操纵杆数据 - {data['timestamp']}")
        print("="*70)
        
        # 显示帧信息
        print(f"\n【帧信息】")
        print(f"  设备地址：0x{data['device_addr']:02X}")
        print(f"  功能码：0x{data['func_code']:02X} (写多个寄存器)")
        print(f"  帧长度：{data['frame_length']} 字节")
        print(f"  CRC 校验：{'✓ 通过' if data['crc_valid'] else '✗ 失败'}")
        
        # 显示轴数据
        print(f"\n【轴位置】")
        for axis_name in ['X', 'Y', 'Z', 'R']:
            if axis_name in data['axes'] and data['axes'][axis_name]:
                axis_info = data['axes'][axis_name]
                raw_val = axis_info['raw']
                
                # 可视化条
                bar_length = int((axis_info['normalized'] + 1) * 20)
                bar = '█' * max(0, bar_length) + '░' * max(0, 40 - bar_length)
                
                direction = '←' if axis_info['normalized'] < 0 else ('→' if axis_info['normalized'] > 0 else '|')
                
                print(f"  {axis_name}: [{bar}] {axis_info['percentage']:>7} {direction} ({axis_info['status']})")
                print(f"      原始值：{raw_val:5d} ({axis_info['hex']})")
        
        # 显示按钮状态
        print(f"\n【按钮状态】")
        btn_info = data['buttons']
        print(f"  按下按钮：{', '.join(btn_info['pressed_list'])}")
        print(f"  总计：{btn_info['total_pressed']} 个按钮")
        
        # 显示原始值
        print(f"\n【原始寄存器值】")
        raw = data['raw_values']
        print(f"  X: 0x{raw['X']:04X}  Y: 0x{raw['Y']:04X}  Z: 0x{raw['Z']:04X}", end='')
        if raw.get('R') is not None:
            print(f"  R: 0x{raw['R']:04X}")
        else:
            print()
        
        print("="*70)


class SMC60Reader:
    """
    SMC60 操纵杆串口读取器 - 被动接收模式
    
    操纵杆作为从站定时发送数据，我们只需要监听即可
    """
    
    def __init__(self, port: str = 'COM4', baudrate: int = 115200):
        """
        初始化读取器
        
        Args:
            port: 串口号
            baudrate: 波特率 (默认 115200)
        """
        self.port = port
        self.baudrate = baudrate
        self.parser = SMC60ProtocolParser()
        self.serial_conn: Optional[serial.Serial] = None
        self.is_running = False
        
        # 配置日志
        log_file = f'smc60_log_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
        self.log_file = log_file
        self._setup_logging(log_file)
    
    def _setup_logging(self, log_file: str):
        """配置日志系统"""
        # 创建 logger
        self.logger = logging.getLogger('SMC60')
        self.logger.setLevel(logging.DEBUG)
        
        # 清除已有的 handler
        self.logger.handlers = []
        
        # 创建文件 handler
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # 创建 formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        
        # 添加 handler
        self.logger.addHandler(file_handler)
        
        print(f"[INFO] 日志文件：{log_file}")
        
    def open_serial(self) -> bool:
        """打开串口连接"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=8,
                stopbits=1,
                parity='N',
                timeout=0.5
            )
            print(f"[INFO] 串口 {self.port} @ {self.baudrate} 已打开")
            return True
        except serial.SerialException as e:
            print(f"[ERROR] 打开串口失败：{e}")
            return False
    
    def close_serial(self):
        """关闭串口连接"""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            self.is_running = False
            print(f"[INFO] 串口 {self.port} 已关闭")
    
    def continuous_read(self, interval: float = 0.02):
        """
        连续读取数据 - 被动接收操纵杆发送的数据
        
        Args:
            interval: 检查间隔 (秒)，默认 0.02 秒 (20ms)
        """
        if not self.open_serial():
            return
        
        self.is_running = True
        read_count = 0
        error_count = 0
        buffer = b''
        raw_byte_count = 0
        
        print(f"\n开始接收 SMC60 操纵杆数据... (检查间隔{interval*1000:.0f}ms，按 Ctrl+C 停止)")
        print("提示：SMC60 工作在从站模式，定时主动发送数据，无需查询\n")
        
        # 记录开始时间
        start_time = datetime.now()
        self.logger.info(f"=" * 70)
        self.logger.info(f"开始接收数据 - 端口:{self.port}, 波特率:{self.baudrate}")
        self.logger.info(f"=" * 70)
        
        try:
            while self.is_running:
                # 读取串口数据
                if self.serial_conn.in_waiting > 0:
                    data = self.serial_conn.read(self.serial_conn.in_waiting)
                    buffer += data
                    raw_byte_count += len(data)
                    
                    # 记录原始数据
                    self.logger.debug(f"[RAW] 收到 {len(data)} 字节：{data.hex().upper()}")
                    
                    # 尝试从缓冲区解析完整帧
                    while len(buffer) >= SMC60ProtocolParser.FRAME_LENGTH_3AXIS:
                        # 查找帧头 (设备地址 0x01 + 功能码 0x10)
                        frame_start = -1
                        for i in range(len(buffer) - 1):
                            if buffer[i] == 0x01 and buffer[i+1] == 0x10:
                                frame_start = i
                                break
                        
                        if frame_start == -1:
                            # 没有找到帧头，清空缓冲区
                            if len(buffer) > 10:  # 只在缓冲区较大时记录
                                self.logger.warning(f"[FRAME] 未找到帧头，清空缓冲区 ({len(buffer)} 字节)")
                            buffer = b''
                            break
                        
                        # 移除帧头之前的数据
                        buffer = buffer[frame_start:]
                        
                        # 检查是否有完整帧
                        if len(buffer) >= SMC60ProtocolParser.FRAME_LENGTH_3AXIS:
                            # 提取一帧数据
                            frame_data = buffer[:SMC60ProtocolParser.FRAME_LENGTH_3AXIS]
                            
                            # 记录帧数据
                            self.logger.info(f"[FRAME] 完整帧：{frame_data.hex().upper()} ({len(frame_data)} 字节)")
                            
                            # 解析帧
                            result = self.parser.parse_frame(frame_data)
                            
                            if result and result.get('success'):
                                read_count += 1
                                self.parser.display_data(result)
                                
                                # 记录解析结果
                                self.logger.info(f"[SUCCESS] 第 {read_count} 帧 - CRC:{'OK' if result['crc_valid'] else 'FAIL'}")
                                self.logger.info(f"  设备地址：0x{result['device_addr']:02X}")
                                self.logger.info(f"  功能码：0x{result['func_code']:02X}")
                                self.logger.info(f"  X 轴：{result['axes']['X']['raw']} ({result['axes']['X']['percentage']})")
                                self.logger.info(f"  Y 轴：{result['axes']['Y']['raw']} ({result['axes']['Y']['percentage']})")
                                self.logger.info(f"  Z 轴：{result['axes']['Z']['raw']} ({result['axes']['Z']['percentage']})")
                                self.logger.info(f"  按钮：{result['buttons']['pressed_list']}")
                                
                                # 移除已处理的帧
                                buffer = buffer[SMC60ProtocolParser.FRAME_LENGTH_3AXIS:]
                            else:
                                # 解析失败，丢弃一个字节，继续尝试
                                self.logger.warning(f"[ERROR] 解析失败，丢弃 1 字节")
                                buffer = buffer[1:]
                                error_count += 1
                        else:
                            break
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            elapsed = datetime.now() - start_time
            print(f"\n\n[INFO] 用户中断，停止接收")
            print(f"统计：成功 {read_count} 帧，失败 {error_count} 帧")
            print(f"总接收字节数：{raw_byte_count}")
            print(f"运行时间：{elapsed}")
            
            # 记录统计信息
            self.logger.info(f"=" * 70)
            self.logger.info(f"接收统计:")
            self.logger.info(f"  成功帧数：{read_count}")
            self.logger.info(f"  失败帧数：{error_count}")
            self.logger.info(f"  总字节数：{raw_byte_count}")
            self.logger.info(f"  运行时间：{elapsed}")
            self.logger.info(f"=" * 70)
        finally:
            self.close_serial()


def main():
    """主函数"""
    print("="*70)
    print("SMC60 操纵杆数据读取程序 - 主站模式")
    print("根据 PDF 文档实现")
    print("="*70)
    
    print("\n配置参数:")
    print("  串口：COM4")
    print("  波特率：9600")
    print("  数据位：8")
    print("  停止位：1")
    print("  校验位：无")
    print("  工作模式：从站定时发送 (约 20Hz)")
    print("  数据格式：Modbus RTU 写多个寄存器 (功能码 0x10)")
    print("="*70)
    
    print("\n数据帧格式 (3 轴，17 字节):")
    print("  [设备地址] [功能码] [寄存器地址] [数据长度] [按钮] [X 轴] [Y 轴] [Z 轴] [CRC]")
    print("  示例：01 10 40 01 00 04 08 00 00 08 00 08 00 08 00 B1 91")
    print("="*70)
    
    # 创建读取器实例
    reader = SMC60Reader(port='COM4', baudrate=115200)
    
    # 开始连续读取
    input("\n按 Enter 键开始接收数据...")
    reader.continuous_read(interval=0.02)


if __name__ == '__main__':
    main()
