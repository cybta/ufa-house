"""Export a furniture .blend (real-scale, metres, Z up, standing on z = 0) to GLB.

Run with Blender:
    blender -b <model.blend> --python tools/furniture/export_furniture.py -- <out.glb> [max_width_m]

max_width_m: scale the piece down evenly so it is at most this wide (x), e.g.
2.70 for a 270 cm sofa. Scaling is around the origin, so it stays on the floor.

Cameras and lights of the product scene are left out; modifiers are applied at
their viewport level (smooth cushions without the render-level polygon count);
textures are written as JPEG to keep the file small.
"""

import os
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]
max_width = float(args[1]) if len(args) > 1 else None
os.makedirs(os.path.dirname(out), exist_ok=True)


def mesh_bounds():
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = [1e9] * 3, [-1e9] * 3
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        for v in ev.to_mesh().vertices:
            w = ev.matrix_world @ v.co
            for k in range(3):
                lo[k], hi[k] = min(lo[k], w[k]), max(hi[k], w[k])
    return lo, hi


lo, hi = mesh_bounds()
width = hi[0] - lo[0]
if max_width and width > max_width:
    factor = max_width / width
    root = bpy.data.objects.new("scale", None)
    bpy.context.scene.collection.objects.link(root)
    for o in list(bpy.data.objects):
        if o is not root and o.parent is None and o.type not in {"CAMERA", "LIGHT"}:
            o.parent = root
    root.scale = (factor, factor, factor)
    bpy.context.view_layer.update()
    lo, hi = mesh_bounds()
    print(f"[furniture] scaled by {factor:.4f}: {width * 100:.1f} -> {(hi[0] - lo[0]) * 100:.1f} cm wide")

bpy.ops.export_scene.gltf(
    filepath=out,
    export_format="GLB",
    export_yup=True,
    export_apply=True,
    export_cameras=False,
    export_lights=False,
    export_image_format="JPEG",
    export_jpeg_quality=90,
)

dg = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in bpy.data.objects:
    if o.type == "MESH":
        me = o.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
print(f"[furniture] {out}: {os.path.getsize(out) / 1e6:.1f} MB, {tris} triangles")
print(f"[furniture] size: {(hi[0] - lo[0]) * 100:.1f} wide x {(hi[1] - lo[1]) * 100:.1f} deep "
      f"x {(hi[2] - lo[2]) * 100:.1f} cm high; back at y = {hi[1]:.3f} m")
