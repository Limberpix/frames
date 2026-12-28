# Roadmap

## What Limberpix Frames is for

An image model draws a pixel character's sprite sheet, say a 10-frame idle, and it does not hold the character
from frame to frame: in frames 2 and 9 the mouth is gone, in another a hat speck, an eye or a stretch of outline.
Limberpix Frames finds those losses and repairs them, so the sheet can go into a game.

It is a quality and repair layer on top of any generator: an image model, a sprite tool, a video model. It runs
locally, gives the same answer for the same input, spends no credits, and says which frame lost what and what it
changed.

A rule is kept because it helps find or repair such a loss, not because it is already there.

## Where it stands

| | Done | Missing |
|---|---|---|
| **Finding** | `pixel-anim-check --style redrawn`: `lostmark` (a mark inside a patch, such as a mouth, gone in some poses), `keep` (a confirmed keep list), `spots`, `gaps`, `apart`, `added`, `scale`, `ground`, `eye`, `palette`, `mark`, `vanish`, each with its frames and a box where it lies on them (`--json`). On a generated wizard idle it names the mouthless poses (9, 10, 13, 15) and the hat's lost specks exactly as the viewer did. Motion checks run only with `--motion` | Colour drift as a fault; a piece added in the character's own colours; a part changing sides |
| **Repairing** | `repair_sheet.py`: a lost mark drawn back from the nearest frame that has it, every other frame left as it is, a log and a before-and-after picture. `prepare_sheet.py`: a generated sheet keyed out, split, scaled, anchored and brought onto the drawing's grid | Colour drift repaired |
| **Measuring** | One labelled sample (the generated wizard idle, 32 per-frame judgements). `tests/known_losses.py`: marks erased in chosen frames of real generated frames; on six generated sheets of two characters `keep` found 163 of 163 with no extra frame, the repair 163 of 163, pinned in CI by `tests/known_losses_ci.py` on the strips in `tests/sheets` | Losses labelled by a person on real sheets |

## 1. Purpose and rules

- [x] In `--style redrawn`, how the body moves (`stepped`, `frozen`, `stiff`, `snap`, `tick`, `hop`, `shallow`,
  `still`) is a warning. The faults are the frames that lose the character.
- [x] The README and pixel-anim-check's SKILL.md lead with the generated-sheet workflow: a sheet and the approved
  drawing in, a finished loop out. The agent looks first and picks the way: rebuild every frame from the drawing with
  the sheet as the motion to follow, repair the sheet, or ask the model again.
- [x] Every remaining rule is reviewed against the purpose. A rule that neither finds nor repairs a loss moves to an
  opt-in motion profile: `--motion` (`Spec(motion=True)`, `MOTION_RULES`). Kept by default, as they find what a
  frame loses or breaks: size, empty, apart, eye (gone, or off its head's box), outline, ground (an idle's feet off
  the line), jump (a pop, a pose knocked sideways), planted, scale, palette, mark, lostmark, keep and doubled, gaps,
  spots, vanish, added, and the warnings orphans, speck, doubles, blend, drift and swap. Moved: still, shimmer,
  frozen, stiff, choppy, uneven, lurch, stepped, snap, tick, hop, shallow, reshape, the move's lifted feet, and the
  warnings boil, skate, gait, seam, the action checks, volume, lag, split and hitch, with the motion tracks.
  pixel-animate's check step and the examples pass `--motion`; every break the selftest makes is named in its
  profile and, a loss, without it.
- [x] One warning a loop where there was one a frame (`outline`), and no `drift` reading that every pixel of a
  redrawn pose differs: on six generated idles, 48 outline lines are 6 and 6 drift lines none.

## 2. Finding without a reference

- [x] **The frames vote** for marks inside a patch (`lostmark`): when 8 of 10 frames show a mouth and 2 do not,
  the 2 are named. No approved drawing or hand-placed marks needed.
- [x] Features not closed in by one patch (a hand, a leg, a tail, a staff): the parts thinner than the body, read
  off the drawing, kept, followed by their surroundings, named where under half their pixels show, and repaired
  from the nearest frame that shows them (321 of 387 erased part-frames named, no other).
