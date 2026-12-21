"""Pose a pixel drawing cut by body_parts.py, at the drawing's resolution.

    python -I pose.py drawing.png out/fox_parts_manifest.json motion.json --out out --name fox
    python -I pose.py --selftest

motion.json (more in POSE.md):
    {"fps": 30, "loops": {"idle": {"frames": 20, "step": 2, "tracks": {
      "body": [[0, 0, 0, 0], [10, 0, -2, 0]],
      "tail": [[2, 0, 0, 6, "ease"], [12, 0, 0, -6, "ease"]]
    }}}}

Each key is [frame, dx, dy, clockwise degrees, optional easing to the next key].
The last key leads back to the first. Children inherit their parents' turns and
translations. Each loop gets a PNG strip, a matching flat part strip and a
transparent APNG. All loops also share a compact atlas. The manifest gives the
paths, atlas indices and one origin for all loops.
"""
import argparse
from bisect import bisect_right
from dataclasses import dataclass, field
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

import numpy as np
from PIL import Image


# Keep art and part strips together inside pixel_anim_check's 2048-frame / 8M-pixel input budget.
MAX_FRAMES, MAX_PIXELS = 1024, 4_000_000


def _number(v):
    return type(v) in (float, int) and -1_000_000 <= v <= 1_000_000


def _name(v):
    if not isinstance(v, str) or not v or v in (".", "..") or any(c in '/\\:<>"|?*' or ord(c) < 32 for c in v):
        raise ValueError(f"expected a file name, got {v!r}")
    return v


@dataclass
class Layer:
    """Visible pixels in drawing coordinates. Separate layers may overlap at joints."""
    pivot: tuple
    parent: str | None
    x: np.ndarray
    y: np.ndarray
    rgba: np.ndarray

    @classmethod
    def cut(cls, rgba, pivot, parent=None, mask=None):
        if not isinstance(pivot, (tuple, list)) or len(pivot) != 2 or not all(map(_number, pivot)):
            raise ValueError(f"invalid pivot {pivot!r}")
        y, x = np.nonzero(rgba[..., 3] if mask is None else mask & (rgba[..., 3] > 0))
        if not x.size:
            raise ValueError("empty layer: check the cut on the original drawing")
        return cls(tuple(map(round, pivot)), parent, x, y, rgba[y, x])


def read_cut(drawing, manifest):
    """Read both files from the same published cut. Label 0 is background, including an opaque key colour."""
    files = json.loads(manifest.read_text(encoding="utf-8"))

    def path(suffix):
        matches = [v for k, v in files.items() if k.endswith(suffix)] if isinstance(files, dict) else []
        if len(matches) != 1 or not isinstance(matches[0], str):
            raise ValueError(f"expected one {suffix} in the body_parts manifest")
        p = (manifest.parent / matches[0]).resolve()
        if not p.is_relative_to(manifest.parent.resolve()):
            raise ValueError(f"{suffix} outside the cut folder")
        return p

    parts = json.loads(path("_parts.json").read_text(encoding="utf-8"))
    with Image.open(drawing) as art, Image.open(path("_labels.png")) as im:
        if not isinstance(parts, dict) or list(art.size) != parts.get("size") or art.size != im.size:
            raise ValueError("the cut and drawing must have the same size")
        if art.width * art.height > MAX_PIXELS or im.mode not in ("L", "I", "I;16"):
            raise ValueError("expected a sprite and a single-channel label image")
        rgba, labels = np.asarray(art.convert("RGBA")), np.asarray(im)
    layers = {}
    ids = set()
    if not isinstance(parts.get("parts"), list):
        raise ValueError("expected a list of parts")
    for p in parts["parts"]:
        if not isinstance(p, dict) or not isinstance(p.get("name"), str) or type(p.get("label")) != int:
            raise ValueError("each part needs a name and an integer label")
        name, label = p["name"], p["label"]
        if not name or name in layers or label <= 0 or label in ids:
            raise ValueError(f"invalid or duplicate part {name!r} or label {label}")
        ids.add(label)
        layers[name] = Layer.cut(rgba, p.get("pivot"), p.get("parent"), labels == label)
    if set(np.unique(labels)) - {0} - ids:
        raise ValueError("label image contains an unknown part")
    return art.size, layers


