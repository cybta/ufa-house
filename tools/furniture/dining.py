"""Run with Blender 4.4 --background --factory-startup -P tools/furniture/dining.py."""
import bpy, bmesh, math
from math import sin, cos, pi, sqrt
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[2]
folder=root/'ref/Models/table-chairs'
public=root/'public/3dmodels/dining'
public.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.unit_settings.length_unit='CENTIMETERS'
def collection(name):
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
    return col
studio=collection('Studio lights')
table=collection('01  Walnut table')
chair=collection('02  Dining chair')
with bpy.data.libraries.load(str(root/'ref/Models/Sectional/Sectional.blend'),link=False) as (_,library):
    library.materials=['Ivory | basketweave']
cloth=library.materials[0]
cloth.name='Biscuit linen'
# FBX identifies embedded image data by file path.
for node in cloth.node_tree.nodes:
    if node.type=='TEX_IMAGE':
        im=node.image
        path=folder/('linen-normal.png' if im.colorspace_settings.name=='Non-Color' else 'linen-color.png')
        path.write_bytes(im.packed_file.data)
        im.filepath_raw=str(path)
wood=bpy.data.materials.new('Satin walnut')
wood.use_nodes=True
wood.diffuse_color=(.26,.115,.057,1)
tree=wood.node_tree
p=tree.nodes.get('Principled BSDF')
p.inputs['Roughness'].default_value=.42
p.inputs['Specular IOR Level'].default_value=.24
tex=tree.nodes.new('ShaderNodeTexImage')
tex.location=(-570,310)
tex.image=bpy.data.images.load(str(root/'ref/Models/Office/walnut.jpg'))
tex.image.pack()
tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])

def assembly(name,col):
    ob=bpy.data.objects.new(name,None)
    ob.empty_display_size=.065
    col.objects.link(ob)
    return ob
T=assembly('Table',table)
C=assembly('Chair',chair)

# Geometry is designed in millimetres. Closed perimeter loops are lofted
# into quad bands with separate UVs for the edge and the broad faces.
def loft(name,loops,parent,material,uv,closed=False):
    col=table if parent==T else chair
    n=len(loops[0])
    assert all(len(q)==n for q in loops)
    verts=[Vector(pt) for loop in loops for pt in loop]
    faces=[]; coords=[]
    for i in range(len(loops) if closed else len(loops)-1):
        for j in range(n):
            ij=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            face=[a%len(loops)*n+b%n for a,b in ij]
            faces.append(face)
            coords.append([uv(verts[k],a,b,i) for k,(a,b) in zip(face,ij)])
    if not closed:
        for i in [0,len(loops)-1]:
            row=list(range(n)) if i else list(reversed(range(n)))
            faces.append([i*n+j for j in row])
            coords.append([uv(verts[i*n+j],i,j,-1) for j in row])
    center=Vector([(min(a)+max(a))/2 for a in zip(*verts)])
    me=bpy.data.meshes.new(name)
    me.from_pydata([(v-center)*.001 for v in verts],[],faces)
    me.update()
    layer=me.uv_layers.new(name='Surface')
    for f,values in zip(me.polygons,coords):
        f.use_smooth=len(f.vertices)==4
        for k,pt in zip(f.loop_indices,values): layer.data[k].uv=pt
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges),name
    assert bm.calc_volume(signed=True)>0,name
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    ob=bpy.data.objects.new(name,me)
    ob.location=center*.001
    ob.parent=parent
    col.objects.link(ob)
    return ob

def rectangle(w,d,r,arc=12,steps=1):
    corners=[]
    for i,(x,y) in enumerate([(w-r,d-r),(-w+r,d-r),(-w+r,-d+r),(w-r,-d+r)]):
        corners.append([Vector((x+r*cos(a),y+r*sin(a))) for a in [(i+t/arc)*pi/2 for t in range(arc+1)]])
    result=[]
    for i,curve in enumerate(corners):
        result.extend(curve)
        result.extend(curve[-1].lerp(corners[(i+1)%4][0],j/steps) for j in range(1,steps))
    return result

def lengths(pts):
    vals=[0]
    for i,p in enumerate(pts): vals.append(vals[-1]+(Vector(pts[(i+1)%len(pts)])-Vector(p)).length)
    return vals

# 80 mm plan radius, smaller rolled perimeter at top and bottom.
profile=[(715,17),(715,12),(715.6,8),(717.4,4.9),(720,2.4),(723,1),(727,0),(741,0),(744,.45),(747,2),(749,4.7),(750,8),(750,13)]
loops=[[(x,y,z) for x,y in rectangle(800-a,400-a,80-a,20)] for z,a in profile]

def top_uv(p,i,j,k):
    if k in (-1,0,len(profile)-2): return (.5+p.x/1620,.5+p.y/818)
    return (.5+p.x/1620 if abs(p.y)>360 else .5+p.y/840,.267+(p.z-715)/810)
top=loft('Top | 1600 x 800 x 35',loops,T,wood,top_uv)

