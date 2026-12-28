"""fix_sheet.py's own test, the case the tools are for: an image model's 10-pose idle sheet (6 times the game size,
on a green key) whose mouth is missing in poses 2 and 9. --features lists the face's eyes and mouth; one run with
the confirmed list brings the sheet onto the drawing's grid, draws the mouth back in frames 2 and 9, and checks
clean: the fixed strip is the game-size idle, pixel for pixel. A painted drawing (a tone of its own on every pixel)
is brought onto the strip's palette and gives the same face.

    python fix_sheet_selftest.py        (or: python fix_sheet.py --selftest)
"""
import contextlib
import io
import json
import os
import sys
import tempfile
from unittest.mock import patch

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fix_sheet as fs  # noqa: E402
import pixel_anim_check as pac  # noqa: E402
import pixel_anim_selftest as st  # noqa: E402
import prepare_sheet_selftest as pst  # noqa: E402

N = 10


def run():
    ok = True

    def case(name, cond, got=""):
        nonlocal ok
        print(f"fix      {name:58s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    truth = [st.face_frame(k, N) for k in range(N)]
    broken = [st.face_frame(k, N, mouth=k not in (2, 9)) for k in range(N)]
    with tempfile.TemporaryDirectory() as d:
        sheet, drawing = os.path.join(d, "sheet.png"), os.path.join(d, "face.png")
        Image.fromarray(pst._sheet(broken)[..., :3], "RGB").save(sheet)
        Image.fromarray(pst._rgba(truth[0]), "RGBA").save(drawing)
        base = [sheet, "--ref", drawing, "--out", d, "--name", "face", "--fps", "10", "--eye", st.EYE]
        quiet = contextlib.redirect_stdout(io.StringIO())
        with quiet, contextlib.redirect_stderr(io.StringIO()):
            listed = fs.main(base + ["--features"])
        with open(os.path.join(d, "face_features.json"), encoding="utf-8") as fh:
            found = json.load(fh)
        kinds = sorted((f["kind"], f["blink"]) for f in found["features"])
        case("--features lists two eyes and the mouth", listed == 0 and kinds == [("mark", False)]
             + [("mark", True)] * 2, (listed, kinds))
        for f in found["features"]:
            f["name"] = "eye" if f["blink"] else "mouth"
        keep = os.path.join(d, "keep.json")
        with open(keep, "w", encoding="utf-8") as fh:
            json.dump(found, fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = fs.main(base + ["--keep", keep])
        fixed = pac.load(os.path.join(d, "face_fixed.png"), frame=32)
        with open(os.path.join(d, "face_repair.json"), encoding="utf-8") as fh:
            log = json.load(fh)
        case("the run draws the mouth back in frames 2 and 9", sorted(r["frame"] for r in log["repairs"]) == [2, 9],
             log["repairs"])
        case("the fixed strip is the game-size idle, pixel for pixel", fixed == truth,
             [k for k in range(N) if fixed[k] != truth[k]])
        case("and it checks clean (exit 0)", code == 0 and "face: 0 fault(s)" in out.getvalue(), out.getvalue()[-400:])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            both = fs.main(base + ["--features", "--keep", keep])
        case("--features with --keep is a usage error", both == 2, both)
        eye = next(f["box"] for f in found["features"] if f["name"] == "eye")
        mouth = next(f["box"] for f in found["features"] if f["name"] == "mouth")
        must = [t for name, b in (("eye", eye), ("mouth", mouth)) for t in (
            "--must", f"{name}={b[1]},{b[0]},{b[3]},{b[2]}")]
        plain = [sheet, "--ref", drawing, "--out", d, "--name", "must", "--fps", "10"]
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = fs.main(plain + must)
        fixed = pac.load(os.path.join(d, "must_fixed.png"), frame=32)
        case("--must alone, in one run: the same strip, checked clean", code == 0 and fixed == truth,
             (code, [k for k in range(N) if fixed[k] != truth[k]], out.getvalue()[-400:]))
        case("  and it says how each one moves", any(x.startswith("  mouth: down +0 ") for x in out.getvalue(
            ).splitlines()), out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = fs.main(plain + must + ["--leave", "mouth@2"])
        fixed = pac.load(os.path.join(d, "must_fixed.png"), frame=32)
        case("--leave keeps the sheet's own drawing on its frames", code == 0 and [
            k for k in range(N) if fixed[k] != truth[k]] == [2], (code, [k for k in range(N) if fixed[k] != truth[k]]))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            bad = [fs.main(plain + extra) for extra in (["--must", "eye=3,4"], ["--leave", "eye@2"], must + [
                "--leave", "nose"], must + ["--leave", "eye@99"], must + ["--features"], must + ["--keep", keep],
                must + must[:2], ["--must", "eye=1,1,90,90"])]
        case("a box, a name or a frame that is not there is a usage error", bad == [2] * 8, bad)
        own = os.path.join(d, "face_features.json")          # the quick start: the list --features wrote, edited in
        with open(own, "w", encoding="utf-8") as fh:         # place and given back with the same --out and --name
            json.dump(found, fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = fs.main(base + ["--keep", own])
        with open(own, encoding="utf-8") as fh:
            same = json.load(fh) == found
        case("the list --features wrote is taken as --keep, unchanged", code == 0 and same
             and "face: 0 fault(s)" in out.getvalue(), (code, same, out.getvalue()[-300:]))
        log = os.path.join(d, "face_repair.json")            # a list named as what the repair writes is still refused
        with open(log, "w", encoding="utf-8") as fh:
            json.dump(found, fh)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            over = fs.main(base + ["--keep", log])
        with open(log, encoding="utf-8") as fh:
            same = json.load(fh) == found
        case("a keep list named as the repair's log is refused", over == 2 and same, (over, same))

        painted = pst._rgba(truth[0]).astype(int)          # every pixel a tone of its own: over 64 colours
        i = np.arange(painted[..., 0].size).reshape(painted.shape[:2])
        jitter = np.stack([i % 7 - 3, i // 7 % 7 - 3, i // 49 % 5 - 2], -1)
        painted[..., :3] = np.clip(painted[..., :3] + jitter, 0, 255)
        Image.fromarray(painted.astype(np.uint8), "RGBA").save(drawing)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            listed = fs.main(base + ["--features"])
        with open(os.path.join(d, "face_features.json"), encoding="utf-8") as fh:
            found = json.load(fh)
        kinds = sorted((f["kind"], f["blink"], f["keep"]) for f in found["features"])
        case("a painted drawing is read on the strip's palette", listed == 0 and os.path.isfile(
            os.path.join(d, "face_drawing.png")) and kinds == [("mark", False, True)] + [("mark", True, True)] * 2,
            (listed, kinds))

        with Image.open(os.path.join(d, "face_strip.png")) as im:
            px = np.array(im.convert("RGBA"))
        pal = {"#%02x%02x%02x" % tuple(int(v) for v in c) for c in px[px[..., 3] >= 128][:, :3]}
        dark = "#%02x%02x%02x" % tuple(int(v) for v in painted[painted[..., 3] > 0][:, :3].min(0))
        got = {"--ink": dark, "--eye": st.EYE}
        with contextlib.redirect_stdout(io.StringIO()):
            fs._snapped(got, os.path.join(d, "face_strip.png"))
        case("a painted drawing's --ink is brought onto the strip's palette", got["--ink"] in pal and got["--eye"]
             in pal, got)

        mine = os.path.join(d, "hero_drawing.png")           # the user's drawing named as the step's output
        Image.fromarray(painted.astype(np.uint8), "RGBA").save(mine)
        with open(mine, "rb") as fh:
            before = fh.read()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            over = fs.main([sheet, "--ref", mine, "--features", "--eye", st.EYE, "--out", d, "--name", "hero"])
        with open(mine, "rb") as fh:
            kept = fh.read() == before
        case("an input named as an output is refused, and left as it was", over == 2 and kept, over)

        played = os.path.join(d, "face_before_after.gif")
        with Image.open(played) as im:
            size, count = im.size, im.n_frames
        case("before and after play side by side", size == (2 * (32 + 6) * 5, (len(truth[0]) + 4) * 5)
             and count == 2 * N, (size, count))
        Image.fromarray(pst._rgba(truth[0]), "RGBA").save(drawing)
        nowhere, err = os.path.join(d, "nowhere"), io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = fs.main([sheet, "--ref", drawing, "--features", "--eye", "#13f7a1", "--out", nowhere])
        case("an eye colour the drawing has nowhere is refused, its nearest named", code == 2 and not os.path.exists(
            nowhere) and "#13f7a1" in err.getvalue() and "nearest" in err.getvalue(), (code, err.getvalue()))
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err), \
                patch.object(fs.pac, "_replace_manifest", side_effect=PermissionError("open in a viewer")):
            code = fs.main(base + ["--name", "held"])
        case("an output open elsewhere is an error (exit 2), not a crash", code == 2 and "open in a viewer"
             in err.getvalue(), (code, err.getvalue()))

        empty = os.path.join(d, "empty")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            late = [fs.main([sheet, "--ref", drawing, "--out", empty, "--name", "x"] + extra) for extra in (
                ["--fps", "abc"], ["--eye", "zz"], ["--keep", os.path.join(d, "none.json")], ["--eye-at", "3,4"])]
        case("a bad option is refused before anything is written", late == [2] * 4 and not os.path.exists(empty)
             or not os.listdir(empty), (late, os.listdir(empty) if os.path.exists(empty) else None))
    print("selftest:", "all hold" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
