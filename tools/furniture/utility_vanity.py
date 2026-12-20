"""Blender 4.4: export the utility vanity, or pass -- upstairs for the 80 cm version."""
from pathlib import Path
import sys
import bpy

root = Path(__file__).resolve().parents[2]
source = root / 'ref/Models/Utility Room Vanity/Utility Room Vanity.blend'
upstairs = 'upstairs' in sys.argv
target = root / 'public/3dmodels' / ('bathroom-vanity.glb' if upstairs else 'utility-vanity.glb')
bpy.ops.wm.open_mainfile(filepath=str(source))
gold = bpy.data.materials['Champagne gold | satin PVD']

if upstairs:
    # The overflow and waste share the original finish. Only change the mixer.
    chrome = gold.copy()
    chrome.name = 'Polished chrome'
    inputs = chrome.node_tree.nodes['Principled BSDF'].inputs
    inputs['Base Color'].default_value = (.58, .60, .62, 1)
    inputs['Metallic'].default_value = 1
    inputs['Roughness'].default_value = .12
    inputs['Anisotropic'].default_value = 0
    for obj in bpy.data.collections['02   |   Single lever mixer   -   champagne'].objects:
        for slot in obj.material_slots:
            if slot.material == gold:
                slot.material = chrome

    # Source meshes share the countertop origin. Trim the ends, keeping
    # the bowl, waste, fittings and oak grain at their original scale.
    trim = (1.210 - .800) / 2
    center = .2025
    for obj in list(bpy.context.scene.objects):
        if obj.type != 'MESH' or obj.users_collection[0].name.startswith('04 '):
            continue
        if obj.name.startswith('Flute '):
            if abs(int(obj.name.split()[1]) - 73) > 46:
                bpy.data.objects.remove(obj, do_unlink=True)
            continue
        for vertex in obj.data.vertices:
            x = vertex.co.x
            if obj.name.startswith('Integrated basin'):
                vertex.co.x += (-trim if x > 0 else trim) if abs(x) > .59 else center
            elif obj.users_collection[0].name.startswith('03 '):
                vertex.co.x += -trim if x > 0 else trim
            else:
                vertex.co.x += center
        obj.data.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(root / 'ref/Models/Bathroom F2/Vanity 80.blend'), copy=True)
else:
    # Keep the original oak master for the upstairs variant.
    table = root / 'ref/Models/table-chairs/Table.blend'
    with bpy.data.libraries.load(str(table), link=False) as (_, assets):
        assets.materials = ['Satin walnut']
    walnut = assets.materials[0]
    for obj in bpy.context.scene.objects:
        for slot in obj.material_slots:
            if slot.material and slot.material.name == 'Natural oak | clear satin':
                slot.material = walnut
    bpy.ops.wm.save_as_mainfile(filepath=str(source.with_name('Vanity walnut.blend')), copy=True)

# The gold parts have no UV unwrap. Three.js cannot derive a valid tangent
# for anisotropic reflections, and invalid pixels spread through bloom.
# Keep the satin roughness and metallic colour in the web export.
gold.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value = 0
bpy.ops.object.select_all(action='DESELECT')
parts = [o for o in bpy.context.scene.objects
         if o.type == 'MESH' and not o.users_collection[0].name.startswith('04 ')]
for obj in parts:
    for mod in obj.modifiers:
        if mod.type == 'BEVEL':
            mod.segments = 2
    obj.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.convert(target='MESH')
bpy.ops.object.join()
bpy.context.object.name = 'Bathroom vanity' if upstairs else 'Utility vanity'
bpy.ops.export_scene.gltf(filepath=str(target), use_selection=True, export_format='GLB')
