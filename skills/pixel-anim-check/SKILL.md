---
name: pixel-anim-check
description: Repair or rebuild a pixel-art sprite sheet an image model drew (a mouth, an eye or a hand gone in some frames, the design redrawn from pose to pose), write the request that keeps those losses down before the sheet is drawn, and check any sprite animation (idle, walk, attack, or any loop) for pixel faults. Takes the sheet and the approved drawing, or a strip, a frame folder or a GIF. Names what each frame lost and draws it back, measures how each part moves, and finds stray specks, added pieces, poses at another size, open outlines, sliding feet, pops and colours off the palette; writes a contact sheet and a GIF. Use whenever a sprite sheet comes back from an image model, whenever a sprite animation is made or changed, and before one is shown or shipped.
---

# Pixel-art sheets and loops: repair, rebuild, check

The job is an animation whose every frame is the approved character. An image model's sheet usually moves well and loses
the character: a mouth missing in frames 2 and 9, an eye turned to two dots, a headband become a cap. Those losses are
what to look for first. Anatomy (eyes, mouth, hands, limbs) matters far more than a speck on a robe.

**Your eyes find the losses; the scripts measure and mend.** Look at pictures enlarged (6x or more, nearest neighbour),
the drawing beside the frames. No exit code stands in for that: the checker sees pixel faults, not likeness, and it
has passed sheets with two mouths and a hand missing.

Scripts sit next to this file, in `${CLAUDE_SKILL_DIR}` (an agent that sees that text unfilled: the folder this file was
loaded from). They need Python 3.11+, NumPy and Pillow. `python -I` keeps stray files off the import path; if it hides
NumPy, drop the `-I`.

## A sheet an image model drew

**1. Look.** Raw sheet beside the drawing, enlarged. Per frame: is each eye, the mouth, each hand there and the same? Is
the design the drawing's (clothes, colours, what it carries), and are there things the drawing does not have?

**2. Choose the way.**

| What you see | Way |
|---|---|
| An idle or another small motion the drawing's own pixels can make, above all when the design changes from pose to pose | **Rebuild**: every frame from the drawing, the sheet only as the motion to follow |
| Good poses the drawing does not hold (a stride, a turn, an attack), with some things lost | **Repair** the sheet |
| The design is wrong on every pose, and the poses are ones the drawing does not hold | **Ask again** (below): neither way can invent them |

Rebuilding gives the cleaner result where it is possible: no texture redrawn on every pose, nothing lost. Repairing
keeps poses only the model drew. When the user asked for one of them, do that one.

**3. Run it, naming what must stay.** Both ways start here: the run repairs, and prints how each named part moves.

```sh
python -I ${CLAUDE_SKILL_DIR}/fix_sheet.py sheet.png --ref drawing.png --fps 8 --out out --name idle \
    --must "left eye=17,11,20,15" --must "right eye=23,11,25,15" --must "mouth=20,18,22,18" --must "right hand=6,37,10,43"
```

- `--must "NAME=X0,Y0,X1,Y1"` is a box on the drawing in its own pixels, column then row, both corners inside. Give one
  to each eye, the mouth, each hand and whatever makes the character who it is. You can see which these are; ask the
  user only when it is unclear whether something is meant to stay.
- `--leave "left eye@4"` keeps the sheet's own drawing on those frames (0-based): a real blink, a hand turned on purpose.
- `--move` for a walk or a run in place. `--grid CxR` when poses touch.
- A strip already at game size, or a loop with no drawing: use `pixel_anim_check.py` (below).

It writes `idle_strip.png` (the poses on the drawing's grid, nothing repaired), `idle_fixed.png`, `idle_repair.png`
(before and after), `idle_before_after.gif`, `idle_features.png` (your boxes: check they sit where you meant) and the
check's contact sheet. A frame it could not mend gets a prompt to redraw that frame alone.

**4. Look again**, at `idle_fixed.png` beside the drawing, every frame. What the script does not do: undo a redesign
(redrawn clothes, an extra pouch on five frames), hold the texture still, or change scale or colour drift. If much of
that is left, rebuild.

[SHEETS.md](SHEETS.md) explains each step, the options and the limits.

### Rebuild from the drawing

Take the motion from the sheet and the pixels from the drawing. The table the run prints gives each named part's place
per frame; name the head, the torso, the coat's hem or a held lantern too, to get theirs. Then, in a script:

- cut the drawing into a few layers (head with hair and face, torso, each arm with its hand, what it holds, legs), and
  move each by **whole pixels**. Never resample; for a sway, shift rows by whole pixels.
- the legs and feet stay where they are in an idle, and the body sinks onto them.
- paint what a moved layer uncovers from the drawing's own neighbouring colours, and close the outline there.
- use only the drawing's colours. With every offset zero the frame must be the drawing, pixel for pixel: check that.
- a small wobble in the table is the model's noise. Keep the motion's shape and smooth the rest.

pixel-animate has the craft of it: what makes a loop feel alive, blinks, cloth, hanging things, attacks.

## Before a sheet is drawn

`sheet_prompt.py` writes the request: the drawing enlarged into cell 1 of the sheet, and a prompt that names what must
stay. On 12 generated idles, marks lost before any repair went from 98 to 17 ([PROMPTS.md](PROMPTS.md)).

```sh
python -I ${CLAUDE_SKILL_DIR}/sheet_prompt.py drawing.png --who "WHO, one sentence" --motion "THE MOTION" \
    --keep "both eyes, the mouth, the red headband" --out ask
```

The motion is the user's to say. Attach the two pictures it writes in the order it prints, with the prompt.

## Any other loop

```sh
python -I ${CLAUDE_SKILL_DIR}/pixel_anim_check.py --loop idle=idle.png --loop move=walk.png --frame 32 \
    --ref drawing.png --eye "#ffcc33" --fps 12 --out check --name fox
```

A loop is a strip, a folder of frames, a GIF or an APNG. Add `--style redrawn` when every pose is a new drawing (made by
hand or by a model), `--motion` when the loop was posed from one drawing (it then judges timing and body motion too),
`--palette drawing.png` to hold the colours, `--flier --shadow C` for what flies, `--action NAME:strike:right` for an
attack. Name the loops `idle` and `move`: some checks are tied to those names. Exit 0 no fault, 1 faults, 2 a usage
error. Frames are 0-based.

What each fault and warning means, its usual fix, every option, and what is not checked: [CHECKS.md](CHECKS.md).

A fault is a place to look, not a verdict. Accepted, hand-drawn loops trip some of the timing rules, and a loop brought
closer to passing has been judged worse when played. If the art is right and the check is not, leave the art and say so.

## Before you hand it over

- Every frame enlarged beside the drawing: eyes, mouth, hands, what it carries, no specks, no holes, no colour that
  is not the drawing's. The background showing through a handle or between arm and body should be clear.
- The change from each frame to the next, last to first too: nothing jumps, nothing flickers on and off.
- Say what was lost and where, what was repaired or rebuilt, and what is still doubtful. Stills do not show how motion
  feels: if you could not watch it play, say so, give the GIF, and let whoever plays it judge the motion. Never offer
  a fault count as the animation's quality.
