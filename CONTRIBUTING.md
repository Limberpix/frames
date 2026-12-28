# Contributing

Thanks for helping. Issues and pull requests are welcome. Bug reports with a small strip that shows the problem are
the most useful kind.

## Ground rules

1. **Every check ships with a selftest case.** A new fault, or a change to an existing one, comes with a case in
   `skills/pixel-anim-check/pixel_anim_selftest.py`. The case breaks the clean walker or flier in exactly that way and
   asserts that the new fault, and not some other fault, catches it. The same goes for `body_parts.py` and
   `creature_map.py` and their selftests.
2. **Clean creatures stay clean.** The selftest's clean walker, clean flier and the breathing walker must pass with
   no false alarm. So must every example in `examples/` marked clean. A check that cries wolf is worse than none. If
   a change makes a clean case fail, fix the check, not the case.
3. **Say what data a threshold was fitted on.** Many thresholds here have no published source. When you add or move
   one, write in the function's docstring what it was fitted on (how many animations, of what kind, judged by whom)
   and the margin it keeps on each side. "Looked right to me on one sprite" is honest and allowed. An unexplained
   number is not.
4. **No new dependencies.** Python 3.11+, NumPy and Pillow only. The scripts must stay single files that can be
   copied into another project's folder and run there (their `--selftest` needs the matching `*_selftest.py`
   beside them, and says so when it is missing).
5. **Keep the API stable.** Projects import `pixel_anim_check` from their own adapters. Do not rename or remove
   `check`, `cadence`, `tracks`, `sheet`, `gif`, `load`, `fault_frames`, `main` or the `Spec` fields. Add new
   parameters with defaults.

## Before you open a pull request

```bash
python -m pip install -r requirements.txt
python skills/pixel-anim-check/pixel_anim_selftest.py
python skills/pixel-animate/body_parts_selftest.py
python skills/pixel-animate/pose.py --selftest
python skills/pixel-animate/creature_map_selftest.py
python skills/pixel-animate/shrink_selftest.py
python skills/pixel-character/read_look.py --selftest
python skills/pixel-anim-check/prepare_sheet.py --selftest
python skills/pixel-anim-check/repair_sheet.py --selftest
python skills/pixel-anim-check/fix_sheet.py --selftest
python skills/pixel-anim-check/sheet_prompt.py --selftest
python tests/ci_cases.py
python tests/whole_faces.py
python tests/loss_matrix.py
python tests/accessory_losses.py               # about 3 minutes
python tests/piece_losses.py
python tests/band_losses.py
python tests/known_losses_ci.py                # about 20 minutes; give one strip's name to run it alone
python tests/manifest_test.py
python tests/version_selftest.py
python examples/make_examples.py --verify
python examples/cut_idle.py --out out/cut-idle
python examples/showcase/beast/howl.py --scene
python tools/version.py check
```

`tests/ci_cases.py` runs two of the generated sheets in `examples/generated` (the boy and the blob) through the
generated-sheet route and changes kept features in chosen frames: erased or recoloured far (lost: must be found and
repaired), and recoloured a near tone, drawn a pixel lower or twice as wide (only redrawn: must pass). A change that
finds less, names a frame it should not, or repairs less fails it. `tests/whole_faces.py` brings the other three
sheets there down to game size and counts the face pixels that come out off the drawing: a face whole on the sheet
must stay whole. `tests/known_losses_ci.py` does the same as `ci_cases.py` for erased marks on six more generated
idles in `tests/sheets`, and `tests/accessory_losses.py` for a thin accessory (the fighter's headband knot) whose
colour is lost while its outline stays, `tests/piece_losses.py` for two sparkles apart from a wizard's figure, erased,
and `tests/band_losses.py` for the fighter's headband redrawn in the hair's or the face's colour. They pin
today's counts: one frame fewer found or repaired fails, and more is printed. When a change is meant to move those
numbers, update the pins at the top and say why in the changelog.

If you changed what the selftests draw, regenerate the examples and the README's pictures:

```bash
python examples/make_examples.py --docs
python examples/showcase/make_gallery.py      # the gallery in docs/img/gallery (not checked by CI)
```

## Versions

Every update to main raises the version (major.minor.patch). An update raises patch (0.1.0, 0.1.1, 0.1.2); raise
minor or major only for a larger step. Write the update's notes under `## [Unreleased]` at the top of
`CHANGELOG.md` as you work, then, before the commit:

```bash
python tools/version.py bump patch      # or minor, or major
```

It turns `[Unreleased]` into the new version's dated section and writes the number into
`.claude-plugin/plugin.json` and the README's badge. Claude Code gives installed users a new copy only when that
version changes, so commits pushed without a raise never reach them. CI fails a push or pull request whose files
changed while the version did not go up, or where the three disagree.

## Writing

The SKILL.md files are read by Claude as instructions, so write them as plain, direct guidance. Give the reason for
every rule ("hold small motions two frames, because single-frame 1-px moves read as shimmer"). Do not write "we
decided" or a history of reviews. Keep each SKILL.md under 500 lines and move long reference material into a file
beside it.
