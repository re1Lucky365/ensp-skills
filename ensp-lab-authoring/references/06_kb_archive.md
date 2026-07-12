# Phase 6 — Archive to personal KB

## KB structure (`<your-kb-dir>`, e.g. `~/knowledge-base`)

```
个人知识库/
├── CLAUDE.md              machine-readable protocol
├── index.md               index (append a line per new card)
├── log.md                 archive timeline (append a dated line)
├── skills/                skill cards (single md file)
├── projects/              project cards
├── retrospectives/        lesson-learned cards ("what pitfalls we hit")
├── improvements/          proposed improvements (target a project/skill)
├── attachments/           images/videos referenced by cards
├── templates/             card templates (skill.md / project.md / retrospective.md)
└── raw/                   incubator for pre-promotion drafts
```

## Archive this skill into KB

Target locations:
- Code: `<this-repo>/ensp-lab-authoring/`
- KB card: `<your-kb-dir>/skills/ensp-lab-authoring.md`

### Skill card template

Copy `个人知识库/templates/skill.md` and fill:

```markdown
---
name: ensp-lab-authoring
name_zh: eNSP 实验从零到成文
status: working
type: skill
skill_type: standalone
location: collection
path: ensp-skills/ensp-lab-authoring
tags: [ensp, network, huawei, automation, documentation, docx, kb]
last_verified: 2026-04-22
reusable: [telnet_configure, parse_topo, make_docx, vbox_cleanup]
---

> 📂 [Open in Explorer](file:///<absolute-path-to>/ensp-skills/ensp-lab-authoring) | Path: `ensp-skills/ensp-lab-authoring`

## What

For eNSP labs without tutorial (only `.topo`): full pipeline from **paper recon → env precheck → real deploy → verify/debug → docx + md + diagrams**. First validated on Lab 309 (WLAN agile-distributed).

## How to invoke

- Trigger phrases: "design + run + document this lab", "no tutorial, figure it out from .topo"
- Enter via `SKILL.md` and follow 5 phases
- Scripts: `parse_topo.py`, `telnet_configure.py`, `make_docx.py`

## Dependencies

- Python 3.13+, `python-docx`, `matplotlib`, `Pillow`
- eNSP + VirtualBox
- Windows

## I/O

- In: `.topo` XML + optional `vrpcfg.zip`
- Out: deployment guide md, live-configured devices, tutorial docx, summary md, architecture PNG/SVG

## Known issues

- eNSP R250D + built-in STA: WPA 4-way handshake simulator bug, STA can't DHCP. Workaround: static IP for data-plane verification.
- Windows cairo install painful → **deprecated cairosvg/svglib**, use matplotlib direct PNG.

## Related

- `[[ensp-skills]]` — base telnet automation
- `[[courseware-template]]` — docx style contract
- `[[retro_lab_309_ensp_bugs_20260422]]` (suggested) — eNSP simulator bug retrospective
```

## Update index.md

Under `## Skills` → `### Ops / Network`, append:

```markdown
- [ensp-lab-authoring](skills/ensp-lab-authoring.md) — working · ensp, documentation · zero-tutorial eNSP lab full pipeline (paper → real → docx+md+diagrams)
```

## Update log.md

Append:

```markdown
## [2026-04-22] archive | ensp-lab-authoring — zero-tutorial eNSP lab pipeline skill, validated on Lab 309
```

## Optional: retrospective card

If the lab hit notable pitfalls (like eNSP R250D WPA bug), create a separate retrospective card:

```
个人知识库/retrospectives/retro_lab_309_ensp_bugs_20260422.md
```

Content focuses on **pitfalls + lessons + reusable patterns**, not the skill's usage.

Worth recording from this lab:
1. eNSP tunnel-forwarding needs service VLAN on trunk (simulator delta from real hw)
2. R250D + STA WPA-handshake simulator bug
3. VBox zombie-clone cleanup (general ops)

## One-shot archive script

See `scripts/archive_to_kb.py`. Does:

1. Take skill dir basename as `name`
2. Extract `description` from `SKILL.md` frontmatter → card's `## What` header
3. Generate skill card at `个人知识库/skills/<name>.md`
4. Append index.md line
5. Append log.md entry

Usage:

```bash
python scripts/archive_to_kb.py \
  --skill-dir "/path/to/ensp-skills/ensp-lab-authoring" \
  --kb-dir "/path/to/your-personal-kb" \
  --category "Ops / Network"
```
