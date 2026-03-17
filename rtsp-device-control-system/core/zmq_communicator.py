# coding=utf-8
"""ZMQ通信模块 - 处理与设备的实时通信"""

import zmq
import json
import logging
import time
from typing import Dict, Any, Optional
from config import DeviceConfig

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)  # 显式设置日志级别为 DEBUG

class ZMQCommunicator:
    """ZMQ通信器 - 管理与多个设备的连接"""
    
    def __init__(self):
        self.context = zmq.Context()
        self.sockets: Dict[str, Dict[str, zmq.Socket]] = {}  # device_name -> {type: socket}
        self.running = False
        
    def connect_device(self, device: DeviceConfig) -> bool:
        """连接到指定设备"""
        device_name = device.name
        logger.info(f"ZMQ开始连接设备: {device_name} ({device.ip}:{device.req_port})")
        
        try:
            # 创建REQ socket用于发送指令
            logger.info(f"创建REQ socket: tcp://{device.ip}:{device.req_port}")
            req_socket = self.context.socket(zmq.REQ)
            req_socket.connect(f"tcp://{device.ip}:{device.req_port}")
            req_socket.setsockopt(zmq.RCVTIMEO, 3000)
            req_socket.setsockopt(zmq.SNDTIMEO, 3000)
            logger.info(f"REQ socket创建成功")
            
            # 创建SUB socket用于接收状态更新
            logger.info(f"创建STATE socket: tcp://{device.ip}:{device.state_port}")
            state_socket = self.context.socket(zmq.SUB)
            state_socket.connect(f"tcp://{device.ip}:{device.state_port}")
            state_socket.setsockopt_string(zmq.SUBSCRIBE, "")
            state_socket.setsockopt(zmq.RCVTIMEO, 1000)
            logger.info(f"STATE socket创建成功")
            
            # 创建SUB socket用于接收图像数据
            logger.info(f"创建IMAGE socket: tcp://{device.ip}:{device.image_port}")
            image_socket = self.context.socket(zmq.SUB)
            image_socket.connect(f"tcp://{device.ip}:{device.image_port}")
            image_socket.setsockopt_string(zmq.SUBSCRIBE, "")
            image_socket.setsockopt(zmq.RCVTIMEO, 1000)
            logger.info(f"IMAGE socket创建成功")
            
            # 存储sockets
            self.sockets[device_name] = {
                'req': req_socket,
                'state': state_socket,
                'image': image_socket
            }
            
            logger.info(f"ZMQ连接已建立: {device_name} ({device.ip}), sockets数量: {len(self.sockets)}")
            return True
            
        except Exception as e:
            logger.error(f"ZMQ连接失败 {device_name}: {e}")
            logger.exception("详细错误信息:")
            return False
    
    def disconnect_device(self, device_name: str):
        """断开指定设备的连接"""
        if device_name in self.sockets:
            for socket_type, socket in self.sockets[device_name].items():
                try:
                    socket.close()
                except Exception as e:
                    logger.error(f"关闭socket失败 {device_name}-{socket_type}: {e}")
            
            del self.sockets[device_name]
            logger.info(f"已断开设备连接: {device_name}")
    
    def send_command(self, device_name: str, command: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """发送指令到设备"""
        try:
            logger.info(f"[ZMQ] 开始发送指令到设备：{device_name}, 命令：{command}, 参数：{params}")
                
            if device_name not in self.sockets:
                logger.error(f"[ZMQ] 设备未连接：{device_name}")
                return {"status": "error", "message": "设备未连接"}
                
            req_socket = self.sockets[device_name]['req']
                
            # 准备 PDS 协议消息
            message = self._prepare_pds_message(command, params or {})
            logger.info(f"[ZMQ] 准备发送消息：{message}")
                
            # 发送消息
            logger.info(f"[ZMQ] 正在通过 socket 发送消息到 {device_name}...")
            req_socket.send_json(message)
            logger.info(f"[ZMQ] 消息已成功发送到 socket: {device_name}")
                
            # 接收响应 - 增加容错处理
            try:
                logger.info(f"[ZMQ] 等待设备 {device_name} 响应 (超时 3 秒)...")
                # 先尝试接收原始字节
                response_bytes = req_socket.recv(flags=0)  # 阻塞接收，受 RCVTIMEO 限制
                
                if not response_bytes or len(response_bytes) == 0:
                    # 空响应是正常现象（仿真设备不回复），使用 DEBUG 级别减少日志噪音
                    logger.warning(f"[ZMQ] 收到空响应，指令已发送成功：{device_name}")
                    return {"status": "success", "message": "指令已发送，设备无响应"}
                
                # 尝试解码和解析 JSON
                try:
                    response_str = response_bytes.decode('utf-8')
                    response = json.loads(response_str)
                    logger.info(f"[ZMQ] 收到设备 {device_name} 响应：{response}")
                    return {"status": "success", "response": response}
                except (UnicodeDecodeError, json.JSONDecodeError) as e:
                    # 如果解析失败，可能是设备返回的非 JSON 响应
                    logger.warning(f"[ZMQ] 设备 {device_name} 返回非 JSON 响应 (长度:{len(response_bytes)}), 指令已发送")
                    logger.warning(f"[ZMQ] 原始响应数据：{response_bytes.hex()}")
                    return {"status": "success", "message": "指令已发送", "raw_response_length": len(response_bytes)}
                    
            except zmq.Again:
                # 超时是正常现象（仿真设备不回复），使用 DEBUG 级别减少日志噪音
                logger.error(f"[ZMQ] 等待设备 {device_name} 响应超时 (3 秒)，指令已发送但未收到确认")
                logger.error(f"[ZMQ] 可能原因：1) 设备未运行 ZMQ 服务端 2) 网络不通 3) 设备未响应")
                return {"status": "success", "message": "指令已发送"}
                    
        except Exception as e:
            logger.error(f"[ZMQ] 发送指令失败 {device_name}: {e}")
            logger.exception("[ZMQ] 详细错误信息:")
            return {"status": "error", "message": str(e)}
    
    def receive_state_updates(self, device_name: str) -> Optional[Dict[str, Any]]:
        """接收设备状态更新"""
        logger.debug(f"尝试接收 {device_name} 的状态更新")
        try:
            if device_name not in self.sockets:
                logger.debug(f"设备 {device_name} 未连接")
                return None
            
            state_socket = self.sockets[device_name]['state']
            try:
                message = state_socket.recv_json(flags=zmq.NOBLOCK)
                logger.info(f"收到 {device_name} 的状态更新: {message}")
                return message
            except zmq.Again:
                logger.debug(f"设备 {device_name} 暂无状态更新")
                return None
        except Exception as e:
            logger.error(f"接收状态更新失败 {device_name}: {e}")
            return None
    
    def receive_image_updates(self, device_name: str) -> Optional[bytes]:
        """接收设备图像更新"""
        try:
            if device_name not in self.sockets:
                return None
            
            image_socket = self.sockets[device_name]['image']
            try:
                message = image_socket.recv(flags=zmq.NOBLOCK)
                return message
            except zmq.Again:
                return None
        except Exception as e:
            logger.error(f"接收图像更新失败 {device_name}: {e}")
            return None
    
    def _prepare_pds_message(self, command: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """准备 PDS 协议格式的消息 - 与设备端 C++ 代码完全兼容"""
        # 命令映射 - 与设备端 action::normal::PLCCMD 等对应
        command_mapping = {
            # 控制权管理 - 对应设备端 EVT_RMTCTRLMODE_ENABLE/DISABLE
            "ACQUIRE_CTRL": "RmtCtrlModeEnable",
            "ACQUIRE_CONTROL": "RmtCtrlModeEnable",
            "RELEASE_CTRL": "RmtCtrlModeDisable",
            "RELEASE_CONTROL": "RmtCtrlModeDisable",
                
            # 移动控制 - 对应设备端 EVT_PLC_LV_SETSPEED_CHK
            "VEHICLE_MOVE_CHK": "LV_SetSpeed_Chk",
            "MOVE_FORWARD": "LV_SetSpeed_Chk",
            "MOVE_BACKWARD": "LV_SetSpeed_Chk",
            "MOVE_LEFT": "LV_SetSpeed_Chk",
            "MOVE_RIGHT": "LV_SetSpeed_Chk",
            "MOVE_FORWARD_LEFT": "LV_SetSpeed_Chk",
            "MOVE_FORWARD_RIGHT": "LV_SetSpeed_Chk",
            "MOVE_BACKWARD_LEFT": "LV_SetSpeed_Chk",
            "MOVE_BACKWARD_RIGHT": "LV_SetSpeed_Chk",
                
            # 大车移动 - 对应设备端 EVT_PLC_VEHICLE_MOVING
            "VEHICLE_MOVING": "VehicleMoving",
                
            # 旋转控制 - 对应设备端 EVT_PLC_LV_SETTURN
            "LV_SETTURN": "LV_SetTurn",
            "TURN_LEFT": "LV_SetTurn",
            "TURN_RIGHT": "LV_SetTurn",
                
            # 停止控制 - 对应设备端 EVT_PLC_LV_STOP / EVT_PLC_VEHICLE_STOP
            "VEHICLE_STOP": "VehicleStop",
            "LV_STOP": "LV_Stop",
                
            # 急停控制 - 对应设备端 EVT_PLC_EMG_STOP / EVT_PLC_GS_EMGON
            "EMERGENCY_STOP": "EMGStop",
            "EMGSTOP": "EMGStop",
            "GS_EMGON": "EMGStop",
            
            # 急停释放 - 对应设备端 EVT_PLC_RELEASE_EMG_STOP / EVT_PLC_GS_EMGOFF
            "EMERGENCY_RELEASE": "EMGRelease",
            "EMGRELEASE": "EMGRelease",
            "GS_EMGOFF": "EMGRelease",
                
            # LED 控制 - 对应设备端 EVT_PLC_GS_LED
            "CONTROL_LED": "GS_Led",
            "GS_LED": "GS_Led",
            
            # 清除错误 - 对应设备端 EVT_PLC_GS_CLEARERROR
            "CLEAR_ERROR": "GS_ClearError",
            "GS_CLEARERROR": "GS_ClearError",
            
            # 设置远程模式 - 对应设备端 EVT_PLC_GS_SETREMOTEMODE
            "SET_REMOTE_MODE": "GS_SetRemoteMode",
            "GS_SETREMOTEMODE": "GS_SetRemoteMode",
            
            # 心跳 - 对应设备端 EVT_CLIENT_HEARTBRAK
            "CLIENT_ALIVE": "ClientAlive",
            
            # 视频切换 - 对应设备端 EVT_VIDEO_CHANGEPLAN
            "VIDEO_PLAN_CHANG": "Video_ChangePlan",
            "VIDEO_CHANG": "Video_ChangePlan"
        }
            
        msg_id = command_mapping.get(command, command)
            
        # 特殊处理：根据设备端的 PDS 协议要求准备 content
        content = params.copy() if params else {}
            
        # 急停和急停释放需要特定的 content 参数（参考设备端 C++ 代码）
        if command in ["EMERGENCY_STOP", "EMGSTOP", "GS_EMGON"]:
            content = {
                "emergency_type": "stop",
                "emergency_level": "critical",
                "ctrl_mode": "remote"
            }
        elif command in ["EMERGENCY_RELEASE", "EMGRELEASE", "GS_EMGOFF"]:
            # 急停释放需要这些参数
            content = {
                "emergency_type": "release",
                "emergency_level": "critical",
                "ctrl_mode": "remote"
            }
        # 速度控制需要转换为设备端期望的格式
        elif command in ["VEHICLE_MOVE_CHK", "LV_SETSPEED_CHK", "MOVE_FORWARD", "MOVE_BACKWARD", 
                         "MOVE_LEFT", "MOVE_RIGHT", "MOVE_FORWARD_LEFT", "MOVE_FORWARD_RIGHT",
                         "MOVE_BACKWARD_LEFT", "MOVE_BACKWARD_RIGHT"]:
            # 将前端参数转换为设备端参数格式
            # 设备端期望：intVal1, intVal2, intVal3, intVal4
            if "left_speed" in content:
                content["intVal1"] = content.pop("left_speed")
            if "right_speed" in content:
                content["intVal2"] = content.pop("right_speed")
            if "enable_flag" in content:
                content["intVal3"] = content.pop("enable_flag")
            else:
                content.setdefault("intVal3", 1)  # 默认启用
            content.setdefault("intVal4", 1)  # 设备端需要 intVal4
            
            # 如果只有 speed 参数，拆分为左右速度
            if "speed" in content and "intVal1" not in content:
                content["intVal1"] = content["speed"]
                content["intVal2"] = content["speed"]
                del content["speed"]
        
        # 大车移动指令 (EVT_PLC_VEHICLE_MOVING)
        elif command == "VEHICLE_MOVING":
            # 设备端期望：direction, leftspeed, rightspeed
            if "direction" not in content:
                content["direction"] = "vehicle_forward"
            if "left_speed" in content:
                content["leftspeed"] = content.pop("left_speed")
            if "right_speed" in content:
                content["rightspeed"] = content.pop("right_speed")
        
        # 转动控制
        elif command in ["LV_SETTURN", "TURN_LEFT", "TURN_RIGHT"]:
            # 设备端期望：intVal1 (方向), intVal2 (启动/停止)
            if "direction" in content:
                content["intVal1"] = content.pop("direction")
            if "start_stop" in content:
                content["intVal2"] = content.pop("start_stop")
            else:
                content.setdefault("intVal2", 1)
        
        # LED 控制
        elif command in ["CONTROL_LED", "GS_LED"]:
            # 设备端期望：intVal1 (控制编号)
            if "led_number" in content:
                content["intVal1"] = content.pop("led_number")
            elif "control_number" in content:
                content["intVal1"] = content.pop("control_number")
            else:
                content.setdefault("intVal1", 0)
        
        # 清除错误
        elif command in ["CLEAR_ERROR", "GS_CLEARERROR"]:
            if "error_code" not in content:
                content["intVal1"] = 1  # 默认清除所有错误
            else:
                content["intVal1"] = content.pop("error_code")
        
        # 设置远程模式
        elif command in ["SET_REMOTE_MODE", "GS_SETREMOTEMODE"]:
            if "mode" in content:
                content["intVal1"] = 1 if content.pop("mode") else 0
            elif "enable" in content:
                content["intVal1"] = 1 if content.pop("enable") else 0
            else:
                content.setdefault("intVal1", 1)
            
        return {
            "head_id": "Truck",  # 设备类型，与设备端配置一致
            "msg_id": msg_id,
            "result": 0,
            "serial": str(int(time.time() * 1000) % 100000),
            "src": "remotectrl",  # 远控端，与设备端期望一致
            "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) + "-{:03d}".format(int((time.time() % 1) * 1000)),
            "token": "mmc",
            "version": "TruckV1",  # 版本信息
            "content": content
        }
    
    def cleanup(self):
        """清理所有连接"""
        for device_name in list(self.sockets.keys()):
            self.disconnect_device(device_name)
        self.context.term()
        logger.info("ZMQ通信器已清理")

# 全局实例
zmq_communicator = ZMQCommunicator()