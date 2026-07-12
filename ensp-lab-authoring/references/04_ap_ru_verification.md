# Phase 4 — AP/RU verification and debugging

## AP boot timeline (empirical)

```
t=0    AC pushes capwap source + wlan templates + save
t+30s  AD9430/R250D starts broadcasting CAPWAP Discover
t+60s  first AP completes CAPWAP, state → nor
t+90s  remaining APs come online
t+120s VAP radio reset completes, Status flips OFF → ON
```

**Strategy**: wait 2 minutes before assuming misconfig.

## Standard verification sequence (on AC)

```
display ap all                   # expect: all nor
display vap ssid <ssid-name>     # expect: Status ON, BSSID non-zero
display station ssid <ssid-name> # associated STA list
display ip pool                  # service pool Used count
display dhcp server statistics   # Discover/Offer/Ack triangle
display capwap configuration     # source interface correctness
```

## STA DHCP failure — 5-bucket triage

**Symptom**: STA associates SSID (appears in VAP list) but stuck on "acquiring IP…".

### Bucket 1: Discover not reaching AC

```
display dhcp server statistics
```
Watch `Dhcp Discover` count.
- No growth after STA associates → Discover isn't reaching AC. Problem in air → RU → LSW → AC path.
- Growth but no Offer/Ack → Offer can't return to STA (reply path issue).

### Bucket 2: Trunk VLAN allow-list

**eNSP specific**: whether tunnel or direct forwarding, LSW E ports and AC downlink G port must allow **both mgmt + service VLAN**:

```
interface Ethernet 0/0/X
 port trunk allow-pass vlan 10 101

interface GigabitEthernet 0/0/1
 port trunk allow-pass vlan 10 101
```

### Bucket 3: DHCP pool exists

```
display ip pool
```
Service-segment (e.g. Vlanif101) pool **must exist** and be Unlocked.

If missing: `dhcp enable` → `interface Vlanif 101` → `dhcp select interface`.

### Bucket 4: AP in correct group (VAP delivered)

```
display ap all                # check Group column
display vap ssid <name>       # check every AP's radio has VAP
```
If AP is in `default` but VAP bound to `ap-group1` → `display vap` is empty. Fix: bind VAP to default too, or move APs.

### Bucket 5: eNSP R250D+STA WPA-handshake simulator bug

**Hardest to diagnose**. If 4 buckets above are clean AND Discover count grew AND Offer count grew but Request/Ack don't grow → **eNSP simulator bug**:

- Air-interface association is "fake success" (eNSP claims associated at signal layer)
- WPA 4-way handshake never completes
- AC's unicast Offer to RU is dropped at air interface (no crypto channel)

**Indicators**:
- STA's VAP list in eNSP UI shows encryption as `NULL` (should be WPA/WPA2)
- STA UI state "acquiring IP…"
- `display station` shows STA MAC + correct VLAN + IP field empty (`-`)

**Fallback verification**: static IP on STA (e.g. `10.23.101.100`, gw = AC vlanif101). Ping 8.8.8.8. If static IP works → all config is correct, only eNSP's last-mile simulation fails. **Real hardware has no such issue.**

## End-to-end ping matrix

| From | To | Command | Expected |
|------|------|---------|----------|
| AC | Central AP | `ping 10.23.10.46` | 100% |
| AC | RU1 | `ping 10.23.10.212` | 2/3 (first ARP miss) |
| AC | AR1 | `ping 192.168.104.2` | 100% |
| AC | Internet | `ping 8.8.8.8` | 2/3 |
| AR1 | AC Vlanif10 | `ping 10.23.10.1` | 100% (return-path proof) |
| STA (static) | AC Vlanif101 | `ping 10.23.101.1` | 100% |
| STA (static) | Internet | `ping 8.8.8.8` | 2/3 |

## MAC table-based diagnosis

When a segment seems broken, inspect next-hop MAC table:

```
# LSW1
display mac-address
# find STA MAC in service VLAN + correct port (RU-facing)

# Central AP
display mac-address
# find AC's VLAN101 MAC learned (from AC direction via G0/0/24)
```

If AC's MAC appears in Central AP's VLAN 101 table → AC→Central AP direction works; then LSW table tells you which E port the STA's RU is on.

## Record debugging into summary md

Final summary md must include chapter "Debug journey and pitfalls". Each pitfall in `symptom / investigation / root cause / fix / eNSP vs real device delta` format. Benefits:

1. You don't step on it again
2. Hand-over to others is cleaner
3. Feeds into KB as retrospective card
