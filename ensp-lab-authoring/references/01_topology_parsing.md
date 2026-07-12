# Phase 1 — Topology parsing

## `.topo` file structure (XML, UTF-16)

```xml
<topo>
  <devices>
    <dev id="UUID" name="display-name" model="AR2220|AC6005|AD9430|R250D|S3700|STA"
         system_mac="MAC" com_port="2002">
      <slot><interface sztype="Ethernet" interfacename="GE" count="N"/></slot>
    </dev>
  </devices>
  <lines>
    <line srcDeviceID="UUID1" destDeviceID="UUID2">
      <interfacePair srcIndex="N" tarIndex="M"/>
    </line>
  </lines>
  <txttips><txttip content="author notes"/></txttips>
</topo>
```

## srcIndex/tarIndex → interface name mapping

Interface index accumulates across `<interface>` blocks within a slot:

| Model | Slot interface blocks | Index → name |
|-------|----------------------|--------------|
| AR2220 | GE ×1 + GE ×2 | 0 → G0/0/0; 1 → G0/0/1; 2 → G0/0/2 |
| AC6005 | GE ×8 | 0 → G0/0/1; 1 → G0/0/2; … (1-indexed!) |
| AD9430 (Central AP) | GE ×28 | 0 → G0/0/0; 24 → G0/0/24 (0-indexed) |
| R250D (RU) | GE ×1 | 0 → G0/0/0 |
| S3700 | Ethernet ×22 + GE ×2 | 0~21 → E0/0/1~22; 22~23 → G0/0/1~2 |

**Trap**: different device series start at different offsets (AR/AC from 1, AD9430/R250D from 0). Verified experimentally.

## vrpcfg.zip extraction

```bash
unzip <uuid>/vrpcfg.zip -d <uuid>/_extracted/
# yields vrpcfg.cfg (VRP format)
```

Key fields to scan:
- `sysname` — device name
- `interface GigabitEthernet0/0/X` + `ip address` — interface IPs
- `ip route-static X.X.X.X MASK NEXTHOP` — **hardest constraint for IP plan inference**
- `nat outbound ACL-NUM`
- `wlan ac` — AC role marker

## IP plan inference priority

1. **AR static routes first** (already committed, changing is expensive)
   ```
   ip route-static 10.23.101.0 255.255.255.0 192.168.104.1
   ```
   → service subnet **must** be 10.23.101.0/24; AC's vlanif must be 192.168.104.1

2. **`.topo` `<txttips>` annotations** (second priority, often stale templates)
3. **Series convention**: mgmt VLAN 100/10, service VLAN 101-102, AC uplink VLAN 88/104

## "Items pending confirmation" section (mandatory)

Phase 1 deployment guide must end with an explicit confirmation list:

```markdown
## Items pending confirmation

1. Service subnet: .topo says 10.23.101.x but AR static route has 192.168.101.x. 
   Recommend former (see 3.2). Confirm?
2. Forwarding mode: title says "tunnel", right-hand note says "direct". 
   Execute by title or by note?
3. AP type-id: to be populated after boot via `display ap-type all`.
4. AD2 (unconnected AD9430): not used. Override if wiring intent differs.
```

## Output: deployment guide skeleton

Save to **same directory as `.topo`** as `<labN>部署指导文档.md`, 11 sections:

1. Principle & architecture (one-paragraph summary)
2. Topology + device list + link table
3. IP & VLAN plan + subnet table
4. WLAN business parameters
5. Existing device config review (AR vrpcfg)
6. Config to deploy (LSW/AC/whitelist, commented)
7. Verification steps (AC-side + STA-side + capture points)
8. AP special rules
9. Execution order suggestion
10. Comparison with prior labs in series
11. **Items pending confirmation**
