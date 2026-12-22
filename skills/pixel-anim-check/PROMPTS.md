# Asking an image model for a sheet that keeps its character

Limberpix Frames repairs what a generated sheet loses. Fewer losses to repair start with the request. This page is how to
ask an image model for a pixel-art sheet of an approved drawing so that its poses keep the drawing's design, size,
grid and face. It does not decide the motion: say that in your own words.

```sh
python -I ${CLAUDE_SKILL_DIR}/sheet_prompt.py drawing.png \
    --who "a boy swordsman facing the viewer, holding a sword" \
    --motion "an 8-frame idle loop: breathing, the body sinks a little and rises back, his hair sways a little, and the feet stay on the same pixels" \
    --keep "both eyes, the mouth, the red headband, the sword in his hand, the belt" --out ask
```

It writes `ask/sheet_template.png`, `ask/drawing_big.png` and `ask/prompt.txt`. Attach the two pictures **in that
order** (through the tool's image input: a path written in the prompt is not a picture), paste the prompt, and run
`fix_sheet.py` on the sheet that comes back. Look at the sheet beside the drawing before anything else (below).

## What it changed, measured

One image model, 2026-12-05: three approved drawings (a 48x64 fighter in a side view, a generated 46x66 boy
swordsman, a painted 160x160 wizard), an 8-pose idle each, two sheets asked for plainly and two through this
page. The sheets are of that day; the numbers were measured again on them on 2026-12-22 with 0.1.42, which reads more
features than the first tool did (a headband, more of the wizard's parts: 68 and 14 were lost then).
The plain request was what a user would write: the drawing attached, and "make a pixel-art sprite sheet of
an 8-frame idle animation of <who>: 4 columns and 2 rows ... flat solid magenta background". Every sheet went
through `fix_sheet.py` with the keep list `--features` proposed (the face's marks and the thin parts, with `--eye`).

| | plain | this page |
|---|---:|---:|
| Kept marks and parts missing or moved, before the repair (frame by feature, 6 sheets) | **98** | **17** |
| Frames the repair could not mend (a redraw prompt each) | 20 | 8 |
| Distance from the drawing, mean over the poses (fighter / boy / wizard) | 0.75 / 0.76 / 0.75 | 0.25 / 0.56 / 0.54 |

Both columns on a magenta ground, the key the first version of `sheet_prompt.py` picked; it now picks green for all
three (the key colour, below). The distance is a pose against the drawing on the drawing's own grid (prepare's): the drawing's pixels it lacks,
its pixels off the drawing's figure and the pixels whose colour differs visibly (0.1 in OKLab), over the drawing's
pixels. The idle's own motion is in it, on both sides.

- **Asked plainly, the model redrew the design.** The fighter's red headband came back a purple cap with orange
  ties on both sheets (and his fists in wraps on one, his shoes red on the other); the boy's sword changed hands and his sheath went; the wizard's face
  lost its shading. A design changed on every pose is not lost *between* frames, so the check sees little of it: on
  these two fighter sheets it names the headband's red band on 4 and 8 poses, the repair draws that back from the
  drawing, and they end at **0 faults** with the purple cap still on. Only the distance (or a look) shows it. Through
  this page the design stayed on every pose of all six sheets.
- **The boy's losses went from 22 and 8 to 2 and 0**, his face, headband and sword on every pose. The 2 are a false
  alarm: a hand and leg, read as one part, called cut short on two poses that draw them whole.
- **The wizard's mouth was not helped.** On a painted 160 px face whose nose and mouth sit 2-3 px apart, asking for
  a mouth of whole pixels did not hold it: missing or moved in 4 and 0 of the 8 poses asked plainly, in 0, 6, 7 and 2
  through this page (the last two on green). The repair draws it back. What did go is the marks lost on every pose
  (the design redrawn): 3 and 2 a plain sheet, 1, 0, 0 and 0 through this page.
- **The key colour.** With a magenta ground the wizard (purples on a quarter of its pixels) came back with a
  magenta fringe on the cape and the staff, which the check reads as broken outline (`gaps` on both sheets). On
  green, which `sheet_prompt.py` now picks for it, neither fringe nor `gaps` came back (two more sheets; their
  losses before the repair, 7 and 11, are the face's: the mouth and the marks beside the eyes).

Two sheets a side per character is little: read these as what happened, not as rates.

## What it gives the model, and why

1. **The sheet with the first pose already drawn** (`sheet_template.png`): the whole grid of cells on a flat key
   colour, cell 1 holding the approved drawing enlarged by a whole number (nearest neighbour, so every drawing
   pixel is a square block), the other cells empty. The model fills cells beside a figure it can measure, so it
   keeps that figure's size, block size and design. Asked with the drawing alone, it draws its own idea of the
   character at its own size.
2. **The drawing enlarged by the same number** (`drawing_big.png`), as the second picture: the design to copy. A
   48 px drawing attached as it is shows the model a blur.
3. **"THE ONLY CHANGE: in cells 2 to N, draw ...; leave cell 1 exactly as it is"**: the request is an edit of a
   picture it was given, not a new picture.
4. **The block size in words** ("one pixel of the character is a square block of 6x6 pixels of the image, the same
   in every cell"), and every pose as tall and as wide as in cell 1, at the same place in its cell, on the same
   ground line.
5. **The marks to keep, named** (your `--keep`), and **each eye one or two whole pixels, the mouth whole pixels,
   never finer than one pixel of the grid, in the drawing's colours**: a mark finer than a block is what a reading
   onto the grid drops.
6. **No lines between the cells, numbers, text, shadow, ground or glow**: each of these is cut out or keyed by
   `prepare_sheet.py` with some loss (a ground shadow moved a generated boy's feet 2-3 px a frame).
7. **A key colour the figure does not lean to**: of magenta, green and blue, the one whose hue the figure's
   saturated pixels have least (`--key` to choose it yourself). A key near the figure's own hues tints its edge.

## When it comes back

- **Look at the sheet beside the drawing first.** A model that redraws the design redraws it on every pose, and
  nothing is then lost between frames: the check will not name it. Generate again; do not repair a sheet of
  another character.
- Then `fix_sheet.py`, as SKILL.md says. A frame it cannot mend gets a prompt to redraw that frame alone.
- If the poses touch, give `fix_sheet.py --grid CxR` (the template's grid).

## Not measured here

Three more points, none of them tried on these sheets:

- Words about a style (a number of colours, "flat shading", "8x8 pixels") are not followed and pull the look off the
  reference's: the pictures carry the look.
- Asked to draw "the same character once more" with nothing to change, a model copies the reference cell for
  cell, what it lacks included.
- In a side view a model cannot tell the character's left leg from its right: name the near leg (the viewer's side)
  and the far leg.
