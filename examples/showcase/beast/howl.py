"""Play the wolf's howl from its original overlapping layers with pixel-animate/pose.py."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "skills" / "pixel-animate"), str(ROOT / "skills" / "pixel-anim-check")]
import beast_rig as rig
import creature as wolf
import pixel_anim_check as check
import pose


def layers():
    """All four paws are independent roots. The ruff covers the shoulder when the neck tips back."""
    result = {}
    standing = rig.render(rig.stand())

    def add(name, pixels, joint, parent=None):
        rgba = np.zeros((wolf.H, wolf.W, 4), np.uint8)
        for (x, y), ch in pixels.items():
            rgba[y, x] = ImageColor.getrgb(wolf.PALETTE[ch]) + (255,)
        result[name] = pose.Layer.cut(rgba, wolf.PIVOTS[joint], parent)

    def leg(number, joint):
        # Keep the showcase's ink and trimmed heels. The upper leg rides the chest, the foot stays planted.
        name = rig.LEGS[number]
        high, *low = rig.place_leg(number, (0, 0, 0, 0, 0), (0, 0))

        def inked(pixels):
            return {p: standing[p][0] if standing[p][1] == name else ch
                    for p, ch in pixels.items() if p in standing}

        add(name, inked(high), joint, "body")
        add(name + "_paw", inked({q: ch for px in low for q, ch in px.items()}), joint)

    leg("1", "hip_far")
    leg("2", "shoulder_far")
    add("tail", wolf.layer_pixels("T"), "tail_root", "body")
    add("body", wolf.layer_pixels("B"), "hip_near")
    leg("4", "shoulder_near")
    add("ruff", {p: ch for p, ch in rig.neck_fur((0, 0)).items() if p[1] >= 22 and p[0] <= 64}, "neck_base", "body")
    add("neck", wolf.layer_pixels("K"), "neck_base", "body")
    leg("3", "hip_near")
    add("ear_far", wolf.layer_pixels("F"), "ear_far", "head")
    add("mouth", wolf.layer_pixels("M"), "jaw_hinge", "head")
    add("jaw", wolf.layer_pixels("J"), "jaw_hinge", "head")
    add("head", wolf.layer_pixels("H"), "head", "neck")
    add("ear_near", wolf.layer_pixels("N"), "ear_near", "head")
    return result


def outline(art):
    """Re-ink exposed fur on the wolf's lit and shadow sides."""
    a = np.array(art)
    on = a[..., 3] > 0
    padded = np.pad(on, 1)
    lit = ~padded[:-2, 1:-1] | ~padded[1:-1, :-2]
    edge = on & (lit | ~padded[2:, 1:-1] | ~padded[1:-1, 2:])
    for ch in rig.OUTLINE | rig.KEEP:
        edge &= (a[..., :3] != ImageColor.getrgb(wolf.PALETTE[ch])).any(2)
    for side, ch in ((lit, rig.LIT), (~lit, wolf.INK)):
        a[edge & side, :3] = ImageColor.getrgb(wolf.PALETTE[ch])
    art.paste(Image.fromarray(a))


def howl():
    score = json.loads((HERE / "howl.json").read_text(encoding="utf-8"))
    anim = pose.bake((wolf.W, wolf.H), layers(), score)
    outline(anim.rest)
    for art, _ in anim.loops["howl"][::score["loops"]["howl"]["step"]]:
        outline(art)
    return anim


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "out" / "howl")
    parser.add_argument("--scene", action="store_true", help="also play the howl in moonlight as a 4x GIF")
    args = parser.parse_args()
    out = args.out
    anim = howl()
    path = pose.publish(anim, out, "wolf")
    data = json.loads(path.read_text(encoding="utf-8"))
    files, folder = data["loops"]["howl"], out / data["folder"]
    print(folder / files["preview"])
    width = anim.rest.width
    frames = check.load(folder / files["strip"], frame=width)
    labels = check.load(folder / files["parts"], frame=width)
    assert frames == check.load(folder / files["preview"], fps=anim.fps)
    # The howl starts on exactly the same pixels as the showcase idle. All paws keep their ground pixels.
    x0, y0 = anim.origin
    rest = {(x + x0, y + y0): wolf.PALETTE[c] for (x, y), (c, _) in rig.render(rig.stand()).items()}
    assert rest == {(x, y): c for y, row in enumerate(frames[0]) for x, c in enumerate(row) if c}
    ground = wolf.GROUND + y0
    assert all(f[ground] == frames[0][ground] for f in frames)
    spec = check.Spec(eye=wolf.EYE, ink={wolf.PALETTE[ch] for ch in rig.OUTLINE}, motion=True, fps=anim.fps,
                      ref=check.load(folder / data["rest"], frames=1)[0], palette=set(wolf.PALETTE.values()),
                      parts={"howl": labels}, actions={"howl": "gesture"},
                      squash=[anim.colours[p] for p in ("neck", "ruff")])
    warns = []
    faults = check.check({"howl": frames}, spec, warns)
    print(f"howl: {len(frames)} frames, {len(faults)} fault(s), {len(warns)} warning(s)")
    for line in faults + warns:
        print(line)
    # The face check aligns by translation. The muzzle deliberately turns up 45 degrees and opens.
    if faults or any(not line.startswith("warn: reshape: howl ") for line in warns):
        return 1
    if args.scene:
        import moonlight
        scene = out / "moonlight.gif"
        print(scene, moonlight.play(anim, scene))
    return 0


if __name__ == "__main__":
    sys.exit(main())