def _track(keys, n, step):
    """Sample keys on a circular timeline, using exact keyed values even where the seam splits an interval."""
    if not isinstance(keys, list) or not keys:
        raise ValueError("a track needs at least one key")
    ticks = []
    for k in keys:
        if not isinstance(k, list) or len(k) not in (4, 5) or not all(map(_number, k[1:4])):
            raise ValueError(f"expected [frame, dx, dy, degrees, optional easing], got {k!r}")
        if type(k[0]) != int or not 0 <= k[0] < n or k[0] % step or ticks and k[0] <= ticks[-1]:
            raise ValueError(f"keys must increase on the step {step} grid within frames 0..{n - 1}")
        if len(k) == 5 and k[4] not in ("hold", "linear", "ease"):
            raise ValueError(f"unknown easing {k[4]!r}")
        ticks.append(k[0])
    for t in range(0, n, step):
        i = bisect_right(ticks, t) - 1
        a, b = keys[i], keys[(i + 1) % len(keys)]
        u = ((t - a[0]) % n) / ((b[0] - a[0]) % n or n)
        if len(a) == 5:
            if a[4] == "hold":
                u = 0
            elif a[4] == "ease":
                u = u * u * (3 - 2 * u)
        dx, dy, deg = (v + u * (w - v) for v, w in zip(a[1:4], b[1:4]))
        yield round(dx), round(dy), deg


def _turn(x, y, pivot, deg):
    """Exact quarter turns, then three integer shears as in the wolf rig. Each pass moves whole rows
    or columns, so even a 1-pixel mark survives once. Removing quarter turns keeps tan(angle/2) bounded."""
    px, py = pivot
    x, y = x - px, y - py
    quarters = round(deg / 90)
    for _ in range(quarters % 4):
        x, y = -y, x
    residual = math.radians(deg - 90 * quarters)
    if residual:
        a, b = -math.tan(residual / 2), math.sin(residual)
        x = x + np.rint(a * y).astype(int)
        y = y + np.rint(b * x).astype(int)
        x = x + np.rint(a * y).astype(int)
    return x + px, y + py


def _parents_first(layers):
    order = {}
    for name in layers:
        chain, p = [], name
        while p is not None:
            if not isinstance(p, str) or p not in layers or p in chain:
                raise ValueError(f"unknown or cyclic parent {p!r} for {name!r}")
            if p in order:
                break
            chain.append(p)
            p = layers[p].parent
        order.update(dict.fromkeys(reversed(chain)))
    return list(order)


@dataclass
class _Transform:
    pivot: tuple = (0, 0)
    dx: int = 0
    dy: int = 0
    deg: float = 0

    def place(self, x, y):
        if self.deg:
            x, y = _turn(x, y, self.pivot, self.deg)
        return x + self.dx, y + self.dy

    def child(self, pivot, dx, dy, deg):
        # Snap the joint to its parent's grid, then turn the original pixels just once. Repeatedly turning
        # a child's raster at each ancestor makes a long chain's tip boil. An unturned child shares the
        # exact shear grid of its parent, even when its own pivot is elsewhere.
        if not deg:
            x, y = self.pivot
            return _Transform((x - dx, y - dy), self.dx + dx, self.dy + dy, self.deg)
        x, y = pivot
        tx, ty = self.place(x + dx, y + dy)
        return _Transform(pivot, int(tx - x), int(ty - y), self.deg + deg)


@dataclass
class Animation:
    fps: float
    origin: tuple
    colours: dict
    rest: Image.Image
    loops: dict                 # name -> list of (art, part map) pairs, repeated holds share images
    contacts: dict = field(default_factory=dict)


