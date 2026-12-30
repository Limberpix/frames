# Changelog

All notable changes to this project are listed here, newest first, under Added, Changed and Fixed.
Versions are numbered major.minor.patch, and every update to main raises it: an update raises patch (0.1.0, 0.1.1,
0.1.2), and minor or major only for a larger step. Write an update's notes under `## [Unreleased]`, then run
`python tools/version.py bump patch` before the commit. Claude Code gives installed users a new copy only when the
version in `.claude-plugin/plugin.json` changes: commits pushed without it never reach them.

## [0.1.47] - 2026-12-30

### Changed
- pixel-animate: a large effect needs a new picture on every frame or every second one, how to get them from an image
  model, and when the effect starts, peaks and falls.

## [0.1.46] - 2026-12-29

### Added
- **`pixel-character`, a skill for drawing a new character that fits its game.** It starts from the look: the size of one
  art pixel, how tall a figure stands, its light and its tones, read off a screenshot by `read_look.py` or taken from a
  table of five looks measured on store pictures of today's pixel games. Then silhouette, tones in whole areas, the face
  at each size, layers ready for pixel-animate, and what an attack's poses need.
- `read_look.py` says when it doubts itself: a store picture is a JPEG, and its 8-pixel squares can pass for art pixels.

## [0.1.45] - 2026-12-28

### Added
- **`fix_sheet.py --must "NAME=X0,Y0,X1,Y1"`** names what every frame has to show as a box on the drawing: an eye, a
  mouth in the outline's own dark, a hand resting on a coat, a headband. The list read off the drawing had no entry for
  some of these. A named part is followed, placed to the pixel by the named parts beside it, and drawn from the
  drawing on every frame when the model changed it on most of them. `--leave "NAME@K"` keeps the sheet's own drawing on
  a frame (a real blink). On nine generated sheets, 39 parts named by eye, each erased from one pose at a time:
  324 of 344 losses were named. On the same sheets untouched, 11 poses were named too (eyes shut or squashed, hands
  moved or drawn smaller), which is what `--leave` is for.
- `fix_sheet.py` prints how each named part moves, in whole pixels a frame: the motion to follow when the frames are
  built anew from the drawing.

### Changed
- **Both skills are rewritten, short, around what to decide.** The agent looks at the sheet beside the drawing first and
  picks a way: rebuild every frame from the drawing with the sheet as the motion to follow, repair the sheet, or ask
  the model again. The tables moved to files read when needed: `CHECKS.md`, `SHEETS.md`, `RIG.md`. Tried with Claude
  Opus 5.6 on three tasks, one run each: the two repairs took 150k tokens where the old text took 192k and 173k; the
  idle from one drawing took about the same (183k, 187k). In stills the results looked equally good.
- `pixel-animate` says how to make cloth, hair, hanging things, blinks and flames move, and that what is loose arrives a
  pose or two late. Its guide said in one place that no part may lag and in another that it should.
- `outline` allows a frame what the drawing itself leaves open (`--ref`), half as much again.
- `choppy` no longer faults a loop for the frame rate it was asked for, when every frame is a new pose.

### Fixed
- **The repair drew a lost eye and then painted it over.** An eye the model drew in a wrong colour is also a piece added;
  that piece was taken off last, and the eye just drawn over it went too. The check let the bare face pass as a
  blink, and the tests took the check's word. They now look for the mark in the picture: of 40 marks changed on the boy
  and the blob, 0.1.44 brought back 30, this version 39.
- One eye gone while the other looks is a loss, not a blink. An eye that touches the hair or its brow is still seen.
- A dark edge near a lost eye was taken for the eye moved, and the eye was left out.
- `prepare_sheet.py` takes a vivid ground (blue and magenta as well as green) for a screen: its fringe is cleaned and
  what shows through a lantern's handle is a gap. Dark and green grounds come out as before, pixel for pixel.
- `prepare_sheet.py` left a pose's feet 2 px off when its knees straightened: the same soles are now found up to 12 px
  away, not 4.
- The keeper's and the dragon's example pictures are drawn again.

## [0.1.44] - 2026-12-22

### Changed
- CI lets one advisory through by its id, GHSA-rr9w-vmjp-9cg9: Pillow's ImageMath can crash on a crafted TIFF, no
  release fixes it yet, and no script here uses ImageMath. Any other record still stops CI, and so does this one
  once a fixed release is listed.

## [0.1.43] - 2026-12-22

### Changed
- The example pages show what 0.1.42 makes of the boy and the blob: their before-and-after GIFs are drawn again (the
  old blob had a white pixel the repair added to its head in frame 3), and the text says what is found today.
- The prompt guide's numbers are measured again on the same 12 sheets with 0.1.42: kept marks lost before the repair
  98 asked plainly and 17 through the guide (68 and 14 with the tool of 2026-12-05, which read fewer features).
- The roadmap lists whole faces as done, and a false alarm still open: a part called cut short where it is whole.

## [0.1.42] - 2026-12-22

### Added
- **Three new example characters** in `examples/generated`: a lantern keeper, a baby dragon and a mushroom merchant, each
  an 8-pose idle an image model drew through `sheet_prompt.py`, with its approved drawing and confirmed keep list.
- `tests/whole_faces.py`, run by CI: the faces of these three sheets, whole on the sheet, stay whole at game size.
- `fix_sheet.py` writes `<name>_before_after.gif`: the prepared strip and the fixed one, playing side by side at `--fps`.
- `prepare_sheet.py` prints a `look:` line when the cut is probably wrong: a `--grid` through a figure, a grid giving
  fewer frames than the gaps show poses, or two touching poses read as one. Such sheets were processed without a word.

### Changed
- Preparing a sheet is faster: the background search and the grouping of pixels no longer walk every pixel through
  Pillow's flood fill. This change alone left the strips of four generated sheets the same, pixel for pixel.

### Fixed
- **`prepare_sheet.py` broke faces the sheet had whole.** It took the size of a game pixel from the poses' heights, which
  shrink as a figure breathes, and laid an even grid over blocks a model draws unevenly: pupils and mouths 1-2 px wide
  went or changed shape, and the check could pass them. It now reads the size of the sheet's own pixels where the poses
  agree on one, and each grid line follows them. On seven generated sheets the face's pixels off the drawing went from
  1369 to 678. Painted sheets are read as before.
