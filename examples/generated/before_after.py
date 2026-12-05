"""Play a sheet an image model drew beside what fix_sheet.py made of it: on the left the sheet cut into an even grid
of cells, as it came (each pose where the model left it in its cell); on the right the fixed strip at game size.

    python -I examples/generated/before_after.py SHEET.png OUT_DIR NAME [--grid CxR] [--height PX] [--fps N]
                                              [--gif PATH]

OUT_DIR and NAME are those given to fix_sheet.py --keep: it reads <NAME>_fixed.png and <NAME>_prepare.json there,
and writes <NAME>_before_after.gif there (or --gif PATH). The grid defaults to 6x2.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def _font(size):
    for path in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def before_after(sheet, strip, log, cols, rows, height, fps):
    """The frames of the side-by-side GIF (a list of P images)."""
    n = len(log["cells"])
    w = strip.width // n
    bands = {}                                            # each row of cells: from its highest pose to its lowest
    for c in log["cells"]:
        top, _, bottom, _ = c["box"]
        row = min(rows - 1, int(top / (sheet.height / rows)))
        lo, hi = bands.get(row, (top, bottom))
        bands[row] = (min(lo, top), max(hi, bottom))
    cw = sheet.width / cols
    raw = []
    for k in range(n):
        row, col = divmod(k, cols)
        top, bottom = bands.get(row, (0, sheet.height - 1))
        cell = sheet.crop((round(col * cw), max(0, top - 20), round((col + 1) * cw), min(sheet.height, bottom + 21)))
        raw.append(cell.resize((round(cell.width * height / cell.height), height), Image.LANCZOS))
    ground = sheet.getpixel((2, 2))
    zoom = height / strip.height
    fixed = []
    for k in range(n):
        f = strip.crop((k * w, 0, (k + 1) * w, strip.height)).resize((round(w * zoom), height), Image.NEAREST)
        back = Image.new("RGBA", f.size, ground[:3] + (255,))
        back.alpha_composite(f)
        fixed.append(back.convert("RGB"))
    gap, head, edge = 24, 44, 16
    big, small = _font(max(14, height // 20)), _font(max(11, height // 28))
    width = edge + raw[0].width + gap + fixed[0].width + edge
    out = []
    for k in range(n):
        im = Image.new("RGB", (width, head + height + edge), (24, 26, 34))
        d = ImageDraw.Draw(im)
        im.paste(raw[k], (edge, head))
        im.paste(fixed[k], (edge + raw[0].width + gap, head))
        d.text((edge, 12), "the sheet, cut into frames", fill=(235, 235, 235), font=big)
        d.text((edge + raw[0].width + gap, 12), "after fix_sheet.py", fill=(235, 235, 235), font=big)
        d.text((width - edge - 60, head + height - 18), f"frame {k}", fill=(150, 150, 160), font=small)
        out.append(im.convert("P", palette=Image.ADAPTIVE, colors=128))
    return out


def main(argv):
    if len(argv) < 3 or "--help" in argv:
        print(__doc__)
        return 0 if "--help" in argv else 2
    sheet_path, folder, name = argv[:3]

    def opt(flag, default):
        return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default
    try:
        cols, rows = (int(v) for v in opt("--grid", "6x2").lower().split("x"))
        height, fps = int(opt("--height", "300")), float(opt("--fps", "8"))
        with open(os.path.join(folder, f"{name}_prepare.json"), encoding="utf-8") as fh:
            log = json.load(fh)
        sheet = Image.open(sheet_path).convert("RGB")
        strip = Image.open(os.path.join(folder, f"{name}_fixed.png")).convert("RGBA")
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    frames = before_after(sheet, strip, log, cols, rows, height, fps)
    path = opt("--gif", os.path.join(folder, f"{name}_before_after.gif"))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000 / fps), loop=0, disposal=2)
    print("gif:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
