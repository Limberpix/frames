"""Put back what a generated sprite sheet loses: a mark (a mouth, an eye, a stud) that some frames drop is taken
from the nearest frame that has it and drawn into each frame that lacks it. Frames that lose nothing are left as
they are, pixel for pixel.

    python repair_sheet.py STRIP --frame W [--keep LIST.json] [--gaps] [--move] [--eye "#rrggbb"] [--ink C,...]
                           [--effects C,...] [--shadow C,...] [--key "#rrggbb"] [--fps N] [--out DIR] [--name NAME]
    python repair_sheet.py --selftest
    python repair_sheet.py --help

STRIP is the loop as a strip PNG (cut by --frame, one frame's width, or --frames, how many it holds), a folder of
PNGs or a GIF, read as pixel_anim_check reads it; an idle, or with --move a travel loop in place (a walk). The frames are checked first in --style redrawn: with --keep
(a keep list from pixel_anim_check.py --features, confirmed by the user) the features it keeps, otherwise the marks
lostmark finds by the vote of the frames. The other options are pixel_anim_check's.

For each lost mark and each frame without it:
1. The donor is the nearest frame (either way round the loop) where the mark is found near its place (the next
   nearest when its mark does not read there, below).
2. Where it goes: the donor's other marks beside it (the eyes beside a mouth), found again in the frame, give the
   shift; with none, the donor's pixels around the mark are matched against the frame's, the mark's own pixels
   left out, over every shift within reach of the whole figure's move between the two frames (colours under 40
   apart in every channel count as the same).
3. The mark's pixels are drawn there in the donor's colours, over the frame's own pixels but never over air or an
   outline (ink), so it stays inside its patch.
Of the shifts within 2 px of that place, the nearest where the drawn mark reads as a mark at its place is used (a
shift a pixel off can spill it out of its patch); when none of the nearest donor's does, the next nearest donor is
tried, and with none that reads the nearest is drawn where it was placed. By the vote, and for the eye, a frame with
a like mark (half to twice its px, its colour) within 2.5 reaches of that place is not drawn on: the mark moved there
and was read as lost, and drawing it again would double it. A keep list's other marks are the check's to call moved
or lost (it tells them apart with the drawing beside it); one it calls lost is drawn, unless the list holds no
surroundings for it or it is a hole, which the check never calls moved: they keep the guard. Then the frames are checked
again, and a drawing the check still reads as lost in its frame is undone (it did not take, and may have doubled a
mark the check could not see).

--gaps also closes the outline's gaps on every frame, as the check's gaps reads them (a run of 1-4 coloured edge
pixels with edge ink at both ends) in the colour of the ink beside them: a model that breaks the outline at random
makes it flicker between poses. It touches every frame with a gap, so it is asked for, not done by default: a style
that leaves its outline open on purpose has no gaps by that reading (a lit outline runs longer than 4 px).

When --out is the source frame folder, outputs go under its anim-repairs subfolder.
Out, in --out: <name>_repaired.png (the frames side by side), <name>_repair.json (each repair: the mark, the frame,
its donor, the shift, the pixels drawn; each mark that found no donor; the faults before and after) and
<name>_repair.png (the frames before and after, a repaired frame framed in green). Their paths are printed.
A mark that moved onto its patch's edge is not read as a mark there, so it may be drawn a second time: look at
<name>_repair.png before using the strip.
A kept mark the check names drawn twice (doubled) has its copy painted over with the commonest colour round it.
A piece a frame added in a colour the other frames have not (added) is taken off: to air where air is most of what
lies round it (it stands out of the figure), else painted with the commonest colour round it that is not ink.
A kept piece apart from the figure (a floating gem, a sparkle) is drawn from the nearest frame that shows it, placed
by its own track against the figure and the pixels round it, never onto the figure or beside it; not where a like
piece drifted off its place (drawing it again would double it).
Not repaired here (named in the JSON as skipped): an outline gap, a frame of another size, a mark no frame shows
near its place.
Exit code: 0 nothing left to repair, 1 a mark still missing after the repair, 2 a usage error.
"""
import copy
import json
import math
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)                                  # python -I leaves the script's own folder off the path
import pixel_anim_check as pac  # noqa: E402

MATCH = 40                                                # colours this close in every channel align as one
AROUND = 0.1                                              # the alignment window's reach past a mark, of the height
MOVED = 2.5                                               # a like mark this many reaches from the place: moved
BAND_DONOR = 0.9                                          # a band's donor holds this share of it (pac._part_held)
PIECE_MOVED = 3                                           # a like piece this many of its reaches off: drifted, not lost
NUDGE = 2                                                 # px tried round the placement for one that reads as a mark
REPAIRED = ("keep", "lostmark", "doubled", "added")


def _same(a, b, rgb):
    if a is None or b is None:
        return a is b
    return pac._contrast(rgb(a), rgb(b)) < MATCH


def _align(donor, target, pixels, guess, reach, rgb, height):
    """(dy, dx, share): where the donor's pixels around the mark (pixels) best match the target's, over every shift
    within reach of guess; share is the fraction of those pixels that match. The window reaches AROUND of the
    figure's height past the mark (4 px at least), so a mouth on plain skin is placed by the eyes and the chin."""
    H, W = len(donor), len(donor[0])
    own = set(pixels)
    ys, xs = [y for y, _ in pixels], [x for _, x in pixels]
    g = max(4, 2 * (max(ys) - min(ys) + 1), 2 * (max(xs) - min(xs) + 1), round(AROUND * height))
    window = [(y, x) for y in range(max(0, min(ys) - g), min(H, max(ys) + g + 1))
              for x in range(max(0, min(xs) - g), min(W, max(xs) + g + 1)) if (y, x) not in own]
    best = None
    for dy in range(guess[0] - reach, guess[0] + reach + 1):
        for dx in range(guess[1] - reach, guess[1] + reach + 1):
            hits = sum(1 for y, x in window if 0 <= y + dy < H and 0 <= x + dx < W
                       and _same(donor[y][x], target[y + dy][x + dx], rgb))
            key = (hits, -math.hypot(dy - guess[0], dx - guess[1]))
            if best is None or key > best[0]:
                best = (key, dy, dx)
    return best[1], best[2], best[0][0] / max(1, len(window))


def _landmarks(mark, marks_d, marks_t, guess, reach, rgbs, near):
    """((dy, dx), the frame's marks used) from the donor's other marks within near px of the lost one (the eyes
    beside a mouth) to the same marks in the frame being repaired (each the frame's closest mark within reach of
    where the move puts it, of a third to three times its px and its colour under KEEP_COLOUR), or (None, []) when
    none is found: a mouth goes where the face's eyes say, even when the model drew the face a pixel off."""
    shifts, used = [], []
    for m in marks_d:
        if m is mark or m["pixels"] == mark["pixels"] or math.dist(m["centre"], mark["centre"]) > near:
            continue
        want = (m["centre"][0] + guess[0], m["centre"][1] + guess[1])
        cand = [q for q in marks_t if math.dist(q["centre"], want) <= reach and m["px"] / 3 <= q["px"] <= 3 * m["px"]
                and (m["code"] == 0) == (q["code"] == 0)
                and (not m["code"] or pac._contrast(rgbs[m["code"]], rgbs[q["code"]]) < pac.KEEP_COLOUR)]
        if cand:
            q = min(cand, key=lambda q: math.dist(q["centre"], want))
            shifts.append((q["centre"][0] - m["centre"][0], q["centre"][1] - m["centre"][1]))
            used.append(q)
    if not shifts:
        return None, []
    return (round(sum(s[0] for s in shifts) / len(shifts)), round(sum(s[1] for s in shifts) / len(shifts))), used


