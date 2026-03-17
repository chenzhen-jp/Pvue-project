# coding=utf-8
"""SMC60 操纵杆手柄数据读取器 - 从站模式被动接收"""

import serial
import asyncio
import logging
from typing import Dict, Any, Optional, Callable
from datetime import datetime
import struct
import threading
import time

logger = logging.getLogger(__name__)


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
            
            # 验证基本参数
            if func_code != 0x10:
                logger.debug(f"非写功能码：0x{func_code:02X}")
                return None
            
            if device_addr != 0x01:
                logger.debug(f"非预期设备地址：0x{device_addr:02X}")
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
                logger.warning(f"CRC 校验失败 - 接收：0x{crc_received:04X}, 计算：0x{crc_calculated:04X}")
            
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
            logger.error(f"解析帧失败：{e}")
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
        self._read_thread: Optional[threading.Thread] = None
        self._latest_data: Optional[Dict[str, Any]] = None
        self._data_lock = threading.Lock()
        self._callbacks: list = []  # 数据更新回调函数列表
        
    def register_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """注册数据更新回调函数"""
        self._callbacks.append(callback)
        logger.info(f"注册了 SMC60 数据回调函数")
    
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
            logger.info(f"串口 {self.port} @ {self.baudrate} 已打开")
            return True
        except serial.SerialException as e:
            logger.error(f"打开串口失败：{e}")
            return False
    
    def close_serial(self):
        """关闭串口连接"""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            self.is_running = False
            logger.info(f"串口 {self.port} 已关闭")
    
    def _read_loop(self):
        """串口读取循环 (在独立线程中运行)"""
        buffer = b''
        raw_byte_count = 0
        
        logger.info(f"开始接收 SMC60 操纵杆数据... (检查间隔 20ms)")
        
        while self.is_running:
            try:
                # 读取串口数据
                if self.serial_conn.in_waiting > 0:
                    data = self.serial_conn.read(self.serial_conn.in_waiting)
                    buffer += data
                    raw_byte_count += len(data)
                    
                    logger.debug(f"[RAW] 收到 {len(data)} 字节：{data.hex().upper()}")
                    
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
                            if len(buffer) > 10:
                                logger.warning(f"[FRAME] 未找到帧头，清空缓冲区 ({len(buffer)} 字节)")
                            buffer = b''
                            break
                        
                        # 移除帧头之前的数据
                        buffer = buffer[frame_start:]
                        
                        # 检查是否有完整帧
                        if len(buffer) >= SMC60ProtocolParser.FRAME_LENGTH_3AXIS:
                            # 提取一帧数据
                            frame_data = buffer[:SMC60ProtocolParser.FRAME_LENGTH_3AXIS]
                            
                            logger.debug(f"[FRAME] 完整帧：{frame_data.hex().upper()} ({len(frame_data)} 字节)")
                            
                            # 解析帧
                            result = self.parser.parse_frame(frame_data)
                            
                            if result and result.get('success'):
                                # 更新最新数据
                                with self._data_lock:
                                    self._latest_data = result
                                
                                # 调用所有回调函数
                                for callback in self._callbacks:
                                    try:
                                        callback(result)
                                    except Exception as e:
                                        logger.error(f"回调函数执行失败：{e}")
                                
                                logger.debug(f"[SUCCESS] 第 {self.parser.frame_count} 帧 - CRC:{'OK' if result['crc_valid'] else 'FAIL'}")
                                logger.debug(f"  X 轴：{result['axes']['X']['raw']} ({result['axes']['X']['percentage']})")
                                logger.debug(f"  Y 轴：{result['axes']['Y']['raw']} ({result['axes']['Y']['percentage']})")
                                logger.debug(f"  Z 轴：{result['axes']['Z']['raw']} ({result['axes']['Z']['percentage']})")
                                logger.debug(f"  按钮：{result['buttons']['pressed_list']}")
                                
                                # 移除已处理的帧
                                buffer = buffer[SMC60ProtocolParser.FRAME_LENGTH_3AXIS:]
                            else:
                                # 解析失败，丢弃一个字节，继续尝试
                                logger.warning(f"[ERROR] 解析失败，丢弃 1 字节")
                                buffer = buffer[1:]
                        else:
                            break
                
                time.sleep(0.02)  # 20ms 检查间隔
                
            except Exception as e:
                logger.error(f"串口读取错误：{e}")
                time.sleep(0.1)
        
        logger.info(f"SMC60 读取线程已停止")
    
    def start_reading(self):
        """启动读取线程"""
        if not self.open_serial():
            return False
        
        self.is_running = True
        self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._read_thread.start()
        logger.info(f"SMC60 读取线程已启动")
        return True
    
    def stop_reading(self):
        """停止读取线程"""
        self.is_running = False
        if self._read_thread:
            self._read_thread.join(timeout=2.0)
        self.close_serial()
        logger.info(f"SMC60 读取线程已停止")
    
    def get_latest_data(self) -> Optional[Dict[str, Any]]:
        """获取最新的手柄数据"""
        with self._data_lock:
            return self._latest_data.copy() if self._latest_data else None
    
    def get_axis_normalized(self, axis: str) -> float:
        """获取指定轴的归一化值 (-1.0 ~ 1.0)"""
        data = self.get_latest_data()
        if data and axis in data['axes']:
            return data['axes'][axis]['normalized']
        return 0.0
    
    def get_button_pressed(self, button_num: int) -> bool:
        """获取指定按钮的按下状态"""
        data = self.get_latest_data()
        if data:
            btn_key = f'BTN_{button_num}'
            if btn_key in data['buttons']['buttons']:
                return data['buttons']['buttons'][btn_key]['pressed']
        return False


# 全局实例
smc60_reader: Optional[SMC60Reader] = None


def initialize_smc60(port: str = 'COM4', baudrate: int = 115200) -> bool:
    """初始化 SMC60 读取器"""
    global smc60_reader
    if smc60_reader is None:
        smc60_reader = SMC60Reader(port=port, baudrate=baudrate)
        logger.info(f"SMC60 读取器已初始化：{port}@{baudrate}")
        return True
    return False


def start_smc60_reading() -> bool:
    """启动 SMC60 数据读取"""
    global smc60_reader
    if smc60_reader:
        return smc60_reader.start_reading()
    return False


def stop_smc60_reading():
    """停止 SMC60 数据读取"""
    global smc60_reader
    if smc60_reader:
        smc60_reader.stop_reading()


def get_smc60_data() -> Optional[Dict[str, Any]]:
    """获取 SMC60 最新数据"""
    global smc60_reader
    return smc60_reader.get_latest_data() if smc60_reader else None


def cleanup_smc60():
    """清理 SMC60 资源"""
    global smc60_reader
    if smc60_reader:
        stop_smc60_reading()
        smc60_reader = None
        logger.info("SMC60 读取器已清理")
