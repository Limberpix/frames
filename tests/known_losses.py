"""Known losses on real generated frames: in a strip prepared from an image model's sheet (prepare_sheet.py), a mark
of frame 0 is erased (painted over with the colour around it) in chosen frames where the keep check finds it. The
check must name exactly those frames, and the repair must put the mark back where it was. The sheet's own model
noise stays real; only the loss is made, so the answer is known.

    python tests/known_losses.py STRIP.png FRAME_W [FPS] [--ref DRAWING.png --eye "#rrggbb" [--eye-at X,Y]]

For each mark of frame 0 the keep check finds in most frames (with --ref: each feature the keep list keeps off the
approved drawing, brought onto the strip's palette when painted, with the eye colour likewise, and all of them
judged at once, as fix_sheet.py runs it), and each drop pattern:
  vote   lostmark alone (no keep list): frames named for that mark against the frames erased
  keep   a keep list holding that mark alone: frames named against the frames erased
  repair repair_sheet with that keep list: the erased frames the keep check finds the mark in again, the overlap
         of the drawn pixels with the erased ones, and whether the other frames stayed as they were
Frames where the keep check already misses the mark are left out of the counts.
"""
import copy
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, "..", "skills", "pixel-anim-check")
sys.path.insert(0, SKILL)
import pixel_anim_check as pac  # noqa: E402
import fix_sheet as fs  # noqa: E402
import numpy as np  # noqa: E402
import prepare_sheet as ps  # noqa: E402
import repair_sheet as rs  # noqa: E402
from PIL import Image  # noqa: E402

PATTERNS = [(2,), (2, 5), (1, 4, 6), (0,), (3, 4)]


def frame_marks(frame, spec):
    keys = {}
    (a,), ink = pac._arrays([frame], spec, keys)
    ink |= {c for col, c in keys.items() if spec.is_ink(col)}
    rgbs = {c: spec.rgb(col) for col, c in keys.items()}
    eye = pac._eye_tones(spec, keys)
    lut = np.full((len(keys) + 1, 3), -999, int)
    for c, rgb in rgbs.items():
        lut[c] = rgb[:3]
    return pac._pose_marks(a, ink, rgbs, eye, None), a, lut


def locate(frame, feature, anchor, spec):
    """The frame's mark standing for feature (as kept() finds it: its place by _kept_place), or None."""
    marks, a, lut = frame_marks(frame, spec)
    rows = [y for y, r in enumerate(a) if r.any()]
    pr, pc = pac._anchor(a)
    cy, cx, reach = pac._kept_place(lut[a], a > 0, feature, pr - anchor[0], pc - anchor[1], rows[-1] - rows[0] + 1)
    if feature["kind"] == "part":                         # a limb: its pixels where the check puts it, if it shows
        t, l, b, r = feature["box"]
        oy, ox = round(cy - (t + b) / 2), round(cx - (l + r) / 2)
        if pac._part_shows(lut[a], a > 0, feature, oy, ox) < pac.PART_HAVE:
            return None
        cells = [(int(y) + oy, int(x) + ox) for y, x in feature["cells"]]
        return {"part": True, "pixels": [(y, x) for y, x in cells if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]]}
    want = (cy, cx)
    near = [m for m in marks if math.dist(m["centre"], want) <= reach
            and feature.get("part", feature["px"]) / 3 <= m["px"] <= 3 * feature["px"]]
    return min(near, key=lambda m: math.dist(m["centre"], want)) if near else None


def erase(frame, mark):
    """Paint the mark's pixels with the commonest colour of the pixels around it; a part's own pixels (where the
    check puts it) with air, and nothing round them: a ring a pixel wide would also take what the part touches (the
    body it hangs from), more than the part lost."""
    if mark.get("part"):
        for y, x in mark["pixels"]:
            if 0 <= y < len(frame) and 0 <= x < len(frame[0]):
                frame[y][x] = None
        return
    own = set(mark["pixels"])
    ring = [frame[y + dy][x + dx] for y, x in mark["pixels"] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
            if (y + dy, x + dx) not in own and 0 <= y + dy < len(frame) and 0 <= x + dx < len(frame[0])
            and frame[y + dy][x + dx] is not None]
    fill = max(set(ring), key=ring.count)
    for y, x in mark["pixels"]:
        frame[y][x] = fill


def named(faults, rule, near=None, feature=None):
    out = set()
    for f in faults:
        if f["rule"] != rule or (feature is not None and f.get("feature") != feature):
            continue
        if near is not None and f.get("row") is not None and math.dist((f["row"], f["column"]), near) > 6:
            continue
        out |= set(f["frames"])
    return out