def _draw(frame, donor, pixels, dy, dx, spec):
    """The donor's mark pixels drawn into frame moved by (dy, dx), over its own pixels only (never air or ink)."""
    drawn = []
    for y, x in pixels:
        ty, tx = y + dy, x + dx
        if 0 <= ty < len(frame) and 0 <= tx < len(frame[0]) and frame[ty][tx] is not None \
                and not spec.is_ink(frame[ty][tx]):
            frame[ty][tx] = donor[y][x]
            drawn.append([ty, tx])
    return drawn


def _reads(frame, spec, keys, ink, rgbs, eye_codes, mark, want, reach, least=0, white=None, lut=None):
    """Whether frame now shows a mark like this one (half to twice its px, over least px, its colour: under
    KEEP_COLOUR off it, a hole for a hole) within reach of want. Any mark of its size near there stopped the nudges
    before, though another mark beside it (an eye beside a mouth) was what it read. least: a kept mark's third, which
    kept() reads as the mark shrunk. white (pac._eye_white's, with lut): an eye's white left without its pupil
    (pac._blank_eye) is no eye."""
    a = pac._arrays([frame], spec, keys)[0][0]
    return any(math.dist(m["centre"], want) <= reach and max(mark["px"] / 2, least + 1e-9) <= m["px"] <= 2 * mark["px"]
               and (m["code"] == 0) == (mark["code"] == 0)
               and (not mark["code"] or pac._contrast(rgbs[m["code"]], rgbs[mark["code"]]) < pac.KEEP_COLOUR)
               and not (white is not None and pac._blank_eye(m, a, lut[a], white, eye_codes))
               for m in pac._pose_marks(a, ink, rgbs, eye_codes, None))


def _looked_for(feature, a, lut, centre, at, anchor, height, reach):
    """(place, reach): where the check looks for a lost mark on a pose (a, an int array; at, its anchor): a kept
    feature as kept() does (pac._kept_place: by its surroundings, within the followed reach), else its centre moved
    with the whole figure, within reach. A mark drawn back where the whole figure's move put it was read lost again
    by a check that follows the face, and undone."""
    if feature is not None:
        cy, cx, near = pac._kept_place(lut[a], a > 0, feature, at[0] - anchor[0], at[1] - anchor[1], height)
        return (cy, cx), near
    return (centre[0] + at[0] - anchor[0], centre[1] + at[1] - anchor[1]), reach


def _part_offset(feature, a, lut, anchor):
    """(dy, dx): where the check puts a kept part on a pose (a, an int array), against the drawing."""
    rows = np.nonzero(a.any(1))[0]
    height = int(rows.max() - rows.min() + 1) if len(rows) else len(a)
    at = pac._anchor(a)
    cy, cx, _ = pac._kept_place(lut[a], a > 0, feature, at[0] - anchor[0], at[1] - anchor[1], height)
    top, left, bottom, right = feature["box"]
    return round(cy - (top + bottom) / 2), round(cx - (left + right) / 2)


def _settled(feature, a, lut, anchor):
    """(dy, dx, cost): a named part's place on a pose that shows it, to the pixel: where its own colours lie nearest,
    a pixel at most from where its surroundings put it. A face's marks sway a pixel on a head that stands, and a mouth
    was copied a pixel off its donor's."""
    oy, ox = _part_offset(feature, a, lut, anchor)
    F = np.pad(lut[a], ((3, 3), (3, 3), (0, 0)), constant_values=-999)
    cells, rgb = feature["cells"] + 3, feature["cell_rgb"][:, :3]
    best = None
    for ty, tx in sorted(((y, x) for y in (-1, 0, 1) for x in (-1, 0, 1)), key=lambda q: abs(q[0]) + abs(q[1])):
        y = np.clip(cells[:, 0] + oy + ty, 0, F.shape[0] - 1)
        x = np.clip(cells[:, 1] + ox + tx, 0, F.shape[1] - 1)
        cost = float(np.minimum(np.abs(F[y, x] - rgb).sum(-1), 200).mean())
        if best is None or cost < best[2] - 1e-9:
            best = (oy + ty, ox + tx, cost)
    return best


def _beside(feature, spec, a, lut, anchor):
    """(dy, dx): where a named part a pose has lost belongs on it: by its surroundings, and to the pixel by the named
    parts beside it (the eyes over a mouth) that the pose shows, when they agree and lie within a pixel of that."""
    oy, ox = _part_offset(feature, a, lut, anchor)
    if not feature.get("named"):
        return oy, ox
    t, l, b, r = feature["context"]["box"]
    near = set()
    for f in spec.keep["features"]:
        if f is feature or not f.get("named") or f["box"][0] > b or f["box"][2] < t or f["box"][1] > r \
                or f["box"][3] < l:
            continue
        y, x, _ = _settled(f, a, lut, anchor)
        if pac._part_held(lut[a], a > 0, f, y, x) >= pac.NAMED_HAVE:
            near.add((y, x))
    if len(near) == 1:
        y, x = near.pop()
        if abs(y - oy) <= 1 and abs(x - ox) <= 1:
            return y, x
    return oy, ox


def _drawing_pixels(feature):
    """[(row, column, '#rrggbb')]: a kept feature's own pixels on the approved drawing, from the surroundings the keep
    list holds: a part's cells; a mark's pixels in its box under MARK_CONTRAST off its colour (a mouth's browns), and
    the drawing's pixels a pixel round them (the skin that closes it in: drawn on a frame whose face is shaded
    otherwise, a mouth alone touched the shade and read as no mark). [] when the list holds no surroundings."""
    ctx = feature.get("context")
    if ctx is None:
        return []
    t, l = ctx["box"][:2]
    hexes = lambda rgb: "#%02x%02x%02x" % tuple(int(v) for v in rgb[:3])   # noqa: E731
    if feature["kind"] == "part":
        return [(int(y), int(x), hexes(c)) for (y, x), c in zip(feature["cells"].tolist(), feature["cell_rgb"])]
    if feature.get("colour") is None:
        return []
    want = np.array(pac.hexrgb(pac.hexcol(feature["colour"])))
    top, left, bottom, right = feature["box"]
    H, W = ctx["shown"].shape
    own = {(y, x) for y in range(top, bottom + 1) for x in range(left, right + 1)
           if ctx["shown"][y - t, x - l] and np.abs(ctx["rgb"][y - t, x - l] - want).max() < pac.MARK_CONTRAST}
    ring = {(y + dy, x + dx) for y, x in own for dy in (-1, 0, 1) for dx in (-1, 0, 1)
            if 0 <= y + dy - t < H and 0 <= x + dx - l < W and ctx["shown"][y + dy - t, x + dx - l]} - own
    return [(y, x, hexes(ctx["rgb"][y - t, x - l])) for y, x in sorted(own | ring)]