- **Still feet slid.** A swaying tail or hem moved the anchor and the feet with it (a dragon's by 2 px), and the check
  asked for the frames to be redrawn. A pose whose soles are the first pose's is now set down on them.
- `repair_sheet.py` called a strip with no transparent pixel clean. It is now a usage error that asks for `--key`.
- An `--eye` colour that is not on the approved drawing was ignored, and no face mark came kept. It is now an error
  naming the drawing's nearest colours.
- A `--name` or path the console's code page lacks (Japanese on a Turkish console) stopped a script with a traceback
  after its work was done.
- An output open in another program ended `prepare_sheet.py` and `fix_sheet.py` with a traceback and exit 1, the code
  for faults. It is now an error with exit 2.
- `fix_sheet.py` no longer prints the next command of its first step, and `prepare_sheet.py` quotes paths with spaces
  in it.

## [0.1.41] - 2026-12-16

### Added
- Pose tracks support planted contacts across the loop boundary and delayed parent rotation.
  The wolf's new firefly gesture demonstrates both controls.

### Fixed
- Folder repairs keep source frames separate from generated sheets. A failed preview render leaves previous files intact.
- Full-length pose strips can be checked alongside the matching part strip and still reference.
- A labelled head turning during a gesture can pass the face check when its geometry and paint stay consistent.

## [0.1.40] - 2026-12-15

### Added
- **Pose a cut drawing from keyframes.** `pixel-animate/pose.py` takes a drawing, the cut manifest from
  `body_parts.py` and a motion file. It carries children with their joints, turns each layer on the pixel grid,
  and writes matching art and part strips plus a transparent APNG. Loops share one canvas and origin.
  A compact atlas stores each distinct pose once, with one tile index per game frame.
- **Two working examples.** A hovering beacon follows a single track. The showcase wolf lifts its head to howl
  from seven tracks on overlapping layers, with an optional moonlit scene. Both compare the APNG with the strip.

### Fixed
- **APNG timing.** `pixel_anim_check.py` skips the optional still cover when sampling an animation. A pair of
  100 ms poses with a cover used to read as seven game frames at 30 fps. It now reads as six.

## [0.1.39] - 2026-12-10

### Changed
- **The new Limberpix Frames logo.** The README opens with the new logo, the Limberpix Frames pixel mark and name, in a
  light-background and a dark-background version (`docs/brand/limberpix-frames-logo-light.svg`,
  `docs/brand/limberpix-frames-logo-dark.svg`; GitHub shows the one that suits the reader's theme). The plugin icon
  (`.claude-plugin/icon.png`) is the new Frames app icon, and the brand policy covers the logo artwork again.

## [0.1.38] - 2026-12-09

### Changed
- **No logo for now.** The Limberpix Frames logo is withdrawn while a new one is made: the README opens with the name
  in text, `docs/brand/limberpix-frames-logo.png` is removed and the brand policy covers the names only.

## [0.1.37] - 2026-12-08

### Changed
- **Limberpix Frames, in the Limberpix organization.** The project moved from `therwn/limberpix` to
  [Limberpix/frames](https://github.com/Limberpix/frames) and takes the name Limberpix Frames, one product of the
  Limberpix family; the old address redirects. The README, the docs and the plugin's homepage, repository and
  marketplace command name the new address (`/plugin marketplace add Limberpix/frames`), and the logo reads
  Limberpix Frames (`docs/brand/limberpix-frames-logo.png`). The plugin keeps its name, `limberpix`, so installed
  copies update and the skills stay `limberpix:pixel-animate` and `limberpix:pixel-anim-check`.

## [0.1.36] - 2026-12-08

### Changed
- **How the body moves is an opt-in motion profile (`--motion`).** Every rule was reviewed against the purpose:
  those that neither find nor repair what a frame loses run only with `--motion` (`Spec(motion=True)` from Python;
  `MOTION_RULES` lists them): `still`, `shimmer`, `frozen`, `stiff`, `choppy`, `uneven`, `lurch`, `stepped`,
  `snap`, `tick`, `hop`, `shallow`, `reshape`, the move's lifted feet, the warnings `boil`, `skate`, `gait`,
  `seam`, the action checks, `volume`, `lag`, `split` and `hitch`, and the motion tracks printed after the faults.
  With it a pixel-style run is as before (faults) and a redrawn one too (warnings). Without it the check finds what
  a frame loses or breaks: a generated sheet's motion is the model's, judged by playing it, and no repair here
  changes it. pixel-animate's check step, the examples, the showcase and their CI runs pass `--motion`. The
  selftest names every break it makes in its profile, and every loss break without `--motion` too, no motion break.

## [0.1.35] - 2026-12-08

### Added
- **A vanished piece's and a `--mark` colour's regions.** A `vanish` finding's `regions` box the piece that
  switches off (where it was) or on, on the frame named, whole: the pieces of the change that hold what vanish
  read outside its reach (that part alone boxed half the selftest's hidden far wing). A `mark` finding boxes the
  mark colour on each frame named, or on a frame missing it the nearest frame's, moved with the figure.

## [0.1.34] - 2026-12-08

### Added
- **A lost mark's, a lost eye's and planted feet's regions on each frame.** A `lostmark` finding's `regions` box
  where the patch the mark sits in (a face, a coat) places it on each frame named: the patch's middle on that frame
  and the mark's offset from it, since a face bobs on its own and the figure's middle put a mouth 3 rows off. Each
  mark of the seven generated fighter idles erased in chosen frames: its centre inside its region on 54 of 54 (46
  placed by the figure's middle). A frame with no eye boxes each eye of the nearest frame showing it, moved with
  the figure; `planted` boxes the feet, the figure's lowest three rows. `lostmark` also gives the mark's `box` on
  the pose showing it. Boxed in yellow on the contact sheet, as the others.

## [0.1.33] - 2026-12-08

### Added

- **A lost kept feature's region on each frame.** A `keep` finding's `regions` box where the frame should draw it:
  its box on the drawing, moved with the figure as the nearest frames either side that keep it place it (the
  frame's own middle moves with the loss: an erased arm put it 4 rows off). On the seven generated fighter idles,
  each kept part erased in chosen frames had its centre inside its region on 79 of 79.

## [0.1.32] - 2026-12-08

### Added

- **Where a finding lies on its frames.** `findings()` and `--json` give `regions`, a box on each frame named,
  for `apart` (each piece apart), `added` and `doubled` (each piece added or copy drawn), `scale` and `ground`
  (the figure), `jump` (the pixels changed in the big step, or the pose knocked sideways), `palette` (the pixels
  off it), `outline` and `gaps` (the open edge). The contact sheet boxes them in yellow on the poses outlined in
  red. A speck made on a generated fighter idle, a block of a new colour, a frame lifted, shrunk or slid: each
  boxed where it was made. A lost mark or part keeps its place as before (`row` and `column`, or `box` on the
  drawing); the eye, `planted`, `mark`, `shimmer` and `vanish` have no region yet.

## [0.1.31] - 2026-12-08

### Changed

- **`prepare_sheet.py` reads a pose's own scale by its area too.** A pose is taken as drawn at another size when
  its figure's area's square root is 5 % off the poses' median and its width 4 %, the same way (it was 8 % in
  height and 4 % in width: a pose drawn bigger that crouches is no taller, and kept the sheet's scale). Its scale
  is its height's, unless that is over 2.5 % off the one its area gives: then its area's. A squash still keeps the
  sheet's scale (its area shrinks as it widens). On five generated fighter idles laid out as a sheet, the
  crouching pose drawn 12 % bigger came back 7 % too tall on two (63 rows for 56, 64 for 57); now within 2 rows.

### Added

- **`tests/own_scale.py`** (in CI): those five idles, one pose drawn 12 % bigger or smaller, crouching or not: named
  alone as drawn at its own size, and its figure back within 2 rows and 1 column.

## [0.1.30] - 2026-12-08

### Added

- **`scale`: a pose of the idle drawn at another size.** The square root of its figure's area and its width each
  5 % or more off their medians over the idle, the same way, name the pose (a crouch or a stretch keeps its width:
  the selftest's body risen 3 px over stretched legs grows its area 6 %). Not judged for a flier, nor in another
  loop (a wing beat, a stride or an action's reach changes the area on purpose). On ten generated idles as drawn
  every frame is within 2 % by its area and 3 % by its width; a frame shrunk to 0.85, named in 6 of 9 before by
  other rules, is named by its size. `tests/frame_losses.py` also shrinks frames to 0.85 and grows them 1.1 times
  on the seven fighter idles: named in exactly those frames.

### Changed

- **A per-frame outline gap vote was measured and dropped.** Voting each gap against the other poses gives 25-189
  such gaps on every frame of ten generated idles as drawn, where the model breaks its outline at random; three
  edge pixels taken off one frame are named on 3 of 56. The roadmap says so.

## [0.1.29] - 2026-12-08

### Fixed

- **The README's version badge follows the version again.** 0.1.28 was committed without it, so the badge
  still said 0.1.27 and the version check failed.

## [0.1.28] - 2026-12-08

### Added

- **`added`: a piece a frame adds in a colour of its own.** A model that puts an accessory, a badge or a belt on
  one pose the others lack is now named there: a piece of 3 px or more in a colour shown on under a third of the
  loop's frames and 40 or more off in a channel from every other colour (those a third of the frames draw, the
  approved drawing's, the eye's and the keep list's, so a kept mouth lost on most frames is not called added
  where it stays). Not judged in a declared action, in `--effects`, `--glow` or `--shadow` colours, or in a
  transient box. `repair_sheet.py` takes it off: to air where it stands out of the figure, else painted with the
  colour round it. Measured on three generated fighter idles: a 3x3 block of a new colour made in one frame or
  two was named in 0 of 9 frames before, 9 of 9 now; ten generated sheets as drawn (seven fighters, three painted
  wizards) give no `added` piece.
- **`tests/frame_losses.py`** (in CI): on the seven generated fighter idles, a block of a new colour on the chest
  and one standing out of the back, and the figure lifted two rows, each in chosen frames: named in exactly those
  frames, and the repair takes the block off there and nowhere else.

### Changed

- **`ground` names its frames.** A frame lifted off the ground was named by a line naming no frame, so the contact
  sheet and the JSON had no frame for it; now the frames off the row most frames stand on are named.

## [0.1.27] - 2026-12-07

### Changed

- **The line under the README's promo cut is gone.** The cut plays with no caption and no download link under it;
  `docs/video/limberpix_promo.mp4` stays in the repository.

## [0.1.26] - 2026-12-07

### Fixed

- **The README's link to the promo video downloads it.** 0.1.25 linked the cut and a "Watch" line to the file's
  page, written as if GitHub played it there: it shows no player for a video in a repository, and the raw file
  comes as a download. The line now says "Download" and gives the file itself; the cut is no longer a link.

## [0.1.25] - 2026-12-07

### Added

- **The promo video, with its sound.** `docs/video/limberpix_promo.mp4`: the whole video, 59 seconds, 1920x1080,
  H.264 and AAC, 9.3 MB. The line under the README's cut links to it.

## [0.1.24] - 2026-12-07

### Added

- **A cut of the promo video at the top of the README.** `docs/img/promo.gif`: 18 seconds of the one-minute promo
  video, looping, without its sound (480x270, 4.0 MB). A generated knight's sheet with the mouth gone in 3 of 8
  frames, the check finding the frames, the repair drawing the mouth back from a frame that kept it, a fox's
  drawing cut into parts and walking, the logo. It sits under the badges, above the two generated idles.

## [0.1.23] - 2026-12-07

### Fixed

- **fix_sheet.py takes the keep list `--features` wrote.** The quick start's second run
  (`--keep out/idle_features.json --out out --name idle`, as the README, the usage guide, the examples and the skill
  give it) stopped with `would write over an input: out/idle_features.json` and exit code 2: the guard for inputs
  named as outputs counted every file any run writes, and a run with `--keep` writes neither the list nor its
  picture. The guard now counts what the run at hand writes (prepare's files, with `--features` the list, its
  picture and the painted drawing's copy, otherwise the repair's and the check's), so the list is read and left as
  it is; a keep list named as the repair's log is still refused. Found on a generated knight's sheet, and the same
  on examples/generated's boy.

## [0.1.22] - 2026-12-07

### Changed

- **With no drawing and no eye, no mark is kept by default.** `--features` without `--ref` and `--eye` kept the
  marks the frames hold in 60 % of their poses. On the generated idles that kept hair highlights, trouser and tunic
  shading and robe stars the model redraws elsewhere each frame, beside a fighter's ear drawn smaller on some frames
  and a wizard's mouth dropped on some: each named on 1-3 frames of the clean strips (22 frames over the six fighter
  idles). Nothing measured told the face's marks from a texture's (their size, how many poses hold them, how much of
  their colour is round them), so the marks are now listed unkept, to tick, or kept by `--eye` as the face's. The
  parts stay kept where the frames hold them. With a drawing, or with the eye, nothing changes. Tried and dropped:
  voting the face's marks when the eye is given (the alarms fell from 27 frames to 10, and an ear erased in chosen
  frames was named in 21 of 33 instead of 33).

### Fixed

- tests/vote_losses.py counted a part's frames named outside the erased ones against what any feature named on the
  clean strip, so marks' alarms there hid some: it counts against what the parts name there now (37 such frames over
  the six strips before 0.1.21, 32 now), and pins that no mark is kept and none names a clean frame.

## [0.1.21] - 2026-12-07

### Fixed

- **With no drawing, a part the first frame lost is still read and named.** `--features` without `--ref` read the
  keep list off the first frame, so a hand, a leg or a tail the model dropped there was not listed, and its loss
  named in no frame. The parts are now read off every distinct pose too: a pose's part that lies under half within
  2 px of one already read joins the list, read off the pose most like the others that have it (the most overlap),
  with that pose's surroundings, and a part the frames hold in 60 % of their poses is kept; the first frame's own
  part held in fewer is listed unkept, another pose's dropped. On the six generated fighter idles, every part erased
  to air in chosen frames (frame 0 among them), the list read again off each broken strip: 155 of 159 erased frames
  named (92 of 148 before), 19 frames a part named that were not erased (20 before), and no clean strip of the ten
  in tests/sheets names a frame it did not before. With a drawing nothing changes.

### Added

- tests/vote_losses.py, run by CI: those counts pinned.

## [0.1.20] - 2026-12-07

### Fixed

- **A part recoloured on one frame is no longer named cut short there.** The cut-short test counts a part's pixels
  a pose draws exactly in place in a colour under 40 off the drawing's. A hair-coloured tail the model drew about 30
  a channel off the drawing's tones, recoloured 30 a channel more on one frame, showed 59 and 63 % there against
  85-96 % either side and was named (one frame of fighter_idle_03 with the drawing or the strips repainted in the
  knot's reds alone). A pose that draws the part whole in colours shifted as one is now judged with the shift taken
  out (the median shift over what it draws there, 40 a channel at most), when that shows 0.65 of it or more: 74 and
  93 %, named in no frame. A tolerance of 80 for every pose lost erased tails (13 of 15 and 12 of 14), its slide
  onto the hair's dark tones counting; an erased tail whose shift moves it onto the hair shows 52 % with it (37 %
  exactly), under 0.65, and is still named.

### Added

- tests/accessory_losses.py: the hair-coloured tail recoloured 30 a channel with the drawing or the strips repainted
  in the knot's reds alone (its outline's purple left), named in no frame.

## [0.1.19] - 2026-12-07

### Fixed

- **A band along a column or slanting is read.** A band was a row of one colour only, so a strap slanting over a
  tunic (a sash, a bandolier) was read as nothing, and a frame that lost it was named in none. A band is now an
  8-connected piece of one colour 6 px or more long along a row, a column or a slant, 2 px thick at most (no pixel
  with the 8 round it all its own, and 2 px for each px of its length at most), with the same tests as before round
  it. Away from the face it is listed unkept (clothing), to tick. On two idles an image model drew from the fighter
  with a leather strap from the front shoulder to the back hip, the strap ticked and painted over in the tunic's
  colour is named and repaired in 15 of 15 frames on each, no other frame named; recoloured 30 a channel, named in
  none. The headband reads as before; a tunic's shading line along a column is now listed too, unkept.

### Added

- tests/band_losses.py: the strap case, on `tests/sheets/fighter_sash_idle_01.png` and `_02.png`, and a strap down
  a column read as one band.

## [0.1.18] - 2026-12-07

### Fixed

- **An accessory drawn in the colours round it (a tail in the hair's colour) is named lost by its shape.** Such a
  part has no core (no cell 40 or more off every colour round it), so a frame that erases it and keeps its outline
  still shows over half of it within a pixel of slack. Two ways it went unnamed are closed:
  - Erased from two frames side by side, each was held against the other in the cut-short test, and neither was
    named. Two poses side by side are now named cut short when each shows exactly under 0.55 of what the whole poses
    either side of the pair show (PART_CUT_PAIR). On the three generated fighter idles with the knot repainted in
    the hair's tones, the tail erased to air is named in 15 of 15 frames on each (13 before) and repaired in all.
    Passing any short pose to the next named a generated boy's clean idle (a hand at 50, 36 and 48 % on three poses
    running); at PART_CUT (0.7) the repair redrew two poses of that hand it had not been asked to touch.
  - On three idles an image model drew with a hair-coloured tail (swinging in the wind), the tail erased to air was
    found turned round its joint onto the hair's round back. A part with no core found turned is now that mass, not
    the part, when under 0.15 of it lies on the pose's thin pieces (what an opening takes off the body) and over 0.25
    of the pixels round it are drawn in its colours (PART_INTO_THIN, PART_INTO_JOIN; the best turn decides, and the
    ring is taken round the turned cells closed a pixel, so a turn's holes are no ring): erased tails named in 15, 14
    and 14 of 15 frames (8, 5 and 11 before; the two left: one frame whose tail the opening did not take off to
    erase, one erased 9 px of it), no other frame named. Limbs found turned on walks stay found (legs 47-82 % thin,
    an arm against the body 5 % thin and 19 % joined).

### Added

- tests/accessory_losses.py: the knot repainted in the hair's tones on the drawing and the strips (a part with no
  core), erased to air: named and repaired in 15 of 15 frames on each idle; recoloured 30 a channel or drawn a pixel
  lower, named in none. And `tests/sheets/fighter_tail_idle_01.png`, an idle an image model drew from that drawing
  (its tail swinging in the wind), each frame's own tail erased to air: 14 of 14 named and repaired, none other (5
  without the turned-part rule).

## [0.1.17] - 2026-12-06

### Fixed

- **An eye whose white and pupil are painted over is named lost, though its brow stays.** On the three generated
  fighter idles the brow left alone, a dark dash, still stood for the eye, and `keep` named no frame. Where the
  approved drawing has a brow beside the eye's white (an eye-toned neighbour of the white in another dark, BROW_OFF
  = 30 or more off the pupil's; the fighter's is 36 off), a mark on the pose holding no white and lying on one row
  is now no eye: the white and the pupil painted over in three runs are named exactly there on all three idles and
  the plain sheet (none named before), and the repair draws them back, the other frames untouched; in two runs it
  passes as a blink, as lids shut to a dash do. Such a dash a row or two under another (a pupil drawn without its
  white under the brow) is the eye, and so is a pupil without its white over more rows (the plain sheet's, on one
  pose). An eye drawn shut to a dash on five poses of eight, the brow gone too, is now named there: no blink is
  that long. An eye with no brow on the drawing is judged as before (a generated blob's, shut to a dash on one
  pose, a blink; a pupil shaded in two darks under BROW_OFF apart has no brow).
- A pupil may lie diagonal to its white, away from the brow: a pupil two pixels high, its lower pixel diagonal to
  the white, is still the eye. An eye read by its white counts such a pixel toward no px.

### Added

- Selftest: an eye with a brow over it, its white and pupil painted over in three frames, is named there and drawn
  back.

## [0.1.16] - 2026-12-06

### Fixed

- **An eye whose pupil is painted over is named lost, though its brow and white stay.** On the three generated
  fighter idles the eye is one mark of brow, white and pupil: with the pupil painted over, the brow and the white
  were still an eye-toned mark, and `keep` named no frame. Now a mark that holds the eye's white (taken off the
  approved drawing) with no eye-toned pixel beside it, on any side but the brow's on the drawing, is no eye. The
  pupil painted over in three runs is named exactly there on all three idles and the plain sheet (none named
  before), and `repair_sheet.py` draws it back from the nearest frame, the others untouched: its guard took the
  brow and white for the eye drawn 0 px off and left some of those frames. A pupil drawn below the white, behind
  it, diagonal to it, with a highlight in it or with a white on both sides is still the eye (before, a highlight, a
  second white or a pupil behind the white, drawn on three frames, was named lost there on two of the idles). A
  pupil redrawn in a dark far off the eye colour is named.
- The eye read by its white (0.1.15) no longer asks its pupil to lie on the outline: a fighter idle's frame-0 eye,
  white on both sides of the pupil and the far one against the outline, was no mark, read lost, and with another
  lost run it was named too.

### Added

- Selftest: an eye with a brow over it, its pupil painted over in three frames, is named there and drawn back.

## [0.1.15] - 2026-12-06

### Fixed

- **An eye drawn in the outline's colour and joined to it is still the eye.** On the plain fighter sheet
  (`tests/sheets/fighter_plain_01.png`) the model drew the pupil in the outline's dark tone touching the cap's brim or
  the face's front on 6 poses of 8: no patch closed it in, no mark stood for it, and `keep` named the eye lost there
  though it plays plainly. Where no eye mark lies near a kept eye's place, the check now reads the eye by its white
  (the lightest colour in the eye's box on the approved drawing, when lighter than the face round it and well off
  the eye colour): a pixel of the white's tone with an eye-toned outline pixel on the side the drawing's pupil lies,
  one with no air beside it, stands for the eye with it. The plain sheet's eye is named on no pose. On that sheet
  the pupil painted over beside its white in frames 1, 4 and 6 is named there (every pose was named before, erased
  or not); an eye erased with its white, or grown three times to the outline, is named as before; on the three
  generated idles nothing changes. A drawn eye with no white reads as it did.

### Added

- Selftest: a dark eye with a white beside it, its pupil joined to the outline in 5 frames of 10, is not named; erased
  with its white in 3 frames it is named there.

## [0.1.14] - 2026-12-06

### Fixed

- **A kept mark shrunk to a third is named lost.** A mark of a third of a kept mark's px stood in for it (the bound
  was "a third or more"): a generated wizard's 12 px robe star, erased on a frame, left a 4 px dim piece of it
  (88 off its colour) beside its place, and `keep` named the frame clean, the one erased frame of 171 it missed on
  the six generated idles. A stand-in must now hold over a third of the mark's px (the eye, which a model draws as
  lid alone, is read as before). On seven clean generated sheets, each mark of frame 0 kept alone (79 marks), the
  only frames it names that it did not are a fighter's 3 px ear drawn as a single pixel (frames 2 and 3 of
  `fighter_idle_01`, 2 of `fighter_idle_03`), an ear a person sees go and come back as the loop plays; the repair
  draws it back. Those frames are no longer erased by `tests/known_losses_ci.py` (it erases what the clean sheet
  holds), so 163 frames are due, not 171: `keep` names 163 of 163 and the repair puts back 163 of 163.