def leg(parent,sign,rear):
    sx,sy=sign,rear
    if parent==T:
        base=(sx*746,sy*348); end=(sx*698,sy*305)
        z=717; foot=16.5; shoulder=33
    else:
        base=(sx*217,253 if sy==1 else -249); end=(sx*192,137 if sy==1 else -212)
        z=398; foot=11.4; shoulder=22.8
    rings=[]
    for h,r in [(0,foot-2.6),(.6,foot-1),(2,foot),(6,foot+.16),(z*.65,foot+.65*(shoulder-foot)),(z-6,shoulder),(z-1,shoulder),(z,shoulder-1)]:
        x,y=[a+(b-a)*h/z for a,b in zip(base,end)]
        rings.append([(x+r*cos(t),y+r*sin(t),h) for t in [i*pi/16 for i in range(32)]])
    offset=.39+.09*sx+.15*sy
    def uv(p,i,j,k):
        if k==-1: return (.5+p.x/1800,.5+p.y/920)
        return (.075+p.z/920,offset+(j/32-.5)*shoulder*.013)
    loft('Taper | %s %s'%('rear' if sy>0 else 'front','right' if sx>0 else 'left'),rings,parent,wood,uv)

for sx in [-1,1]:
    for sy in [-1,1]:
        leg(T,sx,sy)
        leg(C,sx,sy)

# Rails deepen at each joint and blend into the tops of the legs.
for is_end in [False,True]:
    for side in [-1,1]:
        length,off=(305,698) if is_end else (698,305)
        rings=[]
        for a in [-length,-length+12,-length+25,-length+40,-length+65,-length+107,0,length-107,length-65,length-40,length-25,length-12,length]:
            h=20+27*math.exp(-(length-abs(a))/23)
            rings.append([((off*side+u,a,715-h/2+v) if is_end else (a,off*side+u,715-h/2+v)) for u,v in rectangle(14,h/2,4,4)])
        loft('Curved apron',rings,T,wood,lambda p,i,j,k:(.5+(p.y if is_end else p.x)/1550,.24+p.z/1220+j/300))

def welt(name,points,normal,r=1.35):
    path=list(map(Vector,points))
    rings=[]
    for i,p in enumerate(path):
        d=(path[(i+1)%len(path)]-path[i-1]).normalized()
        a=d.cross(Vector(normal)).normalized()
        b=d.cross(a)
        rings.append([p+r*(a*cos(j*pi/4)+b*sin(j*pi/4)) for j in range(8)])
    dist=lengths(path)
    loft(name,rings,C,cloth,lambda p,i,j,k:(dist[i]/245,j*r/245),True)

# Rounded seat, thicker at the middle. Back corners tuck into the backrest.
def seat_ring(w,d,r,z):
    return [(x*(1-.054*((y/d+1)/2)**2),y-44,z) for x,y in rectangle(w,d,r,10,8)]
seat=[seat_ring(*p) for p in [
    (209,200,40,400),(218,209,46,400),(230,220,53,402),(237,228,58,408),
    (240,231,60,418),(240,231,60,433),(239,230,60,437),(236,227,59,443),
    (228,220,56,448),(207,199,53,453),(158,153,44,457),(94,90,30,459.5),(35,34,14,460)]]
# Keep the requested full width at the widest part of the seat.
factor=238.65/max(p[0] for ring in seat for p in ring)
seat=[[(x*factor,y+1.35,z) for x,y,z in ring] for ring in seat]
dist=lengths(seat[5])
def seat_uv(p,i,j,k):
    return (dist[j]/241,p.z/241) if 2<=k<=6 else (p.x/241,p.y/241)
loft('Crowned cushion | 60 mm',seat,C,cloth,seat_uv)
welt('Seat piping',seat[5],(0,0,1))
base=[seat_ring(*p) for p in [(216,207,43,382),(223,214,48,383),(230,221,53,390),(231,222,54,398),(228,219,53,403)]]
loft('Upholstered seat rail',base,C,cloth,seat_uv)

# Loft front and rear upholstery panels over a curved, reclining shell.
def back_loop(scale,offset):
    path=[]
    for a,b in rectangle(232,234,65,10,12):
        t=b/234*scale
        z=615.325+233.325*t
        u=a/232*scale
        x=232*u*(1-.092*((t+1)/2)**1.55)
        spine=171+71*((t+1)/2)**1.7
        wrap=(34+16*(1-t*t))*u*u
        thick=40-9*t
        path.append((x,spine-wrap+offset*thick,z))
    return path
back=[back_loop(a,b) for a,b in [(.025,-1.19),(.17,-1.187),(.34,-1.17),(.5,-1.145),(.66,-1.106),(.8,-1.06),(.88,-1),(.935,-.92),(.97,-.78),(.992,-.52),(1,-.16),(1,.22),(.994,.52),(.978,.74),(.95,.88),(.906,.97),(.82,1.016),(.69,1.04),(.52,1.057),(.34,1.068),(.17,1.074),(.025,1.076)]]
adjust=275-max(p[1] for ring in back for p in ring)
back=[[(x,y+adjust,z) for x,y,z in ring] for ring in back]
dist=lengths(back[10])
def back_uv(p,i,j,k):
    return (dist[j]/241,p.y/241) if 9<=k<=12 else (p.x/241,p.z/241)
