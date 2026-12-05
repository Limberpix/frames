#!/usr/bin/env python3
"""The project's version: raise it on every update, and check it is raised and written the same everywhere.

Every update to main gets a version of its own (major.minor.patch) and a CHANGELOG section with its date. An
update raises patch (0.1.0, 0.1.1, 0.1.2); minor or major only for a larger step.

    python tools/version.py bump patch|minor|major   # turns ## [Unreleased] into the new version's section
    python tools/version.py check [--since REF]      # exit 1 on a mismatch, or if REF's version is not below

The version is written in .claude-plugin/plugin.json (Claude Code gives installed users a new copy only when it
changes), the README's badge and the CHANGELOG's newest section. Write an update's notes under ## [Unreleased] while
working, then bump before the commit.
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / ".claude-plugin" / "plugin.json"
README = ROOT / "README.md"
CHANGELOG = ROOT / "CHANGELOG.md"

SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
BADGE = re.compile(r"badge/version-(\d+\.\d+\.\d+)-informational(.*?)alt=\"Version (\d+\.\d+\.\d+)\"")
SECTION = re.compile(r"^## \[([^\]]+)\](?: - (\d{4}-\d{2}-\d{2}))?\s*$", re.M)


def _read(p):
    return p.read_text(encoding="utf-8")


def _write(p, text):
    p.write_bytes(text.encode("utf-8"))


def parse(v):
    m = SEMVER.match(v or "")
    if not m:
        raise ValueError(f"not a major.minor.patch version: {v!r}")
    return tuple(int(x) for x in m.groups())


def plugin_version(text=None):
    return json.loads(text if text is not None else _read(PLUGIN))["version"]


def sections(text):
    """[(name, date, start, end)] of the CHANGELOG's ## sections, newest first."""
    found = list(SECTION.finditer(text))
    out = []
    for i, m in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(text)
        out.append((m.group(1), m.group(2), m.start(), end))
    return out


def problems():
    """What is wrong with the version as written now; empty when all agree."""
    bad = []
    try:
        version = plugin_version()
        parse(version)
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        return [f"plugin.json: {e}"]
    badges = BADGE.findall(_read(README))
    if len(badges) != 1:
        bad.append(f"README.md: {len(badges)} version badges, one expected")
    for shown, _, alt in badges:
        if shown != version or alt != version:
            bad.append(f"README.md: the badge says {shown} (alt {alt}), plugin.json {version}")
    log = _read(CHANGELOG)
    secs = sections(log)
    if any(name == "Unreleased" for name, *_ in secs):
        bad.append("CHANGELOG.md: an [Unreleased] section is left: run tools/version.py bump before committing")
    released = [(n, d) for n, d, *_ in secs if n != "Unreleased"]
    if not released or released[0][0] != version:
        bad.append(f"CHANGELOG.md: the newest section is {released[0][0] if released else 'none'}, "
                   f"plugin.json {version}")
    elif not released[0][1]:
        bad.append(f"CHANGELOG.md: [{version}] has no date")
    names = [n for n, _ in released]
    try:
        order = [parse(n) for n in names]
        if order != sorted(order, reverse=True) or len(set(order)) != len(order):
            bad.append("CHANGELOG.md: the sections are not in falling version order")
    except ValueError as e:
        bad.append(f"CHANGELOG.md: {e}")
    return bad


def _git_show(ref, path):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def since_problem(ref):
    """None if the version went up since ref (or no tracked file changed); else what is wrong. Reads the
    working tree, which in CI is the pushed commit."""
    if subprocess.run(["git", "rev-parse", "--verify", "-q", f"{ref}^{{commit}}"], cwd=ROOT,
                      capture_output=True).returncode != 0:
        print(f"version: {ref} is not in this clone; the raise is not checked")
        return None
    if subprocess.run(["git", "diff", "--quiet", ref, "--"], cwd=ROOT, capture_output=True).returncode == 0:
        return None
    old_text = _git_show(ref, ".claude-plugin/plugin.json")
    if old_text is None:
        return None
    old, new = plugin_version(old_text), plugin_version()
    if parse(new) <= parse(old):
        return (f"the files changed since {ref[:12]} but the version did not go up ({old} -> {new}): "
                f"run tools/version.py bump patch|minor|major")
    return None


def bump(part, today=None):
    today = today or datetime.date.today().isoformat()
    old = plugin_version()
    major, minor, patch = parse(old)
    new = {"major": f"{major + 1}.0.0", "minor": f"{major}.{minor + 1}.0",
           "patch": f"{major}.{minor}.{patch + 1}"}[part]
    log = _read(CHANGELOG)
    secs = sections(log)
    top = secs[0] if secs else None
    if not top or top[0] != "Unreleased" or not log[top[2]:top[3]].split("\n", 1)[1].strip():
        sys.exit("version: write this update's notes under ## [Unreleased] at the top of CHANGELOG.md first")
    log = log[:top[2]] + f"## [{new}] - {today}\n" + log[top[2]:].split("\n", 1)[1]
    _write(CHANGELOG, log)
    _write(PLUGIN, _read(PLUGIN).replace(f'"version": "{old}"', f'"version": "{new}"', 1))
    readme = _read(README)
    _write(README, BADGE.sub(lambda mm: f'badge/version-{new}-informational{mm.group(2)}alt="Version {new}"', readme))
    print(f"version: {old} -> {new}")
    return new


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("bump")
    b.add_argument("part", choices=["major", "minor", "patch"])
    b.add_argument("--date", help="the section's date (default today)")
    c = sub.add_parser("check")
    c.add_argument("--since", help="a commit the version must have gone up from, if any file changed")
    sub.add_parser("show")
    a = ap.parse_args(argv)
    if a.cmd == "bump":
        bump(a.part, a.date)
        bad = problems()
    elif a.cmd == "show":
        print(plugin_version())
        return 0
    else:
        bad = problems()
        if a.since:
            p = since_problem(a.since)
            if p:
                bad.append(p)
    for p in bad:
        print("version:", p)
    if not bad and a.cmd == "check":
        print(f"version: {plugin_version()} written the same everywhere")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
