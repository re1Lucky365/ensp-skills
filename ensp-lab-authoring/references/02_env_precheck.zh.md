# Phase 2 — 环境预检

## 一、Windows 防火墙

### 症状
- 点 eNSP 启动设备弹窗"请将 eNSP 相关应用程序添加到 windows firewall 的允许程序列表"
- 安全中心弹 "是否允许公共网络访问此应用"，且**"允许"按钮变灰 + 显示"此设置由你的组织管理"**

### 根因判别

| 现象 | 判别手段 | 含义 |
|------|---------|------|
| 防火墙状态 | `netsh advfirewall show allprofiles state` | 哪个 profile 在开（公用/专用/域）|
| GPO 是否锁 | `reg query HKLM\SOFTWARE\Policies\Microsoft\WindowsFirewall` | 路径存在 → 被 GPO 锁死 |
| 第三方接管 | 控制面板看是否装了 360/火绒等 | 有 → 去对应软件放行 |
| MDM 注册 | `dsregcmd /status` 里 AzureAdJoined 行 | YES → 真·企业管理 |

### 一键解决（需管理员 cmd）

```cmd
netsh advfirewall set allprofiles state off
```

重启恢复：

```cmd
netsh advfirewall set allprofiles state on
```

## 二、VirtualBox 残留清理

### 症状
- VBox 管理器里有名字 `"1"` 或 `<inaccessible>` 的 VM
- 虚拟介质管理器里有黄色警告的 `.vdi`（通常只有 2 MB）
- eNSP 开设备无反应或卡"启动中"

### 检查

```bash
cd "/c/Program Files/Oracle/VirtualBox"
./VBoxManage.exe list vms              # 看 VM 列表
./VBoxManage.exe list hdds             # 看所有硬盘 State
```

出现 `State: inaccessible` 或 `State: locked write`（eNSP 已退但锁没释放）都是问题。

### 清理

```bash
# 1) 干掉 inaccessible 和名叫"1"的 VM
./VBoxManage.exe unregistervm "{uuid}" --delete   # --delete 会把 VM 目录下的 vdi 一并删

# 2) 清理 inaccessible 介质
./VBoxManage.exe closemedium disk "{uuid}"

# 3) 运行中但失联的克隆（eNSP 已崩情况下）
./VBoxManage.exe controlvm "AR_Clone_XXXX" poweroff
./VBoxManage.exe unregistervm "AR_Clone_XXXX"
```

### 何时要强制 poweroff 克隆

当 `list hdds` 显示 AR_Clone / WLAN_AC_Clone 的 vdi 是 `locked write`，但 eNSP 界面已经关闭或无响应——说明上次异常退出。此时：

1. 先尝试关闭 eNSP_Client 进程（任务管理器找 `eNSP_Client.exe`）
2. 仍 locked 才用 `controlvm poweroff`
3. **重要**：poweroff 前确认这些 clone 里没有用户未保存的配置（一般 eNSP 重启后会重新从 base 克隆，所以丢失也只丢临时状态）

## 三、AR/AC 启动后 sysname 还是 `<Huawei>`

### 症状
eNSP 重启后，设备 telnet 进去是 `<Huawei>`，而不是预期的 `<AR1>`。`display current-configuration` 是空的。

### 根因
eNSP 清理 VBox clone 后重建新 clone，但 vrpcfg.zip 没被挂载成功。挂载机制跟 eNSP 版本相关，不用深究。

### 处理
直接重新下发配置即可（Phase 3）。已有的 vrpcfg.cfg 只当"参考规范"用。

## 四、设备启动慢的心理预期

| 设备 | 首次启动需要 |
|------|--------------|
| AR2220 / S3700 / S5700 | 30~60s 到 `<Huawei>` |
| AC6005 | 60~90s 到 `<AC6005>` |
| AP2050 / AD9430 / R250D | **90~150s**，期间 telnet 进去可能是 `#`（busybox），等到 `<Huawei>` 才能用 |

启动期间 telnet 返回 `#` 是正常的。**不要**以为设备坏了就去重启。

## 五、预检脚本建议流程

```python
1. check_firewall() → 若公用 profile 开着且 Windows 安全中心有"组织管理" → 提示关
2. check_vbox_zombies() → list vms/hdds 找 inaccessible/locked write → 提示清理命令
3. wait_devices_ready(ports=[2000..2006]) → 轮询 telnet，等到所有设备返回 `<Huawei>` 或 `<AC6005>`
4. 输出"环境就绪，可以进入 Phase 3"
```

详见 `scripts/vbox_cleanup.py` 和 `scripts/check_env.py`。
