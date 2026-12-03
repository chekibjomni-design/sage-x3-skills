#!/usr/bin/env python3
"""Validate plugin manifests and SKILL.md front matter."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []

market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
for key in ("name", "owner", "plugins"):
    if key not in market:
        errors.append(f"marketplace.json: missing '{key}'")

for entry in market.get("plugins", []):
    pdir = ROOT / entry["source"]
    manifest = json.loads((pdir / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    if manifest.get("name") != entry["name"]:
        errors.append(f"{entry['name']}: plugin.json name '{manifest.get('name')}' differs from marketplace entry")

    skills = sorted((pdir / "skills").glob("*/SKILL.md"))
    if not skills:
        errors.append(f"{entry['name']}: no skills found")
    for skill in skills:
        text = skill.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        rel = skill.relative_to(ROOT)
        if not m:
            errors.append(f"{rel}: missing YAML front matter")
            continue
        fm = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
        name = fm.get("name", "").strip()
        desc = fm.get("description", "").strip()
        if name != skill.parent.name:
            errors.append(f"{rel}: name '{name}' must equal folder '{skill.parent.name}'")
        if not re.fullmatch(r"[a-z0-9-]{1,64}", name):
            errors.append(f"{rel}: invalid name '{name}'")
        if not desc or len(desc) > 1024:
            errors.append(f"{rel}: description missing or longer than 1024 characters")
        if re.search(r"(?i)password\s*=\s*[^<\s]", text):
            errors.append(f"{rel}: looks like a real password")
        print(f"ok  {rel}")

if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print("All skills valid.")
