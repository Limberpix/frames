"""Known losses on the two generated sheets in examples/generated, run by CI: what the tools find and repair on frames
an image model drew, pinned so that a change that finds less, names a frame it should not, or repairs less fails. Each
kept feature is changed in chosen frames the ways a model redraws one: lost (erased, or recoloured far off its
colour), which must be found and repaired, and only redrawn (a near tone, a pixel lower, twice as wide), which must
pass.

    python -I tests/ci_cases.py

For each sheet, along the route fix_sheet.py runs (prepare, the keep list off the drawing with the eye's colour):
  clean   the check on the prepared strip names exactly the faults pinned below (the blob's: its feet spreading as
          it squashes; its deepest squash draws the head's highlight bigger and on the head's edge, which is read
          there; the boy's: none)
  lost    each kept feature erased, and each kept mark recoloured far (the plain colour farthest from its own and
          its patch's), in chosen frames (3 separate frames for an eye, which may blink twice; 2 and 9 for the
          rest): the check names no frame that was not changed (nor read before), and at least the pinned count of
          those that were, of exactly the pinned number changed
  repair  repair_sheet.py on each such strip leaves the frames it was not asked to touch as they were, and the
          check after it finds the feature again, and it is there to see (back), in at least the pinned count of
          the frames it named
  redrawn each kept mark of REDRAWN_PX or more recoloured 30 a channel farther from its patch, drawn a pixel lower,
          or drawn twice as wide in those frames: the check names none of them. A 1-2 px speck a pixel lower touches
          what is beside it (the blob's highlight joins its eye) and is another mark, so it is left out
The pins are today's counts, not shares: one frame fewer found or repaired fails. A change that finds or repairs
more says so in the output; raise the pin with it and say why in the changelog.
Exit 0 when every pin holds, 1 when one does not.
"""
import contextlib
import copy
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "skills", "pixel-anim-check"))
sys.path.insert(0, HERE)
import fix_sheet as fs  # noqa: E402
import known_losses as kl  # noqa: E402
import pixel_anim_check as pac  # noqa: E402
import repair_sheet as rs  # noqa: E402
from PIL import Image  # noqa: E402

SHEETS = [  # name, eye colour, the eye's place on the drawing, the faults a clean run names, and per kind of loss
    #           (frames changed, of them found, repaired)
    ("boy", "#2b1e34", "23,20", set(), {"erased": (14, 14, 14), "recoloured far": (6, 6, 6)}),
    ("blob", "#222640", "4,7", {("planted", (2, 3, 4))}, {"erased": (10, 10, 9), "recoloured far": (10, 10, 10)}),
]
REDRAWN_PX = 3
BACK = 0.5                                                # a mark is back when this share of its pixels is (back)


def keep_faults(lines, frames, feature=None):
    """{frame} the check names for a kept feature (or any keep fault)."""
    out = set()
    for line in lines:
        if line.startswith("keep:") and (feature is None or f"'feature {feature}'" in line):
            out |= pac.fault_frames([line], {"idle": frames}).get("idle", set())
    return out


def back(fixed, clean, mark):
    """Whether a repaired frame shows the mark again where the untouched frame drew it: BACK of its pixels, within 1 px,
    in a colour under MARK_CONTRAST off the untouched frame's. The check's own word is not enough: until 0.1.45 the
    repair drew an eye and then painted it over as a piece added, and the check let the bare face pass as a blink."""
    H, W = len(fixed), len(fixed[0])
    at = [(y, x) for y, x in mark["pixels"] if clean[y][x] is not None]   # a part's place holds air at its edge
    rgb = [_rgb(clean[y][x]) for y, x in at]
    near = [any(fixed[v][u] is not None and max(abs(a - b) for a, b in zip(_rgb(fixed[v][u]), want)) < pac.MARK_CONTRAST
                for v in range(max(0, y - 1), min(H, y + 2)) for u in range(max(0, x - 1), min(W, x + 2)))
            for (y, x), want in zip(at, rgb)]
    return sum(near) >= BACK * len(near)


def _rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in rgb)


