#!/usr/bin/env python3
"""A band across the head lost on generated idles, run by CI: the fighter's headband (a 9 px red row between the hair
and the face: no patch closes it in, so it is no mark, and no part) read as a band, lost when redrawn in the hair's
or the face's colour, must be found and repaired, and only redrawn (a near tone, a row higher) must pass.

    python -I tests/band_losses.py

The strips are tests/sheets/fighter_idle_01..03 (an image model's 8-frame idles, the drawing in cell 1 of the sheet
asked for) and fighter_plain_01 (the same model asked plainly, with the drawing beside it: it drew a cap with no band
on most poses), checked along the route fix_sheet.py runs with the approved drawing (examples/fighter) and the eye.
The frame's own band is its red pixels right of the knot (rows 6-14, columns 26-39). Each kind of change is made in
11 sets of frames: each frame alone, 2 and 5, 3 and 4, and 1, 4 and 6. The hair's colour is its mid tone: painted in
the eye's dark (#2c2038), the band joins the eye on the frames changed, and with the model's own blink on frame 0
that is more runs than a blink is let pass, so the eye is rightly named there too.

Pins: the band is one kept band; on the idles every changed frame named (15 of 15), none other, and every named
frame holding the band again after repair_sheet.py, which leaves the frames it was not asked to touch as they were;
the redraws that must pass named in no frame; on the plain sheet the band named in PLAIN_PIN frames at least, and
repaired in every one (drawn from the approved drawing: no pose holds it whole), the band named in no frame after.
Before 0.1.9 the band was read as nothing and none of these was named; before 0.1.11 the plain sheet's was not
repaired; before 0.1.12 the frame drawing part of it was named cut short once its neighbours were drawn.

A band slanting over the tunic: the drawing with a leather strap from the front shoulder to the back hip (sash_drawing,
2 px a row over 10 rows) and two idles an image model drew from it (tests/sheets/fighter_sash_idle_01 and 02). The
strap is listed as a band, unkept (clothing, away from the face), and ticked here; each frame's own strap (its pixels
within SASH_NEAR of the strap's colour) painted over in the tunic's colour in the 11 sets of frames above, and
recoloured 30 a channel. Pins: the strap named and repaired in every frame painted over (15 of 15 a strip), no frame
named on the clean strips, none recoloured, and a strap drawn down a column (sash_drawing(upright=True)) read as a
band too (beside the tunic's shading line down its back, listed unkept as well). Before 0.1.19 a band ran along a
row only and the strap was read as nothing.
Exit 0 when every pin holds, 1 when one does not.
"""
import contextlib
import copy
import io
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "skills", "pixel-anim-check"))
sys.path.insert(0, os.path.join(ROOT, "examples", "fighter"))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import pixel_anim_check as pac  # noqa: E402
import repair_sheet as rs  # noqa: E402

SHEETS = ("fighter_idle_01", "fighter_idle_02", "fighter_idle_03")
EYE, EYE_AT, HAIR, SKIN, RED = "#3a1a14", (35, 12), "#463457", "#dc9f70", "#c8403a"
PATTERNS = [(k,) for k in range(8)] + [(2, 5), (3, 4), (1, 4, 6)]
PLAIN_PIN = 7                                             # measured: 7 of 8 (frame 1 draws a part of it)
SASH, TUNIC, SASH_NEAR = (140, 90, 50), "#46a08f", 45
SASH_ROWS = {21: (27, 28), 22: (26, 27), 23: (26, 27), 24: (25, 26), 25: (25, 26), 26: (24, 25), 27: (24, 25),
             28: (23, 24), 29: (23, 24), 30: (23, 24)}
SASH_SHEETS = ("fighter_sash_idle_01", "fighter_sash_idle_02")


def drawing():
    """The approved drawing as rows of '#rrggbb' or None, drawn by examples/fighter."""
    import fighter
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
        fighter.main(d)
        with Image.open(os.path.join(d, "fighter_art.png")) as im:
            a = np.array(im.convert("RGBA"))
    return [[None if q[3] < 128 else "#%02x%02x%02x" % tuple(int(v) for v in q[:3]) for q in r] for r in a]


def sash_drawing(upright=False):
    """The drawing with the strap over the tunic, slanting as the sheets were asked for, or down a column."""
    fr = drawing()
    rows = {y: (25, 26) for y in SASH_ROWS} if upright else SASH_ROWS
    for y, xs in rows.items():
        for x in xs:
            fr[y][x] = "#%02x%02x%02x" % SASH
    return fr


