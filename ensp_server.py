import mcp.server as mcp
import paramiko
import time
import chardet
import os

# 初始化服务器
server = mcp.Server("ensp-network-assistant")

def get_ssh_conn(ip, port, user, pwd):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    # 适配 Windows 的连接参数
    client.connect(ip, port=port, username=user, password=pwd, 
                   look_for_keys=False, allow_agent=False, timeout=10)
    return client

@server.tool("configure-device")
def configure(commands: list, port: int = 2001):
    """批量执行配置命令，如 ["system-view", "vlan 10"]"""
    try:
        client = get_ssh_conn("127.0.0.1", port, "admin", "admin@123") # 请根据实际修改密码
        chan = client.invoke_shell()
        output = ""
        for cmd in commands:
            chan.send(f"{cmd}\n")
            time.sleep(1.5) # 命令执行要“等一等”
            if chan.recv_ready():
                data = chan.recv(65535)
                # 解决 Windows 乱码：自动检测 GBK 或 UTF-8
                enc = chardet.detect(data)['encoding'] or 'gbk'
                output += data.decode(enc, errors='ignore')
        client.close()
        return {"status": "success", "result": output}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@server.tool("show-device-info")
def show_info(command: str, port: int = 2001):
    """执行查询指令，如 "display interface brief""""
    return configure([command], port)

@server.tool("save-to-local")
def save_log(content: str, filename: str):
    """将回显结果保存到本地文件，避免乱码"""
    path = os.path.join(os.path.expanduser("~"), "Desktop", filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return f"文件已保存至桌面: {path}"

if __name__ == "__main__":
    server.run()