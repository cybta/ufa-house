"""Blender 4.4: rebuild the office back wall from its original CAD export."""
import bpy, bmesh, math
from mathutils import Matrix, Vector
from pathlib import Path

root=Path(__file__).resolve().parents[2]
folder=root/'ref/Models/Office'
glb=root/'public/3dmodels/office/back-wall.glb'
glb.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.unit_settings.length_unit='CENTIMETERS'
bpy.ops.import_scene.fbx(filepath=str(folder/'Back wall.fbx'))
original=list(s.objects)

def material(name,color,roughness,file=None,energy=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*color,1)
    t=m.node_tree
    p=t.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=roughness
    p.inputs['Base Color'].default_value=(*color,1)
    if file:
        tex=t.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(folder/file))
        tex.location=(-590,290)
        t.links.new(tex.outputs['Color'],p.inputs['Base Color'])
    if energy:
        p.inputs['Emission Color'].default_value=(*color,1)
        p.inputs['Emission Strength'].default_value=energy
    return m

wood=material('American walnut | satin',(.21,.10,.045),.43,'walnut.jpg')
stone=material('Honed beige quartzite',(.56,.44,.33),.52,'quartzite.png')
joint=material('Recessed joints',(.025,.013,.008),.83)
rail=material('Anodised bronze',(.085,.049,.026),.34)
led=material('Warm white diffuser',(1,.54,.22),.28,energy=9)

def soften(ob,radius):
    mod=ob.modifiers.new('Edge radius','BEVEL')
    mod.width=radius
    mod.segments=3
    mod.harden_normals=True
    ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')

# Transform flat CAD assembly to upright, with its back at y=0.
upright=Matrix.Translation((0,-.048,-.15))@Matrix.Rotation(-math.pi/2,4,'X')
shelves=[]
for ob in original:
    if ob.type!='MESH': continue
    matrix=upright@ob.matrix_world
    me=ob.data
    ob.parent=None
    ob.matrix_world=Matrix.Identity(4)
    me.transform(matrix)
    mm=me.materials[0].name
    sheet='Marble' in mm
    shelf=ob.name in {'Body20','Body21','Body22'}
    batten='Pine' in mm
    mat=stone if sheet else joint if ob.name=='backboard' else wood
    me.materials.clear()
    me.materials.append(mat)
    if not shelf:
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
        bmesh.ops.dissolve_limit(bm,angle_limit=.001,verts=list(bm.verts),edges=list(bm.edges))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        soften(ob,.00048 if not batten else .001)
    me.update()
    (l,r),(back,front),(z,cap)=[(min(a),max(a)) for a in zip(*[v.co for v in me.vertices])]
    if shelf:
        idx={'Body20':0,'Body22':1,'Body21':2}[ob.name]
        shelves.append((idx,l,r,z))
        ob.name='Floating shelf %d'%(idx+1)
    elif sheet: ob.name='Stone panel '+ob.name
    elif batten: ob.name='Rear framing '+ob.name
    elif mat==wood: ob.name='Walnut slat '+ob.name

    while len(me.uv_layers): me.uv_layers.remove(me.uv_layers[0])
    uv=me.uv_layers.new(name='Surface')
    for f in me.polygons:
        side=abs(f.normal.x)>.7
        horizontal=abs(f.normal.z)>.7
        for loop in f.loop_indices:
            x,y,h=me.vertices[me.loops[loop].vertex_index].co
            if shelf:
                u=.03+idx*.32+(-.051-y if horizontal else .25+h-z)
                v=.045+1.13*((-y-.051) if side else x-l)
            elif batten and r-l>cap-z:
                u=.3+h-z-y
                v=.5+x*.52
            else:
                u=(x+.316)/1.266 if sheet else (x+.95)/.634
                if batten: u=.5+x*.47
                if side: u+=y+.051
                v=(h+(y+.051 if horizontal else 0))/1.70
            # The supplied walnut runs horizontally in a 2912 x 1440 sheet.
            if mat==wood:
                u,v=v,u
            uv.data[loop].uv=(.004+u*.992,.004+v*.992)
    center=Vector(((l+r)/2,(back+front)/2,(z+cap)/2))
    me.transform(Matrix.Translation(-center))
    ob.location=center
    me.name=ob.name
for ob in original:
    if ob.type=='EMPTY': bpy.data.objects.remove(ob,do_unlink=True)
assert len(shelves)==3

