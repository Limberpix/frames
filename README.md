<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/limberpix-frames-logo-dark.svg">
    <img src="docs/brand/limberpix-frames-logo-light.svg" width="480" alt="Limberpix Frames">
  </picture>
</h1>

<p align="center">
  <b>Fix what an image model's sprite sheet loses between frames.</b><br>
  Agent skills for pixel-art animation, for Claude Code and Codex.<br>
  <sub>Part of <a href="https://github.com/Limberpix"><b>Limberpix</b></a>, a family of pixel-art tools for games.</sub>
</p>

<p align="center">
  <a href="https://github.com/Limberpix/frames/actions/workflows/selftest.yml"><img src="https://img.shields.io/github/actions/workflow/status/Limberpix/frames/selftest.yml?branch=main&style=flat-square&label=selftest" alt="selftest"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue?style=flat-square" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/version-0.1.41-informational?style=flat-square" alt="Version 0.1.41">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776ab?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white" alt="NumPy">
  <img src="https://img.shields.io/badge/Pillow-imaging-6d4aff?style=flat-square" alt="Pillow">
  <br>
  <img src="https://img.shields.io/badge/Claude%20Code-plugin%20%2B%20skills-d97757?style=flat-square&logo=anthropic&logoColor=white" alt="Claude Code plugin and skills">
  <img src="https://img.shields.io/badge/Codex-skills-10a37f?style=flat-square&logo=openai&logoColor=white" alt="Codex skills">
  <img src="https://img.shields.io/badge/runs-locally%20%C2%B7%20no%20credits-2ea44f?style=flat-square" alt="Runs locally, no credits">
  <img src="https://img.shields.io/badge/tested%20on-Windows%20%C2%B7%20Linux-lightgrey?style=flat-square" alt="Tested on Windows and Linux">
  <a href="https://github.com/Limberpix/frames/commits/main"><img src="https://img.shields.io/github/last-commit/Limberpix/frames?style=flat-square" alt="Last commit"></a>
</p>

<p align="center">
  <img src="docs/img/promo.gif" width="720" alt="A cut of the Limberpix promo video: an image model's sprite sheet of a knight, his mouth gone in 3 of 8 frames at game size; pixel-anim-check finds the frames, the repair draws the mouth back from a frame that kept it and the check reports 0 faults; a fox drawing is cut into 10 parts and walks; the Limberpix logo lands">
</p>

<p align="center">
  <img src="docs/img/gallery/generated_boy_before_after.gif" height="210" alt="A boy's 12-frame idle drawn by an image model: cut from the sheet he shifts and his feet slide; after fix_sheet.py he stands on the same pixels">
  <img src="docs/img/gallery/generated_blob_before_after.gif" height="210" alt="A green blob's 12-frame idle drawn by an image model: cut from the sheet it slides from side to side; after fix_sheet.py it squashes and stretches in place">
  <br>
  <sub>Two generated idles: as the sheet came (left of each) and after <code>fix_sheet.py</code> (right).</sub>
</p>

<p align="center">
  <a href="#-how-it-works"><b>How it works</b></a> ·
  <a href="#-quick-start"><b>Quick start</b></a> ·
  <a href="#-two-skills"><b>Two skills</b></a> ·
  <a href="#-gallery"><b>Gallery</b></a> ·
  <a href="#-install"><b>Install</b></a> ·
  <a href="docs/usage.md"><b>Docs</b></a>
</p>

---

## ✦ How it works

An image model draws a 10-frame idle and does not hold the character: the mouth is gone in frames 2 and 9, an eye
in another. Limberpix Frames finds those losses and draws them back from the frames that kept them.

<table>
  <tr>
    <td align="center" width="25%"><h3>1 · Prepare</h3>Key out the ground, split the poses, bring each onto the drawing's pixel grid</td>
    <td align="center" width="25%"><h3>2 · Keep list</h3>Propose what must stay (the face first) for you to confirm</td>
    <td align="center" width="25%"><h3>3 · Find</h3>Name every frame that drops a kept mark, or slides its feet</td>
    <td align="center" width="25%"><h3>4 · Repair</h3>Draw it back from the nearest frame that has it; the rest stay pixel for pixel</td>
  </tr>
</table>

## ⚡ Quick start

