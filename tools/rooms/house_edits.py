"""Small fixes to the house's own geometry, applied while building.

house.glb (and its source .blend) are left untouched; the fixes go into
house-finished.glb. Coordinates are app-world metres (three.js x, -z, y).
"""

import bmesh
from mathutils import Vector


def add_header(bm, me, material, mesh_to_app, box, paint_uv):
    """Close the top of an opening down to a given height (a lintel/header).

    box: ((x0, x1), (y0, y1), (z0, z1)): the opening's width, the wall's
    thickness and the header's bottom/top. Only the three visible faces are
    built: both wall faces (they join the walls beside them, so a wallpaper
    runs across) and the underside.
    """
    to_mesh = mesh_to_app.inverted()
    (x0, x1), (y0, y1), (z0, z1) = box
    slot = [m.name if m else None for m in me.materials].index(material)
    uv = bm.loops.layers.uv.active

    def quad(corners, normal):
        verts = [bm.verts.new(to_mesh @ Vector(c)) for c in corners]
        f = bm.faces.new(verts)
        f.material_index = slot
        f.normal_update()
        want = (to_mesh.to_3x3() @ Vector(normal)).normalized()
        if f.normal.dot(want) < 0:
            f.normal_flip()
        for loop in f.loops:
            loop[uv].uv = paint_uv
        return f

    # Thickness runs along y here (the walls this is used for); faces point out
    quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0))
    quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0))
    quad([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1))
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