- **The repair reads a shrunk mark as `keep` does.** A donor lends only a mark over that third, a drawing must read
  over it to stop the nudges, and a like mark of a third or less is not taken for the kept mark moved: a mouth drawn
  as a dot, with a list holding no surroundings, was named lost and then skipped as "drawn 0 px off its place".
- Selftests: a mouth drawn as a dot in two frames is named lost there and drawn back; one drawn at two thirds passes.
  ROADMAP's item on shrunk marks says so.

## [0.1.13] - 2026-12-06

### Fixed

- **A kept mark the check names lost is drawn back beside a like mark.** Before drawing a lost mark back, the repair
  skipped a frame with a like mark (half to twice its px, its colour) within 2.5 of the figure's wide reaches of the
  place (16 px on a 160 px wizard), as the mark may have moved there. For a keep list's mark that is the check's to
  say, and it says it with the surroundings the keep list holds (2.5 of its 2.6 px reach, and not a like mark the
  drawing has there itself); a mark it calls moved is moved back before this. On a robe of stars the repair took a
  neighbouring star 4-15 px off for the lost one, after the check had named it lost: 16 of the 20 erased marks it
  left. A kept mark the check names lost is now drawn. The guard stays where the check never calls a mark moved:
  by the vote, for the eye, for a hole, and for a mark the keep list holds no surroundings for (there a mouth moved
  2 px would be drawn a second time). `_drawing_draws`, which asked the drawing for the check, goes with it.
  Selftests draw a mouth back beside a mole of its colour 15 px off (skipped before), and leave a mouth moved 2 px
  alone with a list that holds no surroundings.
- **A donor whose mark does not read gives way to the next.** The repair drew a lost mark from the nearest frame
  that shows it, and when no shift within 2 px read as the mark there, drew it anyway and the check undid it: a
  generated wizard's robe stars (4 and 11 px), drawn from the frame beside them, merged with the robe's gold there in
  3 of the erased cases. Every frame that shows the mark near its place is now tried, nearest first; with none
  that reads, the nearest is drawn as before.
- On the six generated idles of `tests/known_losses_ci.py` the repair puts back 171 of 171 erased marks, 151 before
  (wizards 80 to 99 of 99, fighters 71 to 72 of 72); `keep` names 170 of 171 as before, no other frame, and no frame
  it was not asked to touch changes. On the six clean sheets, each mark of frame 0 kept alone, the repair now also
  draws 49 frames of 28 marks the check names lost there and it left before; looked at, each is texture (robe
  stars and specks, a sleeve's or trousers' fold, a hair speck, a crystal's shine), none on a face, and specks stay
  unticked by default. The pins are raised with it.

## [0.1.12] - 2026-12-06

### Fixed

- **A pose a repair leaves cut short drawn too.** A kept part drawn back on the poses round one that holds part of
  it leaves that one cut short (its neighbours now hold all of it, it a part), a fault the sheet did not have before
  the repair. The repair now runs a second pass for the parts it drew: a pose the check names only after the first
  pass is drawn as well, from a pose the check never named for the part, and undone if it still reads lost. On the
  plain fighter sheet the headband was left cut short on the eighth pose (64 % of it); it now holds on all 8.
  `tests/band_losses.py` pins that the band is named in no frame after the repair.
- **A drawing from the approved drawing that did not take is undone.** Such a repair was filed under a shorter key
  than the check's faults carry, so a part drawn from the drawing that the check still read as lost was never undone
  (and the second pass could not tell it had drawn the part). It is now filed as the faults are.
- **Undoing a repair keeps what a later one drew over it.** Undoing a drawing painted back what its pixels held
  before, over a repair drawn after it on the same frame that took. A pixel a kept repair drew later now stays as
  it drew it. A selftest undoes the first of two repairs drawn over each other.

### Changed

- ROADMAP: an eye drawn in the outline's colour and joined to it, named lost on 5 poses of the plain fighter sheet
  where it is plain to see, is an open item.

## [0.1.11] - 2026-12-06

### Fixed

- **A band lost on nearly every pose drawn back.** A lost part is copied from the nearest pose that holds half of it.
  For a band, a thin row, a pose drawing part of it is no donor: copied, it reads as lost again, and the repair
  undid it. On the generated fighter sheet asked for plainly, whose headband is lost on 7 of 8 poses and the eighth
  holds 64 % of it, nothing was drawn. A band's donor now holds 90 % of it (every pose of three clean idles holds
  all of it), and with none the band is drawn from the approved drawing: all 7 frames hold it again.
  `tests/band_losses.py` pins it, and a selftest draws a band lost on every pose but one that keeps half of it.

## [0.1.10] - 2026-12-06

### Fixed