def strap(fr):
    """A frame's own strap: its pixels over the tunic within SASH_NEAR of the strap's colour."""
    return {(y, x) for y in range(17, 34) for x in range(18, 31)
            if fr[y][x] is not None and pac._contrast(pac.hexrgb(fr[y][x])[:3], SASH) < SASH_NEAR}


def recolour_strap(fr):
    for y, x in strap(fr):
        r, g, b = pac.hexrgb(fr[y][x])[:3]
        fr[y][x] = "#%02x%02x%02x" % (max(0, r - 30), min(255, g + 30), min(255, b + 30))


def sash_case(errors):
    """The strap slanting over the tunic, lost on the two idles drawn from its drawing; and one down a column read."""
    spec = pac.Spec(fps=8, style="redrawn", eye=EYE, eye_at=EYE_AT)
    upright = [f for f in pac.features(sash_drawing(True), spec)["features"] if f.get("band") and f["box"][0] > 15]
    if [21, 25, 30, 26] not in [f["box"] for f in upright]:
        errors.append(f"a strap down a column not read as a band: the bands {[f['box'] for f in upright]}")
    cand = pac.features(sash_drawing(), spec)
    straps = [f for f in cand["features"] if f.get("band") and f["box"][0] > 15]
    if len(straps) != 1 or straps[0]["keep"] or straps[0]["px"] != 20:
        errors.append(f"the strap read as {[(f['box'], f['px'], f['keep']) for f in straps]}, not one unkept band "
                      f"of 20 px")
        return
    fid = straps[0]["id"]
    keep = dict(cand, transient=[], features=[dict(f, name=f"feature {f['id']}", keep=f["keep"] or f["id"] == fid)
                                              for f in cand["features"]])
    spec = pac.Spec(fps=8, style="redrawn", eye=EYE, eye_at=EYE_AT, keep=keep)
    for name in SASH_SHEETS:
        start = time.time()
        frames = pac.load(os.path.join(HERE, "sheets", name + ".png"), frame=48)
        clean = named(frames, spec)
        if clean:
            errors.append(f"{name}: the clean strip has kept faults {clean}")
            continue
        due = hit = extra = held = near = 0
        for pattern in PATTERNS:
            broken, shifted = copy.deepcopy(frames), copy.deepcopy(frames)
            for k in pattern:
                for y, x in strap(broken[k]):
                    broken[k][y][x] = TUNIC
                recolour_strap(shifted[k])
            got = named(broken, spec)
            due += len(pattern)
            hit += len(got.get(fid, set()) & set(pattern))
            extra += len((set().union(*got.values()) if got else set()) - set(pattern))
            if got.get(fid):
                out, _ = rs.repair(broken, spec)
                if any(out[k] != broken[k] for k in range(len(frames)) if k not in pattern):
                    errors.append(f"{name} {pattern}: the repair changed a frame it was not asked to touch")
                held += len((got[fid] & set(pattern)) - named(out, spec).get(fid, set()))
            near += len(set().union(*named(shifted, spec).values()) if named(shifted, spec) else set())
        print(f"{name}: the strap painted over: named {hit} of {due}, {extra} extra, repaired {held}; recoloured 30 a "
              f"channel: {near} frames named ({time.time() - start:.0f} s)", flush=True)
        for what, have in (("named", hit), ("repaired", held)):
            if have < due:
                errors.append(f"{name}: the strap painted over: {what} {have} of {due}, pinned {due}")
        if extra:
            errors.append(f"{name}: the strap painted over: {extra} frames named that were not changed")
        if near:
            errors.append(f"{name}: the strap recoloured 30 a channel named {near} frames, pinned 0")


def band(fr):
    """A frame's own band: its red pixels right of the knot."""
    return {(y, x) for y in range(6, 15) for x in range(26, 40)
            if fr[y][x] is not None and pac._contrast(pac.hexrgb(fr[y][x]), pac.hexrgb(RED)) < 60}


def recolour_near(fr):
    for y, x in band(fr):
        r, g, b = pac.hexrgb(fr[y][x])[:3]
        fr[y][x] = "#%02x%02x%02x" % (max(0, r - 30), min(255, g + 30), min(255, b + 30))