def _lock_contacts(samples, intervals, step, label):
    """Freeze a planted part in world space. Half-open intervals may cross the loop seam."""
    n = len(samples) * step
    if not isinstance(intervals, list) or not intervals:
        raise ValueError(f"{label}: contacts need a list of [start, end] intervals")
    used = set()
    for pair in intervals:
        if (not isinstance(pair, list) or len(pair) != 2
                or any(type(t) != int or t % step for t in pair)
                or not 0 <= pair[0] < n or not 0 <= pair[1] <= n or pair[0] == pair[1]):
            raise ValueError(f"{label}: invalid contact {pair!r} on the step {step} grid")
        first, end = (t // step for t in pair)
        for i in range(first, end if end > first else end + len(samples)):
            k = i % len(samples)
            if k in used:
                raise ValueError(f"{label}: overlapping contacts")
            used.add(k)
            samples[k] = samples[first]


def _transforms(name, clip, layers, hierarchy, n, step):
    contacts, lag = clip.get("contacts", {}), clip.get("lag", {})
    for key, values in (("contacts", contacts), ("lag", lag)):
        if not isinstance(values, dict) or values.keys() - layers.keys():
            raise ValueError(f"{name}: {key} must map known parts to values")
    # Solve one part over the full cycle before its children. A delayed turn or a
    # contact across frame zero can then sample the end of the parent track.
    transforms = {None: [_Transform()] * (n // step)}
    for p in hierarchy:
        part = layers[p]
        parents = transforms[part.parent]
        delay = lag.get(p, 0)
        label = f"{name}, part {p!r}"
        if type(delay) != int or not 0 <= delay < n or delay % step or (delay and part.parent is None):
            raise ValueError(f"{label}: lag needs a parent and a frame offset on the step {step} grid")
        if p in clip["tracks"] or delay:
            try:
                keys = clip["tracks"].get(p, [[0, 0, 0, 0]])
                samples = []
                for i, (dx, dy, deg) in enumerate(_track(keys, n, step)):
                    parent = parents[i]
                    if delay:
                        deg += parents[i - delay // step].deg - parent.deg
                    samples.append(parent.child(part.pivot, dx, dy, deg))
            except ValueError as exc:
                raise ValueError(f"{label}: {exc}") from None
        else:
            samples = parents.copy()
        if p in contacts:
            _lock_contacts(samples, contacts[p], step, label)
        transforms[p] = samples
    return transforms


def bake(size, layers, motion):
    """Pose a cut or overlapping layers, keeping the original canvas and padding all sides that need it."""
    if not isinstance(motion, dict) or not isinstance(motion.get("loops"), dict) or not motion["loops"]:
        raise ValueError("give a motion object with named loops")
    unknown = motion.keys() - {"fps", "order", "loops"}
    if unknown:
        raise ValueError(f"unknown motion fields: {sorted(unknown)}")
    fps, order = motion.get("fps", 30), motion.get("order", list(layers))
    if not _number(fps) or not 1 <= fps <= 240:
        raise ValueError("fps must be between 1 and 240")
    if (not layers or not isinstance(order, list) or not all(isinstance(p, str) for p in order)
            or len(order) != len(layers) or set(order) != set(layers)):
        raise ValueError("order must list every part once, back to front")
    hierarchy = _parents_first(layers)
    colours = {p: f"#{(i * 0x9e3779) % 2**24:06x}" for i, p in enumerate(layers, 1)}
    swatches = {p: tuple(bytes.fromhex(c[1:])) + (255,) for p, c in colours.items()}
    left, top = 0, 0
    right, bottom = size
    pixels, count = sum(layer.x.size for layer in layers.values()), 0
    positions = {}
    for name, clip in motion["loops"].items():
        _name(name)
        if not isinstance(clip, dict) or not isinstance(clip.get("tracks"), dict):
            raise ValueError(f"{name}: expected a clip with tracks")
        unknown = clip.keys() - {"frames", "step", "tracks", "contacts", "lag"}
        if unknown:
            raise ValueError(f"{name}: unknown loop fields: {sorted(unknown)}")
        n, step, tracks = clip.get("frames"), clip.get("step", 1), clip["tracks"]
        if type(n) != int or type(step) != int or n < 1 or step < 1 or n % step:
            raise ValueError(f"{name}: frames and step must be positive integers, step must divide frames")
        count += n
        if count > MAX_FRAMES or count * max(pixels, right * bottom) > MAX_PIXELS or n / fps > 60:
            raise ValueError(f"{name}: too many frames or pixels, or longer than 60 seconds")
        if tracks.keys() - layers.keys():
            raise ValueError(f"{name}: unknown parts {sorted(tracks.keys() - layers.keys())}")
        transforms = _transforms(name, clip, layers, hierarchy, n, step)
        positions[name] = []
        for i in range(n // step):
            frame = {}
            for p in hierarchy:
                part = layers[p]
                x, y = transforms[p][i].place(part.x, part.y)
                frame[p] = x, y
                left, top = min(left, int(x.min()) - 1), min(top, int(y.min()) - 1)
                right, bottom = max(right, int(x.max()) + 2), max(bottom, int(y.max()) + 2)
            positions[name].append(frame)

    w, h = right - left, bottom - top
    if w * h * count > MAX_PIXELS:
        raise ValueError("motion leaves too large a canvas: check offsets and pivots")

    def paint(points):
        art = np.zeros((h, w, 4), dtype=np.uint8)
        parts = np.zeros_like(art)
        for p in order:
            x, y = points[p]
            where = y - top, x - left
            art[where] = layers[p].rgba
            parts[where] = swatches[p]
        return Image.fromarray(art), Image.fromarray(parts)

    rest, _ = paint({p: (layer.x, layer.y) for p, layer in layers.items()})
    loops = {}
    for name, poses in positions.items():
        step = motion["loops"][name].get("step", 1)
        loops[name] = []
        for points in poses:
            loops[name].extend([paint(points)] * step)
    contacts = {k: v["contacts"] for k, v in motion["loops"].items() if v.get("contacts")}
    return Animation(fps, (-left, -top), colours, rest, loops, contacts)


def _atlas(animation, data, folder):
    """Share identical art across holds and loops. Keep one tile index per tick, so the game's clock stays exact."""
    w, h = animation.rest.size
    ids, tiles = {}, []
    for name, frames in animation.loops.items():
        indices = []
        for art, _ in frames:
            pixels = art.tobytes()
            if pixels not in ids:
                ids[pixels] = len(tiles)
                tiles.append(art)
            indices.append(ids[pixels])
        data["loops"][name]["tiles"] = indices
    columns = min(len(tiles), math.ceil(math.sqrt(len(tiles) * h / w)))
    rows = math.ceil(len(tiles) / columns)
    atlas = Image.new("RGBA", (columns * w, rows * h))
    for index, tile in enumerate(tiles):
        atlas.paste(tile, ((index % columns) * w, (index // columns) * h))
    atlas.save(folder / "atlas.png")
    data["atlas"] = dict(file="atlas.png", columns=columns, rows=rows, count=len(tiles))


def _write(animation, folder):
    w, h = animation.rest.size
    animation.rest.save(folder / "rest.png")
    data = dict(size=[w, h], origin=animation.origin, fps=animation.fps, colours=animation.colours,
                rest="rest.png", loops={})
    for i, (name, frames) in enumerate(animation.loops.items()):
        prefix = f"{i:02d}_{name}"
        files = dict(strip=prefix + ".png", parts=prefix + "_parts.png", preview=prefix + ".apng")
        data["loops"][name] = dict(frames=len(frames), **files)
        if name in animation.contacts:
            data["loops"][name]["contacts"] = animation.contacts[name]
        for j, kind in enumerate(("strip", "parts")):
            strip = Image.new("RGBA", (w * len(frames), h))
            for t, pair in enumerate(frames):
                strip.paste(pair[j], (t * w, 0))
            strip.save(folder / files[kind])
        # Cumulative boundaries keep a 30 fps second at 1000 ms. A separate cover lets even one held
        # pose retain its delay when Pillow merges all identical frames into a single PNG image.
        images = [pair[0] for pair in frames]
        edges = [round(1000 * t / animation.fps) for t in range(len(images) + 1)]
        images[0].save(folder / files["preview"], format="PNG", save_all=True, default_image=True,
                       append_images=images, loop=0, duration=[b - a for a, b in zip(edges, edges[1:])])
    _atlas(animation, data, folder)
    return data


def publish(animation, out, name, sources=()):
    """Select a complete generation with a single manifest replacement, as body_parts does."""
    target = out / (_name(name) + "_pose_manifest.json")
    if target.is_symlink() or any(target.resolve() == p.resolve() for p in sources):
        raise ValueError("the manifest would replace an input or a link")
    out.mkdir(exist_ok=True, parents=True)
    stage = Path(tempfile.mkdtemp(prefix=".limberpix-drawing-", dir=out))
    try:
        data = _write(animation, stage)
        data["folder"] = stage.name
        pending = stage / "manifest.json"
        pending.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        for delay in (0.01, 0.02, 0.04, 0.08, 0.16, None):
            try:
                os.replace(pending, target)
                break
            except PermissionError as exc:
                if delay is None or getattr(exc, "winerror", None) not in (5, 32, 33):
                    raise
                time.sleep(delay)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return target


def main(argv):
    if argv == ["--selftest"]:
        try:
            import pose_selftest
        except ImportError:
            print("error: --selftest needs pose_selftest.py beside this file", file=sys.stderr)
            return 2
        return 0 if pose_selftest.run() else 1
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("motion", type=Path)
    parser.add_argument("--out", type=Path, default=Path("."))
    parser.add_argument("--name")
    args = parser.parse_args(argv)
    try:
        size, layers = read_cut(args.drawing, args.manifest)
        result = bake(size, layers, json.loads(args.motion.read_text(encoding="utf-8")))
        path = publish(result, args.out, args.name if args.name is not None else args.drawing.stem,
                       (args.drawing, args.manifest, args.motion))
        data = json.loads(path.read_text(encoding="utf-8"))
        print("manifest:", path)
        w, h = data["size"]
        print(f"frame: {w}x{h} at {data['fps']:g} fps, drawing origin {data['origin']}")
        print("atlas:", path.parent / data["folder"] / data["atlas"]["file"])
        for name, clip in data["loops"].items():
            print(f"{name}: {clip['frames']} frames")
            for key in ("strip", "parts", "preview"):
                print(f"  {key}:", path.parent / data["folder"] / clip[key])
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")     # a name the console's code page lacks is escaped, no crash
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main(sys.argv[1:]))
