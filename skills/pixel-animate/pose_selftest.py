"""Small deterministic checks of the public pose workflow and its pixel and timing invariants."""
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageSequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pose


def run():
    # No key at zero. Both halves of a linear interval straddling the seam have equal slope.
    track = list(pose._track([[2, 0, 0, 0], [6, 4, 0, 90]], 8, 1))
    assert [x for x, _, _ in track] == [2, 1, 0, 1, 2, 3, 4, 3]
    keys = [[0, 0, 0, 0, "ease"], [8, 32, 0, 90, "hold"]]
    assert [x for x, _, _ in pose._track(keys, 12, 2)] == [0, 5, 16, 27, 32, 32]

    y, x = np.indices((8, 12))
    for angle in (-405, -90, 0, 22, 67, 90, 180, 270, 359, 720):
        u, v = pose._turn(x, y, (4, 2), angle)
        assert len(set(zip(u.flat, v.flat))) == x.size
        assert (u[2, 4], v[2, 4]) == (4, 2)
    # A child's pivot is on the parent's grid even as the child turns the opposite way.
    parent = pose._Transform().child((2, 3), 4, -2, 34)
    child = parent.child((8, 7), 1, -1, -34)
    assert child.place(8, 7) == parent.place(9, 6)
    assert child.place(9, 7) == (child.place(8, 7)[0] + 1, child.place(8, 7)[1])
    # A chain carried rigidly must give exactly the same pixels as a single raster.
    carried = parent.child((8, 7), 1, 0, 0).child((4, 3), 0, 1, 0)
    assert np.array_equal(carried.place(x, y), parent.place(x + 1, y + 1))

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # A cut's paint order need not be the joint order. A bright opaque background stays out.
        drawing = root / "lamp.png"
        im = Image.new("RGBA", (6, 5), "#ff00ff")
        red, amber = (171, 24, 48, 255), (255, 164, 13, 255)
        im.putpixel((2, 2), red)
        im.putpixel((4, 2), amber)
        im.save(drawing)
        labels = np.zeros((5, 6), np.uint16)
        labels[2, 2], labels[2, 4] = 7, 260
        Image.fromarray(labels).save(root / "mask.png")
        parts = [{"name": "tip", "parent": "arm", "pivot": [4, 2], "label": 260},
                 {"name": "arm", "pivot": [2, 2], "label": 7}]
        (root / "cut.json").write_text(json.dumps(dict(size=[6, 5], parts=parts)), encoding="utf-8")
        cut = root / "lamp_parts_manifest.json"
        cut.write_text(json.dumps({"lamp_labels.png": "mask.png", "lamp_parts.json": "cut.json"}), encoding="utf-8")
        size, layers = pose.read_cut(drawing, cut)
        score = {"order": ["arm", "tip"], "loops": {
            "idle": {"frames": 30, "step": 2, "tracks": {"arm": [[0, 0, 0, 0, "hold"], [12, 0, 0, 90, "hold"]]}},
            "reach": {"frames": 4, "tracks": {"arm": [[0, -5, -4, 0]]}},
            "fold": {"frames": 1, "tracks": {"tip": [[0, -2, 0, 0]]}},
            "rest": {"frames": 2, "tracks": {}}
        }}
        motion = root / "motion.json"
        motion.write_text(json.dumps(score), encoding="utf-8")
        args = [str(drawing), str(cut), str(motion), "--out", tmp]
        assert pose.main(args) == 0
        pointer = root / "lamp_pose_manifest.json"
        before = pointer.read_bytes()
        data = json.loads(before)
        folder = root / data["folder"]
        ox, oy = data["origin"]
        w, h = data["size"]
        assert (ox, oy) == (4, 3) and (w, h) == (10, 9)
        with Image.open(folder / "rest.png") as rest:
            assert rest.getpixel((ox, oy)) == (0, 0, 0, 0)
            assert rest.getpixel((ox + 2, oy + 2)) == red
            assert rest.getpixel((ox + 4, oy + 2)) == amber
        atlas = data["atlas"]
        assert atlas["count"] == 4
        assert data["loops"]["idle"]["tiles"] == [0] * 12 + [1] * 18
        assert data["loops"]["rest"]["tiles"] == [0, 0]
        with Image.open(folder / atlas["file"]) as source:
            assert source.size == (atlas["columns"] * w, atlas["rows"] * h)
            tiles = [source.crop((x, y, x + w, y + h)) for y in range(0, source.height, h)
                     for x in range(0, source.width, w)]
        for name, clip in data["loops"].items():
            n = clip["frames"]
            with Image.open(folder / clip["strip"]) as art, Image.open(folder / clip["parts"]) as mask:
                assert art.size == mask.size == (n * w, h)
                assert np.array_equal(np.asarray(art)[..., 3], np.asarray(mask)[..., 3])
                assert all(tiles[k].tobytes() == art.crop((i * w, 0, (i + 1) * w, h)).tobytes()
                           for i, k in enumerate(clip["tiles"]))
                if name == "idle":
                    assert art.getpixel((11 * w + ox + 4, oy + 2)) == amber
                    assert art.getpixel((12 * w + ox + 2, oy + 4)) == amber
                elif name == "reach":
                    assert art.getpixel((1, 1)) == red
                elif name == "fold":
                    assert art.getpixel((ox + 2, oy + 2)) == amber
                    assert mask.getpixel((ox + 2, oy + 2))[:3] == tuple(bytes.fromhex(data["colours"]["tip"][1:]))
            with Image.open(folder / clip["preview"]) as preview:
                assert preview.info["default_image"] and preview.info["loop"] == 0
                times = [im.info["duration"] for i, im in enumerate(ImageSequence.Iterator(preview)) if i]
                assert sum(times) == round(n * 1000 / data["fps"])
                if name == "idle":
                    assert times == [400, 600]

        # A planted child can hold across the seam and release to its moving parent.
        clip = {"frames": 8, "step": 2, "tracks": {"arm": [[0, 0, 0, 0], [4, 0, 0, 180]]},
                "contacts": {"tip": [[6, 2]]}}
        planted = pose.bake(size, layers, {"loops": {"walk": clip}})
        ox, oy = planted.origin
        for i, (x, y) in enumerate([(2, 4), (2, 4), (0, 2), (2, 4)]):
            assert planted.loops["walk"][i * 2][0].getpixel((ox + x, oy + y)) == amber
        path = pose.publish(planted, root, "walk")
        assert json.loads(path.read_bytes())["loops"]["walk"]["contacts"] == clip["contacts"]
        # Only the angle lags. The joint still rides today's parent, including across frame zero.
        lagged = pose._transforms("turn", {**clip, "contacts": {}, "lag": {"tip": 2}},
                                  layers, ["arm", "tip"], 8, 2)
        for i, tip in enumerate(lagged["tip"]):
            assert tip.place(4, 2) == lagged["arm"][i].place(4, 2)
            assert tip.deg == lagged["arm"][i - 1].deg

        for bad in ({"frames": True}, {"step": 4}, {"frames": 5000}, {"fps": 12}, {"tracks": {"missing": []}},
                    {"lag": {"tip": 1}}, {"lag": {"arm": 2}}, {"contacts": {"tip": [[2, 2]]}},
                    {"contacts": {"tip": [[28, 4], [2, 6]]}}, {"contacts": {"foot": [[0, 4]]}},
                    {"tracks": {"tip": [[1, 0, 0, 0]]}}, {"tracks": {"tip": [[0, 1, 0, 0], [0, 2, 0, 0]]}},
                    {"tracks": {"arm": [[0, 0, 0, float("nan")]]}}, {"tracks": {"arm": [[0, 100000, 0, 0]]}},
                    {"tracks": {"arm": [[0, 0, 0, 0, "typo"]]}}):
            try:
                pose.bake(size, layers, {"loops": {"bad": {**score["loops"]["idle"], **bad}}})
            except ValueError:
                continue
            raise AssertionError(f"bad motion accepted: {bad}")
        layers["arm"].parent = "tip"
        try:
            pose.bake(size, layers, score)
        except ValueError as exc:
            assert "cyclic" in str(exc)
        else:
            raise AssertionError("cyclic rig accepted")
        entries = set(root.iterdir())
        with redirect_stderr(StringIO()), patch.object(pose.os, "replace", side_effect=OSError("locked")):
            assert pose.main(args) == 2
        assert set(root.iterdir()) == entries and pointer.read_bytes() == before
        motion.write_text('{"loops":{"../escape":{"frames":1,"tracks":{}}}}', encoding="utf-8")
        with redirect_stderr(StringIO()):
            assert pose.main(args) == 2
        assert pointer.read_bytes() == before
    print("pose selftest: all hold")
    return True


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
