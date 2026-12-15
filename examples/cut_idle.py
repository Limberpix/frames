"""Cut a flat sprite with body_parts, then pose its exported masks and check the resulting idle."""
import argparse
import json
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "skills" / skill) for skill in ("pixel-animate", "pixel-anim-check")]
import body_parts
import pixel_anim_check
import pose

SIZE = (28, 22)
INK, EYE = "#1a1216", "#ffcc33"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "out" / "cut-idle")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    drawing, bones = out / "beacon.png", out / "beacon-marks.json"
    source = Image.new("RGBA", SIZE)
    pen = ImageDraw.Draw(source)
    pen.rounded_rectangle((5, 9, 22, 17), radius=2, fill="#5487b2", outline=INK)
    pen.rounded_rectangle((10, 3, 17, 11), radius=2, fill="#82adcb", outline=INK)
    pen.point((15, 6), fill=EYE)
    source.save(drawing)
    bones.write_text(json.dumps({
        "parts": {"body": {"bone": [[7, 13], [20, 13]]},
                  "head": {"parent": "body", "bone": [[14, 10], [14, 5]]}},
        "points": {"eye": [15, 6]},
    }, indent=2), encoding="utf-8")
    status = body_parts.main([str(drawing), str(bones), "--out", str(out)])
    if status:
        return status

    motion = out / "hover.json"
    motion.write_text(json.dumps({"fps": 30, "loops": {"idle": {"frames": 16, "step": 2, "tracks": {
        "body": [[0, 0, 0, 0], [4, 0, -2, 0], [12, 0, 2, 0]]
    }}}}, indent=2), encoding="utf-8")
    status = pose.main([str(drawing), str(out / "beacon_parts_manifest.json"), str(motion), "--out", str(out)])
    if status:
        return status
    data = json.loads((out / "beacon_pose_manifest.json").read_text(encoding="utf-8"))
    folder, files = out / data["folder"], data["loops"]["idle"]
    idle = out / "beacon_idle.png"
    shutil.copyfile(folder / files["strip"], idle)
    assert pixel_anim_check.load(idle, frame=data["size"][0]) == pixel_anim_check.load(
        folder / files["preview"], fps=data["fps"])
    return pixel_anim_check.main(["--loop", f"idle={idle}", "--frame", str(data["size"][0]), "--eye", EYE, "--flier",
                                  "--parts", f"idle={folder / files['parts']}", "--ref", str(folder / data["rest"]),
                                  "--motion", "--out", str(out), "--name", "beacon"])


if __name__ == "__main__":
    raise SystemExit(main())
