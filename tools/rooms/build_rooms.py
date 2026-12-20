"""Rebuild the room models from their .blend files and export them as GLB.

Run with Blender (no UI):
    blender -b --factory-startup --python tools/rooms/build_rooms.py [-- room ...]

For each room it: opens the .blend, repairs the tiled shell meshes, recesses the
niches, drops shell faces that house.glb already covers, regenerates the tile
textures (tile_sets.py) and maps them at real-world scale, tunes the fixture
materials, saves a fixed copy of the .blend next to the original (the original
is never touched) and exports public/3dmodels/<room>.glb.

Then it retextures the house's own floor and walls inside those rooms with the
same tiles (house_finish.py) and writes public/3dmodels/house-finished.glb;
public/3dmodels/house.glb itself is only read.
"""

import math
import os
import shutil
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import house_finish  # noqa: E402
import mesh_ops  # noqa: E402
from tile_sets import OUT as TEX_OUT, ROOT, TILE_SETS  # noqa: E402
from tiles import generate  # noqa: E402

MODELS = os.path.join(ROOT, "ref", "Models")
PUBLIC = os.path.join(ROOT, "public", "3dmodels")

HOUSE_SRC = os.path.join(PUBLIC, "house.glb")
HOUSE_OUT = os.path.join(PUBLIC, "house-finished.glb")
# Must match fixedModels.ts ('house')
HOUSE_PLACEMENT = house_finish.app_placement((-7.5, 0, 4.5), math.pi / 2)
# The painted-atlas material of house.glb that carries the wet-room tiles
HOUSE_FINISH_MATERIAL = "Material.001"
# Openings in house.glb that should stop at door height (2.10 m) instead of
# running to the ceiling: (x, y, z) ranges in app-world metres
HOUSE_HEADERS = [
    # Hall -> living room: 1.20 m wide, 35 cm wall, floor 0.60, ceiling 3.40
    ((-7.85, -6.65), (-4.10, -3.75), (0.60 + 2.10, 3.40)),
]

# Lighter alternatives of the house floor, see FloorVariant.tsx
FLOOR_VARIANTS = ["house-wood-light"]

# Every other indoor floor gets the walnut planks. App-world metres
# (three.js x, -z): the house's footprint out to the outer wall faces, so
# floor-level door openings are included but the entrance landing is not
HOUSE_FLOORS = {
    "key": "house-wood",
    "box": ((-10.86, -3.79), (-9.21, 0.21)),
    "levels": (0.6, 3.6),  # ground floor, upstairs (stairs keep their look)
    "origin": (-1085.0, -885.0, 0.0),  # cm, an inside corner of the house
    "plank_axis": "x",  # along three.js x, like the old floor
    # Staircase between the floors: treads and risers, planks across each step
    "stairs": {"box": ((-10.86, -8.1), (-5.91, -4.09), (0.59, 3.59)),
               "climb_axis": 0, "max_riser": 0.25, "plank_axis": "y",
               # The outer wall with the stairwell window: plain wall, not stairs
               "walls": [(0, -10.85)]},
}

