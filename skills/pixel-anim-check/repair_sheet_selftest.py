"""repair_sheet.py's own test: a generated-looking idle whose mouth is missing in frames 2 and 9 comes back with
the mouth on every frame, pixel for pixel where it was drawn, and every other frame untouched; by lostmark's vote
and by a keep list alike. A mark that moved within its patch is not drawn twice, and the command line writes
its three files.

    python repair_sheet_selftest.py        (or: python repair_sheet.py --selftest)
"""
import contextlib
import io
import json
import os
import sys
import tempfile
from unittest.mock import patch

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pixel_anim_check as pac  # noqa: E402
import pixel_anim_selftest as st  # noqa: E402
import repair_sheet as rs  # noqa: E402

N = 10


def run():
    ok = True

    def case(name, cond, got=""):
        nonlocal ok
        print(f"repair   {name:58s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    truth = [st.face_frame(k, N) for k in range(N)]
    broken = [st.face_frame(k, N, mouth=k not in (2, 9)) for k in range(N)]
    spec = pac.Spec(eye=st.EYE, fps=10, style="redrawn")
    out, log = rs.repair(broken, spec)
    case("lostmark's mouth, frames 2 and 9, drawn back as it was", out == truth,
         [k for k in range(N) if out[k] != truth[k]])
    case("the other frames untouched", all(out[k] == broken[k] for k in range(N) if k not in (2, 9)))
    case("the log names frames 2 and 9, and nothing is left", sorted(r["frame"] for r in log["repairs"]) == [2, 9]
         and not [f for f in log["after"] if f["rule"] in rs.REPAIRED], log["after"])

    keep = pac.features(truth[0], spec)
    out, log = rs.repair(broken, pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=keep))
    case("a keep list's mouth drawn back the same way", out == truth, [k for k in range(N) if out[k] != truth[k]])

    mostly = [st.face_frame(k, N, mouth=k in (0, 5, 8, 9)) for k in range(N)]
    out, log = rs.repair(mostly, pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=keep))
    case("kept, the mouth missing in 6 of 10 frames comes back on all", out == truth,
         [k for k in range(N) if out[k] != truth[k]])

    nowhere = [st.face_frame(k, N, mouth=False) for k in range(N)]   # no frame has the mouth: the drawing lends it
    out, log = rs.repair(nowhere, pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=keep))
    left = [f for f in log["after"] if f["rule"] in rs.REPAIRED]
    case("a mouth no frame has is drawn from the drawing on all", not left and len(log["repairs"]) == N and all(
        r["donor"] == "drawing" for r in log["repairs"]), (log["skipped"], left))
    blind = dict(keep, features=[{n: v for n, v in f.items() if n != "context"} for f in keep["features"]])
    out, log = rs.repair(nowhere, pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=blind))
    case("without the drawing's pixels, each frame gets a prompt to redraw it", out == nowhere and [
        r["frame"] for r in log["redraw"]] == list(range(N)) and f"pose 3 of the {N}" in log["redraw"][2]["prompt"],
        log["redraw"][:1])

    def big(f):                                           # the face 4 times as large: reaches past 2 px
        return [[v for v in r for _ in range(4)] for r in f for _ in range(4)]
    wide = [big(st.face_frame(0, N)) for k in range(N)]  # one pose: the mark lost is the only change
    lost = [[r[:] for r in f] for f in wide]
    for k in (2, 9):                                      # the mouth lost, a mole of its colour 15 px beside it
        px = [(y, x) for y, r in enumerate(lost[k]) for x, v in enumerate(r) if v == st.MOUTH]
        right = max(x for _, x in px)
        for y, x in px:
            lost[k][y][x] = st.SKIN
            if x < min(x for _, x in px) + 6:
                lost[k][y][x - min(x for _, x in px) + right + 7] = st.MOUTH
    out, log = rs.repair(lost, pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=pac.features(wide[0], spec)))
    case("a mouth the check names lost beside a like mark is drawn back", sorted(
        r["frame"] for r in log["repairs"]) == [2, 9] and all(
        out[k][y][x] == st.MOUTH for k in (2, 9) for y, r in enumerate(wide[k]) for x, v in enumerate(r)
        if v == st.MOUTH), (log["repairs"], log["skipped"]))

    moved = [st.face_frame(k, N) for k in range(N)]
    for k in (2, 9):                                      # the mouth drawn 2 rows low in frames 2 and 9
        rows = [y for y, r in enumerate(moved[k]) if st.MOUTH in r]
        for y in sorted(rows, reverse=True):
            for x, v in enumerate(moved[k][y]):
                if v == st.MOUTH:
                    moved[k][y][x], moved[k][y + 2][x] = st.SKIN, st.MOUTH
    out, log = rs.repair(moved, spec)
    case("a mouth drawn 2 px low, still in the face, is not drawn twice", out == moved and any(
        "not lost" in s["why"] for s in log["skipped"]), log)

    shifted = [st.face_frame(k, N) for k in range(N)]
    for k in (2, 9):                                      # the mouth drawn 2 rows low and 2 columns on
        px = [(y, x) for y, r in enumerate(shifted[k]) for x, v in enumerate(r) if v == st.MOUTH]
        for y, x in px:
            shifted[k][y][x] = st.SKIN
        for y, x in px:
            shifted[k][y + 2][x + 2] = st.MOUTH
    out, log = rs.repair(shifted, pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=blind))
    case("a list without surroundings keeps the guard: a moved mouth not drawn twice", out == shifted and any(
        "not lost" in s["why"] for s in log["skipped"]), (log["repairs"], log["skipped"]))

    def dot(k, keep):                                     # the 3 px mouth drawn as its first keep px
        f = st.face_frame(k, N)
        px = [(y, x) for y, r in enumerate(f) for x, v in enumerate(r) if v == st.MOUTH]
        for y, x in px[keep:]:
            f[y][x] = st.SKIN
        return f
    dots = [dot(k, 1 if k in (2, 9) else 2) for k in range(N)]   # 2 px on most frames, a dot on 2 and 9
    out, log = rs.repair(dots, pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=blind))
    case("a mouth shrunk to a dot is drawn back, not taken for it moved", sorted(
        r["frame"] for r in log["repairs"]) == [2, 9] and not [f for f in log["after"] if f["rule"] == "keep"],
        (log["skipped"], log["after"]))

    edged = [st.face_frame(k, N) for k in range(N)]
    for k in (2, 9):                                      # the mouth drawn 3 rows low, onto the chin's outline
        rows = [y for y, r in enumerate(edged[k]) if st.MOUTH in r]
        for y in sorted(rows, reverse=True):
            for x, v in enumerate(edged[k][y]):
                if v == st.MOUTH:
                    edged[k][y][x], edged[k][y + 3][x] = st.SKIN, st.MOUTH
    kspec = pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=keep)
    named = [x for x in pac.check({"idle": edged}, kspec) if x.startswith("keep:")]
    out, log = rs.repair(edged, kspec)
    out_v, _ = rs.repair(edged, spec)
    case("a mouth moved onto the chin's edge is named moved, not missing", len(named) == 1
         and "drawn off its place in idle[2] (3 px), idle[9] (3 px)" in named[0] and "missing" not in named[0], named)
    def mouth_at(f):
        px = [(y, x) for y, r in enumerate(f) for x, v in enumerate(r) if v == st.MOUTH]
        return len(px), (sum(y for y, _ in px) / max(1, len(px)), sum(x for _, x in px) / max(1, len(px)))
    back = [mouth_at(out[k]) for k in range(N)]
    case("by keep it is moved back, within a pixel of its place, drawn once", all(
        back[k][0] == 3 and max(abs(a - b) for a, b in zip(back[k][1], mouth_at(truth[k])[1])) <= 1 for k in range(N))
        and sorted(r["frame"] for r in log["repairs"]) == [2, 9] and all(out[k] == edged[k] for k in range(N)
                                                                        if k not in (2, 9))
        and not [f for f in log["after"] if f["rule"] == "keep"], (back, log["skipped"], log["after"]))
    case("by the vote it is left, not drawn twice", out_v == edged)
    prompt = rs._redraw([{"rule": "keep", "frames": [2], "moved": [2], "box": [16, 15, 16, 17], "name": "the mouth"}],
                        N, "idle")
    case("a mark left off its place gets a prompt to put it back", "drawn off its place: put it back" in
         prompt[0]["prompt"], prompt)

    def broken_outline(f):                                # every 5th inked edge pixel turned to its inside colour
        h, w = len(f), len(f[0])
        edge = [(x, y) for y in range(h) for x in range(w) if f[y][x] == st.INK and any(
            not (0 <= x + a < w and 0 <= y + b < h) or f[y + b][x + a] is None
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, y in edge[2::5]:
            inside = [f[y + b][x + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < w
                      and 0 <= y + b < h and f[y + b][x + a] not in (None, st.INK)]
            if inside:
                f[y][x] = inside[0]
        return f
    gapped = [broken_outline(st.face_frame(k, N)) for k in (range(N))]
    found = [x for x in pac.check({"idle": gapped}, spec) if x.startswith("gaps:")]
    out, log = rs.repair(gapped, spec, gaps=True)
    case("--gaps closes a broken outline back to the drawn one", found and out == truth and len(log["gaps"]) == N,
         (found, [k for k in range(N) if out[k] != truth[k]]))
    out, log = rs.repair(gapped, spec)
    case("without --gaps the outline is left as it is", out == gapped and not log["gaps"], log["gaps"])

    clean, log = rs.repair(truth, spec)
    case("a sound loop is left as it is", clean == truth and not log["repairs"], log["repairs"])

    faceless = [st.face_frame(k, N, mouth=False, eyes=False) for k in range(N)]   # the drawing lends two marks a
    try:                                                                       # frame, colours no frame shows
        out, log = rs.repair(faceless, pac.Spec(eye=st.EYE, fps=10, style="redrawn", keep=keep))
        crashed = None
    except (IndexError, KeyError) as e:
        crashed = repr(e)
    case("two marks no frame shows drawn from the drawing on one frame", crashed is None, crashed)

    g = [[None] * 44 for _ in range(64)]                  # a limb lost on frames whose colours come in another order
    st._disc(g, 20, 24, 12, 16, st.ROBE)
    for y in range(38, 61):                               # st.keep_parts()'s figure: two legs and an arm
        for x in list(range(13, 17)) + list(range(23, 27)):
            g[y][x] = st.ROBE
    for y in range(21, 25):
        for x in range(31, 41):
            g[y][x] = st.SKIN
    g[14][22] = st.EYE
    whole = st._outline(g)
    pspec = dict(eye=st.EYE, fps=10, style="redrawn")
    pkeep = pac.features(whole, pac.Spec(**pspec))
    arm = max((f for f in pkeep["features"] if f["kind"] == "part"), key=lambda f: f["px"])
    want = [[list(r) for r in whole] for _ in range(12)]
    for k in (2, 9):
        want[k][0][0] = st.SKIN                           # read first on these frames, as no other frame reads it
    lost = [[list(r) for r in f] for f in want]
    for k in (2, 9):
        for y, x in arm["cells"]:
            lost[k][y][x] = None
    out, log = rs.repair(lost, pac.Spec(**pspec, keep=pkeep))
    case("a limb is drawn back by the loop's colours, not the frame's order", out == want, [
        k for k in range(12) if out[k] != want[k]])

    near = {"_key": ("lostmark", None, 10, 10, 3, False)}
    gspec = dict(fps=8, style="redrawn")                  # a gem floating apart from the figure, kept
    keep = pac.features(st.gem_frame(0), pac.Spec(**gspec))
    for f in keep["features"]:
        f["keep"] = f["kind"] == "piece"
    gem = [st.gem_frame(k) for k in range(8)]
    lost = [st.gem_frame(k, drop=(0,) if k in (2, 5) else ()) for k in range(8)]
    out, log = rs.repair(lost, pac.Spec(**gspec, keep=keep))
    case("a gem lost in 2 and 5 is drawn back apart from the figure", sorted(r["frame"] for r in log["repairs"]) == [
        2, 5] and not [f for f in log["after"] if f["rule"] == "keep"] and all(out[k] == lost[k] for k in range(8) if
                                                                             k not in (2, 5))
         and all("own track" in r["placed"] for r in log["repairs"]), (log["repairs"], log["after"]))
    def light(fr):
        return [(r, c) for r, row in enumerate(fr) for c, v in enumerate(row) if v == st.GEM_LIGHT]
    case("  within a pixel of where it was", all(len(light(out[k])) == 1 and max(
        abs(a - b) for a, b in zip(light(out[k])[0], light(gem[k])[0])) <= 1 for k in (2, 5)),
        [(light(out[k]), light(gem[k])) for k in (2, 5)])
    nowhere = [st.gem_frame(k, drop=(0,)) for k in range(8)]
    out, log = rs.repair(nowhere, pac.Spec(**gspec, keep=keep))
    case("a gem no frame shows is left, and says so", out == nowhere and not log["repairs"] and all(
        "no frame shows the piece" in v["why"] for v in log["skipped"]), log["skipped"])
    drift = [st.gem_frame(k, gems=((8 + [0, 1, 2, 3, 3, 2, 1, 0][k] * 3 - [0, 0, 1, 1, 1, 1, 0, 0][k], 17),))
             for k in range(8)]                           # floating 9 px on its own: read lost far off its place
    keep = pac.features(drift[0], pac.Spec(**gspec))
    for f in keep["features"]:
        f["keep"] = f["kind"] == "piece"
    out, log = rs.repair(drift, pac.Spec(**gspec, keep=keep))
    case("a gem that floats off its place is not drawn a second time", out == drift and not log["repairs"] and all(
        "drifted, not lost" in v["why"] for v in log["skipped"]) and log["skipped"], (log["repairs"], log["skipped"]))
    case("a lost mark beside a repaired one is not taken for it", rs._near(
        {"rule": "lostmark", "row": 10, "column": 12, "px": 3, "eye": False}, near) and not rs._near(
        {"rule": "lostmark", "row": 10, "column": 12, "px": 1, "eye": True}, near))

    # two repairs drawn over each other in one frame, as the check may undo them: a red mark moved right onto a
    # grey pixel, then a green one moved left onto the red one's new place
    grey, red, green = "#808080", "#ff4040", "#40ff40"
    first = [[grey] * 7 for _ in range(5)]
    first[2][2], first[2][4] = red, green
    uspec = pac.Spec(ink={"#000000"})

    def both():
        frames, records = [[r[:] for r in first]], []
        for at, shift in (((2, 2), (0, 1)), ((2, 4), (0, -1))):
            rs._move_back(frames, 0, {"pixels": [list(at)], "shift": list(shift)}, uspec, "m", {"rule": "keep",
                          "feature": len(records)}, records)
        return frames, records
    frames, records = both()
    rs._undo(frames, records, records)
    case("two repairs over each other, both undone, give the frame back", frames[0] == first, frames[0][2])
    frames, records = both()
    kept = [r[:] for r in first]
    kept[2][2], kept[2][3] = grey, red
    rs._undo(frames, records[1:], records)
    case("a repair undone after one kept leaves what the kept one drew", frames[0] == kept, frames[0][2])
    frames, records = both()
    kept = [r[:] for r in first]
    kept[2][3], kept[2][4] = green, grey
    rs._undo(frames, records[:1], records)
    case("a repair undone before one kept leaves what the kept one drew over it", frames[0] == kept, frames[0][2])
    out = [[r[:] for r in first]]                         # a drawing over a frame an earlier repair changed
    out[0][2][3] = red
    trial = [r[:] for r in out[0]]
    trial[2][3] = green
    was = rs._take(out, 0, trial, [[2, 3]])
    case("a repair saves what the frame held, an earlier repair's pixel too", was == [red] and out[0] is trial,
         was)
    calls = []
    with patch.object(rs, "_undo", side_effect=lambda o, u, r: calls.append("undo")), \
            patch.object(rs, "close_gaps", side_effect=lambda *a, **k: calls.append("close") or []):
        rs.repair(broken, spec, gaps=True)
    case("the outline is closed after the undoing, not before", calls and calls[0] == "undo" and set(calls[1:]) == {
        "close"}, calls)

    with tempfile.TemporaryDirectory() as d:
        strip = os.path.join(d, "idle.png")
        st._strip(broken, strip)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = rs.main([strip, "--frame", "32", "--fps", "10", "--eye", st.EYE, "--out", d, "--name", "face"])
            usage = rs.main([strip, "--frame", "32", "--out", d, "--name", "idle", "--repaired-name"])
            bad = [rs.main([strip, "--frame", "32", "--out", d] + extra) for extra in (
                ["--fps", "0"], ["--fps", "nan"], ["--frames", "10"], ["--name", "a/b"])]
        files = [os.path.join(d, f"face_{t}") for t in ("repaired.png", "repair.json", "repair.png")]
        with open(files[1], encoding="utf-8") as fh:
            logged = json.load(fh)
        again = pac.load(files[0], frame=32)
        case("the command line writes the strip, the log and the picture", code == 0 and all(
            os.path.isfile(f) for f in files) and again == truth and len(logged["repairs"]) == 2, code)
        case("an unknown option is a usage error", usage == 2, usage)
        flat = os.path.join(d, "flat.png")                # the same strip on a flat ground, and named by --key
        with Image.open(strip) as im:
            ground = Image.new("RGBA", im.size, (1, 2, 3, 255))
            ground.alpha_composite(im.convert("RGBA"))
            ground.convert("RGB").save(flat)
        base, err = [flat, "--frame", "32", "--fps", "10", "--eye", st.EYE, "--out", d, "--name", "flat"], io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            opaque, keyed = rs.main(base), rs.main(base + ["--key", "#010203"])
        case("a strip with no transparent pixel is refused, not called clean", opaque == 2 and keyed == 0
             and "no transparent pixel" in err.getvalue()
             and pac.load(os.path.join(d, "flat_repaired.png"), frame=32) == truth, (opaque, keyed, err.getvalue()))
        case("--fps 0 or nan, --frame with --frames, a path as --name: usage errors", bad == [2] * 4, bad)
        folder = os.path.join(d, "walk")
        os.mkdir(folder)
        paths = [os.path.join(folder, f"{i:02}.png") for i in range(len(broken))]
        paths[-1] = os.path.join(folder, "walk_repaired.png")
        for f, path in zip(broken, paths):
            st._strip([f], path)
        args = [folder, "--fps", "10", "--eye", st.EYE, "--out", folder]
        repaired = os.path.join(folder, "anim-repairs", "walk_repaired.png")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            codes = [rs.main(args), rs.main(args)]
            with patch.object(rs, "_before_after", side_effect=OSError("disk full")):
                failed = rs.main(args + ["--name", "another"])
        case("repeat repairs never include or overwrite source frames", codes == [0, 0]
             and pac.load(folder) == broken and pac.load(repaired, frame=32) == truth, codes)
        case("a failed preview does not publish the strip", failed == 2 and not os.path.exists(
            os.path.join(folder, "anim-repairs", "another_repaired.png")), failed)
    print("selftest:", "all hold" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
