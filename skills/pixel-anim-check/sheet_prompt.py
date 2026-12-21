"""What to give an image model for a sprite sheet of an approved drawing, so that its poses keep the drawing's size,
grid and face (PROMPTS.md says why each part is there).

    python sheet_prompt.py DRAWING.png --who "WHO" --motion "WHAT MOVES" --keep "WHAT STAYS" [--grid CxR]
                           [--size WxH] [--key magenta|green|blue] [--out DIR]
    python sheet_prompt.py --selftest

DRAWING.png is the approved drawing at game size (transparent around the figure). The words are yours:
  --who     the character in one sentence ("a boy swordsman facing the viewer, holding a sword")
  --motion  the motion of the sheet ("an idle: breathing, the body sinks a little and rises back, his hair sways")
  --keep    the marks that must be on every pose ("both eyes, the mouth, the red headband, the sword")
--grid is the sheet's cells (default 4x2: 8 poses; 2 cells at least), --size the picture the model makes (default
1536x1024, the 3:2 size image tools return), --key the background (default: the one of magenta, green and blue whose
hue the drawing has least, the one farthest from every colour of the drawing on a tie).

Out, in --out (default "."): sheet_template.png (the first image: the whole sheet, cell 1 holding the drawing
enlarged by the largest whole number that leaves room in its cell, standing near the cell's foot, the other cells
empty on the key colour), drawing_big.png (the second image: the drawing enlarged by the same number) and prompt.txt.
In both images a pixel of the drawing is drawn whole (alpha 128 or more) or not at all. No output may be the drawing.
Attach the two images in that order, paste the prompt, and run fix_sheet.py on the sheet that comes back
(--grid CxR when its poses touch).
Exit code: 0 done, 2 a usage error (missing words, a bad option, a drawing that cannot be read or is too big for a
cell, an --out that cannot be written).
"""
import os
import sys

import numpy as np
from PIL import Image

KEYS = {"magenta": (255, 0, 255), "green": (0, 200, 80), "blue": (0, 70, 255)}
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOM_W, ROOM_H, FOOT = 0.85, 0.8, 0.08       # the share of its cell the enlarged drawing may take; the gap below it
KEY_HUE = 40                                 # degrees of hue round a key colour within which a figure's colour leans to it


def _hue(rgb):
    """(hue in degrees, saturation) of RGB rows."""
    c = np.asarray(rgb, float) / 255.0
    mx, mn = c.max(1), c.min(1)
    d = np.where(mx > mn, mx - mn, 1.0)
    r, g, b = c[:, 0], c[:, 1], c[:, 2]
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
    return np.where(mx > mn, h, 0.0), np.where(mx > 0, (mx - mn) / np.where(mx > 0, mx, 1.0), 0.0)


def key_for(rgba):
    """The key colour whose hue the figure has least (its share of saturated pixels within KEY_HUE degrees), the one
    farthest from every colour of the figure on a tie. Nearest distance alone took magenta for a wizard in purples
    (a quarter of its pixels), and the sheets came back with a magenta fringe on the cape."""
    px = rgba[rgba[..., 3] >= 128][:, :3].astype(int)
    hue, sat = _hue(px)

    def lean(k):
        kh = float(_hue(np.array([KEYS[k]]))[0][0])
        dh = np.abs(hue - kh)
        return float(((np.minimum(dh, 360 - dh) < KEY_HUE) & (sat > 0.25)).mean())
    return min(KEYS, key=lambda k: (round(lean(k), 2), -np.sqrt(((px - np.array(KEYS[k])) ** 2).sum(1)).min()))


def crop(rgba):
    """The figure's box, each pixel drawn whole or not at all (alpha 255 or 0): pasted with its own alpha, a
    half-transparent edge pixel blends into the key as a fringe of in-between colours the model copies."""
    ys, xs = np.nonzero(rgba[..., 3] >= 128)
    fig = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    fig[..., 3] = np.where(fig[..., 3] >= 128, 255, 0)
    return fig