def _from_drawing(feature, label, rule, t, out, spec, keys, lut, anchor, repairs):
    """Draw a kept feature no frame shows from the approved drawing: its own pixels (_drawing_pixels) where the check
    looks for it on frame t (pac._kept_place). True when drawn; the check after the repair undoes it if it still
    reads it lost. A generated wizard sheet drew its mouth faint on every frame: no frame could lend it."""
    pixels = _drawing_pixels(feature)
    if not pixels:
        return False
    here = pac._arrays([out[t]], spec, keys)[0][0]
    rows = np.nonzero(here.any(1))[0]
    height = int(rows.max() - rows.min() + 1) if len(rows) else len(here)
    at = pac._anchor(here)
    cy, cx, _ = pac._kept_place(lut[here], here > 0, feature, at[0] - anchor[0], at[1] - anchor[1], height)
    top, left, bottom, right = feature["box"]
    oy, ox = round(cy - (top + bottom) / 2), round(cx - (left + right) / 2)
    if feature.get("named"):
        oy, ox = _beside(feature, spec, here, lut, anchor)
    H, W = len(out[t]), len(out[t][0])
    drawn, was = [], []
    for y, x, colour in pixels:
        ty, tx = y + oy, x + ox
        if 0 <= ty < H and 0 <= tx < W:
            was.append(out[t][ty][tx])
            out[t][ty][tx] = colour
            drawn.append([ty, tx])
    if not drawn:
        return False
    repairs.append({"mark": label, "rule": rule, "frame": t, "donor": "drawing", "shift": [oy, ox],
                    "placed": "from the approved drawing, by its surroundings", "match": None, "pixels": drawn,
                    "_was": was, "_key": (rule, feature["id"], None, None, None, None)})
    return True


def _repair_part(fault, label, spec, frames, out, arrs, lut, repairs, skipped, keys, avoid=()):
    """A lost part (a limb, a tail: kept() names it) drawn back: from the nearest frame that shows it (pac._part_held
    at PART_HAVE), its pixels where the check puts the part there copied to where the check puts it on the frame
    that lost it. Only the part's own pixels on the drawing are drawn, and a drawing the check still reads as lost is
    undone with the others. A band's donor holds BAND_DONOR of it: a thin row copied from a pose that draws part of
    it reads as lost again (a generated fighter's headband, lost on 7 of 8 poses, the eighth holding 64 % of it, was
    left as it was); with no such pose it is drawn from the approved drawing, as on clean idles every pose held all
    of it. avoid: more frames never taken as donor (the sheet's own poses the check named for the part)."""
    feature = next(f for f in spec.keep["features"] if f["id"] == fault["feature"])
    anchor = tuple(spec.keep["anchor"])
    missing, n = set(fault["frames"]) | set(avoid), len(frames)
    bar = BAND_DONOR if feature.get("band") or feature.get("named") else pac.PART_HAVE
    held = {d: pac._part_held(lut[arrs[d]], arrs[d] > 0, feature, *_part_offset(feature, arrs[d], lut, anchor))
            for d in range(n) if d not in missing}
    lost = set(fault["frames"])
    if feature.get("named") and 2 * len(lost) > n:         # lost on most poses: the model changed the design, and
        held = {}                                         # the few that pass are no model for the rest
        lost = set(range(n)) - set(feature.get("leave", ()))
    elif bar == BAND_DONOR and not any(v >= bar for v in held.values()):   # no pose holds it whole: each pose that
        lost |= set(held) - set(feature.get("leave", ()))   # draws some of it takes the drawing's too. Drawn on the
    for t in sorted(lost):                                # four poses named alone, a generated fighter's headband,
                                                          # gone from all eight, flickered
        donor = None
        for d in sorted(held, key=lambda d: (min((d - t) % n, (t - d) % n), d)):
            if held[d] >= bar:
                donor = (d, *(_settled if feature.get("named") else _part_offset)(feature, arrs[d], lut, anchor)[:2])
                break
        if donor is None:
            if not _from_drawing(feature, label, "keep", t, out, spec, keys, lut, anchor, repairs):
                skipped.append({"mark": label, "frames": [t], "why": "no frame shows the part where it belongs"})
            continue
        d, oy, ox = donor
        here = pac._arrays([out[t]], spec, keys)[0][0]  # the codes lut was built on: a table of its own gave
        ty, tx = _beside(feature, spec, here, lut, anchor) if here.shape == arrs[d].shape else (oy, ox)   # each
        H, W = len(out[t]), len(out[t][0])                # pixel another frame's colour, and the part another place
        Hd, Wd = len(frames[d]), len(frames[d][0])
        drawn, was = [], []
        for y, x in feature["cells"].tolist():
            sy, sx, dy_, dx_ = y + oy, x + ox, y + ty, x + tx
            if 0 <= sy < Hd and 0 <= sx < Wd and 0 <= dy_ < H and 0 <= dx_ < W and frames[d][sy][sx] is not None:
                was.append(out[t][dy_][dx_])
                out[t][dy_][dx_] = frames[d][sy][sx]
                drawn.append([dy_, dx_])
        repairs.append({"mark": label, "rule": "keep", "frame": t, "donor": d, "shift": [ty - oy, tx - ox],
                        "placed": "a part, by its surroundings", "match": None, "pixels": drawn, "_was": was,
                        "_key": _key(fault)})


def _parts_again(found, after, repairs, spec, frames, out, arrs, lut, skipped, keys):
    """A second pass for the kept parts the first drew back: a pose the check now names (cut short, as its
    neighbours hold all of the part and it holds a part of it) that it did not name before is drawn too, as
    _repair_part draws (a generated fighter's headband drawn on 7 poses left the eighth, holding 64 % of it, cut
    short). Donors come off the sheet as it was, so no pose the check named for the part before is one (a pose cut
    short there would give its part of it). The new repairs: [repair]."""
    before = {}
    for f in found["faults"]:
        if f["rule"] == "keep" and "feature" in f:
            before.setdefault(f["feature"], set()).update(f["frames"])
    drawn = {r["_key"] for r in repairs}
    second = []
    for f in after["faults"]:
        if (f["rule"] != "keep" or f.get("kind") != "part" or "feature" not in f or f.get("posed")
                or _key(f) not in drawn):
            continue
        new = sorted(set(f["frames"]) - before.get(f["feature"], set()))
        if new:
            label = f.get("name") or f"keep at row {f.get('row', f.get('box', [0, 0])[0])}"
            _repair_part(dict(f, frames=new), label, spec, frames, out, arrs, lut, second, skipped, keys,
                         avoid=before.get(f["feature"], set()))
    return second


def _pose(a, anchor):
    """(dy, dx, height): a pose's whole move from the drawing (its anchor against the keep list's) and its height."""
    rows = np.nonzero(a.any(1))[0]
    pr, pc = pac._anchor(a)
    return pr - anchor[0], pc - anchor[1], int(rows.max() - rows.min() + 1) if len(rows) else a.shape[0]


