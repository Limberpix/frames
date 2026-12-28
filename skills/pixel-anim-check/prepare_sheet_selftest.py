"""prepare_sheet.py's own test: a 10-frame idle drawn at game size is blown up 6 times onto a 5x2 sheet on a green
key, each pose at its own place in its cell, the way an image model lays one out. Brought back, the frames match the
game-size originals; a pose drawn bigger keeps its own scale and still comes back; a soft (resampled) sheet with a
green fringe comes back nearly whole; a spark alone in a gap makes no cell of its own.

    python prepare_sheet_selftest.py        (or: python prepare_sheet.py --selftest)
"""
import contextlib
import io
import json
import os
import random
import sys
import tempfile
from unittest.mock import patch

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pixel_anim_check as pac  # noqa: E402
import pixel_anim_selftest as st  # noqa: E402
import prepare_sheet as ps  # noqa: E402

N, Z, KEY = 10, 6, (2, 201, 90)
CELL_W, CELL_H = 300, 360


def _rgba(frame):
    a = np.zeros((len(frame), len(frame[0]), 4), np.uint8)
    for y, r in enumerate(frame):
        for x, v in enumerate(r):
            if v is not None:
                a[y, x] = pac.hexrgb(v) + (255,)
    return a


def _sheet(frames, big=(), soft=False, spark=False, ground=KEY):
    """frames laid out 5 by 2 at Z times, each at a random place in its cell; poses in big drawn 15 % larger."""
    rnd = random.Random(7)
    sheet = Image.new("RGB", (5 * CELL_W, 2 * CELL_H), ground)
    for k, f in enumerate(frames):
        im = Image.fromarray(_rgba(f), "RGBA")
        z = Z * (1.15 if k in big else 1)
        im = im.resize((round(im.width * z), round(im.height * z)), Image.BILINEAR if soft else Image.NEAREST)
        x = (k % 5) * CELL_W + rnd.randrange(10, CELL_W - im.width - 10)
        y = (k // 5) * CELL_H + rnd.randrange(10, CELL_H - im.height - 10)
        sheet.paste(im, (x, y), im)
    if spark:                                             # a spark in the gap between the first two cells
        sheet.paste((255, 244, 160), (CELL_W - 4, 150, CELL_W + 2, 156))
    return np.array(sheet.convert("RGBA"))


def _uneven(frames):
    """frames laid out 5 by 2 in blocks of Z px on average, each row and column of a pose 5 to 7 px, as a model draws
    them: a line is up to 1 px off the even grid."""
    rnd = np.random.default_rng(5)

    def lines(n):
        off = [0]
        for _ in range(n - 1):
            off.append(int(np.clip(off[-1] + rnd.integers(-1, 2), -1, 1)))
        return np.diff([k * Z + d for k, d in enumerate(off)] + [n * Z])
    sheet = np.zeros((2 * CELL_H, 5 * CELL_W, 4), np.uint8)
    sheet[...] = KEY + (255,)
    for k, f in enumerate(frames):
        a = _rgba(f)
        a = np.repeat(np.repeat(a, lines(a.shape[0]), 0), lines(a.shape[1]), 1)
        y, x = (k // 5) * CELL_H + 30, (k % 5) * CELL_W + 20
        part = sheet[y:y + a.shape[0], x:x + a.shape[1]]
        part[a[..., 3] > 0] = a[a[..., 3] > 0]
    return sheet


def _tailed(d):
    """A body on two feet, its tail low beside it d px further out and leaning the other way as it goes."""
    g = [[None] * 40 for _ in range(32)]

    def box(y0, x0, y1, x1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                g[y][x] = c
    box(4, 22 + d // 3, 26, 34 + d // 3, "#c04030")
    box(23, 12 - d, 27, 24, "#e08040")                    # the tail, in the lowest quarter
    box(26, 22, 32, 26, "#402010")
    box(26, 30, 32, 34, "#402010")
    return g


def _same(a, b):
    """The share of pixels two frame stacks agree on (air with air, or the same colour)."""
    ga, gb = a[..., 3] > 0, b[..., 3] > 0
    agree = (ga == gb) & (~ga | (a[..., :3] == b[..., :3]).all(-1))
    return float(agree.mean())


def run():
    ok = True

    def case(name, cond, got=""):
        nonlocal ok
        print(f"prepare  {name:58s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    frames = [st.face_frame(k, N) for k in range(N)]
    truth = np.stack([_rgba(f) for f in frames])
    ref = _rgba(frames[0])
    air, _ = ps._air(_sheet(frames))
    case("the grid is found: 10 cells, row by row", len(ps.cells(air)) == 10 and ps.cells(air)[1][1] > ps.cells(
        air)[0][1] and ps.cells(air)[5][0] > ps.cells(air)[0][0], ps.cells(air))
    out, log = ps.prepare(_sheet(frames), ref)
    case("a crisp sheet comes back pixel for pixel", _same(out, truth) == 1.0, _same(out, truth))
    case("its palette is the drawing's own colours", "drawing's own" in log["palette"], log["palette"])
    out, log = ps.prepare(_sheet(frames, big={3}), ref)
    own = [k for k, c in enumerate(log["cells"]) if c["own_scale"]]
    case("a pose drawn 15 % larger keeps its own scale", own == [3], own)
    case("and still comes back mostly whole (90 %)", _same(out[3:4], truth[3:4]) >= 0.90, _same(out[3:4], truth[3:4]))
    out, _ = ps.prepare(_sheet(frames, soft=True), ref)
    case("a soft sheet with a green fringe comes back nearly whole (95 %)", _same(out, truth) >= 0.95,
         _same(out, truth))
    blue = (0, 69, 253)                                   # another screen, a colour the drawing has nothing near
    out, _ = ps.prepare(_sheet(frames, soft=True, ground=blue), ref)
    whole = _same(out, truth)
    case("a soft sheet on a blue screen comes back nearly whole (95 %)", whole >= 0.95, whole)
    ringed, closed = [[list(r) for r in f] for f in frames], []
    for k, f in enumerate(ringed):                        # a ring at the side whose hole swings with it, off its place
        dx = 3 if k % 2 else 0                            # on the drawing: the screen seen through it is a gap
        for y in range(33, 40):
            for x in range(1 + dx, 8 + dx):
                rim = y in (33, 39) or x in (1 + dx, 7 + dx)
                f[y][x] = st.INK if rim else None
        closed.append([(y, x) for y in range(34, 39) for x in range(2 + dx, 7 + dx)])
    out, _ = ps.prepare(_sheet(ringed, ground=blue), _rgba(ringed[0]))
    filled = [k for k in range(N) if any(out[k][y, x, 3] for y, x in closed[k])]
    case("a screen seen through a ring that swings is a gap", not filled, filled)
    drawn = np.unique(_rgba(frames[0])[..., :3].reshape(-1, 3), axis=0)
    case("a dark ground, or one the drawing's colours come near, is no screen", not ps._screen((47, 54, 73), drawn)
         and not ps._screen((0, 69, 253), np.array([[20, 80, 220]])) and ps._screen(blue, drawn), drawn)
    air, _ = ps._air(_sheet(frames, spark=True))
    case("a spark alone in a gap makes no cell of its own", len(ps.cells(air)) == 10, len(ps.cells(air)))

    rnd = np.random.default_rng(3)                        # a sheet drawn 6 px a pixel, its pixels starting at 2
    blocks = rnd.integers(0, 4, (12, 12)) * 60
    crisp = np.zeros((80, 80, 3), np.uint8)
    crisp[2:74, 2:74] = np.repeat(np.repeat(blocks, 6, 0), 6, 1)[..., None]
    figure = np.zeros((80, 80), bool)
    laid = ps._on_grid(0.7, crisp, figure, 6.0, 1)
    noisy = ps._on_grid(0.7, rnd.integers(0, 255, (80, 80, 3)), figure, 6.0, 1)
    case("the game grid is laid on a crisp sheet's own pixel edges", abs(laid - 2.0) < 0.05 and noisy == 0.7,
         (laid, noisy))

    sheathed = [[list(r) for r in f] for f in frames]     # a scabbard in the lowest quarter of two poses moves the
    for k in (3, 6):                                      # anchor (the middle of that quarter) under the body
        bottom = max(y for y, r in enumerate(sheathed[k]) if any(v is not None for v in r))
        for low in range(bottom - 5, bottom - 1):
            x0 = min(x for x, v in enumerate(sheathed[k][low]) if v is not None)
            for x in range(0, x0):
                sheathed[k][low][x] = st.STUD
    out, log = ps.prepare(_sheet(sheathed), ref)
    body = slice(0, 30)                                   # the rows above the scabbard
    case("a pose its anchor put off is set back onto the first", _same(out[:, body], truth[:, body]) == 1.0
         and [c["steady"] for c in log["cells"]][3] != 0, ([c["steady"] for c in log["cells"]],
                                                            _same(out[:, body], truth[:, body])))

    stood = np.zeros((30, 60, 4), np.uint8)              # two shoes, and the same two 6 px off under straight knees
    stood[27:30, 20:28] = stood[27:30, 40:48] = 255
    far, step = np.roll(stood, -6, 1), stood.copy()
    step[27:30, 40:48] = 0
    step[27:30, 32:40] = 255
    case("the same soles are found 6 px off, and a step is no slide",
         ps._planted(far, stood) == 6 and ps._planted(step, stood) is None,
         (ps._planted(far, stood), ps._planted(step, stood)))

    top = min(y for y, r in enumerate(frames[0]) if any(v is not None for v in r))
    tall = [[list(r) for r in f] for f in frames]
    head = min(y for y, r in enumerate(tall[4]) if any(v is not None for v in r))
    x = next(x for x, v in enumerate(tall[4][head]) if v is not None)
    for y in (head - 3, head - 2, head - 1):              # an antenna over the head, past the tight drawing's box
        tall[4][y][x] = st.STUD
    out, log = ps.prepare(_sheet(tall), _rgba([r for r in frames[0][top:]]))
    room = log.get("pad", {}).get("top", 0)
    drawn = [int(n) for n in (out[4][:room, :, 3] > 0).sum(1)]   # the antenna's rows over the drawing's box
    case("a pose reaching over the drawing's box gets room, not a cut", room >= 1 and drawn == [1] * room,
         (log.get("pad"), drawn))

    dark, trousers = (48, 54, 73), "#363b4f"              # a dark ground, and a patch 17 off it (summed channels)
    patched = [[list(r) for r in f] for f in frames]
    for f in patched:                                     # closed in by the robe: a dark patch, and a true hole
        rows = [y for y, r in enumerate(f) if st.ROBE in r or st.ROBE_GRAIN in r]
        y0 = rows[len(rows) // 2]
        xs = [x for x, v in enumerate(f[y0]) if v in (st.ROBE, st.ROBE_GRAIN)]
        x0 = xs[len(xs) // 2]
        for y in range(y0 - 2, y0 + 2):
            for x in range(x0 - 5, x0 - 1):
                f[y][x] = trousers
            for x in range(x0 + 2, x0 + 5):
                f[y][x] = None
    out, log = ps.prepare(_sheet(patched, ground=dark), _rgba(patched[0]))
    want = np.stack([_rgba(f) for f in patched])
    case("on a dark ground, a closed-in patch in its tone stays, a hole stays air", _same(out, want) == 1.0,
         _same(out, want))

    with tempfile.TemporaryDirectory() as d:
        sheet, drawing = os.path.join(d, "sheet.png"), os.path.join(d, "face.png")
        Image.fromarray(_sheet(frames)[..., :3], "RGB").save(sheet)
        Image.fromarray(ref, "RGBA").save(drawing)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = ps.main([sheet, "--ref", drawing, "--grid", "5x2", "--out", d, "--name", "face"])
            no_ref = ps.main([sheet, "--out", d])
        strip = pac.load(os.path.join(d, "face_strip.png"), frame=ref.shape[1])
        with open(os.path.join(d, "face_prepare.json"), encoding="utf-8") as fh:
            logged = json.load(fh)
        case("--grid 5x2 on the command line writes the strip and the log", code == 0 and strip == frames
             and len(logged["cells"]) == 10, code)
        case("no --ref is a usage error", no_ref == 2, no_ref)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            bad_name = ps.main([sheet, "--ref", drawing, "--grid", "5x2", "--out", d, "--name", "a/b"])
        case("a path as --name is a usage error", bad_name == 2, bad_name)

    h, w, s = 10, 8, 6                                    # a clean sheet whose lowest row is drawn 3 px of 6:
    rng = np.random.default_rng(1)                        # laid on its own grid, the feet fall a row lower
    flat = np.zeros((h, w, 4), np.uint8)
    flat[..., :3] = rng.integers(0, 200, (h, w, 3))
    flat[..., 2] = (np.arange(h)[:, None] * 50 + np.arange(w)[None] * 90) % 200
    flat[..., 3] = 255
    flat[:, 0, 3] = flat[:, -1, 3] = flat[0, :, 3] = 0
    heights = [s] * h
    heights[1] += s - 3
    heights[-1] = 3
    big = np.repeat(flat[np.concatenate([np.full(k, r) for r, k in enumerate(heights)])], s, 1)
    cell = np.zeros((big.shape[0] + 40, big.shape[1] + 40, 4), np.uint8)
    cell[...] = (255, 0, 255, 255)
    cell[10:10 + big.shape[0], 20:20 + big.shape[1]][big[..., 3] > 0] = big[big[..., 3] > 0]
    pair = np.concatenate([cell, cell], 1)
    with patch.object(ps, "PITCH_SURE", 2):               # read on an even grid, as a sheet of less clear pixels is
        out, log = ps.prepare(pair, flat, grid=(2, 1))
    case("a lowest row laid a row lower gets room, not a cut", log.get("pad", {}).get("bottom") == 1 and (
        out[0, -1, 1:-1, :3] == flat[-1, 1:-1, :3]).all(), log.get("pad"))

    smear = np.zeros((40, 80, 4), np.uint8)               # a cell holding one dark row of the ground's shadow tone
    smear[...] = (47, 54, 73, 255)
    smear[20, 5:12, :3] = (33, 38, 51)
    smear[10:30, 50:60, :3] = (200, 120, 60)
    try:
        ps.prepare(smear, flat, grid=(2, 1))
        crashed = None
    except ValueError as e:
        crashed = str(e)
    case("a cell whose figure reads as shadow alone does not crash", crashed is None
         or "zero-size" not in crashed, crashed)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        quiet = not ps._ground_shadow(smear[..., :3], np.zeros((40, 80), bool), np.array([0.0, 0.0, 0.0])).any()
    case("a black ground has no shadow, and no warning", quiet)

    tiny = np.zeros((20, 40, 4), np.uint8)                # poses drawn smaller than the drawing
    tiny[...] = (255, 0, 255, 255)
    tiny[5:9, 4:8, :3] = tiny[5:9, 24:28, :3] = (200, 120, 60)
    try:
        ps.prepare(tiny, flat, grid=(2, 1))
        said = ""
    except ValueError as e:
        said = str(e)
    case("poses smaller than the drawing are refused, not drawn with holes", "smaller than the drawing" in said, said)

    sliver = np.ones((40, 40), bool)                      # a pose cut tight, a 1-px sliver at its top: the game
    sliver[10:30, 10:30] = False                          # pixel it falls in is a tenth figure, under --cover
    sliver[9, 10:30] = False
    rgb = np.zeros((40, 40, 3), np.uint8)
    rgb[~sliver] = (200, 120, 60)
    t, l, b, r = 9, 10, 29, 29
    pal = np.array([[200, 120, 60]], np.uint8)
    got = ps.down(rgb[t:b + 1, l:r + 1], sliver[t:b + 1, l:r + 1], 10, -9, 0, pal, (3, 2), 0.42)
    case("a 1-px sliver at a tight cut's edge draws no game pixel", (got[..., 3] > 0).any(1).tolist()
         == [False, True, True], (got[..., 3] > 0).any(1).tolist())

    maze = np.ones((23, 31), bool)                        # air joined to the edge by a path that winds, and a piece
    for y in range(1, 22, 2):                             # of it closed in
        maze[y] = False
        maze[y, 0 if y % 4 == 1 else -1] = True
    maze[:, [0, -1]] &= np.arange(23)[:, None] != 11
    maze[9:16, 12:19] = False
    maze[11:14, 14:17] = True
    want, todo = np.zeros(maze.shape, bool), [(y, x) for y, x in zip(*np.nonzero(maze))
                                              if y in (0, 22) or x in (0, 30)]
    while todo:                                           # pixel by pixel
        y, x = todo.pop()
        if 0 <= y < 23 and 0 <= x < 31 and maze[y, x] and not want[y, x]:
            want[y, x] = True
            todo += [(y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)]
    shut = ps._pieces(maze & ~want)
    case("the air is what a walk from the edge reaches, by any winding", (ps._outside(maze) == want).all()
         and not want[12, 15] and any(set(zip(ys.tolist(), xs.tolist())) == {(y, x) for y in range(11, 14)
                                                                         for x in range(14, 17)} for ys, xs in shut))

    wobbly, marks = _uneven(frames), {v: pac.hexrgb(v) for v in (st.EYE, st.MOUTH)}
    got, log = ps.prepare(wobbly, ref)
    lost = [(k, v) for k in range(N) for v, c in marks.items()
            if (got[k][..., :3] == c).all(-1).sum() != (truth[k][..., :3] == c).all(-1).sum()]
    case("eyes a pixel wide stay on a sinking figure drawn in uneven blocks", not lost and abs(
        log.get("own_pixels", 0) - Z) < 0.06, (lost, log["scale"], log.get("own_pixels")))

    tailed = [_tailed(d) for d in (0, 3, 6, 9, 9, 6, 3, 0, 3, 6)]
    got, log = ps.prepare(_sheet(tailed), _rgba(tailed[0]))
    soles = [np.nonzero(f[-2:, :, 3].any(0))[0].tolist() for f in got]
    case("feet drawn alike stand still, whatever sways beside them", all(x == soles[0] for x in soles),
         [x[0] - soles[0][0] for x in soles])

    def look(im, grid=None):
        return " ".join(ps.prepare(im, ref, grid)[1].get("look", []))
    plain = _sheet(frames)
    H, W = plain.shape[:2]
    clean = [look(plain), look(plain, (5, 2))]
    through, few = look(plain, (3, 2)), look(plain, (1, 2))
    touch = plain.copy()                                  # a bar from the first pose into the second
    touch[H // 4 - 4:H // 4 + 4, W // 10:3 * W // 10] = (90, 40, 40, 255)
    case("a grid through a figure, fewer cells than poses and two poses read as one are named", clean == ["", ""]
         and "cuts through the figure" in through and "gives 2 frames" in few and "10 poses" in few
         and "frame 0 is" in look(touch) and "two poses" in look(touch), (clean, through, few, look(touch)))

    with tempfile.TemporaryDirectory() as d:
        sheet, drawing = os.path.join(d, "sheet.png"), os.path.join(d, "face.png")
        Image.fromarray(plain[..., :3], "RGB").save(sheet)
        Image.fromarray(ref, "RGBA").save(drawing)
        earlier = os.path.join(d, "face_strip.png")
        with open(earlier, "wb") as fh:
            fh.write(b"earlier")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                patch.object(ps.os, "replace", side_effect=PermissionError("open in a viewer")):
            code = ps.main([sheet, "--ref", drawing, "--out", d, "--name", "face"])
        with open(earlier, "rb") as fh:
            kept = fh.read() == b"earlier"
        case("an output open elsewhere is an error (exit 2), the earlier one left", code == 2 and kept
             and "open in a viewer" in err.getvalue(), (code, kept, err.getvalue()))
        spaced = os.path.join(d, "my sheets")
        with contextlib.redirect_stdout(out):
            ps.main([sheet, "--ref", drawing, "--out", spaced, "--name", "face"])
        case("the next command quotes a path with a space", f'--out "{spaced}"' in out.getvalue(), out.getvalue())
    print("selftest:", "all hold" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
