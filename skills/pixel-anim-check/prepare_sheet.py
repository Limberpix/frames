"""Turn a sprite sheet an image model drew (a grid of poses on a flat background, at its own size) into a strip of
frames on the approved drawing's own pixel grid, ready for pixel_anim_check.py and repair_sheet.py.

    python prepare_sheet.py SHEET.png --ref DRAWING.png [--grid CxR] [--colours N] [--cover 0.42] [--out DIR]
                            [--name NAME]
    python prepare_sheet.py --selftest
    python prepare_sheet.py --help

SHEET is the generated image. DRAWING is the approved character at game size (transparent background): every
frame comes out at its size, with the figure on its box.
1. Background: transparency when the sheet has it; else the colour of its four corners, every pixel within six
   times the corners' own spread of it (summed over the channels; 24 at least, 90 at most), and on a green key its
   greenish fringe too, and a ground shadow under the feet (the ground's colour darkened, in the figure's lowest
   quarter); in each cell, only what reaches the cell's edge, or a pocket the figure closes in all round of the
   ground's own colour (a gap); a pocket of another colour (an eye drawn near the ground's) is the figure's, and
   on a ground that is not a green key so is one of its colour that falls on the drawing's figure (dark trousers).
2. Cells: --grid CxR splits the sheet evenly (C columns, R rows, read row by row). Without it the grid is found:
   bands of rows with figure pixels split by empty rows, each band's columns by empty columns (gaps of 0.5 % of the
   sheet's side), a run under a quarter of the median (a spark alone in a gap) joined to its nearest. Give --grid
   when poses touch.
3. One scale: each cell's figure height against the drawing's; the median for every cell, a cell whose figure is
   5 % or more off the cells' median by its area's square root and 4 % by its width, the same way, taking its own
   (named in the log: the model drew it bigger or smaller). A pose only taller or shorter is a squash, a crouch or a
   stretch, and keeps the sheet's scale: a generated blob's idle squashes 25 % and widens 6 % (its area shrinks
   as its width grows), and was drawn back up to full height. The own scale is the pose's height against the
   drawing's, unless it is over 2.5 % off the one its area gives (the median scale times its area's square root
   against the median's): a crouch or a stretch moved its height, and the area's is used. Measured on seven
   generated fighter idles laid out 6 times as a sheet, each with one pose drawn 12 % bigger or smaller: a
   crouching pose drawn bigger was kept at the sheet's scale before and came out 7 % too tall, and now agrees with
   its frame in 75-100 % of its pixels; a pose that does not crouch comes back as before.
4. One anchor: the lowest row of the figure on the drawing's lowest row, the middle of its lowest quarter (the feet,
   the hem) on the drawing's. A ground shadow kept as figure moved that middle and the feet with it (step 1 drops
   it); fitting each pose's silhouette to the drawing's instead swayed a generated wizard 3 px. A sheet drawn on its own
   clean pixel grid has the game grid laid on that grid (under half a game pixel off the anchor), so no game pixel
   straddles two of its pixels (a generated blob's outline came out doubled and its feet broken). Then each pose is set
   up to 4 px sideways onto the first pose where that makes them a tenth more alike ("steady" in the log): a generated
   blob's poses sat 1-2 px either side and it slid from side to side, and a generated wizard's feet slid 2.5-4.5 px over
   four frames.
5. Down to the drawing's grid by vote, never an average: every sheet pixel is snapped to one palette first; a game
   pixel is drawn when --cover of its cell is figure, in the colour with the most area there. The palette is the
   drawing's own colours when it has 64 or fewer, else --colours tones (default 32) cut from the sheet's figure
   and 16 more from its saturated or bright pixels alone (a crystal, a glow, gold trim: small areas a cut over the
   whole figure merges away).
Out, in --out: <name>_strip.png (the frames side by side, the drawing's size each) and <name>_prepare.json (the
background, each cell's box and scale, the palette). A pose reaching past the drawing's box (a blob stretching 13 %
taller, its antennae 2 px over the top) is given room, not cut: the frames grow by the rows and columns it needs
("pad" in the log), and <name>_ref.png is the drawing with the same room. The next command is printed.
Exit code: 0 done, 2 a usage error (no grid found, a missing file, a drawing without transparency).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

KEY_TOL = 90                                              # summed channel distance from the key colour that is air,
KEY_SPREAD, KEY_LEAST = 6, 24                             # at most: the corners' own spread times this, at least this
GAP = 0.005                                               # an empty gap between poses, of the sheet's side
SLIVER = 0.25                                             # a run this share of the median run is a spark: joined
OWN_AREA, OWN_WIDE = 0.05, 0.04                          # a cell this far off the median area (its square root) and
OWN_AGREE = 0.025                                         # width the same way keeps its own scale, from its height
SHADOW_DARK, SHADOW_OFF = (0.4, 0.9), 10                  # a ground shadow: the ground's colour times this, this near
GRID_STEP, GRID_SURE = 40, 0.5                            # a colour change (summed channels); how well the changes
                                                          # must agree on a grid for the game grid to be laid on it
STEADY, STEADY_GAIN = 4, 0.1                              # a pose is set this far sideways onto the first, when that
                                                          # makes them this much more alike
POCKET_DRAWN = 0.6                                        # a pocket this much on the drawing's figure is the figure
POCKET_GROUND = 0.3                                       # a closed-in pocket this much the ground's colour is a gap
SHADOW_LEAST = 0.01                                       # and this share of the figure at least (the boy's: 6.7 %; a
                                                          # generated wizard's dark green fringe: 0.3 %)
REF_COLOURS = 64                                          # a drawing with this many colours or fewer is the palette
ACCENTS = 16                                              # tones cut from the sheet's vivid pixels alone


def _air(sheet):
    """(air mask, how it was read): transparency, or the corners' colour and its fringe: pixels within KEY_SPREAD
    times the corners' own spread of it (their 99th percentile, summed channels), between KEY_LEAST and KEY_TOL. A
    flat dark background asks a tight reach: an image model drew an idle with a #1c1f2b outline on a #2f3649 ground,
    72 apart, and a fixed 90 keyed the outline out with the ground; a noisy green screen (a generated sheet's corners
    spread about 21) keeps 90."""
    alpha = sheet[..., 3]
    if (alpha < 128).mean() > 0.05:
        return alpha < 128, "transparency"
    rgb = sheet[..., :3].astype(int)
    corners = np.concatenate([rgb[:8, :8].reshape(-1, 3), rgb[:8, -8:].reshape(-1, 3), rgb[-8:, :8].reshape(-1, 3),
                              rgb[-8:, -8:].reshape(-1, 3)])
    key = np.median(corners, 0)
    spread = float(np.percentile(np.abs(corners - key).sum(-1), 99))
    air = np.abs(rgb - key).sum(-1) < min(KEY_TOL, max(KEY_LEAST, KEY_SPREAD * spread))
    if _green(key):                                       # a green key leaves a greenish fringe round the figure
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        air |= (g > r + 40) & (g > b + 30)
    return air, "the colour #%02x%02x%02x and its fringe" % tuple(int(v) for v in key)


def _green(key):
    """A green key: green well over red and blue."""
    return key is not None and key[1] > key[0] + 60 and key[1] > key[2] + 60


def _key(sheet):
    """The ground's colour (the corners' median), or None on a transparent sheet."""
    if (sheet[..., 3] < 128).mean() > 0.05:
        return None
    rgb = sheet[..., :3].astype(int)
    return np.median(np.concatenate([rgb[:8, :8].reshape(-1, 3), rgb[:8, -8:].reshape(-1, 3),
                                     rgb[-8:, :8].reshape(-1, 3), rgb[-8:, -8:].reshape(-1, 3)]), 0)


def _open_air(a, rgb=None, key=None):
    """A cell's air (a bool array) less the pockets the figure closes in all round with under POCKET_GROUND of
    their pixels within KEY_LEAST of the ground's colour (summed channels): a generated boy's eye, drawn 36 off the
    ground's dark blue, was
    keyed out and left a hole, and a generated fighter's teal shirt, taken for a green key's fringe, left holes 150-230
    off it. A pocket of the ground's own colour stays air: a generated wizard's gap between staff and arm (its green
    core, ringed by a greenish fringe far off the key, which by its median turned the gap into figure and changed
    12-17 % of the strip), and the same boy's trousers (12-18 off), which no colour tells from a gap. Air is what
    reaches the cell's edge in 4-connected steps."""
    pad = np.pad(a, 1, constant_values=True)
    im = Image.fromarray(pad.astype(np.uint8) * 255).copy()   # a copy: one sharing the array is not filled
    ImageDraw.floodfill(im, (0, 0), 128)
    out = (np.array(im) == 128)[1:-1, 1:-1]
    if rgb is None or key is None:
        return out
    px = rgb.astype(int)
    ground = np.abs(px - np.asarray(key)).sum(-1) <= KEY_LEAST
    if _green(key):                                       # and a green key's fringe round a gap
        ground |= (px[..., 1] > px[..., 0] + 40) & (px[..., 1] > px[..., 2] + 30)
    for ys, xs in _pieces(a & ~out):
        if ground[ys, xs].mean() >= POCKET_GROUND:        # the ground itself, closed in: a gap
            out[ys, xs] = True
    return out