def _repair_piece(fault, label, spec, frames, out, arrs, lut, repairs, skipped, keys):
    """A lost piece apart from the figure (a floating gem, a sparkle: kept() names it) drawn back from the nearest frame
    that shows it (pac._pieces_found), with the pieces of its colour the donor draws within two reaches of it (a
    sparkle drawn in bits). Placed by its own track: its place against the figure's anchor on the nearest frames
    either side that show it, between them by how far each is round the loop, then matched on the pixels around it
    within a pixel (_align), as it floats by what it hangs from. On two generated wizards that put the drawn piece
    0.5 and 1.1 px off the erased one's centre, the model's own jitter of it from frame to frame being 0.7-1.6 px.
    Never drawn onto the figure or another piece: every pixel on air, none beside the figure or a piece, the shifts
    within NUDGE tried nearest first. Not drawn where the frame has a like piece no kept piece took within
    PIECE_MOVED reaches (it drifted, and reads as lost): drawing it again would double it."""
    feats = [f for f in spec.keep["features"] if f["keep"]]
    fi = next(i for i, f in enumerate(feats) if f["id"] == fault["feature"])
    feature = feats[fi]
    anchor = tuple(spec.keep["anchor"])
    rgb = np.array(spec.rgb(feature["colour"])[:3])
    missing, n = set(fault["frames"]), len(frames)
    shown = {}                                            # frame: the piece standing for it, and its place
    for k in range(n):
        if k not in missing and arrs[k].shape == arrs[0].shape:
            dy, dx, h = _pose(arrs[k], anchor)
            got = pac._pieces_found(feats, arrs[k], lut[arrs[k]], dy, dx, h, spec)
            if fi in got:
                ys, xs = got[fi]
                pr, pc = pac._anchor(arrs[k])
                shown[k] = (got[fi], (ys.mean() - pr, xs.mean() - pc), h)
    for t in sorted(missing):
        if not shown:
            skipped.append({"mark": label, "frames": [t], "why": "no frame shows the piece near its place"})
            continue
        here = pac._arrays([out[t]], spec, keys)[0][0]
        if here.shape != arrs[0].shape:
            skipped.append({"mark": label, "frames": [t], "why": "a frame of another size"})
            continue
        ty, tx, height = _pose(here, anchor)
        reach = pac.PIECE_WIDE * max(pac.PIECE_LEAST, pac.KEEP_REACH * height)
        pr, pc = pac._anchor(here)
        before = min(shown, key=lambda k: ((t - k) % n, k))
        after = min(shown, key=lambda k: ((k - t) % n, k))
        db, da = (t - before) % n, (after - t) % n
        w = da / (db + da) if before != after else 1.0
        rel = [w * shown[before][1][i] + (1 - w) * shown[after][1][i] for i in (0, 1)]
        want = (pr + rel[0], pc + rel[1])                 # where its own track puts it
        pieces = pac._blobs(here > 0)
        figure = max(pieces, key=lambda q: len(q[0]))
        others = [q for q in pieces if q is not figure]
        taken = {(int(qy[0]), int(qx[0])) for qy, qx in pac._pieces_found(feats, here, lut[here], ty, tx, height,
                                                                          spec).values()}
        like = [q for q in others if (int(q[0][0]), int(q[1][0])) not in taken and len(q[0]) >= feature["px"] / 3
                and (np.abs(lut[here[q]] - rgb).max(-1) < pac.MARK_CONTRAST).any()
                and math.dist((q[0].mean(), q[1].mean()), want) <= PIECE_MOVED * reach]
        if like:                                          # drifted, not lost: drawing it again would double it
            q = min(like, key=lambda q: math.dist((q[0].mean(), q[1].mean()), want))
            off = math.dist((q[0].mean(), q[1].mean()), want)
            skipped.append({"mark": label, "frames": [t], "why": f"a like piece {off:.0f} px off its place at row "
                            f"{int(q[0].min())}, column {int(q[1].min())}: drifted, not lost"})
            continue
        d = min(shown, key=lambda k: (min((k - t) % n, (t - k) % n), k))
        (ys, xs), _, _ = shown[d]
        cy, cx = ys.mean(), xs.mean()
        dy_, dx_, dh = _pose(arrs[d], anchor)
        theirs = {(int(y), int(x)) for i, (qy, qx) in pac._pieces_found(feats, arrs[d], lut[arrs[d]], dy_, dx_, dh,
                                                                         spec).items() if i != fi
                  for y, x in zip(qy.tolist(), qx.tolist())}
        bits = pac._blobs(arrs[d] > 0)                    # its bits: the donor's pieces of its colour round it that
        bits.remove(max(bits, key=lambda q: len(q[0])))   # no other kept piece took (a sparkle drawn in bits)
        pixels = sorted({(int(y), int(x)) for qy, qx in bits
                         if math.dist((qy.mean(), qx.mean()), (cy, cx)) <= 2 * reach
                         and (np.abs(lut[arrs[d][qy, qx]] - rgb).max(-1) < pac.MARK_CONTRAST).any()
                         and (int(qy[0]), int(qx[0])) not in theirs
                         for y, x in zip(qy.tolist(), qx.tolist())} | set(zip(ys.tolist(), xs.tolist())))
        guess = (round(want[0] - cy), round(want[1] - cx))
        sy, sx, share = _align(frames[d], out[t], pixels, guess, 1, spec.rgb, height)
        H, W = here.shape
        near = pac._dilate(here > 0, 1)                   # beside the figure or a piece already there
        best = None
        for ny, nx in sorted(((sy + a, sx + b) for a in range(-NUDGE, NUDGE + 1) for b in range(-NUDGE, NUDGE + 1)),
                             key=lambda s: (abs(s[0] - sy) + abs(s[1] - sx), s)):
            if all(0 <= y + ny < H and 0 <= x + nx < W and not near[y + ny, x + nx] for y, x in pixels):
                best = (ny, nx)
                break
        if best is None:
            skipped.append({"mark": label, "frames": [t], "why": "no place apart from the figure near where it goes"})
            continue
        ny, nx = best
        drawn = [[y + ny, x + nx] for y, x in pixels]
        trial = [r[:] for r in out[t]]
        for (y, x), (oy, ox) in zip(drawn, pixels):
            trial[y][x] = frames[d][oy][ox]
        was = _take(out, t, trial, drawn)
        placed = "a piece apart, by its own track and the pixels around it"
        if (ny, nx) != (sy, sx):
            placed += f", nudged {ny - sy:+d}, {nx - sx:+d} off the figure"
        repairs.append({"mark": label, "rule": "keep", "frame": t, "donor": d, "shift": [ny, nx], "placed": placed,
                        "match": round(share, 2), "pixels": drawn, "_was": was, "_key": _key(fault)})


def _move_back(out, t, move, spec, label, fault, repairs):
    """A kept mark frame t drew off its place (kept() names it moved, with its pixels and the shift that puts it
    back) moved back: its old place painted with the commonest colour round it that is neither air nor ink (its
    patch's), then its pixels drawn shifted, over the figure only, never air or ink. Its own pixels, so a mouth a model
    drew in another brown stays that brown. The check after the repair undoes it if it still reads the mark off."""
    frame = out[t]
    H, W = len(frame), len(frame[0])
    own = [tuple(q) for q in move["pixels"]]
    mine = set(own)
    ring = [frame[y + a][x + b] for y, x in own for a in (-1, 0, 1) for b in (-1, 0, 1)
            if (y + a, x + b) not in mine and 0 <= y + a < H and 0 <= x + b < W and frame[y + a][x + b] is not None
            and not spec.is_ink(frame[y + a][x + b])]
    if not ring:
        return False
    fill = max(set(ring), key=ring.count)
    dy, dx = move["shift"]
    colours = {q: frame[q[0]][q[1]] for q in own}
    was = {}
    for y, x in own:
        was[(y, x)] = frame[y][x]
        frame[y][x] = fill
    for (y, x), c in colours.items():
        ty, tx = y + dy, x + dx
        if 0 <= ty < H and 0 <= tx < W and frame[ty][tx] is not None and not spec.is_ink(frame[ty][tx]):
            was.setdefault((ty, tx), frame[ty][tx])
            frame[ty][tx] = c
    changed = [[y, x] for y, x in was if frame[y][x] != was[(y, x)]]
    repairs.append({"mark": label, "rule": fault["rule"], "frame": t, "donor": "itself", "shift": [dy, dx],
                    "placed": "moved back to its place, its old place painted with its patch's colour", "match": None,
                    "pixels": changed, "_was": [was[tuple(q)] for q in changed], "_key": _key(fault)})
    return True


