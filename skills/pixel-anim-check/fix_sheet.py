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
   -> <name>_before_after.gif, the prepared strip (left) and the fixed one (right) playing side by side at --fps
Exit code: the check's (0 no fault, 1 faults), 2 a usage error (a bad option, an output that cannot be written).
"""
import json
import math
import os
import sys
import tempfile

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
    if not len(pal):
        raise ValueError("the strip shows no pixel to bring the drawing onto")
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
        if not name or name in (".", "..") or any(c in '/\\:<>"|?*' or ord(c) < 32 for c in name):
            raise ValueError(f"--name must be a file name, not {name!r}")
        loop = "move" if "--move" in flags else "idle"     # the check's name for it: the travel loop or the rest
        folder = got.get("--out", ".")
        args = [src, "--ref", got["--ref"], "--out", folder, "--name", name]
        if "--grid" in got:
            args += ["--grid", got["--grid"]]
        _validate(got)                                    # before prepare writes anything
        if "--features" in flags and "--eye" in got:
            _eye_drawn(got["--ref"], got["--eye"])
        inputs = [src, got["--ref"]] + ([got["--keep"]] if "--keep" in got else [])
        # the steps guard their own inputs, not the user's: a painted hero_drawing.png given as --ref was written
        # over. Only what this run writes counts: the list --features wrote is the next run's --keep
        for tail in PREPARED + (LISTED if "--features" in flags else REPAIRED):
            t = os.path.join(folder, name + tail)
            if any(os.path.exists(t) and os.path.exists(s) and os.path.samefile(t, s) for s in inputs):
                raise ValueError(f"would write over an input: {t} (choose another --out or --name)")
    except (ValueError, OSError, Image.DecompressionBombError) as e:
        print(f"error: {e}  (--help lists the options)", file=sys.stderr)
        return 2
    print("1. prepare")
    code = ps.main(args, alone=False)
    if code:
        return code
    try:
        return _after_prepare(got, flags, folder, name, loop)
    except (ValueError, OSError) as e:                    # an output open in another program too
        print(f"error: {e}  (--help lists the options)", file=sys.stderr)
        return 2


def _validate(got):
    """ValueError for an option the later steps would refuse, so that nothing is written first."""
    if "--eye-at" in got:
        try:
            x, y = (int(v) for v in got["--eye-at"].split(","))
        except ValueError:
            raise ValueError("--eye-at is X,Y (the eye's column and row on the drawing)") from None
        if "--eye" not in got:
            raise ValueError("--eye-at needs --eye: it says which piece of the eye colour is the eye")
    for opt in ("--eye", "--ink", "--effects", "--shadow"):
        if opt in got:
            cs = [c for c in got[opt].split(",") if c.strip()]
            if not cs or (opt == "--eye" and len(cs) != 1):
                raise ValueError(f"{opt} needs {'a colour' if opt == '--eye' else 'colours'} #rrggbb, "
                                 f"not {got[opt]!r}")
            for c in cs:
                pac.hexcol(c)
    if "--fps" in got:
        try:
            fps = float(got["--fps"])
        except ValueError:
            raise ValueError(f"--fps must be a number, not {got['--fps']!r}") from None
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError(f"--fps must be a finite number over 0, not {got['--fps']!r}")
    if "--keep" in got:
        if not os.path.isfile(got["--keep"]):
            raise ValueError(f"no such keep list: {got['--keep']}")
        try:
            with open(got["--keep"], encoding="utf-8") as fh:
                pac.read_keep(json.load(fh))
        except json.JSONDecodeError:
            raise ValueError(f"--keep {got['--keep']} is not JSON") from None


def _eye_drawn(ref, eye):
    """ValueError when the drawing (a path) has the eye colour nowhere. A painted one is judged after the prepare, on
    the strip's palette, which its eye colour is brought onto too."""
    with Image.open(ref) as im:
        drawing = pac._grid(im)
    if len({v for r in drawing for v in r if v is not None}) <= ps.REF_COLOURS:
        pac._eye_on(drawing, pac.hexcol(eye))


