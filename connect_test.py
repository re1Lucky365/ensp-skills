# -*- coding: utf-8 -*-
"""
测试连接到 eNSP 设备
"""
import socket
import time
import sys

# 修复 Windows 控制台编码
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def connect_to_device(host, port, password, timeout=10):
    """通过 Telnet 连接到设备"""
    print(f"正在连接 {host}:{port}...")

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((host, port))
        print("[OK] TCP 连接成功")

        # 等待初始提示符
        time.sleep(1)

        # 接收初始数据
        try:
            data = sock.recv(65535)
            output = data.decode('gbk', errors='ignore')
            print(f"收到初始数据:\n{output}")
        except socket.timeout:
            print("等待初始数据超时")

        # 发送密码
        print(f"\n发送密码: {password}")
        sock.sendall((password + "\n").encode('ascii'))
        time.sleep(1)

        # 接收响应
        try:
            data = sock.recv(65535)
            output = data.decode('gbk', errors='ignore')
            print(f"密码响应:\n{output}")
        except socket.timeout:
            print("等待密码响应超时")

        # 测试发送命令
        print("\n发送命令: display version")
        sock.sendall(b"display version\n")
        time.sleep(2)

        try:
            data = sock.recv(65535)
            output = data.decode('gbk', errors='ignore')
            print(f"命令输出:\n{output}")
        except socket.timeout:
            print("等待命令响应超时")

        sock.close()
        print("\n连接测试完成")
        return True

    except ConnectionRefusedError:
        print("[FAIL] 连接被拒绝 - 设备可能未启动")
        return False
    except socket.timeout:
        print("[FAIL] 连接超时")
        return False
    except Exception as e:
        print(f"[FAIL] 连接失败: {e}")
        return False

if __name__ == "__main__":
    # 连接参数
    HOST = "127.0.0.1"
    PORT = 2004
    PASSWORD = "admin@123"

    connect_to_device(HOST, PORT, PASSWORD)
