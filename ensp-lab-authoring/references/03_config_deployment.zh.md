# Phase 3 — 配置下发

## 骨架：`send_cmd` 函数

所有下发都基于这一对原语，**不可违反**的约束：

1. 每发一条命令必读回显
2. `[Y/N]` 只处理**一次**（避免重复 Y 触发 "Invalid file name"）
3. 回显中含 `Error/Unrecognized/Incomplete/%` 记录到 errors 列表

```python
import socket, time

def read_all(sock, wait=0.5):
    time.sleep(wait); out = b""; sock.setblocking(False)
    try:
        while True:
            d = sock.recv(65535)
            if not d: break
            out += d
    except BlockingIOError: pass
    finally: sock.setblocking(True); sock.settimeout(10)
    return out.decode("gbk", errors="ignore")

def send_cmd(sock, cmd, wait=1.0):
    sock.sendall((cmd + "\n").encode("ascii", errors="ignore"))
    out = read_all(sock, wait)
    if any(k in out for k in ["[Y/N]", "[y/n]", "(y/n)", "Y/N]:"]):
        sock.sendall(b"Y\n")
        out += read_all(sock, 1.0)
    return out
```

## 闭环流程：一台设备的标准配置模板

```python
def configure_device(name, port, commands):
    sock = socket.create_connection(("127.0.0.1", port), 10)
    send_cmd(sock, "", 1.5)               # 唤醒
    send_cmd(sock, "return", 0.8)         # 回到 user view
    send_cmd(sock, "system-view", 1.5)    # 进系统视图
    errors = []
    for cmd in commands:
        out = send_cmd(sock, cmd, 0.8)
        if any(k in out for k in ["Error:", "Unrecognized", "Incomplete"]):
            if "exist" in out.lower() or "already" in out.lower():
                continue   # 幂等忽略
            errors.append({"cmd": cmd, "out": out.strip()[-200:]})
    send_cmd(sock, "return", 0.8)
    out = send_cmd(sock, "save", 2.0)      # save 会弹第一个 [Y/N]
    time.sleep(1); out += read_all(sock, 1.0)
    sock.close()
    return errors
```

## 顺序性坑

### 坑 1：DHCP enable 顺序
```
dhcp enable                          # 必须在全局视图
interface Vlanif 10                  # 或其他 Vlanif
 ip address 10.23.10.1 255.255.255.0
 dhcp select interface               # 要求 global dhcp enabled 已执行
```
**反了就报**：`Error: Please enable DHCP in the global view first.`

### 坑 2：`capwap source interface`
- 必须配在 AC 上
- 指向的 Vlanif 必须是 **AP/RU 管理地址段所在 VLAN**
- AP 走的是 `DHCP 拿 IP → 广播 CAPWAP Discover → AC 应答（源为 capwap source）`，如果 AC 源 IP 不在 AP 同网段，AP 的 Discovery Response 会被拒

### 坑 3：`ap auth-mode no-auth` 与 AP 组
- no-auth 模式下，AP 自动上线**默认进 default 组**
- 如果只在 `ap-group1` 绑了 VAP，那 default 组里的 AP 收不到 VAP，`display vap` 看不到
- **两种解法**：
  - A. 把 VAP 直接绑到 default 组（最简单）
  - B. 手动 `ap-id N → ap-group ap-group1`（每台 AP 要做，繁）
  - C. 改 `ap auth-mode mac-auth` + 白名单（生产推荐）

### 坑 4：AC 下联接口的 trunk 放行 VLAN
- 真实设备隧道转发：LSW 和 AC 下联接口**只需**放行管理 VLAN
- **eNSP 实测**：必须把业务 VLAN 也放行到 trunk 上，否则 STA DHCP Discover 到不了 AC
- 这是 eNSP 对 CAPWAP Data Channel 的简化实现导致的差异

## 错误码速查

| 回显 | 含义 | 常见原因 |
|------|------|---------|
| `Unrecognized command found at '^' position` | 命令错词或当前视图不支持 | 视图不对；命令被 `---More---` 分页截断（上一条命令没读完分页） |
| `Incomplete command` | 缺参数 | 复制时缺了命令尾巴 |
| `Error: Invalid file name or Invalid extension` | save 后多 Y 了一次 | send_cmd 内部 Y 了一次，main 又 Y 一次 |
| `Error: Please enable DHCP in the global view first` | 顺序错 | dhcp enable 落到接口 select 后面 |
| `% Cannot delete ...` | 依赖关系 | 有别的配置引用了要删除的对象 |

## `--- More ---` 分页干扰

查命令（`display xxx`）输出多时会分页 `---More---`，下一条命令发送会被解释成翻页输入。

**预防**：
```python
send_cmd(sock, "screen-length 0 temporary", 0.5)   # 本次会话无分页
```

但**注意**：user view 下这条命令会报 `Error: The type of the included user interface must be VTY`（console 登录下不认）。不影响功能，继续往下执行即可。

**分页后残留处理**：
```python
send_cmd(sock, " ", 0.2)   # 空格继续
send_cmd(sock, "q", 0.2)   # q 退出分页
```

## 模板化

本 skill 提供 `scripts/telnet_configure.py` —— 通用的"字典式"配置框架：

```python
from telnet_configure import run_pipeline

PLAN = {
    "AR2":    (2003, ["sysname AR2", "interface GigabitEthernet 0/0/0", ...]),
    "AR1":    (2002, [...]),
    "LSW1":   (2000, [...]),
    "AC6005": (2001, [...]),
}
results = run_pipeline(PLAN)
```

可作为新实验的起点 copy。
