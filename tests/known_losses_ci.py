#!/usr/bin/env python3
"""Known losses on six more generated idles, run by CI: tests/known_losses.py on each strip in tests/sheets, its
counts pinned, so a change that finds fewer erased marks, names a frame it should not, or repairs fewer fails.

The strips are three 8-frame idles of a painted 160 px wizard and three of a 48x64 fighter, each a sheet an image
model drew, brought onto the game grid by prepare_sheet.py (0.1.1) with the approved drawing. Each mark of frame 0
the keep check finds in most frames is erased in chosen frames (tests/known_losses.py says which); the counts are
over those cases.

    python -I tests/known_losses_ci.py [NAME ...]      # NAME: one strip, as fighter_idle_01; default all six

Pins per strip, today's counts: the erased frames due (a blink asks for none), of them named by keep, frames keep
names that were not erased (none), and erased frames that hold the mark again after repair_sheet.py. One fewer
found or repaired fails; more is printed, to raise the pin with it and say why in the changelog. lostmark alone (no
keep list) is printed, not pinned: it is not the route fix_sheet.py runs. A frame the repair was not asked to touch
must stay as it was. A fighter strip takes about half a minute, a wizard strip about six; CI runs each strip as a
job of its own.
Exit 0 when every pin holds, 1 when one does not.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import known_losses as kl  # noqa: E402

SHEETS = [  # strip, frame width, (erased frames due, named by keep, repaired)
    ("fighter_idle_01", 48, (19, 19, 19)),
    ("fighter_idle_02", 48, (21, 21, 21)),
    ("fighter_idle_03", 48, (32, 32, 31)),
    ("wizard_idle_01", 160, (35, 34, 28)),
    ("wizard_idle_02", 160, (35, 35, 30)),
    ("wizard_idle_03", 160, (29, 29, 22)),
]


def run(sheets=SHEETS, folder=os.path.join(HERE, "sheets")):
    errors, total = [], [0, 0, 0]
    for name, fw, (pin_due, pin_found, pin_repaired) in sheets:
        start = time.time()
        got = kl.measure(os.path.join(folder, name + ".png"), fw, say=lambda *_: None)
        (found, extra, missed), (held, erased) = got["keep"], got["repair"]
        due = found + missed
        print(f"{name}: keep {found} of {due}, {extra} extra; repaired {held} of {erased}; "
              f"lostmark alone {got['vote'][0]} of {sum(got['vote'][::2])} ({time.time() - start:.0f} s)")
        for what, have, pin in (("frames due", due, pin_due), ("erased frames named by keep", found, pin_found),
                                ("erased frames repaired", held, pin_repaired)):
            if what == "frames due" and have != pin:
                errors.append(f"{name}: {have} {what}, pinned {pin} (the marks or the frames chosen changed)")
            elif have < pin:
                errors.append(f"{name}: {have} {what}, pinned {pin}")
            elif have > pin:
                print(f"{name}: {have} {what}, more than the pinned {pin}: raise the pin")
        if extra:
            errors.append(f"{name}: keep named {extra} frames that were not erased")
        if not got["untouched"]:
            errors.append(f"{name}: the repair changed a frame it was not asked to touch")
        total = [total[0] + due, total[1] + found, total[2] + held]
    if len(sheets) > 1:
        print(f"all {len(sheets)}: keep {total[1]} of {total[0]}, repaired {total[2]} of {total[0]}")
    return errors


def main(names=None):
    names = sys.argv[1:] if names is None else names
    unknown = sorted(set(names) - {s[0] for s in SHEETS})
    if unknown:
        print(f"known_losses_ci: no strip named {', '.join(unknown)}")
        return 2
    errors = run([s for s in SHEETS if not names or s[0] in names])
    for e in errors:
        print("FAIL", e)
    print("known_losses_ci:", "all hold" if not errors else f"{len(errors)} failed")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