- **A lost mark drawn back beside a like mark the drawing draws.** Before drawing a lost mark back, the repair skips
  a frame with a like mark within 2.5 reaches of the place, as the mark may have moved there (drawing it again would
  double it). But a like mark the drawing draws there too is the drawing's own (a stroke of the hair's shine beside
  a lost one, another mark), and the check, which tells them apart, had named the mark lost: the repair skipped it
  anyway, as "drawn 3 px off its place, not lost". It now asks what the check asks, whether the drawing reads a like
  mark of its own there (in its surroundings the keep list holds, laid as the check lays them), and then draws the
  lost mark back. The outline or the hair's edge a mark moved along is no mark, so it never stands in, and the eye,
  which the check never calls moved, keeps the old guard. On the six generated idles of `tests/known_losses_ci.py`
  the repair puts back 151 of 171 erased marks, 142 before (fighters 66 to 71 of 72, wizards 76 to
  80 of 99), the frame the list was read off now repaired like the others; the pins are raised with it.

## [0.1.9] - 2026-12-06

### Added

- **A band across the head.** The fighter's headband, a 9 px red row between the hair and the face, was read as
  nothing: neither patch closes it in, so it is no mark, and inside the figure it is no part. `features()` now
  reads a band (`_bands`): a row of one colour, 6 px long or more and 1-2 tall, with no air round it and 40 or more
  off every colour beside it but the outline's, that no mark or part holds. It is kept beside the face (with the
  eye; without it, listed unkept), and judged as a part counted only in colours nearer its own than any round it
  on the drawing: a red headband redrawn in the skin under it is 95 off, which the part's own reach (100) let
  pass. On three generated idles, the band redrawn in the hair's or the face's colour in 15 frames each is named
  in all 90 and no other, and drawn back in all 90; a near tone or a row higher passes. On the sheet the model drew
  when asked plainly (a cap, no band, on most poses), it is named on 7 of 8 poses, where nothing was named before;
  the repair skips them, as no pose holds it whole. Along a column, a painted wizard's frame gave shading lines
  its other frames redraw elsewhere, so a band runs along a row. New CI test `tests/band_losses.py` and sheet
  `tests/sheets/fighter_plain_01.png`. A fault names a band as `a kept band`.

## [0.1.8] - 2026-12-06

### Changed

- **A quieter redrawn report.** In `--style redrawn` an edge lined in colour gave one `warn: outline` line a frame:
  a generated idle lines its whole edge, so each of six generated idles got 8 of them, one a frame. They are now one
  line a loop naming its frames as runs (`idle[0-7] 59-71 coloured edge pixel(s) with no ink (8 of 8 frames)`),
  which the contact sheet reads as before; the pixel style still faults each frame. And `drift` is no longer read
  in that style: it compares exact colours with the approved drawing, which a redrawn pose repaints, and all six
  idles differed from the drawing they were asked for on 39-104 % at best, clean ones too. A keep list reads what
  the drawing defines there. On the six sheets, 54 warning lines are now 6, and every fault is as it was.

## [0.1.7] - 2026-12-06

### Added

- **A lost piece drawn back.** `repair_sheet.py` skipped a kept piece apart from the figure. It now draws it from
  the nearest frame that shows it, with that frame's pieces of its colour within two reaches (a sparkle drawn in
  bits), placed by its own track (its place against the figure's anchor on the nearest frames either side that show
  it, between them by loop distance) and then matched on the pixels round it within a pixel. Every drawn pixel lands
  on air and touches neither the figure nor another piece (shifts within 2 px tried, nearest first); a frame where
  none fits is skipped, saying so. Where the frame has a like piece that no kept piece took within three reaches,
  it drifted and reads as lost, and drawing it again would double it: that frame is skipped, saying so (a gem
  floating 9 px on its own, named lost on two frames, is left as it is). On a generated wizard's two sparkles,
  erased in 56 frames: all drawn back, 0.5 px from the erased one's centre on average (0.85 at most), no pixel on
  the figure, every other frame untouched; on a second wizard's sparkle in bits, 14 of 14 at 0.9 px (2.6 at most),
  the model's own jitter of it being 0.7-1.6 px a frame. `tests/piece_losses.py` pins the repair too.

## [0.1.6] - 2026-12-06

### Fixed

- **A piece apart from the figure, read apart.** A kept piece (a floating gem, a crystal's sparkle) counted as shown
  when a third of its px in its colour lay in a window round its place, the figure's own pixels among them: a
  generated wizard's two sparkles beside a crystal of their colour, erased, were named in 4 of 56 frames. A kept
  piece is now one of the pose's pieces apart from the figure, its centre within 1.5 reaches of its place moved with
  the figure (6 px at least), a third of its px at least (no upper bound: a model redraws a 5 px sparkle at 17 px),
  with a pixel of its colour; each piece stands for one feature, the nearest first. 56 of 56 named, no other; the
  clean frames of that sheet and of a second wizard whose sparkle breaks into bits name none, and that sparkle erased
  is named in 14 of 14 frames as before. A gem floating 2 px of its own either way on a 28 px figure, named lost in 4
  frames before, passes. Pieces stay unticked by default: on three sheets whose specks come and go, every piece ticked
  names 4-19 clean frames (blind before, 0-1), so SKILL.md says to tick only what lasts. New CI test
  `tests/piece_losses.py` pins it.

### Changed

- ROADMAP: the walk's lost limb and the gap vote, measured and left open, with why.

## [0.1.5] - 2026-12-06

### Added

- **A thin accessory's colour lost.** A kept part was named missing only when under half its pixels showed: a
  generated fighter's headband knot (11 red cells of its 27, the rest its outline and the hair's edge) whose red was
  erased, or redrawn in the hair's colour, still showed 56-70 % by its outline, and was named only where the
  cut-short test caught it (two frames side by side: never). A part now has a **core**: its cells 40 or more off
  every colour the drawing draws within 2 px round it (the knot's red; none on a part drawn in the colours round
  it). Under half the core shown is missing too, counted as the whole part is counted (colours under 100 apart, a
  pixel of slack). The knot on three generated idles, in 15 frames each: erased to air 39 of 45 named, now 45;
  redrawn in the hair's colour 20 of 45, now 45; all repaired, no other frame named, and the same with the drawing's
  knot shaded in two colours. Its red recoloured 30 a channel or drawn a pixel lower is named nowhere. On the clean
  frames of nine generated sheets, along the drawing's route and frame 0's, the faults are the same as before: a
  core counted only in colours under 40 apart, or nearer each cell's own than any colour round it, named clean
  frames of the painted wizards and the boy, and was dropped. New CI test `tests/accessory_losses.py` pins it.

## [0.1.4] - 2026-12-06

### Added

- **A limb cut short.** `keep` named a kept part missing only when under half its pixels showed (within a pixel,
  in near colours): a limb cut to a third still showed 55-77 %, its stump and the body beside it filling the pixel
  of slack. It now also reads each pose's exact share (no slack, colours under 40 apart, the part slid a pixel at
  most) and names a part **cut short** where that share is under 0.7 of both neighbouring poses' and under 0.65,
  outside a travel loop. On the boy, cut frames show 0.18-0.35 against 0.24-0.97 clean; on six generated sheets no
  clean pose falls under 0.8 of its neighbours. The matrix's limb cut to a third: 0 of 8 named, now 8 of 8, all
  repaired; an erased limb the boy's sheet still half showed is named too (erased 14 of 14 there, was 13).