def _paint_over(out, t, pixels, spec, label, fault, repairs):
    """A second copy of a kept mark frame t drew beside it (kept() names it doubled, with its pixels) painted over
    with the commonest colour round it that is neither air nor ink (its patch's). The check after the repair undoes
    it if it still reads the mark drawn twice there."""
    frame = out[t]
    H, W = len(frame), len(frame[0])
    own = {tuple(q) for q in pixels}
    ring = [frame[y + a][x + b] for y, x in own for a in (-1, 0, 1) for b in (-1, 0, 1)
            if (y + a, x + b) not in own and 0 <= y + a < H and 0 <= x + b < W and frame[y + a][x + b] is not None
            and not spec.is_ink(frame[y + a][x + b])]
    if not ring:
        return False
    fill = max(set(ring), key=ring.count)
    changed = sorted([y, x] for y, x in own if frame[y][x] != fill)
    was = [frame[y][x] for y, x in changed]
    for y, x in changed:
        frame[y][x] = fill
    repairs.append({"mark": label, "rule": fault["rule"], "frame": t, "donor": "itself", "shift": [0, 0],
                    "placed": "its second copy painted over with its patch's colour", "match": None,
                    "pixels": changed, "_was": was, "_key": _key(fault)})
    return True


def _take_off(out, t, pixels, spec, fault, repairs):
    """A piece frame t added in a colour the other frames have not (added names it, with its pixels) taken off: to
    air where air is most of the ring round it (a piece standing out of the figure), else painted with the
    commonest colour of the ring that is not ink (the patch it lies on), or the commonest of the ring."""
    frame = out[t]
    H, W = len(frame), len(frame[0])
    own = {tuple(q) for q in pixels}
    ring = [frame[y + a][x + b] if 0 <= y + a < H and 0 <= x + b < W else None
            for y, x in own for a in (-1, 0, 1) for b in (-1, 0, 1) if (y + a, x + b) not in own]
    drawn = [v for v in ring if v is not None]
    if 2 * len(drawn) <= len(ring):
        fill = None
    else:
        plain = [v for v in drawn if not spec.is_ink(v)] or drawn
        fill = max(set(plain), key=plain.count)
    changed = sorted([y, x] for y, x in own if frame[y][x] != fill)
    was = [frame[y][x] for y, x in changed]
    for y, x in changed:
        frame[y][x] = fill
    top, left = min(own)
    repairs.append({"mark": f"a piece added at row {top}, column {left}", "rule": "added", "frame": t,
                    "donor": "itself", "shift": [0, 0], "match": None, "pixels": changed, "_was": was,
                    "placed": "taken off to air" if fill is None else "painted over with the colour round it",
                    "_key": _key(fault)})


def _take(out, t, trial, drawn):
    """Frame t of out becomes trial, a copy with drawn's pixels changed; what those pixels were in out[t] just before
    (an earlier repair's too) is returned, for _undo. Taken off the sheet's frame instead, undoing this repair would
    paint the sheet's pixels back over an earlier repair that took."""
    was = [out[t][y][x] for y, x in drawn]
    out[t] = trial
    return was


def _undo(out, undone, repairs):
    """Each repair in undone (in the order they were drawn) taken back: its pixels given what they were just before
    it drew them ("_was"), the last drawn first, so two repairs drawn over each other in one frame give the frame
    back as it was, and a repair kept keeps what it drew under one undone after it. repairs: every repair, in the
    order drawn; a pixel a kept one drew later on that frame stays as it drew it (undoing a drawing beside it would
    erase the kept one's pixels there)."""
    gone = {id(r) for r in undone}
    for r in reversed(undone):
        later = {tuple(q) for k in repairs[next(i for i, x in enumerate(repairs) if x is r) + 1:]
                 if id(k) not in gone and k["frame"] == r["frame"] for q in k["pixels"]}
        for (y, x), v in zip(r["pixels"], r["_was"]):
            if (y, x) not in later:
                out[r["frame"]][y][x] = v


def _key(fault):
    return (fault["rule"], fault.get("feature"), fault.get("row"), fault.get("column"), fault.get("px"),
            fault.get("eye"))


def _still(fault, repair):
    """An added fault after the repair naming a piece on the pixels the repair took off."""
    took = {tuple(q) for q in repair["pixels"]}
    return any(v["frame"] == repair["frame"] and took & {tuple(q) for q in v["pixels"]} for v in fault.get("extra", ()))


def _near(fault, repair):
    """A lostmark fault after the repair naming the same mark (its place may be read on another frame now): within
    3 px of its place, the eye for the eye, half to twice its px. Another mark lost beside it (the other eye, with
    no donor) undid a repair that took."""
    key = repair["_key"]
    return (fault["rule"] == "lostmark" == key[0] and fault.get("row") is not None
            and math.dist((fault["row"], fault["column"]), key[2:4]) <= 3
            and bool(fault.get("eye")) == bool(key[5])
            and (key[4] is None or fault.get("px") is None or key[4] / 2 <= fault["px"] <= 2 * key[4]))


def _place(fault, spec, arrs):
    """(centre, px, anchor): where a lost mark sits, on the drawing or the frame its place was read on."""
    if fault["rule"] == "keep":
        feature = next(f for f in spec.keep["features"] if f["id"] == fault["feature"])
        top, left, bottom, right = feature["box"]
        return ((top + bottom) / 2, (left + right) / 2), feature["px"], tuple(spec.keep["anchor"])
    shown = fault["frame"]
    return (fault["row"] + 0.5, fault["column"] + 0.5), fault["px"], pac._anchor(arrs[shown])


def close_gaps(frame, spec, keys=None):
    """Close the outline's gaps in one frame (rows of colours), as the check's gaps reads them: each run of 1-4
    coloured edge pixels with edge ink at both ends takes the colour of the ink beside it. Returns the pixels
    changed, [(row, column)]."""
    keys = {} if keys is None else keys
    (a,), ink = pac._arrays([frame], spec, keys)
    ink |= {code for colour, code in keys.items() if spec.is_ink(colour)}
    changed = []
    for ys, xs, (iy, ix) in pac._gap_runs(a, ink)[0]:
        colour = frame[iy][ix]
        for y, x in zip(ys.tolist(), xs.tolist()):
            frame[y][x] = colour
            changed.append([y, x])
    return changed