PREPARED = ("_strip.png", "_ref.png", "_prepare.json")    # what every run writes,
LISTED = ("_drawing.png", "_features.json", "_features.png")   # a --features run,
REPAIRED = ("_repaired.png", "_fixed.png", "_repair.json", "_repair.png", "_before_after.gif",
            "_check.png", "_check.gif", "_check.json")                                # and a repair run


def _snapped(got, strip):
    """The colour options (--eye, --ink, --effects, --shadow) brought onto the strip's palette, as a painted drawing's
    strip has a palette of its own: an --ink of the drawing that no frame drew made every pixel read as not ink."""
    with Image.open(strip) as im:
        px = np.array(im.convert("RGBA"))
    pal = np.unique(px[px[..., 3] >= 128][:, :3], axis=0)
    if not len(pal):
        return
    for opt in ("--eye", "--ink", "--effects", "--shadow"):
        if opt not in got:
            continue
        given = [pac.hexcol(c) for c in got[opt].split(",") if c.strip()]
        rgb = np.array([pac.hexrgb(c) for c in given], np.int64).reshape(1, -1, 3)
        snapped = ["#%02x%02x%02x" % tuple(int(v) for v in pal[i]) for i in ps._snap(rgb, pal)[0]]
        snapped = list(dict.fromkeys(snapped))           # two near inks may fall on one colour
        if snapped != given:
            print(f"   {opt} {got[opt]} is {','.join(snapped)} on the strip's palette")
            got[opt] = ",".join(snapped)


def _after_prepare(got, flags, folder, name, loop):
    strip = os.path.join(folder, f"{name}_strip.png")
    roomy = os.path.join(folder, f"{name}_ref.png")       # the drawing with the room prepare gave a tall pose
    with open(os.path.join(folder, f"{name}_prepare.json"), encoding="utf-8") as fh:
        pad = json.load(fh).get("pad", {})
    ref_path = roomy if pad else got["--ref"]
    with Image.open(ref_path) as im:
        ref = np.array(im.convert("RGBA"))
    width = ref.shape[1]
    painted = len(np.unique(ref[ref[..., 3] >= 128][:, :3], axis=0)) > ps.REF_COLOURS
    if painted:                                           # the strip has its own palette: the colours as they came
        _snapped(got, strip)
    common = []
    for opt in ("--eye", "--ink", "--effects", "--shadow", "--fps"):
        if opt in got:
            common += [opt, got[opt]]
    eye_at = []                                           # the check's, not the repair's: on the drawing as given,
    if "--eye-at" in got:                                 # moved by the room prepare gave the frames
        x, y = (int(v) for v in got["--eye-at"].split(","))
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
    pac._replace_manifest(os.path.join(folder, f"{name}_repaired.png"), fixed)
    print("3. check the fixed strip")
    cargs = ["--loop", f"{loop}={fixed}", "--frame", str(width), "--style", "redrawn", "--out", folder,
             "--name", name] + common + eye_at
    if "--keep" in got:
        cargs += ["--keep", got["--keep"]]
    code = pac.main(cargs)
    if code != 2:
        played = _before_after(strip, fixed, width, float(got.get("--fps", 30)), folder, name)
        print(f"fixed: {fixed}  play before and after, side by side: {played}")
    return code


def _before_after(strip, fixed, width, fps, folder, name):
    """The prepared strip and the fixed one side by side as a GIF at fps, to judge by playing it; its path."""
    target = os.path.join(folder, f"{name}_before_after.gif")
    with tempfile.TemporaryDirectory(dir=folder) as stage:
        pending = os.path.join(stage, "before_after.gif")
        pac.gif({"before": pac.load(strip, frame=width), "after": pac.load(fixed, frame=width)}, pending, fps=fps)
        pac._replace_manifest(pending, target)
    return target


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")     # a name the console's code page lacks is escaped, no crash
    if "--selftest" in sys.argv:
        try:
            import fix_sheet_selftest
        except ImportError:
            print("error: --selftest needs fix_sheet_selftest.py beside this file", file=sys.stderr)
            sys.exit(2)
        sys.exit(0 if fix_sheet_selftest.run() else 1)
    sys.exit(main(sys.argv[1:]))
