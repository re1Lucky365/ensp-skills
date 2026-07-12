# -*- coding: utf-8 -*-
"""
archive_to_kb.py — one-shot: register a skill into the personal knowledge base.

Does three things:
  1. Generate skill card at 个人知识库/skills/<name>.md (from template)
  2. Append a line under the given category in 个人知识库/index.md
  3. Append a dated entry to 个人知识库/log.md

Usage:
    python archive_to_kb.py \
        --skill-dir "/path/to/ensp-skills/<name>" \
        --kb-dir "/path/to/your-personal-kb" \
        --category "Ops / Network" \
        --one-line "zero-tutorial eNSP lab full pipeline"
"""
import argparse, os, re, datetime, sys
from pathlib import Path


CARD_TEMPLATE = """---
name: {name}
name_zh: {name_zh}
status: working
type: skill
skill_type: standalone
location: collection
path: {rel_path}
tags: [{tags}]
last_verified: {today}
---

> 📂 [Open in Explorer]({skill_uri}) | Path: `{rel_path}`

## What

{description}

## How to invoke

- Read `SKILL.md` for the 5-phase workflow
- See `examples/` for first validation run

## Dependencies

- Python 3.x (`C:/ProgramData/miniconda3/python.exe`)
- python-docx / matplotlib / Pillow
- eNSP + VirtualBox

## I/O

- In: .topo + optional vrpcfg.zip
- Out: deployment-guide md, live-configured devices, tutorial docx, summary md, architecture PNG

## Known issues

- eNSP R250D + STA WPA handshake simulator bug; STA can't DHCP (static-IP workaround)
- Windows cairo install painful; use matplotlib for architecture diagrams

## Related

- `[[ensp-skills]]`
- `[[courseware-template]]`
"""


def read_skill_meta(skill_dir):
    """Read name / description from SKILL.md frontmatter."""
    skill_md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.exists(skill_md):
        raise RuntimeError(f"no SKILL.md in {skill_dir}")
    with open(skill_md, "r", encoding="utf-8") as f:
        content = f.read()
    name_match = re.search(r"^name:\s*(\S+)", content, re.M)
    desc_match = re.search(r"^description:\s*(.+?)(?=\n[a-z_-]+:|\n---)", content, re.M | re.S)
    return {
        "name": name_match.group(1) if name_match else os.path.basename(skill_dir),
        "description": (desc_match.group(1).strip() if desc_match else "").replace("\n", " "),
    }


def write_card(kb_dir, meta, name_zh, tags, one_line, skill_dir):
    today = datetime.date.today().isoformat()
    card_dir = os.path.join(kb_dir, "skills")
    os.makedirs(card_dir, exist_ok=True)
    card_path = os.path.join(card_dir, f"{meta['name']}.md")

    skill_path = Path(skill_dir).resolve()
    body = CARD_TEMPLATE.format(
        name=meta["name"],
        name_zh=name_zh,
        tags=", ".join(tags),
        today=today,
        description=meta["description"] or one_line,
        rel_path=skill_path.name,
        skill_uri=skill_path.as_uri(),
    )
    with open(card_path, "w", encoding="utf-8") as f:
        f.write(body)
    print(f"[wrote card] {card_path}")
    return card_path


def append_index(kb_dir, meta, category, one_line):
    """Append a line under ## Skills → ### <category> in index.md."""
    idx = os.path.join(kb_dir, "index.md")
    if not os.path.exists(idx):
        print(f"[WARN] {idx} not found; skip index update")
        return
    with open(idx, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # locate ### <category> within the Skills chapter
    line = f"- [{meta['name']}](skills/{meta['name']}.md) — working · {one_line}\n"
    inserted = False
    for i, ln in enumerate(lines):
        if ln.strip().startswith(f"### {category}") and "Skills" in "".join(lines[:i]):
            # find the end of this section (next ### or ##)
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith(("##", "###")):
                j += 1
            # skip trailing blank lines
            while j > i and lines[j - 1].strip() == "":
                j -= 1
            lines.insert(j, line)
            inserted = True
            break

    if not inserted:
        # category not found → append to end of ## Skills
        print(f"[WARN] category '{category}' not found, appending to end of Skills section")
        for i, ln in enumerate(lines):
            if ln.strip() == "## Skills":
                j = i + 1
                while j < len(lines) and not lines[j].strip().startswith("## "):
                    j += 1
                lines.insert(j, line)
                inserted = True
                break

    if inserted:
        with open(idx, "w", encoding="utf-8") as f:
            f.writelines(lines)
        print(f"[updated] {idx}")


def append_log(kb_dir, meta, one_line):
    log = os.path.join(kb_dir, "log.md")
    today = datetime.date.today().isoformat()
    entry = f"\n## [{today}] archive | {meta['name']} — {one_line}\n"
    with open(log, "a", encoding="utf-8") as f:
        f.write(entry)
    print(f"[appended] {log}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--skill-dir", required=True)
    p.add_argument("--kb-dir", required=True)
    p.add_argument("--name-zh", default="")
    p.add_argument("--tags", default="ensp, automation, documentation")
    p.add_argument("--category", default="Ops / Network")
    p.add_argument("--one-line", default="")
    args = p.parse_args()

    meta = read_skill_meta(args.skill_dir)
    name_zh = args.name_zh or meta["name"].replace("-", " ")
    tags = [t.strip() for t in args.tags.split(",")]
    one_line = args.one_line or meta["description"][:80]

    write_card(args.kb_dir, meta, name_zh, tags, one_line, args.skill_dir)
    append_index(args.kb_dir, meta, args.category, one_line)
    append_log(args.kb_dir, meta, one_line)
    print("\nDone.")


if __name__ == "__main__":
    main()
