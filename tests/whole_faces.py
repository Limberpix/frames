#!/usr/bin/env python3
"""Faces a sheet has whole stay whole at game size, run by CI. Three 8-pose idles an image model drew through
sheet_prompt.py (examples/generated: a lantern keeper, a dragon, a mushroom merchant) are brought down by
prepare_sheet.py, and each pose's face is laid on the approved drawing's: its pixels off the drawing's are counted at
the place where they are fewest.

    python -I tests/whole_faces.py

The sheets keep each face block for block, a little off an even grid. Until 0.1.42 the game grid took its size from
the poses' heights and lay evenly over them: pupils and mouths came out in pieces, 87 to 350 pixels off over a sheet's
eight poses. Pins: the size of the sheet's own pixels, the pixels off (today's, and a tenth more), and each pose's
soles in the first pose's columns (the dragon's slid 2 px with its tail). Exit 0 when all hold, 1 when one does not.
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "pixel-anim-check"))
import prepare_sheet as ps  # noqa: E402

SHEETS = os.path.join(HERE, "..", "examples", "generated")
FACES = {"keeper": ((10, 8, 20, 22), 6, 7), "dragon": ((14, 37, 35, 60), 5, 175),   # the face's box on the drawing
         "mushroom": ((24, 24, 33, 43), 5, 77)}                                     # (rows, columns); pins
ROOM, FAR = 12, 90                                        # px a face may move; summed channels apart that are off


def load(name):
    with Image.open(os.path.join(SHEETS, name)) as im:
        return np.array(im.convert("RGBA"))


def off(frame, face, top, left):
    """The fewest of a face's pixels (an RGBA array) that differ on a frame, over every place within ROOM / 2 of its
    own (top, left)."""
    h, w = face.shape[:2]
    drawn = face[..., 3] > 0
    best = drawn.sum()
    for y in range(top - ROOM // 2, top + ROOM // 2 + 1):
        for x in range(left - ROOM // 2, left + ROOM // 2 + 1):
            here = frame[y:y + h, x:x + w].astype(int)
            differs = (np.abs(here[..., :3] - face[..., :3]).sum(-1) > FAR) | (here[..., 3] == 0)
            best = min(best, (differs & drawn).sum())
    return int(best)


def run():
    wrong = False
    for name, ((y0, x0, y1, x1), size, most) in FACES.items():
        ref = load(f"{name}_drawing.png")
        frames, log = ps.prepare(load(f"{name}_sheet.png"), ref)
        pad = log.get("pad", {})
        frames = np.pad(np.array(frames), ((0, 0), (ROOM, ROOM), (ROOM, ROOM), (0, 0)))
        face = ref[y0:y1, x0:x1].astype(int)
        poses = [off(f, face, y0 + pad.get("top", 0) + ROOM, x0 + pad.get("left", 0) + ROOM) for f in frames]
        soles = [np.nonzero(f[np.nonzero(f[..., 3].any(1))[0][-1], :, 3])[0][[0, -1]] for f in frames]
        slid = int(max(np.abs(s - soles[0]).max() for s in soles))
        good = len(frames) == 8 and abs(log.get("own_pixels", 0) - size) < 0.05 and sum(poses) <= most and slid <= 1
        wrong |= not good
        print(f"{name}: {log.get('own_pixels')} sheet px a pixel ({size}), face px off a pose {poses}, {sum(poses)} "
              f"(at most {most}), soles {slid} px off the first pose's  {'ok' if good else 'WRONG'}")
    print("whole_faces:", "a pin does not hold" if wrong else "all hold")
    return int(wrong)


if __name__ == "__main__":
    sys.exit(run())