def option(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def measure(strip, fw, fps=8, ref=None, eye=None, eye_at=None, say=print):
    """{"cases", "vote": (found, extra, missed), "keep": (found, extra, missed), "repair": (held, erased),
    "untouched"} for one strip, printing each case through say."""
    frames = pac.load(strip, frame=fw)
    if ref:
        with Image.open(strip) as im:
            px = np.array(im.convert("RGBA"))
        with Image.open(ref) as im:
            drawing = np.array(im.convert("RGBA"))
        painted = len(np.unique(drawing[drawing[..., 3] >= 128][:, :3], axis=0)) > ps.REF_COLOURS
        if painted:
            drawing = fs.on_palette(drawing, px)[0]
        if eye and painted:
            pal = np.unique(px[px[..., 3] >= 128][:, :3], axis=0)
            given = np.array(pac.hexrgb(pac.hexcol(eye)), np.int64).reshape(1, 1, 3)
            eye = "#%02x%02x%02x" % tuple(int(v) for v in pal[ps._snap(given, pal)[0, 0]])
        drawing = [[None if q[3] < 128 else "#%02x%02x%02x" % tuple(int(v) for v in q[:3]) for q in r]
                   for r in drawing]
    spec = pac.Spec(fps=fps, style="redrawn", eye=eye, eye_at=eye_at)
    cand = pac.features(drawing if ref else frames[0], spec, {"idle": frames} if ref else None)
    anchor = cand["anchor"]
    if ref:                                               # the keep list as fix_sheet proposes it, judged at once
        listed = [dict(f, name=f"mark {f['id']}") for f in cand["features"] if f["keep"]]
        say(f"kept off the drawing ({cand['ticked']}): "
              f"{[(f['id'], f['box'], f['px'], f['colour']) for f in listed]}")
    else:
        listed = [dict(f, keep=True, name=f"mark {f['id']}") for f in cand["features"] if f["kind"] == "mark"]
    rows = []
    for f in listed:
        keep = dict(cand, features=listed if ref else [f], transient=[])
        kspec = pac.Spec(fps=fps, style="redrawn", keep=keep, eye=eye, eye_at=eye_at)
        read = pac.read_keep(dict(cand, features=[f]))["features"][0]   # its surroundings as kept() reads them
        where = [locate(fr, read, anchor, spec) for fr in frames]
        base_keep = named(pac.findings({"idle": frames}, kspec)["faults"], "keep", feature=f["id"])
        base_vote = named(pac.findings({"idle": frames}, spec)["faults"], "lostmark", tuple(f["box"][:2]))
        base = base_keep | {k for k, m in enumerate(where) if m is None}
        if len(base) > len(frames) // 2:                  # not a feature the frames hold
            continue
        for pattern in PATTERNS:
            if max(pattern) >= len(frames) or set(pattern) & base:
                continue
            broken = copy.deepcopy(frames)
            for k in pattern:
                erase(broken[k], where[k])
            truth = set(pattern)
            runs = sum(1 for k in pattern if (k - 1) % len(frames) not in pattern)
            if f["blink"] and runs < pac.LOST_RUNS:       # the eye gone once or twice a loop is a blink
                truth = set()
            vote = named(pac.findings({"idle": broken}, spec)["faults"], "lostmark", tuple(f["box"][:2]))
            keepf = named(pac.findings({"idle": broken}, kspec)["faults"], "keep", feature=f["id"])
            out, log = rs.repair(broken, kspec)
            still = named(pac.findings({"idle": out}, kspec)["faults"], "keep", feature=f["id"]) & set(pattern)
            back = []
            for k in pattern:                             # where the drawing went, against the erased mark
                drawn = {tuple(p) for r in log["repairs"] if r["frame"] == k for p in r["pixels"]}
                was = set(map(tuple, where[k]["pixels"]))
                back.append(len(drawn & was) / len(drawn | was) if drawn | was else 0.0)
            others = all(out[k] == broken[k] for k in range(len(frames)) if k not in set(pattern) | base)
            rows.append((f["id"], f["px"], pattern, sorted(vote - base_vote), sorted(keepf - base_keep),
                         round(sum(back) / len(back), 2), others, sorted(base), sorted(still), truth))
    name = os.path.basename(strip)
    say(f"{name}: {len(rows)} cases from {len({r[0] for r in rows})} marks (frames already missing a mark left out)")
    hit = {"vote": [0, 0, 0], "keep": [0, 0, 0]}
    for mid, px, pattern, vote, keepf, back, others, base, still, truth in rows:
        for key, got in (("vote", set(vote)), ("keep", set(keepf))):
            want = truth if key == "keep" else set(pattern)
            hit[key][0] += len(got & want)
            hit[key][1] += len(got - want)
            hit[key][2] += len(want - got)
        blink = "" if truth else " (a blink: none due)"
        say(f"  mark {mid} ({px} px, already missing {base}) erased {list(pattern)}{blink}: vote {vote} keep {keepf} "
              f"repaired: overlap {back:.0%}, still missing {still}"
              f"{'' if others else ' OTHER FRAMES CHANGED'}")
    for key, (tp, fp, fn) in hit.items():
        say(f"  {key}: {tp} found, {fp} extra, {fn} missed")
    due = [r for r in rows if r[9]]                       # a blink asks for no repair
    reps = [r[5] for r in due]
    erased = sum(len(r[2]) for r in due)
    left = sum(len(r[8]) for r in due)
    if reps:
        say(f"  repair: {erased - left} of {erased} erased frames hold the mark again by the keep check; "
            f"drawn where it was: mean overlap {sum(reps) / len(reps):.0%}; other frames untouched: "
            f"{all(r[6] for r in due)}")
    return {"cases": len(rows), "vote": tuple(hit["vote"]), "keep": tuple(hit["keep"]),
            "repair": (erased - left, erased), "untouched": all(r[6] for r in rows)}


def main():
    strip, fw = sys.argv[1], int(sys.argv[2])
    fps = float(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 8
    eye_at = option("--eye-at")
    measure(strip, fw, fps, option("--ref"), option("--eye"),
            tuple(int(v) for v in eye_at.split(",")) if eye_at else None)


if __name__ == "__main__":
    main()
