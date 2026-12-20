"""Mesh repair and UV helpers for the room shells (Blender bmesh).

All coordinates here are the object's local units (the Fusion exports use cm).
"""

import bmesh
from mathutils import Vector

AXES = {"x": 0, "y": 1, "z": 2}
EPS = 0.01  # 0.1 mm in cm units


def _inplane_axes(axis):
    a = AXES[axis]
    return [i for i in range(3) if i != a]


def _point_in_poly(pt, poly):
    """Even-odd test in 2D."""
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xc > x:
                inside = not inside
    return inside


def _faces_on_plane(bm, axis, value):
    a = AXES[axis]
    return [f for f in bm.faces if all(abs(v.co[a] - value) < EPS for v in f.verts)]


def rebuild_plane(bm, axis, value):
    """Replace all faces lying on a plane with a clean grid of quads.

    Fixes Fusion-style faces on that plane: sliver triangles, concave ngons with
    long diagonal edges, spike vertices and broken UVs. The grid uses the plane's
    own vertex coordinates, so every original outline is kept exactly.
    """
    a = AXES[axis]
    i, j = _inplane_axes(axis)
    faces = _faces_on_plane(bm, axis, value)
    if not faces:
        raise ValueError(f"no faces on plane {axis}={value}")

    normal = faces[0].normal.copy()
    material = faces[0].material_index
    polys = [[(v.co[i], v.co[j]) for v in f.verts] for f in faces]
    us = sorted({round(p[0], 4) for poly in polys for p in poly})
    vs = sorted({round(p[1], 4) for poly in polys for p in poly})

    bmesh.ops.delete(bm, geom=faces, context="FACES_ONLY")

    grid = {}

    def vert(u, v):
        key = (u, v)
        if key not in grid:
            co = Vector((0, 0, 0))
            co[a], co[i], co[j] = value, u, v
            grid[key] = bm.verts.new(co)
        return grid[key]

    new_faces = []
    for ui in range(len(us) - 1):
        for vi in range(len(vs) - 1):
            cu = (us[ui] + us[ui + 1]) / 2
            cv = (vs[vi] + vs[vi + 1]) / 2
            if not any(_point_in_poly((cu, cv), poly) for poly in polys):
                continue
            quad = [vert(us[ui], vs[vi]), vert(us[ui + 1], vs[vi]),
                    vert(us[ui + 1], vs[vi + 1]), vert(us[ui], vs[vi + 1])]
            f = bm.faces.new(quad)
            f.material_index = material
            f.normal_update()
            if f.normal.dot(normal) < 0:
                f.normal_flip()
            new_faces.append(f)

    # Edges/verts that only belonged to the deleted faces (old diagonals)
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=EPS)
    _fix_t_junctions(bm)
    return new_faces


def _fix_t_junctions(bm):
    """Split edges that have a vertex lying on them, so no hairline cracks show."""
    changed = True
    while changed:
        changed = False
        bm.verts.ensure_lookup_table()
        for e in list(bm.edges):
            a, b = e.verts[0].co, e.verts[1].co
            seg = b - a
            length_sq = seg.length_squared
            if length_sq < EPS * EPS:
                continue
            for v in bm.verts:
                if v in e.verts:
                    continue
                t = (v.co - a).dot(seg) / length_sq
                if t <= 1e-4 or t >= 1 - 1e-4:
                    continue
                if (a + seg * t - v.co).length > EPS:
                    continue
                _, new_v = bmesh.utils.edge_split(e, e.verts[0], t)
                bmesh.ops.pointmerge(bm, verts=[new_v, v], merge_co=v.co)
                changed = True
                break
            if changed:
                break