def _fill(frame, own):
    """The commonest colour round a mark's pixels."""
    ring = [frame[y + a][x + b] for y, x in own for a in (-1, 0, 1) for b in (-1, 0, 1) if (y + a, x + b) not in own
            and 0 <= y + a < len(frame) and 0 <= x + b < len(frame[0]) and frame[y + a][x + b] is not None]
    return max(set(ring), key=ring.count)


def recoloured_far(frame, mark):
    """The mark in the plain colour farthest from both its own and its patch's (a mouth a model turned green)."""
    own = {tuple(q) for q in mark["pixels"]}
    fill, was = _rgb(_fill(frame, own)), _rgb(frame[mark["pixels"][0][0]][mark["pixels"][0][1]])
    new = max(((255, 0, 255), (0, 255, 255), (255, 255, 0), (0, 255, 0), (255, 0, 0), (0, 0, 255)),
              key=lambda c: min(pac._contrast(c, fill), pac._contrast(c, was)))
    for y, x in own:
        frame[y][x] = _hex(new)


def recoloured_near(frame, mark):
    """Each of the mark's pixels 30 a channel farther from its patch's colour (a mouth in another brown)."""
    own = {tuple(q) for q in mark["pixels"]}
    fill = _rgb(_fill(frame, own))
    for y, x in own:
        frame[y][x] = _hex([v + (30 if v >= f else -30) for v, f in zip(_rgb(frame[y][x]), fill)])


def lower(frame, mark):
    """The mark drawn a pixel lower, its old place painted over with its patch's colour. A row of it on the frame's
    foot has no row below: it is painted over only."""
    own = [tuple(q) for q in mark["pixels"]]
    fill, colours = _fill(frame, set(own)), {q: frame[q[0]][q[1]] for q in own}
    for y, x in own:
        frame[y][x] = fill
    for (y, x), c in colours.items():
        if y + 1 < len(frame):
            frame[y + 1][x] = c


def wider(frame, mark):
    """Each of the mark's pixels drawn on its right too, inside the figure: the mark twice as wide."""
    for y, x in [tuple(q) for q in mark["pixels"]]:
        if x + 1 < len(frame[0]) and frame[y][x + 1] is not None:
            frame[y][x + 1] = frame[y][x]


LOST = {"erased": kl.erase, "recoloured far": recoloured_far}
REDRAWN = {"recoloured near": recoloured_near, "a pixel lower": lower, "twice as wide": wider}


def prepared(name, eye, eye_at, folder):
    """The sheet along fix_sheet.py's route: (frames, keep list, check options without the list), or the exit code
    fix_sheet.py gave."""
    sheet = os.path.join(ROOT, "examples", "generated", f"{name}_sheet.png")
    drawing = os.path.join(ROOT, "examples", "generated", f"{name}_drawing.png")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        code = fs.main([sheet, "--ref", drawing, "--features", "--eye", eye, "--eye-at", eye_at, "--out", folder,
                        "--name", name])
    if code:
        return code
    with open(os.path.join(folder, f"{name}_prepare.json"), encoding="utf-8") as fh:
        pad = json.load(fh).get("pad", {})
    ref = os.path.join(folder, f"{name}_ref.png") if pad else drawing
    with Image.open(ref) as im:
        width = im.width
    frames = pac.load(os.path.join(folder, f"{name}_strip.png"), frame=width)
    with open(os.path.join(folder, f"{name}_features.json"), encoding="utf-8") as fh:
        keep = json.load(fh)
    x, y = (int(v) for v in eye_at.split(","))
    return frames, keep, dict(fps=8, style="redrawn", eye=eye, eye_at=(x + pad.get("left", 0), y + pad.get("top", 0)))


