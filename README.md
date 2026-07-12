# eNSP-Skills

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-1.1.2+-green.svg)](https://modelcontextprotocol.io/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-repo-181717?style=flat-square&logo=github)](https://github.com/JWM0203/ensp-skills)
[![Gitee](https://img.shields.io/badge/Gitee-China%20mirror-C71D23?style=flat-square&logo=gitee)](https://gitee.com/jwm0302/ensp-skills)
[![小红书](https://img.shields.io/badge/小红书-video%20demo-ff2442?style=flat-square&logoColor=white)](https://www.xiaohongshu.com/discovery/item/69e05cfa000000002103814e?source=webshare&xhsshare=pc_web&xsec_token=ABGfU2IK6CVvFQG9rOKgzesU71akwsozeBAoYH4hfJ6k0=&xsec_source=pc_share)

[简体中文](README.zh.md)

**eNSP-Skills** is a lesson-prep "Jarvis" for Huawei network labs, built as Claude Code / MCP skills on top of the eNSP simulator. It bundles two layers:

1. **Device automation core** — an MCP server + Agent Skill that discovers topology, connects over Telnet/SSH, and configures/verifies Huawei routers, switches and WLAN devices in natural language.
2. **[`ensp-lab-authoring/`](ensp-lab-authoring/SKILL.md) add-on skill** — built on top of the core, it takes a **bare `.topo` with no tutorial at all** and runs the whole lesson-prep pipeline: infer the lab design on paper → deploy for real over Telnet → verify and debug → produce a tutorial `.docx` + summary `.md` + architecture diagrams.

## 🎬 Video demo

One prompt runs a full Huawei WLAN lab end to end: read the lab doc → parse the topology → generate config scripts → telnet into S3700 / S5700 / AC6005 one by one → APs register across subnets via DHCP Option 43 → ping verification passes; a second prompt turns a Wireshark capture into a complete lab report.

[![Watch the 3-minute demo (Lab 06: bypass 3-layer networking + multi-SSID + WPA security)](docs/demo-poster.jpg)](docs/demo.mp4)

*Click the image to watch the full demo (~3 min), or watch it on [Xiaohongshu](https://www.xiaohongshu.com/discovery/item/69e05cfa000000002103814e?source=webshare&xhsshare=pc_web&xsec_token=ABGfU2IK6CVvFQG9rOKgzesU71akwsozeBAoYH4hfJ6k0=&xsec_source=pc_share): "eNSP lesson-prep Jarvis — automated lab + tutorial output".*

## Versions

Two branches for different AI IDE environments:

| Version | Branch | Environment | Notes |
|------|------|----------|------|
| **General** | [`main`](https://github.com/JWM0203/ensp-skills/tree/main) | Claude Code / any MCP client | Core MCP Server + Agent Skill(s), works with any MCP-capable client |
| **Trae** | [`for-trae`](https://github.com/JWM0203/ensp-skills/tree/for-trae) | Trae IDE | General version plus Trae-specific skill definitions and automation scripts |

> **Jump to the Trae branch:** [switch to `for-trae`](https://github.com/JWM0203/ensp-skills/tree/for-trae)

## Features

- **Topology auto-discovery** — parses eNSP `.topo` files and identifies devices and links
- **Telnet/SSH connectivity** — either transport supported
- **Batch device configuration** — single-device or bulk
- **Config templates** — ready-made templates for common configs
- **MCP integration** — a full MCP Server implementation, works with Claude Code
- **Agent Skill** — declarative workflow definitions for automated lab runs
- **Add-on: zero-tutorial lab authoring** — see [`ensp-lab-authoring/`](ensp-lab-authoring/SKILL.md) below

## Project structure

```
ensp-skills/
├── ensp/                          # MCP Server core
│   ├── src/ensp/
│   │   ├── server.py              # MCP Server entry point
│   │   ├── topo_parser.py         # .topo file parser
│   │   ├── device_manager.py      # device manager
│   │   ├── connection.py          # Telnet/SSH connection handling
│   │   └── models.py              # data models
│   └── pyproject.toml
├── ensp-lab-authoring/            # Add-on skill: zero-tutorial full pipeline
│   ├── SKILL.md / SKILL.zh.md     # canonical (EN) / mirror (ZH)
│   ├── references/                # 6-phase field manual (topo parsing, precheck,
│   │                               #  deployment, AP verification, doc generation, KB archive)
│   ├── scripts/                   # parse_topo.py, telnet_configure.py, make_docx.py, …
│   ├── examples/                  # full walkthrough of a real lab run
│   └── templates/                 # doc templates
├── topo/                          # example .topo files
├── docs/                          # demo video + poster (shared by both skills)
├── ensp-config.skill.md           # basic config Skill
├── ensp-agent.skill.md            # Agent automation workflow Skill
├── ensp_config.py                 # standalone config script
├── ensp_server.py                 # standalone MCP Server
├── connect_test.py                # connectivity test script
└── README.md / README.zh.md       # this file
```

## Quick start

### Requirements

- Python 3.10+ (this project's rules assume a conda environment — remove the conda-activation prompts inside the skills if you don't use one)
- eNSP simulator running with devices already placed
- [uv](https://github.com/astral-sh/uv) or pip

### Install

```bash
# clone (general version)
git clone https://github.com/JWM0203/ensp-skills.git
cd ensp-skills

# or the Trae version
git clone -b for-trae https://github.com/JWM0203/ensp-skills.git
cd ensp-skills

# install deps (uv)
cd ensp
uv sync

# or pip
pip install -e .
```

### Configure your MCP client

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

### Basic usage

#### 1. Initialize the project

```
Use the init-project tool to scan the current directory
```

#### 2. Load a topology file

```
Load the .topo file under topo/ and show me the devices
```

#### 3. Test device connectivity

```
Test connectivity for all devices
```

#### 4. Configure a device

```
Set R1's hostname to Router1 and configure GE0/0/0 with IP 192.168.1.1/24
```

## MCP tools

| Tool | Description |
|---------|------|
| `init-project` | Initialize the project, scan topology and config files |
| `load-topology` | Load and parse a `.topo` file |
| `list-devices` | List all discovered devices |
| `get-topology-info` | Get a summary of the current topology |
| `test-connectivity` | Test Telnet/SSH reachability |
| `configure-device-by-name` | Configure a single device by name |
| `show-device-by-name` | Run a query command on a device |
| `batch-configure` | Configure multiple devices in one call |
| `save-to-file` | Save configuration to a file |

## Usage examples

### Example 1: router network

```
Topology: R1 -- R2 -- R3 -- R4

1. Load the topology, discover 4x AR2220 routers
2. Set hostnames: R1, R2, R3, R4
3. Configure interface IPs
4. Deploy OSPF
5. Verify R1 and R4 Loopback reachability
```

### Example 2: switch VLANs

```
1. Connect to the switch (port 2004)
2. Set hostname to SW1
3. Create VLAN 10-20
4. Assign interfaces to VLANs
5. Configure VLANIF interface IPs
```

### Example 3: full network automation

Using the Agent workflow defined in `ensp-agent.skill.md`:

```
Step 1: Topology discovery (read-only .topo parsing)
    ↓
Step 2: Device connection (user confirms ports)
    ↓
Step 3: Config deployment (apply configuration)
    ↓
Step 4: Config verification (routing table / config check)
```

## Common config command reference

### Interface configuration

```python
# configure interface IP
interface GigabitEthernet 0/0/0
ip address 192.168.1.1 255.255.255.0
quit

# configure Loopback
interface LoopBack 0
ip address 1.1.1.1 255.255.255.255
quit
```

### OSPF

```python
ospf 1
area 0
network 192.168.1.0 0.0.0.255
network 1.1.1.1 0.0.0.0
quit
quit
```

### VLAN

```python
# batch-create VLANs
vlan batch 10 to 20

# access mode
interface GigabitEthernet 0/0/1
port link-type access
port default vlan 10
quit

# trunk mode
interface GigabitEthernet 0/0/24
port link-type trunk
port trunk allow-pass vlan 10 20
quit
```

## IP addressing suggestions

```
Inter-device links: 10.0.XY.X/24
  - X, Y are the two adjacent device numbers
  - e.g. R1-R2 uses 10.0.12.0/24

Loopback: X.X.X.X/32
  - X is the device number
  - e.g. R1 uses 1.1.1.1/32
```

## Troubleshooting

### Connection refused
- Check the eNSP device is running
- Confirm the port mapping (default starts at 2000)

### Command execution fails
- Check command syntax
- Confirm the device model supports the command set

### Encoding issues
- eNSP uses GBK encoding
- The scripts already handle the conversion

## Tech stack

- **Python 3.10+** — runtime
- **MCP SDK** — Model Context Protocol implementation
- **Paramiko** — SSH support
- **Socket** — Telnet support
- **XML** — `.topo` parsing

---

## Add-on skill: eNSP Lab Authoring

> Full docs: [`ensp-lab-authoring/SKILL.md`](ensp-lab-authoring/SKILL.md) (canonical, English, agent-readable) · [`SKILL.zh.md`](ensp-lab-authoring/SKILL.zh.md) (Chinese mirror)

Hand it a bare `.topo` with **no tutorial at all**, and this skill designs the lab on paper, deploys the config to real simulated devices over Telnet (reusing the core MCP tools above), verifies and debugs the result, then writes the teaching materials for you.

```
Phase 1          Phase 2         Phase 3          Phase 4           Phase 5
Paper recon  →   Env precheck →  Deploy config →  Verify + debug →  Produce docs
(topo XML)       (firewall,      (telnet to       (AP online,       (docx + md +
 (vrpcfg.zip)     VBox zombies)   device, save)    DHCP, ping)       matplotlib png)
```

**Highlights**

- **Zero-tutorial input** — a `.topo` (optionally with saved `vrpcfg.zip`) is all it needs; the lab design is inferred on paper *before* any device is touched.
- **Real deployment, not dry-run** — configs go to live eNSP devices over Telnet, with hard safety rules (mandatory verification after every device, mandatory save, no blind `reboot`).
- **Battle-tested against eNSP quirks** — VirtualBox zombie cleanup, AP2050 slow-boot / reboot traps, the R250D+STA WPA-handshake simulator bug, cross-subnet CAPWAP… `references/` is a field manual of failure modes and fixes.
- **Teaching-grade output** — tutorial `.docx` (python-docx, consistent styling), summary `.md`, and matplotlib architecture diagrams. No cairo dependency, Windows-friendly.
- **Validated on 6 real labs** — WLAN agile-distributed, bypass 3-layer networking, multi-SSID + WPA, roaming and more (labs 309, 313, 315–318).

**Quickstart**

```
"This .topo has no tutorial — design the lab, run it, and produce the docx + summary."
```

or standalone:

```bash
pip install python-docx matplotlib Pillow
python ensp-lab-authoring/scripts/parse_topo.py path/to/lab.topo -o guide.md
```

**Known limits**

- eNSP R250D+STA has a simulator WPA-handshake bug; STA can't DHCP — use static IP for data-plane verification
- eNSP AP2050 cannot be safely rebooted over Telnet — the skill saves config and asks you to reboot in the eNSP GUI

---

## Contributing

Issues and Pull Requests are welcome!

1. Fork this repo
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

MIT — see [LICENSE](LICENSE).

## Acknowledgements

- [Huawei eNSP](https://support.huawei.com/enterprise/zh/tool/) — the network simulation platform
- [Model Context Protocol](https://modelcontextprotocol.io/) — the MCP spec
- [Claude Code](https://claude.ai/code) — the AI coding assistant this was built with

---

**Note**: this project is for learning and testing purposes only — do not use it in production.
