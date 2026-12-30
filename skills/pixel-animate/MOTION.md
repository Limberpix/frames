# Side-view sprite motion

Frame counts assume 30 fps. Scale them to the game's playback rate.

### 3.0 Smooth motion at sprite scale

At sprite scale every whole-pixel step is seen. Motion reads smooth when a step moves the body's mass; it reads as
clicking when one small part steps alone on a still body, and as a shiver when parts take a rise one after another a
pose apart (the trunk, then the neck, then the muzzle, then the ears). Each rule says whether it is a common
pattern in published pixel-art animation (stated by its makers or measured from their animations) or this repo's
own choice, from its showcase, judged by one person.
- **The body moves on every pose of a cycle.** In a common pixel-art idle the torso moves on every frame, 0, -1,
  -2, -1, 0, +1, +2, +1 (up negative), while the head holds its place on two of the eight changes (frames 3 to 4 and
  7 to 8), and everything else follows the torso's motion. Published walk cycles redraw the whole figure every pose.
  That no small part may step alone on a still body is this repo's generalisation, from its showcase (one person's
  judgment); published sprites do not all follow it: hair shifting on 2 of an idle's frames, leaves tipping one
  after another, a still idle. Here loose things finish the body's move a pose or two late; a joined part stepping on
  a beat of its own on a still body is the click to avoid.
  A working example of this idle: `examples/fighter/fighter.py` (the repo's fighter, clean under pixel-anim-check).
- **Further from the body, more pixels a pose** (the same idle): head and torso 1 px a step, shoulders and elbows 2,
  the inner fist 4.
- **Parts joined by a seam move together at 1-px steps** (this repo's showcase, one person's judgment; hand-drawn
  sprites redraw limbs each pose and rarely join cut parts). A cut layer moved a pixel off the layer it joins
  shows the cut: a head off its neck, a neck off the chest it lies over, a back lifted alone under a neck carried
  whole (the torso splits). Move overlapping layers as one piece, and give the lag to what is loose (hair, cloth, a
  lantern, a tail's end, a hanging foot). A tail or a foot stays within a pixel of its parent a pose; further, its
  rows stretch.
- **Ease with timing and with step size.** The same idle holds frames 1-4 100 ms and frames 5-8 50 ms (here 3
  frames and 2). Equal idle frames read as robotic, so published idles hold the extremes longer (200, 200, 400 ms).
  A bob is a triangle wave, not a sine: a run's head down 1, down 1, up 2 a step; a walk's head 0, 0, -2, -1.
- **Hold lengths.** Published pixel-art walks hold a pose 100-280 ms (8 × 140 ms; six poses at 200, 180, 180 ms;
  120 ms), runs 50-160 ms (80, 100 and 160 ms), idles 100-800 ms (100 and 50 ms; 200, 200, 400 ms; from 2 × 800 to
  8 × 200 ms). pixel-anim-check's `choppy` asks for 10 updates a second where parts move over a still
  body, 5.2 for a walk whose every pose is a new drawing of the stride, 2.5 for an idle moving its whole body every
  pose; `--min-rate` sets the floor for a style held longer (8-16 px sprites, 200-800 ms a pose).
- **Frame counts:** build 8; going to 6, drop the recoil, going to 4, the high point; never drop the contact or the
  passing pose. Hold the poses left longer so the loop keeps its length (80 ms on 8, 120 ms on 6, 160 ms on 4). Too
  many in-betweens make the motion sluggish: trust the keys. 6 serve most walks; idles take 4-8. Very small sprites:
  at least 1 px of motion a frame, 4 frames for most, 6 for weight, holds up to 200 ms, the neutral pose reused (0,
  1, 0, 2).
- **A planted foot moves with the ground every frame** (this repo's showcase: the wolf's walk on ones over a road
  a pixel a frame; held two frames, a foot fell behind the road and caught up). A scroll moves the same pixels every
  frame, at a speed that divides the canvas, never slower than a pixel a frame, which jitters.
- **Hold the centre of gravity and the hitbox in place** on every frame. A flier pitching up or down rolls rather
  than rotates: rotation breaks clusters at low resolution.
- **Noise:** pixels flickering in the interior detail pull the eye from the motion; play the loop at
  full speed to see them, and cut colours and simplify clusters. Clear motion comes before keeping every pixel.
  pixel-anim-check's `shimmer` finds a texture flipping back and forth. "Sub-pixel" in pixel-art guides usually
  means interior detail moving inside a still outline, never a shape shifted by a fraction.
- **Build on a flat-colour dummy first**, legs, arms, head, then the overall bob, the outline last; detail that
  flickers in motion reads as noise.
  The part strip of [RIG.md](RIG.md#the-rig) is that dummy.

### 3.1 Whole pixels and sub-pixel motion

- **Whole pixels:**
  - A lift or bob of a fraction of a pixel resamples the whole body every frame, and its texture crawls. Round lifts
    to whole game pixels.
  - Small turns and scales do the same. Step them by about 1.5° or one level, held two frames, so each change is a
    step and never flips back a frame later.
- **Sub-pixel tone, for moves of 1 px or less** (a slow breath, a big head's bow): the leading edge's pixels may take
  a mid tone on the pose before the full step.
  - The tone changes monotonically and never flips back within 2 frames.
  - It never uses the ink colour.
  - It leads the whole-pixel move by 1-2 frames.
  - Never switch a few pixels on and off: that stutters.
- **Other sub-pixel tricks.** Each changes a pixel once and keeps it:
  - *The highlight moves with the form:* on a round body (a shell, an egg, a dome) a breath or a small turn moves
    the highlight cluster 1 px while the silhouette stays. The light's direction never moves.
  - *Part first:* a long edge steps 1 px in 2-3 pieces over 2-3 poses, the middle first, then the ends. More pieces
    look bent.
  - *Interior after silhouette,* on a blob body with no separate head only: the outline drops first and the face
    follows a pose later; both rise together.
  - In a 1-px move, the in-between poses change only outline corners or anti-aliasing pixels (a few percent of the
    shift's change), leading the whole shift.
- **Thin parts and busy designs:** antennae, whiskers and spines thinner than a game pixel turn into outline and
  specks when shrunk, and a sprawling design turns to a dark clot. Make the sprite bigger first. Then widen a thin
  part only as much as it needs to stay joined (a few reference pixels): widened more, an antenna becomes a horn.

### 3.2 Cadence: holds against crawl

- **The rate:**
  - How long a pose may hold depends on what moves on it (3.0, hold lengths). Where parts move over a still body,
    hold a pose 2-3 frames at 30 fps (15-10 updates a second): **a usual hold of 4 or more** reads as a low frame
    rate whatever the step size, and six small idle poses held 6 frames each read as a dropped rate, even at 6-13 %
    of the figure a step (this skill's private calibration set). Where every pose is a new drawing of the whole
    body, longer holds read smooth: a walk at 100-200 ms a pose, an idle breathing with its whole body up to 400 ms
    (3.0, hold lengths). The showcase's idles hold 3 frames over the top and 2 on the drop, its wolf
    walks on ones.
  - **One longer hold belongs only where the motion stops:** at a sway's turn (below), in an idle's rest (3.3), on
    an action's held key (3.13). In the middle of a running motion it is a lost update (below): check the pose list
    for two identical ticks outside a turn, since the check does not see one 4-frame hold among twos.
- **Turns:** at a sway's turn, and only there, a hold may double a 1-2 frame base, up to 4. Ease with smaller
  steps, never with longer holds: the longest frames set the perceived smoothness.
- **Lost updates:** a quantised curve can repeat a pose. A sway of 3-4° in 1.5° steps makes two ticks running
  identical, and a 3-frame hold becomes 6. To avoid it:
  - put all parts on **one clock** (`k // 2 * 2`); parts rounded on their own move on different frames and the
    motion stutters (`uneven`);
  - stagger their **phases** by 0.4-1.2 rad;
  - size the amplitudes so that *some* part changes on every tick;
  - list the pose tuples per tick before rendering: two identical neighbours outside a turn are a lost update.
  - Never lower the pose rate to silence `uneven`; stagger the phases instead.
- **One-pose peaks:** a quantised turn that reaches a new step for a single pose resamples the part's edge, and a
  highlight lands on a neighbour for 2 frames (`speck`). Cap the swing below that step, or let the peak dwell 4+
  frames.
- **One rate class per creature:** the idle and the move update at the same rate (ones or twos), so switching loops
  never shows a stall. The idle's median hold is under 3× the move's.
- **A beat sampled in held steps:** sample half a step off the top (sin 60° = sin 120°: two poses running are one).
- **Slower published timings do not loosen this.** Many hand-made sprites time walks and runs at 80-150 ms a
  drawing (7-12/s) and hold idle drawings 200-800 ms (6-24 frames at 30 fps). They are 16-48 px, and each pose
  change is a clean 1-px step of a whole part. The 15/s target, the 10/s floor and the 4-frame hold limit were
  judged on larger, textured creatures, and they stay. Take spacing from those sprites (one big strike step, eased
  steps elsewhere), not their slow rate.

### 3.3 Stillness: the moving hold

- An idle never stops dead:
  - the longest run of identical frames is **≤ 12 frames (0.4 s)**, unless a discrete event (a blink, a glint, a
    glow step) falls inside it;
  - and it is ≤ 3× the median hold.
- After a still run of 10 frames or more, the first step is **under 25 % of the figure**. A bigger change eases in:
  its first and last steps are ≤ 60 % of its peak step, and the holds around it run 3, 2, 2, 3.
- A good model: a breath moving the whole body on every pose (3.0), a blink or a glow riding a pose on which the
  body moves too; a blink alone on a still body is a click.
- **An accent and a rest** is a second idle shape: a quick event (a rise of 1-2 px with a mouth or an ear opening,
  held a few poses, then a fall) and then a quiet stretch of up to 40 % of the loop. The quiet stretch is still a
  moving hold, carried by a breath, a blink or the tail, and the accent eases in and out as above.
- A heavy, rooted body with no head (a plant, a shell, a statue) may hold still while its light appendages carry
  the idle. A creature with a head keeps the head and ears alive.
- An action holds one or two keys on purpose (3.13); this rule is for the idle.
- **Other published idles:** a breathing idle is the most common; a 2-frame walk used as the idle (2 × 800 ms) and
  a still idle are used too, and an idle is sometimes held only to move, not to make sense. "An idle never stops
  dead" is this repo's choice, from its calibration set, not a common rule.

### 3.4 Lift and bob without ticks

- **The square wave:** rounded to whole game pixels, a 1-px lift is a square wave. With a peak of A game px,
  `round(max(0, sin)·A)` is up for `(π − 2·asin(0.5/A)) / 2π` of the beat: 0.17 at A = 0.58 (reads as a tick), 0.35
  at A = 1.07 (reads as a lift).
- **Choose:**
  - **A < 0.5 (no lift)**, the wings alone carrying the hover;
  - or **A ≥ 1.0** (1.05-1.2 keeps the body up a third of the beat);
  - **never 0.5-0.9.**
  - Write it as `px · round(max(0, sin))`, with `px` one game pixel at the reference's size, so the band cannot
    happen by accident. Check the peak after the pipeline's own rounding, in game px.
- **Dwell:** every whole-pixel level the body or the eye takes lasts **≥ 4 frames** at an extreme (≥ 3 on a smooth
  multi-level path), with at most 2 turns per beat.
- **The same band holds for every part, measured at the features:** a neck sway of θ about its base moves the head
  by `L·sin θ`. Keep that under 0.5 game px or over 1, add it to the lift, and check the **eye's** whole-pixel path,
  not the parts one by one. Keep a neck sway near ±1.5°: at ±3-5° the eye dips for 2-3 frames, which reads as a
  tick.
- **Timing:** a flier's body rises on the downstroke. Put the 1-px step on a frame where the wings also change,
  which masks it.
- **Rise fast, sink slow,** for lifts of 2 px or more: the body rises during the downstroke over about 1/3 of the
  beat and sinks during the upstroke over about 2/3; the wing's lowest point comes at the end of the rise. Body
  timing and wing timing are separate: the downstroke itself stays broad (3.5). Every level still keeps the dwell
  above.

### 3.5 Wings

- **Side-on wings** (the shoulder-to-tip vector mostly vertical):
  - foreshorten by `s = sin θ` about the shoulder row: +1 raised, 0 edge-on, negative flipped under the belly;
    never turn a side-on wing like a door;
  - every idle and move **crosses 0**;
  - an idle beats *more slowly, never more shallowly*: depth ≥ 0.7 in `1 − (1 − cos)·depth`, lowest s ≤ −0.4
    (0.85-0.9 reads well on birds). A shallow idle depth such as 0.3-0.35 keeps the tip above the shoulder: only
    the top of the wing moves, and an edge-hidden far wing disappears at the turn. Both read as a broken flap.
- **Spread wings** (mostly horizontal: a 3/4 or front view): turn them about the shoulder *point*, ±15-25° in a
  glide idle, ±30-45° in a beat. Squeezing such a wing vertically moves only its top edge.
- **The whole wing moves:**
  - tip travel ≥ 30 % of the wing's length, and the root half moves too;
  - for birds and bats, at least 4 distinct wing drawings a beat, ideally 6-8, never 2 (insects follow 3.6: a
    flutter about the shoulder, or ghost copies in one frame);
  - the downstroke is broader and as long as or longer than the upstroke (a common split: 3 in-betweens up, 5
    down).
- **The far wing never vanishes:**
  - it may be hidden (|s| < 0.35) only *while crossing* edge-on, for ≤ 5 frames, never at a turn;
  - otherwise it keeps ≥ 25-30 % of its rest-visible pixels, and at least 3 game px;
  - on the downstroke its tip shows below the belly;
  - the two wings are never thin at once: the far wing trails the near one on the downstroke and leads it on the
    upstroke, so while the near wing crosses edge-on the far one already shows over the back. Trailing on both
    strokes, the showcase's bird showed no wing for a pose as the near one rose edge-on (`vanish` caught it once its
    head stopped jittering).
- **Feet tuck in stages, never in one frame.** Drawn up and back behind the belly, a foot loses a few rows a pose
  (the showcase's bird: 35, 24, 15, 8, 3 of 61 px still showing) and comes out the same way; a foot switched off
  pops. In level flight they stay tucked, a toe's tip showing.
- **Beat period by size** (move loops; stylised): owl or drake 18-36 frames, with a glide; shrike, magpie or bat
  12-18; wren or lark 8-12; insects 2-4 frames a beat on twos (1-2 drawings: the flutter of 3.6, not a bird's
  stroke), the body steady. An idle may beat once a loop. Bigger, broader wings beat slower.
- **Optional, for big wings:** cut the lower feather mass as its own part, turned a beat after the wing (1.5°
  steps, held 2 frames).
- **Optional, a glide:** a bird may beat a few times, then glide with its wings folded and only sub-pixel shading
  moving.

### 3.6 Hoverers and insects

- Wings flutter about the shoulder on twos, fore and hind against each other (±8-14°), sampled half a step off the
  top. A faceted wing turned every frame resamples and its facets crawl.
- The body is steady (A < 0.5), or it drifts once a loop with each whole-pixel level held ≥ 1/3 of a beat. Never a
  half-cycle rigid lift peaking at 0.5-0.9 px: it reads as ticking up and down, not flying.
- Antennae and head run on their own slower beat, a beat late.
- Optional: draw very fast wings as 2-3 ghost copies in one frame, a blur, in place of more beat poses.
- Measured on a mantis sprite: a lift peak raised from 0.58 to 1.15 px kept the body up 0.33 of the beat in place
  of 0.11.

### 3.7 Snakes and legless bodies

- **Idle:** the belly stays on the ground. The contact row and the contact columns are fixed (±1 column at the
  coil's ends), and no frame shifts the whole figure: lifting it reads as a hop. Life comes from:
  - the raised neck, sheared from its base, 1.5-3°, over 2-3 segments, each lagging 2-4 frames;
  - the head turning ±1.5-3° a beat after the neck;
  - a tongue flick, 2 frames out and 2 in, once a loop, in the head's still moment (it needs its own part);
  - the tail tip curling at right angles to the head, out of phase with it;
  - arches rising and falling ≤ 1 px; no constant breathing.
- **Spine op:** pin the wave where the belly lies on the ground, `d *= clip((ground − belly_y[x]) / H, 0, 1)` with H
  about 1.5 game px. Only the arches move; a trough never reaches the ground, so nothing has to be lifted back.
  Never re-seat a frame by translating it.
- **Move:** a travelling S from head to tail, its amplitude growing toward the tail, one wavelength in 12-24
  frames. The head runs on its own track. Contact points stay planted; crests rise ≤ 1 px; troughs never go below
  the rest ground row.

### 3.8 Walkers and quadrupeds

- **Gait:** a new leg pose every frame and the 1-px body bob riding it. The body rises a whole pixel over its
  planted feet as the legs pass under it, twice a stride, and sinks as they reach out. Draw a stride in an even
  number of poses, so its two steps match. Legs stepping under a body that never moves read as a board on wheels.
  Raise every part but the legs, and give the legs an overlap strip upward so no gap opens at the hip. Do not hold
  the leg poses two frames with the bob on a step of its own: a held frame, a small leg step, then the whole body
  jumping reads as a hitch on every beat (`lurch`). Where the hips and the shoulders rise a pose apart, bend the
  back between them over its length; two rigid bands leave a step in the back (`split`).
  - Size the rise in game pixels before rounding: a lift worked out in reference pixels can round to 0 after the
    shrink, and the torso then never moves (a rise of 12 ref px on a sprite shrunk 25:1 is nothing). Use exactly one
    game pixel's worth, and hold each level 4+ frames.
  - Tie the chain parts (tail, mane, flame) to the step beat in a walk, once a step, a pose or two late. A big part
    swinging once a loop outweighs the bob, and the body reads as one slow heave (`gait`).
- **Planted feet do not slide.** A planted foot stays on one world pixel until it lifts.
  - In a walk drawn in place over a scrolling ground, every planted foot moves back the same amount each pose,
    never stopping, stepping forward or catching up.
  - That amount is the ground's scroll speed in game px per frame: the distance the foot goes back while planted
    divided by the frames it is planted, which equals the stride's length (a full cycle, two steps) divided by the
    loop's frames. A 32-frame walk whose paw goes back 20 px over 20 planted frames scrolls 1 px a frame, and its
    stride is 32 px (`examples/showcase/beast`). Match it to the game's real scroll speed (an easing scroll
    changes it, so match the steady pace).
  - Drive a planted foot's x by a backward ramp, not a sine: a sine swings it forward again before it lifts.
  - Look at the move over a scrolling ground line before showing it; a skating foot hides on a still background.
- **Footfall** (choose per creature): a quadruped is two bipeds with a small time offset, the head following the
  front pair a beat late.
  - A walk sets the feet down in turn, back-right, front-right, back-left, front-left (or mirrored), one contact
    each quarter stride. A trot moves the diagonal pairs together.
  - Each leg runs contact, drag, rise, forward. The back paw trails its knee; the front elbow moves fast at contact
    and release, and the paw snaps forward on release.
  - Another common pattern puts it the other way round: each back leg comes a step behind the opposite front leg
    (on a gorilla, the back legs a step ahead of the arms), the front and back legs cover the same distance (else
    the body stretches and shrinks like an accordion), and the hips and shoulders rise and fall opposite and equal.
    The two agree on a walk's quarter-stride spacing; the second also sets the body's rock. A rock from hips to
    shoulders spread over the torso's length passes pixel-anim-check's `split`; one that moves the rear and the
    front half rigidly by different amounts, with a 1-px step between, is a `split`.
- **A walk's four poses:** contact (the lowest), down, passing (the highest), up; the next four mirror them. The
  head draws a triangle wave, not a smooth sine, which reads as unnatural; arms swing against the legs.
- **Near and far limbs:** the far limb swings less (one biped's arms: about half), both eased at their extremes
  (small end steps, larger mid-swing). Offset the far leg a little in time or place: never drive the near and far
  legs with one mirrored function. A far limb made by mirroring a near one is shaded a tone darker with little
  highlight (a rig cut from the drawing keeps the drawing's own shading).
- **Idle: layers, each on its own phase and period,** staggered so no frame stops everything or moves everything:
  1. a breath from the belly up to the chest: 1 px, or a sub-pixel tone (3.1). A soft body (fur, a blob) may widen
     by at most 1 px as it sinks; a shell or a golem keeps its width;
  2. a slow head drift or bow, the head moving whole with its neck (at 1-px steps a muzzle, then a poll, then ears
     a pose apart read as a shiver: 3.0);
  3. the ears with the head, one flick a loop riding a pose on which the body moves too;
  4. the tail as a chain, the middle leading and the tip following;
  5. a blink or an eye dart in any long stretch.

  Give the layers periods that divide the loop, each at its own offset (in 36 frames: breath 36, tail 18, an ear
  twitch 12), so no frame starts every layer at once. Such periods do not lengthen the repeat; they only stop the
  layers turning together. Only a layer the engine plays as a separate sprite, with a length that does not divide
  the body's (a flame, a swinging lamp, a banner), really hides the loop. That is a pipeline choice for whoever owns
  the engine side.
- **Weight on all four feet;** never caught mid-stride. A reference drawn mid-stride gets its legs drawn in.
- **A big part's 1-px move** (a head of 10-16 % of the figure) goes with the body's own step: the head, neck and
  ears move together on a pose the trunk moves on, never staged part by part over the poses after it (3.0). A head
  that steps alone after a long hold jerks (`hitch`); give it the body's step instead.
- **Rate:** the showcase's beast breathes in 8 poses held 3 frames over the top and 2 on the drop (3.0); a longer
  loop (about 2.4 s) makes a big animal's breath less of a metronome, if the player reads the frame count from the
  data.

### 3.9 Heads, mouths and features

- The head is a rigid part. The eye, the mouth line and the jaw move with it; the face never reshapes between
  frames, and a mouth never flattens as if cut.
- A jaw opens only on purpose (an action). It pivots at the hinge, behind and below the eye, never at the mouth
  corner.
- Each snout column's height stays within ±1 px of rest, and so does the snout-to-eye length.
- **Defining features:** a feature the creature is named for (lamp eyes, a gem, a glowing mark) must survive the
  shrink at a size that reads. When it melts to one pixel or into its neighbours, draw it back at game size (two by
  two for big eyes) in its own colour.
- **Small marks:** a 1-3 px feature of high contrast (a gem, a lamp, a glint, a lone bright pixel) is where the eye
  goes. It shows on every frame and moves at most 1 px from one frame to the next, held frames included.

### 3.10 Chains and overlap

- Overlap rides on a moving body (3.0): a link lags its parent only while the parent moves, and never steps alone
  a pose after the body has stopped. At 1-px steps a chain of parts each taking a rise a pose apart (body, neck,
  muzzle, ears) reads as a shiver, not as overlap.
- In a chain each link lags its parent by **1-3 frames** (10-30° of phase in a 36-frame loop), the amplitude
  growing toward the tip. Lag 0 moves the chain as a board; a lag over a quarter loop detaches it. A tail catches
  up in about 0.3 s. This is for links that move several pixels (a tail's swing, a wing); a 1-px rise is carried
  by the parts joined by seams together, and only a free tip lags it.
- **One pose of lag is enough for a joined chain** at sprite scale (cloth and hanging things take one or two), and it
  may be one-sided. A published plumed knight drops its plume
  with the body, on the same poses, and lifts it a pose (its top) and two (its tip) after the body has risen. The
  other way round, a free tip coming down a pose late and rising with the body, is this repo's preference. A tail
  base may take the hip's 0, +1, +2, +1 as 0, +1, +1, 0, a pose late and damped: also this repo's preference; a
  published dog moves its tail up and down with the hips on the same poses and lets it trail sideways a pose later.
- **The head on a bob.** Where the head is joined without a seam (redrawn each pose, or a neck drawn under it at both
  places), it may hold a pose at the bob's turn while the body moves under it (a published walk: 0, 0, -2, -1). A
  small published walking dummy holds head and torso together two poses at each level (0, 0, -1, -1) while its legs
  change every pose. A head cut from its neck rides the body: a pixel off, it opens the cut. Either way it never
  takes the rise alone a pose after the body, or the eye ticks (3.4).
- **Paired appendages** (two antennae, two ears) alternate about half a loop apart, stepping on the poses the body
  moves on; an ear flicking alone while the body holds reads as a hop off the head.
- **Thin tips drag** 1-2 px against the travel on a contact or impact frame.
- **A wave along hair, cloth or a flag:** the flow points' spacing is the pixels moved a frame
  times the loop's frames (12 px = 2 px × 6 frames), so the wave loops; it starts small and grows toward the tip, at
  even spacing and constant speed. In a chain of leaves or tufts, the neighbour tips the frame after; 2-4 positions
  a leaf and 4 frames are enough. On a small sprite flat colour keeps the motion pure; shading can add noise.
- **Drive every link from one wave** with a fixed phase offset per link, not keyed link by link. A tail's amplitude
  grows toward the tip; cloth may keep an even amplitude and lag more (about a fifth of its cycle per link).

### 3.11 Seams

- In a continuous loop (a walk, a wing beat), the last-to-first step is about the size of the others: the clean
  walks and beats here close at 0.78-1.32× their median moving step, while a 16-frame walk cut at 13 frames reads
  1.64 and at 11 frames 2.11, so stay under about 1.5. An idle may close on an accent (the showcase's beast and
  lizard close at 3.47 and 3.21× theirs) and is not held to it. pixel-anim-check prints the move's ratio as a
  read-out (the closing step).
- No duplicated closing frame: a repeated final pose doubles a hold (`seam` warns).

### 3.12 Idle, amplitude, light, effects

- **Idle:** the creature stands square, weight under it. It breathes and looks about. Never a frozen statue, never a
  walk on the spot.
- **Amplitude:** big enough to read at 1× (a move changes several percent of the figure a frame), small enough not
  to jitter.
- **Glow:**
  - Light only the creature's own light (its flame, crystal, ink, eyes), never the whole sprite.
  - Light it toward a colour that stands out from what it lights. White on a pale body vanishes; gold on parchment
    vanishes.
- **Effects** (sparks, motes, rings, streaks):
  - Give them their own few colours, so the check can tell them from the creature.
  - They start from where they belong: a breath from the mouth, sparks from the flame, streaks behind a dashing body.
  - Avoid shapes that read as symbols you did not intend.
  - **Timing:** a dust puff runs small, bigger, fading over 3 frames, about 4×4 px. A hit spark is 2 frames: a
    flash, then scattered pixels. Debris flies 2-3 poses after contact. A pop lasts about 3 frames (150 ms). A
    trail fades over 1-2 frames in darker tones. Other common timings: a fire of 6 frames × 100 ms with a 50 ms
    glint, a jet's thrust 2 × 50 ms and a propeller 4 × 50 ms, a round blast in 3 frames and a hit flash as two
    frames swapped fast or a colour swap.
  - **A large effect** (a burst, a wave, a pillar of fire, longer than about 6 frames) needs a new picture on every frame
    or every second one. Four or five key stages held 4-8 frames each read as stutter, however well they are drawn. Ask
    the image model for sixteen consecutive frames of one motion on one square sheet, not for stages, and read one
    in-between from the optical flow of each pair before the picture goes onto the pixel grid.
  - It starts with the weapon or the hand, never ahead of it, reaches its largest within 2-5 frames of the contact, and
    spends the rest of its time falling.
  - A charge glow may light the creature's own pixels within a few px of its source, no further (Glow, above).

### 3.13 Actions and attacks

An action is a gesture, not a cycle. Its timing has its own rules; everything else in section 3 still holds.

- **Style:** give each attacker its own style that fits what it is.
  - A ranged creature looses a bolt or a breath; a melee creature lunges where it stands, or reels out and bites; a
    diving flier stoops in place and sends a cry; a gaze or curse stares a mark onto its foe.
  - Several creatures all darting to the foe and back looks cheap.
  - Time the hit to the frame that delivers it.
  - A blow that strikes several targets reads as one stroke passing through them: time each target's hit reaction
    to the frame the blow reaches it, not all together.
- **Phases of a strike** (a lunge, a bite, a swing, a pounce):
  1. *Anticipation:* a counter-move of at least 1 px against the strike, over 2-5 small poses. A still
     anticipation has no force.
  2. *Strike* in 1-2 frames: the largest step of the action, at least 3× the median anticipation step. A middle frame
     may be skipped to make it stronger.
  3. *One held key,* 4-13 frames at 30 fps: the wind-up for a telegraph or a heavy attack, or the contact for
     weight. Never hold both as briefly as the in-betweens. Make it a moving hold: the body sinks 1-2 px, the head
     follows a pose later, debris flies for 2-3 poses.
  4. *Follow-through, then recovery* over 2-5 poses whose steps grow, then shrink, none over half the strike step.
     A small overshoot past rest is fine.
  5. Typical ratios of anticipation, strike and recovery: 5:1:5 or 5:1:2 poses.
  6. Pose the strike on a *line of action:* one long line from the planted foot through the body to the striking
     part.
  - Only the one held key is exempt from the cadence rules (3.2); every other frame keeps them (the few-frame
    pattern below holds two).
  - A breath, a spit or a ringing bell has no strike: it needs no counter-move, and 1, 2 and 4 do not apply. Tell
    the check which actions are strikes, and their direction.
- **The few-frame pattern, equally valid:** few frames, two of them held.
  1. *Anticipation:* one frame, held (longer for a heavy weapon). A jab has none: it strikes with no anticipation
     to read.
  2. *Smear:* 1-3 short frames on the strike's path only; never in the anticipation or the recovery. In an
     animation of few frames it is needed, not optional.
  3. *Follow-through:* the limb a pixel further than the hit, held.
  4. *Recovery:* one frame.
  5. *Overshoot:* the first rest pose shown a pixel back, for one frame, then the idle.
  - Timings in 6 frames: a sword 100, 50, 50, 50, 100, 50 ms; a spear 200, 50, 50, 50, 150, 50; a hammer
    250, 50, 50, 50, 300, 100. A 16x16 hero: the strike, follow-through and overshoot frames 80 ms, then
    320 ms of idle before the next attack.
  - Too much anticipation reads as input lag, too much recovery as stickiness; a fully realistic pose looks stiff,
    so stretch the limbs a little at their farthest.
  - The check lets a declared action hold these two keys, each within 13 frames at 30 fps. Its `counter`, `strike`
    and `recover` warnings ask for the multi-pose pattern above and may show here (pixel-anim-check's CHECKS.md says
    when).
- **Which to choose:** a quick attack the player triggers takes the few-frame pattern (it answers the button at
  once); a heavy creature's attack that plays by itself, where the telegraph is the point, takes the multi-pose
  pattern above (this repo's choice).
- **Arcs, not pistons:** the leading part moves on a curve. The head rises, then drops into the bite; a tail or
  weapon tip sweeps a circle about its joint; a walk's head bob follows an arc too. Over 3+ key positions spanning
  4+ px, a path within 1 px of its straight chord reads as a piston.
- **Smears** (actions only; optional in the multi-pose pattern, needed in the few-frame one): on the fastest
  frame, a part that moves farther than its own length may be stretched along its path (to about the distance
  moved), or its swept path drawn as one shape in effect colours (a wedge, a crescent, ghost copies, an arc line). It
  lasts 1 frame, then a trail fades over 1-2 frames in darker tones. Limit it to the moving limb, a body stretch or
  the effect layer; never smear the face. In the multi-pose pattern a clean one-frame strike with no smear reads
  too.
- **Hit reactions:** the full displacement on the first frame, then a decay with no second peak (about 100, 70,
  60, 50, 30, 10, 0 % of it). One contrast flash frame may lead it.
- **Deaths:** the first frame throws the figure fully. It stops recovering halfway, the limbs and head lagging,
  overshoots the ground by 1 px, then rests. A small creature may squish (keeping its mass), flash, then burst.

### 3.14 Jumps and landings

- **Anticipation:** a squat 15-20 % lower, the width kept or wider, against the coming move. Not on a jump the
  player controls: there the jump happens at the press, with no anticipation frame, since one reads as input lag; the
  jump and the crouch may share a pose, and the landing pose lasts a frame or none.
- **Launch:** a stretch, taller and narrower.
- **Apex:** two drawings near the top, or the apex held about 2×.
- **Fall:** the vertical steps grow on the way down; never even.
- **Landing:** a squash of 1-2 frames; it may reuse the anticipation drawings. Then an overshoot of 1-2 px past the
  ground or rest, shrinking settle steps (the recovery rule in 3.13) and a hold.
- **Mass never changes:** a frame whose height changes 10 % or more changes its width the other way, its area
  within ±15 %. A deformation lasts at most 2 poses.
- **No squash in a solid creature's idle** (a shell, a golem, armour); a soft body's breath at most 1 px wider (3.8).
- **In a rig:** squash at the reference size and shrink once; hold each squash level 2 frames, in whole pixels
  (3.1).