def strip(name,x,y,z,width,depth,thick,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
    ob=bpy.context.object
    ob.name=name
    ob.data.materials.append(mat)
    ob.data.transform(Matrix.Diagonal((width,depth,thick,1)))
    soften(ob,.00065)
for idx,l,r,z in sorted(shelves):
    cx=(l+r)/2
    strip('Inset channel %d'%(idx+1),cx,-.087,z-.0015,r-l-.05,.018,.003,rail)
    strip('LED strip %d'%(idx+1),cx,-.087,z-.0042,r-l-.058,.012,.0024,led)
# Append the original TV ceramics, keeping the ring and neck together.
source=root/'ref/Models/TV Station/TV Station.blend'
with bpy.data.libraries.load(str(source),link=False) as (available,objects):
    objects.objects=['Pierced ceramic','Bottle neck','Bud vase']
for ob in objects.objects:
    s.collection.objects.link(ob)
bpy.context.view_layer.update()
for ob in objects.objects:
    ob.data.transform(ob.matrix_basis.copy())
    ob.matrix_basis=Matrix.Identity(4)
for pieces,x,idx,scale in [(objects.objects[:2],-.464,0,.92),(objects.objects[2:],.447,1,.95)]:
    bounds=[(min(a),max(a)) for a in zip(*[v.co for ob in pieces for v in ob.data.vertices])]
    origin=Vector([sum(bounds[0])/2,sum(bounds[1])/2,bounds[2][0]])
    location=Vector((x,-.172,sorted(shelves)[idx][3]+.025))
    for ob in pieces:
        ob.data.transform(Matrix.Translation(-origin))
        ob.scale=(scale,)*3
        ob.location=location
    if len(pieces)>1:
        pieces[1].parent=pieces[0]
        pieces[1].location=(0,0,0)
        pieces[1].scale=(1,1,1)

# Carry the original planter, soil, stems and leaves as one movable assembly.
with bpy.data.libraries.load(str(source),link=False) as (available,plant):
    plant.objects=['Stoneware planter','Soil','Stems','Leaves','Leaves.001','Leaves.002']
pot=plant.objects[0]
plant_group=bpy.data.collections.new('Trailing olive | lower shelf')
s.collection.children.link(plant_group)
for ob in plant.objects:
    plant_group.objects.link(ob)
    ob.data.transform(Matrix.Translation((-.376,.14,-1.935)))
    if ob!=pot: ob.parent=pot
pot.location=(-.19,-.190,sorted(shelves)[2][3]+.025)
pot.scale=(.83,)*3
rear=material('Dimmable rear diffuser',(1,.54,.22),.28,energy=3.6)
# Existing 40 mm battens stand on a further 20 mm perimeter frame.
gap=.020
for ob in list(s.objects):
    if not ob.parent: ob.location.y-=gap
for sign in (-1,1):
    strip('Spacer upright',sign*.83,-gap/2,.85,.04,gap,1.50,joint)
    strip('Spacer crossbar',0,-gap/2,.85+sign*.73,1.62,gap,.04,joint)
    strip('Rear LED vertical',sign*.922,-.064,.85,.011,.004,1.63,rear)
    strip('Rear LED horizontal',0,-.064,.85+sign*.822,1.852,.004,.011,rear)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.fbx(filepath=str(folder/'Back wall - textured.fbx'),object_types={'MESH'},path_mode='COPY',embed_textures=True,bake_anim=False,add_leaf_bones=False)
for mat in (stone,wood):
    next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE').pack()

# glTF has no area lights. Fade a warm, transparent wash over the panels.
glow=material('LED falloff',(1,.52,.21),1,energy=1.35)
glow.surface_render_method='BLENDED'
t=glow.node_tree
vc=t.nodes.new('ShaderNodeVertexColor')
vc.layer_name='Falloff'
for src,dst in [('Alpha','Alpha'),('Color','Base Color')]:
    t.links.new(vc.outputs[src],t.nodes.get('Principled BSDF').inputs[dst])
for idx,l,r,z in shelves:
    pts=[]; faces=[]; colors=[]
    for j in range(19):
        h=.003+.24*(j/18)**1.55
        for i in range(33):
            k=len(pts)
            pts.append((l+(r-l)*i/32,-.0517-gap,z-h))
            a=.47*math.exp(-h/.054)*min(1,i/3,(32-i)/3)*(1-j/18)
            colors.append((1,.52,.21,a))
            if i and j: faces.append((k-1,k,k-33,k-34))
    me=bpy.data.meshes.new('Shelf light wash')
    me.from_pydata(pts,[],faces)
    attr=me.color_attributes.new(name='Falloff',type='FLOAT_COLOR',domain='POINT')
    for item,color in zip(attr.data,colors): item.color=color
    me.materials.append(glow)
    ob=bpy.data.objects.new('Shelf wash %d'%(idx+1),me)
    s.collection.objects.link(ob)
    ob.hide_render=True
# Render the reflected perimeter light in glTF without adding point lights.
pts=[]; faces=[]; colors=[]
for j in range(19):
    d=-.045+.222*j/18
    for i in range(4):
        angle=i*math.pi/2
        for k in range(13):
            a=angle+k*math.pi/24
            x=(.89 if i in (0,3) else -.89)+(.06+d)*math.cos(a)
            z=(1.64 if i in (0,1) else .06)+(.06+d)*math.sin(a)
            pts.append((x,-.001,z))
            colors.append((1,.52,.21,.224*math.exp(-max(0,d)/.048)*(1-j/18)))
            if j:
                p=j*52+i*13+k
                q=j*52+(i*13+k+1)%52
                faces.append((p-52,p,q,q-52))
me=bpy.data.meshes.new('Wall halo')
me.from_pydata(pts,[],faces)
attr=me.color_attributes.new(name='Falloff',type='FLOAT_COLOR',domain='POINT')
for item,color in zip(attr.data,colors): item.color=color
me.materials.append(glow)
halo=bpy.data.objects.new('Rear light wash',me)
s.collection.objects.link(halo)
halo.hide_render=True
bpy.ops.export_scene.gltf(filepath=str(glb),export_apply=True,export_image_format='JPEG',export_jpeg_quality=94)

studio=bpy.data.collections.new('Lighting and preview')
s.collection.children.link(studio)
def aim(ob,target):
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,target,w,h,power,color):
    data=bpy.data.lights.new(name,'AREA')
    data.shape='RECTANGLE'
    data.size=w
    data.size_y=h
    data.energy=power
    data.color=color
    ob=bpy.data.objects.new(name,data)
    studio.objects.link(ob)
    ob.location=loc
    aim(ob,target)
    return ob
