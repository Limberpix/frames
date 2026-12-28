# A sheet an image model drew: prepare, keep list, repair

What `fix_sheet.py` runs, step by step, and how to run a step alone. Read it when a result needs explaining or a step
needs other options; [SKILL.md](SKILL.md) has the way to work.

- [Prepare](#prepare): the sheet onto the drawing's pixel grid
- [What must stay](#what-must-stay): `--must` and `--leave`, the keep list, its limits
- [Repair](#repair): what is drawn back, from where, and what is not

## Prepare

An image model gives a grid of poses on a flat background, at its own size. Bring it onto the approved drawing's
pixel grid before checking it:

```sh
python -I ${CLAUDE_SKILL_DIR}/prepare_sheet.py sheet.png --ref drawing.png --out out --name idle
```

It keys out the background (transparency, or the corners' colour, within six times the corners' own spread so a dark
outline on a dark ground stays, and the fringe of a screen: a green key, or another
vivid colour the drawing has nothing near), drops a ground shadow drawn under the feet (the ground's
colour darkened, in the figure's lowest quarter), keeps a pocket the figure closes in all round unless it is the
ground's own colour (an eye drawn near the ground's colour stays; a gap between arm and staff goes), and on a
ground that is no screen, one of the ground's colour too when it falls on the drawing's figure (a boy's dark
trousers on a dark ground stay; the gap between its legs, on the drawing's air, goes), finds the grid
(or takes `--grid CxR`), gives every pose one scale (the size of the sheet's own pixels where they are clear; a pose 5 % off by its area and 4 % by its width the same way
keeps its own, from its height or, crouching, its area, and is named; a squash or a crouch keeps the sheet's), puts the feet on the
drawing's feet, lays the game grid on the sheet's own pixel edges when it is crisp pixel art, each line following its
uneven blocks (else a game pixel straddles two of them: pupils and mouths in pieces), sets each pose up to 4 px
sideways, its soles on the first pose's when they are the same, else where that makes them a tenth more alike (a model places each pose its own way, and the loop slid from side to
side), and brings each pose down by vote on one palette (the drawing's own colours when it has 64 or fewer). A pose
reaching past the drawing's box (a stretch, an antenna, a scarf's tail) gets room instead of a cut: the frames grow
by what it needs, and `<name>_ref.png` is the drawing with the same room (`fix_sheet.py` uses it; give it as
`--ref`, and move `--eye-at` by the room on the left and the top, when checking by hand). It writes
`<name>_strip.png`, frames of the drawing's size side by side, and prints the check command for it. Run that with
`--style redrawn` and the rate the game plays at.
- Look at the strip first: a pose cut by its cell, two poses in one cell (give `--grid`; a `look:` line names the ones
  it can tell), a background colour left on the figure.
- On a 2048 px generated sheet of a 160 px wizard (4x4, a green key, sparks beside the staff) it found the 16 poses
  and matched the trial pipeline's silhouette on 99.6 % of the pixels.

## What must stay

**Name it by eye, with `--must "NAME=X0,Y0,X1,Y1"`** (`fix_sheet.py`): a box on the drawing in its own pixels, column
then row, both corners inside, fitted to the thing itself. It works for any size and colour, and inside the figure (a
hand resting on a coat, a mouth in the eye's own dark), where the tool's reading of the drawing by itself has no mark:
on a sheet with a mouth erased in two poses of eight, an eye in one and a hand in one, the automatic list named none of
the four, and four boxes named all four. A named part

- is followed by its surroundings, and counts as shown when 70 % of its pixels are, in near colours, and as much of
  the colours that set it apart from what lies round it;
- is copied from the nearest pose that holds 90 % of it, placed to the pixel by the named parts beside it (the eyes
  over a mouth). When most poses lost it, or none holds it whole, every pose takes the drawing's, so it does not flicker;
- never counts as a blink: say it with `--leave "left eye@4"` (0-based frames; no `@` for every frame), for any drawing
  of a named thing that differs on purpose. The named eyes shut in a squash, and a hand carried off by bent knees, are
  named until you do.

Measured on nine generated sheets, 39 parts named by eye, each erased from one pose at a time: 324 of 344 named (12 of
the 20 missed are one 4 px foot). On the same sheets untouched it named 11: eyes shut or squashed (6), a hand the bent
knees carry off (3) and a hand drawn smaller (2). The limbs the tool reads off the drawing itself are kept beside the
named parts as `part N`.

`--must` writes the list it used, `<name>_keep.json`, and its picture, `<name>_features.png`. The older way, a list of
candidates read off the drawing (`--features`, then `--keep`), follows. It suits a drawing whose marks are many (a
painted robe's stars), and `pixel_anim_check.py` alone.

- **The candidate list, and what may come and go.** A spark leaving a staff, a twinkle, a mote is
  meant to vanish; the mouth and the eyes are not. Pixels alone cannot tell them apart, so ask the user:
  1. `--features` (with `--ref`, else the first frame, its parts then read off every pose and kept where most poses hold them) lists the candidates and checks nothing: each mark a patch
     closes in (an eye, a mouth, a stud; a patch is a colour and its near tones, so a face painted in three skins
     still closes in its mouth; marks nearer each other than the keep check's reach are one) and each part thinner
     than the body (a limb, a hand, a tail, a staff; kept) and each small piece apart from the figure (a spark, a
     mote; not kept), numbered on `<name>_features.png` and written to `<name>_features.json` in `--out`. Kept: with
     `--eye`, the marks of the patches near the eye (the face), the rest unkept, whatever the frames show (a model
     that drops an eye in half the frames must not untick it); without it, the marks the frames hold in most poses; with neither `--ref` nor `--eye`, no mark (nothing tells a face's from a texture's: tick them).
     Every part is kept: a limb lost is what a player sees first; a band across the figure (a headband between the hair and the face) beside the face. `fix_sheet.py` reads a painted drawing (over 64
     colours) brought onto the strip's palette (`<name>_drawing.png`), and the eye colour likewise.
  2. Show the picture to the user. Name what they keep, set `"keep": false` on what is shading or texture, and add
     `"transient": [{"name": "staff spark", "box": [top, left, bottom, right]}]` for the places where things come
     and go on purpose (boxes on the drawing's pixels). Tick a piece apart from the figure only when it lasts (a
     held gem, an orb): specks and embers come and go, and ticked are named lost on a fifth of the frames.
  3. `--keep PATH` then judges it: `keep` names each kept feature in every frame it is missing from, a majority or
     not (it takes `lostmark`'s place), an eye-coloured one may blink once or twice, and a piece wholly inside a
     transient box is no `apart` fault. A kept piece is a piece of the frame apart from the figure near its place
     (6 px at least), holding its colour, so a sparkle lost beside a crystal of its colour is named. A kept mark is followed by its surroundings on the drawing (the list holds
     them): on each frame they are found near the place the whole figure's move gives, and the mark is looked for
     there, so a face that sinks while the body squashes is not lost; surroundings not found there are looked for
     up to 15 % of the figure's height off, so a mouth on a head that sways on its own, or a stud on a swinging
     hand, is followed too. An eye is any mark there holding the eye's
     colour or a near tone, however the model drew it (lid, white and pupil, or the lid alone), and an eye against
     the hair line, which no patch closes in, is read on the face's edge; so is any kept mark in its own colour or a
     near tone, as a frame may draw a mouth a few px low, onto the chin's outline. A kept mark not at its place but
     with a like mark up to 2.5 times as far off, one the drawing does not draw there itself, is named drawn off
     its place, not missing (a mouth that jumps reads as broken when the loop plays; it was not lost). A kept part (a limb) is missing where under
     half its pixels show in their colours where its surroundings put it, or under half of its core (its cells 40
     or more off every colour round it on the drawing, as a headband's red knot on dark hair: a knot whose red is
     erased or drawn in the hair's colour keeps its outline, and so over half its pixels), unless turned round where it meets the
     figure (up to 35 degrees, as a walk swings its legs and arms) 80 % of it shows in near colours, its outside edge
     in the air and not on another kept part's pixels (a part with no core, drawn in the colours round it, not sunk in what it would join: an erased hair-coloured tail is not found turned onto the head); the repair copies it from the nearest frame that shows it. A kept band (a strip of one colour along a row, a column or a slant, 6 px or more long, 1-2 thick, no patch closing it in; a strap over a tunic is listed unkept) counts only in colours nearer its own than any round it: a red headband redrawn in the skin under it is lost. It is copied only from a pose holding 90 % of it, else drawn from the drawing. A pose a repair leaves cut short (its neighbours now hold the whole part) is drawn in a second pass.
     A kept part that shows, but far less of it drawn exactly in place than on the poses either side (under 0.7 of
     both, and under 0.65 of its pixels; or two poses side by side, each under 0.55 of the whole poses either side of the pair), is named cut short (a limb cut to a third still fills the pixel of slack
     with its stump); not in a walk, which poses its limbs otherwise each time. A kept mark drawn twice, a piece in
     its colours beside it that the drawing has not, closed in by one colour, in a few poses (a third eye, a doubled
     mouth), is a `doubled` fault; the repair paints the copy over with its patch's colour. A copy of a 1-px mark,
     or one touching another mark (it reads as that mark grown), is not found, nor a speck's (a mark under 1/40 of
     the figure's height a side: a painted robe draws new stars beside its old ones), nor one on a mark the frames
     lose on more than one pose.
     On the generated wizard idle, the mouth's frames are exactly the four its reviewer named, and the
     staff's sparkles, 16 `apart` faults without a list, give none.
  - Measured on six idle sheets an image model drew (two characters, `tests/known_losses.py`: each mark of the
    first frame erased in chosen frames of the real frames): `keep` named 163 of 163 erased frames and no other;
    the repair put the mark back, as the keep check reads it, in 163 of 163. Along the route `fix_sheet.py` runs
    (`--ref`, `--eye`): the fighter's eye, erased in 3 separate frames, is named every time, and once or twice a
    loop passes as a blink; the wizard's face, 4 of 4 and 3 of 3 on two sheets.
  - Its limits: a mark followed by its surroundings is looked for within 1.6 % of the figure's height of where they
    put it (2.6 px on a 160 px wizard; 2 px at least), and marks closer than that are one feature. The wizard's eye,
    5 px from its mouth, is its own; its nose and mouth, 2.5 px apart and drawn as one mark on most frames, are one
    (a nose kept apart would be named missing wherever the model drew the one mark). On a 17 px generated blob the
    eye merges with the body's dark shading in a few frames and is named missing where it shows: on a figure that
    small, look at the frames named. On a small painted face the model often redraws the mouth in another colour
    and 2-3 px off: `lostmark` alone then misses it (2 of 12 on the wizard sheets) and the keep list finds it.

## Repair

When `lostmark` or `keep` names a mark (a mouth, an eye, a stud) or a kept part (a limb) missing in some frames of a
generated sheet, `repair_sheet.py` draws it back:

```sh
python -I ${CLAUDE_SKILL_DIR}/repair_sheet.py idle.png --frame 64 --keep face_features.json --eye "#2b3a63" --out out --name idle
```

It checks the frames in `--style redrawn` (with `--keep`, the kept features; else `lostmark`'s vote), and for each
frame without the mark takes it from the nearest frame that has it (the next, if its mark does not read there). It
places it by the marks beside it (the eyes beside a mouth), or else by matching the pixels around it, and draws it
only over the patch's own pixels, never over air or an outline. A kept feature no frame shows is drawn from the
approved drawing (the keep list holds its pixels), with the skin a pixel round a mark, where the check looks for
it. Frames that lose nothing stay pixel for pixel. A kept mark the check names drawn twice (`doubled`) has its copy
painted over with its patch's colour. A kept mark the check names drawn off its place is moved back: its old place
painted with its patch's colour, its own pixels drawn where the check looks for it (within a pixel). Without a keep
list a mark drawn a few pixels off is left alone (it moved, it was not lost). A drawing or move the check still
reads as lost or off is undone, and the prompt for a frame still holding a mark off its place asks to put it back.
It writes `<name>_repaired.png`, `<name>_repair.json` (each repair and each skip, the faults before and after) and
`<name>_repair.png` (before and after, repaired frames framed green). Each frame still missing something after the
repair gets a prompt to redraw that frame alone with an image model (printed as `redraw frame k: ...`, and
`"redraw"` in the log): give it to the user with the frame's number. Exit 0: nothing left; 1: a mark still missing;
2: a usage error.
- Show the user `<name>_repair.png` and a GIF of the repaired strip before using it.
- On the generated wizard idle it put the mouth back in the four frames its reviewer named, and undid its drawings
  of a robe star the check had read as lost where it had only moved.
- `--gaps` also closes the outline's gaps on every frame (a run of 1-4 coloured edge pixels with edge ink at both
  ends takes the ink's colour), for a model that breaks the outline at random so it flickers. It touches every
  frame, and a trim colour reaching the silhouette's edge between ink pixels turns to ink too: ask the user first,
  and show the before-and-after picture. On the generated wizard idle it closed 1431 px over its 16 poses and the
  check's `gaps` fault went away.
- On a generated wizard sheet whose every frame draws the mouth faint, the drawing lent it to 4 of 8 frames; the
  other 4 shade the face so that a mouth drawn there does not read as one, and got a prompt each.
- Not repaired yet: colour, scale and anchor drift.
