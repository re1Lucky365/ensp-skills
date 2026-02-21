# eNSP Network Device Configuration Skill

This skill helps you configure Huawei network devices in eNSP simulator through Telnet connection.

## Usage

```
/ensp-config <port> <commands>
```

## Parameters

- `port`: Telnet port number (e.g., 2000, 2001, 2002...)
- `commands`: Configuration commands to execute

## Prerequisites

### 1. Python Environment

This project uses Python 3.13 with conda. Run Python directly:

```bash
# Windows - Direct Python path
C:/ProgramData/miniconda3/python.exe <script>.py

# Or activate conda environment first
conda activate base
python <script>.py
```

**Note**: Python 3.13 removed the `telnetlib` module. This project uses a custom `socket`-based Telnet client implementation.

### 2. eNSP Device Connection

eNSP devices can be connected via:
- **Telnet**: Default protocol, port mapped to localhost (127.0.0.1:2000, 2001, etc.)
- **SSH**: Requires additional configuration (see `ensp_server.py` for SSH implementation)

## Quick Start

### Configure a Single Device

Edit and run the configuration script:

```python
# ensp_config.py - Basic usage
HOST = "127.0.0.1"  # Localhost
PORT = 2000         # eNSP device port

# Run the script
# C:/ProgramData/miniconda3/python.exe ensp_config.py
```

### Common Configuration Commands

```python
# Enter system view
system-view

# Configure Loopback interface (Layer 3)
interface LoopBack 0
ip address 1.1.1.1 255.255.255.255
quit

# Configure VLAN
vlan 10
description VLAN_10
quit

# Configure VLANIF interface
interface Vlanif 10
ip address 192.168.10.1 255.255.255.0
quit

# Save configuration
quit
save
y
```

## Important Notes

### Device Interface Types

| Router Model | Ethernet Interface | Supports IP? |
|--------------|-------------------|--------------|
| AR201 | Ethernet0/0/x | NO (Layer 2 only) |
| AR2220+ | GigabitEthernet0/0/x | YES (Layer 3) |

For AR201 and similar low-end routers:
- Ethernet interfaces are Layer 2 only
- Use **Loopback** interfaces for IP configuration
- Or use VLAN + VLANIF for Layer 3 routing

### Connection Flow

```
1. Connect via Telnet (socket)
2. Send '\n' to activate session
3. Wait for login prompt (if required)
4. Enter system-view mode
5. Execute configuration commands
6. Save configuration
7. Close connection
```

## Script Templates

### Basic Telnet Client Class

```python
import socket
import time

class TelnetClient:
    def __init__(self, host, port, timeout=10):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(timeout)
        self.sock.connect((host, port))

    def send_cmd(self, cmd):
        self.sock.sendall(cmd.encode('ascii') + b'\n')

    def read(self, timeout=1):
        time.sleep(timeout)
        try:
            data = self.sock.recv(65535)
            return data.decode('gbk', errors='ignore')
        except socket.timeout:
            return ""

    def close(self):
        self.sock.close()
```

### Device Configuration Function

```python
def configure_device(host, port, commands):
    tn = TelnetClient(host, port)

    # Activate session
    tn.send_cmd('')
    tn.read(1)

    # Exit to user view (in case already in config mode)
    tn.send_cmd('quit')
    tn.read(0.5)
    tn.send_cmd('quit')
    tn.read(0.5)

    # Enter system view
    tn.send_cmd('system-view')
    tn.read(1.5)

    # Execute commands
    for cmd in commands:
        tn.send_cmd(cmd)
        output = tn.read(0.8)
        print(f"{cmd}: {output}")

    # Save configuration
    tn.send_cmd('quit')
    tn.read(0.5)
    tn.send_cmd('save')
    tn.read(1)
    tn.send_cmd('y')
    tn.read(2)

    tn.close()
```

## Example: Configure Multiple Loopback Interfaces

```python
if __name__ == "__main__":
    HOST = "127.0.0.1"
    PORT = 2000

    # Configure multiple Loopback interfaces
    commands = [
        'interface LoopBack 0',
        'ip address 1.1.1.1 255.255.255.255',
        'quit',
        'interface LoopBack 1',
        'ip address 192.168.10.1 255.255.255.0',
        'quit',
    ]

    configure_device(HOST, PORT, commands)
```

## Troubleshooting

### "Unrecognized command" Error

- **Cause**: Usually occurs with Ethernet interfaces on low-end routers
- **Solution**: Use Loopback interfaces instead

### Encoding Issues

- **Cause**: Windows console uses GBK, Python may use UTF-8
- **Solution**: Decode with `'gbk', errors='ignore'`

### Connection Timeout

- **Cause**: eNSP device not started or wrong port
- **Solution**: Verify device is running in eNSP, check port mapping

## File Structure

```
ensp-mcp/
├── ensp_config.py      # Telnet configuration script (socket-based)
├── ensp_server.py      # MCP server with SSH support (paramiko)
└── ensp-config.skill.md # This skill documentation
```
