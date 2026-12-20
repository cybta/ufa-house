"""Blender 4.4 -b --factory-startup -P tools/furniture/guest_closet.py
Millimetres from the rear centre of the first-floor bedroom wardrobe.
"""
from pathlib import Path
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
out = Path(__file__).resolve().parents[2] / 'public/3dmodels/guest/closet.glb'
out.parent.mkdir(parents=True, exist_ok=True)


def finish(name, rgb, roughness, metal=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF']
    color = [((c / 255 + .055) / 1.055)**2.4 for c in bytes.fromhex(rgb)]
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metal
    return mat


white = finish('White satin lacquer', 'FFFFFF', .57)
shadow = finish('Door reveal', '39392C', .82)
black = finish('Graphite powder coat', '20201F', .36, .55)


def panel(name, material, x0, x1, d0, d1, h0, h1, radius=1.2):
    centre = ((x0+x1)/2000, -(d0+d1)/2000, (h0+h1)/2000)
    bpy.ops.mesh.primitive_cube_add(size=1, location=centre)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = ((x1-x0)*.001, (d1-d0)*.001, (h1-h0)*.001)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if radius:
        bevel = obj.modifiers.new('Softened edges', 'BEVEL')
        bevel.width = radius*.001
        bevel.segments = 4
        obj.modifiers.new('Flat faces', 'WEIGHTED_NORMAL')


# 12 mm service gap behind the back for the existing 8 mm wall plate.
for x in (-800, 782):
    panel('End cheek', white, x, x+18, 0, 546, 0, 2400)
panel('Back', white, -782, 782, 12, 21, 64, 2382)
panel('Top', white, -782, 782, 0, 546, 2382, 2400)
panel('Base', white, -782, 782, 0, 546, 64, 82)
panel('Recessed plinth', white, -782, 782, 490, 508, 0, 64)
panel('Centre support', white, -9, 9, 40, 526, 0, 64)
panel('Shadow behind fronts', shadow, -798, 798, 545, 549, 72, 2398, 0)

# Four flush bays with a continuous 4 mm reveal under the overhead cupboards.
for x in (-400, 0, 400):
    panel('Vertical reveal', shadow, x-2, x+2, 549, 566, 72, 2399, .3)
panel('Horizontal reveal', shadow, -798, 798, 549, 565, 1978, 1982, .3)
for i in range(4):
    left = -798 + i*400
    panel('Wardrobe door', white, left, left+396, 550, 569, 72, 1978)
    panel('Push-open cupboard', white, left, left+396, 550, 569, 1982, 2399)

# A single long bar on each pair of doors. Include hardware in the 600 mm depth.
for x in (-413, 387):
    for h in (118, 738, 1358):
        panel('Pull bracket', black, x-6, x+6, 569, 590, h-13, h+13, 1)
    panel('Graphite pull', black, x-9, x+9, 589, 600, 80, 1396, 2)

bpy.ops.export_scene.gltf(filepath=str(out), export_apply=True, export_format='GLB')

