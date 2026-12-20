"""Blender 4.4: blender -b --factory-startup -P tools/furniture/stair_railing.py"""
from pathlib import Path
from math import hypot
from random import Random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'ref/Models/Stairs/stair-railing.blend'
OUTPUT = ROOT / 'public/3dmodels/stair-railing.glb'
SOURCE.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.context.scene.unit_settings.system = 'METRIC'
rng = Random(31)

oak = bpy.data.materials.new('Satin oak')
oak.use_nodes = True
tree = oak.node_tree
bsdf = tree.nodes.get('Principled BSDF')
bsdf.inputs['Roughness'].default_value = .38
tex = tree.nodes.new('ShaderNodeTexImage')
tex.location = (-540, 300)
tex.image = bpy.data.images.load(str(ROOT / 'ref/Models/Office/oak.jpg'))
tex.image.pack()
tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])

POST = .040
WIDTH = .060
THICK = .030
HEIGHT = .900
SCREEN_HEIGHT = 2.100 + .150  # Only the straight upstairs section.
RUN = .229
# Blender world axes correspond to Three.js (x, -z, y).
TURN = -5.0
OFFSET = .052
CORNER = -8.100
FLOOR = 3.600
LANDING = 1.878
UPPER_RISE = (FLOOR - 2.091) / 7
# Extend both slopes to their intersection so the return can be level.
JOINT = -9.755 - (.213 * (RUN - .060)) / (.213 + UPPER_RISE)


def board(name, ends, grain, radius):
    """Two four-corner sections allow plumb and angled cuts at the joints."""
    mesh = bpy.data.meshes.new(name)
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
    for i in range(4):
        j = (i + 1) % 4
        faces.append((i, j, j + 4, i + 4))
    mesh.from_pydata(ends, [], faces)
    mesh.update()
    mesh.materials.append(oak)
    # Map the long axis along the oak grain, with distinct cuts for each board.
    uv = mesh.uv_layers.new()
    u, v = rng.random(), rng.random()
    axis = Vector(grain).normalized()
    for face in mesh.polygons:
        across = face.normal.cross(axis)
        along = axis
        if across.length < .01:
            along = face.normal.orthogonal().normalized()
            across = face.normal.cross(along)
        for i in face.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co - mesh.vertices[0].co
            uv.data[i].uv = (u + p.dot(along) / 1.8, v + p.dot(across.normalized()) / .9)
        face.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bevel = obj.modifiers.new('Soft edges', 'BEVEL')
    bevel.width = radius
    bevel.segments = 4 if radius > .002 else 2
    bevel.harden_normals = True
    obj.modifiers.new('Flat faces', 'WEIGHTED_NORMAL')


def square(half):
    return [(-half, -half), (half, -half), (half, half), (-half, half)]


def upright(name, x, y, base, top, slope=0):
    # Cut the post head parallel to the underside of the grip.
    ends = [(x + dx, y + dy, z + dx * pitch)
            for z, pitch in [(base, 0), (top, slope)] for dx, dy in square(POST / 2)]
    board(name, ends, (0, 0, 1), .0015)


def section(x, y, top, depth):
    return [(x, y + dy, top + dz)
            for dy, dz in [(-WIDTH/2, -depth), (WIDTH/2, -depth), (WIDTH/2, 0), (-WIDTH/2, 0)]]


def flight(name, start, y, levels, rise, direction):
    slope = direction * rise / RUN
    depth = THICK * hypot(1, slope)
    def height(x):
        return levels[0] + HEIGHT + slope * (x - start)
    for i, base in enumerate(levels):
        for offset in (.25, .75):
            x = start + direction * RUN * (i + offset)
            upright(name + ' spindle', x, y, base, height(x) - depth, slope)
    end = start + direction * RUN * len(levels)
    x = -9.752 if direction < 0 else -9.795
    upright(name + ' turn spindle', x, y, LANDING, height(x) - depth, slope)
    a, b = JOINT, max(start, end)
    board(name + ' grip', section(a, y, height(a), depth) + section(b, y, height(b), depth),
          (1, 0, slope), .005)


# Tread elevations measured from house-finished.glb, including the taller last step.
flight('Lower', -8.550, TURN + OFFSET, [.813, 1.026, 1.239, 1.452, 1.665], .213, -1)
flight('Upper', -9.755, TURN - OFFSET, [2.091, 2.304, 2.517, 2.730, 2.943, 3.156, 3.388],
       UPPER_RISE, 1)

# Bridge the inner edges without crossing the walking path on the landing.
joint_top = LANDING + HEIGHT + (-9.695 - JOINT) * .213 / RUN
for side in (-1, 1):
    upright('Return spindle', JOINT - WIDTH / 2, TURN + side * OFFSET,
            LANDING, joint_top - THICK)
bridge = [(JOINT - WIDTH / 2 + dx, TURN + side * (OFFSET + WIDTH / 2), joint_top + dz)
          for side in (-1, 1)
          for dx, dz in [(WIDTH/2, -THICK), (-WIDTH/2, -THICK), (-WIDTH/2, 0), (WIDTH/2, 0)]]
board('Half landing return', bridge, (0, 1, 0), .004)

# End the low handrail against the first full-height screen post.
y0 = TURN - OFFSET
rail_top = FLOOR + HEIGHT
board('Corner grip', section(-8.152, y0, rail_top, THICK)
      + section(CORNER - POST / 2, y0, rail_top, THICK),
      (1, 0, 0), .004)
top = FLOOR + SCREEN_HEIGHT
return_ends = [(CORNER + dx, y, top + dz)
               for y in (y0 - WIDTH / 2, -4.100)
               for dx, dz in [(WIDTH/2, -THICK), (-WIDTH/2, -THICK), (-WIDTH/2, 0), (WIDTH/2, 0)]]
board('Landing grip', return_ends, (0, 1, 0), .005)
for i in range(8):
    upright('Landing spindle', CORNER, y0 + i * .119, FLOOR, top - THICK)

# Preserve editable boards in Blender and consolidate the runtime geometry.
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
bpy.ops.object.convert(target='MESH')
bpy.ops.object.join()
bpy.context.object.name = 'Oak stair railing'
bpy.ops.export_scene.gltf(filepath=str(OUTPUT), export_format='GLB', export_yup=True)
