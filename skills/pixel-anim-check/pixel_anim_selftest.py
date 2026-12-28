"""The check checked: draws a small walker and a small flier that animate well, checks they pass with no false alarm,
then breaks them on purpose in every way pixel_anim_check knows and checks each break is caught by its own fault.
A new check comes with its own case here.

    python pixel_anim_selftest.py [--verbose] [--sheets DIR]   # --verbose: the numbers behind the clean cases;
                                                               # --sheets: the test creatures as GIFs in DIR"""
import contextlib
from concurrent.futures import ThreadPoolExecutor
import copy
import hashlib
import io
import json
import math
import os
from pathlib import Path
import random
import sys
import tempfile
from unittest.mock import patch

from PIL import Image, ImageSequence

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixel_anim_check as pac                           # noqa: E402


def Spec(**kw):
    """The check's Spec with the motion profile on unless a case says otherwise: most cases judge how the body moves,
    and the default (loss rules alone) has its own cases (motion_profile)."""
    return pac.Spec(**{"motion": True, **kw})


INK, FUR, BELLY, EYE, SHADOW = "#1a1216", "#c8946a", "#e3c09a", "#ffcc33", "#2b2430"
MID = "#d6aa82"                                           # between FUR and BELLY: a sub-pixel in-between tone


def _outline(g):
    h, w = len(g), len(g[0])
    add = [(x, y) for y in range(h) for x in range(w) if g[y][x] is None and any(
        0 <= x + a < w and 0 <= y + b < h and g[y + b][x + a] not in (None, INK)
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in add:
        g[y][x] = INK
    return g


def _disc(g, cx, cy, rx, ry, col, lower=None):
    for y in range(len(g)):
        for x in range(len(g[0])):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                g[y][x] = lower if lower and y > cy else col


def _line(g, x0, y0, x1, y1, col, width=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
        for d in range(width):
            if 0 <= y < len(g) and 0 <= x + d < len(g[0]):
                g[y][x + d] = col


LEG_L, BODY_L, TAIL_L, HEAD_L = "#800000", "#008000", "#000080", "#808000"   # the part strip's flat colours


def _half(v):
    return math.floor(v + 0.5)


def walker_frame(t, kind, bob=True, rise=None, lead=False, cut=False, nudge=0, nods=True, bobs=2, lunge=None,
                 labels=False, band=0):
    """A four-legged walker 34x22 standing on row 20: in the move it walks in place (a planted foot goes back at an
    even pace, a lifted one swings forward), the body rising a pixel as the legs pass under it; the head nods and
    the tail wags in both loops.
    For the cases: rise forces the body's rise (0 or 1, the legs stretching under it); lead paints the fur/belly
    line's row 11 a mid tone (MID), the sub-pixel in-between of a 1-px rise or fall; cut takes the head's front
    column and lowest row off (a snout cut flat, as a redrawn sheet cell may); nudge moves the back planted foot
    that many px forward; nods False holds the head on the body; bobs 1 lifts the body once a loop, not twice;
    lunge (dx, dy) carries the head that far on a neck (a bite); labels draws the part strip instead (each part one
    flat colour, no outline); band raises the body's rear half (columns left of 16) that many px on its own, a torso
    cut into two bands."""
    g = [[None] * 34 for _ in range(22)]
    s = math.sin(2 * math.pi * t)
    up = 1 if bob and kind == "move" and (abs(s) < 0.5 if bobs == 2 else s > 0) else 0
    if rise is not None:
        up = rise
    fur, belly = (BODY_L, BODY_L) if labels else (FUR, BELLY)
    for i, hx in enumerate((10, 13, 18, 21)):            # back pair, front pair; diagonal pairs in step
        dx = lift = 0
        if kind == "move":
            u = (t + (0.25 if i in (0, 3) else 0.75)) % 1
            dx, lift = (2 - 8 * u, 0) if u < 0.5 else (-2 + 8 * (u - 0.5), 1)   # planted: back; lifted: forward
            dx = _half(dx) + (nudge if i == 0 and not lift else 0)
        _line(g, hx, 14 - up, hx + dx, 19 - lift, LEG_L if labels else "#a8744e", 2)
    _disc(g, 15.5, 11.5 - up, 8, 3.6, fur, belly)
    if band:                                              # the rear half drawn again band px higher, rigidly
        for y in range(22):
            for x in range(16):
                if g[y][x] in (fur, belly):
                    g[y][x] = None
        for y in range(22):
            for x in range(16):
                if ((x - 15.5) / 8) ** 2 + ((y + band - 11.5 + up) / 3.6) ** 2 <= 1:
                    g[y][x] = belly if y + band > 11.5 - up else fur
    if lead and not labels:
        for x in range(34):
            if g[11][x] in (FUR, BELLY):
                g[11][x] = MID
    wag = round(2 * math.sin(2 * math.pi * t + 1.0))
    _line(g, 7, 10 - up, 3, 6 + wag - up, TAIL_L if labels else FUR, 2)
    nod = round(math.sin(2 * math.pi * t * (2 if kind == "move" else 1))) if nods else 0
    lx, ly = lunge or (0, 0)
    hc = HEAD_L if labels else FUR
    if lunge:
        for j in range(3):
            _line(g, 21, 9 + j - up, 25 + lx, 7 + j + ly + nod - up, hc)
    hy = 7.5 + nod - up + ly
    head = [(x, y) for y in range(22) for x in range(34) if ((x - 25.5 - lx) / 3.6) ** 2 + ((y - hy) / 3.2) ** 2 <= 1]
    _disc(g, 25.5 + lx, hy, 3.6, 3.2, hc)
    if cut:
        fx, fy = max(x for x, _ in head), max(y for _, y in head)
        for x, y in head:
            if (x == fx or y == fy) and g[y][x] == FUR:
                g[y][x] = None
    g[7 + nod - up + ly][27 + lx] = HEAD_L if labels else EYE
    return g if labels else _outline(g)


def flier_frame(t, kind, shallow=False, hidden=False):
    """A flier 30x24 over its shadow (the bottom row): its wing foreshortened through the beat, the body lifted on
    the downstroke, the head nodding against it.
    For the cases: shallow squeezes the wing only between s 0.4 and 1 about its own lower edge, so its tip never
    passes the shoulder row, and holds the head (the lower half of the bird stays dead, as in a top-only beat whose
    head sits high); hidden draws only the wing's pixels over the body (the rest gone behind it)."""
    g = [[None] * 30 for _ in range(24)]
    s = math.cos(2 * math.pi * t) * (0.6 if kind == "idle" else 1.0)
    if shallow:
        s = 0.7 + 0.3 * math.cos(2 * math.pi * t)
    lift = round(max(0.0, math.sin(2 * math.pi * t)))
    cy = 10 - lift
    _disc(g, 14, cy, 5.5, 3, FUR, BELLY)
    nod = 0 if shallow else round(0.8 * math.sin(2 * math.pi * t + 2.0))
    _disc(g, 20.5, cy - 2 + nod, 2.6, 2.4, FUR)
    g[cy - 2 + nod][21] = EYE
    tip = cy - round(7 * s)
    for x in range(6, 17):                                # the wing: a fan from the shoulder (x 16) to the tip (x 6)
        u = (16 - x) / 10
        top, bot = cy - 1 + round((tip - cy) * u), cy - 1 + round((tip - cy) * u * 0.4)
        if shallow:                                       # squeezed about its own lower edge: that edge stays put
            bot = cy - 1
        for y in range(min(top, bot), max(top, bot) + 1):
            if not hidden or ((x - 14) / 5.5) ** 2 + ((y - cy) / 3) ** 2 <= 1:
                g[y][x] = "#8f6a52"
    g = _outline(g)
    for x in range(10, 20):
        g[23][x] = SHADOW
    return g


def creatures():
    walker = {"idle": [walker_frame(k / 24, "idle") for k in range(24)],
              "move": [walker_frame(k / 16, "move") for k in range(16)]}
    flier = {"idle": [flier_frame(k / 24, "idle") for k in range(24)],
             "move": [flier_frame(k / 16, "move") for k in range(16)]}
    return walker, flier


def broken_move(frames):
    """The walker with one frame knocked four pixels sideways, used by the CLI tests and examples."""
    broken = copy.deepcopy(frames)
    broken[8] = [[None] * 4 + row[:-4] for row in broken[8]]
    return broken


def base_kw(who):
    return dict(eye=EYE) if who == "walker" else dict(eye=EYE, flier=True, shadow={SHADOW})


def run(verbose=False):
    """Every case, one line each; False when any fails. verbose adds the numbers behind the special clean cases."""
    walker, flier = creatures()
    ws = Spec(eye=EYE)
    fs = Spec(eye=EYE, flier=True, shadow={SHADOW})
    ok = True
    for name, loops, spec in (("walker", walker, ws), ("flier", flier, fs)):
        f = pac.check(loops, spec)
        print(f"clean {name:7s} passes{'' if not f else ': NO, FALSE ALARM: ' + '; '.join(f[:3])}")
        ok &= not f
    cases = []

    def speck(L):
        for y in (1, 2):
            for x in (1, 2):
                L["move"][5][y][x] = INK
    cases.append(("apart", "walker", speck))

    def badge(L):                                         # a piece in a colour the walker has not, on one frame
        f = L["idle"][4]
        y0 = next(y for y, r in enumerate(f) if FUR in r) + 2
        x0 = f[y0].index(FUR)
        for y in range(y0, y0 + 2):
            for x in range(x0, x0 + 2):
                if f[y][x] is not None:
                    f[y][x] = "#30c040"
    cases.append(("added", "walker", badge))

    def shrunk(L):                                        # one idle pose drawn at 0.8 of its size, on its feet
        f = L["idle"][6]
        pts = [(y, x) for y, r in enumerate(f) for x, v in enumerate(r) if v is not None]
        y1 = max(y for y, _ in pts)
        cx = sum(x for _, x in pts) / len(pts)
        L["idle"][6] = [[f[round(y1 - (y1 - y) / 0.8)][round(cx + (x - cx) / 0.8)]
                         if 0 <= round(y1 - (y1 - y) / 0.8) < len(f) and 0 <= round(cx + (x - cx) / 0.8) < len(r)
                         else None for x in range(len(r))] for y, r in enumerate(f)]
    cases.append(("scale", "walker", shrunk))

    def no_eye(L):
        f = L["move"][3]
        for r in f:
            for i, v in enumerate(r):
                if v == EYE:
                    r[i] = FUR
    cases.append(("eye", "walker", no_eye))

    def open_line(L):
        f = L["idle"][2]
        edge = [(x, y) for y, r in enumerate(f) for x, v in enumerate(r) if v == INK and any(
            0 <= x + a < len(r) and f[y][x + a] not in (None, INK) for a in (1, -1))]
        for x, y in edge[:8]:
            f[y][x] = None
    cases.append(("outline", "walker", open_line))

    def hop(L):
        L["idle"][10] = pac._shifted(L["idle"][10], -2)
    cases.append(("ground", "walker", hop))

    def slide(L):
        f = L["idle"][7]
        f[-1] = [None] * 3 + f[-1][:-3]
    cases.append(("ground", "flier", slide))

    def padded_slide(L):
        slide(L)
        for frames in L.values():
            for f in frames:
                f.append([None] * len(f[-1]))
    cases.append(("ground", "flier", padded_slide))

    def pop(L):
        L["move"][8] = [[None] * 4 + r[:-4] for r in L["move"][8]]
    cases.append(("jump", "walker", pop))

    def frozen_move(L):
        L["move"] = [copy.deepcopy(L["move"][0]) for _ in range(16)]
        f = L["move"][8]
        x, y = next((x, y) for y, r in enumerate(f) for x, v in enumerate(r) if v == FUR)
        f[y][x] = BELLY
    cases.append(("still", "walker", frozen_move))

    def crawl(L):                                         # texture redrawn every frame, every other frame alike
        rnd = random.Random(7)
        A = L["idle"]
        held = [(x, y) for y in range(len(A[0])) for x in range(len(A[0][0])) if all(f[y][x] not in (None, INK) for f in A)]
        for x, y in rnd.sample(held, max(1, len(held) // 6)):
            for k, f in enumerate(A):
                f[y][x] = "#f0d8b0" if (k + x) % 2 else "#6a4a3a"
    cases.append(("shimmer", "walker", crawl))

    def crawl_held(hold):                                 # the same crawl on a drawing held 2 or 3 frames: A, A, B, B
        def fn(L):
            crawl(L)
            L["idle"] = _on(L["idle"], hold)
        return fn
    cases.append(("shimmer", "walker", crawl_held(2)))
    cases.append(("shimmer", "walker", crawl_held(3)))

    def speckle(L):                                       # texture redrawn at random
        rnd = random.Random(11)
        A = L["idle"]
        steady = [(x, y) for y in range(len(A[0])) for x in range(len(A[0][0]))
                  if A[0][y][x] not in (None, INK) and all(f[y][x] == A[0][y][x] for f in A)]
        for x, y in rnd.sample(steady, max(1, len(steady) // 6)):
            for f in A:
                if rnd.random() < 0.5:
                    f[y][x] = rnd.choice(("#f0d8b0", "#6a4a3a", "#9a7a9a"))
    cases.append(("shimmer", "walker", speckle))

    def beat_crawl(L):                                    # a crawl on a beating wing's loop: its turns left out of
        A = L["move"]                                     # the count must not hide it
        held = [(x, y) for y in range(len(A[0])) for x in range(len(A[0][0]))
                if all(f[y][x] not in (None, INK, SHADOW) for f in A)]
        for k, f in enumerate(A):
            for x, y in held[::2]:
                f[y][x] = "#f0d8b0" if (k + x) % 2 else "#6a4a3a"
    cases.append(("shimmer", "flier", beat_crawl))

    def mask(L):                                          # the head held as on the first frame
        for a in ("idle", "move"):
            f0 = L[a][0]
            ey, ex = next((y, r.index(EYE)) for y, r in enumerate(f0) if EYE in r)
            for f in L[a][1:]:
                for y in range(max(0, ey - 5), min(len(f), ey + 6)):
                    for x in range(max(0, ex - 5), min(len(f[0]), ex + 6)):
                        f[y][x] = f0[y][x]
    cases.append(("frozen", "walker", mask))

    def board(L):                                         # legs stepping under a body that never rises
        L["move"] = [walker_frame(k / 16, "move", bob=False) for k in range(16)]
    cases.append(("stiff", "walker", board))

    def few_drawings(L):                                  # four drawings, each held six frames
        L["move"] = [walker_frame((k // 6 * 6) / 24, "move") for k in range(24)]
    cases.append(("choppy", "walker", few_drawings))

    def stepped(L):                                       # the idle stepped one pose every 6 frames: small steps,
        L["idle"] = [walker_frame((k // 6 * 6) / 24, "idle") for k in range(24)]   # 5 updates a second
    cases.append(("choppy", "walker", stepped))

    def stepped_rest(L):                                  # the same, after a 12-frame rest: the rest is left out,
        L["idle"] = [walker_frame(0, "idle") for _ in range(12)] + [walker_frame((k // 6 * 6) / 24, "idle")
                                                                    for k in range(24)]   # the steps still judged
    cases.append(("choppy", "walker", stepped_rest))

    def few_then_rest(L):                                 # four walk drawings, the last held 14 frames more
        few_drawings(L)
        L["move"] += [copy.deepcopy(L["move"][-1]) for _ in range(14)]
    cases.append(("choppy", "walker", few_then_rest))

    def dropped(L):                                       # 12 poses on threes, one skipped: one hold of 6 frames
        poses = [walker_frame(p / 12, "idle") for p in range(12)]
        poses[7] = poses[6]
        L["idle"] = [f for f in poses for _ in range(3)]
    cases.append(("choppy", "walker", dropped))

    def dead_stop(L):                                     # 28 frames dead still, then 4 walk drawings on twos
        L["idle"] = [walker_frame(0, "idle") for _ in range(28)] + [walker_frame((p + 0.5) / 4, "move")
                                                                     for p in range(4) for _ in range(2)]
    cases.append(("snap", "walker", dead_stop))

    def blip(L):                                          # the whole flier up 1 px for 2 frames, twice a loop
        for k in (5, 6, 17, 18):
            f = L["idle"][k]
            L["idle"][k] = pac._shifted(f[:-1], -1) + [f[-1]]   # the shadow row stays
    cases.append(("tick", "flier", blip))

    def lift_off(L):                                      # every row above the lowest raised 1 px on 2 frames: the
        for k in (6, 7):                                  # feet's bottom row stays, so ground does not see it
            f = L["idle"][k]
            low = max(y for y, r in enumerate(f) if any(v is not None for v in r))
            L["idle"][k] = pac._shifted(f[:low], -1) + f[low:]
    cases.append(("hop", "walker", lift_off))

    def far_wing_off(L):                                  # the wing held at the bottom of its stroke 6 frames and
        L["move"][7] = flier_frame(0.5, "move")           # switched off behind the body for the middle 4
        L["move"][12] = flier_frame(0.5, "move")
        for k in range(8, 12):
            L["move"][k] = flier_frame(0.5, "move", hidden=True)
    cases.append(("vanish", "flier", far_wing_off))

    def far_wing_off_twos(L):                             # the same, every frame held twice (a sheet on twos):
        far_wing_off(L)                                   # r4 is read per update, so holding changes nothing
        L["move"] = [f for f in L["move"] for _ in range(2)]
    cases.append(("vanish", "flier", far_wing_off_twos))

    def top_only(L):                                      # the idle squeezes the wing from its top only
        L["idle"] = [flier_frame(k / 24, "idle", shallow=True) for k in range(24)]
    cases.append(("shallow", "flier", top_only))

    def redrawn_snout(L):                                 # every other distinct pose of the idle with its snout cut
        A, pose, last = L["idle"], 0, None
        for k in range(len(A)):
            if last is not None and A[k] != last:
                pose += 1
            last = A[k]
            if pose % 2:
                A[k] = walker_frame(k / 24, "idle", cut=True)
    cases.append(("reshape", "walker", redrawn_snout))

    def stutter(L):                                       # the same eight poses, held 1 and 3 frames in turn
        poses = [walker_frame(p / 8, "move") for p in range(8)]
        L["move"] = [f for p, f in enumerate(poses) for _ in range(1 if p % 2 else 3)]
    cases.append(("uneven", "walker", stutter))

    def hitch(L):                                         # a leg's small step, then the whole body jumping a pixel
        L["move"] = [pac._shifted(walker_frame(p / 16, "move", bob=False), -1 if (p // 2) % 2 else 0)
                     for p in range(8) for _ in range(2)]
    cases.append(("lurch", "walker", hitch))

    def narrow(L):
        L["idle"][4] = [r[:-1] for r in L["idle"][4]]
    cases.append(("size", "walker", narrow))

    # a sub-pixel 1-px breath must pass: the body rises a pixel for half the loop, the fur/belly line taking a mid
    # tone on the frame before each whole step. After the bob is aligned away that tone reads A, B, A; it steps
    # monotonically in the frames themselves, so shimmer must not count it (and nothing else may fire).
    breath = copy.deepcopy(walker)
    breath["idle"] = [walker_frame(k / 24, "idle", rise=int(12 <= k < 24), lead=k in (11, 23)) for k in range(24)]
    f = pac.check(breath, ws)
    al_dys = []
    al = pac._aligned(breath["idle"], al_dys)
    lead = [(x, y) for y in (11, 12) for x in range(34)
            if any(g[y][x] == MID for g in al) and all(g[y][x] is not None for g in al)]
    naive = sum(pac._flips([g[y][x] for g in al], pac.lum_hex) for x, y in lead)
    left = sum(pac._flips([g[y][x] for g in al], pac.lum_hex, raw=pac._raw_triples(breath["idle"], al_dys, x, y))
               for x, y in lead)
    print(f"clean breathing walker (a sub-pixel tone leads each step) passes"
          f"{'' if not f else ': NO, FALSE ALARM: ' + '; '.join(f[:3])}"
          + (f"  (tone flips after aligning: {naive}; counted as shimmer: {left})" if verbose else ""))
    ok &= not f and naive > 0 and left == 0

    # a few drawings held long must not read as a vanish: the clean flier's beat as 4 drawings held 3 frames each
    # (and 8 held 4). Read per frame, the wing coming up in one drawing step against the held frames' zeros looked
    # like a piece switching on while nothing moved (an accepted 12-drawing sheet on twos did).
    held = [x for draws, hold in ((4, 3), (8, 4))
            for x in pac.vanish({"move": [flier_frame((k // hold) / draws, "move") for k in range(draws * hold)]}, fs)]
    print(f"clean flier held on 3s and 4s passes{'' if not held else ': NO, FALSE ALARM: ' + held[0]}")
    ok &= not held

    ok &= later_quiet(walker, flier)
    ok &= crawler_quiet()
    ok &= jump_short(walker)
    ok &= thinned(walker, flier)
    ok &= eye_cases(walker)
    ok &= walk_tempo()
    ok &= blog_attacks()
    ok &= relaxed_bounds(walker)
    ok &= edge_band()
    ok &= redrawn_cases()
    ok &= audit_structure(walker, flier)
    ok &= repaired_audit(walker)
    ok &= audit_readouts(walker)
    ok &= open_ends()
    cases += later_cases()
    for kind, who, fn in cases:
        L = copy.deepcopy(walker if who == "walker" else flier)
        extra = fn(L) or {}                               # a case may declare more of the spec (an action, parts)
        spec = Spec(**dict(base_kw(who), **extra))
        warns = []
        f = pac.check(L, spec, warns)
        hit = [x for x in f if x.startswith(kind + ":")]
        soft = [x for x in warns if x.startswith(f"warn: {kind}:")]
        how = "caught" if hit else "warned" if soft else "MISSED"
        print(f"{kind:8s} on {who:7s} {how}" + (f"  (also: {(f + warns)[0][:110]})" if (f + warns) and how == "MISSED"
                                               else ""))
        ok &= bool(hit or soft)
        plain = []                                        # the default, the motion profile off: a motion break is
        f = pac.check(L, pac.Spec(**dict(base_kw(who), **extra)), plain)   # not named,
        named = [x for x in f + plain if x.removeprefix("warn: ").startswith(kind + ":")]   # a loss still is
        moving = kind in pac.MOTION_RULES or (kind == "ground" and not hit)   # the move's lifted feet: a warning
        good = not named if moving else bool(named)
        if not good:
            print(f"{kind:8s} on {who:7s} without --motion WRONG  {named[:1] or (f + plain)[:1]}")
        ok &= good
    ok &= cli(walker)
    print("selftest:", "all hold" if ok else "FAILED")
    return ok


# ---- the later checks: helpers, the clean cases that must stay quiet, the broken ones that must be caught --------
LATER = {"jump", "skate", "gait", "boil", "strike", "counter", "recover", "stage", "piston", "gravity", "squash",
         "lag", "volume", "blend", "orphans", "speck", "doubles", "drift", "swap", "mark", "palette", "choppy",
         "uneven", "split", "hitch", "seam"}
GEM, PATCH, DARK = "#5ad1e0", "#3a6ea5", "#2a1a20"


def _on(frames, hold):
    return [copy.deepcopy(f) for f in frames for _ in range(hold)]


def _sx(f, d):
    """A frame moved d px sideways (right when positive), air filling in."""
    return [([None] * d + r[:-d]) if d > 0 else (r[-d:] + [None] * -d) if d < 0 else list(r) for r in f]


def _squat(f, rows):
    """The idle squatted: leg rows 17.. taken out (the legs shortened), the figure above sinking onto them."""
    return [[None] * len(f[0]) for _ in range(rows)] + [list(r) for r in f[:17]] + [list(r) for r in f[17 + rows:]]


def bite(poses):
    """A strike on the walker: (head dx, head dy, hold) per pose, the head carried on its neck, the rest still."""
    return [walker_frame(0, "idle", lunge=(dx, dy)) for dx, dy, h in poses for _ in range(h)]


def leap(poses, tailless=()):
    """A jump on the walker: (lift px, squat rows, hold) per pose; the poses in tailless lose the tail (narrower)."""
    out = []
    for i, (lift, rows, h) in enumerate(poses):
        f = _squat(walker_frame(0, "idle"), rows) if rows else walker_frame(0, "idle")
        if i in tailless:
            f = [[None if x <= 6 else v for x, v in enumerate(r)] for r in f]
        out += [pac._shifted(f, -lift) if lift else f] * h
    return [copy.deepcopy(f) for f in out]


GOOD_BITE = [(0, 0, 3), (-1, -1, 3), (-1, -2, 3), (-1, -3, 9), (3, 1, 3), (2, 1, 3), (2, 0, 3), (1, 0, 3)]
GOOD_LEAP = [(0, 0, 2), (0, 2, 6), (2, 0, 2), (3, 0, 2), (4, 0, 2), (3, 0, 2), (2, 0, 2), (0, 2, 2), (0, 1, 2)]


def _with_gem(frames, dx=0):
    """Each frame with a 1-px gem on the body (the top fur pixel of column 14, one row down), riding the body."""
    out = copy.deepcopy(frames)
    for f in out:
        y = next(y for y in range(len(f)) if f[y][14] == FUR)
        f[y + 1][14 + dx] = GEM
    return out


def _with_patch(frames):
    """Each frame with a 3x3 patch of its own colour on the body (a shield, a mark), riding the body."""
    out = copy.deepcopy(frames)
    for f in out:
        y = next(y for y in range(len(f)) if f[y][17] == FUR)
        for b in range(1, 4):
            for x in (16, 17, 18):
                f[y + b][x] = PATCH
    return out


def _labels(n, **kw):
    """The walker's move as a part strip (one flat colour a part), n frames."""
    return [walker_frame(k / n, "move", labels=True, **kw) for k in range(n)]


BREATH = [0, 1, 1, 1, 0, -1, -1, -1]                     # a breathing idle: up a pixel, held over the top,
BREATH_HOLDS = [3, 3, 3, 3, 2, 2, 2, 2]                  # down a pixel, slow over the top and quick on the drop


def breathing(labels=False):
    """The walker's idle as one 8-pose breath, three times: the body, neck and head rise and fall whole (the head
    riding the body), the legs stretching and bending under it with the feet planted, the tail wagging a step a pose
    on the poses the body holds, so every pose moves something."""
    return [walker_frame(P / 8, "idle", rise=up, nods=False, labels=labels)
            for _ in range(3) for P, (up, hold) in enumerate(zip(BREATH, BREATH_HOLDS)) for _ in range(hold)]


def later_quiet(walker, flier):
    """The clean cases the later checks must leave alone (no fault, no warning of theirs)."""
    ok = True
    ws, fs = dict(eye=EYE), dict(eye=EYE, flier=True, shadow={SHADOW})
    pal = {v for a in walker for f in walker[a] for r in f for v in r if v is not None}
    sway = [_sx(walker_frame(p / 12, "idle"), round(2 * math.sin(2 * math.pi * p / 12))) for p in range(12)]
    quiet = [
        ("walker on twos", dict(walker, move=_on(walker["move"], 2)), ws),
        ("walker on threes", dict(walker, move=_on(walker["move"], 3)), ws),
        ("walker biting (a strike on threes, one 9-frame key)", dict(walker, bite=bite(GOOD_BITE)),
         dict(ws, actions={"bite": "strike:right"})),
        ("walker leaping (a jump, one 6-frame key)", dict(walker, leap=leap(GOOD_LEAP)),
         dict(ws, actions={"leap": "jump"})),
        ("walker with its part strip", walker, dict(ws, parts={"move": _labels(16), "idle": [
            walker_frame(k / 24, "idle", labels=True) for k in range(24)]}, squash={LEG_L})),
        ("walker against its palette and its drawing", walker,
         dict(ws, palette=pal, ref=walker_frame(0, "idle"))),
        ("walker with a gem (--mark)", {a: _with_gem(v) for a, v in walker.items()}, dict(ws, marks=[GEM])),
        ("walker with a patch, read as a sheet", {a: _with_patch(v) for a, v in walker.items()},
         dict(ws, sheets={"idle", "move"})),
        ("flier read as a sheet", flier, dict(fs, sheets={"idle", "move"})),
        ("walker breathing whole on 200 ms poses",
         dict(walker, idle=[walker_frame(P / 4, "idle", rise=r, nods=False) for P, r in enumerate((0, 1, 0, -1))
                            for _ in range(6)]), ws),
        ("walker breathing whole on 200, 200, 400 ms poses",
         dict(walker, idle=[walker_frame(P / 6, "idle", rise=r, nods=False) for P, (r, h) in
                            enumerate(((0, 6), (1, 6), (0, 12), (-1, 6), (0, 6), (1, 12))) for _ in range(h)]), ws),
        ("walker breathing whole (head riding the body, eased holds)", dict(walker, idle=breathing()),
         dict(ws, parts={"idle": breathing(labels=True)}, squash={LEG_L})),   # the legs stretch on purpose
    ]
    lines = pac.check(dict(walker, idle=_on(sway, 2)), Spec(**ws))
    slid = pac.fault_frames([x for x in lines if x.startswith("planted:")], {"idle": _on(sway, 2)}).get("idle", set())
    good = slid == {k for k in range(24) if abs(round(2 * math.sin(2 * math.pi * (k // 2) / 12))) == 2} and all(
        x.startswith("planted:") for x in lines)
    feet = [r for f in pac.findings(dict(walker, idle=_on(sway, 2)), Spec(**ws))["faults"]
            if f["rule"] == "planted" for r in f.get("regions") or ()]
    good &= sorted(r["frame"] for r in feet) == sorted(slid) and all(r["box"][2] == 20 for r in feet)
    print(f"planted: an idle sliding whole 2 px, feet and all, is named where it is 2 px off "
          f"{'ok' if good else 'WRONG'}  {sorted(slid)} {[x[:60] for x in lines if not x.startswith('planted:')]}")
    ok &= good
    for label, loops, kw in quiet:
        warns = []
        f = pac.check(loops, Spec(**kw), warns)
        loud = [x for x in f] + [x for x in warns if x.split(":")[1].strip() in LATER]
        print(f"clean {label} passes" + ("" if not loud else ": NO, FALSE ALARM: " + "; ".join(x[:120] for x in loud[:3])))
        ok &= not loud
    return ok


def _crawler(contacts, top=2, w=30, h=11):
    """A plain body (rows top..6, columns 6-21) on 1-px legs that end on the ground row 10 at the given columns:
    the shape of a many-legged crawler's frame, for the skate and gait readings alone."""
    f = [[None] * w for _ in range(h)]
    for y in range(top, 7):
        for x in range(6, 22):
            f[y][x] = FUR
    for x in contacts:
        for y in range(7, h):
            f[y][x] = INK
    return f


def crawler_quiet():
    """Good loop shapes of accepted creatures the skate and gait warnings must leave alone (checked on their own:
    the crawler is only a body on legs). Feet merged on the ground row that split apart, one going back 2 px and
    one forward 1 (a many-legged sheet's legs), are not a foot sliding; a shell whose top shifts a pixel at uneven
    times has no wave count to judge."""
    ok = True
    spec = Spec(eye=EYE)
    poses = [[13, 19], [11, 14, 19], [11, 14, 19], [12, 13, 19]]   # the far foot at 19 stays planted
    split = {"move": [_crawler(p) for p in poses for _ in range(2)]}
    warns = []
    pac.skate(split, spec, warns)
    print("clean crawler, two merged feet splitting apart, passes" +
          ("" if not warns else ": NO, FALSE ALARM: " + warns[0][:120]))
    ok &= not warns
    pops = [0, 0, -1, 0, 0, -1, 0, 0, 0, -1, 0, 0]          # three 1-px pops, 3, 4 and 5 poses apart
    shell = {"move": [_crawler([8, 12, 16, 20], top=2 + d) for d in pops for _ in range(2)]}
    warns = []
    pac.gait(shell, spec, warns)
    print("clean crawler, its shell popping at uneven times, passes" +
          ("" if not warns else ": NO, FALSE ALARM: " + warns[0][:120]))
    ok &= not warns
    edge = [_crawler([8, 12, 16, 20]) for _ in range(24)]   # an outline on the body's top, a fill below
    for f in edge:
        f[2][6:22] = [INK] * 16
    for k in (9, 10):                                     # the fill under the outline takes a tone between the
        edge[k][3][10] = "#6e5040"                        # two for 2 frames: the edge blending, not a speck
    warns = []
    pac.orphans({"idle": edge}, spec, warns)
    warns = [w for w in warns if w.startswith("warn: speck:")]
    print("clean crawler, a tone between its outline and fill for 2 frames, passes" +
          ("" if not warns else ": NO, FALSE ALARM: " + warns[0][:120]))
    ok &= not warns
    return ok


def jump_short(walker):
    """jump's step ratio on short loops, where the usual step leaves out the two biggest steps. A pose out of order
    makes two big steps; with both in the mean a loop of 6 moving steps or fewer could never fire. The ratio test,
    not the sideways one, must catch the body stepping three levels at once on one pose of a 6- and an 8-pose idle.
    A sparse idle (a 3-px lid blinking once, an ear flicked once out and back) has only 2 usual steps: its 23-px
    flick stays quiet because it changes under a quarter of the figure. The broken example (a frame knocked 4 px)
    still gives exactly two jump lines, one of each kind."""
    ok = True
    spec = Spec(eye=EYE)
    for n, k in ((6, 1), (8, 2)):
        idle = [walker_frame(p / n, "idle", rise=3 if p == k else None) for p in range(n)]
        f = pac.check(dict(walker, idle=idle), spec)
        hit = [x for x in f if x.startswith("jump: idle a change of")]
        print(f"jump     on walker caught by the step ratio ({n}-pose idle, one pose's body 3 px up)"
              + ("" if hit and len(f) == 1 else f": NO ({f[:3]})"))
        ok &= bool(hit) and len(f) == 1
    base = walker_frame(0, "idle")
    lid = copy.deepcopy(base)
    for x in (26, 27, 28):
        lid[6][x] = "#8a6448"
    ear = [[None if v == INK else v for v in r] for r in base]
    for y in (1, 2, 3, 4):
        for x in (23, 24, 25, 26) if y > 1 else (24, 25):
            ear[y][x] = FUR
    ear = _outline(ear)
    sparse = [copy.deepcopy(lid if k in (6, 7) else ear if k in (14, 15, 16) else base) for k in range(24)]
    f = [x for x in pac.check(dict(walker, idle=sparse), spec) if x.startswith("jump:")]
    print("clean sparse idle (a blink, one ear flick) gives no jump"
          + ("" if not f else ": NO, FALSE ALARM: " + f[0]))
    ok &= not f
    broken = copy.deepcopy(walker)
    broken["move"][8] = [[None] * 4 + r[:-4] for r in broken["move"][8]]
    f = pac.check(broken, spec)                           # two faults, both jump (the eye moves 4 px: no eye jump)
    two = len(f) == 2 and "against a usual" in f[0] and "knocked 4 px" in f[1]
    print("jump     on walker the broken example still gives two jump lines" + ("" if two else f": NO ({f})"))
    return ok and two


def walk_tempo():
    """choppy on a move whose every pose change is big (each a new drawing of the stride): published pixel-art walks
    and runs hold a pose 80-200 ms, so such a move may update CHOPPY_WALK (5.2) times a second. The walker's 8-pose
    walk at 120 ms, held 4 frames at 30 fps, a 6-pose run at 100 ms, a 4-pose walk at 160 ms and a 6-pose walk at
    200, 180, 180 ms pass; four drawings held 6 frames (5 a second, the private set's reject) and a 4-pose walk at
    280 ms still fail; --min-rate 3 lets those two pass. Only the move loop is given, so an idle drawn for 30 fps
    does not mix in."""
    ok = True

    def walk(n):
        return [walker_frame(p / n, "move") for p in range(n)]

    def held(frames, holds):
        return [f for f, h in zip(frames, holds) for _ in range(h)]
    few = [walker_frame((k // 6 * 6) / 24, "move") for k in range(24)]
    slow = held(walk(4), [28] * 4)
    for label, frames, fps, kw, want in (
            ("8 poses at 120 ms", walk(8), 25 / 3, {}, False),
            ("8 poses held 4 frames at 30 fps", held(walk(8), [4] * 8), 30, {}, False),
            ("6 poses at 100 ms", walk(6), 10, {}, False),
            ("4 poses at 160 ms", walk(4), 6.25, {}, False),
            ("6 poses at 200, 180, 180 ms", held(walk(6), [10, 9, 9, 10, 9, 9]), 50, {}, False),
            ("4 drawings held 6 frames (5 a second)", few, 30, {}, True),
            ("4 poses at 280 ms", slow, 100, {}, True),
            ("a new pose on every frame of the 4 fps asked for", walk(8), 4, {}, False),
            ("4 poses at 280 ms, --min-rate 3", slow, 100, {"min_rate": 3}, False),
            ("4 drawings held 6 frames, --min-rate 3", few, 30, {"min_rate": 3}, False)):
        got = [x for x in pac.cadence({"move": frames}, Spec(fps=fps, **kw)) if x.startswith("choppy:")]
        print(f"choppy   walk tempo: {label} {'caught' if got else 'passes'}" + ("" if bool(got) == want else ": NO"))
        ok &= bool(got) == want
    return ok


BLOG_STRIKE = [(-1, -1), (1, 0), (2, 0), (3, 1), (4, 1), (1, 0)]   # wind-up, two in-betweens, the hit, the follow-
                                                                    # through a pixel further, the recovery


def blog_attacks():
    """A common attack pattern (a sword, a spear and a hammer in 6 frames of 100, 50, 50, 50, 100, 50 / 200, 50, 50,
    50, 150, 50 / 250, 50, 50, 50, 300, 100 ms), declared a strike at 20 fps: the wind-up held, the hit, the
    follow-through held, one frame back, then the overshoot (the rest pose a pixel back, one frame) and the rest.
    No fault: an action may hold two keys (the wind-up and the follow-through), and the overshoot's whole-figure pixel
    is forgiven in jump. The strike warnings (counter, strike, recover, stage) may still show: they ask for the
    other, multi-pose pattern (MOTION.md 3.13)."""
    ok = True
    rest = walker_frame(0, "idle")
    for name, holds in (("sword", (2, 1, 1, 1, 2, 1)), ("spear", (4, 1, 1, 1, 3, 1)), ("hammer", (5, 1, 1, 1, 6, 2))):
        frames = [walker_frame(0, "idle", lunge=p) for p, h in zip(BLOG_STRIKE, holds) for _ in range(h)]
        frames += [_sx(rest, -1)] + [copy.deepcopy(rest) for _ in range(6)]
        f = pac.check({"atk": frames}, Spec(eye=EYE, fps=20, actions={"atk": "strike:right"}), [])
        print(f"clean held-key attack ({name}, {', '.join(str(50 * h) for h in holds)} ms) has no fault"
              + ("" if not f else ": NO, FALSE ALARM: " + "; ".join(x[:90] for x in f)))
        ok &= not f
    return ok


def edge_band():
    """A band across the whole frame, touching both edges, its scales scrolling 2 px a pose (8 poses on twos, a
    pattern of 16 px): the poses fit each other only moved sideways with air let in at an edge. Shifts that wrapped
    round (np.roll) brought the band back in at the other edge, matched every pose with its neighbour moved 2 px
    and called each one knocked sideways (8 jump faults). The same loop with one pose pushed 4 px sideways (air at
    its left edge) is still a jump."""
    W, H = 34, 20

    def frame(off, knock=0):
        f = [[None] * W for _ in range(H)]
        for y in range(8, 16):
            for x in range(W):
                f[y][x] = INK if y in (8, 15) else (BELLY if ((x - off) // 8) % 2 else FUR)
        return [[None] * knock + r[:W - knock] for r in f] if knock else f

    ok = True
    for name, frames, want in (
            ("a band touching both edges, its scales scrolling 2 px a pose, has no jump",
             [frame(2 * k) for k in range(8) for _ in range(2)], False),
            ("the same band with one pose pushed 4 px sideways is a jump",
             [frame(2 * k, 4 if k == 3 else 0) for k in range(8) for _ in range(2)], True)):
        f = [x for x in pac.check({"idle": frames, "move": frames}, Spec(eye=None, gait=False), [])
             if x.startswith("jump")]
        good = bool(f) == want
        print(f"{name:<75} {'ok' if good else 'FAILED: ' + '; '.join(f[:2])}")
        ok &= good
    return ok


def relaxed_bounds(walker):
    """What the five relaxed checks still catch, beside what they now let pass on purpose: a head pasted in place
    while the body moves under it (frozen); an idle whose body stands while its head and tail step at 1 and 3 frames
    in turn (uneven: only an idle moving its whole body is let off); an idle moving its whole body but 2 times a
    second (choppy); a body lifted off its feet's row with no leg stretching (hop); a walk bobbing 2 px with every
    part on the body's frame (lag, a warning). And the cases let pass: the head carried on the breath, 2.5 updates a
    second, the legs stretching under the breath, a 1-px bob with every part on its frame."""
    ok = True
    ws = dict(eye=EYE)
    ride = breathing()
    pasted = copy.deepcopy(walker)
    for a in ("idle", "move"):
        f0 = pasted[a][0]
        ey, ex = next((y, r.index(EYE)) for y, r in enumerate(f0) if EYE in r)
        for f in pasted[a][1:]:
            for y in range(max(0, ey - 5), min(len(f), ey + 6)):
                for x in range(max(0, ex - 5), min(len(f[0]), ex + 6)):
                    f[y][x] = f0[y][x]
    stut = [walker_frame(p / 8, "idle") for p in range(8)]
    whole = [walker_frame(P / 4, "idle", rise=r, nods=False) for P, r in enumerate((0, 1, 0, -1))]
    lift = copy.deepcopy(walker)
    for k in (6, 7):
        f = lift["idle"][k]
        low = max(y for y, r in enumerate(f) if any(v is not None for v in r))
        lift["idle"][k] = pac._shifted(f[:low], -1) + f[low:]

    def bob(px):
        rise = [px if abs(math.sin(2 * math.pi * k / 16)) < 0.5 else 0 for k in range(16)]
        return ([walker_frame(k / 16, "move", nods=False, rise=rise[k]) for k in range(16)],
                {"parts": {"move": [walker_frame(k / 16, "move", nods=False, rise=rise[k], labels=True)
                                    for k in range(16)]}, "squash": {LEG_L}})
    b2, b2kw = bob(2)
    b1, b1kw = bob(1)
    labels = b2kw["parts"]["move"]
    colours = {c: i for i, c in enumerate(sorted({v for f in labels for row in f for v in row if v is not None}))}
    numeric = [[[colours[v] if v is not None else None for v in row] for row in f] for f in labels]
    warnings = []
    try:
        pac.check({"move": b2}, Spec(eye=EYE, parts={"move": numeric}, squash={colours[LEG_L]}), warnings)
        numeric_ok = any(w.startswith("warn: lag:") for w in warnings)
    except TypeError as exc:
        numeric_ok = False
        warnings.append(str(exc))
    print(f"lag      numeric part labels produce a warning  {'ok' if numeric_ok else 'WRONG'}  {warnings}")
    ok &= numeric_ok
    for label, loops, kind, kw, want in (
            ("a head pasted in place, the body moving", pasted, "frozen", {}, True),
            ("the head carried on the breath", dict(walker, idle=ride), "frozen", {}, False),
            ("an idle's head and tail at 1 and 3 frames, the body still",
             dict(walker, idle=[f for p, f in enumerate(stut) for _ in range(1 if p % 2 else 3)]), "uneven", {}, True),
            ("an idle moving its whole body 2 times a second",
             dict(walker, idle=[f for f in whole for _ in range(15)]), "choppy", {}, True),
            ("an idle moving its whole body 2.5 times a second",
             dict(walker, idle=[f for f in whole for _ in range(12)]), "choppy", {}, False),
            ("a body lifted off its feet's row", lift, "hop", {}, True),
            ("a breath, the legs stretching under it", dict(walker, idle=ride), "hop", {}, False),
            ("a walk bobbing 2 px, every part on its frame", dict(walker, move=b2), "lag", b2kw, True),
            ("a walk bobbing 1 px, every part on its frame", dict(walker, move=b1), "lag", b1kw, False)):
        warns = []
        f = pac.check(loops, Spec(**dict(ws, **kw)), warns)
        got = [x for x in f + warns if x.startswith(kind + ":") or x.startswith("warn: " + kind + ":")]
        print(f"{kind:8s} relaxed but bounded: {label} {'reported' if got else 'passes'}"
              + ("" if bool(got) == want else ": NO"))
        ok &= bool(got) == want
    return ok


def thinned(walker, flier):
    """Clean loops thinned as pixel-animate advises (every 2nd frame at 15 fps, every 3rd at 10) must stay clean: on
    12 frames a sixth of the loop is 2 flips, which a two-step walk's legs make on their own, so shimmer counts a
    pixel only from 3. With every frame held 2 or 3 times they give no shimmer (choppy rightly fires on the slower
    rate, so only shimmer is read there). The eye tick's dwell is a time (0.1 s, 0.13 s): at 15 fps a level of 2
    frames is enough, 1 is not; the same 2 frames at 30 fps are a tick."""
    ok = True
    ws, fs = dict(eye=EYE), dict(eye=EYE, flier=True, shadow={SHADOW})
    for step, fps in ((2, 15), (3, 10)):
        for name, loops, kw in (("walker", walker, ws), ("flier", flier, fs)):
            f = pac.check({a: v[::step] for a, v in loops.items()}, Spec(fps=fps, **kw))
            print(f"clean {name} thinned to every {'2nd' if step == 2 else '3rd'} frame at {fps} fps passes"
                  + ("" if not f else ": NO, FALSE ALARM: " + "; ".join(x[:110] for x in f[:2])))
            ok &= not f
    still = [walker_frame(p / 12, "idle", nods=False) for p in range(12)]
    for hold in (2, 3):                                   # every frame held: choppy is right to fire, shimmer not
        for name, loops, kw in (("walker", walker, ws), ("flier", flier, fs)):
            f = [x for x in pac.check({a: _on(v, hold) for a, v in loops.items()}, Spec(**kw))
                 if x.startswith("shimmer:")]
            print(f"clean {name} with every frame held {hold} gives no shimmer"
                  + ("" if not f else ": NO, FALSE ALARM: " + f[0][:110]))
            ok &= not f
    rest = walker_frame(0, "idle")                        # a rest, then an accent on twos; a rest and one blink
    blink = copy.deepcopy(rest)
    for x in (26, 27, 28):
        blink[6][x] = "#8a6448"
    for label, idle in (("a 14-frame rest, then 5 poses on twos",
                         [rest] * 14 + [walker_frame(p / 12, "idle") for p in range(1, 6) for _ in range(2)]),
                        ("a rest and one blink", [rest] * 20 + [blink] * 2 + [rest] * 2)):
        f = [x for x in pac.check(dict(walker, idle=copy.deepcopy(idle)), Spec(eye=EYE))
             if x.startswith("choppy:")]
        print(f"clean idle, {label}, is not choppy" + ("" if not f else ": NO, FALSE ALARM: " + f[0][:110]))
        ok &= not f
    warns = []                                            # a run across the seam among holds of 1-4: not judged
    pac.seam({"idle": flier["idle"]}, Spec(eye=EYE, flier=True, shadow={SHADOW}), warns)
    runs = pac._same_runs(flier["idle"])
    crosses = any(k0 + ln > len(flier["idle"]) for k0, ln in runs)
    print("clean flier idle, a 4-frame run across its seam, gives no seam warning"
          + ("" if not warns and crosses else f": NO ({warns}, crosses {crosses})"))
    ok &= not warns and crosses
    for up, fps, want in ((2, 15, False), (1, 15, True), (2, 30, True)):
        idle = copy.deepcopy(still)
        for f in idle[5:5 + up]:                          # the eye a row up for `up` frames
            y = next(y for y, r in enumerate(f) if EYE in r)
            f[y][27], f[y - 1][27] = FUR, EYE
        got = [x for x in pac.tick({"idle": idle}, Spec(eye=EYE, fps=fps), []) if x.startswith("tick:")]
        print(f"tick     on walker an eye level of {up} frame(s) at {fps} fps {'caught' if got else 'passes'}"
              + ("" if bool(got) == want else ": NO, WRONG"))
        ok &= bool(got) == want
    return ok


def _flank_eye(L):
    """Every frame with one pixel of the eye colour on the flank (column 12, 4 px under the back): the eye is still
    the piece at the head, and the checks must not take the colour's mean for its place."""
    for frames in L.values():
        for f in frames:
            y = next(y for y in range(len(f)) if f[y][12] in (FUR, BELLY))
            f[y + 4][12] = EYE
    return L


def eye_cases(walker):
    """One eye finder: the clean walker with its eye colour also on the flank passes (read as the mean of every
    pixel of that colour, the head's box slid onto the body and frozen fired). The eye leaving the head's box in one
    frame is an eye fault: a walk frame mirrored (21 px), and the eye painted out for 3 frames while its colour
    shows on the flank (the track jumps there; the plain "no eye" test sees the colour and is silent). The note
    names the piece read as the eye. The broken example's 4-px knock stays two jump faults."""
    ok, spec = True, Spec(eye=EYE)
    f = pac.check(_flank_eye(copy.deepcopy(walker)), spec)
    print("clean walker with its eye colour on the flank passes" + ("" if not f else ": NO, FALSE ALARM: " + f[0]))
    ok &= not f
    mirrored = copy.deepcopy(walker)
    mirrored["move"][8] = [list(reversed(r)) for r in mirrored["move"][8]]
    lost = _flank_eye(copy.deepcopy(walker))
    for k in (5, 6, 7):
        for r in lost["move"][k]:
            for x, v in enumerate(r):
                if v == EYE and x > 20:
                    r[x] = FUR
    for label, loops in (("a walk frame mirrored", mirrored), ("the eye lost, its colour on the flank", lost)):
        f = pac.check(loops, spec)
        hit = [x for x in f if x.startswith("eye: move[") and "the eye jumps" in x]
        print(f"eye      on walker caught: {label}" + ("" if hit else f": NO ({f[:2]})"))
        ok &= bool(hit)
    notes = pac._eye_pieces(_flank_eye(copy.deepcopy(walker)), spec)
    print("cli      a note names the piece read as the eye" + ("" if len(notes) == 2 else f": NO ({notes})"))
    ok &= len(notes) == 2
    # A piece of the eye colour bigger than the eye (a bead on a staff: two eye pixels wide on the flank). The
    # biggest piece is then not the eye; eye_at (the eye's place on the first frame) names the right one.
    bead = copy.deepcopy(walker)
    for frames in bead.values():
        for fr in frames:
            y = next(y for y in range(len(fr)) if fr[y][12] in (FUR, BELLY))
            fr[y + 4][12] = fr[y + 4][13] = fr[y + 5][12] = fr[y + 5][13] = EYE
    ey, ex = pac._eye_piece(walker["idle"][0], spec)
    wrong = pac._eye_piece(bead["idle"][0], spec)
    at = Spec(eye=EYE, eye_at=(round(ex), round(ey)))
    right = pac._eye_piece(bead["idle"][0], at)
    f = pac.check(bead, at)
    good = abs(wrong[1] - ex) > 4 and abs(right[0] - ey) < 1 and abs(right[1] - ex) < 1 and not f
    print("eye      a bigger piece of the eye colour: eye_at names the eye, and the walker passes"
          + ("" if good else f": NO (without {wrong}, with {right}, eye {(ey, ex)}, {f[:2]})"))
    return ok and good


def later_cases():
    """(kind, who, fn): fn breaks the creature (and may return more Spec arguments); kind must be reported, as a
    fault or a warning."""
    cases = []

    def held_pop(L):                                      # on twos, both frames of one pose knocked 3 px sideways
        L["move"] = _on(L["move"], 2)
        for k in (12, 13):
            L["move"][k] = _sx(L["move"][k], 3)
    cases.append(("jump", "walker", held_pop))

    def held_pop3(L):                                     # on threes, all three frames of one pose knocked 2 px
        L["move"] = _on(L["move"], 3)
        for k in (18, 19, 20):
            L["move"][k] = _sx(L["move"][k], 2)
    cases.append(("jump", "walker", held_pop3))

    def lifted_whole(L):                                  # the walk's bob applied to the whole frame, feet and all:
        L["move"] = [pac._shifted(walker_frame(k / 16, "move", bob=False),   # the lowest row goes 20, 19, 20
                                  -1 if abs(math.sin(2 * math.pi * k / 16)) < 0.5 else 0) for k in range(16)]
    cases.append(("ground", "walker", lifted_whole))

    def seam_ones(L):                                     # the walk's first frame copied to its end (17 frames)
        L["move"] = L["move"] + [copy.deepcopy(L["move"][0])]
    cases.append(("seam", "walker", seam_ones))

    def seam_twos(L):                                     # on twos, its first pose copied to the end: held 4, not 2
        L["move"] = _on(L["move"], 2)
        L["move"] += copy.deepcopy(L["move"][:2])
    cases.append(("seam", "walker", seam_twos))

    def foot_forward(L):                                  # one planted foot nudged a pixel forward on one frame
        L["move"][1] = walker_frame(1 / 16, "move", nudge=1)
    cases.append(("skate", "walker", foot_forward))

    def undeclared(L):                                    # the good bite, not declared an action: its key is a
        L["bite"] = bite(GOOD_BITE)                       # dropped rate
    cases.append(("choppy", "walker", undeclared))

    def strike_case(poses):
        def fn(L):
            L["bite"] = bite(poses)
            return {"actions": {"bite": "strike:right"}}
        return fn
    cases.append(("counter", "walker", strike_case(                  # it rises but never draws back
        [(0, 0, 3), (0, -1, 3), (0, -2, 3), (0, -3, 9), (3, 1, 3), (2, 1, 3), (2, 0, 3), (1, 0, 3)])))
    cases.append(("strike", "walker", strike_case(                   # the strike spread over even 1-px steps
        [(0, 0, 3), (-1, -1, 3), (-1, -2, 3), (-1, -3, 9), (0, -2, 3), (1, -1, 3), (2, 0, 3), (3, 1, 3),
         (2, 1, 3), (1, 0, 3)])))
    cases.append(("recover", "walker", strike_case(                  # straight back to rest from the contact
        [(0, 0, 3), (-1, -1, 3), (-1, -2, 3), (-1, -3, 9), (3, 1, 9)])))
    cases.append(("stage", "walker", strike_case(                    # a strike that barely changes the shape
        [(0, 0, 4), (-1, 0, 4), (-1, -1, 8), (1, 0, 4), (1, 1, 4), (0, 1, 4)])))
    cases.append(("piston", "walker", strike_case(                   # back and forth on one straight line
        [(0, 0, 3), (-1, 0, 3), (-2, 0, 3), (-3, 0, 9), (3, 0, 3), (2, 0, 3), (1, 0, 3)])))

    def leap_case(poses, tailless=()):
        def fn(L):
            L["leap"] = leap(poses, tailless)
            return {"actions": {"leap": "jump"}}
        return fn
    cases.append(("gravity", "walker", leap_case(                    # it falls at an even pace
        [(0, 0, 2), (0, 2, 6), (2, 0, 2), (3, 0, 2), (4, 0, 2), (3, 0, 2), (2, 0, 2), (1, 0, 2), (0, 2, 2),
         (0, 1, 2)])))
    cases.append(("squash", "walker", leap_case(GOOD_LEAP, tailless={7})))   # the landing squash narrows
    cases.append(("recover", "walker", leap_case(GOOD_LEAP[:8])))      # from the landing straight to rest

    def boiled(L):                                        # a sheet: each move pose held 3, then the same pose with a
        poses = [walker_frame(k / 16, "move") for k in range(16)]   # few outline pixels redrawn held 3 (5 real
        out = []                                          # poses a second read as 10)
        for i, f in enumerate(poses):
            nxt = poses[(i + 1) % 16]
            edge = [(x, y) for y, r in enumerate(f) for x, v in enumerate(r) if v == INK and nxt[y][x] == INK]
            b = copy.deepcopy(f)
            for x, y in edge[::max(1, len(edge) // 6)][:6]:
                b[y][x] = DARK
            out += _on([f], 3) + _on([b], 3)
        L["move"] = out
    cases.append(("boil", "walker", boiled))

    def one_bob(L):
        L["move"] = [walker_frame(k / 16, "move", bobs=1) for k in range(16)]
    cases.append(("gait", "walker", one_bob))

    def odd(L):                                           # 15 poses: one dropped from the 16
        L["move"] = L["move"][:15]
    cases.append(("gait", "walker", odd))

    def rigid_head(L):                                    # the body bobs 2 px a step and the head rides it on its
        rise = [2 if abs(math.sin(2 * math.pi * k / 16)) < 0.5 else 0 for k in range(16)]   # own frame: no lag
        L["move"] = [walker_frame(k / 16, "move", nods=False, rise=rise[k]) for k in range(16)]   # (at 1 px it is
        return {"parts": {"move": [walker_frame(k / 16, "move", nods=False, rise=rise[k], labels=True)   # right)
                                   for k in range(16)]}, "squash": {LEG_L}}
    cases.append(("lag", "walker", rigid_head))

    def shrunk(L):                                        # the body part loses a row on one frame
        lab = _labels(16)
        y = max(y for y, r in enumerate(lab[5]) if BODY_L in r) - 1
        lab[5][y] = [None if v == BODY_L else v for v in lab[5][y]]
        return {"parts": {"move": lab}, "squash": {LEG_L}}
    cases.append(("volume", "walker", shrunk))

    def stray_colour(L):
        L["move"][5][10][15] = "#ff00ff"
        return {"palette": {v for a in L for f in L[a] for r in f for v in r if v not in (None, "#ff00ff")}}
    cases.append(("palette", "walker", stray_colour))

    def blended(L):                                       # a sheet: a mid tone on the fur/belly line in one frame
        L["idle"][5][11][15] = MID
        return {"sheets": {"idle"}}
    cases.append(("blend", "walker", blended))

    def speck(L):                                         # one body pixel blinks another colour on one frame
        L["idle"][9][10][15] = "#6a4a3a"
    cases.append(("speck", "walker", speck))

    def scattered(L):                                     # six lone pixels on one frame
        for x, y in ((10, 10), (13, 10), (16, 10), (19, 10), (12, 13), (17, 13)):
            L["idle"][5][y][x] = "#6a4a3a"
    cases.append(("orphans", "walker", scattered))

    def thick(L):                                         # the outline over the back doubled on one frame
        f = L["idle"][4]
        for x in range(9, 22):
            y = next(y for y in range(len(f)) if f[y][x] is not None)
            f[y - 1][x] = INK
    cases.append(("doubles", "walker", thick))

    def drifted(L):                                       # the approved drawing's snout is not the rest render's
        return {"ref": walker_frame(0, "idle", cut=True)}
    cases.append(("drift", "walker", drifted))

    def gem_lost(L):
        for a in L:
            L[a] = _with_gem(L[a])
        L["move"][5] = [[FUR if v == GEM else v for v in r] for r in L["move"][5]]
        return {"marks": [GEM]}
    cases.append(("mark", "walker", gem_lost))

    def gem_jump(L):
        for a in L:
            L[a] = _with_gem(L[a])
        L["move"][5] = _with_gem([walker_frame(5 / 16, "move")], dx=2)[0]   # the gem 2 px off for one frame
        return {"marks": [GEM]}
    cases.append(("mark", "walker", gem_jump))

    def banded(L):                                        # the torso's rear half raised a pixel on its own for
        L["idle"] = [walker_frame(k / 24, "idle", band=1 if 6 <= k < 18 else 0) for k in range(24)]   # 12 frames
    cases.append(("split", "walker", banded))

    def lone_head(L):                                     # the head held, then stepping a pixel down and back up,
        L["idle"] = [walker_frame(k / 24, "idle", nods=False, lunge=(0, 1 if 3 <= k < 15 else 0))   # each after a
                     for k in range(24)]                  # 12-frame hold, on frames where the tail holds too
        return {}
    cases.append(("hitch", "walker", lone_head))

    def shield_off(L):                                    # a sheet cell drops its patch
        L["move"] = _with_patch(L["move"])
        L["move"][7] = walker_frame(7 / 16, "move")
        return {"sheets": {"move"}}
    cases.append(("swap", "walker", shield_off))
    return cases


GRAIN = {FUR: "#cc9a70", BELLY: "#dfbc96", "#a8744e": "#ac7852"}   # near tones: a grain redrawn every pose


def _redrawn_idle(n=16):
    """The walker's idle redrawn on every pose: its grain drawn anew each pose (half the fur, belly and leg pixels
    in a near tone, at random), the head nodding and the tail wagging as before."""
    out = []
    for k in range(n):
        g = walker_frame(k / n, "idle")
        rnd = random.Random(k)
        for r in g:
            for i, v in enumerate(r):
                if v in GRAIN and rnd.random() < 0.5:
                    r[i] = GRAIN[v]
        out.append(g)
    return out


SKIN, ROBE, ROBE_GRAIN, MOUTH, LID = "#e8b890", "#5a4a9a", "#5e4e9e", "#7a2a2a", "#d8a880"
OTHER_SKIN = "#b07858"
EYE_WHITE = "#f6f2e8"
BROW = "#0a0a28"                                          # a dark 32 off DARK (the pupil)


def face_frame(k, n, mouth=True, eyes=True, seed=0):
    """A small robed figure with a face (two eyes and a mouth on one patch of skin), as an image model redraws it:
    the head sinking a pixel every other quarter of the loop, the face now and then a pixel off, the robe's grain new
    every frame. mouth=False leaves the mouth out; eyes=False draws the lids shut."""
    g = [[None] * 32 for _ in range(44)]
    bob = 1 if (k * 4 // n) % 2 else 0
    _disc(g, 16, 31, 9, 11, ROBE)
    _disc(g, 16, 13 + bob, 7, 7, SKIN)
    rnd = random.Random(seed * 1000 + k)
    for y, r in enumerate(g):
        for x, v in enumerate(r):
            if v == ROBE and rnd.random() < 0.3:
                r[x] = ROBE_GRAIN
    sway = rnd.choice((0, 0, 1))
    for x in (13, 19):
        g[12 + bob][x + sway] = EYE if eyes else LID
    if mouth:
        for x in (15, 16, 17):
            g[16 + bob][x + sway] = MOUTH
    return _outline(g)


def face_marks():
    """lostmark votes each mark of a patch across the poses: a mouth missing in frames 2 and 9 of a 10-frame idle
    (the case the tool is for) is named there, though the eyes on the same patch stay; so is one missing only in the
    first frame. A blink, once a loop, passes; eyes shut in three separate runs do not. The robe's grain, a near tone
    new every frame, is not a mark."""
    ok = True

    def lost(frames, **kw):
        lines = [x for x in pac.check({"idle": frames}, Spec(eye=EYE, fps=10, style="redrawn", **kw))
                 if x.startswith("lostmark:")]
        return lines, pac.fault_frames(lines, {"idle": frames}).get("idle", set())

    n = 10
    for name, drop in (("frames 2 and 9", {2, 9}), ("frame 0", {0}), ("no frame", set())):
        lines, where = lost([face_frame(k, n, mouth=k not in drop) for k in range(n)])
        good = where == drop and all("the mark " in x for x in lines)
        print(f"lostmark mouth gone in {name:15s} {'named exactly' if good else 'WRONG'}  {sorted(where)}")
        ok &= good
    lines, where = lost([face_frame(k, n, eyes=k != 5) for k in range(n)], glows_eye={"idle"})
    print(f"lostmark lets a blink (frame 5) pass{'' if not lines else ': NO, FALSE ALARM: ' + lines[0]}")
    ok &= not lines
    lines, where = lost([face_frame(k, n, eyes=k not in (1, 4, 7)) for k in range(n)], glows_eye={"idle"})
    good = where == {1, 4, 7} and all("the eye " in x for x in lines)
    print(f"lostmark eyes shut in 3 separate frames {'named' if good else 'WRONG'}  {sorted(where)}")
    ok &= good

    frames = [face_frame(k, n, mouth=k not in (2, 9)) for k in range(n)]
    frames[5] = [[OTHER_SKIN if v == SKIN else v for v in r] for r in frames[5]]   # this pose's face another skin
    lines, where = lost(frames)
    good = where == {2, 9}
    print(f"lostmark votes without a pose whose face is another colour {'ok' if good else 'WRONG'}  {sorted(where)}")
    ok &= good

    frames = [face_frame(k, n, mouth=k not in (2, 9)) for k in range(n)]
    got = pac.findings({"idle": frames}, Spec(eye=EYE, fps=10, style="redrawn"))
    lost_ = [f for f in got["faults"] if f["rule"] == "lostmark"]
    mouth = lost_[0] if len(lost_) == 1 else {}
    good = (mouth.get("loop") == "idle" and mouth.get("frames") == [2, 9] and mouth.get("eye") is False
            and abs(mouth.get("row", 0) - 16) <= 1 and abs(mouth.get("column", 0) - 15) <= 1 and mouth.get("px") == 3)
    print(f"findings gives the lost mouth's frames and place {'ok' if good else 'WRONG'}  {mouth}")
    ok &= good
    with tempfile.TemporaryDirectory() as d:
        strip, report = os.path.join(d, "idle.png"), os.path.join(d, "idle.json")
        _strip(frames, strip)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = pac.main(["--loop", f"idle={strip}", "--frame", "32", "--fps", "10", "--eye", EYE,
                             "--style", "redrawn", "--no-preview", "--json", report])
            same = pac.main(["--loop", f"idle={strip}", "--frame", "32", "--no-preview", "--json", strip])
        with open(report, encoding="utf-8") as fh:
            written = json.load(fh)
        good = (code == 1 and same == 2 and written["loops"]["idle"] == {"frames": 10, "width": 32, "height": 44}
                and [f["frames"] for f in written["faults"] if f["rule"] == "lostmark"] == [[2, 9]])
    print(f"--json writes the findings, refuses an input as its path {'ok' if good else 'WRONG'}  ({code}, {same})")
    ok &= good

    frames = [face_frame(k, n) for k in range(n)]           # a speck apart on frame 4, a badge in a new green on 7
    frames[4][1][1] = frames[4][1][2] = frames[4][2][1] = INK
    y = next(y for y, r in enumerate(frames[7]) if SKIN in r) + 3
    x = frames[7][y].index(SKIN)
    for yy in (y, y + 1):
        for xx in (x, x + 1):
            frames[7][yy][xx] = "#30c040"
    got = pac.findings({"idle": frames}, Spec(eye=EYE, fps=10, style="redrawn"))
    where = {f["rule"]: f.get("regions") for f in got["faults"]}
    good = (where.get("apart") == [{"frame": 4, "box": [1, 1, 2, 2]}]
            and where.get("added") == [{"frame": 7, "box": [y, x, y + 1, x + 1]}])
    print(f"findings gives a speck's and an added piece's regions {'ok' if good else 'WRONG'}  {where}")
    ok &= good

    def near(box, colour, frame):                         # a box within a pixel of where the frame draws colour
        ys, xs = zip(*[(y, x) for y, r in enumerate(frame) for x, v in enumerate(r) if v == colour])
        return all(abs(u - v) <= 1 for u, v in zip(box, (min(ys), min(xs), max(ys), max(xs))))

    lost = [face_frame(k, n, mouth=k not in (2, 9)) for k in range(n)]   # the mouth gone on 2 and 9, an eye on 4
    lost[4] = [[SKIN if v == EYE else v for v in r] for r in lost[4]]
    got = pac.findings({"idle": lost}, Spec(eye=EYE, fps=10, style="redrawn"))
    mouth = [r for f in got["faults"] if f["rule"] == "lostmark" for r in f.get("regions") or ()]
    eyes = [r for f in got["faults"] if f["rule"] == "eye" for r in f.get("regions") or ()]
    good = (sorted(r["frame"] for r in mouth) == [2, 9] and len(eyes) == 2 and {r["frame"] for r in eyes} == {4}
            and all(near(r["box"], MOUTH, face_frame(r["frame"], n)) for r in mouth)
            and all(abs(r["box"][0] - y) <= 1 and abs(r["box"][1] - x) <= 1 for r, (y, x) in
                    zip(sorted(eyes, key=lambda r: r["box"][1]), sorted(
                        ((y, x) for y, row in enumerate(face_frame(4, n)) for x, v in enumerate(row) if v == EYE),
                        key=lambda t: t[1]))))
    print(f"findings boxes where a lost mouth and a lost eye should be {'ok' if good else 'WRONG'}  {mouth} {eyes}")
    ok &= good

    walker, flier = creatures()                           # the far wing hidden 4 frames, a --mark gem lost or off
    L = copy.deepcopy(flier)
    L["move"][7] = L["move"][12] = flier_frame(0.5, "move")
    for k in range(8, 12):
        L["move"][k] = flier_frame(0.5, "move", hidden=True)
    wing = [r for f in pac.findings(L, Spec(eye=EYE, flier=True, shadow={SHADOW}))["faults"]
            if f["rule"] == "vanish" for r in f.get("regions") or ()]
    shown, hidden = flier_frame(0.5, "move"), flier_frame(0.5, "move", hidden=True)
    ys, xs = zip(*[(y, x) for y, r in enumerate(shown) for x, v in enumerate(r) if v != hidden[y][x]])
    gems = []
    for lose in (True, False):
        L = {a: _with_gem(v) for a, v in walker.items()}
        L["move"][5] = ([[FUR if v == GEM else v for v in r] for r in L["move"][5]] if lose
                        else _with_gem([walker_frame(5 / 16, "move")], dx=2)[0])
        gems.append([r for f in pac.findings(L, Spec(eye=EYE, marks=[GEM]))["faults"]
                     if f["rule"] == "mark" for r in f.get("regions") or ()])
    y = next(y for y, r in enumerate(_with_gem([walker_frame(5 / 16, "move")])[0]) if r[14] == GEM)
    good = (wing == [{"frame": 8, "box": [min(ys), min(xs), max(ys), max(xs)]}]
            and gems == [[{"frame": 5, "box": [y, 14, y, 14]}],
                         [{"frame": 4, "box": [y, 14, y, 14]}, {"frame": 5, "box": [y, 16, y, 16]}]])
    print(f"findings boxes a hidden far wing and a --mark gem lost or jumping {'ok' if good else 'WRONG'}  {wing} {gems}")
    ok &= good
    return ok & keep_list()


SPARK = "#fff4a0"


def _sparked(g, k):
    """A spark rising from the figure's side in frames 3-5, apart from it: an effect that comes and goes."""
    if k in (3, 4, 5):
        g[24 - (k - 3) * 2][3] = g[24 - (k - 3) * 2][4] = SPARK
    return g


def keep_list():
    """The keep list: features() reads the face's two eyes (may blink) and its mouth off the approved drawing, all
    kept; --keep then names the mouth wherever it is missing, even in most frames (no majority asked), lets a blink
    pass, and a spark apart from the figure, an apart fault in each frame it shows, is none inside a transient box.
    The command line writes the list and its picture, and refuses a malformed list."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    n = 10
    base = dict(eye=EYE, fps=10, style="redrawn")
    found = pac.features(face_frame(0, n), Spec(**base))
    kinds = [(f["kind"], f["keep"], f["blink"], f["px"]) for f in found["features"]]
    case("features lists two eyes and the mouth, kept", sorted(kinds) == [("mark", True, False, 3)]
         + [("mark", True, True, 1)] * 2, kinds)

    def run(frames, keep, **kw):
        lines = pac.check({"idle": frames}, Spec(**base, keep=keep, **kw))
        return lines, pac.fault_frames(lines, {"idle": frames}).get("idle", set())

    lines, where = run([face_frame(k, n, mouth=k not in (2, 9)) for k in range(n)], found)
    case("the mouth gone in frames 2 and 9 is named there", where == {2, 9} and all(
        x.startswith("keep:") for x in lines), lines)
    frames = [face_frame(k, n, mouth=k not in (2, 9)) for k in range(n)]
    got = pac.findings({"idle": frames}, Spec(**base, keep=found))
    mouth = [(y, x) for y, r in enumerate(face_frame(2, n, mouth=True)) for x, v in enumerate(r) if v == MOUTH]
    boxes = {r["frame"]: r["box"] for f in got["faults"] if f["rule"] == "keep" for r in f.get("regions", ())}
    case("its regions box where frames 2 and 9 should draw it", sorted(boxes) == [2, 9] and all(
        b[0] <= y <= b[2] and b[1] <= x <= b[3] for b in boxes.values() for y, x in mouth), boxes)
    lines, where = run([face_frame(k, n, mouth=k in (0, 5, 8, 9)) for k in range(n)], found)
    case("the mouth gone in 6 of 10 frames is still named", where == {1, 2, 3, 4, 6, 7}, sorted(where))
    lines, _ = run([face_frame(k, n, eyes=k != 5) for k in range(n)], found, glows_eye={"idle"})
    case("a blink (frame 5) passes", not lines, lines)

    def shrunk(k, keep):                                  # the 3 px mouth drawn as its first keep px
        f = face_frame(k, n)
        mouth = [(y, x) for y, r in enumerate(f) for x, v in enumerate(r) if v == MOUTH]
        for y, x in mouth[keep:]:
            f[y][x] = SKIN
        return f
    lines, where = run([shrunk(k, 1) if k in (2, 9) else face_frame(k, n) for k in range(n)], found)
    case("the mouth shrunk to a third (a dot) in 2 and 9 is named", where == {2, 9} and all(
        x.startswith("keep:") for x in lines), lines)
    lines, where = run([shrunk(k, 2) if k in (2, 9) else face_frame(k, n) for k in range(n)], found)
    case("  shrunk to two thirds it is the mouth", not where, lines)

    def doubled(k):                                       # a second mouth drawn on the cheek beside the first
        f = face_frame(k, n)
        mouth = [(y, x) for y, r in enumerate(f) for x, v in enumerate(r) if v == MOUTH]
        w = max(x for _, x in mouth) - min(x for _, x in mouth) + 2
        side = next(s for s in (w, -w) if all(f[y][x + s] == SKIN for y, x in mouth))
        for y, x in mouth:
            f[y][x + side] = MOUTH
        return f
    clean = [face_frame(k, n) for k in range(n)]
    twice = [doubled(k) if k in (3, 7) else face_frame(k, n) for k in range(n)]
    lines, where = run(twice, found)
    case("a mouth drawn twice in frames 3 and 7 is named there", where == {3, 7} and all(
        x.startswith("doubled:") for x in lines), lines)
    import repair_sheet as rs
    out, log = rs.repair(twice, Spec(**base, keep=found))
    case("and its copy painted over, the other frames untouched", out == clean and len(log["repairs"]) == 2,
         (log["repairs"], log["skipped"]))
    sparked = [_sparked(face_frame(k, n), k) for k in range(n)]
    lines, where = run(sparked, found)
    case("an undeclared spark is apart where it shows", where == {3, 4, 5} and all(
        x.startswith("apart:") for x in lines), lines)
    lines, _ = run(sparked, dict(found, transient=[{"name": "spark", "box": [18, 1, 25, 6]}]))
    case("the same spark inside a transient box passes", not lines, lines)

    def jaw(k, mouth=True, speck=False):                  # the mouth drawn at the face's edge, against its outline
        f = face_frame(k, n, mouth=False)
        y = [y for y, r in enumerate(face_frame(k, n)) if MOUTH in r][0] - 1
        if mouth:
            right = max(x for x, v in enumerate(f[y]) if v == SKIN)
            for x in range(right - 2, right + 1):
                f[y][x] = MOUTH
        if speck:                                         # a lone shading pixel against the outline
            y = next(y for y in range(len(f)) if SKIN in f[y])
            x = f[y].index(SKIN)
            f[y][x] = MOUTH
        return f
    def whites(k, joined=False, gone=False, brow=False, blank=False):   # a dark pupil, a white beside it
        """gone: the white and the pupil painted over; blank: the pupil alone; joined: the pupil touches the
        outline; brow: a brow over them."""
        f = face_frame(k, n, eyes=False)
        y = next(y for y, r in enumerate(f) if LID in r)
        f[y] = [SKIN if v == LID else v for v in f[y]]
        left = f[y].index(SKIN)
        f[y][left + 1], f[y][left + 2] = (SKIN, SKIN) if gone else (SKIN if blank else DARK, EYE_WHITE)
        if joined:                                        # the brim drawn down: the pupil touches the outline
            f[y][left] = INK
        if brow:                                          # a brow over the eye in another dark, one mark with it
            f[y - 1][left + 1] = f[y - 1][left + 2] = BROW
        return f
    dark = dict(base, eye=DARK)
    lit = pac.features(whites(0), Spec(**dark))
    eyes = [f for f in lit["features"] if f["blink"] and f["keep"]]
    case("a dark eye with a white beside it is kept", len(eyes) == 1, [(f["box"], f["px"]) for f in lit["features"]])
    joined = (1, 3, 4, 6, 7)
    lines = pac.check({"idle": [whites(k, joined=k in joined) for k in range(n)]}, Spec(**dark, keep=lit))
    case("  its pupil joined to the outline in 5 frames is still it", not lines, lines)
    erased = [whites(k, joined=k in joined, gone=k in (2, 5, 8)) for k in range(n)]
    lines = pac.check({"idle": erased}, Spec(**dark, keep=lit))
    where = pac.fault_frames(lines, {"idle": erased}).get("idle", set())
    case("  erased with its white in 2, 5 and 8 it is named there", where == {2, 5, 8}, lines)
    browed = pac.features(whites(0, brow=True), Spec(**dark))
    lines = pac.check({"idle": [whites(k, brow=True) for k in range(n)]}, Spec(**dark, keep=browed))
    case("  with a brow over it, a loop holding it is clean", not lines, lines)
    blanked = [whites(k, brow=True, blank=k in (2, 5, 8)) for k in range(n)]
    lines = pac.check({"idle": blanked}, Spec(**dark, keep=browed))
    where = pac.fault_frames(lines, {"idle": blanked}).get("idle", set())
    case("  its pupil painted over in 2, 5 and 8, white and brow left, named", where == {2, 5, 8}, lines)
    out, log = rs.repair(blanked, Spec(**dark, keep=browed))
    case("  and drawn back there, the other frames untouched", not pac.check({"idle": out}, Spec(
        **dark, keep=browed)) and sorted(r["frame"] for r in log["repairs"]) == [2, 5, 8] and all(
        out[k] == blanked[k] for k in range(n) if k not in (2, 5, 8)), (log["repairs"], log["skipped"]))
    bare = [whites(k, brow=True, gone=k in (2, 5, 8)) for k in range(n)]
    lines = pac.check({"idle": bare}, Spec(**dark, keep=browed))
    where = pac.fault_frames(lines, {"idle": bare}).get("idle", set())
    case("  white and pupil painted over in 2, 5 and 8, the brow left, named", where == {2, 5, 8}, lines)
    out, log = rs.repair(bare, Spec(**dark, keep=browed))
    case("  and drawn back there", not pac.check({"idle": out}, Spec(**dark, keep=browed)) and sorted(
        r["frame"] for r in log["repairs"]) == [2, 5, 8], (log["repairs"], log["skipped"]))

    low = pac.features(jaw(0), Spec(**base))
    marks = [f for f in low["features"] if f["kind"] == "mark" and not f["blink"]]
    case("a mouth against the jaw's outline is read as a mark", len(marks) == 1 and marks[0]["px"] >= 2, marks)
    lines, where = run([jaw(k, mouth=k not in (2, 9)) for k in range(n)], low)
    case("and named where it is gone (frames 2 and 9)", where == {2, 9}, sorted(where))
    lone = pac.features(jaw(0, speck=True), Spec(**base))
    case("a lone 1-px pixel against the outline is no mark", len(lone["features"]) == len(low["features"]),
         [(f["box"], f["px"]) for f in lone["features"]])

    with tempfile.TemporaryDirectory() as d:
        strip = os.path.join(d, "idle.png")
        _strip([face_frame(k, n, mouth=k not in (2, 9)) for k in range(n)], strip)
        args = ["--loop", f"idle={strip}", "--frame", "32", "--fps", "10", "--eye", EYE, "--style", "redrawn"]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            listed = pac.main(args + ["--features", "--out", d, "--name", "face"])
            keep = os.path.join(d, "face_features.json")
            checked = pac.main(args + ["--keep", keep, "--no-preview", "--json", os.path.join(d, "out.json")])
            bad = os.path.join(d, "bad.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write('{"anchor": [1, 2], "features": [{"kind": "blob", "box": [0, 0, 1, 1], "px": 1}]}')
            refused = pac.main(args + ["--keep", bad, "--no-preview"])
        with open(os.path.join(d, "out.json"), encoding="utf-8") as fh:
            got = [(f["rule"], f["frames"]) for f in json.load(fh)["faults"]]
        case("--features writes the list and picture, --keep reads it", listed == 0 and checked == 1 and os.path.isfile(
            os.path.join(d, "face_features.png")) and got == [("keep", [2, 9])], (listed, checked, got))
        case("--keep refuses a malformed list", refused == 2, refused)
    return ok & keep_candidates() & keep_parts()


def keep_parts():
    """Limbs: a 60 px figure with two legs and an arm (a generated boy's size) gives them as parts thinner than its
    body, kept; a loop that holds them all is clean; a part erased in frames 2 and 9 is named there, and the repair
    draws it back from the nearest frame, the other frames untouched."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    g = [[None] * 44 for _ in range(64)]
    _disc(g, 20, 24, 12, 16, ROBE)                        # the body
    for y in range(38, 61):                               # two legs apart, thinner than the opening (7 px)
        for x in list(range(13, 17)) + list(range(23, 27)):
            g[y][x] = ROBE
    for y in range(21, 25):                               # an arm held out
        for x in range(31, 41):
            g[y][x] = SKIN
    g[14][22] = EYE
    base = _outline(g)
    spec = dict(eye=EYE, fps=10, style="redrawn")
    found = pac.features(base, Spec(**spec))
    parts = [f for f in found["features"] if f["kind"] == "part"]
    case("the legs and the arm are parts, kept", len(parts) == 3 and all(f["keep"] for f in parts),
         [(f["box"], f["px"]) for f in parts])
    n = 12
    frames = [[list(r) for r in base] for _ in range(n)]
    lines = pac.check({"idle": frames}, Spec(**spec, keep=found))
    case("a loop holding every part is clean", not [x for x in lines if x.startswith("keep:")], lines)
    part = max(parts, key=lambda f: f["px"])
    broken = [[list(r) for r in f] for f in frames]
    for k in (2, 9):
        for y, x in part["cells"]:
            broken[k][y][x] = None
    lines = pac.check({"idle": broken}, Spec(**spec, keep=found))
    where = pac.fault_frames([x for x in lines if x.startswith("keep:")], {"idle": broken}).get("idle", set())
    case("a part erased in frames 2 and 9 is named there", where == {2, 9}, lines)
    import repair_sheet as rs
    out, log = rs.repair(broken, Spec(**spec, keep=found))
    case("and drawn back, the other frames untouched", out == frames and len(log["repairs"]) == 2,
         (log["repairs"], log["skipped"]))
    short = [[None] * 44 for _ in range(64)]              # the arm drawn half as long, its outline closed round it
    for y, r in enumerate(g):
        for x, v in enumerate(r):
            short[y][x] = None if v == SKIN and x >= 36 else v
    short = _outline(short)
    cut = [[list(r) for r in (short if k in (2, 9) else f)] for k, f in enumerate(frames)]
    lines = pac.check({"idle": cut}, Spec(**spec, keep=found))
    where = pac.fault_frames([x for x in lines if x.startswith("keep:")], {"idle": cut}).get("idle", set())
    case("an arm half as long in frames 2 and 9 is named cut there", where == {2, 9} and any(
        "cut short" in x for x in lines), lines)
    out, log = rs.repair(cut, Spec(**spec, keep=found))
    case("and drawn back whole", not [x for x in pac.check({"idle": out}, Spec(**spec, keep=found))
                                      if x.startswith("keep:")], log["repairs"])
    return ok & keep_named() & keep_accessory() & keep_band() & keep_pieces() & keep_swaying() & keep_walking()


KNOT = "#c8403a"


def accessory_frame(knot=KNOT):
    """A 64 px figure with a headband's knot on its back: a red knot 5 px wide and 3 tall, a strand 1 px wide
    hanging from it, outlined, their outline more of the part than their red (a generated fighter's knot: 11 of
    27). knot: its colour (None: erased, the outline left)."""
    g = [[None] * 44 for _ in range(64)]
    _disc(g, 22, 24, 12, 16, ROBE)
    for y in range(38, 61):
        for x in list(range(15, 19)) + list(range(25, 29)):
            g[y][x] = ROBE
    g[14][24] = EYE
    cells = [(y, x) for y in range(16, 19) for x in range(5, 10)] + [(y, 6) for y in range(19, 25)]
    for y, x in cells:
        g[y][x] = KNOT
    g = _outline(g)
    for y, x in cells:
        g[y][x] = knot
    return g


def keep_accessory():
    """An accessory whose outline outnumbers nothing but its own colour (a headband's knot): kept as a part with a
    core (_part_core), named when its colour is lost while its outline stays, whether erased to air or redrawn in
    the robe's colour, in two frames apart or two side by side (the cut-short test needs a whole neighbour each side);
    a knot drawn 30 off in a channel passes; the repair draws it back."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    base = accessory_frame()
    spec = dict(eye=EYE, fps=10, style="redrawn")
    found = pac.features(base, Spec(**spec))
    read = pac.read_keep(found)["features"]
    knot = [f for f in read if f["kind"] == "part" and f["box"][1] < 12]
    case("the knot is a kept part with a core", len(knot) == 1 and knot[0]["keep"] and "core" in knot[0],
         [(f["kind"], f["box"], f["keep"], "core" in f) for f in read])
    n = 12
    frames = [[list(r) for r in base] for _ in range(n)]
    lines = pac.check({"idle": frames}, Spec(**spec, keep=found))
    case("a loop holding it is clean", not [x for x in lines if x.startswith("keep:")], lines)
    import repair_sheet as rs
    for what, colour in (("erased, its outline left", None), ("redrawn in the robe's colour", ROBE)):
        for at in ((2, 9), (4, 5)):
            broken = [[list(r) for r in (accessory_frame(colour) if k in at else f)] for k, f in enumerate(frames)]
            lines = pac.check({"idle": broken}, Spec(**spec, keep=found))
            where = pac.fault_frames([x for x in lines if x.startswith("keep:")], {"idle": broken}).get("idle", set())
            case(f"its colour {what} in {at[0]}, {at[1]}: named there", where == set(at), lines)
        out, log = rs.repair(broken, Spec(**spec, keep=found))
        case("  and drawn back, the other frames untouched", out == frames and len(log["repairs"]) == 2,
             (log["repairs"], log["skipped"], [k for k in range(n) if out[k] != frames[k]]))
    near = [[list(r) for r in (accessory_frame("#aa5e58") if k in (2, 9) else f)] for k, f in enumerate(frames)]
    lines = pac.check({"idle": near}, Spec(**spec, keep=found))
    case("its colour 30 off in a channel passes", not [x for x in lines if x.startswith("keep:")], lines)
    return ok


BAND_HAIR = "#3a2a50"


def band_frame(band=KNOT):
    """A 64 px figure whose head wears a headband: hair above, the face below with the eye, and between them a red
    row 11 px long, 1 tall, that neither closes in (a generated fighter's headband). band: its colour."""
    g = [[None] * 44 for _ in range(64)]
    _disc(g, 22, 40, 10, 16, ROBE)
    _disc(g, 24, 14, 8, 8, SKIN)
    for y in range(4, 11):
        for x in range(44):
            if g[y][x] == SKIN:
                g[y][x] = BAND_HAIR
    g[14][27] = EYE
    g = _outline(g)
    for x in range(19, 30):
        g[11][x] = band
    return g


def keep_named():
    """What must stay named by eye, a box on the drawing (named_part): a mouth in the eye's own dark, one eye and a hand
    resting on the robe, which the drawing's own reading either took for something that may blink or did not list at
    all. Each erased on its own poses is named there and nowhere else, and drawn back; `leave` lets a pose keep its own
    drawing of one; one lost on most poses is drawn from the drawing on every pose, so it does not flicker."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    n, hand = 8, {(y, x) for y in range(27, 31) for x in range(13, 18)}

    def pose(k, lose=()):
        bob = 1 if (k * 4 // n) % 2 else 0
        g = [[None] * 32 for _ in range(44)]
        _disc(g, 16, 31, 9, 11, ROBE)
        _disc(g, 16, 13 + bob, 7, 7, SKIN)
        if "hand" not in lose:
            for y, x in hand:
                g[y][x] = SKIN
        for name, x in (("left eye", 13), ("right eye", 19)):
            for y in (11, 12):
                g[y + bob][x] = SKIN if name in lose else EYE
        if "mouth" not in lose:
            for x in (15, 16, 17):
                g[16 + bob][x] = EYE
        return _outline(g)

    ref, truth = pose(0), [pose(k) for k in range(n)]
    boxes = {"left eye": (11, 13, 12, 13), "right eye": (11, 19, 12, 19), "mouth": (16, 15, 16, 17),
             "hand": (27, 13, 30, 17)}

    def listed(leave=()):
        feats = [pac.named_part(ref, name, box, i + 1) for i, (name, box) in enumerate(boxes.items())]
        for f in feats:
            f["leave"] = [k for name, k in leave if name == f["name"]]
        found = pac.features(ref, Spec(fps=10, style="redrawn"))
        return Spec(fps=10, style="redrawn", keep=pac.read_keep({**found, "features": feats}))

    def named(frames, spec):
        out = {}
        for x in pac.kept({"idle": frames}, spec):
            out.setdefault(x.detail["name"], set()).update(pac.fault_frames([x], {"idle": frames}).get("idle", set()))
        return out

    import repair_sheet as rs
    case("named by eye, a loop that holds them all is clean", not named(truth, listed()), named(truth, listed()))
    gone = {2: ("mouth",), 6: ("mouth",), 4: ("left eye",), 3: ("hand",)}
    broken = [pose(k, gone.get(k, ())) for k in range(n)]
    want = {"mouth": {2, 6}, "left eye": {4}, "hand": {3}}
    case("each named where it was erased, nowhere else", named(broken, listed()) == want, named(broken, listed()))
    out, log = rs.repair(broken, listed())
    case("  and drawn back, pixel for pixel", out == truth, [k for k in range(n) if out[k] != truth[k]])
    left = listed([("left eye", 4), ("hand", 3)])
    case("the poses left on purpose are not named", named(broken, left) == {"mouth": {2, 6}}, named(broken, left))
    most = [pose(k, () if k == 5 else ("hand",)) for k in range(n)]
    out, log = rs.repair(most, listed())
    case("lost on most poses: from the drawing on every pose", out == truth and {r["donor"] for r in log[
        "repairs"]} == {"drawing"}, [(r["frame"], r["donor"]) for r in log["repairs"]])
    refused = []
    for box in ((11, 13, 12, 40), (0, 0, 1, 1)):
        try:
            pac.named_part(ref, "x", box, 1)
        except ValueError as e:
            refused.append(str(e))
    case("a box off the drawing or on air is refused", len(refused) == 2, refused)
    bare = [[list(r) for r in f] for f in truth]          # an edge the drawing itself leaves open is its style
    for f in bare:
        for y in range(20, 40):
            row = [x for x in range(32) if f[y][x] is not None]
            f[y][row[0]] = ROBE if row else None
    plain, own = ([x for x in pac.check({"idle": bare}, Spec(fps=10, ink={INK}, ref=r)) if x.startswith("outline")]
                  for r in (None, bare[0]))
    case("an outline the drawing leaves open itself is no fault", len(plain) == n and not own, (len(plain), own))
    return ok


def keep_band():
    """A band across the head (_bands): no mark and no part, kept as a band beside the face, named when redrawn in
    the hair's or the face's colour (a red headband redrawn in the skin under it is under KEEP_COLOUR off it), passed
    30 off in a channel, drawn back by the repair; without the eye it is listed unkept."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    base = band_frame()
    spec = dict(eye=EYE, fps=10, style="redrawn")
    found = pac.features(base, Spec(**spec))
    bands = [f for f in found["features"] if f.get("band")]
    case("the headband is one kept band", len(bands) == 1 and bands[0]["keep"] and bands[0]["box"] == [11, 19, 11, 29],
         [(f["kind"], f["box"], f["keep"]) for f in found["features"]])
    blind = [f["keep"] for f in pac.features(base, Spec(fps=10, style="redrawn"))["features"] if f.get("band")]
    case("without the eye it is listed, unkept", blind == [False], blind)
    n = 12
    frames = [[list(r) for r in base] for _ in range(n)]
    lines = pac.check({"idle": frames}, Spec(**spec, keep=found))
    case("a loop holding it is clean", not [x for x in lines if x.startswith("keep:")], lines)
    import repair_sheet as rs
    for what, colour, at in (("the hair's", BAND_HAIR, (2, 9)), ("the face's", SKIN, (4, 5))):
        broken = [[list(r) for r in (band_frame(colour) if k in at else f)] for k, f in enumerate(frames)]
        lines = pac.check({"idle": broken}, Spec(**spec, keep=found))
        where = pac.fault_frames([x for x in lines if x.startswith("keep:")], {"idle": broken}).get("idle", set())
        case(f"redrawn in {what} colour in {at[0]}, {at[1]}: named there", where == set(at), lines)
        out, log = rs.repair(broken, Spec(**spec, keep=found))
        case("  and drawn back, the other frames untouched", out == frames and len(log["repairs"]) == 2,
             (log["repairs"], log["skipped"], [k for k in range(n) if out[k] != frames[k]]))
    near = [[list(r) for r in (band_frame("#aa5e58") if k in (2, 9) else f)] for k, f in enumerate(frames)]
    lines = pac.check({"idle": near}, Spec(**spec, keep=found))
    case("its colour 30 off in a channel passes", not [x for x in lines if x.startswith("keep:")], lines)
    half = band_frame(BAND_HAIR)                          # lost on every pose, one drawing a part of it
    for x in range(19, 25):
        half[11][x] = KNOT
    capped = [[list(r) for r in (half if k == 0 else band_frame(BAND_HAIR))] for k in range(n)]
    out, log = rs.repair(capped, Spec(**spec, keep=found))
    case("no pose holds it whole: drawn from the drawing on every one", out == frames
         and {r["donor"] for r in log["repairs"]} == {"drawing"}, (log["repairs"][:2], log["skipped"][:2]))
    return ok


GEM, GEM_LIGHT = "#40e0ff", "#ffffff"


def gem_frame(k, gems=((8, 17),), crystal=False, drop=()):
    """A 28 px figure bobbing a pixel, with 2x2 gems floating apart from it, moving with it (at (row, column) on
    frame 0); crystal: the figure holds a crystal of the gems' colour beside the first; drop: the gems left out."""
    bob = [0, 0, 1, 1, 1, 1, 0, 0][k % 8]
    f = [[None] * 28 for _ in range(28)]
    for y in range(6 + bob, 26):
        for x in range(4, 14):
            f[y][x] = INK if (y in (6 + bob, 25) or x in (4, 13)) else (SKIN if y < 12 + bob else ROBE)
    if crystal:
        for y in range(8 + bob, 13 + bob):
            f[y][14] = INK
            f[y][15] = GEM
    for i, (gy, gx) in enumerate(gems):
        if i in drop:
            continue
        for y, x in ((0, 0), (0, 1), (1, 0), (1, 1)):
            f[gy + bob + y][gx + x] = GEM_LIGHT if (y, x) == (0, 0) else GEM
    return f


def keep_pieces():
    """A piece apart from the figure (a floating gem), ticked kept: found as a piece of the pose apart from the
    figure near its place (_pieces_found), not as any pixel of its colour there, so a gem erased beside a crystal of
    its colour the figure holds is named; a loop holding it is clean; each of two gems 6 px apart is its own."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    spec = dict(fps=8, style="redrawn")

    def ticked(frame):
        found = pac.features(frame, Spec(**spec))
        for f in found["features"]:
            f["keep"] = f["kind"] == "piece"
        return found

    def named(frames, keep):
        lines = [x for x in pac.check({"idle": frames}, Spec(**spec, keep=keep)) if x.startswith("keep:")]
        return {k: sorted(v) for k, v in ((x.split("'")[1], pac.fault_frames([x], {"idle": frames}).get("idle", set()))
                                          for x in lines)}

    for crystal in (False, True):
        keep = ticked(gem_frame(0, crystal=crystal))
        clean = [gem_frame(k, crystal=crystal) for k in range(8)]
        broken = [gem_frame(k, crystal=crystal, drop=(0,) if k in (2, 5) else ()) for k in range(8)]
        where = " beside a crystal of its colour" if crystal else ""
        case(f"a floating gem{where}: clean loop clean", not named(clean, keep), named(clean, keep))
        case(f"  erased in 2 and 5: named there", list(named(broken, keep).values()) == [[2, 5]], named(broken, keep))
    two = ((8, 17), (8, 23))
    keep = ticked(gem_frame(0, gems=two))
    broken = [gem_frame(k, gems=two, drop=(1,) if k == 3 else ()) for k in range(8)]
    got = named(broken, keep)
    far = [f for f in keep["features"] if f["kind"] == "piece" and f["box"][1] >= 23]
    case("two gems 6 px apart, one erased: that one alone", len(far) == 1 and got == {
        f"feature {far[0]['id']}": [3]}, (got, [(f["id"], f["box"]) for f in keep["features"]]))
    return ok


def walking_frame(k, drop=()):
    """A 64 px figure walking in place: two legs of one colour swinging from the hip, the foot up to 8 px forward
    while the other's goes back, and an arm swinging against the near leg. drop: the parts left out ('back',
    'front', 'arm')."""
    s = [0, 3, 6, 8, 6, 3, 0, -3, -6, -8][k]
    leg = "#3a3050"
    g = [[None] * 56 for _ in range(66)]
    if "back" not in drop:
        _line(g, 20, 38, 20 - s, 62, leg, width=3)
    _disc(g, 26, 28, 10, 13, ROBE)
    _disc(g, 26, 10, 7, 7, SKIN)
    g[9][29] = EYE
    if "front" not in drop:
        _line(g, 30, 38, 30 + s, 62, leg, width=3)
    if "arm" not in drop:
        _line(g, 36, 22, 44 - s, 36, SKIN, width=3)
    rnd = random.Random(k)
    for y, r in enumerate(g):
        for x, v in enumerate(r):
            if v == ROBE and rnd.random() < 0.3:
                r[x] = ROBE_GRAIN
    return _outline(g)


def keep_walking():
    """Kept limbs swinging round their joints, as a walk's do: followed by their surroundings alone they were named
    missing where they swing far (an arm 6 px off at the hand, a leg 6 px at the foot). A part not where its
    surroundings sit is turned round where it meets the figure (_part_swung): the walk is clean, and each limb
    erased in frames 2 and 7 is named there alone, the legs one colour, so the other leg must not stand in."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    n = 10
    spec = dict(eye=EYE, fps=10, style="redrawn")
    found = pac.features(walking_frame(0), Spec(**spec))
    parts = {f["id"]: f for f in found["features"] if f["kind"] == "part" and f["keep"]}

    def named(frames):
        lines = [x for x in pac.check({"idle": frames}, Spec(**spec, keep=found)) if x.startswith("keep:")]
        return {fid: pac.fault_frames([x for x in lines if f"'feature {fid}'" in x], {"idle": frames}).get("idle", set())
                for fid in parts}
    sound = named([walking_frame(k) for k in range(n)])
    case("two legs and an arm swinging, kept: the walk is clean", len(parts) == 3 and not any(sound.values()), sound)
    for drop in ("back", "front", "arm"):
        gone = named([walking_frame(k, drop=(drop,) if k in (2, 7) else ()) for k in range(n)])
        hit = [i for i, v in gone.items() if v == {2, 7}]
        case(f"the {drop} limb erased in 2 and 7: named there alone", len(hit) == 1 and not any(
            v for i, v in gone.items() if i != hit[0]), gone)
    import repair_sheet as rs                             # as a travel loop: a limb not found may be posed otherwise
    broken = [walking_frame(k, drop=("arm",) if k in (2, 7) else ()) for k in range(n)]
    lines = [x for x in pac.check({"move": broken}, Spec(**spec, keep=found)) if x.startswith("keep:")]
    out, log = rs.repair(broken, Spec(**spec, keep=found), name="move")
    case("in a walk it is not found as drawn, lost or posed", len(lines) == 1 and "posed otherwise" in lines[0]
         and "missing" not in lines[0], lines)
    case("and the repair draws no limb in a walk, the frames get a prompt", out == broken and not log["repairs"]
         and [r["frame"] for r in log["redraw"]] == [2, 7], (log["repairs"], log["redraw"][:1]))
    redrawn = [walking_frame(k) for k in range(n)]        # frames 4 and 5 draw the eye in another dark
    for k in (4, 5):
        redrawn[k] = [["#222a3a" if v == EYE else v for v in r] for r in redrawn[k]]
    eye_kept = dict(found, features=[dict(f, keep=f["keep"] or f["blink"]) for f in found["features"]])
    lines = [x for x in pac.check({"move": redrawn}, Spec(**spec, keep=eye_kept)) if x.split(":")[0] in (
        "eye", "keep")]
    case("an eye kept, drawn in another dark: no eye fault", any(f["blink"] and f["keep"] for f in
         eye_kept["features"]) and not lines, lines)
    return ok


def swaying_frame(k, mouth=True, stud=True):
    """A broad body with a small head swaying up to 8 px sideways on its own and an arm whose hand, a gold stud on
    it, swings up to 9 px: a part moving farther from the whole figure's move than a kept mark is first looked for."""
    sway = [0, 2, 4, 6, 8, 8, 6, 4, 2, 0][k]
    hand = [0, 2, 3, 5, 6, 6, 5, 3, 2, 0][k] * 3 // 2
    g = [[None] * 72 for _ in range(66)]
    _disc(g, 32, 44, 18, 20, ROBE)
    _disc(g, 32 + sway, 14, 7, 7, SKIN)
    _line(g, 50, 30, 56 + hand, 50, SKIN, width=3)
    _disc(g, 56 + hand, 52, 3, 3, SKIN)
    rnd = random.Random(k)
    for y, r in enumerate(g):
        for x, v in enumerate(r):
            if v == ROBE and rnd.random() < 0.3:
                r[x] = ROBE_GRAIN
    for x in (29, 35):
        g[13][x + sway] = EYE
    if mouth:
        for x in (31, 32, 33):
            g[17][x + sway] = MOUTH
    if stud:
        g[52][56 + hand] = g[52][57 + hand] = STUD
    return _outline(g)


def keep_swaying():
    """A kept mark on a part moving on its own: the mouth on a head swaying 8 px, a stud on a hand swinging 9 px
    (marks looked for within 2 px of where their surroundings sit, searched 2 px round the whole figure's move, were
    named off or missing on frames that show them). Their surroundings are looked for farther when not near
    (KEEP_WIDE): the loop is clean, and each erased in frames 2 and 6 is named there alone."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    n = 10
    spec = dict(eye=EYE, fps=10, style="redrawn")
    found = pac.features(swaying_frame(0), Spec(**spec))
    found["features"] = [dict(f, keep=f["kind"] == "mark") for f in found["features"]]   # the arm: a part, not here
    marks = {f["id"]: f for f in found["features"] if f["keep"]}

    def named(frames):
        lines = [x for x in pac.check({"idle": frames}, Spec(**spec, keep=found)) if x.startswith("keep:")]
        return {fid: pac.fault_frames([x for x in lines if f"'feature {fid}'" in x], {"idle": frames}).get("idle", set())
                for fid in marks}
    sound = named([swaying_frame(k) for k in range(n)])
    case("a head swaying 8 px and a hand 9 px, their marks kept", len(marks) == 4 and not any(sound.values()), sound)
    mouth = next(i for i, f in marks.items() if f["colour"] == MOUTH)
    stud = next(i for i, f in marks.items() if f["colour"] == STUD)
    gone = named([swaying_frame(k, mouth=k not in (2, 6)) for k in range(n)])
    case("the swaying head's mouth erased in 2 and 6: named there", gone[mouth] == {2, 6} and not any(
        v for i, v in gone.items() if i != mouth), gone)
    gone = named([swaying_frame(k, stud=k not in (2, 6)) for k in range(n)])
    case("the swinging hand's stud erased in 2 and 6: named there", gone[stud] == {2, 6} and not any(
        v for i, v in gone.items() if i != stud), gone)
    return ok


SHADE, STUD, HAIR ="#d8a880", "#e0c040", "#4a3020"     # a skin shade under 40 off SKIN; a gold stud; a fringe


def keep_candidates():
    """What the keep list proposes. A face painted in two skins, its mouth against the shade, gives the mouth (a
    patch is a colour and its near tones). With the eye, the face's marks are kept and a stud on the robe is listed
    unkept; without it, given the frames, a mark they hold in most poses is kept and one in 3 of 10 is not. Two
    marks nearer than the keep check's reach are one feature; on a 160 px figure that reach is the followed one
    (KEEP_FINE), so the eyes 5 px from the mouth stay their own and the mouth gone in frames 2 and 9 is named. Eyes
    under a fringe of hair, which no patch closes in, are read on the face's edge, kept, and named in the frames
    where they are shut."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"keep     {name:52s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    def shaded(k, n, mouth=True, stud=True):
        g = face_frame(k, n, mouth=mouth)
        top = [y for y, r in enumerate(g) if SKIN in r][0]
        for y in range(top + 7, len(g)):                  # the jaw's right side in the shade, against the mouth
            for x in range(17, len(g[0])):
                if g[y][x] == SKIN:
                    g[y][x] = SHADE
        if stud:
            g[33][11] = g[33][12] = STUD
        return g

    n = 10
    marks = [f for f in pac.features(shaded(0, n), Spec(fps=10, style="redrawn"))["features"]
             if f["kind"] == "mark" and f["colour"] == MOUTH]
    case("a mouth against the jaw's shade is read", len(marks) == 1 and marks[0]["px"] == 3, marks)

    found = pac.features(shaded(0, n), Spec(eye=EYE, fps=10, style="redrawn"))
    kept = sorted((f["colour"], f["keep"]) for f in found["features"] if f["kind"] == "mark")
    want = sorted([(EYE, True), (EYE, True), (MOUTH, True), (STUD, False)])
    case("with the eye the face is kept, the robe's stud not", kept == want, kept)

    some = [shaded(k, n, stud=k in (1, 4, 7)) for k in range(n)]
    found = pac.features(shaded(0, n), Spec(fps=10, style="redrawn"), {"idle": some})
    kept = sorted((f["colour"], f["keep"]) for f in found["features"] if f["kind"] == "mark")
    case("without it a stud in 3 of 10 frames is not kept", kept == want, kept)

    g = face_frame(0, n, mouth=False)
    y = [y for y, r in enumerate(g) if EYE in r][0] + 4
    g[y][14] = g[y][16] = MOUTH                           # two dots 2 px apart: one feature
    marks = [f for f in pac.features(g, Spec(fps=10, style="redrawn"))["features"] if f["colour"] == MOUTH]
    case("two marks nearer than the keep check's reach are one", len(marks) == 1 and marks[0]["box"][3] - marks[0][
        "box"][1] == 2, marks)

    def tall(k, mouth=True):                              # the face on a 160 px figure: the eyes 5 px from the mouth,
        g = [list(r) for r in face_frame(k, n, mouth=mouth)]   # within a whole-figure reach (6.4 px), outside the
        last = max(y for y, r in enumerate(g) if any(v is not None for v in r))   # followed one (2.6 px)
        g = g[:last]
        eyes = [(y, x) for y, r in enumerate(g[:-1]) for x, v in enumerate(r) if v == EYE and g[y + 1][x] == SKIN]
        for y, x in eyes:                                 # each eye 2 px tall, as a mark is 2 px at least here
            g[y + 1][x] = EYE
        while len(g) < 159:
            g.append([None] * 12 + [INK] + [ROBE] * 7 + [INK] + [None] * 11)
        g.append([None] * 12 + [INK] * 9 + [None] * 11)
        return g
    found = pac.features(tall(0), Spec(eye=EYE, fps=10, style="redrawn"))
    kept = sorted((f["blink"], f["px"]) for f in found["features"] if f["keep"] and f["kind"] == "mark")
    case("on a tall figure the eyes and the mouth stay apart", kept == [(False, 3), (True, 2), (True, 2)], kept)
    frames = [tall(k, mouth=k not in (2, 9)) for k in range(n)]
    lines = pac.check({"idle": frames}, Spec(eye=EYE, fps=10, style="redrawn", keep=found))
    where = pac.fault_frames([x for x in lines if x.startswith("keep:")], {"idle": frames}).get("idle", set())
    case("and the mouth gone in frames 2 and 9 is named there", where == {2, 9}, lines)

    def fringe(k, eyes=True):                             # hair down to the eyes: they touch it, not closed in
        g = face_frame(k, n, eyes=eyes)
        row = [y for y, r in enumerate(g) if EYE in r or LID in r][0]
        for y in range(row):
            g[y] = [HAIR if v == SKIN else v for v in g[y]]
        return g
    found = pac.features(fringe(0), Spec(eye=EYE, fps=10, style="redrawn"))
    eyes = [f for f in found["features"] if f["keep"] and f["blink"]]
    case("eyes under the hair line are read and kept", len(eyes) == 2, found["features"])
    frames = [fringe(k, eyes=k not in (1, 4, 7)) for k in range(n)]
    lines = pac.check({"idle": frames}, Spec(eye=EYE, fps=10, style="redrawn", keep=found))
    where = pac.fault_frames(lines, {"idle": frames}).get("idle", set())
    case("and named where they are shut (1, 4, 7)", where == {1, 4, 7} and sum(
        x.startswith("keep:") for x in lines) == 2, lines)
    return ok


def redrawn_cases():
    """--style redrawn. The walker's idle redrawn on every pose at 8 fps passes (no shimmer, no choppy: its grain is
    new on purpose); the plain walker's idle as 6 poses held 9 frames at 30 fps, its body still while the head and
    tail step, is stepped; --style takes pixel or redrawn only."""
    ok = True
    f = pac.check({"idle": _redrawn_idle()}, Spec(eye=EYE, fps=8, style="redrawn"))
    print(f"clean redrawn idle (a new grain every pose, 8 fps) passes"
          f"{'' if not f else ': NO, FALSE ALARM: ' + '; '.join(f[:3])}")
    ok &= not f
    held = [walker_frame(p / 6, "idle") for p in range(6) for _ in range(9)]
    warned = []
    f = pac.check({"idle": held}, Spec(eye=EYE, style="redrawn"), warned)
    hit = any(x.startswith("warn: stepped:") for x in warned) and not any(x.startswith("stepped:") for x in f)
    print(f"stepped  on redrawn {'warned, not a fault' if hit else 'WRONG'}  (motion is judged by playing it)")
    ok &= hit

    def studded(skip):                                    # the walker's idle with a 2-px stud on its belly, left
        out = []                                          # out of the frames in skip
        for k in range(24):
            g = walker_frame(k / 24, "idle")
            if k not in skip:
                g[13][14] = g[13][15] = DARK
            out.append(g)
        return out
    spec = Spec(eye=EYE, style="redrawn")
    lost = [x for x in pac.check({"idle": studded({5, 11, 17})}, spec) if x.startswith("lostmark:")]
    print(f"lostmark on redrawn {'caught' if lost else 'MISSED'}  (the stud gone in 3 separate poses)")
    ok &= bool(lost)
    once = pac.fault_frames([x for x in pac.check({"idle": studded({5, 6})}, spec) if x.startswith("lostmark:")],
                            {"idle": studded(set())})
    kept = [x for x in pac.check({"idle": studded(set())}, spec) if x.startswith("lostmark:")]
    print(f"lostmark names a stud gone once (frames 5-6) {'ok' if once == {'idle': {5, 6}} else 'WRONG'}  {once}")
    ok &= once == {"idle": {5, 6}}
    print(f"lostmark lets a stud on every pose pass{'' if not kept else ': NO, FALSE ALARM: ' + kept[0]}")
    ok &= not kept
    ok &= face_marks()

    def broken(f):                                        # every 5th inked edge pixel of the body turned to fur
        h, w = len(f), len(f[0])
        edge = [(x, y) for y in range(h) for x in range(w) if f[y][x] == INK and any(
            not (0 <= x + a < w and 0 <= y + b < h) or f[y + b][x + a] is None
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, y in edge[2::5]:
            f[y][x] = FUR
        return f
    clean = _redrawn_idle()
    hit = [x for x in pac.check({"idle": [broken(copy.deepcopy(f)) for f in clean]},
                                Spec(eye=EYE, fps=8, style="redrawn")) if x.startswith("gaps:")]
    print(f"gaps     on redrawn {'caught' if hit else 'MISSED'}  (every 5th edge ink pixel coloured)")
    ok &= bool(hit)

    SPECKS = [(9, 13), (10, 17), (11, 11)]                # three GEM specks on the walker's fur, placed by eye

    def specked(k, drop=(), grey=(), lift=0):
        g = walker_frame(k / 24, "idle")
        for i, (y, x) in enumerate(SPECKS):
            if i not in drop:
                g[y][x] = "#8a8a8a" if i in grey else GEM
        return pac._shifted(g, -lift) if lift else g
    ref = specked(0)
    sspec = dict(eye=EYE, ref=ref, spots={"specks": SPECKS})
    clean = [specked(k, grey={1} if k % 4 == 0 else (), lift=1 if 8 <= k < 16 else 0) for k in range(24)]
    f = [x for x in pac.check({"idle": clean}, Spec(**sspec)) if x.startswith("spots:")]
    print(f"spots lets specks moved with a lift, one turned grey, pass{'' if not f else ': NO, FALSE ALARM: ' + f[0]}")
    ok &= not f
    broken = [specked(k, drop={2} if k in (5, 6, 15) else (), lift=1 if 8 <= k < 16 else 0) for k in range(24)]
    f = [x for x in pac.check({"idle": broken}, Spec(**sspec)) if x.startswith("spots:")]
    hit = f and "idle[5-6] 2" in f[0] and "idle[15] 2" in f[0] and "idle[4" not in f[0]
    print(f"spots    on walker  {'caught' if hit else 'MISSED'}  (one speck gone in frames 5, 6 and 15)"
          + ("" if hit else f"  ({f[0][:110] if f else 'nothing'})"))
    ok &= bool(hit)
    named = {"idle": broken}
    rendered = []
    frames = []
    with tempfile.TemporaryDirectory() as d:
        for group in ("hat", "hat (frame 12) idle[12]"):
            spec = Spec(eye=EYE, ref=ref, spots={group: SPECKS})
            lines = [x for x in pac.check(named, spec) if x.startswith("spots:")]
            frames.append(pac.fault_frames(lines, named))
            target = Path(d) / "preview.png"
            pac.sheet(named, target, faults=lines)
            rendered.append(target.read_bytes())
    correct = frames == [{"idle": {5, 6, 15}}] * 2 and rendered[0] == rendered[1]
    print(f"spots    group text cannot mark a healthy frame  {'ok' if correct else 'WRONG'}  {frames}")
    ok &= correct
    for point in ((22, 4), (-1, 4)):
        try:
            pac.check(named, Spec(eye=EYE, ref=ref, spots={"hat": [point]}))
        except (IndexError, ValueError) as exc:
            good = isinstance(exc, ValueError) and "hat" in str(exc) and "outside" in str(exc)
        else:
            good = False
        print(f"spots    Python rejects outside point {point}  {'ok' if good else 'WRONG'}")
        ok &= good
    with tempfile.TemporaryDirectory() as d:
        p, q = os.path.join(d, "idle.png"), os.path.join(d, "spots.json")
        _strip(clean, p)
        with open(q, "w") as fh:
            fh.write('{"specks": [[9, 13], [10, 17]]}')
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = pac.main(["--loop", f"idle={p}", "--frame", "34", "--spots", q, "--out", d])
    print(f"--spots  without --ref is a usage error {'yes' if code == 2 else 'NO'}")
    ok &= code == 2
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "idle.png")
        _strip(_redrawn_idle(4), p)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = pac.main(["--loop", f"idle={p}", "--frame", "34", "--style", "cutout", "--out", d])
    print(f"--style  refuses an unknown style {'yes' if code == 2 else 'NO'}")
    ok &= code == 2
    return ok


def _strip(frames, path):
    """Frames (rows of #rrggbb or None) saved side by side as one RGBA strip."""
    h, w = len(frames[0]), len(frames[0][0])
    im = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for k, f in enumerate(frames):
        for y, r in enumerate(f):
            for x, v in enumerate(r):
                if v is not None:
                    im.putpixel((k * w + x, y), pac.hexrgb(v) + (255,))
    im.save(path)


def audit_structure(walker, flier):
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"audit    {name:48s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    shadow_only = [[[v if v == SHADOW else None for v in row] for row in f] for f in flier["idle"][:4]]
    fs = Spec(flier=True, shadow={SHADOW})
    faults = pac.check({"flight": shadow_only}, fs)
    case("shadow alone is empty in all four frames", faults == [f"empty: flight[{i}]" for i in range(4)], faults)
    case("steady shadow and a flying body pass", not pac.check(flier, fs), pac.check(flier, fs))
    broken = broken_move(walker["move"])
    fx = [row[:] for row in walker["idle"][0]]
    fx = [[GEM if v == EYE else None for v in row] for row in fx]
    try:
        faults = pac.check({"idle": [walker["idle"][0], fx], "move": broken}, Spec(effects={GEM}))
        result = "empty: idle[1]" in faults and sum(line.startswith("jump:") for line in faults) == 2
    except (ValueError, ZeroDivisionError) as exc:
        result, faults = False, repr(exc)
    case("effect alone is empty and broken move is checked", result, faults)
    pose = [walker_frame(0, "idle", lunge=(-10, 4))]
    outcomes = []
    for pairs in ([('idle', walker['idle']), ('prep', pose)], [('prep', pose), ('idle', walker['idle'])]):
        warns = []
        faults = pac.check(dict(pairs), Spec(eye=EYE), warns)
        outcomes.append((set(faults), set(warns)))
    case("idle head decision is independent of loop order",
         outcomes[0] == outcomes[1] and not any(f.startswith("frozen:") for f in outcomes[0][0]), outcomes)
    colours = {INK: 1, FUR: 2, BELLY: 3, MID: 4}
    numeric = [[[colours.get(v, 2) if v not in (None, EYE) else None for v in row] for row in f] for f in walker['idle']]
    for eye in (0, 9):
        spec = Spec(eye=eye, lum=lambda v: 20 if v == 1 else 100, rgb=lambda v: (v, v, v))
        faults = pac.check({"idle": numeric}, spec)
        eyes = [f for f in faults if f.startswith("eye:")]
        case(f"missing numeric eye {eye} on every frame: one fault", len(eyes) == 1
             and f"the eye colour {eye} on no frame" in eyes[0], faults)
    stable = walker["idle"][0]
    fx0, fx1 = copy.deepcopy(stable), copy.deepcopy(stable)
    fx0[0][0] = fx1[0][3] = GEM
    faults = pac.check({"idle": [fx0, fx1]}, Spec(effects={GEM}))
    case("independent effect does not knock a fixed body", not faults, faults)
    flashing = []
    for k in range(12):
        f = copy.deepcopy(stable)
        for y in range(4):
            f[y][:4] = [GEM if k % 2 else DARK] * 4
        flashing.append(f)
    faults = pac.check({"idle": flashing}, Spec(effects={GEM, DARK}))
    case("a flashing declared effect does not shimmer the body", not faults, faults)
    detached = [[INK if y in (4, 5) and x in (0, 1, 18, 19) else None for x in range(20)] for y in range(10)]
    try:
        faults = pac.check({"move": [detached] * 4}, Spec())
        result = any(f.startswith("apart:") for f in faults) and pac.tracks({"move": [detached] * 4}, Spec())
    except (ValueError, ZeroDivisionError) as exc:
        result, faults = False, repr(exc)
    case("disconnected body reports apart without a height", result, faults)
    return ok


def audit_readouts(walker):
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"audit    {name:48s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    poses = [walker["move"][k] for k in range(0, 16, 2)]
    frames = [f for i, f in enumerate(poses) for _ in range(1 + 2 * (i % 2))]
    for options in ({}, {"actions": {"move": "strike:right"}}):
        faults = pac.cadence({"move": frames}, Spec(**options))
        case(f"alternating holds are uneven with action={bool(options)}",
             any(f.startswith("uneven:") for f in faults), faults)
    action_spec = Spec(actions={"wave": "other"})
    # Changing the whole swatch gives every pose exactly the same size entrance and exit.
    swatches = [[[f"#{shade:02x}6030"] * 4 for _ in range(4)] for shade in range(128, 136)]
    for drawings, holds, expected in ((poses, [3, 1, 1, 1, 3, 1, 3, 3], False),
                                      (poses, [1, 1, 1, 3, 3, 3, 1, 3], True),
                                      (poses, [1, 3] * 4, True), (poses, [2] * 8, False),
                                      (swatches, [3, 1, 1, 1, 3, 1, 3, 3], False), (swatches, [1, 3] * 4, True)):
        wave = [f for f, hold in zip(drawings, holds) for _ in range(hold)]
        for direction, cycle in (("forward", wave), ("reverse", wave[::-1])):
            flagged = 0
            for start in range(len(cycle)):
                faults = pac.check({"wave": cycle[start:] + cycle[:start]}, action_spec)
                flagged += any(f.startswith("uneven:") for f in faults)
            subject = "action" if drawings is poses else "swatch"
            case(f"{direction} {subject} holds {holds}: {flagged}/{len(cycle)} starts uneven",
                 flagged == (len(cycle) if expected else 0), flagged)
    wave = [f for f, hold in zip(poses, [7, 2, 17, 1, 1, 1, 1, 13]) for _ in range(hold)]
    faults = pac.cadence({"wave": wave}, Spec(actions={"wave": "other"}))
    case("an eligible second key cannot exempt the longest hold", any(f.startswith("uneven:") for f in faults), faults)
    photos = {"idle": [walker_frame(k / 24, "idle", band=1 if 6 <= k < 18 else 0) for k in range(24)]}
    ref = copy.deepcopy(photos["idle"][0])
    changed = copy.deepcopy(ref)
    points = [(x, y) for y, row in enumerate(ref) for x, value in enumerate(row) if value is not None and x >= 23]
    for (x, y), colour in zip(points, (GEM, PATCH)):
        changed[y][x] = colour
    warns = [[], []]
    for target, image in zip(warns, (ref, changed)):
        pac.split(photos, Spec(eye=EYE, ref=image), target)
    case("unrelated head colours keep both torso seams", warns[0] == warns[1] and any("2 pose change" in x for x in warns[0]), warns)
    frame = walker["idle"][0]
    area = [[INK if x < 10 and y < 6 else None for x in range(34)] for y in range(22)]
    empty = [[None] * 34 for _ in range(22)]
    bad = copy.deepcopy(frame)
    bad[0][0] = GEM
    palette = {c for row in frame for c in row if c is not None}
    faults = pac.check({"wave": [frame, bad, frame, empty, frame]}, Spec(palette=palette, allow={"wave": 1}))
    case("blank frame keeps the other frame's palette fault",
         "empty: wave[3]" in faults and any(f.startswith("palette: wave[1]") for f in faults), faults)
    marked = _with_gem([frame])[0]
    faults = pac.check({"idle": [marked, frame, marked, empty, marked]}, Spec(marks=[GEM]))
    case("blank frame keeps the other frame's missing mark fault",
         faults == ["empty: idle[3]", f"mark: idle[1] has no mark {GEM}: a defining mark must never vanish"], faults)
    report = pac.tracks({"idle": [frame] * 8, "sample": [frame] * 4},
                        Spec(parts={"sample": [area] * 3 + [empty]}))
    case("one held pose has zero updates per second", any("1 poses: updates 0.0/s" in line for line in report), report)
    case("missing part contributes zero area", any("area 0-60" in line for line in report), report)
    for rule in ("spots", "lostmark", "gaps"):
        marks = pac.fault_frames([f"{rule}: idle fewer marks in idle[4], idle[9-11]"], walker)
        case(f"{rule} marks indices inside the message", marks == {"idle": {4, 9, 10, 11}}, marks)
    wrapped = pac.fault_frames(["jump: move[15-0] held"], walker)
    case("preview marks fold across the seam", wrapped == {"move": {15, 0}}, wrapped)
    poses = _redrawn_idle(16)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "sheet.png"
        pac.sheet({"idle": poses}, path, faults=["spots: idle misses marks in idle[2]"])
        with Image.open(path) as preview:
            colors = preview.getcolors(maxcolors=preview.width * preview.height)
            case("a normally sampled-out pose gets a red frame", any(c == (255, 70, 70) for _, c in colors), preview.size)
    return ok


def open_ends():
    """The three faults the second audit left open: a vanish read from where the loop starts and numbered past its
    end, a loop name holding "frame 12", and an empty frame hiding the spots of the loop's other poses."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"open end {name:48s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    move = [flier_frame(k / 16, "move") for k in range(16)]   # the far wing switched off for frames 8-11
    move[7] = move[12] = flier_frame(0.5, "move")
    move[8:12] = [flier_frame(0.5, "move", hidden=True)] * 4
    n19 = 19                                              # and the idle switching it off, its shadow read as body
    idle = [flier_frame(k / n19, "idle", hidden=True) for k in range(n19)]
    for name, frames, spec in (("move", move, Spec(eye=EYE, flier=True, shadow={SHADOW})),
                               ("idle", idle, Spec(eye=EYE, flier=True))):
        n, seen = len(frames), []
        for r in range(n):                                # every start, the seam crossing included
            lines = pac.vanish({name: frames[r:] + frames[:r]}, spec)
            marked = pac.fault_frames(lines, {name: frames})
            seen.append(sorted((k + r) % n for k in marked.get(name, ())))   # back to the first start's frames
        case(f"vanish names one frame from all {n} starts ({name})", seen[0] and all(s == seen[0] for s in seen),
             seen)

    SPECKS = [(9, 13), (10, 17), (11, 11)]

    def specked(k, drop=()):
        g = walker_frame(k / 24, "idle")
        for i, (y, x) in enumerate(SPECKS):
            if i not in drop:
                g[y][x] = GEM
        return g
    ref = specked(0)
    broken = [specked(k, drop={2} if k in (5, 6, 15) else ()) for k in range(24)]
    spec = Spec(eye=EYE, ref=ref, spots={"hat": SPECKS})
    marked = []
    for name in ("idle", "idle frame 12"):
        loops = {name: broken}
        marked.append(pac.fault_frames(pac.check(loops, Spec(eye=EYE, ref=ref, spots={"hat": SPECKS}, idle=name)),
                                       loops)[name])
    case("a loop named 'idle frame 12' marks no healthy frame", marked == [{5, 6, 15}] * 2, marked)
    named = pac.fault_frames([f"vanish: idle frame 12 a 10-px piece switches off at frame 3 and stays"],
                             {"idle frame 12": broken})
    case("'frame k' after a loop's name is read, the name is not", named == {"idle frame 12": {3}}, named)

    holed = copy.deepcopy(broken)
    holed[20] = [[None] * len(holed[0][0]) for _ in holed[0]]
    faults = pac.check({"idle": holed}, spec)
    case("an empty frame leaves the other poses' spots read",
         "empty: idle[20]" in faults and any(x.startswith("spots: idle") for x in faults), faults)
    try:
        pac.check({"idle": holed}, Spec(eye=EYE, ref=ref, spots={"hat": [(99, 4)]}))
    except ValueError as exc:
        rejected = "outside" in str(exc)
    else:
        rejected = False
    case("an empty frame still rejects a spot outside the drawing", rejected, rejected)
    return ok


def cli(walker):
    """The command line: colour options in any case with or without '#', a decimal --fps, a strip whose frames are
    not square refused unless --frame or --frames cuts it, --help exiting 0 and a usage error exiting 2."""
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        for a in ("idle", "move"):
            _strip(walker[a], os.path.join(tmp, a + ".png"))
        loops = ["--loop", "idle=" + os.path.join(tmp, "idle.png"), "--loop", "move=" + os.path.join(tmp, "move.png")]
        base = loops + ["--out", os.path.join(tmp, "out")]

        def run_main(args):
            buf, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                code = pac.main(args)
            return code, buf.getvalue() + err.getvalue()

        def case(name, cond, got):
            nonlocal ok
            print(f"cli      {name:48s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
            ok &= bool(cond)
        root = Path(tmp)
        source_dir = root / "collision"
        source_dir.mkdir()
        collision = source_dir / "anim_check.png"
        _strip(walker["idle"], str(collision))
        args = ["--loop", "idle=" + str(collision), "--frame", "34", "--eye", EYE]
        original = collision.read_bytes()
        before = hashlib.sha256(original).hexdigest()
        code, report = run_main(args + ["--out", str(source_dir)])
        after = hashlib.sha256(collision.read_bytes()).hexdigest()
        case("a source strip cannot become its own preview",
             code == 2 and collision.name in report and before == after and list(source_dir.iterdir()) == [collision],
             (code, before == after, sorted(p.name for p in source_dir.iterdir())))
        collision.write_bytes(original)
        code, report = run_main(args + ["--out", str(root / "safe")])
        case("the same strip passes with a separate output", code == 0, report)
        alias = source_dir / "alias.png"
        os.link(collision, alias)
        code, report = run_main(["--loop", "idle=" + str(alias), "--frame", "34", "--out", str(source_dir)])
        case("a different path to the same file is protected", code == 2 and alias.name in report
             and hashlib.sha256(alias.read_bytes()).hexdigest() == before, (code, report))
        code, report = run_main(args + ["--out", str(source_dir), "--name", "../escape"])
        case("a preview stem cannot escape the output folder", code == 2 and "--name" in report, (code, report))
        broken, clean = (str(root / file) for file in ("broken_move.png", "walker_move.png"))
        _strip(broken_move(walker["move"]), broken)
        _strip(walker["move"], clean)
        opts = ["--frame", "34", "--eye", EYE, "--out", str(root / "duplicates")]
        with Image.open(clean) as source:
            ref = root / "budget_ref.png"
            source.crop((0, 0, 34, source.height)).save(ref)
            with patch.object(pac, "MAX_INPUT_FRAMES", 2 * source.width // 34), \
                    patch.object(pac, "MAX_INPUT_PIXELS", 2 * source.width * source.height):
                code, report = run_main(["--loop", "move=" + clean, "--parts", "move=" + clean,
                                         "--ref", str(ref), "--no-preview"] + opts)
                case("a full clip plus labels leaves room for its still", code in (0, 1), report[-180:])
        for first, second in ((broken, clean), (clean, broken)):
            code, report = run_main(["--loop", "move=" + first, "--loop", "move=" + second] + opts)
            case("duplicate move rejected: " + Path(first).name,
                 code == 2 and "move" in report and first in report and second in report, (code, report[:240]))
        code, report = run_main(["--loop", "move=" + broken] + opts)
        case("broken move alone still reports two jumps", code == 1 and report.count("jump:") == 2, report)
        code, report = run_main(["--loop", "move=" + clean] + opts)
        case("clean move alone passes", code == 0, report)
        folder = root / "frames"
        folder.mkdir()
        for k, f in enumerate(walker["idle"]):
            _strip([f], str(folder / f"{k:02}.png"))
        folder_args = ["--loop", "idle=" + str(folder), "--eye", EYE, "--out", str(folder)]
        first, second = run_main(folder_args), run_main(folder_args)
        case("two runs keep the same 24 input frames", first[0] == second[0] == 0
             and first[1].split("sheets:")[0] == second[1].split("sheets:")[0]
             and len(pac.load(str(folder))) == 24 and "anim-previews" in first[1], (first[0], second[0]))
        Image.new("RGB", (100, 60)).save(folder / "old_check.png")
        code, report = run_main(folder_args)
        case("an old flat contact sheet has a size diagnostic", code == 1 and "size:" in report
             and "old contact sheet" in report, (code, report))
        for option, value in (("--allow", "moev=2"), ("--glows-eye", "idel")):
            code, report = run_main(base + ["--frame", "34", option, value])
            case(f"{option} rejects unknown loop", code == 2 and value.split("=")[0] in report, (code, report[:160]))
        ref = root / "spots-ref.png"
        _strip([walker["idle"][0]], str(ref))
        spots = root / "spots.json"
        for point, expected in (([22, 4], 2), ([-1, 4], 2), ([float("nan"), 4], 2), ([21, 33], 0), ([0, 0], 0)):
            spots.write_text(json.dumps({"dots": [point]}), encoding="utf-8")
            try:
                code, report = run_main(base + ["--frame", "34", "--ref", str(ref), "--spots", str(spots)])
            except (IndexError, ValueError) as exc:
                code, report = None, repr(exc)
            case(f"spot coordinate {point} exits {expected}", code == expected and (code == 0 or "dots" in report),
                 (code, report[:200]))
        bad = root / "text.png"
        bad.write_text("plain text", encoding="utf-8")
        code, report = run_main(["--loop", "idle=" + str(bad)])
        case("a text file is a path-specific usage error", code == 2 and bad.name in report, (code, report))
        fx = [[GEM if v == EYE else None for v in row] for row in walker["idle"][0]]
        fade = root / "fade.png"
        _strip([walker["idle"][0], fx], str(fade))
        code, report = run_main(["--loop", "idle=" + str(fade), "--loop", "move=" + broken,
                                 "--effects", GEM] + opts)
        case("empty body can be tracked and previewed", code == 1 and "empty: idle[1]" in report
             and report.count("jump:") == 2 and "sheets:" in report, (code, report))
        try:
            code, report = run_main(["--loop", "koşu=" + str(root / "move.png"), "--move", "koşu",
                                     "--name", "turkish", "--motion"] + opts)
        except UnicodeEncodeError as exc:
            code, report = None, repr(exc)
        preview_root = root / "duplicates"

        def preview_pair(folder, name):
            manifest = folder / f"{name}_check.json"
            if not manifest.exists():
                return ()
            pair = json.loads(manifest.read_text(encoding="utf-8"))
            return tuple(folder / pair[k] for k in ("png", "gif"))

        turkish = preview_pair(preview_root, "turkish")
        case("Turkish name is usable in both previews", code == 0 and "koşu" in report and len(turkish) == 2,
             (code, report, turkish))
        for path in turkish:
            with Image.open(path) as img:
                img.load()
        for path, expected in ((clean, 0), (broken, 1)):
            args = ["--loop", "move=" + path] + opts
            normal = run_main(args)
            with patch.object(pac, "sheet", side_effect=AssertionError), patch.object(pac, "gif", side_effect=AssertionError):
                batch = run_main(args + ["--no-preview"])
            case(f"no-preview keeps the same exit {expected} and report",
                 normal[0] == batch[0] == expected and normal[1].split("sheets:")[0].rstrip() == batch[1].rstrip(),
                 (normal[0], batch[0]))
        paths = preview_pair(preview_root, "anim")
        before = [p.read_bytes() for p in paths]
        with patch.object(pac, "gif", side_effect=OSError("injected GIF write failure")):
            try:
                code, report = run_main(["--loop", "move=" + clean] + opts)
            except OSError as exc:
                code, report = None, repr(exc)
        case("failed GIF leaves the last PNG/GIF pair intact", code == 2 and "injected GIF" in report
             and len(paths) == 2 and preview_pair(preview_root, "anim") == paths
             and [p.read_bytes() for p in paths] == before, (code, report[-180:]))
        replace = os.replace
        attempts = []

        def busy_once(src, dst):
            attempts.append(dst)
            if len(attempts) == 1:
                error = PermissionError("interrupted by a concurrent Windows rename")
                error.winerror = 5
                raise error
            return replace(src, dst)

        with patch.object(os, "replace", side_effect=busy_once):
            code, report = run_main(["--loop", "move=" + clean] + opts)
        case("preview publish retries a transient Windows rename", code == 0 and len(attempts) == 2, (code, report[-180:]))
        tiny = [{"sample": [[[INK] + [None] * w]]} for w in (1, 3)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(pac._publish_previews, item, Spec(), [], str(preview_root), "race") for item in tiny]
            generations = [Path(job.result()) for job in jobs]
        paths = preview_pair(preview_root, "race")
        same_run = len(paths) == 2 and paths[0].parent == paths[1].parent and paths[0].parent in generations
        if same_run:
            with Image.open(paths[0]) as png, Image.open(paths[1]) as gif:
                same_run = (png.width - 16) // 6 == gif.width // 5 - 6
        case("concurrent previews select one complete generation", same_run, paths)
        for limit, value, probe in (("MAX_INPUT_FRAMES", 1, ["--no-preview"]),
                                    ("MAX_INPUT_PIXELS", 1, ["--no-preview"]),
                                    ("MAX_PREVIEW_PIXELS", 1, [])):
            with patch.object(pac, limit, value):
                code, report = run_main(["--loop", "move=" + clean] + opts + probe)
            case(f"{limit} refuses the clip with exit 2", code == 2 and "error:" in report, (code, report[-180:]))
        code, text = run_main(base + ["--frame", "34", "--eye", "#ffcc33"])
        case("the clean walker passes from strips", code == 0, text)
        code, text = run_main(base + ["--frame", "34", "--eye", "FFCC33"])
        case("--eye FFCC33 is read as #ffcc33", code == 0 and "eye:" not in text, text)
        lower = run_main(base + ["--frame", "34", "--eye", "#ffcc33", "--ink", "#1a1216"])[0]
        upper = run_main(base + ["--frame", "34", "--eye", "#ffcc33", "--ink", " 1A1216 "])[0]
        case("--ink in upper case without # as in lower", lower == upper, (lower, upper))
        code, text = run_main(["--loop", "idle=" + os.path.join(tmp, "idle.png"), "--frames", "24", "--eye", "#ffcc33",
                               "--out", os.path.join(tmp, "out")])
        case("--frames 24 cuts the idle strip into 24", code == 0, text)
        code, text = run_main(base + ["--frame", "34", "--fps", "12.5", "--name", "slow"])
        case("--fps 12.5 runs", code in (0, 1) and all(p.is_file() for p in preview_pair(root / "out", "slow"))
             and len(preview_pair(root / "out", "slow")) == 2, text)
        code, text = run_main(base)
        case("a non-square strip with no --frame is refused", code == 2 and "--frame" in text, (code, text[-200:]))
        code, text = run_main(base + ["--frames", "7"])
        case("--frames that does not divide the strip refused", code == 2, (code, text[-200:]))
        code, text = run_main(base + ["--frame", "34", "--eye", "#ffcc3"])
        case("a malformed colour is a usage error", code == 2, (code, text[-200:]))
        code, text = run_main(base + ["--frame", "34", "--bogus"])
        case("an unknown option is a usage error", code == 2, (code, text[-200:]))
        case("--help exits 0", run_main(["--help"])[0] == 0 and run_main(["-h"])[0] == 0, "")
        case("no loop is a usage error", run_main([])[0] == 2, "")
        mixed = os.path.join(tmp, "mixed")
        os.mkdir(mixed)
        code, text = run_main(["--loop", "idle=" + mixed])
        case("an empty frame folder is a usage error", code == 2 and "no frames" in text, text)
        Image.new("RGBA", (8, 8)).save(os.path.join(mixed, "00.png"))   # transparent: an opaque loop is refused
        Image.new("RGBA", (9, 8)).save(os.path.join(mixed, "01.png"))
        code, text = run_main(["--loop", "idle=" + mixed, "--out", os.path.join(tmp, "mixed-out")])
        case("unequal frame sizes are reported by the CLI",
             code == 1 and "size:" in text and "(8, 8)" in text and "(9, 8)" in text, text)
        pair = os.path.join(tmp, "pair.png")
        Image.new("RGBA", (16, 8)).save(pair)
        code, text = run_main(["--loop", "idle=" + pair, "--parts", "idle=" + mixed])
        case("a size mismatch after the first part frame is refused", code == 2 and "--parts" in text, text)
        # a GIF whose held poses are merged into longer images: read at its own timing, every hold kept
        held = [f for f in walker["move"] for _ in range(2)]
        ims = []
        for f in held:
            im = Image.new("RGBA", (len(f[0]), len(f)), (0, 0, 0, 0))
            for y, r in enumerate(f):
                for x, v in enumerate(r):
                    if v is not None:
                        im.putpixel((x, y), pac.hexrgb(v) + (255,))
            ims.append(im)
        gpath = os.path.join(tmp, "held.gif")
        delays = [(30, 40, 30)[k % 3] for k in range(len(ims))]
        ims[0].save(gpath, save_all=True, append_images=ims[1:], duration=delays, loop=0, disposal=2)
        with Image.open(gpath) as g:
            images = g.n_frames
        got = pac.load(gpath, fps=30)
        case("a GIF's merged holds are expanded by duration", images < len(held) and got == held,
             (images, len(got), len(held)))
        timed = os.path.join(tmp, "timed.gif")
        poses = [Image.new("RGB", (8, 5), (20 * k, 0, 0)) for k in range(10)]
        poses[0].save(timed, save_all=True, append_images=poses[1:], duration=50)
        raw = pac.load(timed)
        ticks = pac.load(timed, fps=30)
        expected = [f for k, f in enumerate(raw) for _ in range(2 if k % 2 == 0 else 1)]
        case("500 ms of distinct GIF poses take 15 game frames", len(ticks) == 15 and ticks == expected, len(ticks))
        apng = os.path.join(tmp, "poses.png")
        poses[0].save(apng, save_all=True, default_image=True, append_images=poses[1:3], duration=[100, 100])
        case("an APNG cover never plays", pac.load(apng) == raw[1:3] and
             pac.load(apng, fps=30) == [raw[1]] * 3 + [raw[2]] * 3, pac.load(apng))
        case("even a sub-tick APNG uses the first pose", pac.load(apng, fps=1) == [raw[1]], "")
        poses[0].save(apng, save_all=True, append_images=poses[1:3], duration=[50, 50, 100])
        case("an APNG without a cover starts at zero",
             pac.load(apng, fps=30) == [raw[0]] * 2 + [raw[1]] + [raw[2]] * 3, "")
        poses[0].save(timed, save_all=True, append_images=poses[1:], duration=10)
        case("sub-frame GIF poses fit the available ticks", len(pac.load(timed, fps=30)) == 3, "")
        poses[0].save(timed, duration=500)
        case("a one-image GIF keeps its canvas and duration", pac.load(timed, fps=30) == [raw[0]] * 15, "")
        with patch.object(pac, "MAX_INPUT_FRAMES", 4):
            code, text = run_main(["--loop", "idle=" + timed, "--no-preview", "--key", "ffffff"])
            case("a timed GIF is bounded before holds are expanded", code == 2 and "expands beyond" in text, text)
        for fps, total_ms in ((30, 670), (60, 330), (120, 170)):
            pac.gif({"idle": raw}, timed, fps=fps, Z=1)
            with Image.open(timed) as preview:
                delays = [f.info["duration"] for f in ImageSequence.Iterator(preview)]
            case(f"preview at {fps} fps keeps its total duration",
                 sum(delays) == total_ms and all(ms >= 10 for ms in delays), delays)
        pac.gif({"idle": raw[:3], "move": raw[:5]}, timed, fps=10, Z=1)
        with Image.open(timed) as preview:
            repeat = preview.info.get("loop")
            pairs = []
            for pose in ImageSequence.Iterator(preview):
                panel = pose.convert("RGB")
                pairs.append((panel.getpixel((3, 2))[0], panel.getpixel((17, 2))[0]))
        expected = [(20 * (k % 3), 20 * (k % 5)) for k in range(15)]
        case("3- and 5-frame loops wrap together", repeat == 0 and pairs == expected, (repeat, pairs))
        pac.gif({"idle": raw[:7], "move": raw[:9]}, timed, fps=10, Z=1)
        with Image.open(timed) as preview:
            case("long combined periods produce a bounded one-shot preview",
                 "loop" not in preview.info and preview.n_frames == 18, preview.info)
        _strip(bite(GOOD_BITE), os.path.join(tmp, "bite.png"))
        _strip([walker_frame(k / 16, "move", labels=True) for k in range(16)], os.path.join(tmp, "parts.png"))
        _strip([walker_frame(0, "idle")], os.path.join(tmp, "ref.png"))
        _strip(walker["idle"][:1] + walker["move"][:1], os.path.join(tmp, "pal.png"))
        later = base + ["--loop", "bite=" + os.path.join(tmp, "bite.png"), "--frame", "34", "--eye", "#ffcc33",
                        "--action", "bite:strike:right", "--speed", "0.4", "--parts",
                        "move=" + os.path.join(tmp, "parts.png"), "--squash", LEG_L, "--palette",
                        os.path.join(tmp, "pal.png"), "--ref", os.path.join(tmp, "ref.png"), "--sheet", "move",
                        "--glow", "#fff4c8", "--motion"]
        code, text = run_main(later)
        case("the later options run clean (action, parts, palette, ref)", code == 0 and "warn:" not in text
             and "the road scrolls 0.4" in text and "strike at frame" in text, text[-400:])
        code, text = run_main(base + ["--frame", "34", "--action", "move:strike:sideways"])
        case("--action with a bad direction is a usage error", code == 2, (code, text[-200:]))
        code, text = run_main(base + ["--frame", "34", "--action", "bite:strike"])
        case("--action for a loop not given is a usage error", code == 2, (code, text[-200:]))
        code, text = run_main(base + ["--frame", "34", "--parts", "move=" + os.path.join(tmp, "ref.png")])
        case("--parts whose frames do not match the loop refused", code == 2, (code, text[-200:]))
        keyed = os.path.join(tmp, "keyed.png")             # the idle strip on a flat magenta ground, no alpha
        with Image.open(os.path.join(tmp, "idle.png")) as im:
            ground = Image.new("RGBA", im.size, (255, 0, 255, 255))
            Image.alpha_composite(ground, im.convert("RGBA")).convert("RGB").save(keyed)
        one = ["--loop", "move=" + os.path.join(tmp, "move.png"), "--frame", "34", "--eye", "#ffcc33", "--out",
               os.path.join(tmp, "out")]
        code, text = run_main(["--loop", "idle=" + keyed] + one)
        case("a strip with no transparency is refused", code == 2 and "--key" in text and "keyed.png" in text,
             (code, text[-200:]))
        code, keyed_text = run_main(["--loop", "idle=" + keyed, "--key", "FF00FF"] + one)
        plain = run_main(base + ["--frame", "34", "--eye", "#ffcc33"])
        case("--key reads it as the strip with alpha", (code, keyed_text.split("sheets:")[0])
             == (plain[0], plain[1].split("sheets:")[0]), (code, keyed_text[:300]))
        code, text = run_main(base + ["--frame", "34", "--min-rate", "fast"])
        case("--min-rate that is no number is a usage error", code == 2 and "--min-rate" in text, (code, text[-200:]))
        code, text = run_main(base + ["--frame", "34", "--eye", "#ffcc33", "--min-rate", "3"])
        case("--min-rate 3 runs the clean walker clean", code == 0, (code, text[-200:]))
        code, text = run_main(base + ["--frame", "34", "--move", "walk"])
        case("--move naming a loop not given is a usage error", code == 2 and "no loop named 'walk'" in text,
             (code, text[-200:]))
        named = ["--loop", "stand=" + os.path.join(tmp, "idle.png"), "--loop",
                 "walk=" + os.path.join(tmp, "move.png"), "--frame", "34", "--eye", "#ffcc33", "--out",
                 os.path.join(tmp, "out")]
        code, text = run_main(named)
        alone = 1 if pac.check({"stand": walker["idle"], "walk": walker["move"]}, Spec(eye=EYE)) else 0
        case("loops not named idle or move get a note each", code == alone and "no loop is named 'idle'" in text
             and "no loop is named 'move'" in text and text.index("note:") < text.index("fault(s)"),
             (code, text[:300]))
        notes = {"walker": (Spec(), "snap, hop, drift and scale are not run", "still, stiff, skate and gait are not "
                            "run, frozen, mark and lag do not judge a loop as the move, and ground judges every loop"),
                 "flier": (Spec(flier=True), "snap, shallow and drift are not run", "still is not run, frozen, "
                           "tick, mark and lag do not judge a loop as the move, and shallow judges the idle"),
                 "legless body": (Spec(gait=False), "snap, drift and scale are not run", "still is not run, frozen, "
                                  "mark and lag do not judge a loop as the move, and ground"),
                 "walker, motion not asked": (pac.Spec(), "drift and scale are not run, and mark does not judge",
                                              "--move NAME): mark does not judge a loop as the move, and ground "
                                              "judges every loop")}
        for who, (sp, idle_note, move_note) in notes.items():
            got = pac._unnamed({"stand": []}, sp, False, False)
            case(f"the notes name only a {who}'s checks", len(got) == 2 and idle_note in got[0]
                 and move_note in got[1], got)
        code, text = run_main(named + ["--idle", "stand", "--move", "walk"])
        case("--idle and --move naming them: no note, clean", code == 0 and "note:" not in text, (code, text[:300]))
        code, text = run_main(["--loop", "idle=" + os.path.join(tmp, "idle.png"), "--loop", "move=" + gpath,
                               "--frame", "34", "--eye", "#ffcc33", "--out", os.path.join(tmp, "out")])
        case("a GIF loop runs from the command line", code in (0, 1) and "error" not in text, text[-200:])
    slow = pac.cadence({"move": [f for f in walker["move"] for _ in range(2)]}, Spec(eye=EYE, fps=12))
    case("choppy's advice follows --fps (12 fps: hold 1 frame)",
         any("hold each pose 1 frame at most" in x for x in slow), slow)
    marks = pac.fault_frames(["jump: move[8] is knocked 4 px sideways", "snap: idle stands dead still 30 frames, "
                              "then changes 40% of the figure at once (frame 3, score 1)", "still: move changes 1%"],
                             {"idle": [None] * 24, "move": [None] * 16})
    case("fault lines name their frames for the contact sheet", marks == {"move": {8}, "idle": {3, 4}}, marks)
    held = pac.fault_frames(["jump: move[6-7] (a held pose) is knocked 3 px sideways out of step",
                             "jump: idle[22-1] (a held pose) is knocked 2 px sideways out of step"],
                            {"idle": [None] * 24, "move": [None] * 16})
    case("a held pose's fault names every frame of it", held == {"move": {6, 7}, "idle": {22, 23, 0, 1}}, held)
    return ok



def repaired_audit(walker):
    """Faults an outside audit found, each held: a keep list carries the eye colour it was written with, so a run
    naming only the list reads the eyes; a list naming none says so once; an eye shut for most of the loop is no
    blink; a list's surroundings lying past the frames' edge do not crash; planted's home is the pose holding frame
    0; reshape counts a face pushed off the frame; a spark moving on held poses is no new pose; an action's held
    wind-up keeps its follow-through; fault_frames reads skate's, snap's, split's and blend's frames; a speck across
    the seam is judged against the frame before it; --features into a frame folder and --json onto the pictures'
    list are kept apart."""
    ok = True

    def case(name, cond, got):
        nonlocal ok
        print(f"audit    {name:56s} {'ok' if cond else 'WRONG'}" + ("" if cond else f"  ({got})"))
        ok &= bool(cond)

    n = 10
    found = pac.features(face_frame(0, n), Spec(eye=EYE, fps=10, style="redrawn"))
    case("a keep list records the eye colour", found.get("eye") == EYE, found.get("eye"))
    blind = Spec(fps=10, style="redrawn", keep=found)          # no --eye: the list's own is used
    clean = [face_frame(k, n) for k in range(n)]
    lines = [x for x in pac.check({"idle": clean}, blind) if x.startswith("keep:")]
    case("with no --eye the kept eyes are read by the list's colour", not lines, lines)
    old = {k: v for k, v in found.items() if k != "eye"}
    lines = [x for x in pac.check({"idle": clean}, Spec(fps=10, style="redrawn", keep=old))
             if x.startswith("keep:")]
    case("a list without it says so once, not lost in every frame", len(lines) == 1 and "names no eye colour"
         in lines[0], lines)

    def kept_lines(frames):
        got = pac.check({"idle": frames}, Spec(eye=EYE, fps=10, style="redrawn", keep=found, glows_eye={"idle"}))
        return pac.fault_frames([x for x in got if x.startswith("keep:")], {"idle": frames}).get("idle", set())
    where = kept_lines([face_frame(k, n, eyes=k not in range(2, 8)) for k in range(n)])
    case("eyes shut 6 poses running are named, not a blink", where == set(range(2, 8)), sorted(where))
    where = kept_lines([face_frame(k, n, eyes=k not in (4, 5)) for k in range(n)])
    case("eyes shut 2 poses running pass as a blink", not where, sorted(where))

    raw = json.loads(json.dumps(found, default=lambda v: v.tolist()))
    raw["features"][0]["colour"] = raw["features"][0]["colour"].lstrip("#").upper()
    got = pac.read_keep(raw)
    case("a list's colour without its # is read as that colour", got["features"][0]["colour"]
         == found["features"][0]["colour"] and got["eye"] == EYE and got["size"] == found["size"], got["features"][0])
    bad = copy.deepcopy(raw)
    ctx = next(f for f in bad["features"] if f.get("context"))["context"]
    ctx["box"] = [ctx["box"][2], ctx["box"][1], ctx["box"][0], ctx["box"][3]]
    try:
        pac.read_keep(bad)
        refused = False
    except ValueError:
        refused = True
    case("a list with a context box upside down is refused", refused, bad["features"][0])
    far = copy.deepcopy(raw)                              # read off a drawing far taller than the frames
    for f in far["features"]:
        f["box"][0] += 80
        f["box"][2] += 80
        if f.get("context"):
            f["context"]["box"][0] += 80
            f["context"]["box"][2] += 80
    far["anchor"] = [0, far["anchor"][1]]
    try:
        pac.check({"idle": clean}, Spec(eye=EYE, fps=10, style="redrawn", keep=far))
        crashed = None
    except ValueError as e:
        crashed = str(e)
    case("a list whose surroundings lie past the frames does not crash", crashed is None, crashed)

    rest = walker["idle"][0]                              # planted: frame 0 repeated at the end
    nod = copy.deepcopy(rest)
    y, x = next((y, x) for y, r in enumerate(nod) for x, v in enumerate(r) if v == FUR)
    nod[y][x] = BELLY
    loop = [rest, _sx(rest, 3), nod, rest]
    lines = [x for x in pac.planted({"idle": loop}, Spec(eye=EYE)) if x.startswith("planted:")]
    where = pac.fault_frames(lines, {"idle": loop}).get("idle", set())
    case("planted holds frame 0's feet when the last frame repeats it", where == {1}, (sorted(where), lines))

    def face(scramble, top):                              # reshape: a face redrawn at the frame's top
        rnd = random.Random(1)
        g = [[None] * 20 for _ in range(24)]
        for y in range(top, top + 14):
            for x in range(2, 18):
                g[y][x] = INK if y in (top, top + 13) or x in (2, 17) else FUR
        if scramble:
            for y in range(top, top + 6):
                for x in range(10, 18):
                    g[y][x] = rnd.choice([None, INK, FUR, BELLY])
        g[top + 1][14] = EYE
        return g
    warns = []
    with patch.object(pac, "RESHAPE", -1):
        pac.reshape({"attack": [face(False, 0), face(True, 0)]}, Spec(eye=EYE), warns)
    case("reshape reads a face redrawn at the frame's top", warns and "mean 0.000" not in warns[0], warns)

    head = [[FUR if 5 <= y < 10 and 2 <= x < 13 else None for x in range(15)] for y in range(15)]
    head[7][5] = EYE
    rotated = [list(r) for r in zip(*head[::-1])]
    labels = [[[FUR if v else None for v in r] for r in f] for f in (head, rotated)]
    spec = Spec(eye=EYE, parts={"nod": labels}, actions={"nod": "gesture"})
    case("a labelled rigid head can turn", pac._turning_head([head, rotated], labels, spec), "")
    damaged = copy.deepcopy(rotated)
    for y in range(8, 12):
        damaged[y][5:10] = [INK] * 5
    warns = []
    with patch.object(pac, "RESHAPE", -1):
        pac.reshape({"nod": [head, damaged]}, spec, warns)
    case("a gesture still reports a repainted head", bool(warns), warns)

    A, B = face(False, 4), face(True, 4)
    spark = lambda g: [[SPARK if (y, x) == (1, 1) else v for x, v in enumerate(r)] for y, r in enumerate(g)]   # noqa
    plain, sparked = [], []
    for frames, into in (([A, A, B, B], plain), ([A, spark(A), B, spark(B)], sparked)):
        with patch.object(pac, "RESHAPE", -1):
            into.extend(pac.reshape({"idle": frames}, Spec(eye=EYE, effects={SPARK}), []))
    case("a spark moving on held poses is no new pose (reshape)", plain and sparked and plain[0].split("(mean")[1][:6]
         == sparked[0].split("(mean")[1][:6], (plain, sparked))

    def box(k):
        g = [[None] * 60 for _ in range(20)]
        for y in range(4, 16):
            for x in range(2 + 3 * k, 12 + 3 * k):
                g[y][x] = INK if y in (4, 15) or x in (2 + 3 * k, 11 + 3 * k) else FUR
        return g
    act = [box(k) for k, hold in enumerate([3, 2, 1, 1, 1]) for _ in range(hold)]
    lines = [x for x in pac.cadence({"atk": act}, Spec(fps=12, actions={"atk": ("other", "up")}))
             if x.startswith("choppy")]
    case("an action's wind-up held a third of it keeps its follow-through", not lines, lines)

    loops = {"idle": [rest] * 8}
    named = [pac.fault_frames([line], loops).get("idle", set()) for line in (
        "warn: skate: idle a planted foot slides 2 px forward (frames 4-5; 1 slide(s)): a planted foot",
        "warn: snap: idle stands dead still 3 frames, then changes 40% of the figure at once (frame 3, score 1.2)",
        "warn: split: idle 2 pose change(s) move the torso (first idle[0]->idle[2], the topline at column 5: +1 px "
        "behind it, +0 px from it on; idle[0]->[2] col 5, idle[4]->[6] col 5): the torso",
        "warn: blend: idle 1 rare colour(s) lie between the tones round them (#abcdef in frames [1, 2]): a")]
    case("fault_frames reads skate's, snap's, split's and blend's frames", named == [{4, 5}, {3, 4}, {0, 2, 4, 6},
                                                                                       {1, 2}], named)

    def speck_loop(at):
        out = []
        for k in range(6):
            g = [[None] * 16 for _ in range(16)]
            for y in range(2, 14):
                for x in range(2, 14):
                    g[y][x] = "#202020" if y in (2, 13) or x in (2, 13) else "#c87830"
            if k in at:                                   # a white pixel, and a neighbour changing with it:
                g[7][7], g[6][7] = "#ffffff", "#a05a20"   # something moving past, no speck
            out.append(g)
        return out
    w = []
    pac.orphans({"idle": speck_loop((5, 0))}, Spec(), w)
    case("a speck across the seam is judged against the frame before it", not [x for x in w if "speck" in x], w)

    with tempfile.TemporaryDirectory() as d:
        frames_dir = os.path.join(d, "frames")
        os.makedirs(frames_dir)
        for k, f in enumerate(clean[:3]):
            _strip([f], os.path.join(frames_dir, f"{k}.png"))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = pac.main(["--loop", f"idle={frames_dir}", "--features", "--eye", EYE, "--out", frames_dir,
                             "--name", "x"])
            json_code = pac.main(["--loop", f"idle={frames_dir}", "--out", d, "--name", "x", "--json",
                                  os.path.join(d, "x_check.json")])
        moved = os.path.isfile(os.path.join(frames_dir, "anim-previews", "x_features.png"))
        case("--features into a frame folder goes to anim-previews", code == 0 and moved and not os.path.exists(
            os.path.join(frames_dir, "x_features.png")), (code, os.listdir(frames_dir)))
        case("--json onto the pictures' list is a usage error", json_code == 2, json_code)

    def sole(under):                                      # an inked box whose sole is fur for 3 px, `under` below it
        f = [[None] * 12 for _ in range(10)]
        for y in range(1, 7):
            for x in range(2, 10):
                f[y][x] = INK if y in (1, 6) or x in (2, 9) else FUR
        for x in (4, 5, 6):
            f[6][x] = FUR
        for x in range(3, 8):
            f[7][x] = under
        return [f, [r[:] for r in f]]
    on_shadow = [x for x in pac.check({"idle": sole(SHADOW)}, Spec(ink={INK}, shadow={SHADOW}))
                 if x.startswith("outline")]
    on_effect = [x for x in pac.check({"idle": sole(GEM)}, Spec(ink={INK}, effects={GEM}))
                 if x.startswith("outline")]
    case("an uninked sole on a ground shadow is an open outline", len(on_shadow) == 2, on_shadow)
    case("an uninked edge an effect is drawn on from is not", not on_effect, on_effect)
    warned = []                                           # a redrawn style lines its edges in colour on every frame
    pac.check({"idle": sole(None) + sole(None)}, Spec(ink={INK}, style="redrawn"), warned)
    lined = [x for x in warned if x.startswith("warn: outline:")]
    case("a redrawn loop's open edges are one warning naming its frames", len(lined) == 1 and pac.fault_frames(
        lined, {"idle": [0] * 4}) == {"idle": {0, 1, 2, 3}} and "(4 of 4 frames)" in lined[0], lined)
    cut, pose = walker_frame(0, "idle", cut=True), [walker_frame(0, "idle")]
    said = {}
    for style in ("pixel", "redrawn"):
        said[style] = []
        pac.drift({"idle": pose}, Spec(ref=cut, style=style), said[style])
    case("drift reads a rest render, not a redrawn pose that repaints every pixel",
         len(said["pixel"]) == 1 and not said["redrawn"], said)
    return ok

if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--sheets") + 1] if "--sheets" in sys.argv else None
    if out:                                               # the test creatures drawn, to look at them
        w, f = creatures()
        pac.gif(w, os.path.join(out, "walker.gif"))
        pac.gif(f, os.path.join(out, "flier.gif"))
    sys.exit(0 if run("--verbose" in sys.argv) else 1)
