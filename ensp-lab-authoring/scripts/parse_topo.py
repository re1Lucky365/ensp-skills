# -*- coding: utf-8 -*-
"""
parse_topo.py — parse eNSP .topo, emit markdown tables of devices/links/MACs.

CLI:
    python parse_topo.py <path/to/xxx.topo>

As a module:
    from parse_topo import parse_topo
    data = parse_topo("xxx.topo")
    # data = {"devices": [...], "lines": [...], "txttips": [...]}
"""
import sys, os, io, argparse
import xml.etree.ElementTree as ET

# eNSP .topo is UTF-16 or ISO-8859; try both
def load_xml(path):
    for enc in ("utf-16", "utf-8", "iso-8859-1"):
        try:
            with open(path, "r", encoding=enc) as f:
                return ET.fromstring(f.read())
        except Exception:
            continue
    raise RuntimeError("cannot parse topo file")


# model → [(iface_type, start_num, count), ...]  (srcIndex accumulates within slot)
MODEL_IFACE_MAP = {
    "AR2220":   [("GE", 0, 1), ("GE", 1, 2)],              # G0/0/0 ; G0/0/1,G0/0/2
    "AC6005":   [("GE", 1, 8)],                            # G0/0/1..G0/0/8
    "AD9430":   [("GE", 0, 28)],                           # G0/0/0..G0/0/27
    "R250D":    [("GE", 0, 1)],                            # G0/0/0
    "S3700":    [("Ethernet", 1, 22), ("GE", 1, 2)],       # E0/0/1..22 ; G0/0/1..2
    "S5700":    [("GE", 1, 24)],                           # approximate; adjust per actual variant
    "STA":      [],
}


def index_to_iface(model, idx):
    """Convert (model, srcIndex) → 'GigabitEthernet0/0/X' or 'Ethernet0/0/X'."""
    blocks = MODEL_IFACE_MAP.get(model, [("GE", 0, 32)])
    remaining = idx
    for iface_type, start_num, count in blocks:
        if remaining < count:
            n = start_num + remaining
            prefix = "GigabitEthernet" if iface_type == "GE" else iface_type
            return f"{prefix}0/0/{n}"
        remaining -= count
    return f"Unknown(index={idx})"


def parse_topo(path):
    root = load_xml(path)
    devices = []
    for dev in root.findall("./devices/dev"):
        devices.append({
            "id": dev.get("id"),
            "name": dev.get("name"),
            "model": dev.get("model"),
            "com_port": dev.get("com_port"),
            "system_mac": dev.get("system_mac"),
            "settings": dev.get("settings", ""),
        })

    id_to_dev = {d["id"]: d for d in devices}

    lines = []
    for ln in root.findall("./lines/line"):
        src_id = ln.get("srcDeviceID")
        dst_id = ln.get("destDeviceID")
        pair = ln.find("./interfacePair")
        if pair is None: continue
        src_idx = int(pair.get("srcIndex", "0"))
        dst_idx = int(pair.get("tarIndex", "0"))
        src_dev = id_to_dev.get(src_id)
        dst_dev = id_to_dev.get(dst_id)
        if not src_dev or not dst_dev: continue
        lines.append({
            "src_name": src_dev["name"],
            "src_model": src_dev["model"],
            "src_iface": index_to_iface(src_dev["model"], src_idx),
            "dst_name": dst_dev["name"],
            "dst_model": dst_dev["model"],
            "dst_iface": index_to_iface(dst_dev["model"], dst_idx),
        })

    txttips = []
    for tip in root.findall("./txttips/txttip"):
        txttips.append(tip.get("content", ""))

    return {"devices": devices, "lines": lines, "txttips": txttips}


def to_markdown(data, topo_path=""):
    out = io.StringIO()
    out.write(f"# Topology parse: {os.path.basename(topo_path)}\n\n")
    out.write("## Device list\n\n")
    out.write("| Name | Model | Telnet port | System MAC |\n")
    out.write("|------|-------|-------------|------------|\n")
    for d in data["devices"]:
        if d["model"] == "STA": continue
        out.write(f"| {d['name']} | {d['model']} | {d['com_port']} | {d['system_mac']} |\n")

    out.write("\n## Physical links\n\n")
    out.write("| Src device | Src iface | Dst device | Dst iface |\n")
    out.write("|------------|-----------|------------|-----------|\n")
    for ln in data["lines"]:
        out.write(f"| {ln['src_name']} ({ln['src_model']}) | {ln['src_iface']} "
                  f"| {ln['dst_name']} ({ln['dst_model']}) | {ln['dst_iface']} |\n")

    if data["txttips"]:
        out.write("\n## Topology annotations (author notes, may be stale/contradictory)\n\n")
        for i, t in enumerate(data["txttips"], 1):
            out.write(f"**Note {i}**:\n```\n{t}\n```\n\n")
    return out.getvalue()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("topo", help="path to .topo file")
    p.add_argument("-o", "--out", help="output markdown file (default: stdout)")
    args = p.parse_args()

    data = parse_topo(args.topo)
    md = to_markdown(data, args.topo)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"[wrote] {args.out}")
    else:
        sys.stdout.buffer.write(md.encode("utf-8"))


if __name__ == "__main__":
    main()
