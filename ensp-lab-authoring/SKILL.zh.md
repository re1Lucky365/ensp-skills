---
name: ensp-lab-authoring
description: Full workflow to author an eNSP lab from scratch when only a .topo file exists and no tutorial is provided. Produces deployment guide → real-device dry run → tutorial docx + summary md + diagrams. Trigger when the user hands you only a .topo (optionally with saved vrpcfg.zip) and asks to "design, run, and document" a Huawei WLAN/routing experiment.
---

# eNSP 实验从零到成文 Skill

## 干啥的

用户给一个 eNSP 实验的 `.topo`（可能还有半成品的 `vrpcfg.zip`），要求**不仅把实验跑通，还要产出能直接发布的教程 docx + 实验总结 md + 拓扑与架构图**，本 skill 把整个过程结构化为 5 个阶段，每阶段都有可直接复用的脚本与模板。

## 适用场景

- 拿到的实验只有 `.topo` 文件，没有完整文档
- 配置分散在若干 `vrpcfg.zip` 里（可能仅 AR/LSW 有，AC/AP 空）
- 需要产出**与既有系列实验风格一致**的 docx 教程 + md 总结
- 需要为多台 AP（含敏捷分布式 AD9430+R250D、传统 AP2050、AC6005）做 CAPWAP 上线 + VAP + DHCP 验证

## 五阶段工作流

```
┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Phase 1      │  │ Phase 2      │  │ Phase 3      │  │ Phase 4      │  │ Phase 5      │
│ 预演习       │→ │ 环境预检     │→ │ 真实执行     │→ │ 验证+排障    │→ │ 产出文档     │
│ (纸面推断)   │  │ (开设备)     │  │ (下发配置)   │  │ (CAPWAP/DHCP)│  │ (docx+md+图) │
└──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘
     │                  │                  │                  │                  │
   topo XML            netsh            configure_*.py    display ap all   make_docx.py
   vrpcfg.zip          VBoxManage       [Y/N] 自动化      ping 全链路     SVG→PNG
   → 部署指导.md       → 设备能启动      → 全部 save       → 静态 IP 兜底   → 归档 kb 卡
```

---

## Phase 1：预演习（纸面推断）

**目标**：先不开设备，仅靠 `.topo` + 已保存的 `vrpcfg.cfg` 推断出一份可靠的"部署指导文档"，标出所有**待用户确认事项**。

### 步骤

1. **解析 .topo**（XML 格式，UTF-16 编码）
   - `<devices>` 里 `<dev id name model com_port system_mac>` → 得到 Telnet 端口、MAC
   - `<lines>` 里 `<line srcDeviceID destDeviceID><interfacePair srcIndex tarIndex>` → 得到物理连线
   - `<txttips>` 有实验者的文字标注，但 **经常有矛盾或遗留（比如标题写"隧道转发"但备注说"直接转发"）**，要标记为待确认
2. **解包 vrpcfg.zip**
   ```bash
   unzip <uuid>/vrpcfg.zip -d <uuid>/_extracted/
   ```
   内容是 VRP 格式 `*.cfg`。从已有配置反推：IP 段、VLAN 划分、已固化的静态路由。
3. **推断 IP 规划**：优先匹配 AR 已有的静态路由（动不了的约束），其次采用 `.topo` 标注的网段
4. **输出部署指导 md**：放在实验目录下，含：
   - 拓扑连线表
   - IP / VLAN 规划
   - WLAN 参数表（国家码/SSID/PSK/加密/转发模式）
   - 每设备待下发配置（每条命令加注释）
   - **"待确认事项"章节**（冲突点、业务段选型、AP type-id 等）

**脚本**：`scripts/parse_topo.py` —— 解析 topo 生成 markdown 表格

### 详见 [references/01_topology_parsing.md](references/01_topology_parsing.md)

---

## Phase 2：环境预检（让设备真能开）

**目标**：防止 eNSP 开不起设备。

### 常见拦路虎与修复

