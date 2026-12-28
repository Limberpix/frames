#!/usr/bin/env python3
"""What the check does with each kind of change an image model makes to a kept feature: a detection matrix over
the two generated sheets in examples/generated, run along fix_sheet.py's route (as tests/ci_cases.py does).

    python -I tests/loss_matrix.py

Each kept feature is changed in chosen frames in one way at a time. Each kind of change has a truth:
  lost       the feature is gone from its place: the keep check must name those frames, and the repair bring it back
  added      a second copy of a mark beside it (a third eye, a doubled mouth): some fault must name those frames,
             and the repair take the copy off
  redrawn    only drawn another way: no frame may be named
  unjudged   whether it is lost is for a person to say first (half of it gone, a mark turned, shrunk to a third or
             to a pixel, grown three times): what the check does is printed, and pinned only so a change to it is
             seen
For each kind and sheet: the frames changed, of them named, frames named that were not changed, and for a loss or
an addition the frames repaired. The table gives each kind's share named over both sheets with its 95 % Wilson
interval. The frames of one sheet share its model's habits, so the interval is narrower than the evidence: it counts
frames, and there are two sheets.

Pins are today's counts: for a loss or an addition one frame fewer named or repaired fails, and one more frame named
outside the change fails; for a redrawn or unjudged change, any change of count fails, as it moves the verdict
either way. A count past the pin in the good direction is printed, to raise the pin with the change and say why in
the changelog. Exit 0 when every pin holds, 1 when one does not.
"""
import copy
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ci_cases as cc  # noqa: E402
import known_losses as kl  # noqa: E402

pac, rs = cc.pac, cc.rs
MIN_SHAPE = 3                     # px: a mark smaller than this has no shape to turn, halve or shrink


def _figure(frame):
    pts = [(y, x) for y, r in enumerate(frame) for x, c in enumerate(r) if c is not None]
    ys = [p[0] for p in pts]
    return set(pts), (sum(ys) / len(ys), sum(p[1] for p in pts) / len(pts)), max(ys) - min(ys) + 1


def _centre(pixels):
    return sum(p[0] for p in pixels) / len(pixels), sum(p[1] for p in pixels) / len(pixels)


def _paint(frame, mark, moves):
    """Paint the mark's place with its patch's colour, then each (source pixel -> new pixel) in the source's colour.
    False, leaving the frame as it was, if a new pixel falls off the figure."""
    own = [tuple(q) for q in mark["pixels"]]
    body, _, _ = _figure(frame)
    if not moves or any(q not in body for _, q in moves):
        return False
    colours = {q: frame[q[0]][q[1]] for q in own}
    fill = cc._fill(frame, set(own))
    for y, x in own:
        frame[y][x] = fill
    for src, (y, x) in moves:
        frame[y][x] = colours[src]
    return True


