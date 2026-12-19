"""Seamless tile texture generator (runs inside Blender's Python, uses numpy).

Builds a repeating color texture plus a matching OpenGL normal map from real tile
photos: each tile gets its own photo (random pick, rotation, slight batch shade
variation), separated by thin grout lines that wrap seamlessly at the edges.
The normal map carries the grout grooves, the tiles' micro-bevel and, optionally,
a little surface relief taken from the photo (wood grain, concrete).
"""

import os
import random

import bpy
import numpy as np


class TileSet:
    def __init__(
        self,
        name,
        photos,
        tile_w_cm,
        tile_h_cm,
        cols,
        rows,
        size_px=2048,
        grout_mm=2.0,
        grout_shade=0.80,
        stagger=False,
        rotations=(0, 90, 180, 270),
        relief=0.0,
        seed=1,
        crop=0.92,
        tone=None,
        normal=True,
    ):
        self.name = name
        self.photos = photos
        self.tile_w_cm = tile_w_cm
        self.tile_h_cm = tile_h_cm
        self.cols = cols
        self.rows = rows
        self.size_px = size_px
        self.grout_mm = grout_mm
        # Grout color = average tile color * shade (and slightly desaturated)
        self.grout_shade = grout_shade
        # Running bond for planks: each row is offset by a random third of a plank
        self.stagger = stagger
        self.rotations = rotations
        # Strength of the photo-derived surface relief in the normal map
        self.relief = relief
        self.seed = seed
        # Center crop of each photo, trims watermarks and photographed borders
        self.crop = crop
        # Optional recolour of the tiles (before grout): dict(gamma, gain,
        # saturation). gamma < 1 lifts the darks while keeping the grain.
        # A toned twin with the same photos and seed keeps the exact layout.
        self.tone = tone
        # Twins reuse their original's normal map, so they can skip it
        self.normal = normal

    @property
    def repeat_cm(self):
        """Real-world size covered by one repeat of the texture (width, height)."""
        return (self.cols * self.tile_w_cm, self.rows * self.tile_h_cm)