def template(rgba, grid, size, key):
    """(the sheet with the drawing in cell 1, the drawing enlarged, the factor)."""
    (cols, rows), (w, h) = grid, size
    cw, ch = w // cols, h // rows
    fig = crop(rgba)
    f = min(int(cw * ROOM_W) // fig.shape[1], int(ch * ROOM_H) // fig.shape[0])
    if f < 1:
        raise ValueError(f"the drawing ({fig.shape[1]}x{fig.shape[0]}) does not fit a cell of {cw}x{ch}: "
                         "give fewer cells or a larger --size")
    big = Image.fromarray(fig).resize((fig.shape[1] * f, fig.shape[0] * f), Image.NEAREST)
    sheet = Image.new("RGB", (w, h), KEYS[key])
    sheet.paste(big, ((cw - big.width) // 2, ch - big.height - int(ch * FOOT)), big)
    return sheet, big, f


def prompt(who, motion, keep, grid, f, key):
    cols, rows = grid
    n = cols * rows
    return (
        f"The FIRST attached image is a sprite sheet of {n} cells in {cols} columns and {rows} rows, read left to "
        f"right, top row first. Cell 1 (top left) already holds the approved pixel-art character: {who}. Cells 2 "
        f"to {n} are empty.\n\n"
        f"THE ONLY CHANGE: in cells 2 to {n}, draw this character as the next poses of {motion}. The last pose leads "
        "back into the first. Leave cell 1 exactly as it is.\n\n"
        f"Every pose is on the same pixel grid as cell 1: one pixel of the character is a square block of {f}x{f} "
        "pixels of the image, the same in every cell. Every pose is exactly as tall and as wide as in cell 1, at "
        "the same place in its cell, standing on the same ground line.\n\n"
        "The SECOND attached image is the same character enlarged: copy its design exactly (colours, outline, "
        f"clothes, face). On every pose, keep in the same place: {keep}. Each eye is one or two whole pixels and "
        "the mouth is whole pixels, never finer than one pixel of the grid, in the same colours as in the SECOND "
        "image.\n\n"
        "Nothing touches or crosses a cell's edge. No lines between the cells, no numbers, no text, no shadow, no "
        f"ground, no glow. Background: the same flat solid {key} as the first image everywhere outside the "
        "character.")


def pair(text, what):
    try:
        a, b = (int(v) for v in text.lower().split("x"))
    except ValueError:
        raise ValueError(f"{what} is AxB (two whole numbers)") from None
    if a < 1 or b < 1:
        raise ValueError(f"{what} needs numbers of 1 or more")
    return a, b


OUTPUTS = ("sheet_template.png", "drawing_big.png", "prompt.txt")


def main(argv):
    if not argv or "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0 if argv else 2
    valued = {"--who", "--motion", "--keep", "--grid", "--size", "--key", "--out"}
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
            raise ValueError(f"no such drawing: {src}")
        for need in ("--who", "--motion", "--keep"):
            if not got.get(need, "").strip():
                raise ValueError(f"{need} needs your words")
        grid = pair(got.get("--grid", "4x2"), "--grid")
        if grid[0] * grid[1] < 2:
            raise ValueError("--grid needs 2 cells or more: cell 1 holds the drawing, the poses go in the others")
        size = pair(got.get("--size", "1536x1024"), "--size")
        if "--key" in got and got["--key"] not in KEYS:   # "" too: not a quiet fall back to the chosen key
            raise ValueError(f"--key is one of {', '.join(KEYS)}, not {got['--key']!r}")
        out = got.get("--out", ".")
        if not out.strip():
            raise ValueError("--out needs a folder")
        for name in OUTPUTS:                              # never write over the drawing it reads
            t = os.path.join(out, name)
            if (os.path.normcase(os.path.realpath(t)) == os.path.normcase(os.path.realpath(src))
                    or os.path.exists(t) and os.path.samefile(t, src)):
                raise ValueError(f"{t} would overwrite the drawing; choose a different --out")
        with Image.open(src) as im:
            rgba = np.array(im.convert("RGBA"))
        if not (rgba[..., 3] < 128).any() or not (rgba[..., 3] >= 128).any():
            raise ValueError("the drawing needs a transparent ground around the figure")
        key = got.get("--key") or key_for(rgba)
        sheet, big, f = template(rgba, grid, size, key)
        os.makedirs(out, exist_ok=True)
        sheet.save(os.path.join(out, OUTPUTS[0]))
        big.save(os.path.join(out, OUTPUTS[1]))
        with open(os.path.join(out, OUTPUTS[2]), "w", encoding="utf-8") as fh:
            fh.write(prompt(got["--who"].strip(), got["--motion"].strip(), got["--keep"].strip(), grid, f, key) + "\n")
    except (ValueError, OSError, Image.DecompressionBombError) as e:   # an unreadable drawing, an unwritable --out
        print(f"error: {e}  (--help lists the options)", file=sys.stderr)
        return 2
    print(f"{grid[0]}x{grid[1]} cells of {size[0] // grid[0]}x{size[1] // grid[1]} on {key}; the drawing at {f}x in "
          f"cell 1")
    print(f"attach, in this order: {os.path.join(out, OUTPUTS[0])}  {os.path.join(out, OUTPUTS[1])}")
    print(f"prompt: {os.path.join(out, OUTPUTS[2])}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")     # a name the console's code page lacks is escaped, no crash
    if "--selftest" in sys.argv:
        try:
            import sheet_prompt_selftest
        except ImportError:
            print("error: --selftest needs sheet_prompt_selftest.py beside this file", file=sys.stderr)
            sys.exit(2)
        sys.exit(0 if sheet_prompt_selftest.run() else 1)
    sys.exit(main(sys.argv[1:]))
