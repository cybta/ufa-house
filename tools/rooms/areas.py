"""Measure wall and floor areas of the finished house (bathrooms excluded).

Run with Blender:
    blender -b --factory-startup --python tools/rooms/areas.py

Reads public/3dmodels/house-finished.glb (build it first with build_rooms.py)
and prints a Markdown table. Areas are net: door and window openings are
holes in the model, so they are not counted.

  * Walls: the app's swappable walls ("wall-..." materials). The utility room
    and bathroom walls are tiled and not part of these. Split into interior
    and exterior by whether a wall lies on the outside face of the outer walls.
  * Floors: the walnut planks ("tiles-house-wood"), per floor, stairs apart.
    The two bathrooms have their own tiles and are not included.
"""

import math
import os

import bpy
from mathutils import Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GLB = os.path.join(ROOT, "public", "3dmodels", "house-finished.glb")
# Must match fixedModels.ts ('house'): app-world metres, Blender Z-up
PLACEMENT = Matrix.Translation((-7.5, -4.5, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
# Inside faces of the outer walls (app-world x, y); anything beyond is facade
INSIDE = ((-10.86, -4.14), (-8.86, -0.14))
FLOOR_LEVELS = {"Ground floor": 0.6, "Upper floor": 3.6}


def _polys():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        mw = PLACEMENT @ o.matrix_world
        rot = mw.to_3x3()
        me = o.data
        for p in me.polygons:
            mat = me.materials[p.material_index]
            pts = [mw @ me.vertices[i].co for i in p.vertices]
            # Area in world space (the GLB nodes are scaled)
            area = sum(((pts[0] - pts[i]).cross(pts[0] - pts[i + 1])).length / 2
                       for i in range(1, len(pts) - 1))
            yield mat.name if mat else "", pts, (rot @ p.normal).normalized(), area


def _is_exterior(pts, n):
    (x0, x1), (y0, y1) = INSIDE
    ax = 0 if abs(n.x) >= abs(n.y) else 1
    value = sum(p[ax] for p in pts) / len(pts)
    lo, hi = (x0, x1) if ax == 0 else (y0, y1)
    return value < lo or value > hi


def main():
    walls = {}  # (level, interior?) -> m2
    floors = {}
    for name, pts, n, area in _polys():
        z = min(p.z for p in pts)
        level = "Ground floor" if z < 3.0 else "Upper floor"
        if name.startswith("wall-"):
            key = ("Exterior facade" if _is_exterior(pts, n) else level)
            walls[key] = walls.get(key, 0) + area
        elif name == "Material.001" and abs(n.z) < 0.3 and not _is_exterior(pts, n):
            # Painted pieces too small to be a wall: door/window reveals etc.
            walls["Reveals"] = walls.get("Reveals", 0) + area
        elif name == "tiles-house-wood":
            where = next((lvl for lvl, h in FLOOR_LEVELS.items()
                          if n.z > 0.9 and all(abs(p.z - h) < 0.01 for p in pts)), "Stairs")
            floors[where] = floors.get(where, 0) + area

    def row(label, value):
        return f"| {label} | {value:.1f} m² |"

    interior = sum(walls.get(lvl, 0) for lvl in FLOOR_LEVELS)
    lines = ["| Walls (net, bathrooms excluded) | Area |", "|---|---|"]
    for lvl in FLOOR_LEVELS:
        lines.append(row(f"{lvl} walls", walls.get(lvl, 0)))
    lines.append(row("**Interior walls total**", interior))
    lines.append(row("Door/window reveals (inside)", walls.get("Reveals", 0)))
    lines.append(row("Exterior facade", walls.get("Exterior facade", 0)))
    lines += ["", "| Floors (walnut planks, bathrooms excluded) | Area |", "|---|---|"]
    for lvl in FLOOR_LEVELS:
        lines.append(row(lvl, floors.get(lvl, 0)))
    lines.append(row("**Floors total**", sum(floors.get(lvl, 0) for lvl in FLOOR_LEVELS)))
    lines.append(row("Stairs (treads, risers, sides)", floors.get("Stairs", 0)))
    print("AREAS\n" + "\n".join(lines))


main()
