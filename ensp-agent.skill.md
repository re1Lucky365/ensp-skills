# eNSP Network Device Configuration Agent Skill

This skill provides an automated workflow for configuring Huawei network devices in eNSP simulator. It guides through the entire process: topology discovery, device connection, and configuration deployment.

## Workflow Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Step 1         │     │  Step 2         │     │  Step 3         │     │  Step 4         │
│  Discover Topo  │ --> │  Connect Device │ --> │  Configure      │ --> │  Verify Config  │
│  (Read Only)    │     │  (User Input)   │     │  (Apply Config) │     │  (Validate)     │
└─────────────────┘     └─────────────────┘     └─────────────────┘     └─────────────────┘
```

## Prerequisites

### Python Environment

This project uses Python 3.13 with conda. Run Python directly:

```bash
# Windows - Direct Python path
C:/ProgramData/miniconda3/python.exe <script>.py

# Or activate conda environment first
conda activate base
python <script>.py
```

**Note**: Python 3.13 removed the `telnetlib` module. This project uses a custom `socket`-based Telnet client implementation.

### eNSP Device Connection

eNSP devices can be connected via:
- **Telnet**: Default protocol, port mapped to localhost (127.0.0.1:2000, 2001, etc.)
- **SSH**: Requires additional configuration (see `ensp_server.py` for SSH implementation)

## Usage

```
/ensp-agent [action]
```

**Actions:**
- `discover` - Step 1: Discover network topology
- `connect` - Step 2: Connect to devices (requires port input)
- `configure` - Step 3: Apply configuration to devices
- `verify` - Step 4: Verify configuration
- `full` - Execute all steps in sequence

---

## Step 1: Topology Discovery

### Objective
Discover all network devices and their connections from `.topo` files WITHOUT modifying them.

### Process

1. **Scan for topology files**
   ```
   Search pattern: topo/*.topo
   ```

2. **Parse topology file** using MCP tool `load-topology`
   - Extract device information: name, model, com_port, interfaces
   - Extract connection relationships between devices

3. **Display discovered topology**

### MCP Tools to Use
- `init-project` - Initialize and scan for topology files
- `load-topology` - Load and parse the .topo file
- `list-devices` - List all discovered devices
- `get-topology-info` - Get topology summary

### Example Output
```
# Network Topology Discovery Report

## Devices Found (4)

| Name  | Model   | Port | Type   | Interfaces        |
|-------|---------|------|--------|-------------------|
| AR1   | AR2220  | 2000 | Router | 3x GE             |
| AR2   | AR2220  | 2001 | Router | 3x GE             |
| AR3   | AR2220  | 2002 | Router | 3x GE             |
| AR4   | AR2220  | 2003 | Router | 3x GE             |

## Connections

| Device A | Interface A | <---> | Interface B | Device B |
|----------|-------------|-------|-------------|----------|
| AR1      | GE0/0/0     | <---> | GE0/0/0     | AR2      |
| AR2      | GE0/0/1     | <---> | GE0/0/0     | AR3      |
| AR3      | GE0/0/1     | <---> | GE0/0/0     | AR4      |

## Network Diagram
AR1 --GE0/0/0--> AR2 --GE0/0/1--> AR3 --GE0/0/1--> AR4
```

### Important Rules
- **NEVER modify .topo files** - they are read-only for discovery
- All parsing is done through MCP tools, not direct file editing
- Cache parsed topology in `data/topology.json` for later use

---

## Step 2: Device Connection

### Objective
Establish Telnet connections to eNSP devices. **Requires user to input device ports.**

### Process

1. **Prompt user for connection information**
   Ask user to provide port mappings:
   ```
   Please confirm device port mappings:
   - AR1: port 2000 (default from topology)
   - AR2: port 2001 (default from topology)
   ...
   Enter ports to connect (e.g., "2000,2001" or "all"): ___
   ```

2. **Test connectivity** using MCP tool `test-connectivity`
   - Attempt Telnet connection to each specified port
   - Report success/failure status
   - Measure response time

3. **Display connection status**

### MCP Tools to Use
- `test-connectivity` - Test device connections

### Example Interaction
```
# Device Connection Setup

Based on discovered topology, the following ports are available:

| Device | Default Port | Status   |
|--------|--------------|----------|
| AR1    | 2000         | Pending  |
| AR2    | 2001         | Pending  |
| AR3    | 2002         | Pending  |
| AR4    | 2003         | Pending  |

[USER INPUT REQUIRED]
Please specify which devices to connect:
- Enter device names (e.g., "AR1,AR2")
- Or enter "all" to connect all devices
- Or specify custom ports (e.g., "AR1:3000,AR2:3001")

Your input: ___

# Connection Test Results

| Device | Port  | Status   | Response Time |
|--------|-------|----------|---------------|
| AR1    | 2000  | OK       | 15ms          |
| AR2    | 2001  | OK       | 12ms          |
| AR3    | 2002  | Failed   | Timeout       |
| AR4    | 2003  | OK       | 18ms          |

Note: AR3 connection failed. Please check if device is running in eNSP.
```

### Connection Method

Default: **Telnet** (port mapped to localhost)

eNSP devices use port forwarding:
- Host: 127.0.0.1 (localhost)
- Ports: 2000, 2001, 2002... (one per device)

### Prerequisites
1. eNSP simulator must be running
2. Target devices must be started in eNSP
3. Port mapping must be configured in eNSP

---

## Step 3: Device Configuration

### Objective
Apply configuration commands to connected devices based on user requirements.

### Process

1. **Prompt user for configuration requirements**
   ```
   What configuration do you want to apply?

   Options:
   1. Configure interface IP addresses
   2. Configure routing protocols (OSPF, RIP, Static)
   3. Configure VLANs
   4. Apply custom commands
   5. Load configuration from file

   Your choice: ___
   ```

2. **Generate configuration commands** based on user input

3. **Apply configuration** using MCP tools
   - Single device: `configure-device-by-name`
   - Multiple devices: `batch-configure`

4. **Verify and save configuration**

### Critical Configuration Rules

**IMPORTANT: Follow these rules to ensure successful configuration:**

#### Rule 0: Enter System View - Send `sys` Multiple Times (CRITICAL!)

**IMPORTANT:** When configuring devices, ALWAYS send the `sys` command **AT LEAST 3 TIMES** to ensure entering system view!

Example response expected:
```
<AR1>sys
Enter system view, return user view with Ctrl+Z.
[AR1]
```

**Configuration Process (Standardized for Each Device):**

1. **Connect to device** via Telnet (127.0.0.1:port)
2. **Enter system view (CRITICAL STEP):**
   - Send `sys` command **AT LEAST 3 TIMES**
   - Wait for response confirming system view (`[DeviceName]` prompt)
   - If no response, send again until successful
3. **Apply configuration commands** one by one
4. **Save configuration** after changes

#### Rule 1: Always Enter System View First

Before sending any configuration commands, **MUST** enter system-view mode:

```
# Correct command sequence
system-view          # <- MUST be first command
interface GigabitEthernet0/0/0
ip address 192.168.1.1 255.255.255.0
quit
```

**Common Mistake:**
```
# WRONG - Commands will fail in user view
interface GigabitEthernet0/0/0
         ^
Error: Unrecognized command found at '^' position.
```

#### Rule 2: Handle Confirmation Prompts

Some commands require user confirmation. The device will prompt `[Y/N]:` and wait for input.

**Commands that require confirmation:**
- `undo ospf <process-id>` - Delete OSPF process
- `undo interface <name>` - Delete interface
- `undo vlan <id>` - Delete VLAN
- `reset ospf process` - Reset OSPF
- Any `undo` command that removes configuration

**Correct handling:**
```
# When device prompts [Y/N], send 'Y' to confirm
[Router]undo ospf 1
Warning: The OSPF process will be deleted. Continue? [Y/N]:Y    # <- Send 'Y'

# After confirmation, continue with next commands
[Router]ospf 1
[Router-ospf-1]area 0
```

**Wrong handling (causes errors):**
```
[Router]undo ospf 1
Warning: The OSPF process will be deleted. Continue? [Y/N]:area 0   # <- Next command sent as response
  Error: Input error
[Router]network 4.4.4.4 0.0.0.0
         ^
Error: Unrecognized command found at '^' position.
```

#### Rule 3: Read Device Output After Each Command

**ALWAYS** read and check device response after sending commands to:
- Verify command executed successfully
- Detect if confirmation is required
- Catch errors immediately

```
# Pseudocode for correct command execution
for cmd in commands:
    send(cmd)
    output = read()          # <- MUST read response
    if "[Y/N]" in output:    # <- Check for confirmation prompt
        send("Y")
        output = read()      # <- Read confirmation result
    if "Error" in output:    # <- Check for errors
        log_error(cmd, output)
```

#### Rule 4: Complete Command Sequence Template

```python
def configure_device(host, port, commands):
    tn = TelnetClient(host, port)

    # 1. Activate session
    tn.send_cmd('')
    tn.read(1)

    # 2. Enter system view (REQUIRED FIRST)
    tn.send_cmd('system-view')
    output = tn.read(1.5)
    if 'Error' in output:
        raise Exception("Failed to enter system-view")

    # 3. Execute commands with output checking
    for cmd in commands:
        tn.send_cmd(cmd)
        output = tn.read(1)

        # Handle confirmation prompts
        if '[Y/N]' in output or '[y/n]' in output:
            tn.send_cmd('Y')
            output = tn.read(1)

        # Check for errors
        if 'Error' in output or 'error' in output:
            print(f"Command failed: {cmd}")
            print(f"Device response: {output}")

    # 4. Save configuration
    tn.send_cmd('quit')
    tn.read(0.5)
    tn.send_cmd('save')
    tn.read(1)
    tn.send_cmd('y')
    tn.read(2)

    tn.close()
```

### MCP Tools to Use
- `configure-device-by-name` - Configure a single device
- `batch-configure` - Configure multiple devices
- `show-device-by-name` - Verify configuration
- `save-to-file` - Save configuration backup

### Example Configuration Scenarios

#### Scenario A: Interface IP Configuration
```
[USER INPUT]
Configure interface IP addresses:
- AR1 GE0/0/0: 192.168.12.1/24
- AR2 GE0/0/0: 192.168.12.2/24
- AR2 GE0/0/1: 192.168.23.2/24
- AR3 GE0/0/0: 192.168.23.3/24
...

# Generated Commands for AR1
interface GigabitEthernet0/0/0
ip address 192.168.12.1 255.255.255.0
quit
```

#### Scenario B: OSPF Configuration
```
[USER INPUT]
Configure OSPF routing:
- Process ID: 1
- Area: 0
- Networks: 192.168.0.0 0.0.255.255

# Generated Commands for AR1
ospf 1
area 0
network 192.168.12.0 0.0.0.255
quit
quit
```

#### Scenario C: Custom Commands
```
[USER INPUT]
Enter custom commands for AR1 (one per line):
interface LoopBack0
ip address 1.1.1.1 255.255.255.255
quit

# Applying to device...
```

### Configuration Result Example
```
# Configuration Results

## AR1
| Status      | Success      |
|-------------|--------------|
| Commands    | 3 executed   |
| Saved       | Yes          |
| Time        | 2.5s         |

Output:
[AR1]system-view
[AR1]interface GigabitEthernet0/0/0
[AR1-GigabitEthernet0/0/0]ip address 192.168.12.1 255.255.255.0
[AR1-GigabitEthernet0/0/0]quit
Configuration saved successfully.

## Summary
- Devices configured: 4
- Total commands: 12
- All configurations saved
```

---

## Step 4: Configuration Verification (MANDATORY!)

### Objective
Verify that the configuration was applied correctly. **MUST verify after every configuration!**

### Verification Methods (Use Both if Possible):

**Method 1: Check Routing Table**
```
display ip routing-table
```
- Verify OSPF routes are gone (if deleting OSPF)
- Verify static routes are present (if configuring static routes)

**Method 2: Check Current Configuration**
```
display current-configuration
```
- Display full current configuration
- Compare with planned configuration

### Verification Process

1. **After applying configuration:**
   - Wait 2-5 seconds for routing table to update
   - Run verification commands
   - Display results to user
   - Confirm configuration matches requirements

2. **For Static Route Verification:**
   - Check for `Static` in routing table output
   - Confirm next-hop IP is correct
   - Confirm destination network is correct

3. **For OSPF Removal Verification:**
   - Confirm no `OSPF` entries in routing table
   - Confirm OSPF process is not running

### Example Verification Output Check

**Good Result (Static Route Present):**
```
Destination/Mask    Proto   Pre  Cost      Flags NextHop         Interface
        2.2.2.2/32  Static  60   0          RD   10.1.12.2       GigabitEthernet0/0/0
```

**Good Result (OSPF Removed):**
```
No OSPF entries found in routing table
```

---

## Complete Workflow Example

### User Request
```
/ensp-agent full
```

### Agent Execution

#### Phase 1: Discovery
```
# Step 1: Discovering Network Topology

Scanning topo/ directory...
Found: topo/t1.topo

Parsing topology file...
Detected 4 devices, 3 connections

## Topology Summary
- AR1 (AR2220) - Port 2000
- AR2 (AR2220) - Port 2001
- AR3 (AR2220) - Port 2002
- AR4 (AR2220) - Port 2003

Connections: AR1 <-> AR2 <-> AR3 <-> AR4
```

#### Phase 2: Connection
```
# Step 2: Establishing Device Connections

[ASK USER]
Based on the topology, I found these device ports:
- AR1: 2000
- AR2: 2001
- AR3: 2002
- AR4: 2003

Which devices do you want to connect? (Enter "all" or specific device names)

> all

Testing connectivity...
- AR1: Connected (12ms)
- AR2: Connected (15ms)
- AR3: Connected (11ms)
- AR4: Connected (14ms)

All devices reachable. Ready for configuration.
```

#### Phase 3: Configuration
```
# Step 3: Configure Devices

[ASK USER]
What configuration would you like to apply?

1. Basic IP addressing (auto-generate based on topology)
2. Custom configuration for each device
3. Apply configuration from file

> 1

Generating IP addressing scheme:
- AR1 GE0/0/0: 192.168.12.1/24
- AR2 GE0/0/0: 192.168.12.2/24
- AR2 GE0/0/1: 192.168.23.2/24
- AR3 GE0/0/0: 192.168.23.3/24
- AR3 GE0/0/1: 192.168.34.3/24
- AR4 GE0/0/0: 192.168.34.4/24

Do you want to apply this configuration? (yes/no)

> yes

Applying configuration...
[AR1] Configuring... Done
[AR2] Configuring... Done
[AR3] Configuring... Done
[AR4] Configuring... Done

# Configuration Complete

All 4 devices configured successfully.
Configurations saved to startup-config.
```

---

## MCP Tool Reference

| Tool | Description | Step |
|------|-------------|------|
| `init-project` | Initialize and scan project | 1 |
| `load-topology` | Load .topo file | 1 |
| `list-devices` | List discovered devices | 1 |
| `get-topology-info` | Get topology summary | 1 |
| `test-connectivity` | Test device connection | 2 |
| `configure-device-by-name` | Configure single device | 3 |
| `batch-configure` | Configure multiple devices | 3 |
| `show-device-by-name` | Execute show commands | 3 |
| `save-to-file` | Save configuration backup | 3 |

---

## Important Notes

### Read-Only Topology
- The `.topo` files should NEVER be modified
- All discovery is done through parsing, not editing
- Parsed data is cached in `data/topology.json`

### User Input Requirements
- Step 2 requires user to confirm/input device ports
- Step 3 requires user to specify configuration requirements
- Always confirm before applying configuration

### Safety Measures
1. Always test connectivity before configuration
2. Show generated commands before execution
3. Require user confirmation for critical changes
4. Save configuration after each successful change
5. **MANDATORY verification after configuration**
6. **MANDATORY multiple `sys` commands to enter system view**

### AP Device (AP2050) Special Rules

- **NEVER send `reboot` via script**: eNSP AP2050 cannot reliably reboot via Telnet command. It will likely hang the device. After configuring AP, only `save` the config, then prompt the user to manually restart the AP in the eNSP GUI (right-click → restart).
- **AP config requires reboot to take effect**: `ap-address` commands (static IP, gateway, AC address) are written to config but don't apply until the AP is rebooted.
- **Verification strategy**: After configuring AP, use `display ap-address` to confirm config is written. Then tell the user to manually reboot. After reboot, user can `ping` gateway and AC address from AP to verify.
- **AP boots slowly**: AP2050 in eNSP takes 60+ seconds to boot. During boot, Telnet shows `#` (busybox shell). Wait for `<Huawei>` prompt before sending commands.

### Error Handling
- If device unreachable, skip and continue with others
- If command fails, log error and report
- Always provide rollback information

---

## File Structure

```
ensp-mcp/
├── topo/
│   └── *.topo           # Topology files (READ ONLY)
├── data/
│   └── topology.json    # Cached topology data
├── ensp/
│   └── src/ensp/
│       ├── server.py    # MCP server
│       ├── topo_parser.py
│       ├── device_manager.py
│       └── connection.py
├── ensp-config.skill.md # Basic configuration skill
└── ensp-agent.skill.md  # This agent workflow skill
```

## Related Skills

- `/ensp-config` - Basic single-device configuration
- `/ensp-agent` - This workflow-based agent skill
