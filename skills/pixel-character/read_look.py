#!/usr/bin/env python3
"""Read a look off a picture: how large one art pixel is, how tall a figure stands, how dark the place is.

    python -I read_look.py shot.png [--box X0,Y0,X1,Y1] [--out DIR]   # a screenshot of a game
    python -I read_look.py figure.png                                # your own drawing, transparent around it
    python -I read_look.py --selftest

A screenshot: the size of one art pixel in screen pixels, the picture's size in art pixels, its light and its main hues;
with --box the box in art pixels, and look_box.png in --out: the box at one pixel per art pixel, enlarged 8 times.
A drawing with transparency at one pixel per art pixel: its height, its colours by area, its specks and its outer edge.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image

LEAST, MOST = 1.6, 12.0
HUES = ("red", "orange", "yellow", "green", "teal", "blue", "purple", "pink")


def oklch(rgb):
    """L 0..100, chroma and hue (degrees) of an (..., 3) array of 0..255 sRGB."""
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = c @ np.array([[0.4122214708, 0.2119034982, 0.0883024619], [0.5363325363, 0.6806995451, 0.2817188376],
                      [0.0514459929, 0.1073969566, 0.6299787005]])
    m = np.cbrt(m)
    lab = m @ np.array([[0.2104542553, 1.9779984951, 0.0259040371], [0.7936177850, -2.4285922050, 0.7827717662],
                        [-0.0040720468, 0.4505937099, -0.8086757660]])
    return lab[..., 0] * 100, np.hypot(lab[..., 1], lab[..., 2]), np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360


def pixel_size(gray):
    """(size of one art pixel, 0..1 how clearly it shows) from the rhythm of the edges, both ways of the picture.

    Edges of enlarged pixel art fall on every n-th column and row, so their strength has a peak at the period n and at
    n/2, n/3 ... The largest period whose peak is near the best one is the pixel. Fitted on 40 synthetic pictures
    (--selftest, sizes 2 to 8, whole and not) and tried on 70 store pictures (JPEG)
    of five games: read whole, 32 right, 36 doubted, 2 wrong with no doubt said; a box around one figure, 10 of 10 right."""
    steps = np.arange(LEAST, MOST, 0.01)
    total = np.zeros(len(steps))
    for axis in (0, 1):
        d = np.abs(np.diff(gray, axis=axis)).sum(axis=1 - axis)
        d = np.minimum(d, np.percentile(d, 97))
        d = d - d.mean()
        wave = np.exp(-2j * np.pi * np.arange(len(d))[None] / steps[:, None])
        total += np.abs(wave @ d) / max(1e-9, np.abs(d).sum()) / 2
    best = total.max()
    peaks = [i for i in range(1, len(steps) - 1) if total[i] >= total[i - 1] and total[i] >= total[i + 1]]
    near = [i for i in peaks if total[i] >= 0.72 * best and steps[i] < MOST - 0.2]
    i = max(near) if near else int(total.argmax())
    return round(float(steps[i]), 2), round(float(total[i]), 2)


def doubt(size, clear, jpeg):
    """Why the size should not be trusted as it is, or None. A JPEG is made of squares of 8 screen pixels: their edges
    show as a pixel of 8, 4 or 2.67."""
    if clear < 0.12:
        return "faint: do not trust it"
    if jpeg and min(abs(size - 8 / n) for n in (1, 2, 3)) < 0.05 or size > 8.05:
        return "it may be the squares of the JPEG file"
    return None


def hues(chroma, hue):
    """The main hues of the coloured pixels, [(name, share)], largest first."""
    on = chroma > 0.03
    if on.mean() < 0.02:
        return []
    ends = np.array([20, 50, 90, 125, 165, 215, 280, 325])  # where each name of HUES begins (OKLab hue)
    names = [HUES[(int(np.searchsorted(ends, h, "right")) - 1) % 8] for h in np.arange(360)]
    count = np.bincount(hue[on].astype(int) % 360, minlength=360)
    share = {n: 0.0 for n in HUES}
    for h, n in enumerate(names):
        share[n] += count[h] / count.sum()
    return sorted(((n, round(s, 2)) for n, s in share.items() if s >= 0.08), key=lambda t: -t[1])


def read_shot(im, box=None, out=None):
    rgb = np.asarray(im.convert("RGB"), float)
    gray = rgb.mean(axis=2)
    part = gray if box is None else gray[box[1]:box[3], box[0]:box[2]]
    if min(part.shape) < 24:
        raise SystemExit("the box is too small to read: at least 24 screen pixels each way")
    size, clear = pixel_size(part)
    L, C, H = oklch(rgb[::3, ::3])
    say = {"art pixel": size, "doubt": doubt(size, clear, im.format == "JPEG"), "picture": (round(im.width / size), round(im.height / size)),
           "light": [round(float(v)) for v in np.percentile(L, [5, 50, 95, 99.5])], "hues": hues(C, H)}
    if box is not None:
        say["box"] = (round((box[2] - box[0]) / size), round((box[3] - box[1]) / size))
        if out is not None:
            out.mkdir(parents=True, exist_ok=True)
            small = im.convert("RGB").crop(box).resize(say["box"], Image.BOX)
            small.resize((small.width * 8, small.height * 8), Image.NEAREST).save(out / "look_box.png")
            say["file"] = str(out / "look_box.png")
    return say


def read_figure(im):
    a = np.asarray(im.convert("RGBA"))
    on = a[..., 3] > 127
    if not on.any():
        raise SystemExit("the drawing is empty")
    ys, xs = np.nonzero(on)
    key = (a[..., 0].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 2]
    key = np.where(on, key, -1)
    pad = np.pad(key, 1, constant_values=-1)
    around = [pad[1 + dy:pad.shape[0] - 1 + dy, 1 + dx:pad.shape[1] - 1 + dx] for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))]
    speck = on & np.all([n != key for n in around], axis=0)
    edge = on & np.any([n < 0 for n in around], axis=0)
    values, counts = np.unique(key[on], return_counts=True)
    order = np.argsort(-counts)
    L, _, _ = oklch(a[..., :3])
    inner = on & ~edge
    return {"height": int(ys.max() - ys.min() + 1), "width": int(xs.max() - xs.min() + 1), "colours": len(values),
            "by area": [(f"#{int(values[i]):06x}", round(float(counts[i] / on.sum()), 2)) for i in order[:8]],
            "specks": round(float(speck.sum() / on.sum()), 3),
            "edge light": round(float(np.median(L[edge]))), "inner light": round(float(np.median(L[inner]))) if inner.any() else None}


def tell(say):
    if "height" in say:
        print(f"figure: {say['width']}x{say['height']} px, {say['colours']} colours")
        print("by area: " + ", ".join(f"{c} {s:.0%}" for c, s in say["by area"]))
        print(f"specks (pixels with no neighbour of their colour): {say['specks']:.1%}"
              + (" - dirt: join them to an area" if say["specks"] > 0.05 else ""))
        if say["inner light"] is not None:
            gap = say["edge light"] - say["inner light"]
            print(f"outer edge: light {say['edge light']} against {say['inner light']} inside: "
                  + ("a dark outline" if gap < -8 else "a bright rim" if gap > 8 else "no outline"))
        return
    print(f"one art pixel: {say['art pixel']} screen pixels" + (f" ({say['doubt']}. Give a --box around one figure, and count on the enlarged picture)" if say["doubt"] else ""))
    print(f"picture: about {say['picture'][0]}x{say['picture'][1]} art pixels")
    lo, mid, hi, top = say["light"]
    print(f"light (0 black, 100 white): dark parts {lo}, middle {mid}, bright {hi}, brightest {top}")
    print("main hues: " + (", ".join(f"{n} {s:.0%}" for n, s in say["hues"]) or "none, it is nearly grey"))
    if "box" in say:
        print(f"box: {say['box'][0]}x{say['box'][1]} art pixels" + (f", drawn in {say['file']}" if "file" in say else ""))


def selftest():
    rng = np.random.default_rng(7)
    bad = []
    for size in (2.0, 2.5, 3.0, 3.6, 4.0, 5.0, 6.0, 8.0):
        for turn in range(5):
            w, h = int(640 / size), int(360 / size)
            art = np.repeat(np.repeat(rng.integers(0, 6, (h // 3 + 1, w // 2 + 1)), 3, 0), 2, 1)[:h, :w] * 40
            art = np.where(rng.random((h, w)) < 0.15, rng.integers(0, 255, (h, w)), art).astype(np.uint8)
            shot = Image.fromarray(art).resize((round(w * size), round(h * size)), Image.NEAREST)
            got, _ = pixel_size(np.asarray(shot, float))
            if abs(got - size) > 0.06:
                bad.append(f"pixel of {size} read as {got}")
    fig = np.zeros((20, 12, 4), np.uint8)
    fig[2:18, 3:9] = (20, 20, 30, 255)
    fig[3:17, 4:8] = (200, 90, 60, 255)
    fig[8, 5] = (255, 255, 255, 255)
    say = read_figure(Image.fromarray(fig))
    if (say["height"], say["width"], say["colours"]) != (16, 6, 3) or not say["edge light"] < say["inner light"] - 8:
        bad.append(f"the outlined figure reads {say}")
    if round(say["specks"] * 96) != 1:
        bad.append(f"one speck expected: {say['specks'] * 96}")
    for rgb, name in (((200, 40, 40), "red"), ((60, 90, 220), "blue"), ((60, 170, 70), "green"), ((240, 150, 40), "orange")):
        _, c, h = oklch(np.full((9, 9, 3), rgb))
        if hues(c, h)[0][0] != name:
            bad.append(f"{rgb} is called {hues(c, h)}")
    print("\n".join(bad) or "read_look selftest: all hold")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("picture", nargs="?")
    ap.add_argument("--box", help="X0,Y0,X1,Y1 in screen pixels, around one figure")
    ap.add_argument("--out", type=Path, default=Path("look"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.picture:
        ap.error("give a picture")
    im = Image.open(a.picture)
    if "A" in im.getbands() and np.asarray(im.getchannel("A")).min() < 128:
        tell(read_figure(im))
        return 0
    box = None
    if a.box:
        box = tuple(int(v) for v in a.box.split(","))
        if len(box) != 4 or not (0 <= box[0] < box[2] <= im.width and 0 <= box[1] < box[3] <= im.height):
            ap.error(f"--box must lie inside the {im.width}x{im.height} picture: X0,Y0,X1,Y1")
    tell(read_shot(im, box, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
