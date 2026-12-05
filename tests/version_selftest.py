#!/usr/bin/env python3
"""Selftest for tools/version.py: bump, check and --since on a small copy of the three files in a scratch repo."""
import contextlib
import io
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import version as V  # noqa: E402

PLUGIN = '{\n  "name": "x",\n  "version": "0.3.1",\n  "license": "MIT"\n}\n'
README = ('<img src="https://img.shields.io/badge/version-0.3.1-informational?style=flat-square" '
          'alt="Version 0.3.1">\n')
LOG = "# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- a fix\n\n## [0.3.1] - 2026-01-02\n\n- old\n"

fails = 0


def case(name, ok):
    global fails
    print(("ok  " if ok else "FAIL"), name)
    fails += not ok


def git(root, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, check=True,
                   capture_output=True)


def quiet(fn, *a):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            r = fn(*a)
        except SystemExit as e:
            r = e
    return r, out.getvalue()


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / ".claude-plugin").mkdir()
    V.ROOT, V.PLUGIN, V.README, V.CHANGELOG = root, root / ".claude-plugin/plugin.json", root / "README.md", \
        root / "CHANGELOG.md"
    V.PLUGIN.write_text(PLUGIN, encoding="utf-8")
    V.README.write_text(README, encoding="utf-8")
    V.CHANGELOG.write_text(LOG, encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "base")

    case("an [Unreleased] section left is a problem", any("Unreleased" in p for p in V.problems()))
    r, _ = quiet(V.main, ["check", "--since", "HEAD"])
    case("check exits 1 with [Unreleased] left", r == 1)

    new, _ = quiet(V.bump, "patch", "2026-02-03")
    case("bump patch gives 0.3.2", new == "0.3.2")
    log = V.CHANGELOG.read_text(encoding="utf-8")
    case("the notes sit under [0.3.2] with its date",
         "## [0.3.2] - 2026-02-03\n\n### Fixed\n\n- a fix\n\n## [0.3.1]" in log and "Unreleased" not in log)
    case("plugin.json and the badge say 0.3.2",
         V.plugin_version() == "0.3.2" and V.README.read_text(encoding="utf-8").count("0.3.2") == 2)
    case("all agree after the bump", V.problems() == [])
    case("--since the base passes: the version went up", V.since_problem("HEAD") is None)

    git(root, "add", ".")
    git(root, "commit", "-qm", "0.3.2")
    V.README.write_text(V.README.read_text(encoding="utf-8") + "more\n", encoding="utf-8")
    p = V.since_problem("HEAD")
    case("a change without a raise is named", p is not None and "did not go up" in p)
    V.README.write_text(README.replace("0.3.1", "0.3.2"), encoding="utf-8")
    case("no change since the commit: nothing to raise", V.since_problem("HEAD") is None)
    case("a ref not in the clone is let pass", quiet(V.since_problem, "deadbeef" * 5)[0] is None)

    V.README.write_text(README, encoding="utf-8")
    case("a badge left behind is named", any("badge" in p for p in V.problems()))
    V.README.write_text(README.replace("0.3.1", "0.3.2"), encoding="utf-8")
    V.CHANGELOG.write_text(log.replace("## [0.3.2] - 2026-02-03", "## [0.3.2]"), encoding="utf-8")
    case("a section without a date is named", any("no date" in p for p in V.problems()))
    V.CHANGELOG.write_text(log.replace("## [0.3.1] - 2026-01-02", "## [0.4.0] - 2026-01-02"), encoding="utf-8")
    case("sections out of order are named", any("falling" in p for p in V.problems()))
    V.CHANGELOG.write_text(log, encoding="utf-8")
    r, _ = quiet(V.bump, "minor")
    case("bump without [Unreleased] notes refuses", isinstance(r, SystemExit) and V.plugin_version() == "0.3.2")

print("version selftest:", "all pass" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
