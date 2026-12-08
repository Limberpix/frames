#!/usr/bin/env python3
"""A pose an image model drew at another size, crouching or not, brought back by prepare_sheet.py at its own scale,
run by CI. Five 48x64 fighter idles an image model drew (tests/sheets) are laid out as a sheet 6 times their size on
a green key, each pose cut to its figure at its own place in a cell, one pose drawn 12 % bigger or smaller: the
pose that crouches most (its top lowest), or the first.

    python -I tests/own_scale.py

Each case must name that pose alone as drawn at its own scale, and bring its figure back within 2 rows and 1
column of its height and width in the strip. Before 0.1.31 the own scale was read from the height alone, and a
pose only shorter or taller kept the sheet's: the crouching pose drawn 12 % bigger was not named on two strips and
came back 7 % too tall (63 rows for 56, 64 for 57). Exit 0 when all hold, 1 when one does not.
"""
import os
import random
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "pixel-anim-check"))
import pixel_anim_check as pac  # noqa: E402
import prepare_sheet as ps  # noqa: E402

KEY, Z, CELL_W, CELL_H = (2, 201, 90), 6, 330, 430
STRIPS = ["fighter_idle_02", "fighter_plain_01", "fighter_sash_idle_01", "fighter_sash_idle_02",
          "fighter_tail_idle_01"]


def rgba(frame):
    a = np.zeros((len(frame), len(frame[0]), 4), np.uint8)
    for y, r in enumerate(frame):
        for x, v in enumerate(r):
            if v is not None:
                a[y, x] = pac.hexrgb(v) + (255,)
    return a


def figure(a):
    ys, xs = np.nonzero(a[..., 3] > 0)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def sheet(frames, big):
    rnd = random.Random(7)
    cols = 4
    out = Image.new("RGB", (cols * CELL_W, ((len(frames) + cols - 1) // cols) * CELL_H), KEY)
    for k, f in enumerate(frames):
        im = Image.fromarray(figure(rgba(f)), "RGBA")
        z = Z * big.get(k, 1)
        im = im.resize((round(im.width * z), round(im.height * z)), Image.NEAREST)
        x = (k % cols) * CELL_W + rnd.randrange(5, CELL_W - im.width - 5)
        y = (k // cols) * CELL_H + rnd.randrange(5, CELL_H - im.height - 5)
        out.paste(im, (x, y), im)
    return np.array(out.convert("RGBA"))


def run():
    errors = []
    for name in STRIPS:
        frames = pac.load(os.path.join(HERE, "sheets", name + ".png"), frame=48)
        tops = [min(y for y, r in enumerate(f) if any(v is not None for v in r)) for f in frames]
        crouch = max(range(len(frames)), key=lambda k: tops[k])
        for k, z in ((crouch, 1.12), (crouch, 0.88), (0, 1.12)):
            out, log = ps.prepare(sheet(frames, {k: z}), rgba(frames[0]))
            own = [i for i, c in enumerate(log["cells"]) if c["own_scale"]]
            got, want = figure(out[k]).shape[:2], figure(rgba(frames[k])).shape[:2]
            ok = own == [k] and abs(got[0] - want[0]) <= 2 and abs(got[1] - want[1]) <= 1
            print(f"{name}: pose {k} drawn {z} times: own scale {own}, its figure {got[0]}x{got[1]} for "
                  f"{want[0]}x{want[1]} {'ok' if ok else 'WRONG'}", flush=True)
            if not ok:
                errors.append(f"{name}: pose {k} drawn {z} times")
    for e in errors:
        print("FAIL", e)
    print("own_scale: all hold" if not errors else f"own_scale: {len(errors)} failed")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(run())