def _load_photo(path, w, h, rotation, crop):
    """Load a photo as an (h, w, 3) sRGB float array, cropped and resized."""
    img = bpy.data.images.load(path, check_existing=False)
    pw, ph = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(ph, pw, 4)[:, :, :3]
    bpy.data.images.remove(img)

    # 90/270 rotations swap the axes, so crop for the rotated aspect
    tw, th = (h, w) if rotation in (90, 270) else (w, h)
    target = tw / th
    cw, ch = pw * crop, ph * crop
    if cw / ch > target:
        cw = ch * target
    else:
        ch = cw / target
    x0, y0 = int((pw - cw) / 2), int((ph - ch) / 2)
    px = px[y0 : y0 + int(ch), x0 : x0 + int(cw)]

    px = np.rot90(px, k=rotation // 90)
    return _resize(px, w, h)


def _resize(px, w, h):
    """Resize through a temporary Blender image (bilinear/box resampling)."""
    sh, sw = px.shape[:2]
    tmp = bpy.data.images.new("_tile_tmp", sw, sh, alpha=True, float_buffer=True)
    rgba = np.ones((sh, sw, 4), dtype=np.float32)
    rgba[:, :, :3] = px
    tmp.pixels.foreach_set(rgba.ravel())
    tmp.scale(w, h)
    out = np.array(tmp.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    bpy.data.images.remove(tmp)
    return out


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _save(px, path, fmt, quality=92):
    h, w = px.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(px, 0, 1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = fmt
    scene = bpy.context.scene
    scene.render.image_settings.quality = quality
    if fmt == "JPEG":
        img.save(filepath=path, quality=quality)
    else:
        img.save(filepath=path)
    bpy.data.images.remove(img)


def generate(ts, out_dir):
    """Render one TileSet. Returns (color_path, normal_path)."""
    rng = random.Random(ts.seed)
    W = ts.size_px
    rep_w, rep_h = ts.repeat_cm
    ppcm = W / rep_w
    H = int(round(rep_h * ppcm))
    tw = W / ts.cols
    th = H / ts.rows

    color = np.zeros((H, W, 3), dtype=np.float32)
    # Distance (px) from each pixel to the nearest tile edge
    dist = np.zeros((H, W), dtype=np.float32)

    xs = np.arange(W, dtype=np.float32) + 0.5
    offsets = []
    for r in range(ts.rows):
        if ts.stagger:
            prev = offsets[-1] if offsets else None
            choices = [k for k in (0, 1, 2) if k != prev] or [0]
            offsets.append(rng.choice(choices))
        else:
            offsets.append(0)

    for r in range(ts.rows):
        y0, y1 = int(round(r * th)), int(round((r + 1) * th))
        rh = y1 - y0
        off = offsets[r] * tw / 3.0
        tile_px_w = int(round(tw))
        for c in range(ts.cols):
            rot = rng.choice(ts.rotations)
            photo = _load_photo(rng.choice(ts.photos), tile_px_w, rh, rot, ts.crop)
            photo = photo * rng.uniform(0.965, 1.035)
            x_start = int(round(c * tw + off))
            cols_idx = (np.arange(tile_px_w) + x_start) % W
            color[y0:y1][:, cols_idx] = photo

        lx = (xs - off) % tw
        dx = np.minimum(lx, tw - lx)
        ys = np.arange(rh, dtype=np.float32) + 0.5
        dy = np.minimum(ys, rh - ys)
        dist[y0:y1] = np.minimum(dx[None, :], dy[:, None])

    if ts.tone:
        t = ts.tone
        color = np.clip(color, 0, 1) ** t.get("gamma", 1.0) * t.get("gain", 1.0)
        grey_px = color.mean(axis=2, keepdims=True)
        color = grey_px + (color - grey_px) * t.get("saturation", 1.0)

    # --- Grout -------------------------------------------------------------
    half_grout = ts.grout_mm / 10.0 * ppcm / 2.0
    mean = color.reshape(-1, 3).mean(axis=0)
    grey = mean.mean()
    grout_col = (mean * 0.7 + grey * 0.3) * ts.grout_shade
    tile_mask = _smoothstep(half_grout - 0.5, half_grout + 0.5, dist)

    # Rectified tiles have a tiny bevel: slight darkening right at the edge
    bevel_px = max(1.0, 0.08 * ppcm)
    edge_shade = 0.93 + 0.07 * _smoothstep(half_grout, half_grout + bevel_px, dist)
    color = color * (tile_mask * edge_shade)[:, :, None] + grout_col * (1 - tile_mask)[:, :, None]

    # --- Normal map --------------------------------------------------------
    # Height: tile surface 1, grout 0, with a smooth bevel between
    height = _smoothstep(half_grout - 0.5, half_grout + bevel_px, dist)
    if ts.relief > 0:
        lum = color.mean(axis=2)
        blur = (np.roll(lum, 2, 0) + np.roll(lum, -2, 0) + np.roll(lum, 2, 1) + np.roll(lum, -2, 1)) / 4
        height = height + (lum - blur) * ts.relief * tile_mask

    depth_px = 0.15 * ppcm  # ~1.5 mm groove
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * depth_px
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * depth_px
    n = np.stack([-gx, -gy, np.ones_like(gx)], axis=2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    normal = n * 0.5 + 0.5

    os.makedirs(out_dir, exist_ok=True)
    color_path = os.path.join(out_dir, f"{ts.name}-color.jpg")
    # Flat grout-only normals compress to ~60 KB as PNG; with photo relief a
    # PNG gets ~8 MB, so those go to high-quality JPEG instead
    normal_ext, normal_fmt = ("jpg", "JPEG") if ts.relief > 0 else ("png", "PNG")
    normal_path = os.path.join(out_dir, f"{ts.name}-normal.{normal_ext}")
    _save(color, color_path, "JPEG")
    if ts.normal:
        _save(normal, normal_path, normal_fmt, quality=95)
    print(f"[tiles] {ts.name}: {W}x{H}px, repeat {rep_w}x{rep_h}cm, grout {ts.grout_mm}mm")
    return color_path, normal_path