# Room shells: which object, how to repair it, which tile set on which faces.
# Coordinates are each object's local cm.
ROOMS = {
    "utility-room": {
        "blend": os.path.join(MODELS, "Utility Room F1", "utility-room.blend"),
        # Must match furnitureModels.ts ('utilityRoom')
        # Shifted (+2, 0, -3) cm from the first placement so its door lines up
        # with the house's door opening
        "placement": ((-5.535, 0.6, 7.42), math.pi / 2),
        # The new file is turned 180 degrees from the published model
        "root_rotation_z": 180,
        # Replaced by the walnut built-ins in furnitureModels.ts.
        "delete_objects": ["toilet cabinet left", "toilet cabinet right", "toilet shelf", "washing machine"],
        # House floor/walls inside this box (cm, in the frame object's space)
        # get the room's tiles; margins reach a few cm into the walls
        "house": {"frame": "shower cabinet", "box": ((-145, 145), (-146, 146), (-1, 281)),
                  # Door reveal of the house wall: jambs, head and threshold
                  # (measured at the shifted placement: 12 cm deep, 78 cm wide)
                  "doors": [((139.9, 152), (51.4, 129.6), (-1, 211))],
                  "origin": (-140.0, -141.5, 0.0), "floor": "f1-floor", "walls": "f1-wall"},
        "shells": [
            {
                "object": "shower cabinet",
                # Bath-end wall (sliver triangle, zero-area UVs) and the hidden
                # outer face of the door wall (spike vertex)
                "rebuild": [("x", 100.0), ("x", 150.0)],
                # Side of the boxed-in toilet frame, missing in the .blend
                "add_faces": [(((100, 18.5, 0), (140, 18.5, 0), (140, 18.5, 100), (100, 18.5, 100)),
                               (0, 1, 0))],
                "origin": (-140.0, -141.5, 0.0),
                "floor": "f1-floor",
                "walls": "f1-wall",
            },
            # Bath front panel: floor tiles on the floor's grid, so the grout
            # lines run on from the floor
            {"object": "Body4", "frame": "shower cabinet", "origin": (-140.0, -141.5, 0.0),
             "walls": "f1-floor"},
        ],
    },
    "bathroom-f2": {
        "blend": os.path.join(MODELS, "Bathroom F2", "bathroom.blend"),
        # Must match furnitureModels.ts ('bathroom-f2')
        "placement": ((-4.925, 3.6, 5.32), math.pi / 2),
        "root_rotation_z": 0,
        # 'walls 2' duplicates the house's own walls (exactly coplanar), as its
        # name says. 'base' is a 30 cm slab under the floor: its top is the
        # house floor, and its bottom showed through the utility room ceiling.
        # The oak vanity is loaded separately by furnitureModels.ts.
        "delete_objects": ["walls 2 needs to be deleted", "base", "sink", "sink cabinet"],
        # Walls run up to 2.80 m (3.28 m by the roof opening) under the sloped
        # ceiling; the ceiling itself is another material and keeps its paint
        "house": {"frame": "Body30", "box": ((-125, 125), (-82, 82), (-1, 330)),
                  "doors": [((38.9, 107.1), (77.4, 89.5), (-1, 211))],
                  # Room-local cm: (wall axis, plane) -> vertical grout coordinate.
                  "wall_joints": {
                      ("y", -77.5): 122.0,  # Vanity: start at the left corner.
                      ("x", -121.0): (-20.5 + 77.5) / 2,  # Shower back.
                  },
                  "origin": (-120.0, -77.5, 0.0), "floor": "f2-wood", "walls": "f2-wall"},
        "shells": [
            {
                "object": "Body32",
                # Shower partition: its shower face was split by long diagonals
                "rebuild": [("y", -12.5)],
                # 70 mm partition: the shower-side face moves, the tray already
                # runs underneath it
                "move": [("y", -12.5, -20.5)],
                # Centre the joint on the shower-facing 80 cm partition.
                "wall_joints": {("y", -20.5): (-120.0 - 40.0) / 2},
                "origin": (-120.0, -77.5, 0.0),
                "walls": "f2-wall",
            },
            # Shower tray: grey tiles like the walls
            {"object": "Body30", "origin": (-120.0, -77.5, 0.0), "floor": "f2-wall",
             "walls": "f2-wall"},
        ],
    },
}

# Fixture materials: realistic finishes (name -> principled settings)
FINISHES = {
    "ABS (White)": dict(roughness=0.12),             # glazed ceramic (toilet, sink)
    "ABS (White).001": dict(roughness=0.15),         # bathtub acrylic, washer enamel
    "ABS (White) (1).001": dict(roughness=0.35, metallic=0.85),  # black shower fittings
    "ABS (White) (1).003": dict(roughness=0.35, metallic=0.85),
    "Opaque(246,246,243)": dict(roughness=0.35),     # sockets, radiator
    "Opaque(133,133,127)": dict(roughness=0.4, metallic=0.6),
}
MIRROR_OBJECT = "mirror"


def tile_material(name, ts_key, textures, roughness):
    color_path, normal_path = textures[ts_key]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(color_path, check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    ntex = nt.nodes.new("ShaderNodeTexImage")
    ntex.image = bpy.data.images.load(normal_path, check_existing=True)
    ntex.image.colorspace_settings.name = "Non-Color"
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.0
    nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# Polished marble on the F1 walls, honed on its floor; matte concrete-look and
# satin wood-look porcelain upstairs and on the house floors
ROUGHNESS = {"f1-wall": 0.18, "f1-floor": 0.3, "f2-wall": 0.45, "f2-wood": 0.5,
             "house-wood": 0.45}


def local_to_app(cfg, obj):
    """Object-local coords -> app world, through the export root and placement."""
    pos, rot_y = cfg["placement"]
    return (house_finish.app_placement(pos, rot_y)
            @ house_finish.rotation_z(cfg["root_rotation_z"]) @ obj.matrix_world)


def build_shell(cfg, spec, textures, materials, house_polys):
    obj = bpy.data.objects[spec["object"]]
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)

    for axis, value in spec.get("rebuild", []):
        mesh_ops.rebuild_plane(bm, axis, value)
    for axis, value, rect, depth in spec.get("recess", []):
        mesh_ops.recess(bm, axis, value, rect, depth)
    for axis, value, new_value in spec.get("move", []):
        mesh_ops.move_plane(bm, axis, value, new_value)
    for corners, normal in spec.get("add_faces", []):
        mesh_ops.add_quad(bm, corners, normal)
    bm.normal_update()
    removed = house_finish.remove_covered_faces(bm, local_to_app(cfg, obj), house_polys)
    print(f"[mesh] {spec['object']}: {removed} faces already covered by the house, removed")

    # Floor faces (up-facing at floor level) get the floor set, the rest the walls
    floor_key, wall_key = spec.get("floor"), spec["walls"]
    keys = list(dict.fromkeys(k for k in (wall_key, floor_key) if k))
    slot_mats = []
    for k in keys:
        mname = f"tiles-{k}"
        if mname not in materials:
            materials[mname] = tile_material(mname, k, textures, ROUGHNESS[k])
        slot_mats.append(materials[mname])

    me.materials.clear()
    for m in slot_mats:
        me.materials.append(m)
    # Work in the room frame's coordinates (cm), so objects with their own
    # transform (e.g. the bath panel) still land on the room's tile grid
    frame = bpy.data.objects[spec.get("frame", spec["object"])]
    to_frame = frame.matrix_world.inverted() @ obj.matrix_world
    rot = to_frame.to_3x3()
    floor_z = spec["origin"][2]
    repeat = TILE_SETS[wall_key].repeat_cm
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        coords = [to_frame @ v.co for v in f.verts]
        n = (rot @ f.normal).normalized()
        is_floor = floor_key and n.z > 0.9 and all(abs(c.z - floor_z) < 0.5 for c in coords)
        if spec["object"] == "Body30":  # the tray's top sits 10 cm up
            is_floor = n.z > 0.9
        f.material_index = keys.index(floor_key) if is_floor else 0
        mesh_ops.uv_face(f, uv, coords, n, spec["origin"], repeat, spec.get("plank_axis", "x"),
                         spec.get("wall_joints"))
    for f in bm.faces:
        f.smooth = False
    mesh_ops.report(bm, spec["object"])
    bm.to_mesh(me)
    bm.free()
    me.update()


