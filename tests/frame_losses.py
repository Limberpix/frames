#!/usr/bin/env python3
"""Whole-frame losses on generated idles, run by CI: a piece a frame adds in a colour of its own (`added`), a frame
lifted off the ground (`ground`) and a frame drawn at another size (`scale`), each made in chosen frames of the seven 48x64 fighter idles an image model
drew (tests/sheets), checked with the eye given and the keep list read off the strip with no drawing.

    python -I tests/frame_losses.py

Changes, each in the frames of every pattern of PATTERNS:
  on the body   a 3x3 block of a green the fighter has not, on the chest
  standing out  a 2x4 block of it on the figure's back, out in the air beside the edge
  lifted        the whole figure two rows up
  shrunk, grown the whole figure 0.85 or 1.1 times its size, on its feet (nearest pixel)
For each: the frames the rule names must be exactly the frames changed. The repair (repair_sheet.repair) takes an
added piece off, and only its pixels, in only those frames: standing out, to air, giving the frame back as it was;
on the body, painted with the colour round it. On the strips as drawn neither rule names a frame. Measured before 0.1.28 (trials, not in the repo): the added blocks were named by no rule, and the lifted
frames only by a ground line that named no frame; before 0.1.30 a frame shrunk to 0.85 was named in 6 of 9 (by a
jump or a part cut short) and none by its size. Exit 0 when all hold, 1 when one does not.
"""
import copy
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "pixel-anim-check"))
import pixel_anim_check as pac  # noqa: E402
import repair_sheet as rs  # noqa: E402

EYE = "#1e1626"
GREEN = "#30c040"
PATTERNS = [(0,), (3,), (2, 5)]
STRIPS = ["fighter_idle_01", "fighter_idle_02", "fighter_idle_03", "fighter_plain_01", "fighter_sash_idle_01",
          "fighter_sash_idle_02", "fighter_tail_idle_01"]


def _box(f):
    pts = [(y, x) for y, r in enumerate(f) for x, v in enumerate(r) if v is not None]
    ys, xs = [p[0] for p in pts], [p[1] for p in pts]
    return min(ys), max(ys), min(xs), max(xs)


def on_body(f):
    y0, y1, x0, x1 = _box(f)
    cy, cx = y0 + (y1 - y0) * 2 // 5, (x0 + x1) // 2
    return [(y, x) for y in range(cy, cy + 3) for x in range(cx, cx + 3) if f[y][x] is not None]


def standing_out(f):
    y0, y1, _, _ = _box(f)
    y = (y0 + y1) // 2
    left = min(x for x, v in enumerate(f[y]) if v is not None)
    return [(yy, x) for yy in (y, y + 1) for x in range(left - 4, left) if f[yy][x] is None]


def lifted(f):
    out = [[None] * len(f[0]) for _ in f]
    for y, r in enumerate(f):
        for x, v in enumerate(r):
            if v is not None and y >= 2:
                out[y - 2][x] = v
    return out


def resized(s):
    def change(f):
        y0, y1, x0, x1 = _box(f)
        cx = (x0 + x1) / 2
        out = [[None] * len(f[0]) for _ in f]
        for y in range(len(f)):
            for x in range(len(f[0])):
                sy, sx = round(y1 - (y1 - y) / s), round(cx + (x - cx) / s)
                if 0 <= sy < len(f) and 0 <= sx < len(f[0]):
                    out[y][x] = f[sy][sx]
        return out
    return change


def named(lines, frames, rule):
    got = set()
    for line in lines:
        if line.startswith(rule + ":"):
            got |= pac.fault_frames([line], {"idle": frames}).get("idle", set())
    return got


def run():
    errors = []
    for name in STRIPS:
        start = time.time()
        frames = pac.load(os.path.join(HERE, "sheets", name + ".png"), frame=48)
        cand = pac.features(frames[0], pac.Spec(fps=8, style="redrawn", eye=EYE), {"idle": frames}, drawn=False)
        keep = dict(cand, features=[dict(f, name=f"feature {f['id']}") for f in cand["features"]], transient=[])
        spec = pac.Spec(fps=8, style="redrawn", eye=EYE, keep=keep)
        clean = pac.check({"idle": frames}, spec)
        for rule in ("added", "ground", "scale"):
            if named(clean, frames, rule) or any(x.startswith(rule + ":") for x in clean):
                errors.append(f"{name}: {rule} names the strip as drawn")
        for kind, where in (("on the body", on_body), ("standing out", standing_out)):
            for pattern in PATTERNS:
                broken = copy.deepcopy(frames)
                put = {k: where(frames[k]) for k in pattern}
                for k, pts in put.items():
                    for y, x in pts:
                        broken[k][y][x] = GREEN
                got = named(pac.check({"idle": broken}, spec), broken, "added")
                if got != set(pattern):
                    errors.append(f"{name}: {kind} in {pattern}: added names {sorted(got)}")
                    continue
                fixed, log = rs.repair(broken, spec)
                if named(pac.check({"idle": fixed}, spec), fixed, "added"):
                    errors.append(f"{name}: {kind} in {pattern}: added still named after the repair")
                took = {}
                for r in log["repairs"]:
                    if r["rule"] == "added":
                        took.setdefault(r["frame"], set()).update(tuple(q) for q in r["pixels"])
                for k in pattern:
                    own = set(put[k])
                    if not took.get(k, set()) <= own:
                        errors.append(f"{name}: {kind} in {pattern}: the repair took off pixels outside the piece "
                                      f"in frame {k}")
                    left = [(y, x) for y, x in own if fixed[k][y][x] == GREEN
                            or (kind == "standing out" and fixed[k][y][x] is not None)]
                    if left:
                        errors.append(f"{name}: {kind} in {pattern}: frame {k} {left[0]} is "
                                      f"{fixed[k][left[0][0]][left[0][1]]} after the repair")
                if set(took) - set(pattern):
                    errors.append(f"{name}: {kind} in {pattern}: the repair took a piece off frames "
                                  f"{sorted(set(took) - set(pattern))}")
        for pattern in PATTERNS:
            broken = [lifted(f) if k in pattern else f for k, f in enumerate(frames)]
            got = named(pac.check({"idle": broken}, spec), broken, "ground")
            if got != set(pattern):
                errors.append(f"{name}: lifted in {pattern}: ground names {sorted(got)}")
        for kind, change in (("shrunk", resized(0.85)), ("grown", resized(1.1))):
            for pattern in PATTERNS:
                broken = [change(f) if k in pattern else f for k, f in enumerate(frames)]
                got = named(pac.check({"idle": broken}, spec), broken, "scale")
                if got != set(pattern):
                    errors.append(f"{name}: {kind} in {pattern}: scale names {sorted(got)}")
        print(f"{name}: checked ({time.time() - start:.0f} s)", flush=True)
    for e in errors:
        print("FAIL", e)
    print("frame_losses: all hold" if not errors else f"frame_losses: {len(errors)} failed")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(run())
