#!/usr/bin/env python3
"""Parts lost on generated idles checked with no drawing, run by CI: the keep list read off the strip's first frame
and voted by its poses (pixel_anim_check.features with drawn=False, as `--features` runs without --ref), every part
erased in chosen frames, frame 0 among them, must be named.

    python -I tests/vote_losses.py

The strips are the six 48x64 fighter idles in tests/sheets an image model drew (fighter_idle_01..03, the tail and the
two sash idles). Each part the vote keeps on the clean strip (a hand, a leg, the knot or tail, a strap's piece) is
erased to air in each frame of PATTERNS, its pixels there being that frame's piece (pixel_anim_check._limbs: what an
opening takes off the body) lying most within 2 px of the part; a frame where the opening takes none off there is
left out. The keep list is read again off each broken strip, so a part erased from frame 0 must be read off another
pose. With no drawing and no eye no mark is kept, and on the clean strips none names a frame (before 0.1.22 the
marks the frames hold in 60 % of their poses were kept: hair highlights and trouser shading the model redraws
elsewhere each frame, and a fighter's ear drawn smaller on some, named 22 frames over the six). Pins per strip:
the erased frames named (any kept feature naming them), and frames a part names that were not erased and that no
part names on the clean strip. Before 0.1.21 the parts were read off frame 0 alone: a part
erased there was not read, and no frame named for it (92 of 148 erased frames named over the six strips, 37
frames a part named that were not erased; today 152 of 159, and 32). Since 0.1.22 no mark is kept with no drawing and
no eye, so an erased frame a mark on the part named (a trouser's shading on an erased leg) is no longer counted.
Exit 0 when every pin holds, 1 when one does not.
"""
import copy
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "pixel-anim-check"))
import numpy as np  # noqa: E402

import pixel_anim_check as pac  # noqa: E402

PATTERNS = [(0,), (3,), (6,), (2, 5), (0, 1)]
SHEETS = [  # strip, (erased frames due, named, frames a part names that were not erased: at most)
    ("fighter_idle_01", (28, 28, 7)),
    ("fighter_idle_02", (33, 31, 5)),
    ("fighter_idle_03", (21, 21, 5)),
    ("fighter_tail_idle_01", (25, 25, 4)),
    ("fighter_sash_idle_01", (24, 22, 3)),
    ("fighter_sash_idle_02", (28, 25, 8)),
]
SPEC = pac.Spec(fps=8, style="redrawn")


def judged(frames):
    """(frames any kept feature names, frames a kept part names, the keep list's candidates), the list read off frame 0
    and voted by the poses."""
    cand = pac.features(frames[0], SPEC, {"idle": frames}, drawn=False)
    keep = dict(cand, features=[dict(f, name=f"feature {f['id']}") for f in cand["features"]], transient=[])
    every, parts = set(), set()
    for line in pac.kept({"idle": frames}, pac.Spec(fps=8, style="redrawn", keep=keep)):
        got = pac.fault_frames([line], {"idle": frames}).get("idle", set())
        every |= got
        if keep["features"][line.detail["feature"] - 1]["kind"] == "part":
            parts |= got
    return every, parts, cand


def own(frames, part):
    """Each frame's piece lying most within 2 px of a kept part, or None."""
    m = np.zeros((len(frames[0]), len(frames[0][0])), bool)
    for y, x in part["cells"]:
        m[y, x] = True
    m = pac._dilate(m, 2)
    out = []
    for fr in frames:
        (a,), _ = pac._arrays([fr], SPEC, {})
        best = max(pac._limbs(a), key=lambda q: m[q[0], q[1]].sum(), default=None)
        out.append(best if best is not None and m[best[0], best[1]].sum() >= 0.5 * len(best[0]) else None)
    return out


def run():
    errors = []
    for name, (pin_due, pin_named, pin_extra) in SHEETS:
        start = time.time()
        frames = pac.load(os.path.join(HERE, "sheets", name + ".png"), frame=48)
        every, clean, cand = judged(frames)
        if any(f["kind"] == "mark" and f["keep"] for f in cand["features"]) or every - clean:
            errors.append(f"{name}: with no drawing and no eye a mark is kept or names a frame of the clean strip")
        due = hit = extra = 0
        for part in [f for f in cand["features"] if f["kind"] == "part" and f["keep"] and not f.get("band")]:
            pieces = own(frames, part)
            for pattern in PATTERNS:
                if any(pieces[k] is None for k in pattern):
                    continue
                broken = copy.deepcopy(frames)
                for k in pattern:
                    for y, x in zip(*pieces[k]):
                        broken[k][y][x] = None
                every, parts, _ = judged(broken)
                due += len(pattern)
                hit += len(every & set(pattern))
                extra += len(parts - set(pattern) - clean)
        print(f"{name}: erased {due} frames, named {hit}; {extra} other frames named by a part "
              f"({time.time() - start:.0f} s)", flush=True)
        if due != pin_due:
            errors.append(f"{name}: {due} frames erased, pinned {pin_due} (the parts or the frames chosen changed)")
        if hit < pin_named:
            errors.append(f"{name}: {hit} erased frames named, pinned {pin_named}")
        elif hit > pin_named:
            print(f"{name}: {hit} erased frames named, more than the pinned {pin_named}: raise the pin")
        if extra > pin_extra:
            errors.append(f"{name}: {extra} frames a part names that were not erased, pinned {pin_extra} at most")
    for e in errors:
        print("FAIL", e)
    print("vote_losses: all hold" if not errors else f"vote_losses: {len(errors)} failed")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(run())