- [x] The same for an accessory whose colour tells it from what is round it (a headband's knot and tail): a frame
  that loses the red and keeps the outline is named and repaired (a generated fighter's knot, erased or drawn in the
  hair's colour, in 45 of 45 frames each way, where 39 and 20 were named before).
- [x] A 1-px band across the head (no part, no mark): a row of one colour across the figure that no patch closes
  in, kept beside the face, judged in colours nearer its own than any round it (a generated fighter's headband
  redrawn in the hair's or the face's colour: 90 of 90 frames named and repaired, none before).
- [x] An accessory drawn in the colours round it (a tail in the hair's colour), judged by its shape alone: two
  poses side by side named cut short against the whole poses round them, and a part with no core not found turned
  onto what it would join (an erased tail onto the hair). The fighter's knot in the hair's tones erased, 45 of 45
  frames named and repaired (39 before); three idles an image model drew with such a tail swinging, erased, 43 of 45
  (24 with the pair alone; the two left were not erased whole).
- [x] A band along a column or slanting (a strap, a sash): a strap slanting over a fighter's tunic, listed unkept
  and ticked, painted over in the tunic's colour on two idles an image model drew with it, 30 of 30 frames named and
  repaired (none before: it was read as nothing).
- [x] A part recoloured on one frame is not cut short there: a pose that draws it whole in colours shifted as one
  is judged with the shift taken out (a hair-coloured tail drawn a tone off the drawing's, recoloured 30 a channel:
  59 % exactly, 74 % with the shift out, named on one frame each way before, none now).
- [x] Parts read by the frames' vote without a drawing: every pose's parts read, a part the first frame lacks off
  the pose most like the others that have it, kept where the frames hold it in 60 % of their poses (six generated
  fighter idles, every part erased in chosen frames, frame 0 among them: 155 of 159 named, 92 of 148 before, as a
  part frame 0 lost was not read). With no eye too, no mark is kept: nothing measured told the face's marks from a
  texture's the model redraws elsewhere each frame, which the vote kept and named on 22 clean frames.
- [x] A piece a frame adds in a colour of its own (an accessory on one pose) is named (`added`) and taken off, and
  `ground` names the frames lifted off the row the others stand on. Measured on three generated fighter idles,
  each loss made in one frame or two of nine: colour drift, grown 1.2 times, slid 3 px, mirrored, a stray speck,
  the figure cut by the cell's edge named 9 of 9 before; a 3x3 block of a new colour 0 of 9 (now 9 of 9, and on
  ten generated sheets as drawn no piece named); lifted 2 px named by a line naming no frame (now 9 of 9).
- [x] A pose of the idle drawn at another size is named (`scale`): its area's square root and its width each 5 %
  or more off the idle's medians, the same way. On ten generated idles as drawn every frame is within 2 % by its
  area and 3 % by its width; a frame shrunk to 0.85, named in 6 of 9 before (by a jump or a part cut short), and
  one made 0.9 or 1.1 times its size are now named by it.
- [ ] Losses still missed on those idles: a background fringe (named only as the feet leaving the ground), a piece
  added in colours the character has, and a part changing sides alone (the whole figure mirrored is named). An
  outline gap one frame has is not told from the model's own: voting each gap against the other poses (closed by
  ink within 1 px on three quarters of them) gives 25-189 such gaps on every frame of the ten idles as drawn, and
  three edge pixels of the back taken off were named on 3 of 56 frames; dropped. A piece in the character's own
  colours stuck on the outline (a block of the body colour ringed in ink, 12 px on the fighters, 60 on the wizards)
  is named by no rule today; read as what a frame draws outside the frames 1 and 2 away either side (set by their
  middle, widened a pixel per 60 of height), the clean idles draw up to 11 px there (a tail swinging) against the
  fighters' 12 px block, and the wizards' swaying robe hides their block (all its frames named in 2 of 12
  patterns); a vote over all frames puts 29-67 px of a clean wizard outside a third of them. Not kept.
- [x] **What must stay, and what may come and go.** A spark leaving a staff, a twinkle or a glow is meant to vanish;
  the mouth, the eyes, a hat's marks and the outline are not. Today only colours can be declared transient
  (`--effects`), which fails when an effect shares a colour with the body (a gold spark and gold trim), and an
  undeclared spark off the body is an `apart` fault in every frame it shows. The check should build a keep list
  from the approved drawing and the vote (features most frames have), show it numbered on the drawing for the user
  to confirm, and take transient regions or features, not only colours. Only the keep list is judged.
  Done: `--features`, `--keep`, `transient` boxes.
- [x] Follow a kept mark on its own part: its surroundings not found near the whole figure's move are looked for up
  to 15 % of the figure's height off, so a mouth on a head swaying 8 px and a stud on a hand swinging 9 px (66 px
  figure) are kept, and named where erased.