def repair(frames, spec, name="idle", gaps=False):
    """(repaired frames, log): every lost mark keep or lostmark names in the loop drawn back from the nearest donor
    frame whose mark reads there, and with gaps every frame's outline gaps closed (close_gaps); log holds
    "repairs", "skipped", "gaps" (pixels closed a frame), "before" and "after" (the faults, as rule and frames)."""
    loops = {name: frames}
    found = pac.findings(loops, spec)
    keys = {}
    arrs, ink = pac._arrays(frames, spec, keys)
    skip = spec.effects | spec.shadow                     # the drawing's colours a repair may draw that no frame
    for f in (spec.keep or {}).get("features", []):       # shows (a mouth every frame lost): in the table from the
        for _, _, colour in _drawing_pixels(f) if f["keep"] else ():   # start, or the next read of that frame
            if colour not in keys and colour not in skip:   # gave a code past the table's end
                keys[colour] = len(keys) + 1
                if spec.is_ink(colour):
                    ink.add(keys[colour])
    rgbs = {code: spec.rgb(colour) for colour, code in keys.items()}
    eye_codes = pac._eye_tones(spec, keys)               # the eye as a frame redraws it
    eye_rgb = spec.eye if spec.eye is not None else (spec.keep or {}).get("eye")
    eye_rgb = spec.rgb(eye_rgb) if eye_rgb is not None else None
    lut = np.full((len(keys) + 1, 3), -999, int)
    for code, rgb in rgbs.items():
        lut[code] = rgb[:3]
    n = len(frames)
    out = copy.deepcopy(frames)
    repairs, skipped = [], []
    # an added piece comes off first: an eye drawn in cyan is one, and taken off last it took the eye just drawn over it
    for fault in sorted(found["faults"], key=lambda f: f["rule"] != "added"):
        if fault["rule"] not in REPAIRED or (fault["rule"] == "keep" and "feature" not in fault):
            continue                                      # (a keep list naming no eye colour: nothing to draw)
        label = fault.get("name") or f"{fault['rule']} at row {fault.get('row', fault.get('box', [0, 0])[0])}"
        if fault["rule"] == "added":                      # a piece in a colour the others have not: taken off
            for v in fault.get("extra", ()):
                _take_off(out, v["frame"], v["pixels"], spec, fault, repairs)
            continue
        if fault["rule"] == "doubled":                    # drawn twice: the copy painted over, the mark left
            for v in fault.get("extra", ()):
                if not _paint_over(out, v["frame"], v["pixels"], spec, label, fault, repairs):
                    skipped.append({"mark": label, "frames": [v["frame"]], "why": "drawn twice, and no patch round "
                                    "its copy to paint it with"})
            continue
        if fault.get("kind") == "part" and fault["rule"] == "keep":
            if fault.get("posed"):                        # a walk's limb posed otherwise reads as lost: drawing the
                skipped.append({"mark": label, "frames": fault["frames"], "why": "a travel loop's limb not found as "
                                "the drawing has it: lost, or posed otherwise; not drawn in, as that would double a "
                                "limb drawn otherwise (look at the frame, or have it redrawn)"})
                continue                                  # drawing's in doubled a generated fighter's arm and leg
            _repair_part(fault, label, spec, frames, out, arrs, lut, repairs, skipped, keys)
            continue
        if fault.get("kind") == "piece" and fault["rule"] == "keep":
            _repair_piece(fault, label, spec, frames, out, arrs, lut, repairs, skipped, keys)
            continue
        centre, px, anchor = _place(fault, spec, arrs)
        feature = (next(f for f in spec.keep["features"] if f["id"] == fault["feature"])
                   if fault["rule"] == "keep" else None)
        missing = set(fault["frames"])
        for t in sorted(missing):
            if t in fault.get("moved", ()):               # the check found it drawn off its place: put it back
                move = next(v for v in fault.get("moves", ()) if v["frame"] == t)
                if not _move_back(out, t, move, spec, label, fault, repairs):
                    skipped.append({"mark": label, "frames": [t], "why": "drawn off its place, and no patch round it "
                                    "to paint its old place with"})
                continue
            donors = sorted((d for d in range(n) if d not in missing),
                            key=lambda d: (min((d - t) % n, (t - d) % n), d))
            shrunk = feature is not None and not feature.get("blink")   # a kept mark at a third is it shrunk
            white = (pac._eye_white(pac.read_keep(dict(spec.keep, features=[feature]))["features"][0], eye_rgb)
                     if feature is not None and feature.get("blink") and eye_codes and eye_rgb is not None
                     else None)                           # an eye with a white: one left without its pupil is lost
            least = feature.get("part", feature["px"]) / 3 if shrunk else 0
            gots = []                                     # every frame that shows the mark near its place, nearest
            for d in donors:                              # first: one whose mark does not read where it is drawn
                rows = [y for y, r in enumerate(arrs[d]) if r.any()]   # gives way to the next
                height = rows[-1] - rows[0] + 1 if rows else len(arrs[d])
                reach = max(2.0, pac.KEEP_REACH * height)
                da = pac._anchor(arrs[d])
                want, near = _looked_for(feature, arrs[d], lut, centre, da, anchor, height, reach)
                marks = [m for m in pac._pose_marks(arrs[d], ink, rgbs, eye_codes, None)
                         if math.dist(m["centre"], want) <= near and m["px"] <= 3 * px
                         and (least < m["px"] if shrunk else px / 3 <= m["px"])]
                if marks:
                    gots.append((d, min(marks, key=lambda m: math.dist(m["centre"], want)), reach, height))
            if not gots:
                if feature is None or not _from_drawing(feature, label, fault["rule"], t, out, spec, keys, lut, anchor,
                                                        repairs):
                    skipped.append({"mark": label, "frames": [t], "why": "no frame shows it near its place"})
                continue
            here = pac._arrays([out[t]], spec, keys)[0][0]
            first = best = moved = None
            for d, mark, reach, height in gots:
                ta, da = pac._anchor(arrs[t]), pac._anchor(arrs[d])
                guess = (round(ta[0] - da[0]), round(ta[1] - da[1]))
                marks_d = pac._pose_marks(arrs[d], ink, rgbs, eye_codes, None)
                tones = ({q for q, v in rgbs.items() if q not in ink and pac._contrast(v[:3], rgbs[mark["code"]][:3])
                          < pac.MARK_CONTRAST} if mark["code"] and feature is None else set())
                # by the vote, the mark moved onto its patch's edge; a keep list's is the check's to call ("moved")
                marks_t = pac._pose_marks(here, ink, rgbs, eye_codes, None, edge_codes=tones)
                by, used = _landmarks(mark, marks_d, marks_t, guess, reach, rgbs, round(AROUND * height) + 4)
                placed = "by the marks beside it"
                if by is not None:
                    dy, dx = by
                    share = None
                else:
                    placed = "by the pixels around it"
                    dy, dx, share = _align(frames[d], out[t], mark["pixels"], guess, math.ceil(reach), spec.rgb, height)
                there = (mark["centre"][0] + dy, mark["centre"][1] + dx)
                if moved is None:                         # a kept mark the check could call moved and called lost
                    own = (feature is not None and not feature.get("blink") and feature.get("context") is not None
                           and mark["code"])              # is drawn: it tells moved from lost by the drawing beside
                    moved = [] if own else [              # it, which a list without surroundings, a hole and the eye
                        q for q in marks_t if not any(q is u for u in used)   # a piece on the patch's edge only as
                        and math.dist(q["centre"], there) <= MOVED * (   # near as kept() calls it moved
                            max(2.0, pac.KEEP_FINE * height) if q.get("edge") else reach)
                        and max(mark["px"] / 2, least + 1e-9) <= q["px"] <= 2 * mark["px"]   # not one kept()
                        and (q["code"] == 0) == (mark["code"] == 0)                       # reads as it shrunk
                        and (not q["code"] or pac._contrast(rgbs[q["code"]], rgbs[mark["code"]]) < pac.KEEP_COLOUR)
                        and not (q["code"] and pac._drawn_there(   # one the donor draws there too is the drawing's
                            lut[arrs[d]], arrs[d] > 0, q["pixels"], rgbs[q["code"]], dy, dx, set(mark["pixels"]))
                            >= 0.5)                       # (a blob's shaded edge, 4 px off, kept its lost eye out)
                        and not (white is not None and pac._blank_eye(q, here, lut[here], white, eye_codes))]
                    if moved:                             # drawn a few px off, not lost: drawing it again doubles it
                        break
                want_t, near_t = _looked_for(feature, here, lut, centre, pac._anchor(here), anchor, height, reach)
                for ny, nx in sorted(((dy + a, dx + b) for a in range(-NUDGE, NUDGE + 1)
                                      for b in range(-NUDGE, NUDGE + 1)),
                                     key=lambda s: (abs(s[0] - dy) + abs(s[1] - dx), s)):
                    trial = [r[:] for r in out[t]]
                    drawn = _draw(trial, frames[d], mark["pixels"], ny, nx, spec)
                    if drawn and _reads(trial, spec, keys, ink, rgbs, eye_codes, mark, want_t, near_t, least, white,
                                        lut):
                        best = (ny, nx, trial, drawn)
                        break
                if best is not None:
                    if (best[0], best[1]) != (dy, dx):
                        placed += f", nudged {best[0] - dy:+d}, {best[1] - dx:+d} to read as the mark"
                    break
                if first is None:
                    first = (d, mark, dy, dx, placed, share)
            if moved:
                q = min(moved, key=lambda q: math.dist(q["centre"], there))
                skipped.append({"mark": label, "frames": [t], "why": f"drawn {math.dist(q['centre'], there):.0f} px "
                                f"off its place at row {q['box'][0]}, column {q['box'][1]}, not lost"})
                continue
            if best is None:                              # no nudge of any donor reads as the mark: the nearest
                d, mark, dy, dx, placed, share = first    # drawn where it was placed, and the check after decides
                trial = [r[:] for r in out[t]]
                best = (dy, dx, trial, _draw(trial, frames[d], mark["pixels"], dy, dx, spec))
            dy, dx, trial, drawn = best
            was = _take(out, t, trial, drawn)
            repairs.append({"mark": label, "rule": fault["rule"], "frame": t, "donor": d, "shift": [dy, dx],
                            "placed": placed, "match": None if share is None else round(share, 2), "pixels": drawn,
                            "_was": was, "_key": _key(fault)})
    after = pac.findings({name: out}, spec)
    undone = [r for r in repairs if any((_key(f) == r["_key"] and (r["rule"] != "added" or _still(f, r)))
                                        or _near(f, r) for f in after["faults"]
                                        if f["rule"] == r["rule"] and r["frame"] in f["frames"])]
    _undo(out, undone, repairs)                           # the check still reads it lost: the drawing did not take
    for r in undone:
        repairs.remove(r)
        if r["donor"] == "itself":
            why = "moved back to its place, the check still read it off or lost there, so the move was undone"
        elif r["rule"] == "added":
            why = "taken off, the check still read a piece added there, so the change was undone"
        elif r["rule"] == "doubled":
            why = "its copy painted over, the check still read it drawn twice there, so the painting was undone"
        else:
            source = "the drawing" if r["donor"] == "drawing" else f"frame {r['donor']}"
            why = f"drawn from {source}, the check still read it lost there, so the drawing was undone"
        skipped.append({"mark": r["mark"], "frames": [r["frame"]], "why": why})
    second = _parts_again(found, after, repairs, spec, frames, out, arrs, lut, skipped, keys)
    if second:                                            # a part drawn back on the poses round one that holds less
        after = pac.findings({name: out}, spec)            # of it: that one now reads cut short, and is drawn too
        undone = [r for r in second if any(_key(f) == r["_key"] for f in after["faults"]
                                           if f["rule"] == "keep" and r["frame"] in f["frames"])]
        _undo(out, undone, repairs + second)
        for r in undone:
            second.remove(r)
            skipped.append({"mark": r["mark"], "frames": [r["frame"]], "why": "drawn once its neighbours were, the "
                            "check still read it lost there, so the drawing was undone"})
        repairs += second
        if undone:
            after = pac.findings({name: out}, spec)
    closed = {}
    if gaps:                                              # every frame: a broken outline flickers between poses;
        for t in range(n):                                # after the undoing, which would open what this closed
            px = close_gaps(out[t], spec, keys)
            if px:
                closed[t] = len(px)
    if undone or closed:
        after = pac.findings({name: out}, spec)
    for r in repairs:
        del r["_was"], r["_key"]

    def brief(faults):
        return [{"rule": f["rule"], "frames": f["frames"], "text": f["text"], **(
            {k: f[k] for k in ("kind", "name", "box", "moved", "posed") if k in f})} for f in faults]   # not "moves": big
    return out, {"repairs": repairs, "skipped": skipped, "gaps": closed, "before": brief(found["faults"]),
                 "after": brief(after["faults"]), "redraw": _redraw(after["faults"], n, name)}