def higher(fr):
    """The band drawn a row higher, onto the hair, the hair's colour where it was. (A row lower it would cover the
    eye.)"""
    cols = {q: fr[q[0]][q[1]] for q in band(fr)}
    for y, x in cols:
        fr[y][x] = HAIR
    for (y, x), c in cols.items():
        fr[y - 1][x] = c


LOST = {"redrawn in the hair's colour": lambda fr: [fr[y].__setitem__(x, HAIR) for y, x in band(fr)],
        "redrawn in the face's colour": lambda fr: [fr[y].__setitem__(x, SKIN) for y, x in band(fr)]}
REDRAWN = {"recoloured 30 a channel": recolour_near, "drawn a row higher": higher}


def named(frames, spec):
    """{feature id: frames kept() names}."""
    out = {}
    for line in pac.kept({"idle": frames}, spec):
        out.setdefault(line.detail.get("feature"), set()).update(
            pac.fault_frames([line], {"idle": frames}).get("idle", set()))
    return out


def run():
    errors = []
    cand = pac.features(drawing(), pac.Spec(fps=8, style="redrawn", eye=EYE, eye_at=EYE_AT))
    keep = dict(cand, features=[dict(f, name=f"feature {f['id']}") for f in cand["features"]], transient=[])
    bands = [f for f in pac.read_keep(keep)["features"] if f.get("band") and f["keep"]]
    if len(bands) != 1 or bands[0]["box"][0] != 10:
        print(f"FAIL the drawing's kept bands are {[(f['box'], f['px']) for f in bands]}, not the headband")
        return 1
    fid = bands[0]["id"]
    spec = pac.Spec(fps=8, style="redrawn", eye=EYE, eye_at=EYE_AT, keep=keep)
    for name in SHEETS:
        start = time.time()
        frames = pac.load(os.path.join(HERE, "sheets", name + ".png"), frame=48)
        clean = named(frames, spec)
        if clean:
            errors.append(f"{name}: the clean strip has kept faults {clean}")
            continue
        said = []
        for kind, change in {**LOST, **REDRAWN}.items():
            due = hit = extra = held = 0
            for pattern in PATTERNS:
                broken = copy.deepcopy(frames)
                for k in pattern:
                    change(broken[k])
                got = named(broken, spec)
                told = set().union(*got.values()) if got else set()
                due += len(pattern)
                if kind in REDRAWN:
                    extra += len(told)
                    continue
                hit += len(got.get(fid, set()) & set(pattern))
                extra += len(told - set(pattern))
                if got.get(fid):
                    out, _ = rs.repair(broken, spec)
                    if any(out[k] != broken[k] for k in range(len(frames)) if k not in pattern):
                        errors.append(f"{name} ({kind} {pattern}): the repair changed a frame it was not asked to "
                                      f"touch")
                    held += len((got[fid] & set(pattern)) - named(out, spec).get(fid, set()))
            if kind in REDRAWN:
                said.append(f"{kind}: {extra} frames named")
                if extra:
                    errors.append(f"{name}: the band {kind} named {extra} frames, pinned 0")
                continue
            said.append(f"{kind}: named {hit} of {due}, {extra} extra, repaired {held}")
            for what, have in (("named", hit), ("repaired", held)):
                if have < due:
                    errors.append(f"{name}: the band {kind}: {what} {have} of {due}, pinned {due}")
            if extra:
                errors.append(f"{name}: the band {kind}: {extra} frames named that were not changed")
        print(f"{name}: " + "; ".join(said) + f" ({time.time() - start:.0f} s)", flush=True)
    plain = pac.load(os.path.join(HERE, "sheets", "fighter_plain_01.png"), frame=48)
    got = named(plain, spec).get(fid, set())
    out, _ = rs.repair(plain, spec)
    left = named(out, spec).get(fid, set())
    back = got - left
    print(f"fighter_plain_01: the band named in {len(got)} of {len(plain)} frames {sorted(got)}, repaired in "
          f"{len(back)}, named after in {sorted(left)}")
    if len(got) < PLAIN_PIN:
        errors.append(f"fighter_plain_01: the band named in {len(got)} frames, pinned {PLAIN_PIN}")
    if len(back) < len(got):
        errors.append(f"fighter_plain_01: the band repaired in {len(back)} of {len(got)} frames named")
    if left:
        errors.append(f"fighter_plain_01: the band named after the repair in frames {sorted(left)}, pinned none")
    sash_case(errors)
    for e in errors:
        print("FAIL", e)
    print("band_losses: all hold" if not errors else f"band_losses: {len(errors)} failed")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(run())
