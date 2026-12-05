"""The skills and the plugin as their readers take them: each SKILL.md's frontmatter passes the rules Codex's skill
validator (quick_validate.py) holds it to (a hyphen-case name of 64 characters at most, the folder's own; a
description of 1024 characters at most with no angle brackets; no other keys than it allows), each skill's
agents/openai.yaml names it, and the plugin's JSON files parse and agree on the plugin's name. The 1024 limit was
passed once with nothing to say so: the docs still said both skills were under it.

    python tests/manifest_test.py
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {"name", "description", "license", "allowed-tools", "metadata"}
DESCRIPTION_MOST, NAME_MOST = 1024, 64


def frontmatter(text):
    """{key: value} of a SKILL.md's frontmatter (one line a key, as these files write it); ValueError without one."""
    if not text.startswith("---\n"):
        raise ValueError("no frontmatter")
    end = text.find("\n---", 4)
    if end < 0:
        raise ValueError("the frontmatter is not closed")
    out = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.startswith((" ", "\t")):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"not a key: {line!r}")
        out[key.strip()] = value.strip().strip('"').strip("'")
    return out


def problems():
    found = []
    skills = sorted(p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file())
    if not skills:
        found.append("no skills found")
    for folder in skills:
        where = f"skills/{folder.name}/SKILL.md"
        try:
            fm = frontmatter((folder / "SKILL.md").read_text(encoding="utf-8"))
        except ValueError as e:
            found.append(f"{where}: {e}")
            continue
        extra = set(fm) - ALLOWED
        if extra:
            found.append(f"{where}: keys the validator refuses: {sorted(extra)}")
        name, description = fm.get("name", ""), fm.get("description", "")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > NAME_MOST:
            found.append(f"{where}: the name {name!r} is not hyphen-case of {NAME_MOST} characters at most")
        if name != folder.name:
            found.append(f"{where}: the name {name!r} is not the folder's, {folder.name!r}")
        if not description:
            found.append(f"{where}: no description")
        if len(description) > DESCRIPTION_MOST:
            found.append(f"{where}: the description is {len(description)} characters, over {DESCRIPTION_MOST}")
        if "<" in description or ">" in description:
            found.append(f"{where}: the description holds an angle bracket")
        lines = (folder / "SKILL.md").read_text(encoding="utf-8").count("\n")
        if lines > 500:
            found.append(f"{where}: {lines} lines, over CONTRIBUTING's 500")
        agent = folder / "agents" / "openai.yaml"
        if not agent.is_file():
            found.append(f"skills/{folder.name}/agents/openai.yaml is missing")
        else:
            text = agent.read_text(encoding="utf-8")
            for key in ("display_name", "short_description", "default_prompt"):
                if not re.search(rf"^\s+{key}:\s*\S", text, re.M):
                    found.append(f"skills/{folder.name}/agents/openai.yaml: no {key}")
            if f"${name}" not in text:
                found.append(f"skills/{folder.name}/agents/openai.yaml: the prompt does not name ${name}")
    try:
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return found + [f".claude-plugin: {e}"]
    names = [p.get("name") for p in market.get("plugins", [])]
    if plugin.get("name") not in names:
        found.append(f".claude-plugin: marketplace.json lists {names}, not plugin.json's {plugin.get('name')!r}")
    icon = plugin.get("icon")
    if icon and not (ROOT / icon).is_file():
        found.append(f".claude-plugin/plugin.json: no icon at {icon}")
    return found


def main():
    found = problems()
    for line in found:
        print("WRONG", line)
    print("manifests:", "all hold" if not found else "FAILED")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
