import time
import logging
from typing import Dict, Any, Optional
from collections import deque
from dataclasses import dataclass
from threading import Lock

logger = logging.getLogger(__name__)

@dataclass
class CommandCacheEntry:
    """指令缓存条目"""
    command: str
    params: Dict[str, Any]
    timestamp: float
    hash_value: str

class OptimizedCommandController:
    """优化的指令控制器，解决重复指令和PLC错误问题"""
    
    def __init__(self, duplicate_check_window: float = 1.0, min_send_interval: float = 0.5):
        """
        初始化优化控制器
        Args:
            duplicate_check_window: 重复检查时间窗口（秒）
            min_send_interval: 最小发送间隔（秒）
        """
        self.duplicate_check_window = duplicate_check_window
        self.min_send_interval = min_send_interval
        self.command_cache = deque()  # 使用双端队列存储最近的指令
        self.last_send_time = 0.0
        self.cache_lock = Lock()
        self.plc_error_count = 0
        self.max_plc_errors = 3
        self.plc_error_cooldown = 5.0  # PLC错误冷却时间
        
    def _generate_command_hash(self, command: str, params: Dict[str, Any]) -> str:
        """生成指令哈希值用于去重"""
        # 只考虑影响设备行为的关键参数
        key_params = {
            'intVal1': params.get('intVal1', 0),
            'intVal2': params.get('intVal2', 0),
            'intVal3': params.get('intVal3', 0)
        }
        return f"{command}_{hash(str(sorted(key_params.items())))}"
    
    def _is_duplicate_command(self, command: str, params: Dict[str, Any]) -> bool:
        """检查是否为重复指令"""
        current_time = time.time()
        command_hash = self._generate_command_hash(command, params)
        
        with self.cache_lock:
            # 清理过期的缓存条目
            while (self.command_cache and 
                   current_time - self.command_cache[0].timestamp > self.duplicate_check_window):
                self.command_cache.popleft()
            
            # 检查是否存在相同指令
            for entry in self.command_cache:
                if entry.hash_value == command_hash:
                    return True
            
            # 添加到缓存
            self.command_cache.append(CommandCacheEntry(
                command=command,
                params=params.copy(),
                timestamp=current_time,
                hash_value=command_hash
            ))
            
        return False
    
    def _should_send_command(self) -> bool:
        """检查是否应该发送指令"""
        current_time = time.time()
        
        # 检查最小发送间隔
        if current_time - self.last_send_time < self.min_send_interval:
            logger.debug(f"指令发送过于频繁，距离上次发送 {(current_time - self.last_send_time):.2f} 秒")
            return False
            
        # 检查PLC错误状态
        if self.plc_error_count >= self.max_plc_errors:
            if current_time - getattr(self, 'last_plc_error_time', 0) < self.plc_error_cooldown:
                logger.warning(f"PLC错误次数过多 ({self.plc_error_count})，暂时停止发送指令")
                return False
            else:
                # 冷却期过后重置错误计数
                self.plc_error_count = 0
                logger.info("PLC错误冷却期结束，重置错误计数")
        
        return True
    
    def handle_plc_error(self):
        """处理PLC网络错误"""
        self.plc_error_count += 1
        self.last_plc_error_time = time.time()
        logger.warning(f"检测到PLC网络错误，当前错误次数: {self.plc_error_count}")
        
        if self.plc_error_count >= self.max_plc_errors:
            logger.error(f"PLC错误达到阈值 {self.max_plc_errors}，进入冷却期 {self.plc_error_cooldown} 秒")
    
    def reset_plc_error_count(self):
        """重置PLC错误计数"""
        if self.plc_error_count > 0:
            logger.info(f"PLC错误计数从 {self.plc_error_count} 重置为 0")
            self.plc_error_count = 0
    
    def send_optimized_command(self, device_name: str, command: str, params: Dict[str, Any],
                             communicator, max_retries: int = 2) -> Dict[str, Any]:
        """
        发送优化后的指令
        """
        # 1. 检查重复指令
        if self._is_duplicate_command(command, params):
            logger.info(f"检测到重复指令，跳过发送: {command}")
            return {
                "status": "success", 
                "message": "Duplicate command skipped",
                "command": command,
                "skipped": True
            }
        
        # 2. 检查发送条件
        if not self._should_send_command():
            return {
                "status": "error",
                "message": "Command rate limit exceeded or PLC error cooldown active",
                "command": command
            }
        
        # 3. 更新发送时间
        self.last_send_time = time.time()
        
        # 4. 发送指令
        try:
            logger.info(f"[优化控制器] 发送指令到 {device_name}: {command}, 参数: {params}")
            result = communicator.send_command(device_name, command, params, max_retries=max_retries)
            
            # 5. 处理结果
            if result.get("status") == "success":
                self.reset_plc_error_count()  # 成功则重置PLC错误计数
                logger.info(f"[优化控制器] 指令发送成功: {command}")
            elif "PLC net ERR" in result.get("message", ""):
                self.handle_plc_error()  # 处理PLC错误
                logger.warning(f"[优化控制器] 指令发送失败(PLC错误): {command}")
            else:
                logger.warning(f"[优化控制器] 指令发送失败: {command}, 错误: {result.get('message')}")
            
            return result
            
        except Exception as e:
            logger.error(f"[优化控制器] 发送指令时发生异常: {e}")
            self.handle_plc_error()  # 异常也视为PLC错误
            return {
                "status": "error",
                "message": f"Exception occurred: {str(e)}",
                "command": command
            }
    
    def get_status(self) -> Dict[str, Any]:
        """获取控制器状态"""
        return {
            "duplicate_check_window": self.duplicate_check_window,
            "min_send_interval": self.min_send_interval,
            "cached_commands_count": len(self.command_cache),
            "last_send_time": self.last_send_time,
            "plc_error_count": self.plc_error_count,
            "max_plc_errors": self.max_plc_errors,
            "plc_error_cooldown": self.plc_error_cooldown
        }

# 全局实例
optimized_controller = OptimizedCommandController(
    duplicate_check_window=1.0,  # 1秒内的重复指令会被过滤
    min_send_interval=0.3       # 最小发送间隔0.3秒
)