```sh
python -m pip install -r requirements.txt

# 1. what must stay: the face's marks come kept; confirm them on out/idle_features.png
python skills/pixel-anim-check/fix_sheet.py sheet.png --ref drawing.png \
    --features --eye "#495d89" --out out --name idle

# 2. prepare, repair and check: a fixed strip, a before-and-after picture, a GIF to play
python skills/pixel-anim-check/fix_sheet.py sheet.png --ref drawing.png \
    --keep out/idle_features.json --fps 8 --out out --name idle
```

> [!TIP]
> Play the GIF before using the strip. The check names what is missing; whoever plays the loop judges the motion.

Ready to run on two generated sheets: [examples/generated](examples/README.md#a-sheet-an-image-model-drew).

**The sheet not drawn yet?** `sheet_prompt.py drawing.png --who ... --motion ... --keep ...` writes what to give the
image model: the sheet with the drawing already in cell 1, and a prompt that names what must stay. On 12 generated
idles the marks lost before the repair went from 68 to 14, and the design held on every pose:
[PROMPTS.md](skills/pixel-anim-check/PROMPTS.md).

## 🧩 Two skills

### [pixel-anim-check](skills/pixel-anim-check/SKILL.md)

Find and repair what a generated sheet loses, and check any sprite loop: specks, a lost eye, open outlines, pops,
shimmer, sliding feet. A contact sheet and a GIF with every run.

<p align="center">
  <img src="docs/img/gallery/faults.png" width="100%" alt="Four faults pixel-anim-check names, each shown as the pose as drawn and broken, with the line the check printed">
</p>

**Scripts:** `sheet_prompt.py` · `fix_sheet.py` · `prepare_sheet.py` · `repair_sheet.py` · `pixel_anim_check.py`<br>
**Ask:** *"Fix this idle sheet an image model drew"*

### [pixel-animate](skills/pixel-animate/SKILL.md)

Animate a side-view creature from one approved drawing: cut it into parts along its own edges and pose them over an
idle, a move and an attack.

<p align="center">
  <img src="docs/img/gallery/workflow.gif" width="100%" alt="The wolf's drawing and rig at rest, then the same rig moving in sync with the finished walk, then a walk frame shifted sideways and the check naming it">
</p>

**Scripts:** `body_parts.py` · [`pose.py`](skills/pixel-animate/POSE.md) · `shrink.py` · `creature_map.py`<br>
**Ask:** *"Animate this fox's idle and walk from fox.png"*

<details>
<summary><b>Everything the check looks for</b></summary>
<br>

| Group | Faults (the run fails) | Warnings (look at them) |
|---|---|---|
| **The drawing** | a frame of another size, stray specks, a lost eye, open outlines, colours off the palette, lost marks | orphan pixels, doubled outlines, blends, drift from the approved drawing |
| **Standing and moving** | feet off the ground or sliding in place, a hop off the contact, a frozen head, a walk that never rises, shallow wing beats | sliding feet in the walk, its bob, a head stepping alone, part volume and lag, a torso split in bands |
| **Timing** | choppy or uneven holds, a dead stop then a burst, 1-px ticks, a pop or a pose knocked sideways, a part that vanishes | a repeated pose at the loop's seam, outline boil |
| **Texture and face** | shimmer, a redrawn face | |
| **Actions** | | anticipation, strike, recovery, jumps and landings |
| **Redrawn frames** (`--style redrawn`) | a kept mark gone in some frames, a broken outline, small marks missing | with `--motion`, slow and stepped motion, and every other motion check |

How the body moves (a frozen head, a walk that never rises, shallow beats, the timing rows, shimmer and a redrawn
face, and the warnings beside them) is the motion profile: it runs only with `--motion`, as pixel-animate runs it
on loops posed from one drawing. A generated sheet's motion is the model's, judged by playing it.

Every fault, what it means and its usual fix: [pixel-anim-check/SKILL.md](skills/pixel-anim-check/SKILL.md).

</details>

## 🎞 Gallery

<p align="center">
  <img src="docs/img/gallery/moonlight.gif" width="688" alt="A wolf on a ledge draws breath and howls twice under a full moon">
</p>

The wolf's [howl](examples/README.md#wolf-howl) runs from seven keyframe tracks. Run
`python -I examples/showcase/beast/howl.py --scene` for a 45-pose atlas, transparent sprite strip,
part strip, APNG and the moonlit GIF.
Add `--listen` to play the firefly encounter with planted paws and delayed ear turns.

<p align="center">
  <img src="docs/img/hero.gif" width="688" alt="Three pixel-art creatures animated with pixel-animate, a young wolf, a kingfisher-like bird and a chameleon-like lizard, each playing its idle, then its move, then its attack">
</p>

| | idle | move | attack |
|---|:---:|:---:|:---:|
| **Wolf** | <img src="docs/img/gallery/beast_idle.gif" alt="The wolf's idle"> | <img src="docs/img/gallery/beast_move.gif" alt="The wolf's walk in place"> | <img src="docs/img/gallery/beast_attack.gif" alt="The wolf's attack: a crouch, a lunge and a bite"> |
| **Bird** | <img src="docs/img/gallery/bird_idle.gif" alt="The bird's idle"> | <img src="docs/img/gallery/bird_move.gif" alt="The bird's flight"> | <img src="docs/img/gallery/bird_attack.gif" alt="The bird's attack: a dive"> |
| **Lizard** | <img src="docs/img/gallery/lizard_idle.gif" alt="The lizard's idle"> | <img src="docs/img/gallery/lizard_move.gif" alt="The lizard's walk in place"> | <img src="docs/img/gallery/lizard_attack.gif" alt="The lizard's attack: a tongue strike"> |

Every example with the commands that rebuild it: [examples/README.md](examples/README.md).

## 📦 Install

**Claude Code** (plugin):

```
/plugin marketplace add Limberpix/frames
/plugin install limberpix@limberpix
```

<details>
<summary><b>Codex, other agents, command line only</b></summary>
<br>

**Codex:** install both skills with its skill installer, then start a new turn and call `$pixel-animate` or
`$pixel-anim-check`:

```
$skill-installer install https://github.com/Limberpix/frames/tree/main/skills/pixel-animate and https://github.com/Limberpix/frames/tree/main/skills/pixel-anim-check
```

**Any agent:** copy `skills/*` into its skills folder (`~/.claude/skills/`, `~/.codex/skills/`, or a project's
`.claude/skills/`). A copy does not update itself: copy again after every pull.

**Command line only:** `git clone https://github.com/Limberpix/frames` and run the scripts with Python.

</details>

> [!NOTE]
> Python 3.11+ with NumPy and Pillow. The skills run their scripts with `python -I`, which does not see a
> `pip install --user`: install the two in a virtual environment or for the whole system
> ([troubleshooting](docs/usage.md#troubleshooting)).

## ⚖ What it suits

| ✅ It suits | ❌ It does not |
|---|---|
| Sheets an image model drew: lost mouths, eyes and marks, sliding feet, a shaky placement | Judging whether the motion is good: that is for whoever plays it |
| A rigid body with limbs, a tail or wings, animated from one drawing | Cloth that changes shape, a body that turns, a pose the drawing does not show |
| Defects a script can find: specks, a lost eye, a part come loose, a colour off the palette | Styles far from the 39 creatures its thresholds were fitted to, without a look by eye |

<details>
<summary><b>Why 0 faults is not a verdict</b></summary>
<br>

In a test against a hand-drawn cloaked wizard, three cut-out idles were judged worse than the hand-drawn loop by the
viewer who played them, and the fault count did not follow that ranking. The check finds listed defects; it does
not rank motion. The full list of limits: [docs/usage.md](docs/usage.md#limitations).

</details>

## 📚 Docs

| Read | For |
|---|---|
| [docs/usage.md](docs/usage.md) | Every option, sample output, use from code, limits, troubleshooting |
| [examples/README.md](examples/README.md) | Every example with its pictures and commands |
| [pixel-anim-check/SKILL.md](skills/pixel-anim-check/SKILL.md) · [pixel-animate/SKILL.md](skills/pixel-animate/SKILL.md) | What each skill tells the agent to do |
| [docs/ROADMAP.md](docs/ROADMAP.md) | What is done and what is next |
| [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTING.md](CONTRIBUTING.md) | Changes, and how to change it |

<p align="center"><sub>MIT License © 2026 therwn · The <a href="docs/brand/LICENSE.md">brand policy</a> covers the Limberpix and Limberpix Frames names and logo.</sub></p>
