"""The tile sets used by the rooms: which photos, real tile sizes, grout."""

import glob
import os

from tiles import TileSet

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX = os.path.join(ROOT, "ref", "textures")
OUT = os.path.join(ROOT, "ref", "textures", "generated")


def _photos(*parts):
    return sorted(glob.glob(os.path.join(TEX, *parts)))


TILE_SETS = {
    # Utility room (F1): light marble 60x60 on the walls
    "f1-wall": TileSet(
        "f1-wall",
        _photos("F1", "Wall", "new", "*.webp"),
        60, 60, cols=3, rows=3,
        grout_mm=2.0, grout_shade=0.86, seed=11,
    ),
    # Utility room (F1): beige veined marble 60x60 on the floor
    "f1-floor": TileSet(
        "f1-floor",
        _photos("F1", "floor", "*.webp"),
        60, 60, cols=3, rows=3,
        grout_mm=2.5, grout_shade=0.80, seed=12,
    ),
    # Bathroom (F2): grey concrete-look 60x60 on the walls
    "f2-wall": TileSet(
        "f2-wall",
        _photos("F2", "walls", "*.jpg"),
        60, 60, cols=3, rows=3,
        grout_mm=2.0, grout_shade=0.85, relief=1.5, seed=21,
    ),
    # Bathroom (F2): oak-look porcelain planks 20x60, running bond
    "f2-wood": TileSet(
        "f2-wood",
        _photos("F2", "floor", "*.webp"),
        60, 20, cols=3, rows=9,
        grout_mm=2.0, grout_shade=0.72, stagger=True,
        rotations=(0, 180), relief=3.0, seed=22, crop=0.97,
    ),
    # Rest of the house: walnut-look planks 20x130, random running bond
    "house-wood": TileSet(
        "house-wood",
        _photos("wood-tiles", "*.png"),
        130, 20, cols=2, rows=13,
        grout_mm=2.0, grout_shade=0.72, stagger=True,
        rotations=(0, 180), relief=3.0, seed=31, crop=0.98,
    ),
    # Lighter alternative of the house floor: same photos, seed and layout,
    # toned lighter. Swapped in at runtime (public/textures/floors)
    "house-wood-light": TileSet(
        "house-wood-light",
        _photos("wood-tiles", "*.png"),
        130, 20, cols=2, rows=13,
        grout_mm=2.0, grout_shade=0.72, stagger=True,
        rotations=(0, 180), relief=3.0, seed=31, crop=0.98,
        tone={"gamma": 0.62, "gain": 1.05, "saturation": 1.08}, normal=False,
    ),
}