def _from_root(frame, own):
    """Each of a part's pixels by its steps within the part from where the part meets the rest of the figure."""
    body, inside = _figure(frame)[0], set(own)
    step = {q: 0 for q in own if any((q[0] + a, q[1] + b) in body - inside
                                     for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    todo = list(step)
    while todo:
        y, x = todo.pop(0)
        for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if q in inside and q not in step:
                step[q] = step[(y, x)] + 1
                todo.append(q)
    return step


def keep_share(share):
    """Erase all of the feature but this share of it: a mark keeps the pixels nearest its middle (an eye shrunk), a
    part those nearest where it meets the figure (a limb cut short: its tip gone); the rest becomes its patch's
    colour, or air for a part."""
    def change(frame, mark):
        own = [tuple(q) for q in mark["pixels"]]
        keep = max(1, round(len(own) * share))
        if keep >= len(own):
            return False
        if mark.get("part"):
            step = _from_root(frame, [q for q in own if frame[q[0]][q[1]] is not None])
            if not step:
                return False
            far = max(step.values()) + 1
            gone = sorted(own, key=lambda q: step.get(q, far))[keep:]
            for y, x in gone:
                frame[y][x] = None
            return True
        mid = _centre(own)
        gone = sorted(own, key=lambda q: math.dist(q, mid))[keep:]
        fill = cc._fill(frame, set(own))
        for y, x in gone:
            frame[y][x] = fill
        return True
    return change


def _offsets(frame, mark, far):
    own = [tuple(q) for q in mark["pixels"]]
    h = _figure(frame)[2]
    w = max(q[1] for q in own) - min(q[1] for q in own) + 1
    ht = max(q[0] for q in own) - min(q[0] for q in own) + 1
    if far:
        d = max(3, round(h / 4))
        return [(0, d), (0, -d), (d, 0), (-d, 0)]
    return [(0, w + 1), (0, -w - 1), (ht + 1, 0), (-ht - 1, 0)]


def moved_far(frame, mark):
    """The mark drawn a quarter of the figure's height away (the eye on the cheek), its place painted over."""
    own = [tuple(q) for q in mark["pixels"]]
    for dy, dx in _offsets(frame, mark, True):
        if _paint(frame, mark, [(q, (q[0] + dy, q[1] + dx)) for q in own]):
            return True
    return False


def copied_beside(frame, mark):
    """A second copy of the mark a pixel past its own edge (a third eye, a doubled mouth); the mark stays."""
    own = [tuple(q) for q in mark["pixels"]]
    body = _figure(frame)[0]
    ring = {(y + a, x + b) for y, x in own for a in (-1, 0, 1) for b in (-1, 0, 1)}
    for dy, dx in _offsets(frame, mark, False):
        new = [(y + dy, x + dx) for y, x in own]
        if all(q in body and q not in ring for q in new):
            for (y, x), (ny, nx) in zip(own, new):
                frame[ny][nx] = frame[y][x]
            return True
    return False


def turned(frame, mark):
    """The mark turned a quarter round its middle (a mouth's line stood on end)."""
    own = [tuple(q) for q in mark["pixels"]]
    cy, cx = _centre(own)
    moves = [(q, (round(cy + (q[1] - cx)), round(cx - (q[0] - cy)))) for q in own]
    if {m[1] for m in moves} == set(own):
        return False
    return _paint(frame, mark, moves)


def grown(frame, mark):
    """The mark drawn three times as big round its middle."""
    own = [tuple(q) for q in mark["pixels"]]
    cy, cx = _centre(own)
    moves = [(q, (round(cy + 3 * (q[0] - cy)) + a, round(cx + 3 * (q[1] - cx)) + b))
             for q in own for a in (-1, 0, 1) for b in (-1, 0, 1)]
    return _paint(frame, mark, moves)


def _ok(change):
    def wrapped(frame, mark):
        change(frame, mark)
        return True
    return wrapped


# name, truth, change, which features (marks of at least px, or parts too), which frames
KINDS = [
    ("erased", "lost", _ok(kl.erase), ("mark", "part"), 1, "spread"),
    ("recoloured far", "lost", _ok(cc.recoloured_far), ("mark",), 1, "spread"),
    ("erased at the loop's seam", "lost", _ok(kl.erase), ("mark", "part"), 1, "seam"),
    ("erased three frames running", "lost", _ok(kl.erase), ("mark", "part"), 1, "run"),
    ("a limb cut short (a third left)", "lost", keep_share(1 / 3), ("part",), 1, "spread"),
    ("moved a quarter of the height", "lost", moved_far, ("mark",), 1, "spread"),
    ("copied beside itself", "added", copied_beside, ("mark",), 1, "spread"),
    ("recoloured near", "redrawn", _ok(cc.recoloured_near), ("mark",), cc.REDRAWN_PX, "spread"),
    ("a pixel lower", "redrawn", _ok(cc.lower), ("mark",), cc.REDRAWN_PX, "spread"),
    ("twice as wide", "redrawn", _ok(cc.wider), ("mark",), cc.REDRAWN_PX, "spread"),
    ("half erased", "unjudged", keep_share(1 / 2), ("mark", "part"), MIN_SHAPE, "spread"),
    ("shrunk to a third", "unjudged", keep_share(1 / 3), ("mark",), MIN_SHAPE, "spread"),
    ("turned a quarter", "unjudged", turned, ("mark",), MIN_SHAPE, "spread"),
    ("shrunk to a pixel", "unjudged", keep_share(0), ("mark",), MIN_SHAPE, "spread"),
    ("grown three times", "unjudged", grown, ("mark",), 2, "spread"),
]


def frames_for(how, blink, n):
    """An eye may blink: gone in separate frames, or two running, it is not lost, so it is changed in three
    separate frames, or three running."""
    if how == "seam":
        return (n - 2, n - 1, 0) if blink else (n - 1, 0)
    if how == "run":
        return (3, 4, 5)
    return (1, 4, 7) if blink else (2, 9)


def by_rule(lines, frames):
    out = {}
    for line in lines:
        rule = line.split(":")[0]
        out.setdefault(rule, set()).update(pac.fault_frames([line], {"idle": frames}).get("idle", set()))
    return out


def run_sheet(name, eye, eye_at, folder):
    """{kind: [cases, frames changed, named, named outside, repaired]} for one sheet, or an error string."""
    got = cc.prepared(name, eye, eye_at, folder)
    if isinstance(got, int):
        return f"{name}: fix_sheet.py --features exited {got}"
    frames, keep, kw = got
    spec, probe = pac.Spec(**kw, keep=keep), pac.Spec(**kw)
    lines = pac.check({"idle": frames}, spec)
    clean_keep, clean_rules = cc.keep_faults(lines, frames), by_rule(lines, frames)
    read = {f["id"]: f for f in pac.read_keep(keep)["features"]}
    tally = {k[0]: [0, 0, 0, 0, 0] for k in KINDS}
    for f in keep["features"]:
        if not f["keep"] or f["kind"] not in ("mark", "part"):
            continue
        where = [kl.locate(fr, read[f["id"]], keep["anchor"], probe) for fr in frames]
        unread = {k for k, w in enumerate(where) if w is None}
        before = cc.keep_faults(lines, frames, f["id"])
        for kind, truth, change, kinds, least, how in KINDS:
            if f["kind"] not in kinds or (f["kind"] == "mark" and f["px"] < least):
                continue
            pattern = set(frames_for(how, f["blink"], len(frames)))
            if pattern & (unread | before):
                continue                                  # the feature not read there before it is changed
            broken = copy.deepcopy(frames)
            if not all(change(broken[k], where[k]) for k in sorted(pattern)):
                continue                                  # no room on this figure for the change
            out = pac.check({"idle": broken}, spec)
            if truth == "added":
                rules = by_rule(out, broken)
                named = set().union(*[s - clean_rules.get(r, set()) for r, s in rules.items()] or [set()])
            else:
                named = cc.keep_faults(out, broken, f["id"]) - clean_keep
            named -= unread - pattern
            t = tally[kind]
            t[0] += 1
            t[1] += len(pattern)
            t[2] += len(named & pattern)
            t[3] += len(named - pattern)
            if truth in ("lost", "added") and named & pattern:
                fixed, _ = rs.repair(broken, spec)
                after = pac.check({"idle": fixed}, spec)
                if truth == "added":
                    still = set().union(*[s - clean_rules.get(r, set()) for r, s in by_rule(after, fixed).items()]
                                        or [set()])
                else:
                    still = cc.keep_faults(after, fixed, f["id"])
                again = (named & pattern) - still
                t[4] += sum(truth == "added" or cc.back(fixed[k], frames[k], where[k]) for k in again)
    return tally


def wilson(k, n, z=1.96):
    if not n:
        return 0.0, 1.0
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, mid - half), min(1.0, mid + half)


# (sheet, kind): (frames changed, named, named outside, repaired), today's counts. A row named 0 of a loss or an
# addition is a rule the check lacks: a limb cut short to a third and a mark copied beside itself go unnamed.
PINS = {
    ("boy", "erased"): (14, 14, 0, 14),
    ("boy", "recoloured far"): (6, 6, 0, 6),
    ("boy", "erased at the loop's seam"): (14, 14, 0, 14),
    ("boy", "erased three frames running"): (18, 17, 0, 17),
    ("boy", "a limb cut short (a third left)"): (8, 8, 0, 8),
    ("boy", "moved a quarter of the height"): (6, 6, 0, 6),
    ("boy", "copied beside itself"): (6, 5, 0, 5),
    ("boy", "recoloured near"): (6, 0, 0, 0),
    ("boy", "a pixel lower"): (6, 0, 0, 0),
    ("boy", "twice as wide"): (6, 0, 0, 0),
    ("boy", "half erased"): (14, 6, 0, 0),
    ("boy", "shrunk to a third"): (6, 0, 0, 0),
    ("boy", "turned a quarter"): (6, 0, 0, 0),
    ("boy", "shrunk to a pixel"): (6, 0, 0, 0),
    ("boy", "grown three times"): (3, 3, 0, 0),
    ("blob", "erased"): (10, 10, 0, 9),
    ("blob", "recoloured far"): (10, 10, 0, 10),
    ("blob", "erased at the loop's seam"): (10, 10, 0, 10),
    ("blob", "erased three frames running"): (6, 6, 0, 6),
    ("blob", "a limb cut short (a third left)"): (0, 0, 0, 0),
    ("blob", "moved a quarter of the height"): (10, 10, 0, 9),
    ("blob", "copied beside itself"): (10, 4, 0, 4),
    ("blob", "recoloured near"): (6, 0, 0, 0),
    ("blob", "a pixel lower"): (6, 0, 0, 0),
    ("blob", "twice as wide"): (6, 0, 0, 0),
    ("blob", "half erased"): (6, 0, 0, 0),
    ("blob", "shrunk to a third"): (6, 1, 0, 0),
    ("blob", "turned a quarter"): (0, 0, 0, 0),
    ("blob", "shrunk to a pixel"): (6, 1, 0, 0),    # an eye left as a speck beside the other, open
    ("blob", "grown three times"): (3, 3, 0, 0),
}


def check_pins(name, tally, errors):
    truths = {k[0]: k[1] for k in KINDS}
    for kind, (cases, due, named, extra, repaired) in tally.items():
        pin = PINS.get((name, kind))
        if pin is None:
            errors.append(f"{name}: no pin for {kind} ({due}, {named}, {extra}, {repaired})")
            continue
        p_due, p_named, p_extra, p_rep = pin
        if due != p_due:
            errors.append(f"{name}: {kind}: {due} frames changed, pinned {p_due} (the keep list or the changes moved)")
            continue
        if truths[kind] in ("lost", "added"):
            for what, have, want in (("named", named, p_named), ("repaired", repaired, p_rep)):
                if have < want:
                    errors.append(f"{name}: {kind}: {have} of {due} {what}, pinned {want}")
                elif have > want:
                    print(f"{name}: {kind}: {have} of {due} {what}, more than the pinned {want}: raise the pin")
            if extra > p_extra:
                errors.append(f"{name}: {kind}: {extra} frames named that were not changed, pinned {p_extra}")
            elif extra < p_extra:
                print(f"{name}: {kind}: {extra} frames named that were not changed, fewer than the pinned {p_extra}")
        elif (named, extra) != (p_named, p_extra):
            errors.append(f"{name}: {kind} ({truths[kind]}): {named} named and {extra} outside, pinned "
                          f"{p_named} and {p_extra}")


def main():
    errors, totals = [], {k[0]: [0, 0, 0, 0, 0] for k in KINDS}
    with tempfile.TemporaryDirectory() as folder:
        for name, eye, eye_at, _, _ in cc.SHEETS:
            tally = run_sheet(name, eye, eye_at, folder)
            if isinstance(tally, str):
                errors.append(tally)
                continue
            print(f"{name}: " + "; ".join(f"{k} {t[2]}/{t[1]} (+{t[3]}, repaired {t[4]})" for k, t in tally.items()))
            check_pins(name, tally, errors)
            for k, t in tally.items():
                totals[k] = [a + b for a, b in zip(totals[k], t)]
    print()
    print(f"{'change':32} {'truth':9} {'cases':>5} {'named':>9} {'95 % interval':>15} {'outside':>7} {'repaired':>9}")
    for kind, truth, *_ in KINDS:
        cases, due, named, extra, repaired = totals[kind]
        lo, hi = wilson(named, due)
        rep = f"{repaired}/{named}" if truth in ("lost", "added") else ""
        print(f"{kind:32} {truth:9} {cases:>5} {f'{named}/{due}':>9} {f'{lo:.0%}-{hi:.0%}':>15} {extra:>7} {rep:>9}")
    for e in errors:
        print("FAIL", e)
    print("loss_matrix:", "all hold" if not errors else f"{len(errors)} failed")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
