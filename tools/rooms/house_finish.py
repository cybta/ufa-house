"""Lining up the room models with house.glb.

house.glb carries its own (painted-atlas) tile finish inside the wet rooms, and
some of the room shells' walls/floors sit exactly on those house surfaces
(z-fighting). This module:
  * loads the house's surfaces once, in app-world space,
  * removes room-shell faces that a house surface already covers,
  * cuts the house mesh at each room's boundary and retextures the house's
    floor and walls inside the room with the room's tile sets, on the same
    real-world grid as the room shell, then exports house-finished.glb.

"App world" = Blender Z-up coordinates of the three.js scene: three (x, y, z)
is Blender (x, -z, y), and a three.js Y rotation is a Blender Z rotation.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import house_edits
import house_walls
import mesh_ops

COPLANAR_M = 0.012  # house surface within 12 mm of a shell face covers it


def app_placement(position, rotation_y):
    """Matrix of a three.js group with this position and Y rotation."""
    x, y, z = position
    return Matrix.Translation((x, -z, y)) @ Matrix.Rotation(rotation_y, 4, "Z")


def _import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before]


def load_house_polys(path, placement, material):
    """Polygons of the house's finish material in app world: (verts, normal)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    polys = []
    for o in _import_glb(path):
        if o.type != "MESH":
            continue
        mw = placement @ o.matrix_world
        rot = mw.to_3x3()
        me = o.data
        for p in me.polygons:
            if me.materials[p.material_index].name != material:
                continue
            verts = [mw @ me.vertices[i].co for i in p.vertices]
            polys.append((verts, (rot @ p.normal).normalized()))
    print(f"[house] {len(polys)} finish polygons loaded")
    return polys


def _covered(points, normal, house_polys):
    """True when every point lies on a house polygon facing the same way."""
    ax = max(range(3), key=lambda k: abs(normal[k]))
    i, j = [k for k in range(3) if k != ax]
    for pt in points:
        hit = False
        for verts, hn in house_polys:
            if hn.dot(normal) < 0.99 or abs(verts[0][ax] - pt[ax]) > COPLANAR_M:
                continue
            poly2d = [(v[i], v[j]) for v in verts]
            if mesh_ops._point_in_poly((pt[i], pt[j]), poly2d):
                hit = True
                break
        if not hit:
            return False
    return True


def remove_covered_faces(bm, local_to_app, house_polys):
    """Delete shell faces that duplicate a house surface. Returns the count."""
    rot = local_to_app.to_3x3()
    doomed = []
    for f in bm.faces:
        n = (rot @ f.normal).normalized()
        c = local_to_app @ f.calc_center_median()
        corners = [local_to_app @ v.co for v in f.verts]
        # Centre plus points 85% of the way to each corner
        pts = [c] + [c.lerp(v, 0.85) for v in corners]
        if _covered(pts, n, house_polys):
            doomed.append(f)
            print(f"  covered: centre {tuple(round(x, 1) for x in f.calc_center_median())}"
                  f" normal {tuple(round(x, 2) for x in f.normal)}")
    bmesh.ops.delete(bm, geom=doomed, context="FACES_ONLY")
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS")
    return len(doomed)


def _bisect_box(bm, to_mesh, box):
    """Cut the mesh along the 6 planes of a room-local box."""
    rot = to_mesh.to_3x3()
    for ax in range(3):
        for value in box[ax]:
            co = Vector((0, 0, 0))
            co[ax] = value
            no = Vector((0, 0, 0))
            no[ax] = 1
            geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5,
                                   plane_co=to_mesh @ co, plane_no=(rot @ no).normalized())


