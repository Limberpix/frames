"""sheet_prompt.py's own test: a game-size drawing gives a 4x2 sheet template with the drawing in cell 1 enlarged by
the largest whole number that leaves room, pixel for pixel (nearest, no blend), on a key colour the drawing does not
have; the second image is the same enlargement; the prompt carries the user's words and that number. A drawing too
big for a cell, and missing words, are usage errors.

    python sheet_prompt_selftest.py        (or: python sheet_prompt.py --selftest)
"""
import contextlib
import io
import os
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sheet_prompt as sp  # noqa: E402


def run():
    ok = True

    def case(name, cond, got=""):
        nonlocal ok
        print(f"prompt   {name:58s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    rng = np.random.default_rng(3)
    drawing = np.zeros((70, 50, 4), np.uint8)                  # a 40x60 figure of greens and greys, 5 px of air round
    drawing[5:65, 5:45, :3] = rng.choice([(40, 160, 60), (90, 90, 90), (20, 20, 20), (200, 220, 200)], (60, 40))
    drawing[5:65, 5:45, 3] = 255
    words = ["--who", "a green knight", "--motion", "an 8-frame idle: breathing", "--keep", "both eyes, the mouth"]
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "knight.png")
        Image.fromarray(drawing, "RGBA").save(src)
        out = os.path.join(d, "ask")
        with contextlib.redirect_stdout(io.StringIO()):
            code = sp.main([src] + words + ["--out", out])
        sheet = np.array(Image.open(os.path.join(out, "sheet_template.png")).convert("RGB"))
        big = np.array(Image.open(os.path.join(out, "drawing_big.png")).convert("RGBA"))
        with open(os.path.join(out, "prompt.txt"), encoding="utf-8") as fh:
            text = fh.read()
        case("writes the three files", code == 0, code)
        case("the sheet is 1536x1024 on a key the drawing lacks (magenta)",
             sheet.shape[:2] == (1024, 1536) and tuple(sheet[0, 0]) == (255, 0, 255), (sheet.shape, sheet[0, 0]))
        f = min(int(384 * sp.ROOM_W) // 40, int(512 * sp.ROOM_H) // 60)
        case("the figure is enlarged by the largest whole number (6)", f == 6 and big.shape[:2] == (360, 240),
             (f, big.shape))
        fig = drawing[5:65, 5:45]
        case("pixel for pixel: every block is one drawing pixel",
             (big[::f, ::f] == fig).all() and (big == np.repeat(np.repeat(fig, f, 0), f, 1)).all())
        ys, xs = np.nonzero((sheet != (255, 0, 255)).any(2))
        case("cell 1 holds it, near the cell's foot, the other cells empty",
             xs.max() < 384 and ys.max() < 512 and 512 - ys.max() - 1 == int(512 * sp.FOOT)
             and (sheet[ys.min():ys.max() + 1, xs.min():xs.max() + 1] == big[..., :3]).all(), (xs.max(), ys.max()))
        case("the prompt carries the words and the block size",
             all(w in text for w in ("a green knight", "an 8-frame idle: breathing", "both eyes, the mouth",
                                     "6x6", "cells 2 to 8", "magenta")), text[:200])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            missing = sp.main([src, "--who", "a green knight", "--out", out])
            tiny = sp.main([src] + words + ["--size", "200x100", "--out", out])
        case("missing words and a drawing too big for a cell are usage errors", missing == 2 and tiny == 2,
             (missing, tiny))
    print("selftest:", "all hold" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
