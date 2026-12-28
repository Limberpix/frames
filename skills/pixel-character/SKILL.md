---
name: pixel-character
description: Design and draw a new pixel-art game character, or check one, so that it fits the game it is for. Use for "make me a character", a hero, enemy or villager, a sprite in the style of a screenshot, or a figure that looks amateur, too round or out of place beside the game's art. Covers reading a look off a screenshot (pixel size, figure height, light, tones), five measured looks, silhouette, proportions, faces, outlines or rim light, and drawing it ready to animate. For motion use pixel-animate afterwards.
---

# Drawing a character that belongs in its game

A character is judged beside the rest of the screen: at the game's pixel size, on its dark or bright ground, in motion.
Decide those first. A finely drawn figure at the wrong pixel size or with the wrong kind of outline still looks foreign.

`read_look.py` sits next to this file, in `${CLAUDE_SKILL_DIR}` (an agent that sees that text unfilled: the folder this
file was loaded from). It needs Python 3.11+, NumPy and Pillow.

## 1. Find the look

With a screenshot of the game, measure it, first the whole picture, then a box around one standing figure:

```sh
python -I ${CLAUDE_SKILL_DIR}/read_look.py shot.png --box X0,Y0,X1,Y1 --out look
```

It prints the size of one art pixel, the box in art pixels, how dark the picture is and its main hues, and writes the box
at one pixel per art pixel, enlarged. Look at that picture: count the head, the tones on one sleeve, what the outer edge
is made of. A photo-sharp store picture works; a video frame often reads twice too fine, so trust your eye on the enlarged box.

With no screenshot, take the nearest of these and say which. They were measured on store pictures and trailers of a few
pixel games (2026-12): a place to start, not limits. A reference gives sizes and rules, never a figure to copy: the
character, its clothes and its colours are your own.

| Look | Height (share of the screen's) | Build | Drawing |
|---|---|---|---|
| **Flat action**, side view | 35-40 px (1/6) | slim, head with its hair or hood 1/5 of the height, thin legs | no outline; 2-3 flat tones a material in large areas; the face one bright patch with no features; one strong accent colour on something loose |
| **Outlined top-down** | 28-32 px (1/18, nearer when zoomed) | head and hat half of the height, small hands and feet | outline in a very dark colour of the part itself, not black; eyes 1-2 px; a round dark shadow on the ground |
| **Grim top-down** | about 60 px (1/8) | six to seven heads tall, real gear | muted cloth, small parts told apart by dark gaps; weapon a layer of its own; casts a real shadow |
| **Film**, side view in a 3D set | about 60 px (1/7) | long thin legs, a coat or a pack that makes the shape | nearly a silhouette, few inner lines; a 1 px bright rim on the side of the light |
| **Diorama**, big figure in a 3D set | about 100 px (almost 1/2) | seven heads tall | 4-5 tones with cloth folds; the face modelled by shade alone, eyes hardly drawn; one saturated garment |

## 2. Decide in one line

Who it is, what it does in the game, and the one thing that names it at a glance: a scarf, a hood with a long tip, a broad
hat, a pack larger than its owner. What it carries must fit what it does. Then ask what else it could be taken for: a red pointed
cap with a feather is a garden gnome, whatever the brief said. Tell the user that line.

## 3. Silhouette first

Fill the figure with one dark colour and look at it at game size.

- It must be told from the game's other figures, and show which way it faces.
- **No balls.** A round head on a round body with round feet reads as a toy. Shoulders wider than hips or the reverse, a
  slanted hem, a bent knee, a cut-off sleeve: build it from wedges and straight edges with a few curves.
- **Weight on one leg,** the other a pixel or two forward; shoulders tilted against the hips. Two equal legs are a doll.
- Open gaps (between arm and body, between the legs) of 2 px or more, or none.
- **A weapon** reads at 2 px thick, about half to two thirds of the figure long; a slanted 1 px shaft breaks into dots.
- **Something loose** (scarf, coat tail, hair, strap), 3 px wide or more at its root: it carries the motion later.

## 4. Colour and tones

- Few materials: skin, two garments, one accent, one metal or leather. One of them holds most of the area.
- Each has a light, a middle and a dark tone (large figures 4-5), the dark one shifted toward the cold of the place, the
  light one toward its lamp. Tones lie in **whole areas** that follow the form: the lit side of the coat, not a stripe
  along every edge. Single pixels of another tone are dirt.
- Light comes from one side. The far arm and the far leg are one tone darker as a whole: that is depth.
- The figure must stand out from the ground it walks on: put it on the game's own background and squint.
- Accent: the one saturated colour, on 10-20 % of the figure with all its tones, not repeated in small change everywhere.

## 5. The face

At 40 px and less a face is one bright shape under hair, hat or hood; it shows direction, not features. At 60 px a dark
eye of 1-2 px and a shade under the brow. At 100 px shade brow, nose and jaw; mouth as a shade. Features drawn finer than
one pixel turn to dirt as soon as it moves.

## 6. Draw it to be moved

Draw back to front in layers from the start: far arm, far leg, loose part, near leg, body, head, near arm, weapon. Under
each layer paint what it hides. Then a new pose is a new position of the layers, not a new drawing, and
[pixel-animate](../pixel-animate/SKILL.md) can use them. A script of filled shapes with whole-pixel corners is a good
first pass; correct its edges by hand, pixel by pixel. If an image model draws it, ask at the look's height, and bring it
onto the grid with pixel-anim-check's `prepare_sheet.py`.

A turn is drawn anew: the chest narrows, the far shoulder goes behind, the face moves to the edge of the head. A figure
squeezed sideways looks like turning paper.

**An attack** in the action looks is few poses: wound up the other way 60-100 ms, then at once the finished strike, held
while the cut stands, then back in two or three poses. Loose parts arrive two poses later.

## 7. Check

1. `python -I ${CLAUDE_SKILL_DIR}/read_look.py figure.png` on the transparent drawing: height, tones, specks, outline.
2. At game size on the game's background (none given: a dark ground of the place's hue at the game's canvas size), beside
   another figure of the game if there is one. Enlarged x8. As a flat silhouette.
3. Say what is weakest and redraw that, at least twice. The first drawing is never the one to show.
4. For a whole cast, show one character and wait for a yes before drawing the rest.
