"""
eNSP MCP Server
提供网络设备管理工具，支持通过设备名称自动连接和配置
"""

from typing import Any
import asyncio
import time
import os
from pathlib import Path
import logging

from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions, Server
import mcp.server.stdio

from .models import ConnectionMethod
from .device_manager import DeviceManager, get_device_manager, set_device_manager
from .connection import get_connection_manager

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化 MCP Server
server = Server("ensp")

# 初始化设备管理器和连接管理器
device_manager = DeviceManager()
connection_manager = get_connection_manager()
set_device_manager(device_manager)


# ============================================================================
# 工具定义
# ============================================================================

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """列出所有可用的网络设备管理工具"""

    return [
        # --------------------------------------------------------------------
        # 项目初始化工具
        # --------------------------------------------------------------------
        types.Tool(
            name="init-project",
            description="初始化 eNSP 项目，扫描工作目录，发现拓扑文件和配置文件，提示需要上传的文件",
            inputSchema={
                "type": "object",
                "properties": {
                    "working_dir": {
                        "type": "string",
                        "description": "工作目录路径，默认为当前目录"
                    },
                    "auto_load": {
                        "type": "boolean",
                        "description": "是否自动加载发现的拓扑文件",
                        "default": True
                    }
                },
                "required": []
            }
        ),

        # --------------------------------------------------------------------
        # 拓扑管理工具
        # --------------------------------------------------------------------
        types.Tool(
            name="load-topology",
            description="加载 eNSP 拓扑文件 (.topo)，解析设备信息和连接关系",
            inputSchema={
                "type": "object",
                "properties": {
                    "topo_file": {
                        "type": "string",
                        "description": "拓扑文件路径 (如 topo/top.topo)"
                    }
                },
                "required": ["topo_file"]
            }
        ),

        types.Tool(
            name="list-devices",
            description="列出已加载拓扑中的所有设备",
            inputSchema={
                "type": "object",
                "properties": {
                    "filter": {
                        "type": "object",
                        "properties": {
                            "model": {
                                "type": "string",
                                "description": "按型号筛选 (如 S3700, S5700, AR2240)"
                            },
                            "configurable_only": {
                                "type": "boolean",
                                "description": "只显示可配置的设备"
                            }
                        }
                    }
                },
                "required": []
            }
        ),

        types.Tool(
            name="get-topology-info",
            description="获取当前加载的拓扑信息摘要",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),

        # --------------------------------------------------------------------
        # 连接测试工具
        # --------------------------------------------------------------------
        types.Tool(
            name="test-connectivity",
            description="测试设备连通性，支持批量测试所有设备",
            inputSchema={
                "type": "object",
                "properties": {
                    "devices": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "要测试的设备名称列表，为空则测试所有设备"
                    },
                    "method": {
                        "type": "string",
                        "enum": ["telnet", "ssh"],
                        "default": "telnet",
                        "description": "连接方式"
                    },
                    "timeout": {
                        "type": "integer",
                        "default": 5,
                        "description": "连接超时时间(秒)"
                    }
                },
                "required": []
            }
        ),

        # --------------------------------------------------------------------
        # 设备配置工具
        # --------------------------------------------------------------------
        types.Tool(
            name="configure-device-by-name",
            description="通过设备名称配置设备，自动查找连接端口，支持 Telnet 和 SSH",
            inputSchema={
                "type": "object",
                "properties": {
                    "device_name": {
                        "type": "string",
                        "description": "设备名称 (如 AccessSW1, CoreSW1)"
                    },
                    "commands": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "要执行的配置命令列表"
                    },
                    "username": {
                        "type": "string",
                        "description": "登录用户名 (SSH 模式需要)"
                    },
                    "password": {
                        "type": "string",
                        "description": "登录密码 (SSH 模式需要)"
                    },
                    "connection_method": {
                        "type": "string",
                        "enum": ["telnet", "ssh"],
                        "default": "telnet",
                        "description": "连接方式，默认 telnet"
                    },
                    "save_config": {
                        "type": "boolean",
                        "default": True,
                        "description": "是否自动保存配置"
                    }
                },
                "required": ["device_name", "commands"]
            }
        ),

        types.Tool(
            name="show-device-by-name",
            description="通过设备名称执行查询命令",
            inputSchema={
                "type": "object",
                "properties": {
                    "device_name": {
                        "type": "string",
                        "description": "设备名称"
                    },
                    "command": {
                        "type": "string",
                        "description": "查询命令 (如 display version, display interface brief)"
                    },
                    "username": {
                        "type": "string",
                        "description": "登录用户名 (SSH 模式需要)"
                    },
                    "password": {
                        "type": "string",
                        "description": "登录密码 (SSH 模式需要)"
                    },
                    "connection_method": {
                        "type": "string",
                        "enum": ["telnet", "ssh"],
                        "default": "telnet",
                        "description": "连接方式，默认 telnet"
                    }
                },
                "required": ["device_name", "command"]
            }
        ),

        types.Tool(
            name="batch-configure",
            description="批量配置多个设备",
            inputSchema={
                "type": "object",
                "properties": {
                    "devices": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "commands": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                }
                            },
                            "required": ["name", "commands"]
                        },
                        "description": "设备配置列表"
                    },
                    "username": {
                        "type": "string",
                        "description": "登录用户名 (SSH 模式需要)"
                    },
                    "password": {
                        "type": "string",
                        "description": "登录密码 (SSH 模式需要)"
                    },
                    "connection_method": {
                        "type": "string",
                        "enum": ["telnet", "ssh"],
                        "default": "telnet",
                        "description": "连接方式"
                    },
                    "save_config": {
                        "type": "boolean",
                        "default": True,
                        "description": "是否保存配置"
                    }
                },
                "required": ["devices"]
            }
        ),

        # --------------------------------------------------------------------
        # 文件工具
        # --------------------------------------------------------------------
        types.Tool(
            name="save-to-file",
            description="将内容保存到指定文件",
            inputSchema={
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "要保存的内容"
                    },
                    "file_path": {
                        "type": "string",
                        "description": "文件保存路径"
                    }
                },
                "required": ["content", "file_path"]
            }
        ),
    ]


