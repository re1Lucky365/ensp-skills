# Phase 6 — 归档到个人知识库

## 用户的 kb 结构（`<你的 kb 目录>`，例如 `~/个人知识库`）

```
个人知识库/
├── CLAUDE.md              ← 机器可读规范（retrieval protocol）
├── index.md               ← 索引（每次加卡片要追加一行）
├── log.md                 ← 归档时间线（追加一行）
├── skills/                ← skill 卡片（单 md 文件）
├── projects/              ← 项目卡片
├── retrospectives/        ← 经验卡（适合"本次踩了哪些坑"类内容）
├── improvements/          ← 待改进建议
├── attachments/           ← 卡片引用的图片
├── templates/             ← 卡片模板（skill.md / project.md / retrospective.md）
└── raw/                   ← 未定案的孵化器（优先走 claude项目合集/）
```

## 把本 skill 本身归档进 kb

本 skill 的目标位置：

- 代码：`<本仓库>/ensp-lab-authoring/`
- kb 卡：`<你的 kb 目录>/skills/ensp-lab-authoring.md`

### skill 卡片模板

直接抄 `个人知识库/templates/skill.md`，填空：

```markdown
---
name: ensp-lab-authoring
name_zh: eNSP 实验从零到成文
status: working
type: skill
skill_type: standalone
location: collection
path: ensp-skills/ensp-lab-authoring
tags: [ensp, network, huawei, automation, documentation, docx, kb]
last_verified: 2026-04-22
reusable: [telnet_configure, parse_topo, make_docx, vbox_cleanup]
---

> 📂 [在资源管理器打开 skill](file:///<你的绝对路径>/ensp-skills/ensp-lab-authoring) ｜ 路径：`ensp-skills/ensp-lab-authoring`

## 干啥的

对没有教程的 eNSP 实验（只有 `.topo`），从**预演习 → 环境预检 → 真实实验 → 验证排障 → 出教程 docx + 总结 md + 架构图**全流程自动化。首次验证：实验 309（敏捷分布式 WLAN）。

## 怎么调用

- 用户触发短语："这个 .topo 你能不能帮我做实验 + 出文档"、"帮我按拓扑出教程"
- 进入后按 `SKILL.md` 五阶段执行
- 脚本：`scripts/parse_topo.py`（拓扑解析）、`scripts/telnet_configure.py`（配置下发）、`scripts/make_docx.py`（文档生成）

## 依赖

- Python 3.13+，`python-docx`，`matplotlib`，`Pillow`
- eNSP + VirtualBox
- Windows（部分脚本用 VBoxManage.exe 路径）

## 输入 / 输出

- 输入：`.topo` XML + 可选 `vrpcfg.zip`
- 输出：部署指导 md、真实配置后的设备、教程 docx、总结 md、架构图 PNG/SVG

## 已知问题

- eNSP 对 R250D + 内置 STA 的 WPA 4-way handshake 有仿真缺陷，STA 无法拿 DHCP。兜底：静态 IP 验证。
- Windows 下装 cairo 麻烦，**弃用 cairosvg/svglib**，改用 matplotlib 直出 PNG。

## 关联

- `[[ensp-skills]]` — 底层自动化（telnet + 配置下发），本 skill 站在它之上
- `[[courseware-template]]` — docx 文档生成风格契约
- `[[retro_lab_309_ensp_bugs_20260422]]`（建议创建）— 本 skill 首次验证时遇到的 eNSP 模拟器缺陷经验
```

## 如何更新 index.md

在 `index.md` 的 `## Skills` 下的 `### Ops / Network` 区块追加一行：

```markdown
- [ensp-lab-authoring](skills/ensp-lab-authoring.md) — working · ensp, documentation · 无教程 eNSP 实验全流程（预演习→真实→出 docx+md+图）
```

## 如何更新 log.md

追加一行：

```markdown
## [2026-04-22] archive | ensp-lab-authoring — 无教程 eNSP 实验全流程 skill，基于实验 309 验证
```

## 可选：同步创建 retrospective 卡

如果本次实验有值得留档的坑（比如 eNSP R250D WPA 缺陷），单独建一张 retrospective 卡：

```
个人知识库/retrospectives/retro_lab_309_ensp_bugs_20260422.md
```

内容聚焦"**踩了什么坑 + 教训 + 可复用模式**"，不重复 skill 本身的使用说明。

对本次实验来说，值得记档的坑：
1. eNSP 隧道转发需要业务 VLAN 也 trunk 放行（仿真差异）
2. R250D + STA 的 WPA 握手仿真缺陷（模拟器 bug）
3. VBox 僵尸克隆清理（通用运维问题）

## 一键归档脚本

见 `scripts/archive_to_kb.py`，做这些事：

1. 把 skill 代码路径的 basename 作为 `name`
2. 从 `SKILL.md` frontmatter 提取 `description` → 填入卡片的 `## 干啥的` 顶部
3. 生成 skill 卡片到 `个人知识库/skills/<name>.md`
4. 在 `index.md` 追加索引行
5. 在 `log.md` 追加归档记录

使用：

```bash
python scripts/archive_to_kb.py --skill-dir "/path/to/ensp-skills/ensp-lab-authoring" \
    --kb-dir "/path/to/your-personal-kb" \
    --category "Ops / Network"
```
