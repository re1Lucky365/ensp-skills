# Phase 5 — Tutorial docx + summary md + architecture diagram

## Style baseline

Output must match user's existing lab series. Reference files:

| Reference | Purpose |
|-----------|---------|
| `实验03直连式二层组网直接转发部署.docx` | docx tutorial standard (7 chapters) |
| `实验06总结.md` | md summary standard (10 chapters including debug) |

## Tutorial docx skeleton

```
实验 XXX
<subtitle>

一、实验目的与意义
   [engineering significance + 4 application scenarios]

二、实验组网图
   [图1 拓扑图.png]
   [图2 架构示意图.png]

三、网络规划
   3.1 设备清单        [table: model/port/role]
   3.2 VLAN 与 IP 规划 [table: VLAN/usage/gw/subnet]
   3.3 WLAN 业务参数   [table: country/SSID/crypto/etc.]
   3.4 AP 上线与业务流程 [numbered steps]

四、配置步骤
   4.1 AR2          [command block + verification]
   4.2 AR1
   4.3 LSW1
   4.4 AC6005
     4.4.1 VLAN & uplink
     4.4.2 downlink trunk
     4.4.3 DHCP + L3 interfaces
     4.4.4 CAPWAP source
     4.4.5 WLAN template chain
     4.4.6 VAP binding to AP group
   4.5 AP/RU        [auto-online only]

五、验证
   5.1 AC-side displays
   5.2 full-link ping matrix
   5.3 STA business test
   5.4 实验成功截图 [图3]

六、注意事项 [6-8 items]

七、与其他实验对比 [comparison table]
```

### docx generation essentials

Using `python-docx`:

```python
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

# body font
s = doc.styles['Normal']
s.font.name = 'Microsoft YaHei'
s.font.size = Pt(11)

# title (centered, bold)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('实验 XXX'); r.bold = True; r.font.size = Pt(22)

# heading
doc.add_heading('一、实验目的与意义', level=1)

# command block (mono + color)
p = doc.add_paragraph()
r = p.add_run('[AC1]vlan batch 10 101 104')
r.font.name = 'Consolas'; r.font.size = Pt(10)
r.font.color.rgb = RGBColor(0x2B, 0x57, 0x97)

# centered image
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(); r.add_picture('拓扑图.png', width=Cm(16))

# caption
p = doc.add_paragraph('图1：实验组网图')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

# table
t = doc.add_table(rows=3, cols=3)
t.style = 'Light Grid Accent 1'
```

**See `scripts/make_docx.py` `Doc` helper class** — wraps H/P/CMD/TBL/PIC/CAP so writing a new tutorial is fill-in-the-blank.

## Summary md skeleton

```markdown
# 实验 XXX：<full name> — 实验总结

## 一、实验目的与意义
[comparison table (traditional vs this lab)] + [engineering significance] + [application scenarios]

## 二、实验拓扑
[ASCII topology + device list table]

## 三、架构解析 (for novel architectures)
[core concepts + data flow diagram]

## 四、各设备配置详解（逐行分析）
### 4.1 ARX
[command block] + [table: command/effect]
### 4.2 LSW
...
### 4.3 AC (multiple subsections)

## 五、排障过程与坑点
### 坑 1：xxx
**Symptom** / **Root cause** / **Fix**
### 坑 N
...

## 六、验证结果
[command excerpts + key data]

## 七、应用场景细化
### 7.1 <Scenario A>
### 7.N When not to use

## 八、与其他实验的系列关系
[comparison table]

## 九、文档与脚本位置

## 十、结语
```

## Architecture diagram

### SVG source (for later editing)

Template at `templates/arch_svg_template.svg`. Key elements:
- Left-right comparison: traditional AP+AC vs this architecture
- Bottom: data-flow steps (STA → AP → LSW → AC → AR → Internet)
- Each arrow labeled with VLAN/protocol

### SVG → PNG on Windows (do NOT use cairo)

**Don't** use cairosvg or svglib — depends on Windows-missing `libcairo-2.dll`.

**Use matplotlib to draw PNG directly**:

```python
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots(figsize=(14, 8), dpi=130)
# ... see scripts/make_arch_diagram.py (TODO)
```

Pros: zero deps beyond matplotlib itself; Chinese fonts render fine.

## Image embedding strategy

| Image | Source | Location in docx |
|-------|--------|------------------|
| 拓扑图 | eNSP UI screenshot (user exports manually for best quality) | Chapter 2 |
| 架构示意图 | matplotlib-generated | Chapter 2 (below topology) |
| 实验成功截图 | eNSP lit-up screenshot | Chapter 5 verification |
| 命令截图 | optional | not recommended; use text blocks |

## File naming convention

Directory: `<chinese-lab-name>/`
- Tutorial: `实验<N><chinese-lab-name>.docx`
- Summary: `实验<N>总结.md`
- Images: `拓扑图.png`, `架构示意图.png`, `实验成功截图.png`
- SVG source: `架构示意图.svg`

Align with existing series (`实验06总结.md` etc).
