# Examples

Everything here but the generated sheets is drawn by code in this repo, so each picture can be rebuilt and each
number checked. The loops play at 30 fps. Run the commands from the repo root.

- [A sheet an image model drew](#a-sheet-an-image-model-drew): five idles from an image model, prepared and checked
- [Walker and flier](#walker-and-flier): the two small creatures the selftest draws, and a walk broken on purpose
- [Figure](#figure): a drawing and its bones, for `body_parts.py`
- [Cut idle](#cut-idle) starts with a flat PNG and bones and poses the exported layers
- [Wolf howl](#wolf-howl) turns overlapping layers with seven keyframe tracks
- [Fighter](#fighter): a two-legged figure drawn and posed at game size
- [Showcase](#showcase): the wolf, the bird and the lizard, three loops each

## A sheet an image model drew

<p align="center"><img src="../docs/img/gallery/generated_cast.gif" width="720" alt="The mushroom merchant, the lantern keeper and the dragon at game size, idling side by side"></p>

Three 8-pose idles in [`generated/`](generated), each asked for through `sheet_prompt.py` with the approved drawing
beside it: a lantern keeper (44x62), a baby dragon (63x79) and a mushroom merchant (55x59). `<name>_keep.json` is the
confirmed keep list: the face, the hands and what they hold, named; the marks `--features` proposed that are only
shading (the dragon's scales, the lines under the mushroom's cap) are off it.

```sh
python skills/pixel-anim-check/fix_sheet.py examples/generated/keeper_sheet.png --ref examples/generated/keeper_drawing.png --keep examples/generated/keeper_keep.json --fps 8 --out out --name keeper
python skills/pixel-anim-check/fix_sheet.py examples/generated/dragon_sheet.png --ref examples/generated/dragon_drawing.png --keep examples/generated/dragon_keep.json --fps 8 --out out --name dragon
python skills/pixel-anim-check/fix_sheet.py examples/generated/mushroom_sheet.png --ref examples/generated/mushroom_drawing.png --keep examples/generated/mushroom_keep.json --fps 8 --out out --name mushroom
```

| lantern keeper | dragon | mushroom merchant |
|:---:|:---:|:---:|
| <img src="../docs/img/gallery/generated_keeper_before_after.gif" alt="The keeper's idle: the sheet cut into frames, and after fix_sheet.py"> | <img src="../docs/img/gallery/generated_dragon_before_after.gif" alt="The dragon's idle: the sheet cut into frames, and after fix_sheet.py"> | <img src="../docs/img/gallery/generated_mushroom_before_after.gif" alt="The mushroom's idle: the sheet cut into frames, and after fix_sheet.py"> |

Asked this way, the sheets kept every face, and nothing is left to repair: the work is in bringing them down whole.
They showed that `prepare_sheet.py` broke faces the model had drawn right. The model's blocks are 5 or 6 px, but uneven,
and a figure that sinks as it breathes made the tool take them for smaller: pupils one pixel wide went, mouths
changed shape. It now reads the size of the sheet's own pixels and lets each grid line follow them
(`tests/whole_faces.py` holds it to that). `outline` still warns on two frames of the mushroom, whose
edge the model drew in colour there.

These lists were confirmed from `--features`. Naming the parts by box is shorter, and needs no list:
`--must "left eye=17,11,20,15" --must "mouth=20,18,22,18"` (see [fix_sheet.py](../docs/usage.md#fix_sheetpy)).

### Two sheets on a dark ground

Two idle sheets an image model drew on a dark ground, 12 poses each (6 by 2), in the same folder: a boy
with a headband and a sword, and a green blob that squashes and stretches. The drawings, `boy_drawing.png` (46x66) and
`blob_drawing.png` (17x16), are each sheet's first pose brought down to game size with
`skills/pixel-animate/shrink.py` (`--scale 6.0 --colours 24` and `--scale 21.3 --colours 16`).

```sh
# 1. what must stay: with the eye's colour, the face's marks come kept
python skills/pixel-anim-check/fix_sheet.py examples/generated/boy_sheet.png --ref examples/generated/boy_drawing.png --features --eye "#2b1e34" --eye-at 23,20 --out out --name boy
# 2. prepare, repair and check
python skills/pixel-anim-check/fix_sheet.py examples/generated/boy_sheet.png --ref examples/generated/boy_drawing.png --keep out/boy_features.json --eye "#2b1e34" --eye-at 23,20 --fps 8 --out out --name boy
# the sheet beside the result, as below
python examples/generated/before_after.py examples/generated/boy_sheet.png out boy

# the blob: the same three steps
python skills/pixel-anim-check/fix_sheet.py examples/generated/blob_sheet.png --ref examples/generated/blob_drawing.png --features --eye "#222640" --eye-at 4,7 --out out --name blob
python skills/pixel-anim-check/fix_sheet.py examples/generated/blob_sheet.png --ref examples/generated/blob_drawing.png --keep out/blob_features.json --eye "#222640" --eye-at 4,7 --fps 8 --out out --name blob
python examples/generated/before_after.py examples/generated/blob_sheet.png out blob
```

| boy | blob |
|:---:|:---:|
| <img src="../docs/img/gallery/generated_boy_before_after.gif" alt="The boy's idle: the sheet cut into frames, and after fix_sheet.py"> | <img src="../docs/img/gallery/generated_blob_before_after.gif" alt="The blob's idle: the sheet cut into frames, and after fix_sheet.py"> |

What `prepare_sheet.py` does to these sheets, each step a fault it showed:

- The outline (`#1c1f2b`) is near the ground (`#2f3649`): the key reaches six times the corners' own spread, not a
  fixed 90, so the outline stays.
- The model drew a soft shadow under the boy's boots; kept as figure it moved his feet 2-3 px a frame. It is dropped.
- The boy's eye, drawn near the ground's colour in one pose, was keyed out; a pocket the figure closes in is kept.
- The blob squashes 25 % and stretches 13 %; neither is taken for a pose drawn at another size, and the stretched
  antennae get room above the drawing's box instead of being cut.
- The blob is drawn 21.3 sheet px a pixel; the game grid is laid on those pixels, else its outline came out doubled
  and its feet broken.
- Each pose is set onto the first: the blob slid 1-2 px from side to side.

The boy then checks with no fault, and neither sheet has a mark to draw back. The blob keeps one fault: `planted`
names its feet spreading 2-2.5 px while it squashes (frames 2-4; the sheet draws them so). The boy's trousers are nearly the ground's own colour, and no colour tells them from a gap
between its legs: laid on the drawing as the frame is, they fall on its figure and stay, the gap on its air.

## Walker and flier

Small creatures drawn by [`make_examples.py`](make_examples.py), the same ones `pixel_anim_selftest.py` tests the
check on. The walker's frames are 34 px wide, the flier's 30 px; both have the eye `#ffcc33`.

| walker, idle | walker, move | the move, broken | flier, idle | flier, move |
|:---:|:---:|:---:|:---:|:---:|
| <img src="../docs/img/gallery/walker_idle.gif" alt="The walker's idle"> | <img src="../docs/img/gallery/walker_move.gif" alt="The walker's walk in place"> | <img src="../docs/img/gallery/broken_move.gif" alt="The walker's walk with one pose knocked 4 px sideways: it jerks once a cycle"> | <img src="../docs/img/gallery/flier_idle.gif" alt="The flier's idle"> | <img src="../docs/img/gallery/flier_move.gif" alt="The flier's flight"> |
| `walker_idle.png` | `walker_move.png` | `broken_move.png` | `flier_idle.png` | `flier_move.png` |

```sh
# the clean walker: "walker: 0 fault(s)", exit 0
python skills/pixel-anim-check/pixel_anim_check.py --loop idle=examples/walker_idle.png --loop move=examples/walker_move.png --frame 34 --eye "#ffcc33" --motion --out out --name walker

# one move pose knocked 4 px sideways: two "jump" faults around frame 8, exit 1
python skills/pixel-anim-check/pixel_anim_check.py --loop idle=examples/walker_idle.png --loop move=examples/broken_move.png --frame 34 --eye "#ffcc33" --motion --out out --name broken

# the flier casts a ground shadow, named with --shadow: "flier: 0 fault(s)"
python skills/pixel-anim-check/pixel_anim_check.py --loop idle=examples/flier_idle.png --loop move=examples/flier_move.png --frame 30 --eye "#ffcc33" --flier --shadow "#2b2430" --motion --out out --name flier
```

Each run prints the folder holding the contact sheet and GIF. The `png` and `gif` paths in
`out/<name>_check.json` point to the latest complete pair. Without `--shadow`, the checker counts the flier's shadow
as a stray piece.

## Figure

[`figure.png`](figure.png) is a person with a staff and a cape, and [`marks.json`](marks.json) holds its bones:
a rough line down the middle of each part, placed by eye. `body_parts.py` grows each part from its bone along the
drawing's own ink and colour edges.

<p>
  <img src="figure.png" width="200" alt="The example figure: a person with a staff and a cape">
</p>

```sh
python skills/pixel-animate/body_parts.py examples/figure.png examples/marks.json --out out --name figure
```

It writes `out/figure_parts_manifest.json`. Its paths, relative to `out`, locate `figure_parts.png` (the tinted
overlay), `figure_patches.png`, `figure_labels.png` (the cutting mask) and `figure_parts.json`.

## Cut idle

Run `python -I examples/cut_idle.py --out out/cut-idle` to build and check a hovering beacon. The script writes
`beacon.png`, `beacon-marks.json` and `hover.json`. It runs `body_parts.py`, then [`pose.py`](../skills/pixel-animate/POSE.md)
on the cut. One track lifts and lowers the body on twos. The head follows it. The script checks the art and
part strips together and compares every frame of the APNG with `beacon_idle.png`.

## Wolf howl

```sh
python -I examples/showcase/beast/howl.py --scene
python -I examples/showcase/beast/howl.py --listen --scene
```

The wolf dips its muzzle, lifts its head to call, takes a shorter second breath and settles. The chest carries
the upper legs and the paws stay planted. The neck, head, jaw, ears and tail follow the [keys](showcase/beast/howl.json)
in their own time. [howl.py](showcase/beast/howl.py) uses the showcase drawing's overlapping layers.
It checks that the first frame matches the standing wolf exactly and every pose keeps its ground pixels.
The part labels let the checker recognise the rigid head turn while the separate jaw opens.
The exposed areas of the neck and backing fur vary as they overlap.

The second command renders a firefly approaching the wolf's nose. The [listening gesture](showcase/beast/listen.json)
keeps all four paws planted for 108 frames. Its ears inherit the head's angle two and four frames late.
See `out/listen/firefly.gif` and `out/listen/wolf_pose_manifest.json` for the scene and the separate game art.

Read `out/howl/wolf_pose_manifest.json` for the 90-frame transparent strip, part labels and APNG.
The 576×464 atlas holds all 45 distinct poses. Play the `tiles` list at 30 fps for the full three seconds.
`--scene` adds `out/howl/moonlight.gif` at 4×. Copy that file to `docs/img/gallery/moonlight.gif` to refresh the gallery.

## Fighter

[`fighter/`](fighter) is a fighter in a stance, drawn at game size (48x64) from a skeleton by
[`fighter.py`](fighter/fighter.py). Its idle is one bounce of 8 poses: the torso moves on every pose, the limbs
further from the body move more, the head holds at the turns and the headband's tails come a pose behind it.

| the drawing | the idle | the idle as parts |
|:---:|:---:|:---:|
| <img src="fighter/fighter_art_8x.png" width="192" alt="The fighter's drawing, 8x"> | <img src="fighter/fighter_idle_4x.gif" alt="The fighter's idle, 4x"> | <img src="fighter/fighter_idle_parts.png" width="560" alt="The fighter's idle as a strip of frames, each part one flat colour"> |
| `fighter_art_8x.png` | `fighter_idle_4x.gif` | `fighter_idle_parts.png`, the strip the check reads the parts from |

```sh
python examples/fighter/fighter.py out/fighter
python skills/pixel-anim-check/pixel_anim_check.py --loop idle=out/fighter/fighter_idle.png --frame 48 --motion --eye "#3a1a14" --ink "#1b1420,#4a3346" --parts idle=out/fighter/fighter_idle_parts.png --palette out/fighter/fighter_art.png --ref out/fighter/fighter_art.png --out out --name fighter
```

The check prints `fighter: 0 fault(s)` with no warning. CI runs both commands.

## Showcase

[`showcase/`](showcase) holds the three creatures in the README's pictures. Each folder has the drawing as data
(`creature.py`: every pixel placed by hand, each moving part its own layer), the rig that poses the parts
(`*_rig.py`), `animate.py`, which rebuilds the strips, and a `check/` folder with what the check reads beside the
loops: a part strip for each loop, the drawing at game size and its palette.

### Wolf (`beast`)

A four-legged walker. Frame 93x52.

| the drawing | idle | move | attack |
|:---:|:---:|:---:|:---:|
| <img src="showcase/beast/beast_art_8x.png" width="220" alt="The wolf's drawing"> | <img src="../docs/img/gallery/beast_idle.gif" alt="The wolf's idle"> | <img src="../docs/img/gallery/beast_move.gif" alt="The wolf's walk in place"> | <img src="../docs/img/gallery/beast_attack.gif" alt="The wolf's attack: a lunge and a bite"> |
| | 60 frames | 32 frames | 40 frames, a lunge and a bite |

The first image shows the measured cut from `body_parts.py`. The second shows the animation rig at rest
and in a walk pose, with matching colours for the parts in both panels.

<p>
  <img src="../docs/img/parts.png" width="760" alt="body_parts.py on the wolf's drawing: bones placed by eye and the eleven parts it cut">
</p>
<p>
  <img src="../docs/img/gallery/pipeline.png" width="912" alt="The wolf's drawing, its rig at rest, the same parts posed mid-stride, and the finished frame of that pose">
</p>

[Watch the rig and the animation check in action](../docs/img/gallery/workflow.gif).

### Bird (`bird`)

A flier. Frame 86x69. Its wings and head use drawn keys (`bird_wings.py`, `bird_heads.py`).

| the drawing | idle | move | attack |
|:---:|:---:|:---:|:---:|
| <img src="showcase/bird/bird_art_8x.png" width="220" alt="The bird's drawing"> | <img src="../docs/img/gallery/bird_idle.gif" alt="The bird's idle"> | <img src="../docs/img/gallery/bird_move.gif" alt="The bird's flight"> | <img src="../docs/img/gallery/bird_attack.gif" alt="The bird's attack: a dive"> |
| | 72 frames | 32 frames | 54 frames, a dive strike |

### Lizard (`lizard`)

A low walker with a tongue strike. Frame 113x40. Its legs have their own module (`lizard_legs.py`).

| the drawing | idle | move | attack |
|:---:|:---:|:---:|:---:|
| <img src="showcase/lizard/lizard_art_8x.png" width="260" alt="The lizard's drawing"> | <img src="../docs/img/gallery/lizard_idle.gif" alt="The lizard's idle"> | <img src="../docs/img/gallery/lizard_move.gif" alt="The lizard's walk in place"> | <img src="../docs/img/gallery/lizard_attack.gif" alt="The lizard's attack: a tongue strike"> |
| | 60 frames | 32 frames | 34 frames, a tongue strike |

### Checking and rebuilding them

Each creature's full check command is at the end of its `animate.py` docstring; the wolf's is spelled out, option by
option, in [docs/usage.md](../docs/usage.md#the-showcase-creatures). All three print `0 fault(s)`.

```sh
python examples/showcase/beast/animate.py        # rebuild one creature's strips and its check/ files
python examples/showcase/make_showcase.py        # check all three, then redraw docs/img/hero.gif, check.png, parts.png
python examples/showcase/make_gallery.py         # redraw docs/img/gallery/, including workflow.gif
```

### What the check catches on them

[`make_gallery.py`](showcase/make_gallery.py) breaks the wolf's frames four ways and prints what the check says to
each:

<p>
  <img src="../docs/img/gallery/faults.png" width="820" alt="Four faults on the wolf: a pose knocked sideways (jump), a stray speck (apart), a colour off the palette (palette), feet off the ground (ground)">
</p>

<p>
  <img src="../docs/img/check.png" width="620" alt="The wolf's walk with the eye painted over on frame 6 (an eye fault, exit 1) and as drawn (0 faults, exit 0)">
</p>
