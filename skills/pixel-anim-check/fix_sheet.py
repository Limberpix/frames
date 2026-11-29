"""One command for a sheet an image model drew: bring it onto the approved drawing's grid, draw back the marks some
frames dropped, and check the result, with a contact sheet and a GIF to look at.

    python fix_sheet.py SHEET.png --ref DRAWING.png --features [--eye "#rrggbb" [--eye-at X,Y]] [--grid CxR] [--move]
                        [--out DIR] [--name NAME]
    python fix_sheet.py SHEET.png --ref DRAWING.png [--keep LIST.json] [--gaps] [--grid CxR] [--fps N] [--eye "#rrggbb"]
                        [--eye-at X,Y] [--ink C,...] [--effects C,...] [--shadow C,...] [--move] [--out DIR]
                        [--name NAME]
    python fix_sheet.py --selftest

The sheet is an idle unless --move says it is a travel loop in place (a walk, a run): then it is checked as the move
loop, whose feet step on purpose (an idle's feet must stay on their pixels: planted).

1. prepare_sheet.py: the poses keyed out, split, scaled, anchored and voted onto the drawing's grid.
   -> <name>_strip.png
   --eye-at is the eye's place on the drawing as given; when prepare gives a tall pose room, it is moved with it.
2. With --features: the keep list's candidates (pixel_anim_check.py --features), read off the drawing; a painted
   drawing (over 64 colours) is first brought onto the strip's palette -> <name>_drawing.png, so its face reads as
   patches as the frames' does (a frame may itself be one that lost the mouth). With --eye the face's marks are
   kept and the rest listed unkept -> <name>_features.png and .json. Nothing else runs: show the picture to the
   user, name what must stay, mark what comes and goes ("transient"), and run again with --keep.
3. repair_sheet.py: each mark or part keep (with --keep) or lostmark finds missing drawn back from its nearest
   frame, or from the drawing when no frame has it, and with --gaps the outline's short gaps closed on every frame;
   each frame it could not mend gets a prompt to redraw that frame alone.
   -> <name>_fixed.png, <name>_repair.json, <name>_repair.png
4. pixel_anim_check.py on the fixed strip, --style redrawn: its faults and warnings, a contact sheet and a GIF.
Exit code: the check's (0 no fault, 1 faults), 2 a usage error.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pixel_anim_check as pac  # noqa: E402
import prepare_sheet as ps  # noqa: E402
import repair_sheet as rs  # noqa: E402


def on_palette(ref, strip):
    """(the drawing, an RGBA array, with each shown pixel in its nearest colour of the strip's, the number of those
    colours): a painted drawing's face then reads as patches as the frames' does."""
    pal = np.unique(strip[strip[..., 3] >= 128][:, :3], axis=0)
    out = np.zeros_like(ref)
    shown = ref[..., 3] >= 128
    out[shown, :3] = pal[ps._snap(ref[..., :3], pal)][shown]
    out[shown, 3] = 255
    return out, len(pal)


def main(argv):
    if not argv or "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0 if argv else 2
    valued = {"--ref", "--grid", "--keep", "--fps", "--eye", "--eye-at", "--ink", "--effects", "--shadow", "--out",
              "--name"}
    try:
        src, got, flags, i = None, {}, set(), 0
        while i < len(argv):
            if argv[i] in valued:
                if i + 1 >= len(argv):
                    raise ValueError(f"{argv[i]} needs a value")
                got[argv[i]] = argv[i + 1]
                i += 2
            elif argv[i] in ("--features", "--gaps", "--move"):
                flags.add(argv[i])
                i += 1
            elif argv[i].startswith("--") or src is not None:
                raise ValueError(f"unknown argument {argv[i]!r}")
            else:
                src = argv[i]
                i += 1
        if src is None or not os.path.isfile(src):
            raise ValueError(f"no such sheet: {src}")
        if "--ref" not in got or not os.path.isfile(got["--ref"]):
            raise ValueError("--ref needs the approved drawing at game size")
        if "--features" in flags and "--keep" in got:
            raise ValueError("--features writes the keep list; --keep reads it: run them one after the other")
        name = got.get("--name", os.path.splitext(os.path.basename(src))[0])
        loop = "move" if "--move" in flags else "idle"     # the check's name for it: the travel loop or the rest
        folder = got.get("--out", ".")
        args = [src, "--ref", got["--ref"], "--out", folder, "--name", name]
        if "--grid" in got:
            args += ["--grid", got["--grid"]]
    except ValueError as e:
        print(f"error: {e}  (--help lists the options)", file=sys.stderr)
        return 2
    print("1. prepare")
    code = ps.main(args)
    if code:
        return code
    strip = os.path.join(folder, f"{name}_strip.png")
    roomy = os.path.join(folder, f"{name}_ref.png")       # the drawing with the room prepare gave a tall pose
    with open(os.path.join(folder, f"{name}_prepare.json"), encoding="utf-8") as fh:
        pad = json.load(fh).get("pad", {})
    ref_path = roomy if pad else got["--ref"]
    with Image.open(ref_path) as im:
        ref = np.array(im.convert("RGBA"))
    width = ref.shape[1]
    painted = len(np.unique(ref[ref[..., 3] >= 128][:, :3], axis=0)) > ps.REF_COLOURS
    if "--eye" in got and painted:                        # the strip has its own palette: the eye colour as it came
        with Image.open(strip) as im:
            px = np.array(im.convert("RGBA"))
        pal = np.unique(px[px[..., 3] >= 128][:, :3], axis=0)
        try:
            given = np.array(pac.hexrgb(pac.hexcol(got["--eye"])), np.int64).reshape(1, 1, 3)
        except ValueError as e:
            print(f"error: --eye: {e}  (--help lists the options)", file=sys.stderr)
            return 2
        snapped = "#%02x%02x%02x" % tuple(int(v) for v in pal[ps._snap(given, pal)[0, 0]])
        if snapped != pac.hexcol(got["--eye"]):
            print(f"   the eye colour {got['--eye']} is {snapped} on the strip's palette")
            got["--eye"] = snapped
    common = []
    for opt in ("--eye", "--ink", "--effects", "--shadow", "--fps"):
        if opt in got:
            common += [opt, got[opt]]
    eye_at = []                                           # the check's, not the repair's: on the drawing as given,
    if "--eye-at" in got:                                 # moved by the room prepare gave the frames
        try:
            x, y = (int(v) for v in got["--eye-at"].split(","))
        except ValueError:
            print("error: --eye-at is X,Y (the eye's column and row on the drawing)  (--help lists the options)",
                  file=sys.stderr)
            return 2
        eye_at = ["--eye-at", f"{x + pad.get('left', 0)},{y + pad.get('top', 0)}"]
    if "--features" in flags:
        print("2. the keep list's candidates")
        drawing = ref_path
        if painted:
            with Image.open(strip) as im:
                snapped, n = on_palette(ref, np.array(im.convert("RGBA")))
            drawing = os.path.join(folder, f"{name}_drawing.png")
            Image.fromarray(snapped).save(drawing)
            print(f"   the painted drawing on the strip's {n} colours -> {drawing}")
        return pac.main(["--loop", f"{loop}={strip}", "--frame", str(width), "--style", "redrawn", "--features",
                         "--out", folder, "--name", name, "--ref", drawing] + common + eye_at)
    print("2. repair")
    rargs = [strip, "--frame", str(width), "--out", folder, "--name", name] + common
    if "--keep" in got:
        rargs += ["--keep", got["--keep"]]
    if "--gaps" in flags:
        rargs.append("--gaps")
    if "--move" in flags:
        rargs.append("--move")
    code = rs.main(rargs)
    if code == 2:
        return code
    fixed = os.path.join(folder, f"{name}_fixed.png")
    os.replace(os.path.join(folder, f"{name}_repaired.png"), fixed)
    print("3. check the fixed strip")
    cargs = ["--loop", f"{loop}={fixed}", "--frame", str(width), "--style", "redrawn", "--out", folder,
             "--name", name] + common + eye_at
    if "--keep" in got:
        cargs += ["--keep", got["--keep"]]
    return pac.main(cargs)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        try:
            import fix_sheet_selftest
        except ImportError:
            print("error: --selftest needs fix_sheet_selftest.py beside this file", file=sys.stderr)
            sys.exit(2)
        sys.exit(0 if fix_sheet_selftest.run() else 1)
    sys.exit(main(sys.argv[1:]))
