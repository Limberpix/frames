#!/usr/bin/env python3
"""A thin accessory's colour lost on three generated idles, run by CI: the fighter's headband knot (a red knot and
strand on dark hair, outlined: 11 red cells of its 27) erased while its outline stays, or redrawn in the hair's
colour, must be found and repaired, and only redrawn (a near tone, a pixel lower) must pass.

    python -I tests/accessory_losses.py

The strips are tests/sheets/fighter_idle_01..03 (an image model's 8-frame idles), checked along the route
fix_sheet.py runs with the approved drawing (examples/fighter, the drawing the sheets were asked for) and the eye.
The knot is the kept part the keep list finds left of the head; the frame's own knot is its red pixels there. Each
is changed in 11 sets of frames: each frame alone, 2 and 5, 3 and 4 (side by side: the cut-short test needs a whole
neighbour each side), and 1, 4 and 6. The same runs on the drawing with two of the knot's red pixels drawn in its
darker shade, so that the part's core (pixel_anim_check._part_core) is not one colour's pixels; and on the drawing
and the strips with the knot's reds repainted in the hair's tones (a tail in the hair's colour: a part with no core,
judged by its shape), erased to air, the drawing and the strips repainted the same way or one of them its reds
alone (its outline's purple left: a pose a model drew a tone off the drawing's), recoloured 30 a channel; and on a
strip an image model drew from that drawing (tests/sheets/fighter_tail_idle_01.png, its tail swinging in the wind),
each frame's own tail erased to air.

Pins, per strip and kind: every changed frame named (15 of 15), none other named, every named frame holding the knot
again after repair_sheet.py, which leaves the frames it was not asked to touch as they were; the redraws that must
pass named in no frame. Before the core (0.1.5) the knot redrawn in the hair's colour was named in 2, 13 and 5 of
15, and erased to air in 13 of 15 (two frames side by side missed); the hair-coloured tail erased to air was named
in 13 of 15 before two poses side by side were judged together (0.1.18: frames 3 and 4 missed); on the generated
tail strip, every frame its tail was erased from (14 of 14) named, none other (5 of 14 before 0.1.18: the erased
tail found turned onto the hair); the hair-coloured tail recoloured 30 a channel, with the drawing or the strips
repainted in the reds alone, named in no frame (one frame of fighter_idle_03 named cut short each way before 0.1.20).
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
EYE, EYE_AT, HAIR, SHADE = "#3a1a14", (35, 12), "#2c2038", "#8e2a30"
REDS = [pac.hexrgb(c)[:3] for c in ("#c8403a", SHADE, "#f2665a")]
PATTERNS = [(k,) for k in range(8)] + [(2, 5), (3, 4), (1, 4, 6)]
TAIL_DUE = 14                                             # the generated tail strip's frames erased (generated_tail)
TONES = {"#c8403a": "#463457", "#8e2a30": "#2c2038", "#f2665a": "#6a5288"}   # the knot's reds -> the hair's tones


def drawing(shaded, tail=False):
    """The approved drawing as rows of '#rrggbb' or None, drawn by examples/fighter; shaded: two of the knot's red
    pixels in its darker shade; tail: the knot in the hair's tones, as the strips' is ("reds": its reds alone)."""
    import fighter
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
        fighter.main(d)
        with Image.open(os.path.join(d, "fighter_art.png")) as im:
            a = np.array(im.convert("RGBA"))
    rows = [[None if q[3] < 128 else "#%02x%02x%02x" % tuple(int(v) for v in q[:3]) for q in r] for r in a]
    if shaded:
        reds = [(y, x) for y in range(13, 19) for x in range(18, 25) if rows[y][x] == "#c8403a"]
        for y, x in reds[:2]:
            rows[y][x] = SHADE
    if tail == "reds":                                    # the knot's own reds, its outline's purple left: the
        for y, x in knot(rows):                           # drawing the generated tail strip was asked for
            rows[y][x] = TONES.get(rows[y][x], rows[y][x])
    elif tail:
        hair_tail(rows)
    return rows


def reds_tail(fr):
    """The frame's knot's reds alone repainted in the hair's tones (TONES), the rest of it as it was."""
    for y, x in knot(fr):
        fr[y][x] = TONES.get(fr[y][x], fr[y][x])