- **A mark drawn twice: `doubled`.** No rule looked for a feature added. With a keep list, a kept mark's pose is
  now searched for the biggest piece in that mark's colours on the drawing's surroundings of it where the drawing
  draws none of them, the mark itself and the pixels beside it aside. A copy on a face is closed in by the skin
  (0.75-1 of the pixels round it one colour); a robe fold a model shades anew each frame is not (0.5 at most), and
  pieces that size showing on over a third of the poses are the mark's own texture. `doubled` names a piece 3/4 to
  twice the mark's px, closed in by one colour (0.7), twice what the poses either side show. A mark under two
  grains of the figure a side (its height / 40: 4 px on a 160 px wizard) is a speck and not judged: a painted
  wizard's robe draws a new 3-5 px star beside a kept one now and then. Nor is a mark the frames lose on more than
  one pose (a wizard's gold trim, read on 6 of 8, has gold pieces as big beside it on half of them). The matrix's copies:
  0 of 16 named, now 9 of 16 (the boy's eyes 5 of 6, the blob 4 of 10); clean frames of both sheets and of the
  six generated sheets give none. The repair paints the copy over with its patch's colour (9 of 9 in the matrix),
  undone if the check still reads it twice. Missed: a 1-px mark's copy, a copy touching another mark, and a
  copy of a speck (a 2 px mouth on a 160 px figure).

### Changed

- `tests/loss_matrix.py` counts the repair for an added mark too, and its pins rise with the two rules: the
  boy's limb cut short (8, 8 repaired), copies (5 of 6 and 4 of 10, all repaired), erased (14 of 14), and the
  unjudged half-erased limbs now named cut short in 6 of 14 frames. `tests/ci_cases.py`: the boy's erased frames
  found and repaired 14 of 14 (was 13).

## [0.1.3] - 2026-12-06

### Added

- **A detection matrix.** `tests/loss_matrix.py` changes each kept feature of the two generated sheets in fifteen
  ways, each with its truth: lost (erased, recoloured far, erased at the loop's seam, three frames running, a limb
  cut short to a third, moved a quarter of the figure's height), added (a mark copied beside itself), only redrawn
  (recoloured near, a pixel lower, twice as wide), or unjudged (halved, shrunk to a third or to a pixel, turned a
  quarter, grown three times). It prints the share named of each with a 95 % interval, the frames named that were
  not changed and, for a loss, the frames repaired, and pins today's counts. CI runs it beside `ci_cases.py`.
  It measured two gaps the earlier cases had no kind for: a limb cut short to a third is named in 0 of 8 frames,
  and a mark copied beside itself (a third eye, a doubled mouth) in 0 of 16. Both are in the roadmap.

### Changed

- `tests/ci_cases.py`: the sheet's preparation along `fix_sheet.py`'s route is `prepared()`, which the matrix shares.

## [0.1.2] - 2026-12-06

### Changed

- **CI pins counts, not shares.** `tests/ci_cases.py` pinned 85 % of the erased frames found and repaired (65 % for
  the blob's recoloured marks), so the boy could lose one more frame and the blob three repairs unseen. It now pins
  today's counts per sheet and kind of loss (the frames changed, of them found, repaired): one frame fewer fails, and
  more is printed so the pin is raised with the change.

### Added

- **Six more generated idles in CI.** `tests/sheets` holds the prepared strips of three wizard and three fighter
  idles an image model drew, which the documented `keep` and repair numbers were measured on but which were not in
  the repo. `tests/known_losses_ci.py` runs `tests/known_losses.py` on each and pins its counts: `keep` names 170 of
  171 erased frames and no other, the repair brings back 142 of 171 (141 before 0.1.1); a frame the repair was not
  asked to touch must stay as it was. CI runs each strip as a job of its own (a wizard strip takes about six minutes). `known_losses.py` gains
  `measure()`, which returns the counts it prints.

## [0.1.1] - 2026-12-06

### Added

- **pixel-anim-check** `sheet_prompt.py` and `PROMPTS.md`: the request to an image model for a sheet of an approved
  drawing, written before the sheet is drawn. Out come the whole sheet with the drawing enlarged by a whole number in
  cell 1 (the other cells empty on a key colour), the drawing at the same size, and a prompt with the user's own words
  for who it is, the motion and the marks to keep, eyes and mouth of whole pixels, and a key whose hue the figure has
  least. On 12 generated idles of three characters (two asked plainly, two through the page) the kept marks lost or
  moved before the repair went from 68 to 14 and the frames left for a redraw prompt from 21 to 8. Asked plainly the
  design was redrawn on every pose, and through the page it held. A painted wizard's 2 px mouth was lost as often
  either way. The key was first the one farthest from the figure's colours: that took magenta for the purple wizard,
  which came back with a fringe the check read as `gaps`. On green, two more sheets came back clean. SKILL.md has a
  step 0 for it, with a selftest, a CI step and a docs/usage.md section. The roadmap item is checked, and a new one is
  open: a design redrawn on every pose loses nothing between frames, so it checks with 0 faults.

- **Codex.** Both skills now carry `agents/openai.yaml` (name, one-line description, starting prompt) and say how
  Codex reads the scripts' folder; they pass Codex's skill validator as they are. The README and docs/usage.md give
  the install line for Codex's skill installer and the folder for a plain copy.
- **A gallery.** `examples/showcase/make_gallery.py` builds `docs/img/gallery/`: each showcase loop and each
  selftest creature as its own GIF, pixel-animate's four steps on the wolf (the drawing, the cut, a pose as parts,
  the frame), and four faults made by breaking the wolf's frames, each with the line the check printed.
  `examples/README.md` shows every example with its pictures and commands, and the README opens with them.

- **pixel-anim-check** `--eye-at X,Y`: the eye's place on each loop's first frame, for a sprite whose eye colour is
  used elsewhere too. The eye was taken as the biggest piece of its colour; on a hand-drawn wizard sheet two eyes a
  pixel apart are two 1-px pieces and a 2-px bead on the staff won, so the eye track, `frozen` and `reshape` followed
  the bead. The note naming the piece now says how to name another. With a selftest case.
- **Docs, from a test against a hand-drawn sheet** (a cloaked wizard; cut-out loops made from its first frame and
  judged by one viewer against the sheet's own): both skills now say that a fault count is not a verdict on the
  motion; pixel-animate says to check first whether the drawing holds what the loop needs (cloth that changes shape
  and a body that turns need new drawings) and how to mark a hand gripping a prop; pixel-anim-check says what
  `--effects` does to a colour the figure wears, that a one-shot is read as a cycle, that `choppy` and `stepped` turn
  on the assumed frame rate, that a partly lined drawing fails `outline` on every frame, and that a hand-drawn idle
  its viewer accepted gets `stepped`. docs/usage.md lists these under Limitations and Troubleshooting, and the README
  says a copied skill does not update itself.
- **README** laid out as the repo's front page: a header with the icon and badges, the two skills side by side at a
  glance, the faults in one folded table, and a section on what the method suits and what it does not. The "not yet
  published" note is gone: the plugin install lines need the repo public.

- **pixel-anim-check** `--style redrawn`, for animations whose every pose is a new drawing of the whole figure (frame
  by frame, or generated). `stepped` replaces `choppy`, `uneven` and `lurch`: the whole body must move at least 6
  times a second, a new pose changing 40 % of the figure's tiles. `shimmer` is off and `reshape` and `outline` only
  warn. The margin is a first guess from three idles of one character judged by playing them (a generated idle
  accepted, two cut-out idles rejected as slow and stepped); the default style is unchanged. Two faults for
  generated frames run in this style: `lostmark`, marks closed in by a patch of one colour (a mouth on a face) gone in
  3 or more separate runs of poses, which named exactly the four poses the reviewer saw without a mouth; and `gaps`,
  an outline broken in short stretches. Neither fires on the 21 other loops in the repo and the trials when their
  outline colours are given. With selftest cases. A first `flicker` warning (a mark both neighbouring poses draw,
  missing in this one) was dropped: it marked none of the places the reviewer saw.
- **pixel-anim-check** `--spots PATH` (with `--ref`): small marks of the approved drawing placed by eye in groups (a
  hat's specks, a mouth), looked for at their place in every pose of every loop but an action; the `spots` fault
  names the poses showing fewer of a group's marks than the drawing. A mark that turned another colour or into a
  pinhole still counts. On the reviewed generated idle it named exactly the poses the reviewer saw lose a hat speck
  and the mouth (32 judgements of 32), where `lostmark` could not see the specks. With selftest cases.

- **pixel-animate** `shrink.py`: brings a frame posed at the reference's resolution down to game size, the step the
  skill named but did not specify. A game pixel is drawn on coverage, the contour is read apart so a thin line stays
  whole and one pixel wide, and the fill is voted after every reference pixel is snapped to the palette; a cell is
  never averaged. `--colours N` makes the rest frame's palette, which every other frame then takes. With
  `shrink_selftest.py` and a CI step. Documented in `docs/usage.md` and the README.
- **pixel-animate** section 2 now opens with the choice of way: a drawing already at game size is posed at that
  size (whole-pixel places, limbs bent row by row between joints, the body moved whole or stretched in column steps,
  turns by three shears, the outline drawn last), as `examples/showcase/` does; a large painted reference is posed
  at its own resolution and shrunk.
- **pixel-anim-check** `seam` warning: the pose at a loop's seam held longer than every other, all alike (the first
  pose repeated at the end). A read-out gives the move's closing step against its median moving step.
- **pixel-anim-check** `--key #rrggbb`: the background colour of a strip with no transparency, read as air in the
  loops, `--parts`, `--ref` and `--palette`. Without it, a loop with no transparent pixel in any frame is a usage
  error (exit 2).
- **pixel-anim-check** `eye` also faults the eye jumping out of its head's box in one frame in the idle or the move
  (a warning elsewhere): a mirrored or misplaced cell, or the eye lost while its colour shows elsewhere. A `note:`
  names the piece read as the eye when the first frame shows the colour in several.
- **pixel-anim-check** `ground` warns when a legged walker's lowest drawn row moves in the move (a whole-figure
  lift; a run leaves the ground on purpose, so it is not a fault).

- **pixel-anim-check** `--min-rate R` (`Spec.min_rate`): `choppy`'s floor for the idle and the move, in updates a
  second, for a style held longer than the fitted floors allow (8-16 px sprites are often held 200-800 ms a pose).
  A value that is no number over 0 is a usage error.
- **Versions.** Every update to main raises the version and gets a CHANGELOG section of its own.
  `tools/version.py bump patch|minor|major` turns `[Unreleased]` into the new version's dated section and writes the
  number into `.claude-plugin/plugin.json` and the README's badge; `check` says whether all three agree. CI fails a
  push or pull request whose files changed while the version did not go up.
  `tests/version_selftest.py` covers both.

### Changed

- README: the two skills are shown one under the other, each picture at the page's full width. Side by side in a
  table GitHub drew `faults.png` at 391 of its 1352 px, and its words at 4 px. `make_gallery.py` draws the faults'
  words a size larger (`T=3`), so they read at the about 800 px a README shows it.
- docs/usage.md: the showcase table had frame counts and a frame height the strips no longer have (beast 60/32/40 at
  93x52, bird 72/32/54, lizard 60/32/34); the "not yet published" note is gone.

- **Showcase** re-timed for smooth motion. The idles were a ripple of 1-px steps, one part a pose after another (the
  trunk, then the neck, then the muzzle, then the ears), so they read as clicks. Each idle is now one breath of 8
  poses held 3 frames over the rise and the top and 2 on the drop, the trunk, neck and head moving as one piece and
  the follow-through going to a free tip (the tail). The wolf walks on ones, its planted paws moving a pixel a frame
  with the road. The bird's feet tuck behind the belly a stage a pose instead of vanishing, and its far wing leads the
  upstroke, so the two wings are never hidden at once. The lizard's far legs are its near legs a value step darker,
  standing just behind them, instead of two legs drawn between them. In the attacks the wolf's neck no longer bends
  row by row when the head is carried off (its ruff slid over the shoulder as a light stripe): it moves whole with the
  head over its own fur at rest, the near foreleg's bare pixels kept over it, and the wound-up head sinks with the
  body; the lizard's held key no longer settles its back alone under a still neck.
- **pixel-animate** method: a new MOTION.md 3.0: the body's mass moves on every pose and no small part steps alone;
  further from the body, more pixels a pose; parts joined by a seam move as one piece at 1-px steps, the lag going to
  a free tip; ease by timing (slow over the top, quick on the drop) and by step size; a planted foot moves with the
  ground every frame; hold lengths and frame counts as measured. SKILL.md's default rules say the same; 3.3 and 3.10
  no longer ask for a part to move while the body holds; 3.5 keeps the two wings from thinning at once and tucks feet
  in stages.
- **pixel-anim-check** rules that forced the clicking: `frozen` reads the frames as drawn (a head carried whole on the
  body's rise moves); `hop` counts a whole-body shift only when air opens above the contact (legs stretching under a
  risen trunk are a breath); `uneven` and `lurch` no longer judge an idle that breathes (its body moving whole, its
  other pose changes small; a breath is eased on purpose); `lag`'s "no follow-through" warning asks for it only where
  the body steps 1.5 px or more; `choppy` lets an idle whose every pose moves the whole body (the top of 80 %+ of its
  columns shifting) update 2.5 times a second and hold one pose twice the others (200, 200, 400 ms). Judged on this
  repo's showcase by one person; not rerun on the private calibration set.
- **pixel-anim-check** `jump`: the step ratio is now read against the loop's usual step, the mean of its moving
  steps with the two biggest left out, since a pose out of order makes two big steps. Before, a loop of 6 moving
  steps or fewer could never fire, and one of 8 only at 12 times its other steps. A declared jump's launch and
  landing are left out first, like a strike's own step. With under 4 usual steps a change must also reach a quarter
  of the figure. `JUMP` goes from 3.2 to 3.6, fitted on this repo's 13 clean loops and its broken example only; the
  message reads `against a usual N`.
- **pixel-anim-check** `shimmer` counts a pixel only when it flips at least 3 times a loop, and the eye `tick`'s
  dwell (3 and 4 frames at 30 fps) scales with `--fps`. A clean loop thinned to every 2nd frame at 15 fps, or every
  3rd at 10, no longer fails `shimmer`.
- **pixel-anim-check** `--idle NAME` or `--move NAME` naming no given loop is a usage error (exit 2). With no loop of
  the default name and no option given, a `note:` line says which checks do not run.
- **pixel-animate** `body_parts.py` checks the landmarks file before cutting: a part that is not an object, a bone
  missing, empty or of nulls, a point that is not two numbers, a kind that is not text, a parent naming no other
  part, or an eye that is not two numbers or null is a usage error (exit 2) naming the part, not a traceback.
- The three scripts name the fix when numpy or Pillow cannot be imported (`python -I` does not see a
  `pip install --user`); the SKILL.md files, the README and `docs/usage.md` explain it.
- **pixel-anim-check** `shimmer` reads each pixel's runs of one tone: a tone shown 0.1 s at most and gone back
  counts, so a texture crawling on drawings held on twos or threes is caught (it was not). The stroke-turn exception
  is read on the distinct poses.
- **pixel-anim-check** `choppy` leaves a rest (a hold of a third of the loop) out and judges the rest of the loop;
  before, any rest excused the whole loop.
- **pixel-anim-check** one eye finder for every check (`frozen`, `reshape` and the action checks took the mean of
  every pixel of the eye colour): the colour used elsewhere no longer moves the head's box.
- Thresholds added or changed in this release were measured on this repo's loops only, not on the private
  calibration set: rerun them there before release.
- Docs: `MOTION.md` gives the road's speed as the planted foot's travel over its planted frames (the stride over
  the loop's frames); the hold rule is about the tempo (a usual hold of 4+), with one longer hold only where the
  motion stops; the bird and bat wing-drawing rule is set apart from insects; the closing-step rule is for
  continuous loops, with the measured range. pixel-anim-check's SKILL.md and `docs/usage.md` say what the check
  does not see (a texture redrawn at random on twos, one 4-frame hold among twos, a walk pose out of order, a bob
  drawn upside down).
- Docs: corrected numbers in `MOTION.md` (a chain's 1-3 frames are 10-30° of a 36-frame loop; 0.17 at A = 0.58;
  the strike against the median anticipation step) and in the docstrings of `tick`, `frozen`, `split`,
  `ink_lines` and `spine`; `tick`'s SKILL.md row says which lift peaks its body check lets through.
- **pixel-anim-check** `choppy` lets a move whose every pose change is big (8 %+ of the figure, a new drawing of the
  stride) update 5.2 times a second: hand-drawn walks hold a pose 100-280 ms (8 poses of 140 ms; 6 poses of 200, 180
  and 180 ms), and four clean walks of the selftest at 120-200 ms a pose failed before. The private set rejected four
  walk drawings held 6 frames (5 a second), so the margin is narrow (5.0 to 5.4). A move stepping one part over a
  still body keeps 10.
- **pixel-anim-check** a declared action may hold two keys (the wind-up and the follow-through), each up to 13 frames
  at 30 fps, the second at least twice the other holds' median; `jump` forgives a whole-figure 1-px step sideways in a
  declared action (the overshoot: the rest pose a pixel back for a frame). Hand-drawn sword, spear and hammer attacks
  (100-300 ms holds, 20 fps) faulted `jump`, `uneven` and `choppy`; they are now clean of faults. Their `counter`,
  `strike`, `recover`, `stage` and `piston` warnings stay: the strike checks ask for the multi-pose pattern, and
  pixel-anim-check's SKILL.md says why they show.
- **pixel-anim-check** `uneven` and `lurch` judge an idle again unless it breathes: an idle whose body stands while
  its head and tail step at 1 and 3 frames in turn is `uneven` (it passed after the idle was let off). The five
  checks relaxed for the showcase each state in their docstring what they no longer catch, and the selftest's
  `relaxed_bounds` holds both sides: a head pasted in place while the body moves (`frozen`), an idle moving its
  whole body 2 times a second (`choppy`), a body lifted off its feet's row (`hop`), a walk bobbing 2 px with every
  part on one frame (`lag`, a warning) are still caught.
- **pixel-animate** MOTION.md's numbers measured again: five first read off by eye were measured part by part by
  colour. A bouncing cherry (0, -1, -3, -5, -6 px at 80 ms), a bat (each wing pose 160 ms while it moves 2 px every 40
  ms) and a dummy (head and torso two poses at each level, the legs changing every pose) held; a dog moves its tail
  with the hips on the same poses (it trails only sideways, a pose later), a bird's wing tip travels 23 px, and a
  plume drops with the body and rises one or two poses after it. A tail root lagging a pose and damped, and a tip
  coming down late, are this repo's preference. A run's loops are 8 poses of 90 ms, not 60 ms. The rule "the body
  moves on every pose, never a small part alone" and the seam rule are this repo's choice, from its showcase (one
  person's judgment); hand-drawn idles do otherwise in places (hair, leaves, a still idle). The steps that staged a
  move part after part (3.8's idle layers, SKILL.md's heads and ears, the `hitch` advice) are rewritten to carry the
  part with the body.
- **pixel-animate** MOTION.md gains a held-key attack pattern beside the multi-pose one (one held anticipation frame,
  a 1-3 frame smear, the follow-through held, one recovery frame, the overshoot) with sword, spear and hammer timings
  and when to use which; no anticipation on a jump the player controls; quadruped footfall beside the existing order;
  a walk's four poses; the wave rule; idle options ("an idle never stops dead" is this repo's choice); effect timings;
  noise, linked from `shimmer`. These thresholds were not rerun on the private 39-creature set; rerun it before a
  release.
- **pixel-anim-check** `jump`'s sideways test (`_best_dx`) shifts frames with air let in at the edge (`_sh`), no
  longer wrapping round: a band touching both edges with its scales scrolling 2 px a pose gave 8 false `jump` faults
  and now gives none, while the same band with a pose pushed 4 px sideways is still caught (the selftest's
  `edge_band`). Nothing else in the selftest, the examples or the showcase changes.
- **Examples** `examples/fighter/`: a fighter drawn at game size from a skeleton and its idle built as one bounce of 8
  poses, held 3 frames over the rise and the top and 2 on the drop; it checks clean (0 faults, 0 warnings), and CI
  checks that.
- Docs: what the check does not catch, and is looked for by eye, is written once with its measured numbers, in
  `docs/usage.md`'s Limitations and pixel-anim-check SKILL.md section 2b: a walk pose out of order, a texture redrawn
  at random on twos or threes, one 4-frame hold among twos, a bob drawn upside down (tried again with part strips:
  the clean walks read +0.53, -0.03 and -0.24 against -0.71 upside down, so no check was added) and `shrink.py`'s
  small moves.

### Changed (pixel-anim-check)

- **`--style redrawn` warns on motion, and faults on lost character.** `stepped`, `frozen`, `stiff`, `snap`, `tick`,
  `hop`, `shallow` and `still` are warnings in this style; the faults are the frames that lose the character
  (`lostmark`, `spots`, `gaps`, `eye`, `apart`, `palette`, `mark`, `vanish`, a pose knocked sideways or off the
  ground). The motion a model gave is judged by playing the loop, and no repair here changes it.
  docs/ROADMAP.md says where this goes: finding and repairing what generated sheets lose.

- **`lostmark` lets the poses vote, and finds a mark lost in one frame.** Each mark a patch closes in (a mouth, an
  eye, a stud) is followed by its place on the patch; one most poses keep and some drop is named in exactly those.
  It used to ask the whole patch to empty in 3 separate runs, so a mouth missing in frames 2 and 9 of a 10-frame
  idle went unseen, and so did any mouth on a face that also holds the eyes. A grain speck or a shading tone (under
  40 in every channel from its patch) is not a mark. An eye-coloured mark lost once or twice is still a blink.

### Added (pixel-anim-check)

- **Dark trousers on a dark ground stay.** `prepare_sheet.py` turned to air every pocket the figure closes in that is
  mostly the ground's colour; on a generated sheet's dark ground the boy's dark trousers (2-20 off it) are such
  pockets, and five crouching poses came out with holes in their legs. No colour, texture or outline told them from a
  gap. Now, on a ground that is not a green key, such a pocket is laid on the approved drawing as the frame is (its
  scale and offsets) and kept as the figure when 60 % of it falls on the drawing's figure (`POCKET_DRAWN`); the gap
  between the legs falls on the drawing's air and goes. The boy's strip gains 3-30 px of trousers a frame; the blob,
  the six generated idles and the generated walk come out pixel for pixel as before; the CI cases' numbers hold.
  Selftest: on a dark ground, a closed-in patch in its tone stays and a hole stays air (98.9 % before). With a keep
  list keeping the eye, the eye's jump check (`eye`, followed by its exact colour) is left to `keep` too: the boy's
  eye colour is its outline's, in dozens of pieces a frame, and the track wandered onto the filled trousers. The boy's
  before-and-after GIF is made again.

- **The eye, when a model redraws it in another dark.** The `eye` rule asks for the eye's exact colour on every
  frame; a generated frame draws it in another dark (two frames of a generated walk), and the fighter's drawn pupil
  (`#3a1a14`) is on no frame of its generated sheets, so each frame was a fault. A keep list keeping the eye now judges
  it alone (`keep`: at its place, by its near tones, a blink allowed), and an eye colour on no frame of a loop is
  one fault that says the colour given is not the one drawn. Selftests: an eye kept and drawn in another dark on
  two frames gives no eye fault; a numeric eye on no frame gives one.

- **Walk sheets: `--move`.** `fix_sheet.py` and `repair_sheet.py` took every sheet as an idle, so a walk's feet
  stepping were `planted` faults (15-20 px on a generated walk of the fighter). With `--move` the sheet is checked as
  the travel loop. In it, a kept limb not found as the drawing has it is named "not found as the drawing has it
  (lost, or posed otherwise)", not missing, and the repair does not draw it in: on that walk, against a drawing in
  a fighting stance, frame 2's bent arm and leg were read as lost and the repair pasted a second arm and leg over
  them. The frame gets a redraw prompt instead. Selftest: a walk losing its arm in two frames, checked as the move
  loop, is named so and left as it is, with a prompt for each frame.

- **Kept limbs swinging round their joints.** A kept part is followed by its surroundings alone, so a limb that swings
  past them (a walk's legs and arms) was named missing on frames that show it. Not shown there, it is now turned round
  where it meets the figure (`_part_joint`), up to 35 degrees either way and a pixel, and taken when 80 % of it shows
  in near colours (`PART_SWUNG`), its outside edge on the drawing is air there too (`PART_RIM`), and it does not stand
  on the pixels another kept part stands for (`PART_OTHER`: a walk's other leg). Selftest: a 64 px walk whose feet
  swing 8 px and arm 8 px is clean, and each limb erased in frames 2 and 7 is named there alone, the two legs one
  colour; all four cases fail without it. Slid freely up to 15 % of the height instead, the generated boy's erased
  hands and legs were found 7-13 px off on the body's edge; held on the joint, the boy's erased limbs are named as
  before (13 of 14). The eight generated sheets give the same numbers.

- **A kept mark on a part moving on its own.** A kept mark's surroundings were looked for 3 % of the figure's
  height round the whole figure's move, so a mouth on a head swaying 8 px, or a stud on a hand swinging 9 px, on a
  66 px figure was named off or missing on frames that show it. When the near search fits poorly (costing over
  40), places up to 15 % of the height off are tried and the best taken if it costs under 0.6 of the near best's
  (`KEEP_WIDE`). Selftest cases: both kept on the swaying loop, each erased in frames 2 and 6 named there alone; all
  three fail without it. On the eight generated sheets nothing changes but one frame of a
  fighter sheet the repair no longer touches. Kept parts (limbs) are still followed by their surroundings alone.

- **A kept mark drawn off its place is moved back.** `keep` now holds, for each frame it names a mark drawn off its
  place, the mark's pixels there and the shift that puts it back (`moves`), and `repair_sheet.py` moves it: its
  old place painted with its patch's colour, its own pixels (so a mouth drawn in another brown stays that brown)
  drawn where the check looks for it, over the figure only. A move the check still reads as off or lost is undone
  and the frame gets its prompt. A mouth pushed 3 px onto the chin comes back within a pixel of its place. Without
  a keep list a mark drawn a few px off is still left alone. On the six generated sheets the repair is back to 141 of
  171 (140), and along the `--ref` route one wizard sheet's 80 of 84 is 82.

- **Kept marks redrawn, not only erased, in CI.** `tests/ci_cases.py` also recolours each kept mark far off its
  colour (the plain colour farthest from its own and its patch's), which must be found and repaired like an erased
  one, and recolours it a near tone, draws it a pixel lower or twice as wide, which must pass (marks of 3 px or more:
  a 1-2 px speck a pixel lower joins what is beside it). Today: the boy's eyes recoloured far 6 of 6 named and
  repaired, the blob's 10 of 10 named and 7 of 10 repaired (its 1 px highlight and 2 px speck are drawn back a
  pixel off); none of 36 redrawn frames named. Its pins fail when the kept colour's reach is set to 25 or 260
  (100 today).

- **A mark moved onto its patch's edge.** A frame may draw a kept mark a few px off, onto its patch's edge (a mouth
  pushed onto the chin's outline): no patch closes it in there, so `keep` named it missing and the repair drew a
  second mouth. A kept mark's own colour and near tones are now read on a patch's edge too, after every patch has
  read what it closes in (`_edge_marks`). A kept mark not at its place, with a like mark up to 2.5 times as far
  off that the drawing does not draw there itself (`_drawn_there`: not a hair or shading piece always there), is
  named `drawn off its place (N px)`, not missing; the repair leaves it, and its redraw prompt asks to put it back.
  By the vote (no keep list) the repair reads the edge too, with the donor frame as the check. Measured on the six
  generated sheets: `keep` 170 of 171 with no extra frame, as before; the repair 140 of 171 (141), the one less a 2 px
  robe speck the model draws 5-11 px off on every frame; the `--ref` route as before. On the generated blob, the
  deepest squash's highlight, drawn bigger on the head's edge, is read there: two false `keep` faults gone. With
  selftest cases: a mouth moved onto the chin's outline is named moved, is not drawn twice by keep or the vote,
  and its prompt asks to put it back.

- **Sheets an image model drew, in CI.** `tests/ci_cases.py` runs the two generated sheets in `examples/generated` along
  the route `fix_sheet.py` runs and erases each kept feature in chosen frames (an eye in three separate frames, the
  rest in frames 2 and 9). It pins the faults a clean run names, that no frame outside the erased ones is named,
  that 85 % of the erased frames are named and 85 % of those repaired, and that the repair leaves the other frames
  as they were. Today: the boy 13 of 14 named, 13 of 13 repaired; the blob 10 of 10 named, 9 of 10 repaired. The
  selftest workflow runs it.

- **Repair from the drawing, and a prompt for what cannot be repaired.** A kept feature no frame shows is drawn
  from the approved drawing (the keep list holds its pixels): a mark with the skin a pixel round it, a part as its
  cells, where the check looks for it; the check after undoes it if it still reads it lost. Each frame still
  missing something gets a prompt to redraw that frame alone with an image model (`redraw frame k: ...` and
  `"redraw"` in the repair log), naming what it lost. On a generated wizard sheet whose every frame draws the mouth
  faint, the drawing lent it to 4 of 8 frames and the other 4 got a prompt. With selftest cases: a mouth no frame
  has drawn on all from the drawing, and without the drawing's pixels a prompt for each frame.

- **Limbs kept: a hand, a leg, a tail, a staff.** The keep list proposes, beside the marks, each part thinner than the
  body (`kind: "part"`): what an opening of 6 % of the figure's height takes off it, in pieces of 20 px or more (on
  the generated boy both hands and both legs; on a generated wizard the hat's tip, the staff, the feet, the cape's
  edge). Every part comes kept: a limb lost is what a player sees first. The check follows a part by its surroundings
  alone (its own pixels left out, so a pose that lost it is not matched by its loss) and names a pose where under half
  its pixels show in their colours, a pixel's slack allowed; the repair copies it from the nearest frame that shows
  it. On the real frames of eight generated sheets no part is named; erased in chosen frames
  (`tests/known_losses.py --ref --eye`), 321 of 387 are named and no other frame, and the repair draws back nearly all
  it names. A part the check could not see go (its neighbours stand in for it) is listed unkept. Not done: a 2 px
  strip (a headband's tail) erased a pixel off its redrawn place leaves a remnant that still reads as it. With
  selftest cases: two legs and an arm found and kept, a part erased in frames 2 and 9 named there and drawn back.

- **A face's close marks kept apart.** A kept mark followed by its surroundings is looked for within 1.6 % of the
  figure's height of where they put it (`KEEP_FINE`; 2.6 px on a 160 px wizard), not the whole figure's 4 %
  (6.4 px), and the keep list joins only marks closer than that. On the painted wizard the eye, 5 px from the mouth,
  is its own feature again, and the mouth's erasures are named 3 of 3 (1 of 4 joined to the eye); its nose and
  mouth, 2.5 px apart and drawn as one mark on most frames, stay one. `repair_sheet.py` looks for a lost mark, and
  reads it back, where the check does. Six generated sheets: `keep` 170 of 171 erased frames and no other (164 of 176
  before), the repair 141 of 171 (151 of 176); the fighter's eye along the `--ref --eye` route, every case due;
  the labelled eval unchanged. With a selftest case: on a 160 px figure the eyes and mouth stay apart and the
  mouth gone in frames 2 and 9 is named there.

- **An example from an image model.** `examples/generated/`: two 12-frame idle sheets an image model drew (a boy, a
  blob), their game-size drawings, and `before_after.py`, which plays a sheet cut into its cells beside what
  `fix_sheet.py` made of it. The README shows both. `fix_sheet.py --eye-at` now takes the eye's place on the drawing
  as given, and moves it by the room prepare gives a tall pose.

- **The eye under the hair line, a face followed on its own, and feet that must stay put.** Tested on two generated
  sheets and two generated 12-frame idles (a boy, a blob).
  - With the eye colour, an eye on a patch's edge is a mark (a generated fighter's eye touches its hair, so no patch
    closed it in and it was never proposed). Inside the frames the eye is read by its colour's near tones and
    matched as any mark there holding one, however drawn (lid, white and pupil, or the lid alone): by colour and
    size it was named missing in 3 frames of 8 that all show it. A merged eye and mouth no longer passes as a blink.
  - The keep list holds each kept mark's surroundings on the drawing, and the check finds them on each frame before
    looking for the mark: the generated boy's eyes, named missing in frames 6 and 9 that show them, are found.
  - `tests/known_losses.py --ref DRAWING --eye C [--eye-at X,Y]` measures the route `fix_sheet.py` runs: the kept
    features off the drawing, judged at once; an eye lost in one or two runs counts as a blink.
  - New rule `planted` (a fault in either style): in a loop that stays in place, a foot on the ground row 2 px or
    more from where the first frame has it. The generated blob's feet spread 2-2.5 px while it squashes (frames 2-4).
  - `prepare_sheet.py` on a dark ground: the key's reach is six times the corners' own spread (a #1c1f2b outline
    on a #2f3649 ground was keyed out with it); a ground shadow under the feet is dropped (left in, it moved the
    feet's anchor and the boy's feet slid 2-3 px); a pocket the figure closes in is the figure's unless it is the
    ground's own colour (the boy's eye was keyed out in one frame); a pose only taller or shorter (a squash, a
    crouch) keeps the sheet's scale (the blob's 25 % squash was drawn back up to full height). The six generated strips
    come out pixel for pixel as before. Fitting each pose's silhouette to the drawing was tried and dropped: it
    swayed a generated wizard 3 px.
  - Measured: `tests/known_losses.py` on six generated sheets, `keep` 164 of 176 erased frames and no other (172 of
    178 before: robe and cape stars, where a neighbouring star now stands in since a joined mark is matched down to
    its biggest part, which keeps a face's single mark from being named lost), the repair 151 of 176; the
    fighter's eye along the `--ref --eye` route, every case due named; the labelled eval unchanged.
  - `prepare_sheet.py` gives a pose reaching past the drawing's box room instead of a cut: the blob's stretch
    frames lost their antennae's top 2 rows to the frame's edge, and the boy's scarf and scabbard 2-3 px at the
    sides; one generated wizard sheet lost 2 rows on a pose too. The log names the room ("pad") and
    `<name>_ref.png` is the drawing with it, which `fix_sheet.py` uses. With a selftest case. After all of this
    the boy's idle checks with no fault.
  - `prepare_sheet.py` sets each pose up to 4 px sideways onto the first pose where that makes them a tenth more
    alike ("steady" in the log). The blob's poses sat 1-2 px either side of the first and it slid from side to
    side; a generated wizard's anchor put four poses 1-4 px off, and `planted` named its feet sliding 2.5-4.5 px, which
    no longer happens. The first pose, not the drawing, is the reference. With a selftest case (a scabbard in the
    lowest quarter moving the anchor).
  - `prepare_sheet.py` lays the game grid on a crisp sheet's own pixel edges (their phase round the scale, when
    the colour changes agree on it at 0.5 or more), under half a game pixel off the anchor. The blob, drawn 21.3
    sheet px a pixel, was read with the grid across its pixels: outlines doubled and in bars apart from the body,
    feet broken, shapes shaking frame to frame, and its eyes named missing in frames 1, 8 and 11 that show them;
    all of that is gone. A painted sheet (the boy's edges agree at 0.05-0.23) is left as it is. With a selftest
    case.
  - Not done: the generated boy's trousers are the ground's colour and stay holes; the 17 px blob's eye merges with its
    shading and is named missing in frames 1, 8 and 11 that show it; the boy's colour-based eye track (`eye`) jumps
    to a hair piece of the eye's colour once a loop.

- **The keep list proposes the face, and keeps it first.** What must not be lost is the mouth and the eyes, not a
  speck on a robe. `fix_sheet.py --features` reads a painted drawing (over 64 colours, which gave no marks at all)
  brought onto the strip's palette (`<name>_drawing.png`), not the first frame, which may itself be one that lost the
  mouth (one wizard sheet's frame 0 has none). For the keep list and the repair (not `lostmark`'s vote) a patch is a
  colour and its near tones, so a face painted in three skins closes in its mouth, and a mark is an 8-connected
  piece, so an eye drawn as two pixels at a corner is one; marks nearer each other than the keep check's reach are
  one feature (a nose and mouth 2.5 px apart fought over the frames' one mark). With `--eye` (and `--eye-at`, now
  passed by `fix_sheet.py`, whose eye colour is brought onto the strip's palette too) the face's marks come kept and
  the rest unkept; without it, the marks the frames hold in most poses. On the three generated wizard sheets the face is
  proposed and kept and nothing else; `tests/known_losses.py` on six sheets: `keep` 172 of 178 erased frames and no
  other, the repair 151 of 178. Not done: an eye against the hair line is not closed in and is not proposed (the
  generated fighter's), and a 160 px face's marks within 4 px are followed as one. With selftest cases (a mouth against
  the jaw's shade, the face kept and a robe stud not, a stud in 3 of 10 frames, two near marks as one, a painted
  drawing through `fix_sheet.py`).

- **`lostmark` no longer drops a patch a pose lacks.** A face or coat patch not found in one pose (split there, or
  painted another colour) used to be let go for the whole loop, so a mouth lost in other frames went unseen; that
  pose now does not vote, and a patch found in 60 % of the poses is still judged. On the six generated sheets `lostmark`
  names 36 of 53 erased frames (34 before; 2 of 12 on the painted wizard, 0 before) with one extra; on the generated
  wizard idle the mouth's frames stay exactly the four its reviewer named, and gold stars lost from the collar in
  six poses are named too (not judged by a person). With a selftest case: a face painted another colour in one pose.
  What the vote still misses on the painted wizard is the mouth itself: the model redraws it in another colour and
  2-3 px off. Joining near tones into one patch, a wider reach and closest-pair matching were tried and dropped (see
  docs/ROADMAP.md); the keep list finds those.

- **Measured on sheets an image model drew.** `tests/known_losses.py` erases a mark in chosen frames of a sheet's
  real frames and measures the check and the repair against the known answer. On six generated sheets of two
  characters: `keep` 52 of 53 erased frames and no other, `lostmark` 34 of 53, the repair 51 of 53. What it showed
  is fixed here: a mouth drawn against the outline is a mark (the outer outline helps close a patch; such a mark
  needs 2 px), a shaded face's specks no longer hide its mouth from `keep` and the repair, and the repair nudges a
  drawing up to 2 px until it reads as the mark.

- **`repair_sheet.py --gaps`** (and `fix_sheet.py --gaps`) closes the outline's short gaps on every frame, as the
  check's `gaps` reads them, in the colour of the ink beside them. Asked for, not done by default: it touches every
  frame. On the generated wizard idle it closed 1431 px over 16 poses and the `gaps` fault went away.

- **`fix_sheet.py`: one command for a generated sheet.** `--features` prepares the sheet and lists what must stay;
  with the confirmed `--keep` list it prepares, repairs and checks the sheet, with a contact sheet and a GIF. Its
  selftest takes a 6x sheet whose mouth is missing in poses 2 and 9 back to the game-size idle, pixel for pixel, and
  checks it clean. The README and the skill now open with this workflow.

- **`prepare_sheet.py`: a generated sheet onto the drawing's grid.** It keys out the background and a green key's
  fringe, finds the grid (or takes `--grid`), gives the poses one scale (a pose drawn 8 % off keeps its own and is
  named), anchors the feet on the drawing's, and brings each pose down by vote on one palette, colours snapped
  exactly. On a 2048 px generated sheet of the 160 px wizard it finds the 16 poses in 3 s and matches the trial
  pipeline's silhouette on 99.6 % of the pixels. With its own selftest, run in CI and from a clean skill install.
- **`repair_sheet.py`: draw back what a generated sheet dropped.** A mark `lostmark` or `keep` finds missing in some
  frames is taken from the nearest frame that has it, placed by the marks beside it (or the pixels around it), and
  drawn over its patch only; every other frame stays pixel for pixel. A mark that moved is not drawn twice, and a
  drawing the check still reads as lost is undone. It writes the repaired strip, a JSON log and a before-and-after
  picture. On the generated wizard idle it put the mouth back in the four frames its reviewer named. With its own
  selftest, run in CI and from a clean skill install.
- **A keep list: what must stay, and what may come and go.** `--features` lists the candidates on the approved
  drawing (marks a patch closes in, kept; small pieces apart from the figure, not kept), numbered on a picture
  and written as JSON for the user to confirm, with `transient` boxes for effects such as a staff's sparks.
  `--keep PATH` then names each kept feature in every frame it is missing from, a majority or not, and a piece
  inside a transient box is no `apart` fault. `features()`, `read_keep()` and `Spec(keep=...)` do the same from
  Python. On the generated wizard idle the mouth is named in exactly its reviewer's four frames, and the staff's
  sparkles go from 16 `apart` faults to none.
- **`--json PATH`** writes the findings as data (rule, loop, 0-based frames, text; a lost mark's place and size; a
  spots group), and `findings(loops, Spec(...))` returns the same from Python: what the repair step will read.

### Fixed

- **pixel-anim-check** `vanish` no longer depends on the loop's first frame. A whole-figure lift was taken out
  against frame 0, so a loop started inside a far wing's hidden stretch was aligned against the gap and the vanish
  went unseen (an idle of 19 frames: missed from 6 of its starts). The lift is now taken out against the pose the
  loop shows most often. A part going and coming back, read as two events of equal weight, is reported going, so
  the start no longer picks which. A vanish at the last-to-first step names frame 0, not frame n, and the contact
  sheet frames it.
- **pixel-anim-check** a loop's name holding "frame 12" no longer marks frame 12 on the contact sheet drawn from
  `check()`'s lines.
- **pixel-anim-check** an empty frame no longer hides the loop's other poses from `--spots`: they are still read,
  and a mark outside the approved drawing is still refused. Selftest cases for all three.

**From an audit of the sheet tools and the check.** Each fix below has a selftest case that fails without it.

- **fix_sheet.py** `--features --eye` then `--keep` without `--eye`, the route the docs give, no longer drops the
  eyes: the keep list records the eye colour (`"eye"`) and the check and the repair read it from there. A list that
  keeps the eye but names no colour, and no `--eye` given, is one `keep` fault saying so, not a blink allowance
  spent on every frame.
- **fix_sheet.py** checks every option (fps, colours, `--eye-at`, the keep list) before anything is written,
  refuses an output that would write over the sheet, the drawing or the keep list, and with a painted drawing
  brings `--eye`, `--ink`, `--effects` and `--shadow` onto the strip's palette as it does the drawing.
- **repair_sheet.py** no longer crashes (IndexError) when a frame lacks two kept features drawn off the drawing:
  their colours join the colour table before it is built. A limb copied from another frame is drawn in that
  frame's colours, not an empty table's. The mark path reads the frame's old pixels before it changes them;
  undoing several drawings in one frame restores it as it was (`_take` saves what each drawing covered, `_undo`
  takes the last first, each with a selftest case); the outline is closed after the undo, and the after-check is
  run again. Reads of the same feature are matched by its colour and size too; `--fps`, `--name`
  and `--frame` with `--frames` are checked; the before/after picture frames gap closes. On the CI blob the far
  recoloured marks repaired went from 7 of 10 to 10 of 10.
- **prepare_sheet.py** gives a pose reaching below the drawing's box room at the bottom, as above and to the
  sides, not a cut; a pose cut tight is read with air round it, so a 1-px sliver no longer fills a game pixel; a
  cell holding only a ground shadow, a black ground, and steadying near the frame's edge (no wrap round) are
  handled; poses drawn smaller than the drawing are refused, not enlarged.
- **pixel-anim-check** `--keep`: an eye gone more than 2 poses running is no blink; a list read off a drawing of
  another size than `--ref` is a usage error; colours in a hand-edited list are read in any case. `--features`
  keeps every mark when only action loops are given; with a frame folder it writes into `anim-previews`.
  Repeated `--ink`, `--shadow`, `--effects`, `--glow`, `--squash` and `--mark` add up; an empty `--eye` or
  `--eye-at` and a `--json` on the pictures' own list are usage errors.
- **pixel-anim-check** rules: `planted` takes its home from the pose on frame 0, not the first change; `reshape`
  counts the drawing off the frame as air and its poses without effects; `seam` and `gait` count poses without
  effects and shadow; `cadence` lets an action's follow-through through when its wind-up was read as a rest;
  `outline` reads a ground shadow beside the figure as air (it hides none of the edge), while an effect beside it
  still hides the edge (the audit asked for both as air: on the showcase beast's strike the slash is drawn on from
  the claw, and its 3 claw pixels became a warning); `orphans` names the frame before a two-frame run;
  `fault_frames` reads `warn:` lines and the frames of `skate`, `split` and `blend`. A tie in the flier's rest
  pose is broken the same way on every run.
- **pixel-animate** `body_parts.py`: a bone point more than 4 times the drawing's side away is a usage error, edge
  strips reach a neighbour, and `--grid --out ""` writes to the current folder. `creature_map.py` outlines the
  largest piece, and an empty `--eye-at` is a usage error. `shrink.py` reads at most 40,000 pixels for its palette,
  `--colours 1` gives one colour, and a `--scale` error names its bound.
- **sheet_prompt.py**: clean usage errors for a file that is no image, a grid of one cell, an empty `--key` or
  `--out`, and outputs over the drawing; the template is hard-edged.
- **Docs and CI.** The pixel-anim-check description was 1194 characters, over Codex's 1024, while the docs said it
  was under; it is 975, and `tests/manifest_test.py` now checks every skill's frontmatter and the plugin's files in
  CI. docs/usage.md lists the sheet tools, the faults `planted`, `keep`, `lostmark`, `gaps` and `spots`, and every
  selftest.

## [0.1.0] - 2026-11-21

First public release.

### Added

- **pixel-animate** skill: a method for animating pixel-art creatures from one approved drawing. It covers planning
  the loops, cutting a rig, posing at full size on one fixed grid, motion that reads in pixels, sprite sheets with few
  drawings, and checking before showing.
  - `body_parts.py`: cuts a drawing into rig parts from rough bones placed by eye, following its own ink lines and
    colour edges. Writes an overlay, a JSON of parts with pivots and outlines, and a label image. `--grid` writes a
    labelled grid for reading coordinates. A `null` in a bone breaks it into pieces. Exits 1 when it prints
    `CHECK:` lines. Made sound on real art before release: a dark body tone close to the background stays figure
    (background must also touch the border); the labels are grown back over every figure pixel at full size; a
    colour patch shared by two parts is no longer voted wholly to one; dark cloth is not taken for an ink line.
    Joints and shading: a part never grows behind its joint (its bone's first point) or sideways along it past its
    own width, and a parent never crosses into a child past it, wherever the drawing gives no edge; a lightness step
    within one hue is shading, not an edge; a thin strip a part reached round a gap along another part's edge goes
    back to that part (a `moved:` line); a part's width stops at an ink line and it does not reach far past it (a
    near leg keeps off the far one, a jaw off the throat); a part inside its parent (a jaw in the head) is marked
    `inside` and drawn hatched inside it; an eye point outside every head part is a `CHECK:`. The selftest adds a
    shaded beast and a hand with thin fingers, as placed and with careless bones.
  - `creature_map.py`: a first look at a body plan from the silhouette alone. Refuses a strip of frames.
  - Selftests for both tools.
- **pixel-anim-check** skill: `pixel_anim_check.py` finds 20 kinds of animation fault (size, empty, apart, eye,
  outline, ground, jump, still, shimmer, frozen, stiff, choppy, uneven, lurch, snap, tick, hop, vanish, shallow,
  reshape). It prints the per-step change list and the eye's row track, and writes a contact sheet (each pose
  labelled with its frames, the faulted ones outlined) and a GIF. It reads strips, frame folders and GIFs (at their
  own timing). Exit codes: 0 no fault, 1 faults, 2 a usage error.
  `pixel_anim_selftest.py` breaks a clean walker and flier in every one of those ways and checks that each break is
  caught.
- Claude Code plugin and marketplace manifests (`/plugin marketplace add therwn/limberpix`).
- `examples/` with clean and broken strips and a body_parts figure, all generated from the selftests' creatures.
- `examples/showcase/`: three original creatures (a young wolf, a kingfisher-like bird and a chameleon-like lizard)
  drawn by hand as data, with hue-shifted ramps, form shading and texture, and animated by the skills' rules from
  their one drawing: an idle, a move to be shown over a road scrolling at each one's `ROAD_SPEED`, and an attack (a
  lunge and bite, a dive strike, a tongue strike), all passing pixel-anim-check with 0 faults and 0 warnings under
  the full options (`--action`, `--parts`, `--palette`, `--ref`). `make_showcase.py` checks them and builds the
  README's pictures from them, all text in its own pixel font.
- A short README; the full reference is in `docs/usage.md`.
- Rules and checks for action phases (anticipation, strike, recovery), jumps and landings, planted feet that do not
  slide, walk bobs, follow-through lag, smears, arcs, staging, layered idle periods, effect timing. New faults
  `palette` and `mark`; `jump` now catches a pose held on twos knocked sideways; new warnings `skate`, `gait`, `boil`,
  `counter`, `strike`, `recover`, `stage`, `piston`, `gravity`, `squash`, `volume`, `lag`, `blend`, `orphans`,
  `speck`, `doubles`, `drift`, `swap`, `split` (a torso moved as two bands with a 1-px step between them) and `hitch`
  (a head or part stepping 1 px alone after a long hold), with options `--action`, `--speed`, `--parts`, `--squash`,
  `--palette`, `--ref`, `--glow`, `--mark` and `--sheet`.
- CI on Ubuntu and Windows with Python 3.9 and 3.12, Python 3.8 on Ubuntu 22.04, and a NumPy 2 job that treats
  deprecation warnings as errors.

