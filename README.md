# eNSP-Skills

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-1.1.2+-green.svg)](https://modelcontextprotocol.io/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-仓库-181717?style=flat-square&logo=github)](https://github.com/JWM0203/ensp-skills)
[![Gitee](https://img.shields.io/badge/Gitee-国内镜像-C71D23?style=flat-square&logo=gitee)](https://gitee.com/jwm0302/ensp-skills)
[![小红书](https://img.shields.io/badge/小红书-视频演示-ff2442?style=flat-square&logoColor=white)](https://www.xiaohongshu.com/discovery/item/69e05cfa000000002103814e?source=webshare&xhsshare=pc_web&xsec_token=ABGfU2IK6CVvFQG9rOKgzesU71akwsozeBAoYH4hfJ6k0=&xsec_source=pc_share)

**eNSP-Skills** 是一个基于 Model Context Protocol (MCP) 的华为网络设备管理工具，用于自动化配置 eNSP 模拟器中的网络设备。

通过 Claude Code 或其他 MCP 客户端，你可以使用自然语言来：
- 自动发现网络拓扑
- 批量配置路由器、交换机
- 部署 OSPF、VLAN 等网络配置
- 验证网络连通性

## 🎬 视频演示

一句话（"按这个文档完成实验，设备在 eNSP 里打开了"）跑完一个真实的华为 WLAN 实验：读实验文档 → 解析拓扑 → 生成配置脚本 → 远程登录 S3700 / S5700 / AC6005 逐台下发 → AP 通过 DHCP Option 43 跨网段注册上线 → ping 验证全部通过；再一句话，根据 Wireshark 抓包自动写出完整的实验总结报告。

[![点击观看完整演示（3 分钟，实验 06：旁挂式三层组网 + 多 SSID + WPA 安全部署）](docs/demo-poster.jpg)](docs/demo.mp4)

*点击图片观看完整演示视频（约 3 分钟），也可以在 [小红书](https://www.xiaohongshu.com/discovery/item/69e05cfa000000002103814e?source=webshare&xhsshare=pc_web&xsec_token=ABGfU2IK6CVvFQG9rOKgzesU71akwsozeBAoYH4hfJ6k0=&xsec_source=pc_share) 观看：「ensp 网工备课贾维斯——自动化实验 + 教程产出」。*

> 想要从一个裸 `.topo` 开始"设计实验 → 真机下发 → 产出教程 docx + 总结 md"的全流程备课自动化，请移步姊妹项目 [ensp-lab-authoring](https://github.com/JWM0203/ensp-lab-authoring)。

## 版本说明

本项目提供两个版本，适配不同的 AI IDE 环境：

| 版本 | 分支 | 适用环境 | 说明 |
|------|------|----------|------|
| **通用版** | [`main`](https://github.com/JWM0203/ensp-skills/tree/main) | Claude Code / 其他 MCP 客户端 | 核心 MCP Server + Agent Skill，适用于所有支持 MCP 的客户端 |
| **Trae 版** | [`for-trae`](https://github.com/JWM0203/ensp-skills/tree/for-trae) | Trae IDE | 在通用版基础上增加 Trae IDE 专用技能定义和自动化脚本集 |

> **快速跳转 Trae 版：** [点击切换到 for-trae 分支](https://github.com/JWM0203/ensp-skills/tree/for-trae)

## 功能特性

- **拓扑自动发现** - 解析 eNSP `.topo` 文件，自动识别设备和连接关系
- **Telnet/SSH 连接** - 支持 Telnet 和 SSH 两种连接方式
- **批量设备配置** - 支持单设备和批量设备配置
- **配置模板** - 提供常用配置的模板和示例
- **MCP 集成** - 完整的 MCP Server 实现，可与 Claude Code 集成
- **Agent Skill** - 提供自动化工作流的 Agent Skill 定义

## 项目结构

```
ensp-skills/
├── ensp/                          # MCP Server 核心代码
│   ├── src/ensp/
│   │   ├── server.py              # MCP Server 主入口
│   │   ├── topo_parser.py         # .topo 文件解析器
│   │   ├── device_manager.py      # 设备管理器
│   │   ├── connection.py          # Telnet/SSH 连接管理
│   │   └── models.py              # 数据模型定义
│   └── pyproject.toml             # Python 项目配置
├── topo/                          # 拓扑文件目录（示例 .topo）
├── docs/                          # 演示视频与配图
├── data/                          # 缓存数据目录
├── ensp-config.skill.md           # 基础配置 Skill
├── ensp-agent.skill.md            # Agent 自动化工作流 Skill
├── ensp_config.py                 # 独立配置脚本
├── ensp_server.py                 # 独立 MCP Server
├── connect_test.py                # 连接测试脚本
└── README.md                      # 本文件
```

## 快速开始

### 前置要求

- Python 3.10 或更高版本（本项目规则限制在conda环境下，需自行删除skills内conda环境调用的提示词）
- eNSP 模拟器（已启动并配置好设备）
- [uv](https://github.com/astral-sh/uv) 或 pip 包管理器

### 安装

```bash
# 克隆仓库（通用版）
git clone https://github.com/JWM0203/ensp-skills.git
cd ensp-skills

# 或克隆 Trae 版
git clone -b for-trae https://github.com/JWM0203/ensp-skills.git
cd ensp-skills

# 安装依赖 (使用 uv)
cd ensp
uv sync

# 或使用 pip
pip install -e .
```

### 配置 MCP 客户端

在 Claude Code 或其他 MCP 客户端中配置：

```json
{
  "mcpServers": {
    "ensp": {
      "command": "uv",
      "args": ["--directory", "path/to/ensp-mcp/ensp", "run", "ensp"],
      "env": {}
    }
  }
}
```

### 基本使用

#### 1. 初始化项目

```
请使用 init-project 工具扫描当前目录
```

#### 2. 加载拓扑文件

```
加载 topo/ 目录下的 .topo 文件，查看有哪些设备
```

#### 3. 测试设备连通性

```
测试所有设备的连通性
```

#### 4. 配置设备

```
配置 R1 的主机名为 Router1，并设置 GE0/0/0 接口 IP 为 192.168.1.1/24
```

## MCP 工具列表

| 工具名称 | 描述 |
|---------|------|
| `init-project` | 初始化项目，扫描拓扑文件和配置文件 |
| `load-topology` | 加载并解析 .topo 拓扑文件 |
| `list-devices` | 列出所有已发现的设备 |
| `get-topology-info` | 获取当前拓扑的摘要信息 |
| `test-connectivity` | 测试设备的 Telnet/SSH 连通性 |
| `configure-device-by-name` | 通过设备名称配置单个设备 |
| `show-device-by-name` | 在设备上执行查询命令 |
| `batch-configure` | 批量配置多个设备 |
| `save-to-file` | 保存配置到文件 |

## 使用示例

### 示例 1：配置路由器网络

```
拓扑: R1 -- R2 -- R3 -- R4

1. 加载拓扑发现 4 台 AR2220 路由器
2. 配置主机名: R1, R2, R3, R4
3. 配置接口 IP 地址
4. 部署 OSPF 路由协议
5. 验证 R1 和 R4 的 Loopback 接口互通
```

### 示例 2：配置交换机 VLAN

```
1. 连接交换机 (端口 2004)
2. 配置主机名为 SW1
3. 创建 VLAN 10-20
4. 配置接口 VLAN 归属
5. 配置 VLANIF 接口 IP
```

### 示例 3：完整网络自动化

使用 `ensp-agent.skill.md` 中定义的 Agent 工作流：

```
Step 1: 拓扑发现 (只读解析 .topo 文件)
    ↓
Step 2: 设备连接 (用户确认端口)
    ↓
Step 3: 配置部署 (应用配置)
    ↓
Step 4: 配置验证 (路由表/配置检查)
```

## 常用配置命令参考

### 接口配置

```python
# 配置接口 IP
interface GigabitEthernet 0/0/0
ip address 192.168.1.1 255.255.255.0
quit

# 配置 Loopback 接口
interface LoopBack 0
ip address 1.1.1.1 255.255.255.255
quit
```

### OSPF 配置

```python
ospf 1
area 0
network 192.168.1.0 0.0.0.255
network 1.1.1.1 0.0.0.0
quit
quit
```

### VLAN 配置

```python
# 批量创建 VLAN
vlan batch 10 to 20

# 配置接口为 Access 模式
interface GigabitEthernet 0/0/1
port link-type access
port default vlan 10
quit

# 配置接口为 Trunk 模式
interface GigabitEthernet 0/0/24
port link-type trunk
port trunk allow-pass vlan 10 20
quit
```

## IP 地址规划建议

```
设备互联地址: 10.0.XY.X/24
  - X, Y 为相邻设备编号
  - 例: R1-R2 连接使用 10.0.12.0/24

Loopback 地址: X.X.X.X/32
  - X 为设备编号
  - 例: R1 使用 1.1.1.1/32
```

## 故障排除

### 连接被拒绝
- 检查 eNSP 设备是否已启动
- 确认端口映射正确 (默认从 2000 开始)

### 命令执行失败
- 检查命令语法是否正确
- 确认设备型号支持的命令集

### 编码问题
- eNSP 使用 GBK 编码
- 脚本已处理编码转换

## 技术栈

- **Python 3.10+** - 核心运行时
- **MCP SDK** - Model Context Protocol 实现
- **Paramiko** - SSH 连接支持
- **Socket** - Telnet 连接支持
- **XML** - .topo 文件解析

## 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 相关项目

- [ensp-lab-authoring](https://github.com/JWM0203/ensp-lab-authoring) - eNSP 备课全流程 skill：只给一个 `.topo`（零教程），自动推断实验设计 → 真机下发 → 验证排障 → 产出教程 docx + 总结 md + 架构图。底层的设备自动化即基于本项目。

## 致谢

- [华为 eNSP](https://support.huawei.com/enterprise/zh/tool/) - 网络模拟平台
- [Model Context Protocol](https://modelcontextprotocol.io/) - MCP 协议规范
- [Claude Code](https://claude.ai/code) - AI 编程助手

---

**注意**: 本项目仅用于学习和测试目的，请勿在生产环境中使用。
