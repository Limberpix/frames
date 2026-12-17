"""Draw the howl preview at game resolution. The scenery stays out of the transparent sprite strips."""
import math
from pathlib import Path
from random import Random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from make_showcase import write_gif

W, H, GROUND = 192, 108, 84
MOON = 147, 30


def pine(pen, x, base, h, colour, rng):
    top = base - h
    pen.line((x, top, x, base), colour)
    for y in range(2, h - 1, 2):
        r = 1 + y // 6
        for side in (-1, 1):
            w = rng.randint(max(1, r - 2), r)
            pen.line((x, top + y - w, x + side * w, top + y), colour, max(1, w // 2))
            if w > 2:
                pen.line((x, top + y - 1, x + side * (w - 1), top + y + 1), colour)


def landscape():
    rng = Random(45)
    sky = Image.new("RGB", (W, H))
    pen = ImageDraw.Draw(sky)
    for y, colour in enumerate(("#10132e", "#151b3b", "#1a254c", "#20315b", "#25416b",
                               "#2c547d", "#3a708f", "#5e92a2", "#8fb4b5")):
        horizon = y * 8
        pen.rectangle((0, horizon, W, H), colour)
        for x in range(y % 2, W, 2):
            pen.point((x, horizon - 1), colour)
    for _ in range(65):
        x, y = rng.randrange(W), rng.randrange(54)
        pen.point((x, y), rng.choice(("#566996", "#90aade", "#45658e")))
    x, y = MOON
    for r, c in [(27, "#2e4a73"), (24, "#3a6084"), (21, "#5b8faa"), (18, "#fff1c6")]:
        pen.ellipse((x - r, y - r, x + r, y + r), c)
    pen.ellipse((x - 17, y - 18, x + 18, y + 16), "#fff8da")
    for u, v, r in [(-10, 6, 4), (-12, 1, 2), (-5, 8, 3), (4, -10, 2), (9, -8, 1), (6, 9, 2)]:
        pen.ellipse((x + u - r, y + v - r, x + u + r, y + v + r), "#ffefc4")
    # Narrow cloud banks catching the moon along the top edge.
    for x, y, w in [(8, 27, 48), (103, 36, 24), (114, 43, 30), (157, 23, 46), (156, 48, 28)]:
        pen.line((x - 4, y, x + w, y), "#5d84a3")
        pen.line((x + 4, y + 2, x + w + 9, y + 2), "#43678c")
        for k in range(1, 5):
            l = x + k * 3
            pen.line((l, y - k, l + rng.randrange(4, w - 5), y - k), "#5983a3" if k < 3 else "#729db1")
    # Two distant ridges, with the faces towards the moon picked out in blue.
    for offset, dark, light in ((0, "#34577b", "#5380a0"), (10, "#233b5f", "#355781")):
        for x in range(-12 + offset, W + 20, 22):
            y = rng.randrange(46, 65) + offset
            side = 1 if x < MOON[0] else -1
            pen.polygon([(x - 29, y + 24), (x, y), (x + 32, y + 24)], dark)
            pen.polygon([(x, y), (x + side * 9, y + 7), (x + side * 16, y + 13),
                         (x + side * 5, y + 9), (x + side * 5, y + 12)], light)
    for x in range(0, W, 2):
        pine(pen, x, 80, 5 + abs(144 - x) // 6 + rng.randrange(8), "#1d3451", rng)
    pen.rectangle((0, 78, W, H), "#355d7a")
    for j in range(90):
        x, y = rng.randrange(W), rng.randrange(79, H)
        pen.line((x, y, x + rng.randrange(2, 10), y), rng.choice(("#264867", "#477891")))
    # Pines frame the ledge. Keep the skyline clear behind the head.
    for x in range(0, W, 4):
        h = max(3, (abs(x - 139) - 27) // 2)
        pine(pen, x, H, h + rng.randrange(4, 12), "#132440", rng)
    for x, h in [(0, 99), (13, 84), (22, 64), (186, 43), (192, 65), (177, 27)]:
        pine(pen, x, H, h, "#0e192e", rng)
    return sky


def ledge():
    rng = Random(4)
    im = Image.new("RGBA", (W, H))
    pen = ImageDraw.Draw(im)
    pen.polygon([(0, GROUND), (111, GROUND), (117, 87), (113, 94),
                 (105, 95), (100, 103), (92, 107), (0, H)], "#0c1024")
    for x in range(1, 113, 5):
        y = rng.randrange(89, 97)
        pen.polygon([(x - 3, GROUND), (x + 5, GROUND + 3), (x, y + rng.randrange(4)),
                     (x - 2, y)], rng.choice(("#19223a", "#24304a", "#151d35")))
    pen.rectangle((0, GROUND, 111, GROUND + 1), "#527a80")
    pen.line((0, GROUND, 111, GROUND), "#96b49f")
    for x in range(0, 112, 2):
        y = GROUND + rng.randrange(1, 5)
        pen.line((x, y, x + 2, y - 1), "#37516a")
        if x < 42 or x > 95:
            pen.line((x, GROUND, x + rng.randrange(-3, 3), GROUND - rng.randrange(1, 6)), "#639594")
    for _ in range(38):
        x = rng.randrange(65)
        y = rng.randrange(89, 104)
        pen.line((x, y, x + 3, y - 6), "#131b32")
        if x % 3 == 0:
            pen.point((x + 3, y - 6), "#db935b")
    pen.line((46, GROUND, 91, GROUND), "#18293c")
    return im


def firefly(pen, t):
    # Come up from the reeds, pause by the nose and dart away above the trees.
    keys = [(0, 177, 84), (24, 127, 52), (40, 112, 56), (52, 110, 53),
            (68, 135, 19), (92, 166, 7)]
    for (a, x0, y0), (b, x1, y1) in zip(keys, keys[1:]):
        if a <= t < b:
            u = (t - a) / (b - a)
            u = u * u * (3 - 2 * u)
            x = round(x0 + (x1 - x0) * u + 1.5 * math.sin(t * 0.38))
            y = round(y0 + (y1 - y0) * u + 2 * math.cos(t * 0.47))
            if 5 < t < 85:
                backlit = (x - MOON[0]) ** 2 + (y - MOON[1]) ** 2 < 20 ** 2
                warm = "#ac602e" if backlit else "#ffc877"
                wing = "#403448" if backlit else "#bdebe5"
                if not backlit and math.sin(t * 0.65) > -0.45:
                    pen.ellipse((x - 2, y - 1, x + 2, y + 1), "#aa6d3a")
                pen.line((x - 1, y, x + 1, y), warm)
                pen.point((x, y + 1), warm)
                span = 1 if t % 4 < 2 else 2
                for side in (-1, 1):
                    pen.line((x + side, y - 1, x + span * side, y - (3 - span)), wing)
            pen.point((x, y), "#ffefbd")
            break


def play(anim, path, action="howl"):
    sky, rock = landscape(), ledge()
    loop = anim.loops[action]
    frames = []
    for t, (art, _) in enumerate(loop):
        im = sky.copy()
        pen = ImageDraw.Draw(im)
        phase = math.tau * t / len(loop)
        for i, (x, y) in enumerate([(44, 13), (78, 20), (108, 9), (172, 12), (100, 54)]):
            a = math.cos(phase + i * 2)
            if a > 0.5:
                pen.line((x - 1, y, x + 1, y), "#aacbdf")
                pen.line((x, y - 2, x, y + 2), "#aacbdf")
            pen.point((x, y), "#ffefbd" if a > 0 else "#7199b6")
        for i in range(16):
            y = 79 + round(i * 1.8)
            x = MOON[0] + round(8 * math.sin(phase + i * 7))
            r = round(5 + 4 * math.sin(phase * 2 + i))
            pen.line((x - r, y, x + r, y), "#86b2b8" if i % 3 else "#ebdba6")
        # A pair of glints travelling along the same arc just after the two notes.
        for start in ((28, 53) if action == "howl" else ()):
            u = (t - start) / 23
            if 0 <= u <= 1:
                x = 103 + round(31 * u)
                y = 26 - round(12 * u + 7 * math.sin(math.pi * u))
                c = "#ffe2a0" if u < 0.7 else "#7899aa"
                pen.point((x, y), c)
                if 0.25 < u < 0.55:
                    pen.line((x - 1, y, x + 1, y), c)
                    pen.line((x, y - 1, x, y + 1), c)
        im.paste(rock, (0, 0), rock)
        for i in range(11):
            a = phase + 5 * i
            x = 12 + (29 * i) % 112 + round(4 * math.sin(a))
            y = 88 - (i * 13) % 31 + round(3 * math.cos(a))
            pen.point((x, y), "#ffc877" if math.sin(a) > 0.2 else "#bf7752")
        im.paste(art, (32 - anim.origin[0], GROUND - 53 - anim.origin[1]), art)
        if action == "listen":
            firefly(pen, t)
        frames.append(np.asarray(im))
    return write_gif(path, frames, 4)