loft('Curved backrest',back,C,cloth,back_uv)
welt('Back piping',back[10],(0,1,0))

def measure(ob,expected):
    bpy.context.view_layer.update()
    limits=[(min(a),max(a)) for a in zip(*[part.matrix_world@v.co for part in ob.children for v in part.data.vertices])]
    dims=[round(1000*(b-a),2) for a,b in limits]
    print('Measured',ob.name,dims,flush=True)
    assert all(abs(a-b)<.1 for a,b in zip(expected,dims))
measure(T,(1600,800,750))
measure(C,(480,550,850))
assert abs(s.objects['Crowned cushion | 60 mm'].dimensions.z-.06)<1e-6

def export(name,objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(public/(name+'.glb')),use_selection=True,export_apply=True,export_image_format='JPEG',export_jpeg_quality=94)
    bpy.ops.export_scene.fbx(filepath=str(folder/(name+'.fbx')),use_selection=True,object_types={'EMPTY','MESH'},path_mode='COPY',embed_textures=True,bake_anim=False)
    bpy.ops.object.select_all(action='DESELECT')
export('table',table.objects)
export('chair',chair.objects)

def place(data,pos,focus):
    ob=bpy.data.objects.new(data.name,data)
    studio.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector(focus)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
s.camera=place(bpy.data.cameras.new('Studio portrait'),(-2.2,-4.8,2.1),(0,0,.4))
s.camera.data.lens=64
for i,(loc,energy,width) in enumerate([((-2.3,-2.4,3.8),245,3),((2.3,-1.1,2.7),118,2.3),((-2.6,1.7,2.8),150,1.95)]):
    lamp=bpy.data.lights.new('Softbox %d'%i,'AREA')
    lamp.energy=energy
    lamp.size=width
    place(lamp,loc,(0,0,.45))
s.world=bpy.data.worlds.new('Studio fill')
s.world.color=(.48,.46,.43)
s.render.engine='CYCLES'
s.cycles.samples=16
s.cycles.max_bounces=4
s.cycles.use_denoising=True
s.render.film_transparent=True
s.render.resolution_percentage=100
s.view_settings.look='AgX - Medium High Contrast'
studio.hide_viewport=True

floor_material=bpy.data.materials.new('Studio linen')
floor_material.use_nodes=True
floor_material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.82,.748,.685,1)

def frame(name,cam,z,width,height):
    s.camera.location=cam
    s.camera.rotation_euler=(Vector((0,0,z))-Vector(cam)).to_track_quat('-Z','Y').to_euler()
    s.render.resolution_x=width
    s.render.resolution_y=height
    s.render.filepath=str(folder/(name+'.png'))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=True
                space.shading.color_type='TEXTURE'
                space.region_3d.view_distance=Vector(cam).length*.78
                space.region_3d.view_location=(0,0,z)
                space.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion()

def save(name,selected):
    bpy.ops.object.select_all(action='DESELECT')
    selected.select_set(True)
    bpy.context.view_layer.objects.active=selected
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(name+'.blend')))
import sys
quick='exports-only' in sys.argv
def render():
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.00015))
    ground=bpy.context.object
    ground.name='Studio floor'
    ground.data.materials.append(floor_material)
    bpy.ops.render.render(write_still=True) if not quick else None
    bpy.data.objects.remove(ground,do_unlink=True)

s.collection.children.unlink(chair)
frame('Table',(-1.98,-3.04,1.65),.385,1320,890)
save('Table',top)
render()
s.collection.children.link(chair)
s.collection.children.unlink(table)
frame('Chair',(1.18,-1.53,1.08),.414,950,1080)
save('Chair',next(ob for ob in chair.objects if ob.name=='Curved backrest'))
render()
s.collection.children.link(table)
# Linked geometry keeps all six place settings consistent when edited.
layout=[(-.292,.551,0),(.292,.551,0),(-.292,-.551,pi),(.292,-.551,pi),(-.972,0,pi/2),(.972,0,-pi/2)]
for i,(x,y,a) in enumerate(layout):
    if i==0:
        ob=C
    else:
        col=collection('%02d  Dining chair'%(2+i))
        ob=assembly('Chair %d'%(i+1),col)
        for part in C.children:
            inst=part.copy()
            col.objects.link(inst)
            inst.parent=ob
    ob.location=(x,y,0)
    ob.rotation_euler.z=a
bpy.context.view_layer.update()
export('dining-set',[ob for ob in s.objects if ob.type in ('MESH','EMPTY')])
frame('Dining set',(-1.85,-4.74,1.82),.435,1600,980)
save('Dining set',top)
render()



