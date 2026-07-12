# -*- coding: utf-8 -*-
"""
vbox_cleanup.py — detect and remove VirtualBox residues that block eNSP startup.

Lists:
  - <inaccessible> zombie VMs
  - weirdly-named VMs (e.g. "1") that don't match Base/Clone convention
  - media with State=inaccessible or locked write

Interactive / --apply flag to execute cleanup.

Usage:
    python vbox_cleanup.py              # dry run — list only
    python vbox_cleanup.py --apply      # perform cleanup
"""
import subprocess, re, sys, os, argparse

VBOX = r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"


def vbox(*args):
    return subprocess.run([VBOX, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def list_vms():
    """Return [(name, uuid, kind)] where kind ∈ {normal, inaccessible, weird}."""
    r = vbox("list", "vms")
    out = []
    for line in r.stdout.splitlines():
        m = re.match(r'"([^"]+)"\s+\{([0-9a-f-]+)\}', line)
        if not m: continue
        name, uuid = m.group(1), m.group(2)
        if name == "<inaccessible>":
            out.append((name, uuid, "inaccessible"))
        elif len(name) <= 2 or name in ("1", "0", "test"):
            out.append((name, uuid, "weird"))
        else:
            out.append((name, uuid, "normal"))
    return out


def list_hdds_problematic():
    """Return [(uuid, state, location)] only for problematic media."""
    r = vbox("list", "hdds")
    hdds = []
    cur = {}
    for line in r.stdout.splitlines():
        if line.startswith("UUID:"):
            if cur: hdds.append(cur)
            cur = {"uuid": line.split(":", 1)[1].strip()}
        elif line.startswith("State:"):
            cur["state"] = line.split(":", 1)[1].strip()
        elif line.startswith("Location:"):
            cur["location"] = line.split(":", 1)[1].strip()
    if cur: hdds.append(cur)
    bad = []
    for h in hdds:
        if h.get("state") == "inaccessible":
            bad.append((h["uuid"], h["state"], h.get("location", "")))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="actually perform cleanup")
    args = ap.parse_args()

    if not os.path.exists(VBOX):
        print(f"[ERROR] VBoxManage.exe not found at {VBOX}")
        sys.exit(1)

    print("=" * 60)
    print("  VirtualBox residue audit")
    print("=" * 60)

    vms = list_vms()
    targets_vm = [v for v in vms if v[2] != "normal"]
    if targets_vm:
        print(f"\n[VMs to clean: {len(targets_vm)}]")
        for name, uuid, kind in targets_vm:
            print(f"  - {kind}: {name} {{{uuid}}}")
    else:
        print("\n[no VMs need cleanup]")

    hdds = list_hdds_problematic()
    if hdds:
        print(f"\n[media to clean: {len(hdds)}]")
        for uuid, state, loc in hdds:
            print(f"  - {state}: {uuid}  [{loc}]")
    else:
        print("\n[no problematic media]")

    if not (targets_vm or hdds):
        print("\nEnvironment is clean.")
        return

    if not args.apply:
        print("\n[dry-run] re-run with --apply to execute cleanup")
        return

    print("\n[applying cleanup]")
    for name, uuid, kind in targets_vm:
        args_delete = ["--delete"] if kind == "weird" else []
        r = vbox("unregistervm", f"{{{uuid}}}", *args_delete)
        print(f"  unregister {name}: rc={r.returncode}  {(r.stderr or r.stdout).strip()[:150]}")

    for uuid, _, _ in hdds:
        r = vbox("closemedium", "disk", f"{{{uuid}}}")
        print(f"  closemedium {uuid}: rc={r.returncode}  {(r.stderr or r.stdout).strip()[:150]}")

    print("\n[done — restart eNSP and retry]")


if __name__ == "__main__":
    main()
