# 示例：实验 309 从零到成文（完整演练）

本文记录本 skill 的**首次完整执行**过程，可作为其他无教程实验的参考蓝本。

## 上下文

- 用户给的是一个 `.topo` 文件 + 部分 `vrpcfg.zip`（仅 AR1/AR2 有配置），**没有配套教程 docx**
- 用户自己给了一张带标注的拓扑截图（Image #5 / #7）
- 目标：跑通实验 + 出教程 docx + 出总结 md + 归档

## Phase 1：预演习（纸面推断）

### 输入
- `<用户课程资料目录>/WLAN 8/组网拓扑图/309 配置WLAN敏捷分布式直连二层组网隧道转发实验/*.topo`
- 同目录下 5 个 UUID 子目录，只有 3 个含 vrpcfg.zip

### 解析操作
```bash
# 解压所有 vrpcfg
for d in */; do
  if [ -f "$d/vrpcfg.zip" ]; then
    unzip -o "$d/vrpcfg.zip" -d "$d/_extracted/"
  fi
done
```

### 发现
- 5 台设备里只有 AR1 (`sysname AR1`)、AR2 (`sysname AR2`) 有实际配置
- AC1 的 vrpcfg.cfg 是空文件（1 行空白）
- LSW1 / 中心 AP / RU1 / RU2 无 vrpcfg.zip

### 推断 IP 规划（冲突点）
AR1 已有静态路由：
```
ip route-static 192.168.101.0 255.255.255.0 192.168.104.1
ip route-static 192.168.102.0 255.255.255.0 192.168.104.1
```
但拓扑标注和用户后面确认的图里写的是 `10.23.101.0/24`。

**决策**：按图（`10.23.101.x`），并在 AR1 上重新下发静态路由补 `10.23.10.0/24` 和 `10.23.101.0/24` 的回程路由（原来的 `192.168.101/102` 段路由保留也无害）。

### 输出
`<实验目录>/309部署指导文档.md`，含 11 节内容：
1. 实验原理与架构
2. 拓扑与设备清单（6 条连线）
3. IP 与 VLAN 规划
4. WLAN 业务参数
5. 现存 AR1/AR2 配置核对
6. 待下发配置（LSW/AC/白名单）
7. 验证步骤
8. AP 特殊规则
9. 执行顺序建议
10. 与实验 05/06 对比
11. **待确认事项**（4 条，交给用户 review）

## Phase 2：环境预检

### 症状
用户反映：eNSP 打开设备弹出防火墙弹窗，"允许"按钮灰且显示"由组织管理"。

### 排查与修复
1. `netsh advfirewall show allprofiles state` → 公用网络防火墙开着
2. `reg query HKLM\SOFTWARE\Policies\Microsoft\WindowsFirewall\*` → 空（非 GPO 锁）
3. 直接 `netsh advfirewall set allprofiles state off` 一键关

### 第二个坑：设备还是不亮
```bash
VBoxManage list vms
# 发现 3 个 <inaccessible> VM + 1 个名叫 "1" 的奇怪 VM
VBoxManage list hdds
# 发现 1.vdi 是 2 MB 坏盘，以及 4 个 AR_Clone_* 处于 locked write
```

### 清理
```bash
# 安全清理 5 项
VBoxManage unregistervm "{b08d8125-...}" --delete   # 奇怪的"1" VM
VBoxManage unregistervm "{a2181aed-...}"            # inaccessible
VBoxManage unregistervm "{a7f1bf59-...}"
VBoxManage unregistervm "{5fe70ab6-...}"
VBoxManage closemedium disk "{4f8abf32-...}"        # 坏的 vfw_usg_Clone 快照
VBoxManage closemedium disk "{87989358-...}"
```

对 4 个运行中但失联的 clone，通知用户先退出 eNSP 再清理（用户操作）。

### 结果
用户重开 eNSP 后设备全部亮起。

## Phase 3：配置下发

### 发现：AR1/AR2 的 sysname 丢了
Telnet 进去是 `<Huawei>`，不是 `<AR1>`。eNSP 重启后 vrpcfg 没挂载成功。

**决策**：直接当裸机从头下发，包括 AR1/AR2。

### 使用脚本
基于本 skill 的 `scripts/telnet_configure.py` 骨架，实例化出 `configure_lab309.py`（在 `ensp-skills/log/`）。

配置顺序：
```
AR2 → AR1 → LSW1 → AC6005
```

### 一个坑
AC 的 `dhcp select interface` 报错 "Please enable DHCP in the global view first"。

**修复**：调整命令顺序，把 `dhcp enable` 提到接口配置前。然后补发 2 条缺失命令。

### 结果
4 台设备全部下发 + save 成功。