1. **Windows 防火墙弹窗 + "由组织管理" 按钮灰**
   ```cmd
   netsh advfirewall set allprofiles state off
   ```
   如果要排查"由组织管理"的根因，查 `HKLM\SOFTWARE\Policies\Microsoft\WindowsFirewall`、`HKLM\SOFTWARE\Policies\Microsoft\Windows Defender` 等。

2. **VirtualBox 有僵尸 VM 或 `locked write` 克隆**
   症状：设备点启动无反应或介质管理器里有黄色警告。
   ```bash
   VBoxManage list vms        # 找 <inaccessible>、名叫"1"的 VM 等
   VBoxManage list hdds       # 找 State=inaccessible 的
   VBoxManage unregistervm "{uuid}" [--delete]
   VBoxManage closemedium disk "{uuid}"
   ```
   运行中的 `AR_Clone_* / WLAN_AC_Clone_*` 若 eNSP 已崩，可用 `controlvm <name> poweroff` 强制关。

3. **AR/AC 启动后 sysname 还是 `<Huawei>`**（vrpcfg 没挂载成功）
   现象：telnet 进去是裸机。直接走 Phase 3 重新下发配置即可，不用深究挂载机制。

**脚本**：`scripts/vbox_cleanup.py` —— 列出僵尸资源并交互式清理

### 详见 [references/02_env_precheck.md](references/02_env_precheck.md)

---

## Phase 3：真实执行（下发配置）

**目标**：通过 Python socket telnet 把配置一条一条送进设备，并正确处理回显。

### 核心代码框架（`scripts/telnet_configure.py`）

```python
import socket, time

def send_cmd(sock, cmd, wait=1.0):
    sock.sendall((cmd + "\n").encode("ascii", errors="ignore"))
    out = read_all(sock, wait)
    # 关键：只处理一次 [Y/N]，避免重复 Y 导致 "Invalid file name"
    if any(k in out for k in ["[Y/N]", "[y/n]", "(y/n)", "Y/N]:"]):
        sock.sendall(b"Y\n")
        out += read_all(sock, 1.0)
    return out
```

### 不可违反的 4 条铁律（来自本项目 CLAUDE.md）

1. **先进 system-view**，完整闭环 `system-view → 配置 → return → save → Y`
2. **遇 [Y/N] 必须 Y**（undo/reset/save 系列）
3. **每条命令必读回显**，严禁连续 send 多条不 read
4. **回显含 `Error/Unrecognized/Incomplete/%` 视为失败**，记录并汇报

### 常见顺序坑

- `dhcp enable` **必须先于**接口下的 `dhcp select interface`，否则 "Please enable DHCP in the global view first"
- `capwap source interface Vlanif X` 中的 X 必须是 AP/RU 的 DHCP 段对应 VLAN
- `ap auth-mode no-auth` 时 AP 会自动进 **default 组**（不是你创建的 ap-group1）；VAP 直接绑 default 组，或改 `mac-auth` + 白名单

### 详见 [references/03_config_deployment.md](references/03_config_deployment.md)

---

## Phase 4：验证 + 排障

**目标**：确认 AP 上线 + VAP 广播 + 全链路连通；遇 STA DHCP 问题时区分"配置错"还是"eNSP bug"。

### 轮询 AP 上线（`scripts/verify_ap_ready.py`）

```python
for i in range(6):
    out = query_ac(port=2001, cmds=["display ap all"])
    if "nor" in out or "normal" in out:
        break
    time.sleep(20)
```

### 验证清单

| 检查项 | 期望 | 命令 |
|------|------|------|
| AP 上线数量 | 全部 nor | `display ap all` |
| VAP 广播 | Status = ON, BSSID ≠ 0 | `display vap ssid <name>` |
| STA 关联 | 出现在列表，VLAN 正确 | `display station ssid <name>` |
| DHCP 分配 | 业务池 Used > 0 | `display ip pool` |
| AC → AP | ping 通 | `ping -c 3 10.23.10.X` |
| AC → Internet | ping 通（经 NAT）| `ping -c 3 8.8.8.8` |

### STA DHCP 拿不到的典型 5 种原因