# ============================================================================
# 工具调用处理
# ============================================================================

@server.call_tool()
async def handle_call_tool(
    name: str,
    arguments: dict | None
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """处理工具调用请求"""

    if arguments is None:
        arguments = {}

    try:
        if name == "init-project":
            return await handle_init_project(arguments)
        elif name == "load-topology":
            return await handle_load_topology(arguments)
        elif name == "list-devices":
            return await handle_list_devices(arguments)
        elif name == "get-topology-info":
            return await handle_get_topology_info(arguments)
        elif name == "test-connectivity":
            return await handle_test_connectivity(arguments)
        elif name == "configure-device-by-name":
            return await handle_configure_device_by_name(arguments)
        elif name == "show-device-by-name":
            return await handle_show_device_by_name(arguments)
        elif name == "batch-configure":
            return await handle_batch_configure(arguments)
        elif name == "save-to-file":
            return await handle_save_to_file(arguments)
        else:
            return [types.TextContent(type="text", text=f"错误：未知的工具 {name}")]

    except Exception as e:
        logger.error(f"工具调用错误 {name}: {e}")
        return [types.TextContent(type="text", text=f"执行错误: {str(e)}")]


# ============================================================================
# 工具处理函数
# ============================================================================

async def handle_init_project(arguments: dict) -> list[types.TextContent]:
    """处理 init-project 工具"""
    working_dir = arguments.get("working_dir", str(Path.cwd()))
    auto_load = arguments.get("auto_load", True)

    work_path = Path(working_dir).resolve()

    result = {
        "working_dir": str(work_path),
        "discovered_files": {
            "topo_files": [],
            "cfg_files": [],
            "flash_dirs": []
        },
        "missing_files": [],
        "recommendations": [],
        "topology_loaded": False
    }

    # 更新设备管理器的工作目录
    device_manager.working_dir = work_path
    device_manager.cache_dir = work_path / "data"

    # 扫描 .topo 文件
    topo_files = list(work_path.rglob("*.topo"))
    result["discovered_files"]["topo_files"] = [
        str(f.relative_to(work_path)) for f in topo_files
    ]

    # 扫描 .cfg 配置文件
    cfg_files = list(work_path.rglob("*.cfg"))
    result["discovered_files"]["cfg_files"] = [
        str(f.relative_to(work_path)) for f in cfg_files
    ]

    # 扫描 flash.efz / vrpcfg.zip 目录
    flash_dirs = set()
    for pattern in ["**/flash.efz", "**/vrpcfg.zip"]:
        for f in work_path.rglob(pattern):
            flash_dirs.add(str(f.parent.relative_to(work_path)))
    result["discovered_files"]["flash_dirs"] = list(flash_dirs)

    # 生成建议
    if not topo_files:
        result["missing_files"].append("未找到 .topo 拓扑文件，请上传 eNSP 导出的拓扑文件")
        result["recommendations"].append("请上传您的 eNSP 拓扑文件 (.topo)")
    else:
        result["recommendations"].append(
            f"发现拓扑文件 {topo_files[0].relative_to(work_path)}，建议使用 load-topology 工具加载"
        )

        # 自动加载
        if auto_load and topo_files:
            try:
                device_manager.load_topology(str(topo_files[0]))
                result["topology_loaded"] = True
                result["recommendations"].append(
                    f"已自动加载拓扑，共 {len(device_manager.get_all_devices())} 个设备"
                )
            except Exception as e:
                result["recommendations"].append(f"自动加载失败: {e}")

    # 格式化输出
    output = format_init_project_result(result)
    return [types.TextContent(type="text", text=output)]


def format_init_project_result(result: dict) -> str:
    """格式化 init-project 结果"""
    lines = ["# eNSP 项目初始化报告\n"]

    lines.append(f"**工作目录**: {result['working_dir']}\n")

    # 发现的文件
    discovered = result["discovered_files"]
    lines.append("## 发现的文件\n")

    if discovered["topo_files"]:
        lines.append("**拓扑文件**:")
        for f in discovered["topo_files"]:
            lines.append(f"  - {f}")
        lines.append("")

    if discovered["cfg_files"]:
        lines.append(f"**配置文件**: {len(discovered['cfg_files'])} 个")
        for f in discovered["cfg_files"][:5]:  # 只显示前5个
            lines.append(f"  - {f}")
        if len(discovered["cfg_files"]) > 5:
            lines.append(f"  - ... 还有 {len(discovered['cfg_files']) - 5} 个")
        lines.append("")

    if discovered["flash_dirs"]:
        lines.append(f"**设备 Flash 目录**: {len(discovered['flash_dirs'])} 个\n")

    # 缺失的文件
    if result["missing_files"]:
        lines.append("## 需要上传的文件\n")
        for f in result["missing_files"]:
            lines.append(f"- {f}")
        lines.append("")

    # 建议
    if result["recommendations"]:
        lines.append("## 建议\n")
        for r in result["recommendations"]:
            lines.append(f"- {r}")
        lines.append("")

    # 加载状态
    if result["topology_loaded"]:
        lines.append("✓ 拓扑已加载，可以使用 list-devices 查看设备列表")

    return "\n".join(lines)


async def handle_load_topology(arguments: dict) -> list[types.TextContent]:
    """处理 load-topology 工具"""
    topo_file = arguments.get("topo_file")

    if not topo_file:
        return [types.TextContent(type="text", text="错误：缺少 topo_file 参数")]

    try:
        topology = device_manager.load_topology(topo_file)

        output = f"""# 拓扑加载成功

**源文件**: {topology.source_file}
**版本**: {topology.version}
**设备数量**: {len(topology.devices)}
**可配置设备**: {len(topology.get_configurable_devices())}
**连接数量**: {len(topology.connections)}

## 设备列表

"""
        for device in device_manager.get_device_list_summary():
            output += f"- **{device['name']}** ({device['model']}) - 端口: {device['com_port']}\n"

        output += "\n可以使用 test-connectivity 测试设备连通性"

        return [types.TextContent(type="text", text=output)]

    except Exception as e:
        return [types.TextContent(type="text", text=f"加载拓扑失败: {e}")]


async def handle_list_devices(arguments: dict) -> list[types.TextContent]:
    """处理 list-devices 工具"""
    if not device_manager.is_loaded():
        # 尝试从缓存加载
        device_manager.load_from_cache()

    if not device_manager.is_loaded():
        return [types.TextContent(
            type="text",
            text="未加载拓扑文件，请先使用 load-topology 加载拓扑"
        )]

    filter_opts = arguments.get("filter", {})
    model_filter = filter_opts.get("model")
    configurable_only = filter_opts.get("configurable_only", False)

    if configurable_only:
        devices = device_manager.get_configurable_devices()
    else:
        devices = device_manager.get_all_devices()

    if model_filter:
        devices = [d for d in devices if d.model == model_filter]

    if not devices:
        return [types.TextContent(type="text", text="没有找到匹配的设备")]

    output = f"# 设备列表 (共 {len(devices)} 个)\n\n"
    output += "| 名称 | 型号 | 端口 | 类型 | 可配置 |\n"
    output += "|------|------|------|------|--------|\n"

    for device in devices:
        output += f"| {device.name} | {device.model} | {device.com_port} | {device.device_type.value} | {'✓' if device.is_configurable else '✗'} |\n"

    return [types.TextContent(type="text", text=output)]


async def handle_get_topology_info(arguments: dict) -> list[types.TextContent]:
    """处理 get-topology-info 工具"""
    info = device_manager.get_topology_info()

    if not info["loaded"]:
        return [types.TextContent(type="text", text=info["message"])]

    output = f"""# 拓扑信息

**源文件**: {info['source_file']}
**版本**: {info['version']}
**设备数量**: {info['device_count']}
**可配置设备**: {info['configurable_count']}
**连接数量**: {info['connection_count']}
"""
    return [types.TextContent(type="text", text=output)]


async def handle_test_connectivity(arguments: dict) -> list[types.TextContent]:
    """处理 test-connectivity 工具"""
    if not device_manager.is_loaded():
        device_manager.load_from_cache()

    if not device_manager.is_loaded():
        return [types.TextContent(
            type="text",
            text="未加载拓扑文件，请先使用 load-topology 加载拓扑"
        )]

    device_names = arguments.get("devices", [])
    method_str = arguments.get("method", "telnet")
    timeout = arguments.get("timeout", 5)

    method = ConnectionMethod.TELNET if method_str == "telnet" else ConnectionMethod.SSH

    # 获取要测试的设备
    if device_names:
        devices = []
        for name in device_names:
            device = device_manager.get_device(name)
            if device:
                devices.append(device)
    else:
        devices = device_manager.get_configurable_devices()

    if not devices:
        return [types.TextContent(type="text", text="没有找到要测试的设备")]

    # 执行测试
    results = await connection_manager.batch_test(devices, method, timeout)

    # 统计
    success_count = sum(1 for r in results if r["connectivity"] == "ok")
    failed_count = len(results) - success_count

    output = f"# 连通性测试结果\n\n"
    output += f"**测试方式**: {method_str}\n"
    output += f"**成功**: {success_count} / **失败**: {failed_count}\n\n"
    output += "| 设备 | 型号 | 端口 | 状态 | 响应时间 |\n"
    output += "|------|------|------|------|----------|\n"

    for r in results:
        status = "✓ OK" if r["connectivity"] == "ok" else f"✗ {r.get('error', 'Failed')}"
        output += f"| {r['device']} | {r['model']} | {r['com_port']} | {status} | {r['response_time_ms']}ms |\n"

    return [types.TextContent(type="text", text=output)]


async def handle_configure_device_by_name(arguments: dict) -> list[types.TextContent]:
    """处理 configure-device-by-name 工具"""
    device_name = arguments.get("device_name")
    commands = arguments.get("commands", [])
    username = arguments.get("username", "")
    password = arguments.get("password", "")
    method_str = arguments.get("connection_method", "telnet")
    save_config = arguments.get("save_config", True)

    if not device_name:
        return [types.TextContent(type="text", text="错误：缺少 device_name 参数")]

    if not commands:
        return [types.TextContent(type="text", text="错误：缺少 commands 参数")]

    # 获取设备
    device = device_manager.get_device(device_name)
    if not device:
        return [types.TextContent(
            type="text",
            text=f"设备 '{device_name}' 未找到，请检查设备名称或先加载拓扑"
        )]

    if not device.is_configurable:
        return [types.TextContent(
            type="text",
            text=f"设备 '{device_name}' 不可配置 (可能是 Cloud 设备)"
        )]

    method = ConnectionMethod.TELNET if method_str == "telnet" else ConnectionMethod.SSH

    # 执行配置
    result = await connection_manager.configure_device(
        device=device,
        commands=commands,
        method=method,
        username=username,
        password=password,
        save_config=save_config
    )

    output = f"""# 配置结果

**设备**: {result['device']}
**端口**: {result['com_port']}
**连接方式**: {result['method']}
**状态**: {'✓ 成功' if result['success'] else '✗ 失败'}
**执行命令数**: {result['commands_executed']}
**已保存**: {'✓' if result['saved'] else '✗'}

"""
    if result.get("error"):
        output += f"**错误**: {result['error']}\n\n"

    if result.get("output"):
        output += f"## 输出\n```\n{result['output']}\n```\n"

    return [types.TextContent(type="text", text=output)]


async def handle_show_device_by_name(arguments: dict) -> list[types.TextContent]:
    """处理 show-device-by-name 工具"""
    device_name = arguments.get("device_name")
    command = arguments.get("command")
    username = arguments.get("username", "")
    password = arguments.get("password", "")
    method_str = arguments.get("connection_method", "telnet")

    if not device_name:
        return [types.TextContent(type="text", text="错误：缺少 device_name 参数")]

    if not command:
        return [types.TextContent(type="text", text="错误：缺少 command 参数")]

    # 获取设备
    device = device_manager.get_device(device_name)
    if not device:
        return [types.TextContent(
            type="text",
            text=f"设备 '{device_name}' 未找到"
        )]

    method = ConnectionMethod.TELNET if method_str == "telnet" else ConnectionMethod.SSH

    # 执行查询
    result = await connection_manager.execute_commands(
        device=device,
        commands=[command],
        method=method,
        username=username,
        password=password
    )

    output = f"""# 设备信息查询

**设备**: {result['device']}
**命令**: {command}
**状态**: {'✓ 成功' if result['success'] else '✗ 失败'}

"""
    if result.get("error"):
        output += f"**错误**: {result['error']}\n\n"

    if result.get("output"):
        output += f"## 输出\n```\n{result['output']}\n```\n"

    return [types.TextContent(type="text", text=output)]


async def handle_batch_configure(arguments: dict) -> list[types.TextContent]:
    """处理 batch-configure 工具"""
    devices_config = arguments.get("devices", [])
    username = arguments.get("username", "")
    password = arguments.get("password", "")
    method_str = arguments.get("connection_method", "telnet")
    save_config = arguments.get("save_config", True)

    if not devices_config:
        return [types.TextContent(type="text", text="错误：缺少 devices 参数")]

    method = ConnectionMethod.TELNET if method_str == "telnet" else ConnectionMethod.SSH

    results = []

    for dev_config in devices_config:
        device_name = dev_config.get("name")
        commands = dev_config.get("commands", [])

        device = device_manager.get_device(device_name)
        if not device:
            results.append({
                "device": device_name,
                "success": False,
                "error": "设备未找到"
            })
            continue

        result = await connection_manager.configure_device(
            device=device,
            commands=commands,
            method=method,
            username=username,
            password=password,
            save_config=save_config
        )
        results.append(result)

    # 格式化输出
    output = "# 批量配置结果\n\n"

    success_count = sum(1 for r in results if r.get("success"))
    output += f"**成功**: {success_count} / **失败**: {len(results) - success_count}\n\n"

    output += "| 设备 | 端口 | 状态 | 命令数 | 保存 |\n"
    output += "|------|------|------|--------|------|\n"

    for r in results:
        status = "✓" if r.get("success") else f"✗ {r.get('error', '')}"
        saved = "✓" if r.get("saved") else "✗"
        output += f"| {r['device']} | {r.get('com_port', '-')} | {status} | {r.get('commands_executed', 0)} | {saved} |\n"

    return [types.TextContent(type="text", text=output)]


async def handle_save_to_file(arguments: dict) -> list[types.TextContent]:
    """处理 save-to-file 工具"""
    content = arguments.get("content")
    file_path = arguments.get("file_path")

    if not content or not file_path:
        return [types.TextContent(type="text", text="错误：缺少 content 或 file_path 参数")]

    try:
        path = Path(file_path)
        if not path.is_absolute():
            path = Path.cwd() / path

        # 确保目录存在
        path.parent.mkdir(parents=True, exist_ok=True)

        # 写入文件
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)

        return [types.TextContent(type="text", text=f"文件已保存到: {path}")]

    except Exception as e:
        return [types.TextContent(type="text", text=f"保存文件失败: {e}")]


# ============================================================================
# 主入口
# ============================================================================

async def main():
    """运行 MCP 服务器"""
    logger.info("启动 eNSP MCP Server...")

    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="ensp",
                server_version="0.2.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
