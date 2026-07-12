# Phase 2 — Environment precheck

## I. Windows Firewall

### Symptoms
- eNSP popup "Please add eNSP to Windows firewall allow list"
- Security Center popup with **"Allow" button greyed + "managed by your organization"**

### Root cause diagnosis

| Check | Command | Meaning |
|-------|---------|---------|
| Firewall state | `netsh advfirewall show allprofiles state` | which profile is on |
| GPO lock | `reg query HKLM\SOFTWARE\Policies\Microsoft\WindowsFirewall` | path exists → GPO-locked |
| 3rd-party takeover | Control Panel for 360/Huorong | installed → allow there |
| MDM enrollment | `dsregcmd /status`, look for `AzureAdJoined : YES` | real enterprise management |

### One-shot fix (admin cmd)

```cmd
netsh advfirewall set allprofiles state off
```

Restore:
```cmd
netsh advfirewall set allprofiles state on
```

## II. VirtualBox residual cleanup

### Symptoms
- VBox Manager shows VMs named `"1"` or `<inaccessible>`
- Media Manager shows yellow-warning `.vdi` (usually only 2 MB)
- eNSP devices won't start or hang on "starting"

### Inspect

```bash
cd "/c/Program Files/Oracle/VirtualBox"
./VBoxManage.exe list vms       # find <inaccessible> / weird names
./VBoxManage.exe list hdds      # find State: inaccessible / locked write
```

`State: inaccessible` = dead disk. `State: locked write` = lock not released after eNSP crash.

### Cleanup

```bash
# 1) kill inaccessible + weird VMs
./VBoxManage.exe unregistervm "{uuid}" --delete    # --delete removes vdi files in VM dir

# 2) close inaccessible media
./VBoxManage.exe closemedium disk "{uuid}"

# 3) forcibly stop running-but-disconnected clones
./VBoxManage.exe controlvm "AR_Clone_XXXX" poweroff
./VBoxManage.exe unregistervm "AR_Clone_XXXX"
```

### When to force poweroff clones

If `list hdds` shows AR_Clone / WLAN_AC_Clone vdi as `locked write` but eNSP UI is closed/frozen:

1. First try killing `eNSP_Client.exe` in Task Manager
2. If still locked, use `controlvm poweroff`
3. **Important**: these clones are ephemeral; eNSP rebuilds from base on next open, so poweroff is safe (only transient state lost)

## III. AR/AC starts as `<Huawei>` instead of `<AR1>`

### Symptom
After eNSP restart, telnet shows `<Huawei>`; `display current-configuration` is empty.

### Cause
eNSP rebuilt VBox clone after cleanup; vrpcfg.zip didn't remount. Mount mechanism varies by eNSP version — don't dig.

### Fix
Just redeploy in Phase 3. Treat existing vrpcfg.cfg as reference spec only.

## IV. Device boot time expectations

| Device | Time to `<Huawei>` prompt |
|--------|---------------------------|
| AR2220 / S3700 / S5700 | 30-60s |
| AC6005 | 60-90s (prompt `<AC6005>`) |
| AP2050 / AD9430 / R250D | **90-150s**; returns `#` (busybox) during boot |

`#` prompt during boot = normal, not broken.

## V. Suggested precheck flow

```python
1. check_firewall() → if public profile on + "managed by organization" → prompt to disable
2. check_vbox_zombies() → find inaccessible/locked write → prompt cleanup commands
3. wait_devices_ready(ports=[2000..2006]) → poll telnet until <Huawei> or <AC6005>
4. "env ready, proceed to Phase 3"
```

Scripts: `scripts/vbox_cleanup.py` + `scripts/check_env.py` (TODO).