def finish_house(src, dst, placement, material, rooms, tile_material, floors=None,
                 headers=()):
    """Retexture the house's finish inside each room and export it.

    rooms: list of dicts with local_to_app, box (room-local, cm), origin,
    repeat, floor/walls tile-set keys.
    tile_material(key) -> bpy material.
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = [o for o in _import_glb(src) if o.type == "MESH"]
    for o in objs:
        me = o.data
        if not any(m and m.name == material for m in me.materials):
            continue
        mesh_to_app = placement @ o.matrix_world
        bm = bmesh.new()
        bm.from_mesh(me)
        uv = bm.loops.layers.uv.active
        changed = 0
        for box in headers:
            centre = Vector([(a + b) / 2 for a, b in box])
            paint = _paint_uv_near(bm, me, uv, material, mesh_to_app, centre)
            house_edits.add_header(bm, me, material, mesh_to_app, box, paint)
            print(f"[house] header added over the opening at {tuple(round(c, 2) for c in centre)}")
        for room in rooms:
            app_to_local = room["local_to_app"].inverted()
            mesh_to_local = app_to_local @ mesh_to_app
            local_to_mesh = mesh_to_local.inverted()
            _bisect_box(bm, local_to_mesh, room["box"])

            slots = {}
            for key in (room["walls"], room["floor"]):
                mat = tile_material(key)
                if mat.name not in [m.name for m in me.materials if m]:
                    me.materials.append(mat)
                slots[key] = [m.name for m in me.materials].index(mat.name)

            rot = mesh_to_local.to_3x3()
            for box in room.get("doors", []):
                _bisect_box(bm, local_to_mesh, box)
            # Door reveals also tile their head (the soffit above the door)
            boxes = [(room["box"], False)] + [(b, True) for b in room.get("doors", [])]
            for box, tile_ceiling in boxes:
                changed += _retile_box(bm, me, uv, material, mesh_to_local, rot, box,
                                       tile_ceiling, room, slots)
        # Then every other indoor floor (the rooms above are already retiled)
        if floors:
            changed += _retile_floors(bm, me, uv, material, mesh_to_app, floors, tile_material)
        # Whatever painted wall is left becomes individually swappable in the app
        house_walls.split_walls(bm, me, material, mesh_to_app)
        bm.to_mesh(me)
        bm.free()
        # The atlas stays the primary UV map (TEXCOORD_0), WorldUV is TEXCOORD_1
        me.uv_layers.active_index = 0
        me.uv_layers[0].active_render = True
        print(f"[house] {o.name}: {changed} faces retiled")

    bpy.ops.export_scene.gltf(
        filepath=dst, export_format="GLB", export_yup=True, export_apply=True,
        export_cameras=False, export_lights=False,
        export_image_format="JPEG", export_jpeg_quality=92,
    )
    print(f"[house] exported {dst}")


def _retile_box(bm, me, uv, material, mesh_to_local, rot, box, tile_ceiling, room, slots):
    """Give the house's finish faces inside a room-local box the room's tiles."""
    (x0, x1), (y0, y1), (z0, z1) = box
    center = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    changed = 0
    for f in bm.faces:
        if me.materials[f.material_index].name != material:
            continue
        local = [mesh_to_local @ v.co for v in f.verts]
        if not all(x0 - 0.1 <= p.x <= x1 + 0.1 and y0 - 0.1 <= p.y <= y1 + 0.1
                   and z0 - 0.1 <= p.z <= z1 + 0.1 for p in local):
            continue
        n = (rot @ f.normal).normalized()
        c = sum(local, Vector()) / len(local)
        # Only surfaces facing into the box; room ceilings keep their paint
        if n.dot(center - c) <= 0 or (n.z < -0.3 and not tile_ceiling):
            continue
        is_floor = n.z > 0.9 and c.z < room["origin"][2] + 5
        key = room["floor"] if is_floor else room["walls"]
        f.material_index = slots[key]
        mesh_ops.uv_face(f, uv, local, n, room["origin"], room["repeat"],
                         room.get("plank_axis", "x"), room.get("wall_joints"))
        changed += 1
    return changed


def _retile_floors(bm, me, uv, material, mesh_to_app, spec, tile_material):
    """Plank the house's remaining floor faces inside its footprint.

    spec: key (tile set), box ((x0, x1), (y0, y1)) in app metres, levels
    (floor heights, m), origin (app cm), repeat (cm), plank_axis.
    Whole faces only (no cutting), so the entrance landing outside keeps its look.
    """
    mat = tile_material(spec["key"])
    if mat.name not in [m.name for m in me.materials if m]:
        me.materials.append(mat)
    slot = [m.name for m in me.materials].index(mat.name)
    rot = mesh_to_app.to_3x3()
    (x0, x1), (y0, y1) = spec["box"]
    changed = 0
    for f in bm.faces:
        if me.materials[f.material_index].name != material:
            continue
        n = (rot @ f.normal).normalized()
        if n.z < 0.9:
            continue
        pts = [mesh_to_app @ v.co for v in f.verts]
        if not all(x0 <= p.x <= x1 and y0 <= p.y <= y1 for p in pts):
            continue
        if not any(all(abs(p.z - level) < 0.01 for p in pts) for level in spec["levels"]):
            continue
        f.material_index = slot
        mesh_ops.uv_face(f, uv, [p * 100 for p in pts], n, spec["origin"], spec["repeat"],
                         spec.get("plank_axis", "x"))
        changed += 1
    stairs = spec.get("stairs")
    if stairs:
        changed += _retile_stairs(bm, me, uv, material, mesh_to_app, spec, stairs, slot)
    print(f"[house] {changed} floor and stair faces planked with {spec['key']}")
    return changed


def _atlas_sampler(me, material):
    """Look up the old painted atlas colour at a UV, to tell wood from paint."""
    import numpy as np

    mat = next(m for m in me.materials if m and m.name == material)
    img = next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)

    def sample(u, v):
        x = int((u % 1.0) * (w - 1))
        y = int((v % 1.0) * (h - 1))
        return px[y, x, :3]
    return sample


def _paint_uv_near(bm, me, uv, material, mesh_to_app, point):
    """Atlas UV of the plain wall paint closest to a point (for new faces)."""
    sample = _atlas_sampler(me, material)
    rot = mesh_to_app.to_3x3()
    best, best_d = (0.5, 0.5), float("inf")
    for f in bm.faces:
        if me.materials[f.material_index].name != material:
            continue
        if abs((rot @ f.normal).normalized().z) > 0.3:
            continue
        uvs = [l[uv].uv for l in f.loops]
        cu, cv = sum(t.x for t in uvs) / len(uvs), sum(t.y for t in uvs) / len(uvs)
        if _looks_wood(sample(cu, cv)):
            continue
        d = ((mesh_to_app @ f.calc_center_median()) - point).length
        if d < best_d:
            best, best_d = (cu, cv), d
    return best


def _looks_wood(rgb):
    r, g, b = rgb
    return r > g > b and r - b > 0.12  # warm brown/orange, not white or grey


def _retile_stairs(bm, me, uv, material, mesh_to_app, spec, stairs, slot):
    """Treads, landing, risers and the wood-painted stair sides inside the stair
    box; the (white) stairwell walls are left alone."""
    sample = _atlas_sampler(me, material)
    rot = mesh_to_app.to_3x3()
    (x0, x1), (y0, y1), (z0, z1) = stairs["box"]
    climb = stairs["climb_axis"]  # 0 = x, 1 = y: the direction you walk up

    def inside(pts):
        return all(x0 <= p.x <= x1 and y0 <= p.y <= y1 and z0 <= p.z <= z1 for p in pts)

    def on_wall(pts):
        return any(all(abs(p[ax] - val) < 0.02 for p in pts) for ax, val in stairs["walls"])

    def centre_uv(f):
        uvs = [l[uv].uv for l in f.loops]
        return (sum(t.x for t in uvs) / len(uvs), sum(t.y for t in uvs) / len(uvs))

    # Wall faces that the old atlas painted as wood (strips by the stairwell
    # window, under the landing) get the wall's own paint instead: every
    # corner mapped onto a white spot of the same wall in the atlas
    paint_uv = None
    wood_on_wall = []
    for f in bm.faces:
        if me.materials[f.material_index].name != material:
            continue
        pts = [mesh_to_app @ v.co for v in f.verts]
        if not (inside(pts) and on_wall(pts)):
            continue
        if _looks_wood(sample(*centre_uv(f))):
            wood_on_wall.append(f)
        elif paint_uv is None and f.calc_area() > 0:
            paint_uv = centre_uv(f)
    if paint_uv:
        for f in wood_on_wall:
            for loop in f.loops:
                loop[uv].uv = paint_uv
    print(f"[house] {len(wood_on_wall)} stairwell wall faces repainted")
    skip = set(wood_on_wall)

    changed = 0
    for f in bm.faces:
        if f in skip or me.materials[f.material_index].name != material:
            continue
        pts = [mesh_to_app @ v.co for v in f.verts]
        if not inside(pts) or on_wall(pts):
            continue
        n = (rot @ f.normal).normalized()
        height = max(p.z for p in pts) - min(p.z for p in pts)
        is_tread = n.z > 0.9
        is_riser = abs(n[climb]) > 0.9 and height <= stairs["max_riser"]
        if not (is_tread or is_riser):
            # Stair sides: painted as wood in the old atlas (read before re-UV)
            if n.z < -0.3 or not _looks_wood(sample(*centre_uv(f))):
                continue
        f.material_index = slot
        mesh_ops.uv_face(f, uv, [p * 100 for p in pts], n, spec["origin"], spec["repeat"],
                         stairs["plank_axis"])
        changed += 1
    return changed


def rotation_z(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")
