"""Run guest_maps.py then Blender 4.4 -b -P tools/furniture/guest_bedroom.py.
Local coordinates are metres from the wall centre. Depth points into the room.
"""
import bpy
import random
from math import sin, cos, pi, exp, sqrt
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parents[2]
folder = root / 'ref/Models/guest-bedroom'
public = root / 'public/3dmodels/guest'
public.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
random.seed(17)


def collection(name):
    global group
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


def material(name, color, texture=None, rough=.78, metal=0, glow=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes.get('Principled BSDF')
    rgba = tuple((v/255)**2.2 for v in bytes.fromhex(color)) + (1,)
    bs.inputs['Base Color'].default_value = rgba
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if glow:
        bs.inputs['Emission Color'].default_value = rgba
        bs.inputs['Emission Strength'].default_value = glow
    if texture:
        tex = tree.nodes.new('ShaderNodeTexImage')
        if texture == 'Weave':
            texture += color
        tex.image = bpy.data.images.load(str(folder/(texture+'.jpg')), check_existing=True)
        tex.location = (-670, 300)
        tree.links.new(tex.outputs[0], bs.inputs['Base Color'])
    return m


linen = material('Oat tweed','d9bea1','Weave')
cream = material('Ivory percale','fff3df','Weave')
olive = material('Moss knit','829065','Weave')
taupe = material('Sand','e5c6a9','Weave')
print_m = material('Olive sprigs','ffffff','Sprigs')
paper = material('Laurel fresco','ffffff','Laurel')
wood = material('Honey oak','ffffff','Oak',.48)
dark = material('Walnut reveals','4e2f21')
brass = material('Brushed brass','d1974c',None,.32,.78)
ceramic = material('Stoneware','f2e7d2',None,.34)
bulb = material('Warm opal','ffbf6a',glow=5)
led = material('Indirect light','ffa344',glow=2)
sage = material('Eucalyptus','4e6538')
leaf = material('Young leaves','88964e')


def finish(o, name, mat):
    o.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    group.objects.link(o)
    o.data.materials.append(mat)
    return o


def mesh(name, vs, faces, mat, uv=None, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata([(x,-d,z) for x,d,z in vs], [], faces)
    data.update()
    if uv:
        layer = data.uv_layers.new()
        for loop in data.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    for p in data.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, data)
    return finish(o, name, mat)


def box(name, x,d,z, w,l,h, mat, radius=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x,-d,z))
    o = finish(bpy.context.object,name,mat)
    o.dimensions = w,l,h
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for p in o.data.polygons:
        for i in p.loop_indices:
            a,b,c = o.data.vertices[o.data.loops[i].vertex_index].co
            if mat == paper:
                uv = (.5+a/w,.5+c/h)
            else:
                scale = 2 if mat == wood else 3.5
                uv = ((b if abs(p.normal.x)>.5 else a)*scale+x*4,
                      (b if abs(p.normal.z)>.5 else c)*scale)
            o.data.uv_layers.active.data[i].uv = uv
    if radius:
        mod = o.modifiers.new('Soft edge','BEVEL')
        mod.width = radius
        mod.segments = 4 if radius>.01 else 2
        mod.harden_normals = True
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o


def cylinder(name, x,d,z, r,h, mat, top=None):
    bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=r,radius2=r if top is None else top,
                                   depth=h,location=(x,-d,z))
    return finish(bpy.context.object,name,mat)


def cord(name, points, radius, mat):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 0
    spline = data.splines.new('POLY')
    spline.points.add(len(points)-1)
    for p,(x,d,z) in zip(spline.points,points):
        p.co = x,-d,z,1
    return finish(bpy.data.objects.new(name,data),name,mat)


