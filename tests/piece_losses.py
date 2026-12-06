#!/usr/bin/env python3
"""Pieces apart from the figure lost on a generated idle, run by CI: the two sparkles a painted wizard's crystal
throws (tests/sheets/wizard_idle_03.png, a 2-5 px dot and a 12-17 px swirl beside a crystal of their colour), ticked
kept, erased in chosen frames, must be named there and nowhere else, and drawn back by repair_sheet.py.

    python -I tests/piece_losses.py

The keep list is read off frame 0 with its pieces ticked (a sparkle is an effect and stays unticked by default; these
two are drawn on every frame, as a held gem would be). Each sparkle is erased alone, then both, in 7 sets of frames:
2; 2 and 5; 1, 4 and 6; 0; 3 and 4; 0, 1 and 2; 6 and 7. Before 0.1.6 the check counted any pixel of the piece's
colour round its place, the crystal's own among them, and named 4 of these 56 frames.

Pins: every erased frame named, none other; after repair_sheet.py every one holds its sparkle again, its drawn
pixels' centre within MEAN_OFF px of the erased one's on average, none on the figure, and every other frame left as
it was. Before 0.1.7 the repair skipped a piece.
Exit 0 when every pin holds, 1 when one does not.
"""
import copy
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "pixel-anim-check"))
import numpy as np  # noqa: E402

import pixel_anim_check as pac  # noqa: E402
import repair_sheet as rs  # noqa: E402

PATTERNS = [(2,), (2, 5), (1, 4, 6), (0,), (3, 4), (0, 1, 2), (6, 7)]
PIN = 56
MEAN_OFF = 0.6                                            # measured 0.52 (0.85 at most)


def named(frames, spec):
    """{feature id: frames kept() names}."""
    out = {}
    for line in pac.kept({"idle": frames}, spec):
        out.setdefault(line.detail.get("feature"), set()).update(
            pac.fault_frames([line], {"idle": frames}).get("idle", set()))
    return out


def apart(frame):
    """The frame's pieces apart from the figure: [(ys, xs)]."""
    pieces = pac._blobs(np.array([[v is not None for v in r] for r in frame]))
    pieces.remove(max(pieces, key=lambda q: len(q[0])))
    return pieces


def run():
    start = time.time()
    frames = pac.load(os.path.join(HERE, "sheets", "wizard_idle_03.png"), frame=160)
    cand = pac.features(frames[0], pac.Spec(fps=8, style="redrawn"))
    feats = [dict(f, name=f"feature {f['id']}", keep=f["kind"] == "piece") for f in cand["features"]]
    spec = pac.Spec(fps=8, style="redrawn", keep=dict(cand, features=feats, transient=[]))
    pieces = [f for f in feats if f["keep"]]
    errors = []
    if len(pieces) != 2:
        errors.append(f"frame 0 gives {len(pieces)} pieces, not the two sparkles: "
                      f"{[(f['box'], f['px']) for f in pieces]}")
    clean = named(frames, spec)
    if clean:
        errors.append(f"the clean strip has kept faults {clean}")
    due = hit = extra = held = over = 0
    offs, untouched = [], True
    for group in ([pieces[0]], [pieces[1]], pieces) if not errors else ():
        for pattern in PATTERNS:
            broken = copy.deepcopy(frames)
            truth = {}
            for k in pattern:
                for f in group:
                    cy, cx = (f["box"][0] + f["box"][2]) / 2, (f["box"][1] + f["box"][3]) / 2
                    ys, xs = min(apart(frames[k]), key=lambda q: math.dist((q[0].mean(), q[1].mean()), (cy, cx)))
                    truth[(f["name"], k)] = (ys.mean(), xs.mean())
                    for y, x in zip(ys.tolist(), xs.tolist()):
                        broken[k][y][x] = None
            got = named(broken, spec)
            ids = {f["id"] for f in group}
            due += len(pattern) * len(group)
            hit += sum(len(got.get(i, set()) & set(pattern)) for i in ids)
            extra += sum(len(v - set(pattern)) if i in ids else len(v) for i, v in got.items())
            out, log = rs.repair(broken, spec)
            after = named(out, spec)
            held += sum(len(set(pattern) - after.get(i, set())) for i in ids)
            untouched &= all(out[k] == broken[k] for k in range(len(frames)) if k not in pattern)
            for r in log["repairs"]:
                over += sum(1 for y, x in r["pixels"] if broken[r["frame"]][y][x] is not None)
                if (r["mark"], r["frame"]) in truth:
                    offs.append(math.dist(np.mean(r["pixels"], 0), truth[(r["mark"], r["frame"])]))
    mean = float(np.mean(offs)) if offs else float("nan")
    print(f"wizard_idle_03: sparkles erased {due} frames, named {hit}, {extra} other frames named; repaired {held}, "
          f"{mean:.2f} px off on average, {over} px on the figure ({time.time() - start:.0f} s)")
    if not errors and due != PIN:
        errors.append(f"{due} erased frames, pinned {PIN} (the pieces or the frames chosen changed)")
    if hit < due:
        errors.append(f"named {hit} of {due} erased frames")
    if extra:
        errors.append(f"named {extra} frames that were not erased")
    if held < due:
        errors.append(f"repaired {held} of {due} erased frames")
    if not mean <= MEAN_OFF:
        errors.append(f"drawn {mean:.2f} px off the erased sparkle's centre on average, pinned {MEAN_OFF}")
    if over:
        errors.append(f"the repair drew {over} px on the figure")
    if not untouched:
        errors.append("the repair changed a frame it was not asked to touch")
    for e in errors:
        print("FAIL", e)
    print("piece_losses: all hold" if not errors else f"piece_losses: {len(errors)} failed")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(run())