def hair_tail(fr):
    """The frame's knot repainted in the hair's tones, each red to the tone of its nearest red."""
    for y, x in knot(fr):
        r = pac.hexrgb(fr[y][x])[:3]
        fr[y][x] = TONES[min(TONES, key=lambda t: max(abs(a - b) for a, b in zip(pac.hexrgb(t)[:3], r)))]


def is_red(c):
    return c is not None and any(max(abs(a - b) for a, b in zip(pac.hexrgb(c)[:3], r)) < 70 for r in REDS)


def knot(fr):
    """A frame's own knot: its red pixels left of the head (rows 9-21, columns 10-24)."""
    return {(y, x) for y in range(9, 22) for x in range(10, 25) if is_red(fr[y][x])}


def recolour_near(fr, red):
    for y, x in red:
        r, g, b = pac.hexrgb(fr[y][x])[:3]
        fr[y][x] = "#%02x%02x%02x" % (max(0, r - 30), min(255, g + 30), min(255, b + 30))


def lower(fr, red):
    """The knot, its red (or hair-toned) pixels and the dark outline round them on air, drawn a pixel lower."""
    H, W = len(fr), len(fr[0])
    rim = {(y + a, x + b) for y, x in red for a in (-1, 0, 1) for b in (-1, 0, 1)
           if (y + a, x + b) not in red and 0 <= y + a < H and 0 <= x + b < W and fr[y + a][x + b] is not None
           and pac.lum_hex(fr[y + a][x + b]) <= 90}
    cols = {q: fr[q[0]][q[1]] for q in red | rim}
    for y, x in cols:
        fr[y][x] = None
    for (y, x), c in cols.items():
        fr[y + 1][x] = c


LOST = {"erased to air": lambda fr, red: [fr[y].__setitem__(x, None) for y, x in red],
        "redrawn in the hair's colour": lambda fr, red: [fr[y].__setitem__(x, HAIR) for y, x in red]}
REDRAWN = {"recoloured 30 a channel": recolour_near, "drawn a pixel lower": lower}


def own_tail(fr, spec):
    """A frame's own tail: its piece (pixel_anim_check._limbs: what an opening takes off the body) left of the head,
    rows 22 and above, columns 27 and below; [] where the opening takes none off there."""
    (a,), _ = pac._arrays([fr], spec, {})
    best = []
    for ys, xs in pac._limbs(a):
        got = [(int(y), int(x)) for y, x in zip(ys, xs) if y <= 22 and x <= 27]
        if len(got) > len(best):
            best = got
    return best


def generated_tail():
    """The strip an image model drew from the hair-tail drawing (drawing(False, "reds"); tests/sheets/
    fighter_tail_idle_01.png: its tail swings in the wind), each frame's own tail erased to air in the 11 sets of
    frames: every changed frame named, none other, every named frame holding the tail again after the repair. Its
    frame 0's tail joins the hair too thickly for the opening to take it off, so sets holding frame 0 are left out
    (10 sets, 14 frames)."""
    start = time.time()
    cand = pac.features(drawing(False, "reds"), pac.Spec(fps=8, style="redrawn", eye=EYE, eye_at=EYE_AT))
    keep = dict(cand, features=[dict(f, name=f"feature {f['id']}") for f in cand["features"]], transient=[])
    part = [f for f in pac.read_keep(keep)["features"] if f["kind"] == "part" and f["keep"] and f["box"][2] < 25
            and not f.get("band")]
    if len(part) != 1 or part[0].get("core") is not None:
        return [f"fighter_tail_idle_01: the tail is not one kept part without a core: {[f['box'] for f in part]}"]
    fid = part[0]["id"]
    spec = pac.Spec(fps=8, style="redrawn", eye=EYE, eye_at=EYE_AT, keep=keep)
    frames = pac.load(os.path.join(HERE, "sheets", "fighter_tail_idle_01.png"), frame=48)
    errors, due, hit, extra, held = [], 0, 0, 0, 0
    if named(frames, spec, fid):
        return [f"fighter_tail_idle_01: the clean strip has kept faults {named(frames, spec, fid)}"]
    tails = [own_tail(fr, spec) for fr in frames]
    for pattern in PATTERNS:
        if not all(tails[k] for k in pattern):
            continue
        broken = copy.deepcopy(frames)
        for k in pattern:
            for y, x in tails[k]:
                broken[k][y][x] = None
        got = named(broken, spec, fid)
        told = set().union(*got.values()) if got else set()
        due += len(pattern)
        hit += len(got.get(fid, set()) & set(pattern))
        extra += len(told - set(pattern))
        if got.get(fid):
            out, _ = rs.repair(broken, spec)
            held += len((got[fid] & set(pattern)) - named(out, spec, fid).get(fid, set()))
    print(f"fighter_tail_idle_01 (generated, hair-tail drawing): erased to air: named {hit} of {due}, {extra} extra, "
          f"repaired {held} ({time.time() - start:.0f} s)", flush=True)
    for what, have in (("named", hit), ("repaired", held)):
        if have < due or due != TAIL_DUE:
            errors.append(f"fighter_tail_idle_01: the tail erased: {what} {have} of {due}, pinned {TAIL_DUE}")
    if extra:
        errors.append(f"fighter_tail_idle_01: the tail erased: {extra} frames named that were not changed")
    return errors