- [x] The same for a kept part (a limb swinging past its surroundings, as in a walk): not shown where its
  surroundings sit, it is turned round where it meets the figure, up to 35 degrees and a pixel either way, and
  taken when 80 % of it shows in near colours with its outside edge in the air, and not on another kept part's
  pixels. A walk whose feet swing 8 px is clean, and each limb erased is named there alone, the legs one colour.
  Slid freely instead, the generated boy's erased hands and legs were found on the body's edge.
- [x] A limb redrawn otherwise than turned, measured on a generated walk of the fighter (`fix_sheet.py --move`): its
  legs bend at the knee and its arms swing low against a drawing in a fighting stance, so in one frame of 8 an arm
  and a leg are not found as drawn. Neither a part's colour mass round it nor the share of it falling on air tells
  that from a limb erased (real 0.65-0.81, erased 0.77-1.0), so in a travel loop such a limb is named "lost, or
  posed otherwise" and never drawn in (the repair had pasted a second arm and leg there), and the frame gets a
  prompt. In an idle, posed as the drawing, it is still named missing and repaired.
- [ ] Tell a walk's lost limb from one posed otherwise: by the frames' own vote, or a drawing in the walk's key pose.
  Measured again on two generated fighter walks and a built one: each frame-vote reading (the part as its twin
  frame draws it, its colour mass, its outline's share) overlaps a limb posed otherwise and one erased (posed legs
  0.18-0.23 where erased ones reach 0.26-0.37; posed 0.52-0.71 where erased reach 0.40-0.78), so none tells them
  apart; and a limb cut to half its length is still found in 28 of 30 cases. Left as worded until more walks.
  Tried and dropped: the limb as the nearest pose that shows it draws it (its pixels there, turned round where they
  meet that pose's figure). On the generated walk of 8 frames the next pose draws an arm and a leg too otherwise: frame
  2's showed 0.20-0.31 (arm) and 0.67-0.71 (leg) of them, against 0.8 needed and the arm no better than erased.
  Tried too: the walk's own frame 0 (a contact pose) as the approved drawing. Its opposite phases (frames 2 and 6)
  still do not show its arm and back leg as drawn, so a drawing in one walk pose does not settle it either. What
  is left: a person's look at the frames the check names (today's wording), or a drawing per key pose.
- [x] The `eye` rule named a lost eye on two frames of that walk that draw it in another dark. A keep list keeping
  the eye now judges it alone (at its place, by its near tones, a blink allowed), and an eye colour on no frame of
  a loop is one fault saying so, not one a frame (the fighter's drawn pupil, `#3a1a14`, is on no frame of its
  generated sheets: 8 faults a sheet before).
- [x] Read marks on a painted drawing (thousands of colours, no one-colour patch), and propose fewer shading and
  texture marks. `fix_sheet.py` brings a painted drawing onto the strip's palette; a patch is a colour and its near
  tones, so a face painted in several skins closes in its mouth; with `--eye` the face's marks are kept and the
  rest (robe stars, shading) listed unkept, without it the marks most frames hold. On the three wizard sheets the
  face (nose and mouth, one feature) is proposed and kept, and nothing else.
- [x] A mark against its patch's edge: an eye under the hair line (a generated fighter's) is read on the face's edge
  with the eye colour, and matched in the frames by its colour's near tones however drawn.
- [x] Follow the face on its own: a kept mark's surroundings on the drawing are found on each frame before the mark
  is looked for (the generated boy's eyes, named missing in two frames that show them, are found).
- [x] Tell a face's close marks apart: a followed mark is looked for within 1.6 % of the figure's height (2.6 px on
  a 160 px wizard, not 6.4), so the wizard's eye, 5 px from its mouth, is its own feature and a lost mouth is not
  hidden by the eye's blink allowance (the mouth's erasures named 3 of 3 on one sheet, 1 of 4 before). Its nose and
  mouth, 2.5 px apart, stay one: the frames draw one mark there on most poses.
