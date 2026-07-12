# Phase 4 — AP/RU 上线验证与排障

## AP 上线时间表（经验值）

```
t=0   AC 下发 capwap source + wlan 模板 + save
t+30s AD9430/R250D 开始广播 CAPWAP Discover
t+60s 第一台 AP 完成 CAPWAP，state → nor
t+90s 剩余 AP 陆续上线
t+120s VAP radio 重置完成，Status 由 OFF 变 ON
```

**策略**：先不纠结是不是配错，等 2 分钟再判断。

## 标准验证序列（在 AC 上）

```
display ap all                         # 期望：全部 nor
display vap ssid <ssid-name>           # 期望：Status ON，BSSID 非零
display station ssid <ssid-name>       # 关联 STA 列表
display ip pool                        # 业务池是否有 Used
display dhcp server statistics         # 看 Discover/Offer/Ack 三角
display capwap configuration           # 源接口是否正确
```

## STA DHCP 拿不到的 5 个标准排查点

**症状**：STA 能关联 SSID（VAP 列表里看得到），但一直"正在获取 IP..."。

### 排查 1：Discover 有没有到 AC

```
display dhcp server statistics
```

看 `Dhcp Discover` 数字。

- 如果 STA 关联后这个数字**没有增长** → 说明 Discover 没到 AC。问题在空口→RU→LSW→AC 的某一段链路。
- 如果**有增长** → 说明到了 AC。问题在回程（Offer 送不回 STA）。

### 排查 2：接口 trunk 放行 VLAN

**eNSP 必杀**：不管隧道还是直接转发，LSW 的 E 口和 AC 下联 G 口都要放行**管理 VLAN + 业务 VLAN**：

```
interface Ethernet 0/0/X
 port trunk allow-pass vlan 10 101    # 管理 VLAN 10 + 业务 VLAN 101

interface GigabitEthernet 0/0/1
 port trunk allow-pass vlan 10 101
```

### 排查 3：DHCP 池是否存在

```
display ip pool
```

业务段（如 Vlanif101）的 pool **必须存在** 且 State Unlocked。

如果没看到，去 AC `dhcp enable` + `interface Vlanif 101` + `dhcp select interface`。

### 排查 4：AP 是否在对的 AP 组（VAP 是否下发）

```
display ap all               # 看 Group 列
display vap ssid <name>      # 看是否每个 AP 的 radio 都有 VAP
```

如果 AP 在 `default` 组，但 VAP 绑在 `ap-group1`，那 `display vap` 会是空的。解决：VAP 也绑到 default 组，或把 AP 移组。

### 排查 5：eNSP R250D + STA 的 WPA 握手缺陷

**最难判的一类**。如果以上 4 点都没问题，Discover 增长了，Offer 也发了（`display dhcp server statistics` 里 Offer 数 > 0），但 Request 不增长、Ack 为 0，那就是 **eNSP 模拟 bug**：

- 空口关联"假成功"（eNSP 信号层判定关联了）
- 但 WPA 4-way handshake 没完成
- AC 发的单播 Offer 到 RU 后，因没有加密通道被丢弃

**判断依据**：
- 截图里 STA 的 VAP 列表里加密方式显示 `NULL`（应该是 WPA/WPA2）
- STA 状态"正在获取 IP..."
- AC 上 `display station` 能看到 STA MAC + 正确 VLAN + IP 字段为 `-`

**兜底验证**：给 STA 配**静态 IP**（10.23.101.100，网关 AC 的 vlanif101 IP），ping 通 8.8.8.8。只要静态 IP 能通，实验就算成功——配置全对，仅限 eNSP 仿真不过最后一哆嗦。

## 全链路连通性 ping 清单

| from | to | 命令 | 期望 |
|------|------|------|------|
| AC | 中心 AP | `ping 10.23.10.46` | 100% |
| AC | RU1 | `ping 10.23.10.212` | 2/3 (首包 ARP) |
| AC | AR1 | `ping 192.168.104.2` | 100% |
| AC | Internet | `ping 8.8.8.8` | 2/3 |
| AR1 | AC Vlanif10 | `ping 10.23.10.1` | 100% (回程路由验证) |
| STA (静态) | AC Vlanif101 | `ping 10.23.101.1` | 100% |
| STA (静态) | Internet | `ping 8.8.8.8` | 2/3 |

## MAC 地址表辅助定位

当某段链路疑似不通时，看下一跳的 MAC 表：

```
# LSW1
display mac-address
# 找 STA MAC 是否在业务 VLAN + 正确接口（连 RU 那边）

# 中心 AP
display mac-address
# 找 AC 的 VLAN101 MAC 是否学习到了（来自 AC 方向的 G0/0/24）
```

如果 AC 的 MAC 在中心 AP 的 VLAN101 表里能看到，说明"AC→中心AP 方向"的 VLAN101 流量能到达；然后看 LSW 表里 STA MAC 在 E0/0/1~3 哪个口，以此判断 RU1 还是 RU2 关联的。

## 记录排障结论到总结 md

最终 md 总结里要有一节"**排障过程与坑点**"，每个坑按 `症状 / 排查 / 根因 / 修复 / eNSP vs 真实设备差异`写清楚。这样：

1. 自己下次不再踩
2. 交给别人用也不蒙
3. 归档到知识库后可作为 retrospective（经验卡）
