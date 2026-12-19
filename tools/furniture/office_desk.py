"""Run in Blender 4.4 to finish the original Office CAD desk."""
import bpy
import math
from mathutils import Matrix, Vector
from pathlib import Path

root=Path(__file__).resolve().parents[2]
office=root/'ref/Models/Office'
dest=root/'public/3dmodels/office/desk.glb'
dest.parent.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.length_unit='CENTIMETERS'
bpy.ops.import_scene.fbx(filepath=str(office/'Desk New.fbx'))
models=list(s.objects)
images=[]
for m in bpy.data.materials:
    if 'Walnut' in m.name: file,rough='walnut.jpg',.36
    elif 'Oak' in m.name: file,rough='oak.jpg',.39
    elif 'Copper' in m.name: file,rough='copper.png',.235
    else: continue
    m.use_nodes=True
    t=m.node_tree
    bs=t.nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value=float('Copper' in m.name)
    bs.inputs['Roughness'].default_value=rough
    tex=t.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(office/file))
    tex.location=(-540,320)
    images.append(tex.image)
    t.links.new(tex.outputs['Color'],bs.inputs['Base Color'])

# Upright with bottom at zero, front toward -Y and centered footprint.
transform=Matrix.Translation((.59,.525,.275))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Rotation(-math.pi/2,4,'X')
for ob in models:
    if ob.type!='MESH': continue
    world=transform@ob.matrix_world
    ob.parent=None
    ob.matrix_world=Matrix.Identity(4)
    me=ob.data
    me.transform(world)
    me.update()
    low,high=[Vector([op(a) for a in zip(*[v.co for v in me.vertices])]) for op in (min,max)]
    center=(low+high)*.5
    size=high-low
    # Match the source material by part. Keep continuous grain across
    # adjacent drawer fronts, the segmented return and the three lids.
    copper='Copper' in ob.active_material.name
    axis=max(range(3),key=lambda a:size[a])
    if 'Drawer' in ob.name or ob.name=='Body68' or 'Cover-' in ob.name: axis=0
    if ob.name.startswith('Shell-') or ob.name=='Center-Center-Top': axis=1
    if ob.name in ('Body57','Body58','BackLeg-Right','FrontLeg-Right'): axis=2
    uv=me.uv_layers.active
    uv.name='Grain'
    for face in me.polygons:
        normal=max(range(3),key=lambda i:abs(face.normal[i]))
        axes=[i for i in range(3) if i!=normal]
        along=axis if axis in axes else max(axes,key=lambda i:size[i])
        cross=next(i for i in axes if i!=along)
        for k in face.loop_indices:
            p=me.vertices[me.loops[k].vertex_index].co
            if along==0: u=.5+(p.x+.015)/1.56
            elif along==1: u=.5+p.y/1.41
            else: u=.5+(p.z-.335)/.85
            offset=center[cross]
            if cross==2 and size.z<.26 and center.z<.51: offset=.275
            v=.5+(p[cross]-offset)/.80
            uv.data[k].uv=(u,v)
    me.transform(Matrix.Translation(-center))
    ob.location=center
    me.name=ob.name
    bevel=ob.modifiers.new('Edge highlights','BEVEL')
    bevel.width=.00035 if copper else .00075
    bevel.segments=2
    bevel.angle_limit=math.radians(42)
    bevel.harden_normals=True
    ob.modifiers.new('Surface normals','WEIGHTED_NORMAL')
for ob in models:
    if ob.type=='EMPTY': bpy.data.objects.remove(ob,do_unlink=True)
bpy.context.view_layer.update()
assert len(s.objects)==38
bpy.ops.export_scene.fbx(filepath=str(office/'Desk New - textured.fbx'),object_types={'MESH'},path_mode='COPY',embed_textures=True,bake_anim=False)
bpy.ops.export_scene.gltf(filepath=str(dest),export_apply=True,export_image_format='JPEG',export_jpeg_quality=94)
for im in images: im.pack()
bpy.ops.object.select_all(action='DESELECT')
top=s.objects['Top']
top.select_set(True)
bpy.context.view_layer.objects.active=top

studio=bpy.data.collections.new('Product lighting')
s.collection.children.link(studio)
def place(data,pos,focus):
    ob=bpy.data.objects.new(data.name,data)
    studio.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector(focus)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
for i,(pos,size,energy) in enumerate([((-2,-2.4,3),2.7,175),((2.3,-1.2,2),1.6,100),((-2.2,1.9,2.6),1.5,130)]):
    light=bpy.data.lights.new('Softbox %d'%i,'AREA')
    light.energy=energy
    light.size=size
    place(light,pos,(0,0,.35))
s.world=bpy.data.worlds.new('Studio fill')
s.world.color=(.38,.36,.33)
s.camera=place(bpy.data.cameras.new('Desk portrait'),(-2.15,-3.3,1.98),(0,.03,.35))
s.camera.data.lens=63
studio.hide_viewport=True
s.render.engine='CYCLES'
s.cycles.samples=20
s.cycles.use_denoising=True
s.render.film_transparent=True
s.render.resolution_x=1300
s.render.resolution_y=920
s.render.resolution_percentage=100
s.render.filepath=str(office/'Desk New - preview.png')
s.view_settings.look='AgX - Medium High Contrast'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=True
            space.shading.color_type='TEXTURE'
            space.region_3d.view_distance=2.8
            space.region_3d.view_location=(0,0,.34)
            space.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion()
bpy.ops.wm.save_as_mainfile(filepath=str(office/'Desk New - textured.blend'))
bpy.ops.render.render(write_still=True)

