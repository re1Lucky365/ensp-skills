"""
连接管理器
管理设备的 Telnet 和 SSH 连接
"""

import socket
import time
import asyncio
import logging
from typing import Optional
from dataclasses import dataclass

import paramiko

from .models import Device, ConnectionMethod, ConnectionConfig, ConnectionResult

logger = logging.getLogger(__name__)


class ConnectionError(Exception):
    """连接异常"""
    pass


class TelnetConnection:
    """
    基于 Socket 的 Telnet 连接
    用于连接 eNSP 模拟器中的设备
    """

    def __init__(self, config: ConnectionConfig):
        self.config = config
        self.sock: Optional[socket.socket] = None
        self._connected = False

    async def connect(self) -> ConnectionResult:
        """
        建立 Telnet 连接

        Returns:
            ConnectionResult 对象
        """
        start_time = time.time()

        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(self.config.timeout)
            self.sock.connect((self.config.host, self.config.port))

            self._connected = True
            response_time = int((time.time() - start_time) * 1000)

            logger.debug(f"Telnet 连接成功: {self.config.host}:{self.config.port}")
            return ConnectionResult(
                success=True,
                response_time_ms=response_time
            )

        except socket.timeout:
            response_time = int((time.time() - start_time) * 1000)
            return ConnectionResult(
                success=False,
                response_time_ms=response_time,
                error="连接超时"
            )
        except ConnectionRefusedError:
            response_time = int((time.time() - start_time) * 1000)
            return ConnectionResult(
                success=False,
                response_time_ms=response_time,
                error="连接被拒绝 (设备可能未启动)"
            )
        except Exception as e:
            response_time = int((time.time() - start_time) * 1000)
            return ConnectionResult(
                success=False,
                response_time_ms=response_time,
                error=str(e)
            )

    async def send_command(self, cmd: str, wait_time: float = 1.5) -> str:
        """
        发送命令并获取输出

        Args:
            cmd: 要发送的命令
            wait_time: 等待时间 (秒)

        Returns:
            命令输出
        """
        if not self._connected or not self.sock:
            raise ConnectionError("未连接到设备")

        try:
            # 发送命令
            self.sock.sendall((cmd + "\n").encode('ascii', errors='ignore'))

            # 等待响应
            await asyncio.sleep(wait_time)

            # 接收数据
            output = ""
            self.sock.setblocking(False)
            try:
                while True:
                    data = self.sock.recv(65535)
                    if not data:
                        break
                    # eNSP 设备通常使用 GBK 编码
                    output += data.decode('gbk', errors='ignore')
            except BlockingIOError:
                pass
            finally:
                self.sock.setblocking(True)
                self.sock.settimeout(self.config.timeout)

            return output

        except Exception as e:
            logger.error(f"发送命令失败: {e}")
            raise ConnectionError(f"发送命令失败: {e}")

    def close(self):
        """关闭连接"""
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected


class SSHConnection:
    """
    基于 Paramiko 的 SSH 连接
    用于连接已配置 SSH 的设备
    """

    def __init__(self, config: ConnectionConfig):
        self.config = config
        self.client: Optional[paramiko.SSHClient] = None
        self.shell = None
        self._connected = False

    async def connect(self) -> ConnectionResult:
        """
        建立 SSH 连接

        Returns:
            ConnectionResult 对象
        """
        start_time = time.time()

        if not self.config.username or not self.config.password:
            return ConnectionResult(
                success=False,
                response_time_ms=0,
                error="SSH 连接需要用户名和密码"
            )

        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            self.client.connect(
                hostname=self.config.host,
                port=self.config.port,
                username=self.config.username,
                password=self.config.password,
                look_for_keys=False,
                allow_agent=False,
                timeout=self.config.timeout
            )

            self.shell = self.client.invoke_shell()
            self._connected = True

            response_time = int((time.time() - start_time) * 1000)
            logger.debug(f"SSH 连接成功: {self.config.host}:{self.config.port}")
            return ConnectionResult(
                success=True,
                response_time_ms=response_time
            )

        except paramiko.AuthenticationException:
            response_time = int((time.time() - start_time) * 1000)
            return ConnectionResult(
                success=False,
                response_time_ms=response_time,
                error="认证失败 (用户名或密码错误)"
            )
        except paramiko.SSHException as e:
            response_time = int((time.time() - start_time) * 1000)
            return ConnectionResult(
                success=False,
                response_time_ms=response_time,
                error=f"SSH 错误: {e}"
            )
        except Exception as e:
            response_time = int((time.time() - start_time) * 1000)
            return ConnectionResult(
                success=False,
                response_time_ms=response_time,
                error=str(e)
            )

    async def send_command(self, cmd: str, wait_time: float = 1.5) -> str:
        """
        发送命令并获取输出

        Args:
            cmd: 要发送的命令
            wait_time: 等待时间 (秒)

        Returns:
            命令输出
        """
        if not self._connected or not self.shell:
            raise ConnectionError("未连接到设备")

        try:
            self.shell.send(f"{cmd}\n")
            await asyncio.sleep(wait_time)

            output = ""
            while self.shell.recv_ready():
                output += self.shell.recv(65535).decode('utf-8', errors='ignore')

            return output

        except Exception as e:
            logger.error(f"发送命令失败: {e}")
            raise ConnectionError(f"发送命令失败: {e}")

    def close(self):
        """关闭连接"""
        if self.client:
            try:
                self.client.close()
            except Exception:
                pass
            self.client = None
            self.shell = None
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected


class ConnectionManager:
    """连接管理器"""

    def __init__(self):
        self._connections: dict[str, TelnetConnection | SSHConnection] = {}

    def create_connection(
        self,
        device: Device,
        method: ConnectionMethod = ConnectionMethod.TELNET,
        username: str = "",
        password: str = "",
        timeout: int = 10
    ) -> TelnetConnection | SSHConnection:
        """
        创建连接对象

        Args:
            device: 设备对象
            method: 连接方式
            username: 用户名 (SSH 需要)
            password: 密码 (SSH 需要)
            timeout: 超时时间

        Returns:
            连接对象
        """
        config = ConnectionConfig(
            host="127.0.0.1",
            port=device.com_port,
            method=method,
            username=username,
            password=password,
            timeout=timeout
        )

        if method == ConnectionMethod.TELNET:
            return TelnetConnection(config)
        else:
            return SSHConnection(config)

    async def test_connectivity(
        self,
        device: Device,
        method: ConnectionMethod = ConnectionMethod.TELNET,
        timeout: int = 5
    ) -> ConnectionResult:
        """
        测试设备连通性

        Args:
            device: 设备对象
            method: 连接方式
            timeout: 超时时间

        Returns:
            ConnectionResult 对象
        """
        conn = self.create_connection(device, method, timeout=timeout)
        try:
            result = await conn.connect()
            return result
        finally:
            conn.close()

    async def batch_test(
        self,
        devices: list[Device],
        method: ConnectionMethod = ConnectionMethod.TELNET,
        timeout: int = 5
    ) -> list[dict]:
        """
        批量测试设备连通性

        Args:
            devices: 设备列表
            method: 连接方式
            timeout: 超时时间

        Returns:
            测试结果列表
        """
        results = []

        for device in devices:
            result = await self.test_connectivity(device, method, timeout)
            results.append({
                "device": device.name,
                "model": device.model,
                "com_port": device.com_port,
                "connectivity": "ok" if result.success else "failed",
                "response_time_ms": result.response_time_ms,
                "error": result.error
            })

        return results

    async def execute_commands(
        self,
        device: Device,
        commands: list[str],
        method: ConnectionMethod = ConnectionMethod.TELNET,
        username: str = "",
        password: str = "",
        wait_time: float = 1.5
    ) -> dict:
        """
        在设备上执行命令

        Args:
            device: 设备对象
            commands: 命令列表
            method: 连接方式
            username: 用户名
            password: 密码
            wait_time: 命令等待时间

        Returns:
            执行结果字典
        """
        result = {
            "device": device.name,
            "com_port": device.com_port,
            "method": method.value,
            "success": False,
            "output": "",
            "error": None
        }

        conn = self.create_connection(device, method, username, password)

        try:
            # 连接设备
            connect_result = await conn.connect()
            if not connect_result.success:
                result["error"] = connect_result.error
                return result

            # 等待初始提示符
            await asyncio.sleep(1)

            # 执行命令
            output = ""
            for cmd in commands:
                output += await conn.send_command(cmd, wait_time)

            result["success"] = True
            result["output"] = output

        except Exception as e:
            result["error"] = str(e)

        finally:
            conn.close()

        return result

    async def configure_device(
        self,
        device: Device,
        commands: list[str],
        method: ConnectionMethod = ConnectionMethod.TELNET,
        username: str = "",
        password: str = "",
        save_config: bool = True
    ) -> dict:
        """
        配置设备

        Args:
            device: 设备对象
            commands: 配置命令列表
            method: 连接方式
            username: 用户名
            password: 密码
            save_config: 是否保存配置

        Returns:
            配置结果字典
        """
        result = {
            "device": device.name,
            "com_port": device.com_port,
            "method": method.value,
            "success": False,
            "commands_executed": 0,
            "output": "",
            "saved": False,
            "error": None
        }

        conn = self.create_connection(device, method, username, password)

        try:
            # 连接设备
            connect_result = await conn.connect()
            if not connect_result.success:
                result["error"] = connect_result.error
                return result

            # 等待初始提示符
            await asyncio.sleep(1.5)

            # 尝试退出到用户视图
            for _ in range(2):
                await conn.send_command("quit", 0.3)

            # 进入系统视图
            output = await conn.send_command("system-view", 1.5)

            # 执行配置命令
            for cmd in commands:
                output += await conn.send_command(cmd, 1.0)
                result["commands_executed"] += 1

            # 保存配置
            if save_config:
                await conn.send_command("quit", 0.5)
                await conn.send_command("save", 1)
                save_output = await conn.send_command("y", 2)
                output += save_output

                # 检查保存是否成功
                result["saved"] = (
                    "successfully" in save_output.lower() or
                    "成功" in save_output or
                    "Info:" in save_output
                )

            result["success"] = True
            result["output"] = output

        except Exception as e:
            result["error"] = str(e)

        finally:
            conn.close()

        return result


# 全局连接管理器实例
_connection_manager: Optional[ConnectionManager] = None


def get_connection_manager() -> ConnectionManager:
    """获取全局连接管理器实例"""
    global _connection_manager
    if _connection_manager is None:
        _connection_manager = ConnectionManager()
    return _connection_manager