def tune_finishes():
    for name, settings in FINISHES.items():
        mat = bpy.data.materials.get(name)
        if not mat or not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            for key, val in settings.items():
                bsdf.inputs[key.capitalize()].default_value = val

    mirror = bpy.data.objects.get(MIRROR_OBJECT)
    if mirror:
        mat = bpy.data.materials.new("Mirror")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.95, 0.95, 0.95, 1)
        bsdf.inputs["Metallic"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.02
        mirror.data.materials.clear()
        mirror.data.materials.append(mat)


def add_root(rotation_deg, name):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.rotation_euler = (0, 0, math.radians(rotation_deg))
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o is root or o.parent is not None or o.type in {"CAMERA", "LIGHT"}:
            continue
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_world = root.matrix_world @ mw


def build_room(key, textures, house_polys):
    """Returns the room's house-retexturing spec (with its app transform)."""
    cfg = ROOMS[key]
    bpy.ops.wm.open_mainfile(filepath=cfg["blend"])
    # The shared rain shower is placed by furnitureModels.ts in both rooms.
    shower = bpy.data.objects.get("douche v3")
    if shower:
        for part in list(shower.children_recursive):
            bpy.data.objects.remove(part, do_unlink=True)
        bpy.data.objects.remove(shower, do_unlink=True)
    for name in cfg.get("delete_objects", []):
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    materials = {}
    for spec in cfg["shells"]:
        build_shell(cfg, spec, textures, materials, house_polys)
    tune_finishes()

    house = dict(cfg["house"])
    house["local_to_app"] = local_to_app(cfg, bpy.data.objects[house["frame"]])
    house["repeat"] = TILE_SETS[house["walls"]].repeat_cm

    fixed_blend = cfg["blend"].replace(".blend", "-fixed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=fixed_blend, copy=True)

    add_root(cfg["root_rotation_z"], key)
    out = os.path.join(PUBLIC, f"{key}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_cameras=False,
        export_lights=False,
        # JPEG keeps the GLBs small (the walnut PNG alone is 5 MB)
        export_image_format="JPEG",
        export_jpeg_quality=90,
        export_materials="EXPORT",
    )
    print(f"[room] {key}: {out} ({os.path.getsize(out) / 1e6:.1f} MB), fixed blend: {fixed_blend}")
    return house


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    rooms = argv or list(ROOMS)
    textures = {k: generate(ts, TEX_OUT) for k, ts in TILE_SETS.items()}
    # Runtime alternatives (colour only, the normal map is shared):
    # swapped in by the app's floor switch
    variants_dir = os.path.join(ROOT, "public", "textures", "floors")
    os.makedirs(variants_dir, exist_ok=True)
    for key in FLOOR_VARIANTS:
        shutil.copy(textures[key][0], os.path.join(variants_dir, f"{key}-color.jpg"))
    house_polys = house_finish.load_house_polys(HOUSE_SRC, HOUSE_PLACEMENT, HOUSE_FINISH_MATERIAL)
    house_rooms = [build_room(key, textures, house_polys) for key in rooms]

    cache = {}

    def house_tile(k):
        if k not in cache:
            cache[k] = tile_material(f"tiles-{k}", k, textures, ROUGHNESS[k])
        return cache[k]

    floors = dict(HOUSE_FLOORS, repeat=TILE_SETS["house-wood"].repeat_cm)
    house_finish.finish_house(HOUSE_SRC, HOUSE_OUT, HOUSE_PLACEMENT,
                              HOUSE_FINISH_MATERIAL, house_rooms, house_tile, floors,
                              HOUSE_HEADERS)


main()
