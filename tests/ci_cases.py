"""Known losses on the two Gemini sheets in examples/gemini, run by CI: what the tools find and repair on frames an
image model drew, pinned so that a change that finds less, names a frame it should not, or repairs less fails.

    python -I tests/ci_cases.py

For each sheet, along the route fix_sheet.py runs (prepare, the keep list off the drawing with the eye's colour):
  clean   the check on the prepared strip names exactly the faults pinned below (the blob's: its feet spreading as
          it squashes; its deepest squash draws the head's highlight bigger and on the head's edge, which is read
          there; the boy's: none)
  erased  each kept feature erased in chosen frames (3 separate frames for an eye, which may blink twice; 2 and 9
          for the rest): the check names no frame that was not erased (nor read before), and at least the pinned
          share of those that were
  repair  repair_sheet.py on each erased strip leaves the frames it was not asked to touch as they were, and the
          check after it finds the feature again in at least the pinned share of the frames it named
Exit 0 when every pin holds, 1 when one does not.
"""
import contextlib
import copy
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "skills", "pixel-anim-check"))
sys.path.insert(0, HERE)
import fix_sheet as fs  # noqa: E402
import known_losses as kl  # noqa: E402
import pixel_anim_check as pac  # noqa: E402
import repair_sheet as rs  # noqa: E402
from PIL import Image  # noqa: E402

SHEETS = [  # name, eye colour, the eye's place on the drawing, the faults a clean run names, pins
    ("boy", "#2b1e34", "23,20", set(), {"found": 0.85, "repaired": 0.85}),
    ("blob", "#222640", "4,7", {("planted", (2, 3, 4))}, {"found": 0.85, "repaired": 0.85}),
]


def keep_faults(lines, frames, feature=None):
    """{frame} the check names for a kept feature (or any keep fault)."""
    out = set()
    for line in lines:
        if line.startswith("keep:") and (feature is None or f"'feature {feature}'" in line):
            out |= pac.fault_frames([line], {"idle": frames}).get("idle", set())
    return out


def run_sheet(name, eye, eye_at, clean_pin, pins, folder):
    sheet = os.path.join(ROOT, "examples", "gemini", f"{name}_sheet.png")
    drawing = os.path.join(ROOT, "examples", "gemini", f"{name}_drawing.png")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        code = fs.main([sheet, "--ref", drawing, "--features", "--eye", eye, "--eye-at", eye_at, "--out", folder,
                        "--name", name])
    if code:
        return [f"{name}: fix_sheet.py --features exited {code}"]
    with open(os.path.join(folder, f"{name}_prepare.json"), encoding="utf-8") as fh:
        pad = json.load(fh).get("pad", {})
    ref = os.path.join(folder, f"{name}_ref.png") if pad else drawing
    with Image.open(ref) as im:
        width = im.width
    frames = pac.load(os.path.join(folder, f"{name}_strip.png"), frame=width)
    with open(os.path.join(folder, f"{name}_features.json"), encoding="utf-8") as fh:
        keep = json.load(fh)
    x, y = (int(v) for v in eye_at.split(","))
    kw = dict(fps=8, style="redrawn", eye=eye, eye_at=(x + pad.get("left", 0), y + pad.get("top", 0)))
    spec = pac.Spec(**kw, keep=keep)
    errors = []

    lines = pac.check({"idle": frames}, spec)
    named = {(line.split(":")[0], tuple(sorted(pac.fault_frames([line], {"idle": frames}).get("idle", set()))))
             for line in lines if line.split(":")[0] in ("keep", "planted")}
    if named != clean_pin:
        errors.append(f"{name}: the clean strip names {sorted(named)}, pinned {sorted(clean_pin)}")
    clean_keep = keep_faults(lines, frames)

    probe = pac.Spec(**kw)                                # locate() reads frames without the keep list
    read = {f["id"]: f for f in pac.read_keep(keep)["features"]}
    due = found = repaired = asked = 0
    for f in keep["features"]:
        if not f["keep"] or f["kind"] not in ("mark", "part"):
            continue
        pattern = (1, 4, 7) if f["blink"] else (2, 9)
        where = [kl.locate(fr, read[f["id"]], keep["anchor"], probe) for fr in frames]
        if any(where[k] is None for k in pattern) or keep_faults(lines, frames, f["id"]) & set(pattern):
            continue                                      # the feature not read there before it is erased
        broken = copy.deepcopy(frames)
        for k in pattern:
            kl.erase(broken[k], where[k])
        after = pac.check({"idle": broken}, spec)
        got = keep_faults(after, broken, f["id"])
        unread = {k for k, w in enumerate(where) if w is None}   # not read before: an eye's blink allowance spent
        extra = got - set(pattern) - clean_keep - unread
        if extra:
            errors.append(f"{name}: feature {f['id']} ({f['kind']}) erased in {list(pattern)}, the check also names "
                          f"{sorted(extra)}")
        due += len(pattern)
        found += len(got & set(pattern))
        out, _ = rs.repair(broken, spec)
        if any(out[k] != broken[k] for k in range(len(frames)) if k not in got | clean_keep):
            errors.append(f"{name}: repairing feature {f['id']} changed a frame it was not asked to")
        still = keep_faults(pac.check({"idle": out}, spec), out, f["id"])
        asked += len(got & set(pattern))
        repaired += len((got & set(pattern)) - still)
    if not due:
        errors.append(f"{name}: no kept feature could be erased")
    elif found < pins["found"] * due:
        errors.append(f"{name}: the check named {found} of {due} erased frames, pinned {pins['found']:.0%}")
    if asked and repaired < pins["repaired"] * asked:
        errors.append(f"{name}: the repair brought back {repaired} of {asked}, pinned {pins['repaired']:.0%}")
    print(f"{name}: clean {sorted(named)}; erased frames named {found} of {due}; repaired {repaired} of {asked}")
    return errors


def main():
    errors = []
    with tempfile.TemporaryDirectory() as folder:
        for name, eye, eye_at, clean_pin, pins in SHEETS:
            errors += run_sheet(name, eye, eye_at, clean_pin, pins, folder)
    for e in errors:
        print("FAIL", e)
    print("ci_cases:", "all hold" if not errors else f"{len(errors)} failed")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
