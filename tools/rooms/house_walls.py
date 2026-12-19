"""Split the house's painted walls into separately swappable walls.

Each flat stretch of wall (coplanar faces that touch) of the house's finish
material gets its own material, named after where it is
("wall-f1-x+1085-42"), so the app can find the wall the player looks at and
swap just that one. The copy still uses the painted atlas, so nothing changes
until a wall is repainted.

A second UV map ("WorldUV", glTF TEXCOORD_1) holds real-world metres on every
wall, so finishes chosen in the app (wallpaper, tiles, ...) keep their true size.
"""

import mesh_ops

MIN_WALL_M2 = 0.3  # smaller pieces (reveals, slivers) keep the atlas look


def _plane_key(f, mesh_to_app):
    rot = mesh_to_app.to_3x3()
    n = (rot @ f.normal).normalized()
    if abs(n.z) > 0.3:
        return None  # floors, ceilings, slopes
    ax = 0 if abs(n.x) >= abs(n.y) else 1
    pts = [mesh_to_app @ v.co for v in f.verts]
    value_cm = round(sum(p[ax] for p in pts) / len(pts) * 100)
    return (ax, 1 if n[ax] > 0 else -1, value_cm)


def _components(faces):
    """Groups of faces connected through shared edges."""
    pool = set(faces)
    groups = []
    while pool:
        stack = [pool.pop()]
        group = []
        while stack:
            f = stack.pop()
            group.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in pool:
                        pool.remove(g)
                        stack.append(g)
        groups.append(group)
    return groups


TOUCH_M = 0.005  # pieces this close count as one wall


def _on_segment(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (a + ab * t - p).length < TOUCH_M


def _touching(groups, mesh_to_app):
    """Join coplanar pieces that touch without sharing an edge.

    Fusion often leaves pieces of one wall (e.g. the sawtooth triangles along a
    staircase) meeting another piece's edge mid-way: same wall, no shared edge.
    """
    info = []
    for g in groups:
        faces = set(g)
        verts = {v for f in g for v in f.verts}
        outline = [e for f in g for e in f.edges
                   if sum(1 for lf in e.link_faces if lf in faces) == 1]
        info.append(([mesh_to_app @ v.co for v in verts],
                     [(mesh_to_app @ e.verts[0].co, mesh_to_app @ e.verts[1].co) for e in outline]))

    parent = list(range(len(groups)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def touches(i, j):
        pts_i, edges_j = info[i][0], info[j][1]
        return any(_on_segment(p, a, b) for p in pts_i for a, b in edges_j)

    for i in range(len(groups)):
        for j in range(i + 1, len(groups)):
            if find(i) != find(j) and (touches(i, j) or touches(j, i)):
                parent[find(i)] = find(j)

    # (all faces, the piece the wall is named after: its largest original
    # piece, so names - and the app's saved choices - don't change when
    # stray pieces join)
    merged = {}
    for i, g in enumerate(groups):
        faces, main = merged.setdefault(find(i), ([], []))
        faces.extend(g)
        if sum(f.calc_area() for f in g) > sum(f.calc_area() for f in main):
            main[:] = g
    return list(merged.values())


def split_walls(bm, me, material, mesh_to_app):
    """Give every wall its own material and world-scale UVs. Returns the count."""
    source = next(m for m in me.materials if m and m.name == material)
    world_uv = bm.loops.layers.uv.get("WorldUV") or bm.loops.layers.uv.new("WorldUV")
    m_per_unit = mesh_to_app.to_scale().x

    planes = {}
    for f in bm.faces:
        if me.materials[f.material_index].name != material:
            continue
        key = _plane_key(f, mesh_to_app)
        if key:
            planes.setdefault(key, []).append(f)

    rot = mesh_to_app.to_3x3()
    count = 0
    for (ax, sign, value_cm), faces in sorted(planes.items()):
        for group, main in _touching(_components(faces), mesh_to_app):
            area = sum(f.calc_area() for f in group) * m_per_unit ** 2
            if area < MIN_WALL_M2:
                continue
            pts = [mesh_to_app @ v.co for f in main for v in f.verts]
            along = 1 - ax  # the horizontal axis lying in the wall
            centre_dm = round(sum(p[along] for p in pts) / len(pts) * 10)
            level = "f1" if min(p.z for p in pts) < 3.0 else "f2"
            name = f"wall-{level}-{'xy'[ax]}{'+' if sign > 0 else '-'}{abs(value_cm)}-{centre_dm}"

            mat = source.copy()
            mat.name = name
            me.materials.append(mat)
            slot = len(me.materials) - 1
            for f in group:
                f.material_index = slot
                coords = [(mesh_to_app @ v.co) * 100 for v in f.verts]  # cm
                mesh_ops.uv_face(f, world_uv, coords, (rot @ f.normal).normalized(),
                                 (0, 0, 0), (100, 100))  # 1 UV unit = 1 m
            count += 1
    print(f"[house] {count} walls made swappable")
    return count