def run_sheet(name, eye, eye_at, clean_pin, pins, folder):
    got = prepared(name, eye, eye_at, folder)
    if isinstance(got, int):
        return [f"{name}: fix_sheet.py --features exited {got}"]
    frames, keep, kw = got
    spec = pac.Spec(**kw, keep=keep)
    errors = []

    lines = pac.check({"idle": frames}, spec)
    named = {(line.split(":")[0], tuple(sorted(pac.fault_frames([line], {"idle": frames}).get("idle", set()))))
             for line in lines if line.split(":")[0] in ("keep", "planted")}
    if named != clean_pin:
        errors.append(f"{name}: the clean strip names {sorted(named)}, pinned {sorted(clean_pin)}")
    clean_keep = keep_faults(lines, frames)

    probe = pac.Spec(**kw)                                # locate() reads frames without the keep list
    read = {f["id"]: f for f in pac.read_keep(keep)["features"]}
    tally = {kind: [0, 0, 0, 0] for kind in LOST}         # due, found, asked, repaired
    quiet = [0, 0]                                        # redrawn frames, of them named
    for f in keep["features"]:
        if not f["keep"] or f["kind"] not in ("mark", "part"):
            continue
        pattern = (1, 4, 7) if f["blink"] else (2, 9)
        where = [kl.locate(fr, read[f["id"]], keep["anchor"], probe) for fr in frames]
        if any(where[k] is None for k in pattern) or keep_faults(lines, frames, f["id"]) & set(pattern):
            continue                                      # the feature not read there before it is changed
        unread = {k for k, w in enumerate(where) if w is None}   # not read before: an eye's blink allowance spent
        for kind, change in LOST.items():
            if kind != "erased" and f["kind"] != "mark":
                continue
            broken = copy.deepcopy(frames)
            for k in pattern:
                change(broken[k], where[k])
            got = keep_faults(pac.check({"idle": broken}, spec), broken, f["id"])
            extra = got - set(pattern) - clean_keep - unread
            if extra:
                errors.append(f"{name}: feature {f['id']} ({f['kind']}) {kind} in {list(pattern)}, the check also "
                              f"names {sorted(extra)}")
            t = tally[kind]
            t[0] += len(pattern)
            t[1] += len(got & set(pattern))
            out, _ = rs.repair(broken, spec)
            if any(out[k] != broken[k] for k in range(len(frames)) if k not in got | clean_keep):
                errors.append(f"{name}: repairing feature {f['id']} {kind} changed a frame it was not asked to")
            still = keep_faults(pac.check({"idle": out}, spec), out, f["id"])
            t[2] += len(got & set(pattern))
            t[3] += sum(back(out[k], frames[k], where[k]) for k in (got & set(pattern)) - still)
        if f["kind"] != "mark" or f["px"] < REDRAWN_PX:
            continue
        for kind, change in REDRAWN.items():
            broken = copy.deepcopy(frames)
            for k in pattern:
                change(broken[k], where[k])
            got = keep_faults(pac.check({"idle": broken}, spec), broken, f["id"]) - clean_keep - unread
            quiet[0] += len(pattern)
            quiet[1] += len(got)
            if got:
                errors.append(f"{name}: feature {f['id']} only {kind} in {list(pattern)}, the check names "
                              f"{sorted(got)}")
    said = []
    for kind, (due, found, asked, repaired) in tally.items():
        pin_due, pin_found, pin_repaired = pins[kind]
        if due != pin_due:
            errors.append(f"{name}: {due} frames {kind}, pinned {pin_due} (the keep list or the frames chosen changed)")
        if found < pin_found:
            errors.append(f"{name}: the check named {found} of {due} {kind} frames, pinned {pin_found}")
        elif found > pin_found:
            print(f"{name}: the check named {found} of {due} {kind} frames, more than the pinned {pin_found}: "
                  f"raise the pin")
        if repaired < pin_repaired:
            errors.append(f"{name}: the repair brought back {repaired} of {asked} {kind}, pinned {pin_repaired}")
        elif repaired > pin_repaired:
            print(f"{name}: the repair brought back {repaired} of {asked} {kind}, more than the pinned "
                  f"{pin_repaired}: raise the pin")
        said.append(f"{kind} named {found} of {due}, repaired {repaired} of {asked}")
    if not quiet[0]:
        errors.append(f"{name}: no kept mark of {REDRAWN_PX} px or more to redraw")
    said.append(f"redrawn named {quiet[1]} of {quiet[0]}")
    print(f"{name}: clean {sorted(named)}; " + "; ".join(said))
    return errors


def main():
    errors = []
    with tempfile.TemporaryDirectory() as folder:
        for name, eye, eye_at, clean_pin, pins in SHEETS:
            errors += run_sheet(name, eye, eye_at, clean_pin, pins, folder)
    for e in errors:
        print("FAIL", e)
    print("ci_cases:", "all hold" if not errors else f"{len(errors)} failed")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
