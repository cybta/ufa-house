"""Turn wallpaper product photos into seamless wall textures for the app.

Run with Blender (uses its numpy):
    blender -b --factory-startup --python tools/rooms/wall_textures.py

Source photos: ref/textures/walls/<article>.jpeg
Output:        public/textures/walls/<article>-color.jpg (+ -normal.jpg)
Then list them in src/pages/HouseScene/data/wallMaterials.ts.

Each output pixel is a weighted average of every copy of that spot in the
photo (copies = the pattern's repeat lattice), weighting copies by how far
they are from the photo's border. There are no hard seams anywhere, and a
pattern with a real repeat (e.g. half-drop) is rebuilt exactly.
"""

import os

import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "ref", "textures", "walls")
OUT = os.path.join(ROOT, "public", "textures", "walls")

# lattice: two repeat vectors in photo pixels (x, y). out: tile size (px).
# flatten: remove the photo's uneven lighting (plain papers only).
# relief: normal-map strength from the paper's weave (0 = none).
WALLPAPERS = [
    # Leaves, half-drop: repeats 546 px down, neighbouring strip 450 px
    # across and half a repeat lower (measured by self-correlation)
    {"file": "61040-03.jpeg", "lattice": ((0, 546), (450, 273)), "out": (900, 546),
     "flatten": False, "relief": 0.0},
    # Plain woven papers: any repeat works, 640 px leaves room to blend
    {"file": "89410916.jpeg", "lattice": ((640, 0), (0, 640)), "out": (640, 640),
     "flatten": True, "relief": 2.0},
    {"file": "89410917.jpeg", "lattice": ((640, 0), (0, 640)), "out": (640, 640),
     "flatten": True, "relief": 2.0},
    {"file": "89410925.jpeg", "lattice": ((640, 0), (0, 640)), "out": (640, 640),
     "flatten": True, "relief": 2.0},
    {"file": "89466197.jpeg", "lattice": ((640, 0), (0, 640)), "out": (640, 640),
     "flatten": True, "relief": 2.0},
]


def _load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    bpy.data.images.remove(img)
    return px


def _save(px, path, quality=92):
    h, w = px.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(px, 0, 1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "JPEG"
    img.save(filepath=path, quality=quality)
    bpy.data.images.remove(img)


def _blur(channel, sigma):
    """Gaussian blur through the FFT (wraps, fine for low-frequency light)."""
    h, w = channel.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    kernel = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(channel) * kernel))


def _flatten(px, sigma=60):
    """Divide out the photo's lighting gradient, keep the average colour."""
    out = np.empty_like(px)
    for c in range(3):
        light = _blur(px[:, :, c], sigma)
        out[:, :, c] = px[:, :, c] / np.maximum(light, 1e-3) * px[:, :, c].mean()
    return out


def _seamless(px, lattice, size):
    h, w = px.shape[:2]
    ow, oh = size
    (ax, ay), (bx, by) = lattice
    ys, xs = np.mgrid[0:oh, 0:ow].astype(np.float32)
    # Start from the photo's centre so the best copies come from there
    xs += (w - ow) / 2
    ys += (h - oh) / 2
    acc = np.zeros((oh, ow, 3), dtype=np.float64)
    wsum = np.zeros((oh, ow), dtype=np.float64)
    for n in range(-3, 4):
        for m in range(-3, 4):
            sx = xs + n * ax + m * bx
            sy = ys + n * ay + m * by
            inside = (sx >= 0) & (sx <= w - 1) & (sy >= 0) & (sy <= h - 1)
            if not inside.any():
                continue
            border = np.minimum(np.minimum(sx, w - 1 - sx), np.minimum(sy, h - 1 - sy))
            weight = np.where(inside, np.clip(border, 0, None) ** 2, 0)
            ix = np.clip(sx, 0, w - 1).astype(np.int32)
            iy = np.clip(sy, 0, h - 1).astype(np.int32)
            acc += px[iy, ix] * weight[:, :, None]
            wsum += weight
    return (acc / np.maximum(wsum, 1e-9)[:, :, None]).astype(np.float32)


def _normal(px, strength):
    """Weave relief from the colour's fine detail (OpenGL normal map)."""
    lum = px.mean(axis=2)
    detail = lum - _blur(lum, 3)
    gx = (np.roll(detail, -1, 1) - np.roll(detail, 1, 1)) * 0.5 * strength
    gy = (np.roll(detail, -1, 0) - np.roll(detail, 1, 0)) * 0.5 * strength
    n = np.stack([-gx, -gy, np.ones_like(gx)], axis=2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def main():
    os.makedirs(OUT, exist_ok=True)
    for paper in WALLPAPERS:
        name = os.path.splitext(paper["file"])[0]
        px = _load(os.path.join(SRC, paper["file"]))
        if paper["flatten"]:
            px = _flatten(px)
        tile = _seamless(px, paper["lattice"], paper["out"])
        _save(tile, os.path.join(OUT, f"{name}-color.jpg"))
        if paper["relief"] > 0:
            _save(_normal(tile, paper["relief"]), os.path.join(OUT, f"{name}-normal.jpg"), 95)
        print(f"[walls] {name}: {paper['out'][0]}x{paper['out'][1]}px")


main()