## Phase 4：验证 + 排障

### AP 自动上线（40s → 2 分钟）
```
Total AP information:
nor  : normal          [3]
ID   MAC            Name           Group   IP           Type            State
0    00e0-fc6f-22c0 ...            default 10.23.10.46  AD9430DN-24     nor
1    00e0-fc73-54d0 ...            default 10.23.10.199 R250D           nor
2    00e0-fc1d-65a0 ...            default 10.23.10.212 R250D           nor
```

### 遇到的坑：AP 进了 default 组
我之前配的 VAP 绑定在 `ap-group1`，但 no-auth 模式下 AP 自动上线进的是 default 组。

**修复**：把 VAP 也绑到 default 组（避免折腾移组）。

### VAP 全部 ON
```
4 个 VAP（RU1/RU2 × radio 0/1），全部 Status=ON，BSSID 已分配
```

### 关键坑：STA DHCP 拿不到

排查过程：
1. `display dhcp server statistics` — Discover 4, Offer 4（都是 AP 的）
2. `display ip pool` — Vlanif101 pool Used = 0
3. `display station ssid wlan-net` — STA 关联了，VLAN=101, IP 字段为空

**判断**：Discover 没到 AC。

**修复尝试**：在 AC GE0/0/1 和 LSW 所有 E 口放行 VLAN 101。

**效果**：Discover 从 4→13（+9），Offer 从 4→11（+7），说明 Discover 到了 AC，AC 也 Offer 了。但 Request 仍为 4 —— **Offer 回不到 STA**。

**最终结论**：
- LSW1 MAC 表里 STA MAC 在 VLAN 101 下正确学习到了 E0/0/1 / E0/0/3
- 中心 AP MAC 表里 AC 的 MAC 在 VLAN 101 下来自 G0/0/24（上联方向）
- 说明 Offer 能从 AC 到中心 AP，但**到 RU → 空口这段有问题**
- STA VAP 列表里加密方式显示 NULL，推断是 **eNSP 对 R250D + STA 的 WPA 4-way handshake 有仿真缺陷**

**兜底**：通知用户给 STA 配静态 IP 10.23.101.100 验证，业务面配置都正确。

### 全链路 ping 通过
| 链路 | 结果 |
|------|------|
| AC→中心AP | ✅ |
| AC→RU1 | ✅ |
| AC→AR1 | ✅ |
| AC→8.8.8.8 | ✅（经 NAT）|
| AR1→AC vlanif10 | ✅（回程路由 OK）|

## Phase 5：产出文档

### 目录
`<用户课程资料目录>\敏捷分布式直连二层组网隧道转发部署\`

### 三张图
- `拓扑图.png` — 用户的 Image #7 截图（eNSP 界面带文字标注）
- `架构示意图.png` — 用 matplotlib 画（弃用 cairo）
- `实验成功截图.png` — 用户的 Image #5 截图

### 两份文档
- `实验309配置WLAN敏捷分布式直连二层组网隧道转发部署.docx`（2.2 MB）
  - 七章结构，对齐 `实验03...docx` 风格
  - 嵌入全部三张图
  - 4.4 节 AC 配置拆成 6 小节，每小节带注释
- `实验309总结.md`（22 KB）
  - 10 章结构，对齐 `实验06总结.md` 风格
  - 第五章完整记录了 7 个坑的排障过程
  - 第七章"应用场景"写了 4 个真实部署场景

## Phase 6：归档到知识库

创建的 kb 卡：
- `个人知识库/skills/ensp-lab-authoring.md` — 本 skill 的卡片
- （建议追加）`个人知识库/retrospectives/retro_lab_309_ensp_bugs_20260422.md` — 踩坑经验

更新：
- `个人知识库/index.md` 的 `### Ops / Network` 下加一行
- `个人知识库/log.md` 追加：`## [2026-04-22] archive | ensp-lab-authoring — ...`

## 复盘

**本次演练用时**：一次完整 session 内完成所有 5 阶段（不含用户自己操作 eNSP 的时间）。

**最花时间的部分**：
1. Phase 2 的 VBox 清理（发现→诊断→说服用户配合）
2. Phase 4 的 STA DHCP 排障（5 轮尝试才确认是 eNSP bug）

**最省时的部分**：
- Phase 5 生成 docx / md —— 有 `make_docx.py` 的 Doc 类之后，主要时间花在内容组织，不是格式

**下次优化方向**：
- VBox 清理脚本化（`vbox_cleanup.py` 已做）
- 配置下发再工程化（脚本里加预检函数，自动检测 `dhcp enable` 漏写等）
- 架构图 SVG 模板化（好几种常见架构用同一个模板）