def _what(fault, frame=None):
    """How a lost feature is named to a person or an image model; one a frame drew off its place, as moved; one it
    drew twice, as doubled."""
    if fault["rule"] == "added":
        return "nothing the other poses do not have: take off the piece in a colour of its own"
    if fault["rule"] == "doubled":
        top, left = fault["box"][:2]
        return (f"{fault.get('name') or 'the mark'}, drawn twice: draw it once, at row {top}, column {left} of the "
                f"approved drawing")
    if fault["rule"] == "keep":
        what = fault.get("name") or {"part": "the part", "piece": "the piece"}.get(fault.get("kind"), "the mark")
        top, left = fault["box"][:2]
        if frame in fault.get("moved", ()):
            return f"{what}, drawn off its place: put it back at row {top}, column {left} of the approved drawing"
        if fault.get("posed"):
            return f"{what} (row {top}, column {left} of the approved drawing), if this pose lost it"
        return f"{what} (row {top}, column {left} of the approved drawing)"
    return f"the mark at row {fault['row']}, column {fault['column']}"


def _redraw(faults, n, name):
    """[{"frame", "missing", "prompt"}]: each frame the repair left a kept feature or a mark lost in, with what it
    lost and a prompt asking an image model to redraw that frame alone: the frames that hold are kept as they are."""
    lost = {}
    for f in faults:
        if f["rule"] in REPAIRED:
            for k in f["frames"]:
                lost.setdefault(k, []).append(_what(f, k))
    out = []
    for k in sorted(lost):
        items = "; ".join(lost[k])
        out.append({"frame": k, "missing": lost[k], "prompt": (
            f"Redraw only pose {k + 1} of the {n} in this {name} sprite sheet (counted from 1, left to right, row by "
            f"row). Keep the pose, the size, the position, the pixel grid, the palette and the outline as they are, "
            f"and draw what it lost, moved or doubled exactly as in the approved drawing: {items}. Leave every other pose untouched.")})
    return out


def _strip_image(frames, rgb):
    h, w = len(frames[0]), len(frames[0][0])
    im = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for k, f in enumerate(frames):
        for y, r in enumerate(f):
            for x, v in enumerate(r):
                if v is not None:
                    im.putpixel((k * w + x, y), tuple(rgb(v)[:3]) + (255,))
    return im


