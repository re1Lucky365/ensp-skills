# Phase 1 — 拓扑解析与预演习

## .topo 文件结构（XML）

eNSP 的 `.topo` 文件是 UTF-16 编码的 XML，核心三段：

```xml
<topo>
  <devices>
    <dev id="UUID" name="显示名" model="AR2220|AC6005|AD9430|R250D|S3700|STA"
         system_mac="MAC" com_port="2002" ...>
      <slot number="slot17" isMainBoard="1">
        <interface sztype="Ethernet" interfacename="GE" count="N"/>
      </slot>
    </dev>
  </devices>
  <lines>
    <line srcDeviceID="UUID1" destDeviceID="UUID2">
      <interfacePair lineName="Copper" srcIndex="N" tarIndex="M" .../>
    </line>
  </lines>
  <txttips>
    <txttip left="..." content="文字注释..."/>
  </txttips>
</topo>
```

## srcIndex/tarIndex → 接口名的换算

每台设备的 `<slot>` 里可能有多个 `<interface>` 块。index 按"全槽累计顺序"编号：

| 设备示例 | slot 内 interface 排布 | index → 物理接口 |
|---------|----------------------|------------------|
| AR2220 | GE count=1 (第一块) + GE count=2 (第二块) | 0 → G0/0/0；1 → G0/0/1；2 → G0/0/2 |
| AC6005 | GE count=8 | 0 → G0/0/1；1 → G0/0/2；… |
| AD9430 (中心 AP) | GE count=28 | 0 → G0/0/0；1 → G0/0/1；…；24 → G0/0/24 |
| R250D (RU) | GE count=1 | 0 → G0/0/0 |
| S3700 | Ethernet count=22 + GE count=2 | 0~21 → E0/0/1~22；22~23 → G0/0/1~2 |

**踩坑**：不同设备系列接口名起始 index 不一致（AR/AC 从 1 起，AD9430/R250D 从 0 起）。上表经实测。

## vrpcfg.zip 解压与读取

```bash
unzip <uuid>/vrpcfg.zip -d <uuid>/_extracted/
# 内容：vrpcfg.cfg，按 [V200R00xCxx] 分段
```

常见字段：
- `sysname XXX` — 设备名
- `interface GigabitEthernet0/0/X` + `ip address a.b.c.d mask` — 接口 IP
- `ip route-static X.X.X.X MASK NEXTHOP` — 静态路由（**IP 规划的反推依据**）
- `nat outbound ACL-NUM` — NAT 指向
- `wlan ac` — AC 标志

## 如何推断 IP 规划

按优先级：

1. **AR 的静态路由优先**（已固化，改动成本高）
   ```
   ip route-static 10.23.101.0 255.255.255.0 192.168.104.1
   ```
   ← 说明业务段**必须**是 10.23.101.0/24，AC 的 vlanif 必须落在 192.168.104.1

2. **`.topo` 的 `<txttips>` 里的网段**（参考但不绝对，可能是旧模板遗留）
   - 看 content 的网段、VLAN 编号、SSID、密码

3. **传统经验**：
   - 管理 VLAN 常用 100 或 10，网段 10.x.100.0/24 或 10.23.10.0/24
   - 业务 VLAN 常用 101~102
   - AC 上联 VLAN 常用 88 或 104

## 待确认事项（必须标出）

预演习文档的最后一章必须列出**所有冲突项 + 需用户 confirm**：

```markdown
## 待确认事项

1. 业务段：`.topo` 文本说 10.23.101.x，但 AR1 路由写的是 192.168.101.x。建议前者（见 3.2），需 confirm。
2. 转发模式：标题"隧道转发"，但右上角备注"直接转发"。按标题执行还是备注？
3. AP type-id：需开设备后 `display ap-type all` 查询填入。
4. AD2（未连线的 AD9430）：不启用。如需启用请说明接线意图。
```

## 输出：部署指导文档骨架

放在**与 .topo 同目录**，命名为 `<实验号>部署指导文档.md`：

1. 实验原理与架构（一段话说清核心机制）
2. 拓扑与设备清单 + 连线表
3. IP 与 VLAN 规划 + 网段表
4. WLAN 业务参数（国家码/SSID/PSK/加密/转发模式/业务 VLAN）
5. 现存设备配置核对（AR/AR2 的 vrpcfg）
6. 待下发配置（LSW/AC/AP 白名单，每条命令带注释）
7. 验证步骤（AC 侧 + STA 侧 + 抓包位点）
8. AP 特殊规则
9. 执行顺序建议
10. 与前置实验对比
11. **待确认事项**
