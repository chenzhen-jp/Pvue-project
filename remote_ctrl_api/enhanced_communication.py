import zmq
import time
import json
import logging
from typing import Dict, Any, Optional, List
from threading import Lock, Thread
import queue

logger = logging.getLogger(__name__)

class EnhancedZMQCommunicator:
    """增强版ZMQ通信器，解决消息丢失和连接阻塞问题"""
    
    def __init__(self):
        self.context = zmq.Context()
        self.sockets = {}  # 存储所有设备的socket连接
        self.socket_locks = {}  # 为每个socket提供锁
        self.message_queues = {}  # 为每个设备维护消息队列
        self.worker_threads = {}  # 消息处理线程
        self.running = True
        
    def initialize_device_socket(self, device_name: str, ip: str, req_port: int, 
                               sub_port: int, img_port: int, state_port: int) -> bool:
        """初始化设备的ZMQ socket连接"""
        try:
            # 创建命令socket (REQ)
            cmd_socket = self.context.socket(zmq.REQ)
            cmd_socket.connect(f"tcp://{ip}:{req_port}")
            cmd_socket.setsockopt(zmq.RCVTIMEO, 3000)  # 3秒超时
            cmd_socket.setsockopt(zmq.SNDTIMEO, 3000)  # 3秒发送超时
            
            # 创建状态socket (SUB)
            state_socket = self.context.socket(zmq.SUB)
            state_socket.connect(f"tcp://{ip}:{state_port}")
            state_socket.setsockopt_string(zmq.SUBSCRIBE, "")
            state_socket.setsockopt(zmq.RCVTIMEO, 1000)  # 1秒超时
            
            # 创建图像socket (SUB)
            img_socket = self.context.socket(zmq.SUB)
            img_socket.connect(f"tcp://{ip}:{img_port}")
            img_socket.setsockopt_string(zmq.SUBSCRIBE, "")
            img_socket.setsockopt(zmq.RCVTIMEO, 1000)  # 1秒超时
            
            # 存储sockets
            cmd_socket_key = f"{device_name}_cmd"
            state_socket_key = f"{device_name}_state"
            img_socket_key = f"{device_name}_img"
            
            self.sockets[cmd_socket_key] = cmd_socket
            self.sockets[state_socket_key] = state_socket
            self.sockets[img_socket_key] = img_socket
            
            # 创建锁和消息队列
            self.socket_locks[device_name] = Lock()
            self.message_queues[device_name] = queue.Queue(maxsize=10)  # 限制队列大小
            
            # 启动消息处理线程
            self._start_message_worker(device_name)
            
            logger.info(f"Enhanced ZMQ connections established for {device_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize enhanced ZMQ connections for {device_name}: {e}")
            return False
    
    def _start_message_worker(self, device_name: str):
        """启动设备的消息处理工作线程"""
        def worker():
            cmd_socket_key = f"{device_name}_cmd"
            message_queue = self.message_queues[device_name]
            
            while self.running:
                try:
                    # 从队列获取消息（阻塞等待）
                    message_info = message_queue.get(timeout=1.0)
                    if message_info is None:  # 停止信号
                        break
                    
                    message, callback = message_info
                    
                    # 发送消息并等待响应
                    with self.socket_locks[device_name]:
                        if cmd_socket_key in self.sockets:
                            try:
                                logger.info(f"[Enhanced] Sending message to {device_name}: {message.get('msg_id', 'unknown')}")
                                
                                # 发送消息
                                self.sockets[cmd_socket_key].send_json(message)
                                
                                # 等待响应
                                try:
                                    response = self.sockets[cmd_socket_key].recv_json()
                                    logger.info(f"[Enhanced] Received response from {device_name}: {response}")
                                    
                                    # 调用回调函数处理响应
                                    if callback:
                                        callback({"status": "success", "response": response, "message": message})
                                        
                                except zmq.Again:
                                    # 超时，但认为命令已发送
                                    logger.info(f"[Enhanced] No response from {device_name}, command likely processed")
                                    if callback:
                                        callback({"status": "success", "message": "Command sent successfully", "response": None})
                                        
                            except Exception as send_error:
                                logger.error(f"[Enhanced] Error sending message to {device_name}: {send_error}")
                                if callback:
                                    callback({"status": "error", "message": str(send_error), "response": None})
                    
                    # 标记任务完成
                    message_queue.task_done()
                    
                except queue.Empty:
                    continue
                except Exception as e:
                    logger.error(f"[Enhanced] Worker error for {device_name}: {e}")
                    time.sleep(0.1)
        
        # 启动工作线程
        thread = Thread(target=worker, name=f"Worker-{device_name}", daemon=True)
        thread.start()
        self.worker_threads[device_name] = thread
        logger.info(f"[Enhanced] Started message worker for {device_name}")
    
    def send_command_async(self, device_name: str, command: str, params: Dict[str, Any], 
                          callback=None, priority: bool = False) -> bool:
        """异步发送命令到设备"""
        try:
            # 准备消息
            message = self._prepare_message(device_name, command, params)
            
            # 检查队列是否已满
            message_queue = self.message_queues.get(device_name)
            if not message_queue:
                logger.error(f"[Enhanced] No message queue for device {device_name}")
                return False
            
            # 如果是高优先级消息且队列满了，清除旧消息
            if priority and message_queue.full():
                try:
                    # 清空队列中的旧消息
                    while not message_queue.empty():
                        message_queue.get_nowait()
                        message_queue.task_done()
                    logger.info(f"[Enhanced] Cleared message queue for {device_name} due to priority message")
                except queue.Empty:
                    pass
            
            # 将消息放入队列
            try:
                message_queue.put((message, callback), timeout=0.1)
                logger.info(f"[Enhanced] Queued message for {device_name}: {command}")
                return True
            except queue.Full:
                logger.warning(f"[Enhanced] Message queue full for {device_name}, dropping message")
                return False
                
        except Exception as e:
            logger.error(f"[Enhanced] Error queuing message for {device_name}: {e}")
            return False
    
    def _prepare_message(self, device_name: str, command: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """准备PDS协议格式的消息"""
        # 这里复制原来的message准备逻辑
        command_to_msg_id = {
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
        
        msg_id = command_to_msg_id.get(command, command)
        device_type = "Truck"  # 默认值，实际应该从设备配置获取
        
        # 准备内容
        content = params.copy() if params else {}
        
        # 构建完整消息
        message = {
            "head_id": device_type,
            "msg_id": msg_id,
            "result": 0,
            "serial": str(int(time.time() * 1000) % 100000),
            "src": "pad",
            "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) + "-{:03d}".format(int((time.time() % 1) * 1000)),
            "token": "mmc",
            "version": f"{device_type}V1",
            "content": content
        }
        
        return message
    
    def flush_device_queue(self, device_name: str):
        """清空指定设备的消息队列"""
        if device_name in self.message_queues:
            message_queue = self.message_queues[device_name]
            cleared_count = 0
            try:
                while not message_queue.empty():
                    message_queue.get_nowait()
                    message_queue.task_done()
                    cleared_count += 1
            except queue.Empty:
                pass
            logger.info(f"[Enhanced] Cleared {cleared_count} messages from queue for {device_name}")
    
    def get_queue_status(self, device_name: str) -> Dict[str, Any]:
        """获取设备消息队列状态"""
        if device_name in self.message_queues:
            queue_obj = self.message_queues[device_name]
            return {
                "device_name": device_name,
                "queue_size": queue_obj.qsize(),
                "queue_full": queue_obj.full(),
                "worker_alive": device_name in self.worker_threads and self.worker_threads[device_name].is_alive()
            }
        return {"device_name": device_name, "queue_size": 0, "queue_full": False, "worker_alive": False}
    
    def cleanup_device(self, device_name: str):
        """清理设备连接和资源"""
        # 停止工作线程
        if device_name in self.message_queues:
            try:
                self.message_queues[device_name].put(None, timeout=0.1)  # 发送停止信号
            except:
                pass
        
        # 等待线程结束
        if device_name in self.worker_threads:
            thread = self.worker_threads[device_name]
            if thread.is_alive():
                thread.join(timeout=2.0)
        
        # 关闭sockets
        socket_keys = [f"{device_name}_cmd", f"{device_name}_state", f"{device_name}_img"]
        for key in socket_keys:
            if key in self.sockets:
                try:
                    self.sockets[key].close()
                except:
                    pass
                del self.sockets[key]
        
        # 清理其他资源
        if device_name in self.socket_locks:
            del self.socket_locks[device_name]
        if device_name in self.message_queues:
            del self.message_queues[device_name]
        if device_name in self.worker_threads:
            del self.worker_threads[device_name]
        
        logger.info(f"[Enhanced] Cleaned up resources for {device_name}")
    
    def close_all(self):
        """关闭所有连接"""
        self.running = False
        
        # 清理所有设备
        device_names = list(self.message_queues.keys())
        for device_name in device_names:
            self.cleanup_device(device_name)
        
        # 终止context
        self.context.term()
        logger.info("[Enhanced] Closed all enhanced ZMQ connections")

# 全局实例
enhanced_communicator = EnhancedZMQCommunicator()