def recess(bm, axis, value, rect, depth):
    """Push the faces inside `rect` on a plane into the wall, making a niche.

    rect = ((u_min, u_max), (v_min, v_max)) in the plane's two other axes.
    depth is signed along `axis` (pointing into the wall).
    """
    a = AXES[axis]
    i, j = _inplane_axes(axis)
    (u0, u1), (v0, v1) = rect

    def inside(f):
        c = f.calc_center_median()
        return u0 - EPS < c[i] < u1 + EPS and v0 - EPS < c[j] < v1 + EPS

    faces = [f for f in _faces_on_plane(bm, axis, value) if inside(f)]
    if not faces:
        raise ValueError(f"no faces to recess on {axis}={value} in {rect}")

    res = bmesh.ops.extrude_face_region(bm, geom=faces)
    moved = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    offset = Vector((0, 0, 0))
    offset[a] = depth
    bmesh.ops.translate(bm, verts=moved, vec=offset)
    # extrude_face_region leaves the original faces in place (flipped),
    # which would close the niche's opening again
    bmesh.ops.delete(bm, geom=[f for f in faces if f.is_valid], context="FACES_ONLY")
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")

    # Side walls of the niche must face its inside (towards the room's side)
    center = Vector((0, 0, 0))
    center[a], center[i], center[j] = value + depth / 2, (u0 + u1) / 2, (v0 + v1) / 2
    for g in res["geom"]:
        if isinstance(g, bmesh.types.BMFace):
            g.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        on_side = abs(f.normal[a]) < 0.5 and min(v.co[a] for v in f.verts) > min(value, value + depth) - EPS \
            and max(v.co[a] for v in f.verts) < max(value, value + depth) + EPS \
            and u0 - EPS < c[i] < u1 + EPS and v0 - EPS < c[j] < v1 + EPS
        if on_side and f.normal.dot(center - c) < 0:
            f.normal_flip()


def add_quad(bm, corners, normal):
    """Fill a missing face between four existing (or new) corner points."""
    verts = []
    for co in corners:
        co = Vector(co)
        found = next((v for v in bm.verts if (v.co - co).length < EPS), None)
        verts.append(found or bm.verts.new(co))
    f = bm.faces.new(verts)
    f.normal_update()
    if f.normal.dot(Vector(normal)) < 0:
        f.normal_flip()
    return f


def move_plane(bm, axis, value, new_value):
    """Slide every vertex on a plane to a new position (e.g. thin a wall).

    Vertices on sloped faces (a roof-following top) stay on that slope.
    """
    a = AXES[axis]
    moved = [v for v in bm.verts if abs(v.co[a] - value) < EPS]
    slopes = {}
    for v in moved:
        for f in v.link_faces:
            n = f.normal
            if 0.2 < abs(n.z) < 0.98:
                slopes[v] = (f.verts[0].co.copy(), n.copy())
    for v in moved:
        v.co[a] = new_value
        if v in slopes:
            p0, n = slopes[v]
            v.co.z = p0.z - (n.x * (v.co.x - p0.x) + n.y * (v.co.y - p0.y)) / n.z
    bm.normal_update()


def world_uvs(bm, origin, repeat, plank_axis="x"):
    """Box-project UVs at real-world scale.

    origin: room corner (local units) where the tile grid starts, floor level.
    repeat: size (local units) of one texture repeat, so tiles keep their real size.
    plank_axis: on floors, which axis the texture's horizontal (u) runs along.
    """
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        uv_face(f, uv, [v.co for v in f.verts], f.normal, origin, repeat, plank_axis)


def uv_face(f, uv, coords, normal, origin, repeat, plank_axis="x", wall_joints=None):
    """UVs for one face from its vertex coords in room space (see world_uvs).

    coords/normal are given separately so faces of another mesh (the house)
    can be mapped onto the same room grid.
    """
    rw, rh = repeat
    ox, oy, oz = origin
    ax = max(range(3), key=lambda k: abs(normal[k]))
    # Move only the horizontal texture origin on the specified wall plane.
    if wall_joints and ax != 2:
        for (axis, plane), joint in wall_joints.items():
            if axis == "xy"[ax] and all(abs(p[ax] - plane) < 0.01 for p in coords):
                if ax == 0:
                    oy = joint
                else:
                    ox = joint
                break
    for loop, co in zip(f.loops, coords):
        x, y, z = co.x - ox, co.y - oy, co.z - oz
        if ax == 2:
            u, v = (x, y) if plank_axis == "x" else (y, x)
        elif ax == 0:
            u, v = y, z
        else:
            u, v = x, z
        loop[uv].uv = (u / rw, v / rh)


def report(bm, label):
    bad = [e for e in bm.edges if len(e.link_faces) == 0]
    slivers = [f for f in bm.faces if f.calc_area() < 1.0]
    print(f"[mesh] {label}: {len(bm.verts)} verts, {len(bm.faces)} faces, "
          f"{len(bad)} loose edges, {len(slivers)} sliver faces")
