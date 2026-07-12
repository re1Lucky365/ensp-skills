# -*- coding: utf-8 -*-
"""
telnet_configure.py — generic eNSP config-deployment framework.

Four iron rules enforced:
  1. Enter system-view first; close loop system-view → cmds → return → save → Y
  2. [Y/N] prompts must answer Y (handled once inside send_cmd)
  3. Read echo after every command
  4. Echo with Error/Unrecognized/Incomplete is a failure

Usage:
    from telnet_configure import run_pipeline

    PLAN = {
        "AR2":    (2003, AR2_COMMANDS),
        "AR1":    (2002, AR1_COMMANDS),
        "LSW1":   (2000, LSW_COMMANDS),
        "AC6005": (2001, AC_COMMANDS),
    }
    run_pipeline(PLAN, host="127.0.0.1")
"""
import socket, time, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def read_all(sock, wait=0.5):
    time.sleep(wait)
    out = b""
    sock.setblocking(False)
    try:
        while True:
            d = sock.recv(65535)
            if not d: break
            out += d
    except BlockingIOError:
        pass
    finally:
        sock.setblocking(True); sock.settimeout(10)
    return out.decode("gbk", errors="ignore")


def send_cmd(sock, cmd, wait=1.0):
    sock.sendall((cmd + "\n").encode("ascii", errors="ignore"))
    out = read_all(sock, wait)
    # Handle [Y/N] exactly once; double Y on save triggers "Invalid file name"
    if any(k in out for k in ["[Y/N]", "[y/n]", "(y/n)", "Y/N]:"]):
        sock.sendall(b"Y\n")
        out += read_all(sock, 1.0)
    return out


def configure_device(name, port, commands, host="127.0.0.1"):
    print(f"\n{'='*60}\n  Configure {name} (port {port})\n{'='*60}")
    errors = []
    try:
        sock = socket.create_connection((host, port), 10)
        print("  [connected]")
    except Exception as e:
        print(f"  [connect failed] {e}")
        return False

    # wake + enter view
    send_cmd(sock, "", 1.5)
    send_cmd(sock, "", 0.5)
    send_cmd(sock, "return", 0.8)
    out = send_cmd(sock, "system-view", 1.5)
    if "Error" in out and "Unrecognized" in out:
        print("  [ERROR] system-view failed")
        sock.close(); return False

    # deploy commands
    for cmd in commands:
        out = send_cmd(sock, cmd, 0.8)
        if any(kw in out for kw in ["Error:", "Unrecognized", "Incomplete"]):
            if "already" in out.lower() or "exist" in out.lower():
                print(f"  [ WARN] {cmd}  (already exists)")
            else:
                errors.append({"cmd": cmd, "output": out.strip()[-200:]})
                print(f"  [FAIL] {cmd}")
                print(f"         {out.strip()[-160:]}")
        else:
            print(f"  [  OK] {cmd}")

    # exit + save
    send_cmd(sock, "return", 0.8)
    out = send_cmd(sock, "save", 2.0)
    # send_cmd already handled the first [Y/N]; do not send Y again here
    time.sleep(1); out += read_all(sock, 1.0)
    if "successfully" in out.lower() or "saved" in out.lower():
        print("  [saved]")
    else:
        print(f"  [save] {out.strip()[-100:]}")

    sock.close()
    if errors:
        print(f"\n  WARNING: {len(errors)} failure(s)")
        for e in errors:
            print(f"    - {e['cmd']}: {e['output'][:120]}")
        return False
    print(f"  OK: {len(commands)} commands")
    return True


def run_pipeline(plan, host="127.0.0.1"):
    """plan = {device_name: (port, [commands])}"""
    results = {}
    for name, (port, cmds) in plan.items():
        results[name] = configure_device(name, port, cmds, host=host)
    print(f"\n{'='*60}\n  Summary\n{'='*60}")
    for n, ok in results.items():
        print(f"  {n}: {'OK' if ok else 'FAILED'}")
    return results


# ---- read-only query helper (no system-view) ----
def query(port, cmds, host="127.0.0.1"):
    sock = socket.create_connection((host, port), 10)
    send_cmd(sock, "", 0.5); send_cmd(sock, " ", 0.2); send_cmd(sock, "q", 0.2)  # flush More
    send_cmd(sock, "return", 0.5)
    out = ""
    for c in cmds:
        out += f"\n>>> {c}\n"
        out += send_cmd(sock, c, 1.5)
    sock.close()
    return out


if __name__ == "__main__":
    print("This is a library, import it. See SKILL.md for usage.")
