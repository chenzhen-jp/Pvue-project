"""
增强版指令处理器 - 基于ZMQ连接验证脚本的最佳实践

特点：
1. 持久化ZMQ连接管理
2. 指令重试机制和超时处理
3. 完整的PDS协议格式支持
4. 状态监控和健康检查
5. 日志记录和错误处理
"""

import zmq
import json
import time
import logging
import threading
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass

# 配置日志
logger = logging.getLogger(__name__)

@dataclass
class CommandResult:
    """指令执行结果"""
    status: str  # success, error, timeout
    command: str
    message: str
    response: Optional[Dict] = None
    timestamp: datetime = None
    retry_count: int = 0
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

class EnhancedCommandHandler:
    """增强版指令处理器"""
    
    def __init__(self, device_ip: str = "192.168.10.251", req_port: int = 6555, sub_port: int = 6556):
        self.device_ip = device_ip
        self.req_port = req_port
        self.sub_port = sub_port
        self.context = zmq.Context()
        self.req_socket = None
        self.sub_socket = None
        self.is_connected = False
        self.command_history: List[CommandResult] = []
        self.connection_start_time = None
        
        # 配置参数
        self.DEFAULT_TIMEOUT = 5000  # 5秒
        self.MAX_RETRIES = 3
        self.RETRY_DELAY_BASE = 1.0  # 基础重试延迟（秒）
        
    def establish_connection(self) -> bool:
        """建立持久化ZMQ连接"""
        logger.info("=== 建立增强版ZMQ持久化连接 ===")
        
        try:
            # 创建REQ socket用于发送指令
            self.req_socket = self.context.socket(zmq.REQ)
            req_addr = f"tcp://{self.device_ip}:{self.req_port}"
            self.req_socket.connect(req_addr)
            self.req_socket.setsockopt(zmq.RCVTIMEO, self.DEFAULT_TIMEOUT)
            self.req_socket.setsockopt(zmq.SNDTIMEO, self.DEFAULT_TIMEOUT)
            
            # 创建SUB socket用于接收状态更新
            self.sub_socket = self.context.socket(zmq.SUB)
            sub_addr = f"tcp://{self.device_ip}:{self.sub_port}"
            self.sub_socket.connect(sub_addr)
            self.sub_socket.setsockopt(zmq.SUBSCRIBE, b"")
            self.sub_socket.setsockopt(zmq.RCVTIMEO, 1000)  # 1秒超时
            
            self.is_connected = True
            self.connection_start_time = datetime.now()
            
            logger.info(f"✅ 成功建立持久化连接:")
            logger.info(f"   REQ地址: {req_addr}")
            logger.info(f"   SUB地址: {sub_addr}")
            logger.info(f"   连接时间: {self.connection_start_time}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ 建立连接失败: {str(e)}")
            self.is_connected = False
            return False
    
    def prepare_pds_message(self, command: str, params: Dict[str, Any], device_type: str = "Truck") -> Dict[str, Any]:
        """准备PDS协议格式的消息"""
        
        # 指令映射表
        command_mapping = {
            "ACQUIRE_CTRL": "RmtCtrlModeEnable",
            "RELEASE_CTRL": "RmtCtrlModeDisable",
            "VEHICLE_MOVE_CHK": "LV_SetSpeed_Chk",
            "VEHICLE_TURN": "LV_SetTurn",
            "VEHICLE_STOP": "VehicleStop",
            "VEHICLE_LED": "GS_Led",
            "EMGSTOP": "EMGStop",
            "EMGRELEASE": "EMGRelease",
            "CLIENT_ALIVE": "ClientAlive",
            "REMOTE_CTRL_OVER": "RemoteCtrlOver",
            "VIDEO_PLAN_CHANG": "Video_ChangePlan"
        }
        
        msg_id = command_mapping.get(command, command)
        
        # 准备内容参数
        content = {}
        if params:
            content.update(params)
        
        # 根据指令类型补充必要参数
        if command == "ACQUIRE_CTRL":
            content.setdefault("ctrl_mode", "remote")
            content.setdefault("request_type", "acquire")
        elif command == "RELEASE_CTRL":
            content.setdefault("ctrl_mode", "remote")
            content.setdefault("request_type", "release")
        elif command == "VEHICLE_MOVE_CHK":
            content.setdefault("intVal1", 0)  # 左轮速度
            content.setdefault("intVal2", 0)  # 右轮速度
            content.setdefault("intVal3", 1)  # 使能标志
            content.setdefault("intVal4", 1)  # 方向标志
        elif command == "VEHICLE_TURN":
            content.setdefault("intVal1", 0)  # 转向方向
            content.setdefault("intVal2", 1)  # 开始/停止
            content.setdefault("intVal3", 1)  # 其他参数
        elif command == "VEHICLE_STOP":
            content.setdefault("intVal1", 0)
            content.setdefault("intVal2", 0)
            content.setdefault("intVal3", 0)
        elif command == "VEHICLE_LED":
            content.setdefault("intVal1", 1)  # 控制编号
            content.setdefault("intVal2", 0)
            content.setdefault("intVal3", 0)
        elif command == "EMGSTOP":
            content.setdefault("emergency_type", "stop")
            content.setdefault("emergency_level", "critical")
            content.setdefault("ctrl_mode", "remote")
        elif command == "EMGRELEASE":
            content.setdefault("emergency_type", "release")
            content.setdefault("emergency_level", "critical")
            content.setdefault("ctrl_mode", "remote")
        elif command == "CLIENT_ALIVE":
            content.setdefault("status", "alive")
            content.setdefault("timestamp", time.time())
        elif command == "REMOTE_CTRL_OVER":
            content.setdefault("session", "end")
            content.setdefault("reason", "normal")
        
        # 构建完整的PDS协议消息
        message = {
            "head_id": device_type,
            "msg_id": msg_id,
            "result": 0,
            "serial": str(int(time.time() * 1000) % 100000),
            "src": "pad",
            "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) + f"-{int((time.time() % 1) * 1000):03d}",
            "token": "mmc",
            "version": f"{device_type}V1",
            "content": content
        }
        
        return message
    
    def send_command_with_retry(self, command: str, params: Dict[str, Any] = None, 
                               device_type: str = "Truck", max_retries: int = None) -> CommandResult:
        """发送指令并支持重试机制"""
        if not self.is_connected or not self.req_socket:
            return CommandResult(
                status="error",
                command=command,
                message="未建立连接"
            )
        
        max_retries = max_retries or self.MAX_RETRIES
        last_error = None
        
        for attempt in range(max_retries):
            try:
                # 准备PDS协议消息
                message = self.prepare_pds_message(command, params or {}, device_type)
                
                logger.info(f"发送指令 [{attempt + 1}/{max_retries}]: {command}")
                logger.debug(f"消息内容: {json.dumps(message, ensure_ascii=False, indent=2)}")
                
                # 发送消息
                self.req_socket.send_json(message)
                
                # 接收响应
                try:
                    response = self.req_socket.recv_json()
                    logger.info(f"收到响应: {json.dumps(response, ensure_ascii=False, indent=2)}")
                    
                    result = CommandResult(
                        status="success",
                        command=command,
                        message="指令执行成功",
                        response=response,
                        retry_count=attempt
                    )
                    self.command_history.append(result)
                    return result
                    
                except zmq.Again:
                    logger.warning(f"指令 {command} 第 {attempt + 1} 次尝试超时")
                    last_error = "等待响应超时"
                    
                except Exception as e:
                    logger.error(f"接收响应失败: {str(e)}")
                    last_error = f"接收响应失败: {str(e)}"
                
                # 重试前等待
                if attempt < max_retries - 1:
                    delay = self.RETRY_DELAY_BASE * (2 ** attempt)  # 指数退避
                    logger.info(f"等待 {delay:.1f} 秒后重试...")
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"发送指令失败: {str(e)}")
                last_error = f"发送指令失败: {str(e)}"
                
                if attempt < max_retries - 1:
                    delay = self.RETRY_DELAY_BASE * (2 ** attempt)
                    logger.info(f"等待 {delay:.1f} 秒后重试...")
                    time.sleep(delay)
        
        # 所有重试都失败
        result = CommandResult(
            status="error",
            command=command,
            message=last_error or "未知错误",
            retry_count=max_retries
        )
        self.command_history.append(result)
        return result
    
    def start_health_monitoring(self, interval: int = 30) -> threading.Thread:
        """启动健康监控线程"""
        def health_check_worker():
            logger.info(f"开始健康监控，间隔 {interval} 秒")
            
            while self.is_connected:
                try:
                    # 发送心跳指令
                    result = self.send_command_with_retry("CLIENT_ALIVE", {
                        "status": "alive",
                        "timestamp": time.time(),
                        "monitoring": True
                    })
                    
                    if result.status == "success":
                        logger.info("✅ 心跳检测正常")
                    else:
                        logger.warning(f"⚠️  心跳检测失败: {result.message}")
                    
                    # 检查SUB socket是否有状态更新
                    if self.sub_socket:
                        try:
                            message = self.sub_socket.recv_json(flags=zmq.NOBLOCK)
                            logger.info(f"收到状态更新: {json.dumps(message, ensure_ascii=False)}")
                        except zmq.Again:
                            pass  # 无消息是正常的
                        except Exception as e:
                            logger.error(f"状态监控错误: {str(e)}")
                    
                    time.sleep(interval)
                    
                except Exception as e:
                    logger.error(f"健康监控错误: {str(e)}")
                    break
            
            logger.info("健康监控已停止")
        
        monitor_thread = threading.Thread(target=health_check_worker, daemon=True)
        monitor_thread.start()
        return monitor_thread
    
    def batch_send_commands(self, commands: List[Dict[str, Any]]) -> List[CommandResult]:
        """批量发送指令"""
        logger.info(f"=== 批量发送 {len(commands)} 条指令 ===")
        
        results = []
        for i, cmd_info in enumerate(commands):
            logger.info(f"执行第 {i+1}/{len(commands)} 条指令")
            
            result = self.send_command_with_retry(
                command=cmd_info["command"],
                params=cmd_info.get("params", {}),
                device_type=cmd_info.get("device_type", "Truck"),
                max_retries=cmd_info.get("max_retries", self.MAX_RETRIES)
            )
            
            results.append(result)
            
            # 指令间隔
            if i < len(commands) - 1:
                time.sleep(cmd_info.get("interval", 1.0))
        
        # 统计结果
        success_count = sum(1 for r in results if r.status == "success")
        logger.info(f"批量指令执行完成: 成功 {success_count}/{len(commands)}")
        
        return results
    
    def get_connection_status(self) -> Dict[str, Any]:
        """获取连接状态信息"""
        uptime = None
        if self.connection_start_time:
            uptime = (datetime.now() - self.connection_start_time).total_seconds()
        
        recent_commands = self.command_history[-10:] if self.command_history else []
        
        return {
            "connected": self.is_connected,
            "device_ip": self.device_ip,
            "req_port": self.req_port,
            "sub_port": self.sub_port,
            "connection_start_time": self.connection_start_time.isoformat() if self.connection_start_time else None,
            "uptime_seconds": uptime,
            "total_commands": len(self.command_history),
            "recent_commands": [
                {
                    "command": cmd.command,
                    "status": cmd.status,
                    "timestamp": cmd.timestamp.isoformat(),
                    "retry_count": cmd.retry_count
                }
                for cmd in recent_commands
            ]
        }
    
    def cleanup(self):
        """清理资源"""
        logger.info("=== 清理连接资源 ===")
        
        self.is_connected = False
        
        if self.req_socket:
            self.req_socket.close()
            logger.info("已关闭REQ socket")
        
        if self.sub_socket:
            self.sub_socket.close()
            logger.info("已关闭SUB socket")
        
        self.context.term()
        logger.info("已终止ZMQ上下文")

# 全局实例
command_handler = EnhancedCommandHandler()