def named(frames, spec, fid):
    """{feature id: frames kept() names}."""
    out = {}
    for line in pac.kept({"idle": frames}, spec):
        out.setdefault(line.detail.get("feature"), set()).update(
            pac.fault_frames([line], {"idle": frames}).get("idle", set()))
    return out


def run():
    errors = []
    for shaded, tail, strips in ((False, False, None), (True, False, None), (False, True, hair_tail),
                                 (False, "reds", hair_tail), (False, True, reds_tail)):
        cand = pac.features(drawing(shaded, tail), pac.Spec(fps=8, style="redrawn", eye=EYE, eye_at=EYE_AT))
        keep = dict(cand, features=[dict(f, name=f"feature {f['id']}") for f in cand["features"]], transient=[])
        read = pac.read_keep(keep)["features"]
        part = [f for f in read if f["kind"] == "part" and f["keep"] and f["box"][2] < 25 and not f.get("band")]
        label = ("shaded drawing" if shaded else "drawing" if not tail else "hair-tail drawing" + (
            ", its reds alone" if tail == "reds" else ", the strips' reds alone" if strips is reds_tail else ""))
        if len(part) != 1 or (part[0].get("core") is not None) == bool(tail):
            errors.append(f"{label}: the knot is not one kept part {'without' if tail else 'with'} a core: "
                          f"{[(f['box'], f.get('core') is not None) for f in part]}")
            continue
        fid = part[0]["id"]
        spec = pac.Spec(fps=8, style="redrawn", eye=EYE, eye_at=EYE_AT, keep=keep)
        for name in SHEETS:
            start = time.time()
            frames = pac.load(os.path.join(HERE, "sheets", name + ".png"), frame=48)
            knots = [knot(fr) for fr in frames]
            if strips:
                for fr in frames:
                    strips(fr)
            clean = named(frames, spec, fid)
            if clean:
                errors.append(f"{name} ({label}): the clean strip has kept faults {clean}")
                continue
            said = []
            kinds = ({"erased to air": LOST["erased to air"], **REDRAWN} if tail is True and strips is hair_tail
                     else {"recoloured 30 a channel": recolour_near} if tail
                     else {**LOST, **(REDRAWN if not shaded else {})})
            for kind, change in kinds.items():
                due = hit = extra = held = 0
                for pattern in PATTERNS:
                    broken = copy.deepcopy(frames)
                    for k in pattern:                     # the knot's pixels as its red found them
                        change(broken[k], knots[k])
                    got = named(broken, spec, fid)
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
                            errors.append(f"{name} ({label}, {kind} {pattern}): the repair changed a frame it was "
                                          f"not asked to touch")
                        held += len((got[fid] & set(pattern)) - named(out, spec, fid).get(fid, set()))
                if kind in REDRAWN:
                    said.append(f"{kind}: {extra} frames named")
                    if extra:
                        errors.append(f"{name} ({label}): the knot {kind} named {extra} frames, pinned 0")
                    continue
                said.append(f"{kind}: named {hit} of {due}, {extra} extra, repaired {held}")
                for what, have in (("named", hit), ("repaired", held)):
                    if have < due:
                        errors.append(f"{name} ({label}): the knot {kind}: {what} {have} of {due}, pinned {due}")
                if extra:
                    errors.append(f"{name} ({label}): the knot {kind}: {extra} frames named that were not changed")
            print(f"{name} ({label}): " + "; ".join(said) + f" ({time.time() - start:.0f} s)", flush=True)
        if tail is True and strips is hair_tail:
            errors += generated_tail()
    for e in errors:
        print("FAIL", e)
    print("accessory_losses: all hold" if not errors else f"accessory_losses: {len(errors)} failed")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(run())
