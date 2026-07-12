# Phase 5 — 教程 docx + 总结 md + 架构图

## 风格参考基准

产出的 docx 和 md 必须对齐用户既有系列，参考：

| 基准文件 | 说明 |
|---------|------|
| `实验03直连式二层组网直接转发部署.docx` | docx 教程的标准风格（一~七章） |
| `实验06总结.md` | md 总结的标准风格（10 章，含排障） |

## docx 教程骨架

```
实验 XXX
<副标题：配置 ...>

一、实验目的与意义
   [含工程意义 + 应用场景 4 条]

二、实验组网图
   [图1 拓扑图.png]
   [图2 架构示意图.png]

三、网络规划
   3.1 设备清单          [表：型号/端口/角色]
   3.2 VLAN 与 IP 规划   [表：VLAN/用途/网关/网段]
   3.3 WLAN 业务参数     [表：国家码/SSID/加密等]
   3.4 AP 上线与业务流程 [文字流程]

四、配置步骤
   4.1 AR2 配置          [命令块 + 验证]
   4.2 AR1 配置
   4.3 LSW1 配置
   4.4 AC6005 核心配置
     4.4.1 VLAN 与上联
     4.4.2 下联 Trunk
     4.4.3 DHCP + 三层接口
     4.4.4 CAPWAP 源接口
     4.4.5 WLAN 模板链
     4.4.6 VAP 绑定 AP 组
   4.5 AP/RU            [说明自动上线即可]

五、验证
   5.1 AC 上的 display   [命令清单]
   5.2 全链路 ping       [表]
   5.3 STA 业务测试
   5.4 实验成功截图       [图3]

六、注意事项              [6~8 条]

七、与其他实验对比         [表]
```

### docx 生成代码要点

使用 `python-docx`：

```python
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

# 正文默认字体
style = doc.styles['Normal']
style.font.name = 'Microsoft YaHei'
style.font.size = Pt(11)

# 标题
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('实验 XXX'); r.bold = True; r.font.size = Pt(22)

# 一级标题
doc.add_heading('一、实验目的与意义', level=1)

# 命令块（等宽字体）
p = doc.add_paragraph()
r = p.add_run('[AC1]vlan batch 10 101 104')
r.font.name = 'Consolas'; r.font.size = Pt(10)
r.font.color.rgb = RGBColor(0x2B, 0x57, 0x97)

# 插图（居中）
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(); r.add_picture('拓扑图.png', width=Cm(16))

# 图题
p = doc.add_paragraph('图1：实验组网图')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

# 表格
t = doc.add_table(rows=3, cols=3)
t.style = 'Light Grid Accent 1'
```

**见 `scripts/make_docx.py` 里 `Doc` 辅助类**：对 `H / P / CMD / TBL / PIC / CAP` 做了包装，写脚本像填空一样简单。

## md 总结骨架

```markdown
# 实验 XXX：<全名> — 实验总结

## 一、实验目的与意义
[对比表 (传统 vs 本实验)] + [工程意义] + [应用场景]

## 二、实验拓扑
[ASCII 拓扑 + 设备清单表]

## 三、架构解析（针对特殊架构，如敏捷分布式）
[核心概念 + 数据流图]

## 四、各设备配置详解（逐行分析）
### 4.1 ARX
[命令块] + [表：命令/作用]
### 4.2 LSW
...
### 4.3 AC
(分多个小节)

## 五、排障过程与坑点
### 坑 1：xxx
**症状**...
**根因**...
**修复**...
### 坑 2~N
...

## 六、验证结果
[命令截取 + 关键数据]

## 七、应用场景细化
### 7.1 <场景A>
### 7.2 <场景B>
### 7.N 何时不建议用

## 八、与其他实验的系列关系
[对比表]

## 九、文档与脚本位置

## 十、结语
```

## 架构示意图的制作

### SVG 源（便于后续修改）

放在 skill 的 `templates/arch_svg_template.svg`（见对应文件）。关键元素：

- 左右对比：传统 AP+AC vs 本实验架构
- 下半部：数据流步骤图（STA → AP → LSW → AC → AR → Internet）
- 每段箭头配 VLAN/协议标签

### SVG → PNG（Windows 下不要装 cairo）

**不要**用 cairosvg 或 svglib → 依赖 Windows 没有的 `libcairo-2.dll`。

**用 matplotlib 直接画 PNG**：

```python
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots(figsize=(14, 8), dpi=130)
# ... 见 scripts/make_arch_diagram.py
```

优点：零依赖（除了 matplotlib 本身），所有字体中文正常。

## 图片嵌入策略

| 图 | 来源 | 嵌入位置 |
|---|------|---------|
| 拓扑图 | eNSP 界面截图 | 二章"实验组网图" |
| 架构示意图 | matplotlib 生成 | 二章（拓扑图下方）|
| 实验成功截图 | eNSP 亮灯截图 | 五章"验证" |
| 命令截图 | 可选 | 不推荐，用文字命令块即可 |

## 文件命名规范

目录：`<中文实验名>/`  
- 教程：`实验<号><中文实验名>.docx`
- 总结：`实验<号>总结.md`
- 图片：`拓扑图.png`、`架构示意图.png`、`实验成功截图.png`
- 架构 SVG 源：`架构示意图.svg`

与既有系列保持一致（`实验06总结.md` 等）。
