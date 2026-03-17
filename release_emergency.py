# coding=utf-8
"""
设备急停释放工具
用于连接真实设备并发送急停释放指令
"""
import socket
import json
import time
import sys


class DeviceEmergencyRelease:
    """设备急停释放工具类"""
    
    def __init__(self, device_ip="192.168.17.33", device_port=6000):
        self.device_ip = device_ip
        self.device_port = device_port
        self.socket = None
        self.username = "admin"  # 可能需要根据实际情况修改
        self.password = ""  # 可能需要密码
        
    def connect(self):
        """通过 Telnet 连接到设备"""
        try:
            print(f"🔌 正在连接设备 {self.device_ip}:{self.device_port}...")
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)
            self.socket.connect((self.device_ip, self.device_port))
            
            # 接收欢迎信息
            welcome = self.socket.recv(1024).decode('gbk', errors='ignore')
            print("✅ 连接成功")
            print("=" * 60)
            print(welcome)
            print("=" * 60)
            
            # 发送用户名
            self.socket.sendall((self.username + "\n").encode())
            time.sleep(0.5)
            
            # 如果有密码，发送密码
            if self.password:
                self.socket.sendall((self.password + "\n").encode())
                time.sleep(0.5)
            
            # 接收提示符
            response = self.socket.recv(1024).decode('gbk', errors='ignore')
            if "MM->" in response:
                print("✅ 登录成功，进入设备控制台")
                return True
            else:
                print("⚠️  可能需要手动输入密码")
                return True
                
        except Exception as e:
            print(f"❌ 连接失败：{e}")
            return False
    
    def send_emergency_release(self):
        """发送急停释放指令"""
        try:
            print("\n" + "=" * 60)
            print("🚨 发送急停释放指令")
            print("=" * 60)
            
            # 方法 1: 通过 JSON 指令释放急停
            emergency_release_cmd = {
                "head_id": "Device",
                "msg_id": "EMGRelease",
                "result": 0,
                "serial": str(int(time.time() * 1000) % 100000),
                "src": "control_center",
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "token": "control_token",
                "version": "V1.0",
                "content": {
                    "action": "release",
                    "reset_hard_stop": True
                }
            }
            
            cmd_str = json.dumps(emergency_release_cmd, ensure_ascii=False)
            print(f"📤 发送指令：{cmd_str}")
            self.socket.sendall((cmd_str + "\n").encode())
            time.sleep(1)
            
            # 接收响应
            try:
                response = self.socket.recv(4096).decode('gbk', errors='ignore')
                if response:
                    print(f"📥 设备响应：{response}")
                else:
                    print("⚠️  设备无响应")
            except socket.timeout:
                print("⏱️  响应超时（可能是正常现象，设备不回复）")
            
            # 等待 2 秒后检查状态
            time.sleep(2)
            
            # 方法 2: 发送设备状态查询指令，检查急停状态
            print("\n📊 检查设备状态...")
            status_cmd = {
                "head_id": "Device",
                "msg_id": "DeviceStatus",
                "result": 0,
                "serial": str(int(time.time() * 1000) % 100000),
                "src": "control_center",
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "token": "control_token",
                "version": "V1.0",
                "content": {}
            }
            
            self.socket.sendall((json.dumps(status_cmd) + "\n").encode())
            time.sleep(1)
            
            # 尝试接收状态响应
            try:
                self.socket.settimeout(3)
                status_response = self.socket.recv(8192).decode('gbk', errors='ignore')
                if status_response:
                    print(f"📥 状态响应：{status_response[:500]}...")
                    
                    # 尝试解析状态
                    try:
                        # 查找 JSON 部分
                        start_idx = status_response.find('{')
                        if start_idx >= 0:
                            status_json = json.loads(status_response[start_idx:])
                            content = status_json.get('content', {})
                            
                            print("\n" + "=" * 60)
                            print("📋 设备状态摘要")
                            print("=" * 60)
                            print(f"急停状态：{content.get('plc_hard_stop_states', '未知')}")
                            print(f"PLC 驱动错误：{content.get('plc_driving_err', '未知')}")
                            print(f"PLC 异常状态：{content.get('plc_exception_status', '未知')}")
                            print(f"系统错误状态：{content.get('Sys_error_status', '未知')}")
                            print(f"报警信息 1: {content.get('alarm_info1', '未知')}")
                            print(f"报警信息 2: {content.get('alarm_info2', '未知')}")
                            print(f"控制权限：{content.get('ctrl_permission', '未知')}")
                            
                            # 判断是否已解除急停
                            if (content.get('plc_hard_stop_states') == 0 and 
                                content.get('plc_driving_err') == 0):
                                print("\n✅ 急停已解除！设备状态正常！")
                            else:
                                print("\n❌ 急停仍未解除，需要手动操作设备")
                    except:
                        pass
            except socket.timeout:
                print("⏱️  状态查询超时")
            
            return True
            
        except Exception as e:
            print(f"❌ 发送指令失败：{e}")
            return False
    
    def send_acquire_control(self):
        """尝试获取控制权"""
        try:
            print("\n" + "=" * 60)
            print("🎮 尝试获取控制权...")
            print("=" * 60)
            
            acquire_cmd = {
                "head_id": "Device",
                "msg_id": "ACQUIRE_CTRL",
                "result": 0,
                "serial": str(int(time.time() * 1000) % 100000),
                "src": "control_center",
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "token": "control_token",
                "version": "V1.0",
                "content": {}
            }
            
            self.socket.sendall((json.dumps(acquire_cmd) + "\n").encode())
            time.sleep(1)
            
            print("📤 已发送控制权获取指令")
            
            # 接收响应
            try:
                self.socket.settimeout(3)
                response = self.socket.recv(4096).decode('gbk', errors='ignore')
                if response:
                    print(f"📥 设备响应：{response}")
            except socket.timeout:
                print("⏱️  响应超时")
            
            return True
            
        except Exception as e:
            print(f"❌ 获取控制权失败：{e}")
            return False
    
    def close(self):
        """关闭连接"""
        if self.socket:
            try:
                print("\n👋 断开连接...")
                self.socket.sendall(b"exit\n")
                time.sleep(0.5)
                self.socket.close()
                print("✅ 已断开连接")
            except:
                pass


def main():
    """主函数"""
    print("=" * 60)
    print("    设备急停释放工具")
    print("=" * 60)
    print()
    print("⚠️  使用前请确保:")
    print("1. 设备已上电并正常运行")
    print("2. 物理解除了急停按钮")
    print("3. 设备 IP 地址正确 (192.168.17.33)")
    print("4. 设备端口正确 (6000)")
    print()
    
    # 询问用户操作
    print("请选择操作:")
    print("1. 仅释放急停")
    print("2. 释放急停 + 获取控制权")
    print("3. 仅获取控制权")
    print()
    
    choice = input("请输入选项 (1/2/3): ").strip()
    
    # 创建工具实例
    tool = DeviceEmergencyRelease()
    
    # 连接设备
    if not tool.connect():
        print("\n❌ 连接失败，请检查网络和设备状态")
        return
    
    # 根据选择执行操作
    if choice == "1":
        tool.send_emergency_release()
    elif choice == "2":
        tool.send_emergency_release()
        time.sleep(2)
        tool.send_acquire_control()
    elif choice == "3":
        tool.send_acquire_control()
    else:
        print("❌ 无效选项")
    
    # 关闭连接
    tool.close()
    
    print("\n" + "=" * 60)
    print("操作完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