warm=(1,.54,.22)
for sign in (-1,1):
    area('Rear LED across',(0,-.061,.85+sign*.822),(0,0,.85+sign*.88),1.85,.012,7.6,warm)
    side=area('Rear LED upright',(sign*.922,-.061,.85),(sign*.98,0,.85),1.63,.012,6.8,warm)
    side.rotation_euler.rotate_axis('Z',math.pi/2)
for idx,l,r,z in shelves:
    x=(l+r)/2
    area('Shelf LED %d'%(idx+1),(x,-.087-gap,z-.006),(x,-.051-gap,z-.093),r-l-.058,.012,1.35,(1,.57,.27))
area('Window',(-2.2,-1.35,.96),(0,0,.8),1.2,1.4,73,(1,.95,.9))
area('Fill',(1.8,-1.4,1.8),(0,0,.9),1.4,1.8,35,(1,.95,.88))
s.world=bpy.data.worlds.new('Studio daylight')
s.world.color=(.21,.21,.205)
s.camera=bpy.data.objects.new('Front elevation',bpy.data.cameras.new('Portrait'))
studio.objects.link(s.camera)
s.camera.location=(0,-4.5,.85)
aim(s.camera,(0,0,.85))
s.camera.data.lens=66
studio.hide_viewport=True
s.render.engine='CYCLES'
s.cycles.samples=32
s.cycles.use_denoising=True
s.render.film_transparent=True
s.render.resolution_x=1200
s.render.resolution_y=1080
s.render.resolution_percentage=100
s.render.filepath=str(folder/'Back wall - preview.png')
s.view_settings.look='AgX - Medium High Contrast'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=True
            space.shading.light='STUDIO'
            space.shading.color_type='TEXTURE'
            space.region_3d.view_distance=3
            space.region_3d.view_location=(0,-.1,.85)
            space.region_3d.view_rotation=(Vector((0,-.1,.85))-Vector((1,-5,1.6))).to_track_quat('-Z','Y')
for obj in s.objects:
    if 'wash' in obj.name.lower(): obj.hide_set(True)
pot.select_set(True)
bpy.context.view_layer.objects.active=pot
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Back wall - textured.blend'))
# The receiving wall is preview scenery only.
plaster=material('Lime plaster',(.63,.565,.48),.95)
plaster.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=0
strip('Preview wall',0,.031,.85,6,.06,5,plaster)
bpy.ops.render.render(write_still=True)






