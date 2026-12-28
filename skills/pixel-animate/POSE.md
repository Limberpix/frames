# Pose a cut drawing at game size

Use `pose.py` for a sprite whose parts can slide and turn at their joints. It moves the pixels at their original
resolution. Plan the key poses by eye. A cut contains only visible pixels, so check what shows under a lifted
arm or a turning head. If a turn needs the hidden side of a part, supply overlapping layers from Python.

## From a drawing

Give `body_parts.py` a drawing and bones as in [RIG.md](RIG.md#cut-the-drawing). Check the overlay and the named joints.
Use the same drawing with its cut manifest.

```sh
python -I body_parts.py fox.png marks.json --name fox --out out
python -I pose.py fox.png out/fox_parts_manifest.json motion.json --name fox --out out
```

Here is a `motion.json` for a hovering creature with three parts. In the cut, the head and tail both have the
body as their parent. The head stays on the body while the tail swings a beat behind it. In the second loop
the head dips, looks up and settles.

```json
{
  "fps": 30,
  "order": ["tail", "body", "head"],
  "loops": {
    "idle": {
      "frames": 16,
      "step": 2,
      "tracks": {
        "body": [[0, 0, 0, 0], [4, 0, -2, 0], [12, 0, 2, 0]],
        "tail": [[6, 0, 0, 9, "ease"], [14, 0, 0, -9, "ease"]]
      }
    },
    "look": {
      "frames": 20,
      "step": 2,
      "tracks": {
        "head": [[0, 0, 0, 0], [4, 0, 0, 6], [10, 0, 0, -16, "hold"], [14, 0, 0, -16, "ease"]]
      }
    }
  }
}
```

- Each key is `[frame, dx, dy, degrees]` with an optional fifth field giving the easing **out of** the key.
  Frames start at zero. Positive x goes right, positive y down, positive angles clockwise. Offsets are from
  the drawing in the parent's axes. A part turns about its pivot, then moves by its offset. Give angles along
  the intended arc, e.g. 350 to 370 for a 20° turn. The last key leads back to the first across frame zero.
- `linear` (default) moves evenly. `ease` slows at both ends. `hold` keeps a pose up to the next key. A single
  key sets a constant offset and turn. A part without a track follows its parent. Give the joints enough
  overlap for the deepest pose.
- `step` (default 1) holds each sample that many frames. At 30 fps, step 2 produces 15 poses a second. The frame
  count and every key time must be multiples of the step. To mix twos and threes, use step 1 and `hold` keys.
- `order` lists every part once, back to front. Leave it out to draw in the order in the cut. A foreground
  pixel replaces what it covers. Use hard-edged pixel art. Check seams after rotation, especially thin tips.
- Keep a job within 1024 frames and 4 million frame-pixels including padding, and each loop within 60 seconds.
  The same pixel budget applies to the sum of the layer sizes in motion. The rate is 1–240 fps, default 30.

## Foot contacts and follow-through

Add either field beside `tracks` inside a loop. For a 16-frame walk sampled on twos, try

```json
{
  "contacts": {"front_paw": [[12, 4]], "back_paw": [[4, 12]]},
  "lag": {"tail": 2}
}
```

- A contact freezes that part's position and angle at the first frame until the end frame, excluded.
  Here the front paw plants on frame 12, stays planted across frame 0 and releases on frame 4.
  Use `[[0, 16]]` for an entire cycle. The manifest records these intervals for footstep events.
  Descendants inherit the locked joint. Animate the leg into the planted paw and match the release pose
  to avoid a pop. Overlapping intervals for one part are rejected.
- A lag keeps the joint attached to the current parent position and inherits its angle from the specified
  number of frames earlier, wrapping around the loop. The part's own keys still play on time.
  A tail or ear needs a turning parent for this to show.
- Put all frame numbers on the loop's step grid. A delay must be shorter than the loop.

## Read the result

Open `out/fox_pose_manifest.json` once. Inside its `folder`, relative to the manifest, are `rest` and each
loop's `strip`, `parts` and `preview`. The first two are horizontal PNG strips, one cell per game frame.
The preview is a transparent APNG at the specified fps. The still cover is the first pose. The manifest records
the labels in `colours` and the original drawing's top left in `origin`. Add that offset to anchor points from
the drawing. All loops share one `size` and origin, including room for the farthest reach on either side.

For a game, `atlas.file` holds each distinct frame of art once across all loops. A loop's `tiles` array gives
one zero-based tile index per game frame, including holds. At tick `t` read `i = tiles[t % len(tiles)]`.
The source rectangle starts at `((i % columns) * width, (i // columns) * height)`, using `atlas.columns` and
the width and height from `size`. The part strips stay separate because different parts can show the same colour.

Check a strip with the matching part strip and rest pose. Use `size[0]` for `--frame`, and give the actual
eye colour. The checker takes the APNG too. Give it the same fps to recover every hold.

```sh
python -I ../pixel-anim-check/pixel_anim_check.py --loop idle=00_idle.png --frame 48 --fps 30 \
    --eye "#ffcc33" --parts idle=00_idle_parts.png --ref rest.png --motion --out check
```

Use the paths from the manifest in this example. The result folder also contains other PNGs, so passing the
folder itself would load unrelated images into the loop.

## From layers in Python

Use one full-size RGBA array per layer with a common origin. Include the pixels a part hides at rest.
`Layer.cut` reads nontransparent pixels or the intersection with a boolean `mask`. The pivots use drawing
coordinates. In a script run with `python -I`, insert the folder containing `pose.py` into `sys.path` first.

```python
from pathlib import Path
import json
import numpy as np
from PIL import Image
import pose

def layer(name, pivot, parent=None):
    with Image.open(name + ".png") as im:
        return pose.Layer.cut(np.asarray(im.convert("RGBA")), pivot, parent)

layers = {
    "tail": layer("tail", (10, 17), "body"),
    "body": layer("body", (20, 18)),
    "head": layer("head", (30, 14), "body"),
}
motion = json.loads(Path("motion.json").read_text(encoding="utf-8"))
anim = pose.bake((48, 32), layers, motion)
manifest = pose.publish(anim, Path("out"), "fox")
```

`anim.loops[name]` contains one pair of Pillow images per game frame, art then part map. Repeated holds share
those images. Copy a pair before changing just one frame. If you add or remove pixels, update the part map too.
The wolf in `examples/showcase/beast/howl.py` shows a custom outline pass before publication.