wall = collection('Feature wall')
box('Hand painted panel',0,.024,1.395,1.72,.044,2.79,paper)
for side in (-1,1):
    x = side*1.117
    # Keep a clear 10 cm opening at the existing interactive switch.
    for i in range(10):
        sx = side*(.887+i*.051)
        cut = side==1 and abs(sx-1.175)<.07
        for low,high in ([(0,.945),(1.055,2.79)] if cut else [(0,2.79)]):
            box('Shadow gap',sx,.006,(low+high)/2,.051,.01,high-low,dark)
            box('Oak flute',sx,.022,(low+high)/2,.035,.03,high-low,wood,.002)
    box('Backlight',side*.861,.04,1.96,.004,.006,1.48,led)
    box('Floating drawer',x,.221,.434,.456,.366,.188,wood,.004)
    box('Recess',x,.407,.434,.447,.008,.176,dark)
    box('Lacquer front',x,.419,.43,.444,.018,.166,ceramic,.003)
    box('Brass finger pull',x,.429,.509,.105,.009,.006,brass,.002)
    cylinder('Ceiling rose',x,.264,2.68,.054,.024,dark)
    cylinder('Braided cable',x,.264,2.035,.003,1.28,dark)
    cylinder('Pendant socket',x,.264,1.368,.031,.101,brass)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=16,radius=.076,location=(x,-.264,1.253))
    globe = finish(bpy.context.object,'Opal globe',bulb)
    for p in globe.data.polygons:
        p.use_smooth=True
    lamp = bpy.data.lights.new('Bedside pool','POINT')
    lamp.color = (1,.52,.19)
    lamp.energy = .004
    lamp.use_custom_distance = True
    lamp.cutoff_distance = .82
    source = bpy.data.objects.new('Pendant light',lamp)
    wall.objects.link(source)
    source.location = (x,-.264,1.253)
box('Ceiling pelmet',0,.186,2.744,2.738,.368,.104,ceramic,.004)
box('Cove',0,.375,2.78,2.73,.014,.012,led)
for x in (-.565,.565):
    cylinder('Recessed trim',x,.18,2.689,.043,.007,brass)
    cylinder('Downlight',x,.18,2.685,.033,.004,bulb)

for side in (-1,1):
    x = side*1.23
    h = .145 if side<0 else .109
    cylinder('Porcelain pot',x,.219,.529+h/2,.055,h,ceramic,.079)
    cylinder('Soil',x,.219,.53+h,.073,.004,dark)
    for i in range(15):
        a = i*2.4
        reach = (.09+.066*sin(i*7))*(1 if side<0 else .66)
        height = (.145+.1*cos(i*7))*(1 if side<0 else .75)
        vs,faces = [],[]
        for j in range(8):
            t = j/7
            for k in (-1,0,1):
                w = k*.028*sin(pi*t)
                vs.append((x+cos(a)*reach*t-sin(a)*w,
                           .219+sin(a)*reach*t+cos(a)*w,
                           .53+h+height*t+.061*sin(t*pi)+abs(w)*.36))
            n=j*3
            if j:
                faces.extend([(n-3,n-2,n+1,n),(n-2,n-1,n+2,n+1)])
        mesh('Foliage',vs,faces,leaf if i%3==0 else sage)
    x = side*.995
    for j,m in enumerate([dark,taupe,olive]):
        box('Hardback',x,.246,.541+j*.026,.167,.195,.025,m,.002).rotation_euler.z=.12*j*side
    cylinder('Votive',x,.246,.639,.036,.065,brass)
    cylinder('Wax',x,.246,.674,.031,.006,cream)

frame = collection('Bed')
box('Rug',0,1.43,.009,2.27,1.92,.016,taupe,.007)
for side in (-1,1):
    for offset in (0,.021):
        box('Woven border',side*(1.079-offset),1.43,.0175,.009,1.85,.001,linen)
        box('Woven border',0,1.43+side*(.91-offset),.0175,2.18,.009,.001,linen)
box('Plinth',0,1.1,.07,1.52,1.91,.105,dark,.012)
box('Upholstered base',0,1.135,.214,1.66,2.054,.30,linen,.048)
box('Mattress 160 x 200',0,1.13,.442,1.60,2,.209,cream,.055)
for i in range(8):
    box('Padded channel',(i-3.5)*.215,.092,.667,.215,.091,1.116,linen,.027)


def pillow(x,d,z,w,h,depth,mat,tilt,roll):
    # Two softly inflated panels meet at the piped edge.
    vs,uv,faces = [],[],[]
    n = 16
    for side in (-1,1):
        for i in range(n+1):
            u = 2*i/n-1
            for j in range(n+1):
                v = 2*j/n-1
                puff = max(0,(1-u*u)*(1-v*v))**.45
                a = w*.5*u*(1-.05*(1-v*v))
                b = h*.5*v*(1-.055*(1-u*u))
                ripple = .012*sin(32*u+v*3+x)*exp(-6*(1-abs(v)))+.007*cos(24*v+u*5)*abs(u)**5
                q = side*depth*.5*puff + ripple
                vs.append((x+a*cos(roll)-b*sin(roll),d+q*cos(tilt)-b*sin(tilt),
                           z+b*cos(tilt)+q*sin(tilt)+a*sin(roll)))
                uv.append((a*1.35+.5+x,b*1.35+.5))
                k=len(vs)-1
                if i*j:
                    f=(k-n-2,k-1,k,k-n-1)
                    faces.append(f if side==1 else f[::-1])
    o=mesh('Flanged cushion',vs,faces,mat,uv)
    edge = list(range(n))+[j*(n+1)+n for j in range(n)]
    cord('Piping',[vs[j] for j in edge+[(n+1)**2-1-j for j in edge]+[0]],.003,mat if mat!=print_m else cream)
    return o


