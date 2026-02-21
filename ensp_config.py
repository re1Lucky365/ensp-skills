import socket
import time
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


class TelnetClient:
    def __init__(self, host, port, timeout=10):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(timeout)
        self.sock.connect((host, port))

    def send_cmd(self, cmd):
        self.sock.sendall(cmd.encode('ascii') + b'\n')

    def read(self, timeout=1):
        time.sleep(timeout)
        try:
            data = self.sock.recv(65535)
            return data.decode('gbk', errors='ignore')
        except socket.timeout:
            return ""

    def close(self):
        self.sock.close()


def configure_loopback(host, port, username, password):
    try:
        print(f"正在连接 {host}:{port}...")
        tn = TelnetClient(host, port, timeout=10)
        time.sleep(2)

        # 激活会话
        tn.send_cmd('')
        output = tn.read(1)
        print(f"初始状态: {output}")

        # 退出到用户视图
        tn.send_cmd('quit')
        output = tn.read(0.5)
        tn.send_cmd('quit')
        output = tn.read(0.5)
        tn.send_cmd('')
        output = tn.read(0.5)

        # 进入系统视图
        print("\n进入系统视图...")
        tn.send_cmd('system-view')
        output = tn.read(1.5)
        print(f"响应: {output}")

        # 配置 Loopback 1 接口
        print("\n配置 Loopback 1 接口...")
        tn.send_cmd('interface LoopBack 1')
        output = tn.read(1)
        print(f"进入接口: {output}")

        # 配置IP地址 192.168.10.1/24
        print("\n配置IP地址 192.168.10.1/24...")
        tn.send_cmd('ip address 192.168.10.1 255.255.255.0')
        output = tn.read(1)
        print(f"配置IP响应: {output}")

        tn.send_cmd('quit')
        output = tn.read(0.5)
        print(f"退出接口: {output}")

        # 查看接口配置
        print("\n查看接口配置...")
        tn.send_cmd('display ip interface brief')
        output = tn.read(2)
        print(f"接口列表:\n{output}")

        # 保存配置
        print("\n保存配置...")
        tn.send_cmd('quit')
        output = tn.read(0.5)
        tn.send_cmd('save')
        output = tn.read(1)
        tn.send_cmd('y')
        output = tn.read(2)
        print(f"保存响应: {output}")

        tn.close()
        print("\n配置完成，连接已关闭。")
        return True

    except Exception as e:
        print(f"错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    HOST = "127.0.0.1"
    PORT = 2000

    print("=" * 50)
    print("eNSP 设备配置工具")
    print("=" * 50)
    print(f"目标设备: {HOST}:{PORT}")
    print(f"配置内容: Loopback 1 接口 IP 192.168.10.1/24")
    print("=" * 50)

    configure_loopback(HOST, PORT, "admin", "admin@123")