1. **AC 下联接口没放行业务 VLAN** — eNSP 里即使隧道转发也要在 trunk 放 service-vlan
2. **dhcp enable 没执行** — 接口下的 `dhcp select interface` 不生效
3. **AP 进了 default 组而 VAP 只绑 ap-group1** — VAP 未下发
4. **CAPWAP 源接口 VLAN 错** — AP 找不到 AC
5. **eNSP R250D/STA WPA 握手仿真缺陷** — 真实设备无此问题，静态 IP 兜底验证

### 详见 [references/04_ap_ru_verification.md](references/04_ap_ru_verification.md)

---

## Phase 5：产出文档

**目标**：按既有实验系列的风格（对齐 `实验03直连式二层组网直接转发部署.docx` 与 `实验06总结.md`）产出新实验的教程 + 总结。

### 风格契约

| 文档类型 | 结构 | 风格要点 |
|---------|------|---------|
| 教程 docx | 一、实验目的与意义 / 二、实验组网图 / 三、网络规划 / 四、配置步骤 / 五、验证 / 六、注意事项 / 七、与其他实验对比 | 命令以 `[设备名]命令` 形式逐行列出；关键点后跟"验证：..."提示 |
| 总结 md | 一、实验目的与意义（对比表）/ 二、拓扑 / 三、架构解析 / 四、配置逐行分析 / 五、排障过程与坑点 / 六、验证结果 / 七、应用场景 / 八、与其他实验对比 | 每条命令后跟作用表格；把踩坑过程写进来，注明**哪些是 eNSP 模拟器 bug** |

### 图的制作

- **拓扑图**：直接用 eNSP 的截图（用户手动导出最清晰）
- **架构示意图**：SVG 源 + matplotlib 转 PNG（Windows 下 cairo 装起来麻烦，用 matplotlib 兜底）
- **实验成功截图**：拓扑 + 设备亮灯状态的 eNSP 截图

### 脚本

- `scripts/make_docx.py` — 通过 python-docx 生成标准结构 docx（支持插图、表格、命令块）
- `templates/summary_md_template.md` — md 总结骨架
- `scripts/make_arch_svg.py` — 架构示意图 SVG 生成器（含隧道转发数据流模板）

### 详见 [references/05_doc_generation.md](references/05_doc_generation.md)

---

## Phase 6：归档到个人知识库（可选但推荐）

**目标**：让未来的 agent 能通过 `index.md` 或 tag 搜索找到本次实验，避免重复踩坑。

### 三样东西要更新

1. **新建 skill/project 卡片**（路径：`个人知识库/skills/<name>.md` 或 `projects/<name>.md`）
2. **追加 `index.md`** 相应分类下一行
3. **追加 `log.md`**：`## [YYYY-MM-DD] archive | <name> — <一句话摘要>`

### 卡片模板见 [references/06_kb_archive.md](references/06_kb_archive.md) + [templates/kb_card_template.md](templates/kb_card_template.md)

---

## 使用触发

用户说以下类似话时触发：
- "这个 .topo 你能不能帮我做实验 + 出文档"
- "实验 XXX 没有教程，你按 .topo 推一下"
- "给我按这个拓扑出教程 docx 和总结 md"

**不触发**：
- 用户已经有完整 docx 教程只要跑实验 → 走 `ensp-skills` 的普通配置流程即可
- 只要解析拓扑不做实验 → 直接用 `scripts/parse_topo.py`

---

## 依赖

- Python 3.x（用户路径：`C:/ProgramData/miniconda3/python.exe`）
- `python-docx` / `matplotlib` / `Pillow`
- eNSP + VirtualBox（测试用）
- 基础库：`socket` / `zipfile` / `xml.etree.ElementTree`

## 示例输出

参见 [examples/lab309_walkthrough.md](examples/lab309_walkthrough.md)：本 skill 的第一次完整演练，从 `.topo` 到三份成品（部署指导 / docx 教程 / md 总结）。

## 关联卡片

- `[[ensp-skills]]` — 本 skill 站在 eNSP 基础自动化之上，专注于"无教程场景下的完整产出"
- `[[courseware-template]]` — 教案/教材类的文档生成 skill