- [x] Feet that must stay put: `planted` names a foot 2 px or more off its place in a loop that stays in place.
- [x] A gap and a part drawn in the ground's own colour (the generated boy's trousers) are told apart: neither colour
  (the trousers 2-20 off the ground, 30-61 off the drawing's nearest colour), texture nor the outline round them
  tells, but the drawing does: laid as the frame is laid, a pocket mostly on its figure is the figure, one on its
  air a gap. Not on a green key, never drawn on (a generated wizard's staff gaps fell on its swaying robe).
- [x] `--json` and `findings()`: each finding with its rule, loop, frames and text; a lost mark's place and size.
- [x] A region for the rules with a place on a frame: `apart` (each piece), `added` and `doubled` (each piece or
  copy), `scale` and `ground` (the figure), `jump` (the pixels changed in the big step), `palette` (the pixels off
  it), `outline` and `gaps` (the open edge), as `regions` in the findings and boxed in yellow on the contact sheet.
  A speck made on a generated fighter idle, a block of a new colour, a frame lifted, shrunk or slid: each boxed
  where it was made.
- [x] The same for a kept feature lost (`keep`): its box on the drawing moved with the figure as the frames round
  it place it (a lost arm moves the frame's own middle 4 rows). On the seven generated fighter idles, each kept
  part erased in chosen frames: its centre inside its region on 79 of 79.
- [x] The same for `lostmark` (where the patch the mark sits in places it on that pose: a face bobs on its own, and
  the figure's middle put a mouth 3 rows off), a frame with no eye (each eye of the nearest frame showing it, moved
  with the figure) and `planted` (the feet). On the seven generated fighter idles, each mark erased in chosen
  frames: its centre inside its region on 54 of 54 (46 of 54 placed by the figure's middle).
- [x] The same for `mark` (the `--mark` colour, or the nearest frame's moved with the figure) and `vanish` (the
  piece that switches off or on, whole: the selftest's hidden far wing boxed to the pixel). `shimmer` and a loop's
  timing name no frame; the motion rules (hop, tick, snap, skate and the rest) are not placed.
- [ ] A kept part called cut short on poses that draw it whole: a generated boy's hand and
  leg, read as one part, in 2 of 8 poses (0.1.42).

**Done when** a sheet with a feature removed from chosen frames has exactly those frames found, with no
reference.

## 3. Repair

- [x] `repair_sheet.py`: a lost mark is taken from the nearest sound frame, placed by the marks beside it or the
  pixels around it, and drawn over its patch only. A mark that moved is not drawn twice; a drawing the check still
  reads as lost is undone.
- [x] Sound frames are never touched. Every change is logged, with a before-and-after sheet.
- [x] `prepare_sheet.py`: split a sheet into cells (the grid found, or given), key out the background and its
  fringe, one scale, one anchor, one palette.
- [x] A pose drawn at another size that also crouches takes its own scale (`prepare_sheet.py`): it is told by its
  area's square root and its width, 5 % and 4 % off the others the same way (a squash shrinks the area as it
  widens), and scaled by its height unless that is over 2.5 % off the scale its area gives (a crouch moved it).
  On five generated fighter idles laid out as a sheet, the crouching pose drawn 12 % bigger came back 7 % too
  tall on two before (63 rows for 56, 64 for 57), and now within 2 rows; a pose that does not crouch as before.
- [x] A dark ground: the outline, a ground shadow, an eye in the ground's tone (`prepare_sheet.py`).
- [x] A pose reaching past the drawing's box gets room, not a cut (a stretch's antennae, a scarf's tail).
- [x] Poses a model placed its own way are set onto the first (up to 4 px sideways): the loop no longer slides.
- [x] The game grid laid on a crisp sheet's own pixel edges: no game pixel straddles two of the sheet's.
- [x] A face the sheet has whole stays whole at game size: the size of the sheet's own pixels is read, each grid line
  follows the model's uneven blocks, and still feet stand on the first pose's. On seven generated sheets of three
  characters the face's pixels off the drawing went from 1369 to 678 (`tests/whole_faces.py`).
- [ ] Name a big step a loop takes in one frame (a generated idle crouching 7 px over 4 frames and rising in one):
  motion, judged by playing it, so a warning at most.
- [x] Close the outline's gaps (`--gaps`, on every frame, asked for).
- [x] A mark that moved onto its patch's edge (a mouth drawn onto the chin's outline) is read there in its own
  colour: named drawn off its place, not missing, left as it is by the repair (it was drawn twice), and its redraw
  prompt asks to put it back.
- [x] Move a kept mark drawn off its place back to it: its old place painted with its patch's colour, its own
  pixels drawn where the check looks for it (a mouth pushed 3 px onto the chin comes back within a pixel).
- [x] Repair a lost piece apart from the figure: drawn from the nearest frame that shows it, placed by its own
  track and the pixels round it, never onto the figure, and not where a like piece drifted off its place.
- [ ] Close only the gaps most frames do not have, so a trim colour the drawing puts on its edge stays. Measured
  and not done as such: on the judged wizard the gold on the edge is the model's own and moves from pose to pose (a
  pose vote keeps 13 of its 81 gold gaps, the drawing none of them), and the vote would leave 470 of the 1431 px of
  real outline loss open, 245 of its 248 kept gaps unlike the drawing's edge. Open: a vote only where the drawing
  itself has a coloured edge.
- [x] Take a lost feature from the approved drawing when no frame has it (a mark with the skin round it, a part).
- [x] A frame that cannot be repaired here is named, with a prompt to regenerate that frame alone.

**Done when** the sheet from step 2 comes back with the feature on every frame and the other frames
pixel-identical.

## 4. One workflow

- [x] One command (`fix_sheet.py`): sheet, keep list, repair, check, a GIF and a contact sheet.
- [x] The skill tells the agent to show the keep list and the before-and-after picture to the user, and to hand
  over a GIF to play.
- [x] A prompt guide for image models that keeps the losses down from the start: `sheet_prompt.py` and
  `PROMPTS.md`. The drawing enlarged in cell 1 of the sheet asked for, the marks named, eyes and mouth of whole
  pixels, a key colour the figure does not lean to. On 12 generated idles of three characters the kept marks lost before
  the repair went from 98 to 17 (0.1.42) and the design held on every pose (asked plainly, it was redrawn on all of them);
  a painted wizard's 2 px mouth is lost as often either way.
- [ ] A design redrawn on every pose loses nothing between frames, so `keep` is silent (two plain fighter sheets
  checked with 0 faults and a purple cap for a red headband): `fix_sheet.py` runs no drift reading against the
  drawing, and one that names such a sheet without naming an idle's own motion is not there yet. Where the design
  drops a kept feature it is named now: the headband, read as a band, is lost on 7 of the 8 poses of the plain
  sheet (`tests/sheets/fighter_plain_01.png`), and drawn back on all 7 from the approved drawing; the eighth,
  holding 64 % of it, is drawn too once its neighbours are, so the band holds on all 8. Tried and not kept: each
  colour of the drawing holding 2 % of its figure or more, the poses' pixels nearest it (within 60 a channel)
  counted against its share: under a quarter on most poses names the headband's red on the plain sheet, and a
  navy the model shades otherwise on two faithful idles (`fighter_idle_02`, `_03`); no colour came out new.
- [x] Read an eye the model draws in the outline's colour and joins to the outline. On the plain fighter sheet the
  eye touches the cap's brim or the face's front in the outline's tone on 6 poses of 8: no mark was left there, so
  `keep` named it lost. Where no eye mark is near, the eye is now read by its white beside an outline pixel on the
  pupil's side (the white taken off the approved drawing): named on no pose of that sheet; its pupil painted over
  beside the white, or the eye erased with its white, is still named. On the idles the eye is one mark of brow,
  white and pupil, and its pupil painted over left the brow standing for it: a white with no pupil beside it (on
  any side but the brow's) is now no eye, named and drawn back on all three idles; so is the brow left alone, a
  dash a pixel high, when the white and the pupil are painted over.

## 5. Measuring

- [x] Built cases in CI (`tests/ci_cases.py`): the two generated sheets in the repo, each kept feature erased in chosen
  frames, found there and nowhere else, and repaired, against pinned counts.
- [x] The same with features recoloured, moved or scaled, not only erased: a kept mark recoloured far is lost (found
  and repaired), one recoloured a near tone, drawn a pixel lower or twice as wide is only redrawn (passes). The
  eyes of both sheets hold in all five; the blob's 1-2 px specks recoloured are found but drawn back a pixel off
  in 3 of 4 frames.
- [x] A detection matrix (`tests/loss_matrix.py`): fifteen kinds of change to each kept feature of the two sheets,
  each with its truth, the share named with a 95 % interval, and its counts pinned. Lost at the loop's seam, three
  frames running, or moved a quarter of the figure's height: named 24 of 24, 23 of 24 and 16 of 16, and repaired.
- [x] A limb cut short to a third of itself, named in 0 of 8 frames: `keep` now names a kept part far less drawn
  exactly where its surroundings put it than on the poses either side (8 of 8, and repaired).
- [x] A mark copied beside itself (a third eye, a doubled mouth), named in 0 of 16 frames: `doubled` now names a
  piece in a kept mark's colours that the drawing has not, closed in by one colour (9 of 16, and the copy painted
  over). Still missed: a copy of a 1-px mark, of a speck under 1/40 of the figure's height a side (a painted
  robe's stars), and a copy that touches another mark (the blob's eyes, 4 px apart), which reads as that mark grown.
- [ ] A mark halved or turned a quarter is named in no frame; grown three times, in every frame: whether each is
  lost is for a person to say first. Shrunk to a third of its px or less (to a pixel) a kept mark is now named
  lost (0.1.14): a generated fighter drew its 3 px ear as a dot in 3 of 16 frames, and a wizard's erased robe star
  left a 4 px dim piece of its 12 that stood in for it.
- [x] Known losses on real generated frames (`tests/known_losses.py`): a mark erased in chosen frames of a sheet an
  image model drew, so the model's noise is real and the answer known. Six generated sheets (a painted 160 px wizard,
  a 48x64 fighter): `keep` 163 of 163 with no extra frame, the repair 163 of 163 (from 0.1.14 the fighter's ear
  drawn as a dot is named on the clean sheets, so 8 fewer frames are erased; before it `keep` 170 of 171 and the
  repair 171 of 171, 151 before 0.1.13, 142 before
  0.1.10; the 20 a robe star or speck the repair took for the lost mark moved, where the check had named it lost,
  or a nearest donor whose mark did not read where drawn; a mark the check names drawn off
  its place is moved back, so a 2 px robe speck the model draws 5-11 px off on every frame comes back too; each
  mark of frame 0; before
  patches took in near tones, 53 cases: `keep` 52, `lostmark` 36 and one extra, the repair 51). With a mark looked
  for 2.6 px from where its surroundings put it, not 6.4 px from where the whole figure's move does, a neighbouring
  robe star no longer stands in for an erased one (164 of 176 before); a drawn-back mark must land as near, so the
  repair holds a little less (151 of 176 before). What the fighter's frame 0
  gives are hair specks and an ear; `--ref --eye` measures its eye: named in every case due.
- [ ] Real sheets from image models, each frame labelled by a person ("frame 9: no mouth"). Measured: losses missed,
  false alarms, and repairs the person accepts when the loop plays.
- [x] A pose where a patch is not found (the face split or recoloured there) no longer drops the patch: it does not
  vote. On the wizard sheets this took the vote from 0 to 2 of 12, and on the generated idle it added one more lost
  mark (gold stars on the collar, not yet judged by a person).
- [ ] `lostmark` on a painted face. Measured: the wizard's face patch is followed in every pose; what the vote misses
  is the mouth itself, which the model redraws in another colour (brown, a pale green, a skin shade) and 2-3 px
  away from frame to frame, while the vote follows a mark within 1.5 px. Tried and dropped: joining a patch's near
  tones (under 40 a channel) into one patch (false losses on a flat sample whose robe has five near purples), a
  reach of 3 % of the figure's height (the wizard vote from 2 to 5 of 10 and no extra frame on the six sheets, but
  the generated idle's chest sheen specks, which move every frame, read as a lost mark), and matching each pose's
  marks closest pair first (worse on the fighter). On such a face the keep list is the way (`keep` 12 of 12), and
  its candidates now give the mouth on every wizard sheet (read off the drawing, near tones joined).