def _pieces(m):
    """4-connected pieces of a boolean array, as (ys, xs)."""
    im = Image.fromarray(m.astype(np.uint8)).copy()
    out, todo = [], m.copy()
    for y, x in zip(*np.nonzero(m)):
        if not todo[y, x]:
            continue
        ImageDraw.floodfill(im, (int(x), int(y)), 2)
        got = np.array(im) == 2
        ys, xs = np.nonzero(got)
        out.append((ys, xs))
        todo[got] = False
        im.paste(0, mask=Image.fromarray(got.astype(np.uint8) * 255))
    return out


def _ground_shadow(rgb, a, key):
    """The ground's shadow in a cell: pixels in the lowest quarter of the figure (a its air) whose colour is the
    ground's darkened, SHADOW_DARK of it, within SHADOW_OFF (summed channels) of that tone. An image model drew a soft
    ellipse under a boy's boots, #242436 on a #2f3649 ground; kept as figure it gave him a different lowest row and
    stray specks every frame, and his feet seemed to slide. Its outline (#24182a, a purple) is 15 off any darkened
    ground and stays. _open_air then lets only shadow joined to the outside go."""
    if key is None:
        return np.zeros(a.shape, bool)
    ys = np.nonzero((~a).any(1))[0]
    if not len(ys):
        return np.zeros(a.shape, bool)
    key = np.asarray(key, float)
    if not key.any():                                     # a black ground: no shadow is darker than it
        return np.zeros(a.shape, bool)
    px = rgb.astype(float)
    k = (px @ key) / float(key @ key)
    off = np.abs(px - k[..., None] * key).sum(-1)
    like = (off <= SHADOW_OFF) & (k >= SHADOW_DARK[0]) & (k <= SHADOW_DARK[1]) & ~a   # the figure's pixels only
    like[:ys.max() - (ys.max() - ys.min() + 1) // 4] = False
    if like.sum() < SHADOW_LEAST * (~a).sum():           # a green key's dark fringe, not a shadow
        like[:] = False
    return like


def _runs(filled, gap):
    """[(start, end)] of the runs of True, joined across gaps shorter than gap."""
    idx = np.nonzero(filled)[0]
    if not len(idx):
        return []
    out, start, last = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - last > gap:
            out.append((int(start), int(last)))
            start = i
        last = i
    out.append((int(start), int(last)))
    while len(out) > 1:                                   # a spark alone in a gap is joined to the nearest pose
        sizes = [b - a + 1 for a, b in out]
        k = min(range(len(out)), key=sizes.__getitem__)
        if sizes[k] >= SLIVER * float(np.median(sizes)):
            break
        left = out[k][0] - out[k - 1][1] if k > 0 else None
        right = out[k + 1][0] - out[k][1] if k + 1 < len(out) else None
        j = k - 1 if right is None or (left is not None and left <= right) else k + 1
        a, b = min(k, j), max(k, j)
        out[a:b + 1] = [(out[a][0], out[b][1])]
    return out


def cells(air, grid=None):
    """[(top, left, bottom, right)] of the cells, row by row."""
    H, W = air.shape
    if grid:
        cols, rows = grid
        return [(r * H // rows, c * W // cols, (r + 1) * H // rows - 1, (c + 1) * W // cols - 1)
                for r in range(rows) for c in range(cols)]
    fig = ~air
    gap = max(2, round(GAP * max(H, W)))
    out = []
    for top, bottom in _runs(fig.any(1), gap):
        for left, right in _runs(fig[top:bottom + 1].any(0), gap):
            out.append((top, left, bottom, right))
    return out


def _box(m):
    ys, xs = np.nonzero(m)
    return int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())


def _lower_middle(m):
    """The middle column of the figure's lowest quarter (the feet and the hem, not a staff's or a cape's reach)."""
    y0, y1, _, _ = _box(m)
    _, xs = np.nonzero(m[y0 + 3 * (y1 - y0) // 4:y1 + 1])
    return float(np.median(xs))


def _palette(ref, sheet_px, n):
    ref_px = ref[ref[..., 3] >= 128][:, :3]
    own = np.unique(ref_px, axis=0)
    if len(own) <= REF_COLOURS:
        return own.astype(np.uint8), "the drawing's own"
    def cut(px, k):
        q = Image.fromarray(px.reshape(-1, 1, 3).astype(np.uint8), "RGB").quantize(colors=k,
                                                                                    method=Image.Quantize.MEDIANCUT)
        return np.array(q.getpalette()[:3 * k], np.uint8).reshape(-1, 3)
    px = sheet_px.astype(int)
    mx, mn = px.max(1), px.min(1)
    lum = 0.299 * px[:, 0] + 0.587 * px[:, 1] + 0.114 * px[:, 2]
    vivid = px[(((mx - mn) > 0.45 * np.maximum(mx, 1)) & (mx > 120)) | (lum > 170)]
    pal = np.unique(cut(px, n), axis=0)                   # a cut over the whole figure merges small vivid areas (a
    if len(vivid) >= ACCENTS:                             # crystal, a glow, gold trim) into their surroundings
        pal = np.unique(np.concatenate([pal, cut(vivid, ACCENTS)]), axis=0)
        return pal, f"{n} cut from the sheet and {ACCENTS} from its vivid pixels"
    return pal, f"{n} cut from the sheet (under {ACCENTS} vivid pixels: none cut from them)"


def _snap(rgb, pal):
    """Each pixel's nearest palette index (no dithering), exact: each distinct colour is matched once. (PIL's own
    palette mapping drops bits, and a grain tone 4 apart from its base collapsed into it.)"""
    rgb = rgb.astype(np.int64)
    packed = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    colours, inverse = np.unique(packed.ravel(), return_inverse=True)
    c = np.stack([colours >> 16, (colours >> 8) & 255, colours & 255], -1)
    nearest = np.empty(len(c), np.int64)
    for i in range(0, len(c), 4096):
        d = ((c[i:i + 4096, None, :] - pal[None, :, :].astype(np.int64)) ** 2).sum(-1)
        nearest[i:i + 4096] = d.argmin(1)
    return nearest[inverse].reshape(packed.shape)


def down(rgb, air, s, oy, ox, pal, size, cover):
    """One cell brought down to size (h, w) by vote: game pixel (Y, X) reads the cell's pixels whose
    ((y - oy) / s, (x - ox) / s) fall in it; drawn when cover of them is figure, in their commonest palette colour.
    The cell is read with ceil(s) px of air round it: a cell cut tight round its pose counted a game pixel on its
    edge by the few sheet pixels inside the cut, and a 1-px sliver drew a whole game pixel."""
    h, w = size
    p = math.ceil(s)
    rgb = np.pad(rgb, ((p, p), (p, p), (0, 0)))
    air = np.pad(air, p, constant_values=True)
    oy, ox = oy + p, ox + p                               # the same game grid on the padded cell
    H, W = air.shape
    yy, xx = np.mgrid[0:H, 0:W]
    Y, X = np.floor((yy + 0.5 - oy) / s).astype(int), np.floor((xx + 0.5 - ox) / s).astype(int)
    inside = (Y >= 0) & (Y < h) & (X >= 0) & (X < w)
    flat = (Y * w + X)[inside]
    total = np.bincount(flat, minlength=h * w)
    fig = inside & ~air
    idx = _snap(rgb, pal)
    votes = np.bincount((Y * w + X)[fig] * len(pal) + idx[fig], minlength=h * w * len(pal)).reshape(h * w, len(pal))
    shown = votes.sum(1) >= cover * np.maximum(total, 1)
    shown &= total > 0
    out = np.zeros((h * w, 4), np.uint8)
    out[shown, :3] = pal[votes[shown].argmax(1)]
    out[shown, 3] = 255
    return out.reshape(h, w, 4)


def prepare(sheet, ref, grid=None, colours=32, cover=0.42):
    """(frames as an (n, h, w, 4) array, log): see the module's help."""
    air, background = _air(sheet)
    boxes = [b for b in cells(air, grid) if (~air[b[0]:b[2] + 1, b[1]:b[3] + 1]).any()]
    if len(boxes) < 2:
        raise ValueError("found fewer than 2 poses on the sheet: give --grid CxR")
    rm = ref[..., 3] >= 128
    if not rm.any() or rm.all():
        raise ValueError("the drawing needs a transparent background and a figure")
    ry0, ry1, _, _ = _box(rm)
    rh, rmid = ry1 - ry0 + 1, _lower_middle(rm)
    parts = []
    key = _key(sheet)
    for top, left, bottom, right in boxes:
        cell = air[top:bottom + 1, left:right + 1]
        rgb_cell = sheet[top:bottom + 1, left:right + 1, :3]
        shade = _ground_shadow(rgb_cell, cell, key)
        if (cell | shade).all():                          # all of it read as shadow (a dark smear alone in a cell):
            shade[:] = False                              # it is the figure
        a = _open_air(cell | shade, rgb_cell, key)
        plain = _open_air(cell | shade)                   # air without the pockets of ground colour
        if a.all():
            a = cell.copy()
        y0, y1, x0, x1 = _box(~a)
        parts.append((sheet[top:bottom + 1, left:right + 1, :3], a, (y1 - y0 + 1) / rh, x1 - x0 + 1, plain,
                      float((~a).sum()) ** 0.5))
    scales = [p[2] for p in parts]
    s_all = float(np.median(scales))
    w_all = float(np.median([p[3] for p in parts]))
    r_all = float(np.median([p[5] for p in parts]))
    if s_all < 1:                                         # every game pixel must get a sheet pixel or more
        raise ValueError(f"the poses on the sheet are smaller than the drawing ({s_all:.2f} sheet px a game px): "
                         f"give a sheet drawn bigger than game size")
    frames, notes, laid = [], [], []
    h, w_ref = ref.shape[:2]
    m = max(h, w_ref)                                     # room round the drawing's box, cut back below
    for (top, left, bottom, right), (rgb, a, s, w, plain, r) in zip(boxes, parts):
        wide, big = w / w_all - 1, r / r_all - 1          # drawn at another size: its area and width grow alike
        own = abs(big) >= OWN_AREA and abs(wide) >= OWN_WIDE and big * wide > 0
        by_area = s_all * (1 + big)                       # its height, unless a crouch or a stretch moved it
        use = max(1.0, (s if abs(s / by_area - 1) <= OWN_AGREE else by_area) if own else s_all)
        _, y1, _, _ = _box(~a)
        oy = (y1 + 1) - (ry1 + 1 + m) * use
        ox = (_lower_middle(~a) + 0.5) - (rmid + 0.5 + m) * use   # pixel centres on both sides
        if key is not None and not _green(key):          # a green key is never drawn: its pockets are gaps
            a = _drawn_pockets(a, plain, rm, oy, ox, use, m)
        laid.append((rgb, a, use, _on_grid(oy, rgb, a, use, 0), _on_grid(ox, rgb, a, use, 1)))
        notes.append({"box": [top, left, bottom, right], "scale": round(use, 3), "own_scale": own})
    # the palette after the pockets are given back: a pocket drawn in the ground's tone keeps that tone
    pal, which = _palette(ref, np.concatenate([rgb[~a] for rgb, a, _, _, _ in laid]), colours)
    for rgb, a, use, oy, ox in laid:                      # room below too: the grid laid on the sheet's own may
        frames.append(down(rgb, a, use, oy, ox, pal, (h + 2 * m, w_ref + 2 * m), cover))   # move the feet a row down
    big = np.stack(frames)
    steady = [0] + [_steady(f, big[0]) for f in big[1:]]   # each pose sideways onto the first
    for k, d in enumerate(steady):
        if d:
            big[k] = _slid(big[k], d)
    shown = (big[..., 3] > 0).any(0)
    ys, xs = np.nonzero(shown)
    pad = {"top": int(max(0, m - ys.min())) if len(ys) else 0, "left": int(max(0, m - xs.min())) if len(xs) else 0,
           "right": int(max(0, xs.max() - (m + w_ref - 1))) if len(xs) else 0,
           "bottom": int(max(0, ys.max() - (m + h - 1))) if len(ys) else 0}
    out = big[:, m - pad["top"]:m + h + pad["bottom"], m - pad["left"]:m + w_ref + pad["right"]]
    log = {"background": background, "cells": notes, "scale": round(s_all, 3),
           "palette": f"{len(pal)} colours, {which}"}
    if any(pad.values()):                                 # a pose reaching past the drawing's box: room, not a cut
        log["pad"] = pad
    for c, d in zip(notes, steady):
        c["steady"] = d
    return out, log


def _drawn_pockets(a, plain, rm, oy, ox, s, m):
    """A cell's air (a) less the pockets of the ground's colour (_open_air) that fall on the approved drawing's figure
    (rm), the cell laid on it as down() lays it (offsets oy, ox, scale s, room m): POCKET_DRAWN of the pocket's pixels
    on a drawn pixel, it is the figure, drawn in the ground's tone. A generated boy's dark trousers, 2-20 off the dark
    ground (and the drawing's nearest colour 30-61 off them, its texture as noisy as the ground's) were keyed out
    and left holes in its legs on five crouching poses; the gap between its legs falls on the drawing's air. Not on a
    green key: no figure is drawn in it, and a generated wizard's gaps between staff and robe fell on its drawing's
    figure (laid by the feet, a 160 px robe swaying a few px) and were filled."""
    h, w = rm.shape
    for ys, xs in _pieces(a & ~plain):
        gy = np.floor((ys + 0.5 - oy) / s).astype(int) - m
        gx = np.floor((xs + 0.5 - ox) / s).astype(int) - m
        inside = (gy >= 0) & (gy < h) & (gx >= 0) & (gx < w)
        drawn = inside & rm[np.clip(gy, 0, h - 1), np.clip(gx, 0, w - 1)]
        if drawn.mean() >= POCKET_DRAWN:
            a[ys, xs] = False
    return a


def _on_grid(o, rgb, a, s, axis):
    """The offset o (of the game grid, along axis) moved under half a game pixel so the game pixels' edges fall on the
    sheet's own pixel edges, when it has them: the colour changes inside the figure (a, its air), at their phase
    round the scale s, agreeing at GRID_SURE or more. A generated blob drawn 21.3 sheet px a pixel (its edges
    agreeing at 0.93-0.99) was read with the game grid laid across its pixels: each game pixel straddled two, its
    outline came out doubled and in bars apart from the body, its feet broken, and the shapes shook from frame to
    frame. A painted or blurred sheet (a generated boy's agree at 0.05-0.23) has no edges to meet and is left as it
    is."""
    px = rgb.astype(int)
    inside = ~a
    if axis == 1:
        cut = (np.abs(np.diff(px, axis=1)).sum(-1) > GRID_STEP) & (inside[:, 1:] | inside[:, :-1])
        pos = np.nonzero(cut)[1] + 1.0
    else:
        cut = (np.abs(np.diff(px, axis=0)).sum(-1) > GRID_STEP) & (inside[1:] | inside[:-1])
        pos = np.nonzero(cut)[0] + 1.0
    if len(pos) < 8:
        return o
    mean = np.exp(2j * np.pi * pos / s).mean()
    if abs(mean) < GRID_SURE:
        return o
    edge = (np.angle(mean) / (2 * np.pi) * s) % s
    return o + ((edge - o + s / 2) % s) - s / 2


def _misfit(f, g):
    """How unlike two frames (RGBA arrays) are: per pixel either draws, the summed channel distance (300 at most) where
    both do and 300 where one does, averaged."""
    fa, ga = f[..., 3] > 0, g[..., 3] > 0
    both = fa & ga
    far = np.minimum(np.abs(f[..., :3].astype(int) - g[..., :3].astype(int)).sum(-1), 300)
    return (far[both].sum() + 300 * (fa ^ ga).sum()) / max(1, (fa | ga).sum())


def _steady(f, first):
    """The sideways shift (px, STEADY at most) that sets a pose (an RGBA array) onto the first pose best, when it
    makes them STEADY_GAIN alike more, else 0. A model places each pose its own way: a generated blob's poses sat 1-2 px
    either side of the first (a tenth of its width) and it slid from side to side when played; its feet alone,
    which the anchor reads, change as it squashes; a generated wizard's anchor put four poses 1-4 px off, its feet
    sliding with them. The first pose, not the drawing: fitting the poses to the drawing
    swayed a generated wizard 3 px, the drawing and the frames being drawn apart."""
    here = _misfit(f, first)
    tried = sorted(((_misfit(_slid(f, d), first), abs(d), d) for d in range(-STEADY, STEADY + 1) if d))
    cost, _, d = tried[0]
    return d if cost < here * (1 - STEADY_GAIN) else 0


def _slid(f, d):
    """A frame (an RGBA array) moved d px sideways (negative: left), air coming in; nothing wraps round."""
    out = np.zeros_like(f)
    if d > 0:
        out[:, d:] = f[:, :-d]
    elif d < 0:
        out[:, :d] = f[:, -d:]
    else:
        out[:] = f
    return out


def padded(ref, pad):
    """The drawing (an RGBA array) with the room prepare() gave the frames ({"top", "left", "right", "bottom"} px of
    air)."""
    return np.pad(ref, ((pad.get("top", 0), pad.get("bottom", 0)), (pad.get("left", 0), pad.get("right", 0)), (0, 0)))


def main(argv):
    if not argv or "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0 if argv else 2
    valued = {"--ref", "--grid", "--colours", "--cover", "--out", "--name"}
    try:
        src, got, i = None, {}, 0
        while i < len(argv):
            if argv[i] in valued:
                if i + 1 >= len(argv):
                    raise ValueError(f"{argv[i]} needs a value")
                got[argv[i]] = argv[i + 1]
                i += 2
            elif argv[i].startswith("--") or src is not None:
                raise ValueError(f"unknown argument {argv[i]!r}")
            else:
                src = argv[i]
                i += 1
        if src is None or not os.path.isfile(src):
            raise ValueError(f"no such sheet: {src}")
        if "--ref" not in got or not os.path.isfile(got["--ref"]):
            raise ValueError("--ref needs the approved drawing at game size")
        grid = None
        if "--grid" in got:
            c, _, r = got["--grid"].lower().partition("x")
            if not (c.isdigit() and r.isdigit() and int(c) > 0 and int(r) > 0):
                raise ValueError(f"--grid takes CxR, such as 4x4, not {got['--grid']!r}")
            grid = (int(c), int(r))
        colours = int(got.get("--colours", 32))
        cover = float(got.get("--cover", 0.42))
        if not 2 <= colours <= 256 or not 0 < cover <= 1:
            raise ValueError("--colours is 2 to 256 and --cover over 0 and at most 1")
        name = got.get("--name", os.path.splitext(os.path.basename(src))[0])
        if not name or name in (".", "..") or any(c in '/\\:<>"|?*' or ord(c) < 32 for c in name):
            raise ValueError(f"--name must be a file name, not {name!r}")
        folder = got.get("--out", ".")
        os.makedirs(folder, exist_ok=True)
        targets = [os.path.join(folder, f"{name}_{tail}") for tail in ("strip.png", "prepare.json", "ref.png")]
        for t in targets:
            if any(os.path.exists(t) and os.path.samefile(t, s) for s in (src, got["--ref"])):
                raise ValueError(f"would write over an input: {t}")
        with Image.open(src) as im:
            sheet = np.array(im.convert("RGBA"))
        with Image.open(got["--ref"]) as im:
            ref = np.array(im.convert("RGBA"))
        frames, log = prepare(sheet, ref, grid, colours, cover)
    except (ValueError, OSError, Image.DecompressionBombError) as e:
        print(f"error: {e}  (--help lists the options)", file=sys.stderr)
        return 2
    n, h, w = frames.shape[:3]
    Image.fromarray(np.concatenate(list(frames), 1), "RGBA").save(targets[0])
    with open(targets[1], "w", encoding="utf-8", newline="\n") as fh:
        json.dump(log, fh, indent=1)
        fh.write("\n")
    print(f"{name}: {n} frames of {w}x{h} from the sheet ({log['background']}; scale {log['scale']} sheet px a game "
          f"px; palette {log['palette']})")
    for k, c in enumerate(log["cells"]):
        if c["own_scale"]:
            off = c["scale"] / log["scale"] - 1
            print(f"  frame {k}: drawn {off:+.0%} off the others' size, kept at its own scale")
    if "pad" in log:
        Image.fromarray(padded(ref, log["pad"]), "RGBA").save(targets[2])
        room = ", ".join(f"{v} px {k}" for k, v in log["pad"].items() if v)
        print(f"  a pose reaches past the drawing's box: the frames have {room} of room, and the drawing with the "
              f"same room is {targets[2]} (check with it as --ref)")
    print("strip:", targets[0], " log:", targets[1])
    print(f"next: python -I {os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pixel_anim_check.py')} "
          f"--loop idle={targets[0]} --frame {w} --style redrawn --fps N --out {folder} --name {name}")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            import prepare_sheet_selftest
        except ImportError:
            print("error: --selftest needs prepare_sheet_selftest.py beside this file", file=sys.stderr)
            sys.exit(2)
        sys.exit(0 if prepare_sheet_selftest.run() else 1)
    sys.exit(main(sys.argv[1:]))
