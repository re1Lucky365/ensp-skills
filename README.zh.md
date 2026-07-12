# eNSP-Skills

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-1.1.2+-green.svg)](https://modelcontextprotocol.io/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-仓库-181717?style=flat-square&logo=github)](https://github.com/JWM0203/ensp-skills)
[![Gitee](https://img.shields.io/badge/Gitee-国内镜像-C71D23?style=flat-square&logo=gitee)](https://gitee.com/jwm0302/ensp-skills)
[![小红书](https://img.shields.io/badge/小红书-视频演示-ff2442?style=flat-square&logoColor=white)](https://www.xiaohongshu.com/discovery/item/69e05cfa000000002103814e?source=webshare&xhsshare=pc_web&xsec_token=ABGfU2IK6CVvFQG9rOKgzesU71akwsozeBAoYH4hfJ6k0=&xsec_source=pc_share)

[English](README.md)

**eNSP-Skills** 是一个 eNSP 网工备课贾维斯，基于 Claude Code / MCP 打造。它包含两层能力：

1. **设备自动化核心** —— 一个 MCP Server + Agent Skill，用自然语言发现拓扑、通过 Telnet/SSH 连接，并配置/验证华为路由器、交换机和 WLAN 设备。
2. **[`ensp-lab-authoring/`](ensp-lab-authoring/SKILL.zh.md) 附加 skill** —— 建立在核心能力之上，只给一个**裸 `.topo`（零教程）**，就能自动完成整套备课流程：纸面推断实验设计 → telnet 真机下发 → 验证排障 → 产出教程 `.docx` + 总结 `.md` + 架构图。

## 🎬 视频演示

一句话（"按这个文档完成实验，设备在 eNSP 里打开了"）跑完一个真实的华为 WLAN 实验：读实验文档 → 解析拓扑 → 生成配置脚本 → 远程登录 S3700 / S5700 / AC6005 逐台下发 → AP 通过 DHCP Option 43 跨网段注册上线 → ping 验证全部通过；再一句话，根据 Wireshark 抓包自动写出完整的实验总结报告。

[![点击观看完整演示（3 分钟，实验 06：旁挂式三层组网 + 多 SSID + WPA 安全部署）](docs/demo-poster.jpg)](docs/demo.mp4)

*点击图片观看完整演示视频（约 3 分钟），也可以在 [小红书](https://www.xiaohongshu.com/discovery/item/69e05cfa000000002103814e?source=webshare&xhsshare=pc_web&xsec_token=ABGfU2IK6CVvFQG9rOKgzesU71akwsozeBAoYH4hfJ6k0=&xsec_source=pc_share) 观看：「ensp 网工备课贾维斯——自动化实验 + 教程产出」。*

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
- **附加能力：零教程备课全流程** - 见下方 [`ensp-lab-authoring/`](ensp-lab-authoring/SKILL.zh.md)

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
├── ensp-lab-authoring/            # 附加 skill：零教程全流程备课
│   ├── SKILL.md / SKILL.zh.md     # 英文正本（给 agent）/ 中文镜像（给人）
│   ├── references/                # 六阶段实战手册（拓扑解析、环境预检、
│   │                               #  配置下发、AP 验证、文档生成、KB 归档）
│   ├── scripts/                   # parse_topo.py、telnet_configure.py、make_docx.py 等
│   ├── examples/                  # 一次真实实验的完整演练记录
│   └── templates/                 # 文档模板
├── topo/                          # 拓扑文件目录（示例 .topo）
├── docs/                          # 演示视频与配图（两个 skill 共用）
├── ensp-config.skill.md           # 基础配置 Skill
├── ensp-agent.skill.md            # Agent 自动化工作流 Skill
├── ensp_config.py                 # 独立配置脚本
├── ensp_server.py                 # 独立 MCP Server
├── connect_test.py                # 连接测试脚本
└── README.md / README.zh.md       # 本文件
```

## 快速开始

### 前置要求

- Python 3.10 或更高版本（本项目规则限制在 conda 环境下，需自行删除 skills 内 conda 环境调用的提示词）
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

---

## 附加 skill：eNSP 网工备课全流程

> 完整文档：[`ensp-lab-authoring/SKILL.md`](ensp-lab-authoring/SKILL.md)（英文正本，agent 读）· [`SKILL.zh.md`](ensp-lab-authoring/SKILL.zh.md)（中文镜像）

只给一个裸 `.topo`（**零教程**），这个 skill 就能自己完成：纸面推断实验设计 → telnet 真机下发（复用上面的核心 MCP 工具）→ 验证排障 → 产出教学材料。

```
Phase 1          Phase 2         Phase 3          Phase 4           Phase 5
纸面推断     →   环境预检    →   配置下发     →   验证排障     →    产出文档
(topo XML)       (防火墙、        (telnet 登录     (AP 上线、         (docx + md +
 (vrpcfg.zip)     VBox 僵尸)       设备并保存)      DHCP、ping)        matplotlib 图)
```

**核心亮点**

- **零教程输入** —— 只需要 `.topo`（可选配 `vrpcfg.zip`），先纸面推断出完整实验设计，再碰设备。
- **真机下发，不是纸上谈兵** —— 配置通过 Telnet 真正写进 eNSP 设备，并遵守铁律：每台设备配置后强制验证、强制保存、绝不盲目 `reboot`。
- **对 eNSP 的坑身经百战** —— VirtualBox 僵尸进程清理、AP2050 启动慢 / 重启陷阱、R250D+STA 的 WPA 握手仿真缺陷、跨网段 CAPWAP…… `references/` 就是一本实战故障手册。
- **教学级产出** —— 教程 `.docx`（python-docx 统一排版）、总结 `.md`、matplotlib 架构图。不依赖 cairo，Windows 友好。
- **6 个真实实验验证** —— 敏捷分布式、旁挂式三层组网、多 SSID + WPA、无线漫游等（实验 309、313、315–318）。

**快速开始**

```
“这个 .topo 没有教程，你设计实验、跑一遍，然后出教程 docx 和总结。”
```

或独立使用脚本：

```bash
pip install python-docx matplotlib Pillow
python ensp-lab-authoring/scripts/parse_topo.py path/to/lab.topo -o guide.md
```

**已知限制**

- eNSP 的 R250D+STA 存在 WPA 4-way handshake 仿真缺陷，STA 无法 DHCP —— 数据面验证用静态 IP 兜底
- eNSP 的 AP2050 无法通过 telnet 安全重启 —— skill 只做 save，重启由你在 eNSP 界面手动操作

---

## 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 许可证

本项目采用 MIT 许可证 —— 详见 [LICENSE](LICENSE) 文件

## 致谢

- [华为 eNSP](https://support.huawei.com/enterprise/zh/tool/) - 网络模拟平台
- [Model Context Protocol](https://modelcontextprotocol.io/) - MCP 协议规范
- [Claude Code](https://claude.ai/code) - AI 编程助手

---

**注意**: 本项目仅用于学习和测试目的，请勿在生产环境中使用。
