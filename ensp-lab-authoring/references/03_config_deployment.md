# Phase 3 — Config deployment

## Core primitive: `send_cmd`

All deployment builds on this pair. **Inviolable** constraints:

1. Read echo after every command
2. Handle `[Y/N]` **once only** (duplicate Y triggers `Invalid file name` on save)
3. Log failures when echo contains `Error / Unrecognized / Incomplete / %`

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

## Standard device config loop

```python
def configure_device(name, port, commands):
    sock = socket.create_connection(("127.0.0.1", port), 10)
    send_cmd(sock, "", 1.5)              # wake
    send_cmd(sock, "return", 0.8)        # user view
    send_cmd(sock, "system-view", 1.5)   # system view
    errors = []
    for cmd in commands:
        out = send_cmd(sock, cmd, 0.8)
        if any(k in out for k in ["Error:", "Unrecognized", "Incomplete"]):
            if "exist" in out.lower() or "already" in out.lower():
                continue   # idempotent ignore
            errors.append({"cmd": cmd, "out": out.strip()[-200:]})
    send_cmd(sock, "return", 0.8)
    out = send_cmd(sock, "save", 2.0)    # first [Y/N] handled inside send_cmd
    time.sleep(1); out += read_all(sock, 1.0)
    sock.close()
    return errors
```

## Ordering traps

### Trap 1: DHCP enable order

```
dhcp enable                         # MUST be in global view first
interface Vlanif 10
 ip address 10.23.10.1 255.255.255.0
 dhcp select interface              # requires global dhcp enabled
```
Wrong order → `Error: Please enable DHCP in the global view first.`

### Trap 2: `capwap source interface`

- Must be configured on AC
- Vlanif must be **same VLAN as AP/RU DHCP subnet**
- AP flow: DHCP → broadcast CAPWAP Discover → AC responds (src = capwap source). If source IP not in AP's subnet, AP rejects the response.

### Trap 3: `ap auth-mode no-auth` + AP group

- no-auth mode: APs auto-join **default group**
- VAP bound only to `ap-group1` → APs in default group see no VAP → `display vap` empty
- **Three resolutions**:
  - A. Bind VAP to default group (simplest)
  - B. Manual `ap-id N → ap-group ap-group1` (per AP, tedious)
  - C. Switch to `ap auth-mode mac-auth` + whitelist (production-recommended)

### Trap 4: Trunk allow-list on AC downlink

- True hardware under tunnel forwarding: LSW + AC downlink only need mgmt VLAN allowed
- **eNSP observed**: must also allow service VLAN on trunk, or STA DHCP Discover can't reach AC
- Root: eNSP's simplified CAPWAP Data Channel implementation

## Error code quick reference

| Echo | Meaning | Common cause |
|------|---------|--------------|
| `Unrecognized command found at '^' position` | wrong word or wrong view | wrong view; `--More--` paging not consumed |
| `Incomplete command` | missing argument | truncated copy |
| `Error: Invalid file name or Invalid extension` | double-Y on save | send_cmd sent Y, main sent Y again |
| `Error: Please enable DHCP in the global view first` | order wrong | `dhcp enable` placed after interface select |
| `% Cannot delete ...` | dependency | something references the object being deleted |

## `--- More ---` paging interference

Display commands paginate. Next command input is interpreted as paging key.

**Prevention**:
```python
send_cmd(sock, "screen-length 0 temporary", 0.5)   # disable paging this session
```

Note: in user view this returns `Error: The type of the included user interface must be VTY` (benign on console). Continue regardless.

**Post-paging cleanup**:
```python
send_cmd(sock, " ", 0.2)   # space = next page
send_cmd(sock, "q", 0.2)   # q = quit paging
```

## Template-based usage

`scripts/telnet_configure.py` provides dict-style pipeline:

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

Copy as starting point for new labs.