def _before_after(before, after, repaired, rgb, path):
    h, w = len(before[0]), len(before[0][0])
    Z = max(2, min(8, 960 // max(1, w * min(len(before), 8))))
    per = min(len(before), 8)
    rows = math.ceil(len(before) / per)
    cell_w, cell_h = w * Z + 6, h * Z + 6
    im = Image.new("RGB", (per * cell_w, rows * 2 * cell_h), (74, 66, 84))
    d = ImageDraw.Draw(im)
    for k in range(len(before)):
        col, row = k % per, k // per
        for line, frames in ((0, before), (1, after)):
            x0, y0 = col * cell_w + 3, (row * 2 + line) * cell_h + 3
            im.paste(pac._img(frames[k], rgb, Z), (x0, y0))
            if line == 1 and k in repaired:
                d.rectangle([x0 - 3, y0 - 3, x0 + w * Z + 2, y0 + h * Z + 2], outline=(80, 230, 90), width=2)
    im.save(path)


def main(argv):
    if "--help" in argv or "-h" in argv or not argv:
        print(__doc__)
        return 0 if argv else 2
    valued = {"--frame", "--frames", "--keep", "--eye", "--ink", "--effects", "--shadow", "--key", "--fps", "--out",
              "--name"}
    try:
        src, got, i = None, {}, 0
        while i < len(argv):
            if argv[i] in valued:
                if i + 1 >= len(argv):
                    raise ValueError(f"{argv[i]} needs a value")
                got[argv[i]] = argv[i + 1]
                i += 2
            elif argv[i] in ("--gaps", "--move"):
                got[argv[i]] = True
                i += 1
            elif argv[i].startswith("--") or src is not None:
                raise ValueError(f"unknown argument {argv[i]!r}")
            else:
                src = argv[i]
                i += 1
        if src is None or not os.path.exists(src):
            raise ValueError(f"no such strip, folder or GIF: {src}")

        def count(opt):
            v = got.get(opt)
            if v is not None and (not v.isdigit() or int(v) <= 0):
                raise ValueError(f"{opt} must be a whole number over 0, not {v!r}")
            return int(v) if v else None

        def cols(opt):
            return {pac.hexcol(c) for c in got.get(opt, "").split(",") if c.strip()}
        frame, frames_n = count("--frame"), count("--frames")
        if frame and frames_n:
            raise ValueError("give --frame or --frames, not both")
        try:
            fps = float(got.get("--fps", 30))
        except ValueError:
            raise ValueError(f"--fps must be a number, not {got['--fps']!r}") from None
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError(f"--fps must be a finite number over 0, not {got['--fps']!r}")
        name = got.get("--name", os.path.splitext(os.path.basename(os.path.normpath(src)))[0])
        if not name or name in (".", "..") or any(c in '/\\:<>"|?*' or ord(c) < 32 for c in name):
            raise ValueError(f"--name must be a file name, not {name!r}")
        key = pac.hexcol(got["--key"]) if "--key" in got else None
        frames = pac._load(src, frame, frames_n, fps, key, pac._InputBudget())
        if not frames:
            raise ValueError(f"no frames in {src}")
        if all(v is not None for f in frames for r in f for v in r):   # its ground read as the figure: nothing would
            raise ValueError(f"{src} has no transparent pixel in any frame, so its background would be read as the "
                             f"figure: name the background colour with --key #rrggbb, or bring a sheet an image "
                             f"model drew through fix_sheet.py")   # be found lost, and the run call it clean
        if len({pac._frame_size(f) for f in frames}) != 1:
            raise ValueError("the frames differ in size: repair needs one size")
        keep = None
        if "--keep" in got:
            try:
                with open(got["--keep"], encoding="utf-8") as fh:
                    keep = pac.read_keep(json.load(fh))
            except json.JSONDecodeError:
                raise ValueError(f"--keep {got['--keep']} is not JSON") from None
        spec = pac.Spec(ink=cols("--ink") or None, effects=cols("--effects"), shadow=cols("--shadow"),
                        eye=pac.hexcol(got["--eye"]) if "--eye" in got else None, fps=fps, style="redrawn",
                        keep=keep)
        folder = os.path.realpath(got.get("--out", "."))
        os.makedirs(folder, exist_ok=True)
        if os.path.isdir(src) and os.path.samefile(src, folder):
            folder = os.path.join(folder, "anim-repairs")
            if os.path.normcase(os.path.realpath(folder)) != os.path.normcase(folder):
                raise ValueError("anim-repairs must not redirect to another folder")
            os.makedirs(folder, exist_ok=True)
        targets = [os.path.join(folder, f"{name}_{tail}") for tail in ("repaired.png", "repair.json", "repair.png")]
        inputs = pac._png_paths(src) if os.path.isdir(src) else [src]
        if "--keep" in got:
            inputs.append(got["--keep"])
        for t in targets:
            if os.path.lexists(t) and not os.path.isfile(t):
                raise ValueError(f"output is not a file: {t}")
            if any(os.path.exists(t) and os.path.exists(s) and os.path.samefile(t, s) for s in inputs):
                raise ValueError(f"would write over an input: {t}")
        out, log = repair(frames, spec, name="move" if "--move" in got else "idle", gaps="--gaps" in got)
        # Finish all encoders before replacing any earlier result.
        with tempfile.TemporaryDirectory(dir=folder) as stage:
            files = [os.path.join(stage, os.path.basename(t)) for t in targets]
            _strip_image(out, spec.rgb).save(files[0])
            with open(files[1], "w", encoding="utf-8", newline="\n") as fh:
                json.dump(log, fh, indent=1)
                fh.write("\n")
            changed = {r["frame"] for r in log["repairs"]} | set(log["gaps"])
            _before_after(frames, out, changed, spec.rgb, files[2])
            for tmp, dest in zip(files, targets):
                pac._replace_manifest(tmp, dest)
    except (ValueError, OSError, KeyError, json.JSONDecodeError, Image.DecompressionBombError) as e:
        print(f"error: {e}  (--help lists the options)", file=sys.stderr)
        return 2
    print(f"{name}: {len(log['repairs'])} repair(s), {len(log['skipped'])} skipped")
    for r in log["repairs"]:
        how = r["placed"] + ("" if r["match"] is None else f", {r['match']:.0%} of them matching")
        source = {"drawing": "the drawing", "itself": "where it drew it"}.get(r["donor"], f"frame {r['donor']}")
        print(f"  {r['mark']}: frame {r['frame']} from {source}, shift {r['shift']}, "
              f"{len(r['pixels'])} px drawn, placed {how}")
    if log["gaps"]:
        print(f"  outline gaps closed: {sum(log['gaps'].values())} px over {len(log['gaps'])} frame(s)")
    for s in log["skipped"]:
        print(f"  skipped {s['mark']} in frames {s['frames']}: {s['why']}")
    left = [f for f in log["after"] if f["rule"] in REPAIRED]
    for f in log["after"]:
        print(f"  after: {f['text']}")
    for r in log["redraw"]:                               # what this tool could not draw back: ask for that frame
        print(f"  redraw frame {r['frame']}: {r['prompt']}")
    print("repaired:", targets[0], " log:", targets[1], " before and after:", targets[2])
    return 1 if left else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")     # a name the console's code page lacks is escaped, no crash
    if "--selftest" in sys.argv:
        try:
            import repair_sheet_selftest
        except ImportError:
            print("error: --selftest needs repair_sheet_selftest.py beside this file", file=sys.stderr)
            sys.exit(2)
        sys.exit(0 if repair_sheet_selftest.run() else 1)
    sys.exit(main(sys.argv[1:]))