for side in [-1,1]:
    pillow(.387*side,.277,.783,.748,.49,.185,cream,.28,.064*side)
    pillow(.375*side,.418,.744,.712,.413,.15,print_m,.24,.093*side)
    pillow(.266*side,.538,.712,.371,.36,.149,olive,.23,.09*side)
pillow(.013,.629,.683,.267,.276,.127,print_m,.16,-.064)
pillow(0,.723,.649,.51,.212,.133,taupe,.18,.04)

covers = collection('Bedding')


def drape(u,t,throw):
    # Arc-length parameterisation around the mattress edges.
    a = abs(u)
    e = max(0,a-.735)
    f = max(0,t-2.045)
    def turn(s):
        return .132*(1-exp(-s/.132))
    x = min(a,.735)+.112*(1-exp(-e/.082))
    d = min(t,2.045)+1.08*turn(f*1.35)
    def drop(s):
        return sqrt(s*s+.0144)-.12
    z = .609-sqrt(drop(e)**2+drop(f)**2)
    wrinkle = .006*sin(37*u+4*t)+.004*sin(65*t+13*u)+.009*sin(18*t-5*u)
    wrinkle += .006*cos(24*u+6*t)*sin(t*12)
    z += wrinkle + .032*exp(-((t-.895)/.065)**2)
    x += (.45*wrinkle+.008*sin(t*25))*min(1,e*6)
    d += (.012*sin(u*21)+wrinkle)*min(1,f*7)
    if throw:
        ridge = .006*sin(121*t)+.005*sin(46*t+2*u)+.011*cos(24*t-u)
        z += (.035+ridge)*max(0,1-e*4)
        x += (.019+ridge*.45)*min(1,e*9)
    return x if u>0 else -x,d,z


def blanket(throw):
    vs,uv,faces = [],[],[]
    nx,ny = (62,56) if throw else (72,78)
    for i in range(nx+1):
        u=(2*i/nx-1)*(1.162 if throw else 1.095)
        for j in range(ny+1):
            t=(1.34+.633*j/ny+.025*sin(4*u)-.032*u if throw else
               .788+1.627*j/ny+.023*sin(7*u)*(1-j/ny))
            vs.append(drape(u,t,throw))
            uv.append((u*4,t*4) if throw else (u*1.36,-t*1.36))
            k=len(vs)-1
            if i*j:
                faces.append((k-ny-2,k-ny-1,k,k-1))
    o = mesh('Rib knit' if throw else 'Duvet',vs,faces,olive if throw else print_m,uv)
    solid = o.modifiers.new('Loft','SOLIDIFY')
    solid.thickness=.013 if throw else .032
    solid.offset=-1
    if throw:
        for i in (0,nx):
            for j in range(0,ny,2):
                x,d,z=vs[i*(ny+1)+j]
                cord('Knotted fringe',[(x,d,z),(x,d+.005,z-.031),(x+.005*sin(j),d,z-.077+.008*sin(j))],.005,olive)
    else:
        cord('Rolled hem',vs[::ny+1],.012,cream)


blanket(False)
blanket(True)
bpy.ops.object.select_all(action='DESELECT')
for o in scene.objects:
    if o.type=='CURVE':
        o.select_set(True)
        bpy.context.view_layer.objects.active=o
bpy.ops.object.convert(target='MESH')
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Guest Bedroom.blend'))
for part,name in [(wall,'wall'),(frame,'bed'),(covers,'bedding')]:
    bpy.ops.object.select_all(action='DESELECT')
    # Batch by material after saving the fully editable original.
    for o in part.objects:
        if o.type != 'MESH':
            continue
        o.select_set(True)
        bpy.context.view_layer.objects.active=o
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    for o in part.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(public/(name+'.glb')),export_format='GLB',
                              use_selection=True,export_apply=True,export_yup=True,export_lights=True)

