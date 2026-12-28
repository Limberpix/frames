---
name: pixel-animate
description: Animate a side-view pixel-art character or creature from one approved drawing, keeping its look pixel for pixel. Use for idles, walks and flight, actions and attacks, to rebuild an image model's sheet from the drawing, or to fix stiff motion or a lost likeness in a sprite. Covers cutting the drawing into layers, moving them by whole pixels, cloth, hanging things, blinks, wings, tails, gaits and strikes. Top-down and isometric animations are outside its scope.
---

# Animating a pixel-art drawing

The result has to do two things at once: be the approved drawing on every frame, and move like something alive. A
redrawn figure that moves well is a different character; a faithful one that moves as one stiff piece is paper. So the
drawing's own pixels are moved, in pieces, by whole pixels.

Scripts sit next to this file, in `${CLAUDE_SKILL_DIR}` (an agent that sees that text unfilled: the folder this file was
loaded from). They need Python 3.11+, NumPy and Pillow. `python -I` keeps stray files off the import path; if it hides
NumPy, drop the `-I`.

## 1. Look at the drawing, enlarged

Find what it is made of (head, hair, torso, each arm and hand, legs, cloth, what it carries), what overlaps what, and
which parts are loose: those give the motion its life. Then ask whether the drawing holds the poses the loop needs. A
breath, a sway, a lean, a blink, a swinging lantern: yes. A figure drawn standing toward the viewer has no side-on stride
and no raised arm in it. Say so before building, and offer new key poses, drawn or generated (pixel-anim-check asks a
model for a sheet and repairs it).

The request decides what the animation shows. Take open choices (length, rate, which arm leads) yourself and name them in
a line; ask only when a wrong guess would waste the work.

## 2. Cut it into layers

Masks written by hand from an enlarged grid are fine for a small sprite. `body_parts.py` helps on a bigger or crowded one:
you mark a rough bone in each part, it finds the edges along the drawing's ink ([RIG.md](RIG.md#cut-the-drawing)).

- What hangs or is held is a layer of its own, a child of what carries it. A hand stays with its arm, not its prop.
- Under every layer that moves, paint what it uncovers: the drawing's neighbouring colours, ink where an edge runs.
- With every offset at zero the layers must give back the drawing, pixel for pixel. Assert it in the script.

## 3. Move the layers

- **Whole game pixels only.** No fractional move, scale or smooth rotation: each resamples the art, and the texture
  crawls. Bend by shifting rows or columns whole pixels; turn a part with three such shears. Shifted rows leave
  teeth in a slanted outline and pinholes behind it: fill them. A squash drops a row, a stretch repeats one.
- **The drawing's colours only,** plus any you declare for an effect.
- **Room for the widest pose.** Widen the frame by the same amount on both sides, so the figure stays centred.
- **Feet that stand do not move.** The body sinks onto them; the rows between take it up.

`pose.py` plays keyframes of slides and turns over a cut ([POSE.md](POSE.md)). For cloth, a stretch, a blink or a flame,
write your own script: a table of whole-pixel offsets per part and pose, drawn back to front, is all it takes. A large
painted drawing is posed at its own size and brought down with `shrink.py` ([RIG.md](RIG.md#a-large-painted-drawing)).

## 4. Make it live

- **One cause, and things that follow.** The chest breathes; head, shoulders and arms ride it; hair, hem, scarf, tail and
  lantern arrive a pose or two later, travel a little farther, and settle last. That lag is what reads as weight.
  It belongs to loose things: a head a pixel off its neck shows the cut, and a rise passed up the body part by part
  reads as a shiver.
- **Cloth and hair** move more toward the free edge than at the root. **A hanging thing** swings from its handle, slower
  than the body, and stays upright enough to read. **A flame** changes shape every pose or two, on its own.
- **Ease with time:** linger at the top and the bottom, pass quickly between. Equal steps look mechanical.
- **A blink** is one half-shut pose, one or two shut, one half-shut: the lid in the skin's shade, the lash line lower.
  Once a loop or less, not at the loop's seam.
- **Break the repeat** in a longer loop: two breaths, the second a little different, one blink between them.
- **Size it to be seen** at the size the game shows. One pixel of chest is a breath on a 60 px figure; loose parts want
  two or three.
- An **action** winds up the other way, strikes in one or two poses, overshoots, and comes back slower than it went. Its
  key pose must read as a flat silhouette.

Bodies and gaits have their own rules. Read the part of [MOTION.md](MOTION.md) that fits before building one:

| For | Read |
|---|---|
| Hold lengths and frame counts of published idles, walks and runs | 3.0, 3.2, 3.3 |
| Wings, hovering, insects | 3.5, 3.6 (a side-on wing foreshortens, it never turns like a door) |
| Snakes, tails, chains | 3.7, 3.10 |
| Two and four legs | 3.8 |
| Heads and faces; seams of the loop; light and effects | 3.9, 3.11, 3.12 |
| Attacks, jumps, landings | 3.13, 3.14 |

The numbers there come from published sprites and from this repo's own showcase, judged by one person. They are where to
start, not limits: the look decides.

## 5. Look, check, show

1. Every pose enlarged, in order, beside the drawing: holes and slivers where a layer moved off, a spur or a gap in the
   outline, a face that changed, a part cut by the frame's edge.
2. The change from each pose to the next, last to first too. A jump, a dead stop or a lone twitch shows there.
3. The check, for the pixel faults an eye tires of ([its options](../pixel-anim-check/CHECKS.md)):

   ```sh
   python -I ${CLAUDE_SKILL_DIR}/../pixel-anim-check/pixel_anim_check.py --loop idle=idle.png --frame W --ref drawing.png \
       --palette drawing.png --motion --fps 10 --out check --name fox
   ```

   Fix what is broken. Do not tune good motion to silence a timing rule: loops moved toward passing, and toward a
   reference by pixel difference, have been judged worse when played.
4. Hand over the strip and a GIF at the game's rate (a GIF keeps time in 10 ms steps, and Pillow joins equal frames
   into one longer hold), and say what moves, how long the loop is and what is doubtful. Stills
   do not show how motion feels: if you could not watch it play, say so, and let whoever plays it judge.

When a reviewer says something is wrong with the motion, repair that motion. Removing it is not a repair.
