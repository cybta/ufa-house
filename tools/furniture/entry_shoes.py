"""Blender 4.4 -b --factory-startup -P tools/furniture/entry_shoes.py [-- --render]
Millimetres from the middle of the radiator wall. Depth faces the wardrobe.
"""
from pathlib import Path
from math import sin, cos, pi
from random import Random
import sys
import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
assets = root / 'public/3dmodels'
out = root / 'ref/entrance-plan'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rand = Random(31)
noise = np.random.default_rng(42)
bpy.ops.import_scene.gltf(filepath=str(assets/'living/dining-set.glb'))
wood = bpy.data.materials['Satin walnut']
for obj in list(scene.objects):
    bpy.data.objects.remove(obj,do_unlink=True)


def finish(name, rgb, rough=.55, pixels=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*[((c/255+.055)/1.055)**2.4 for c in bytes.fromhex(rgb)],1)
    bs.inputs['Roughness'].default_value = rough
    if pixels is not None:
        h,w = pixels.shape[:2]
        im = bpy.data.images.new(name,w,h,alpha=False)
        rgba = np.ones((h,w,4),np.float32)
        rgba[:,:,:3] = np.clip(pixels[::-1]/255,0,1)
        im.pixels.foreach_set(rgba.ravel())
        im.update()
        im.pack()
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = im
        tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    return m


def pos(x,d,h):
    return Vector((x*.001,-d*.001,h*.001))


def mesh(name, mat, vertices, faces, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.materials.append(mat)
    for p in data.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    return ob


def soften(ob,r):
    b = ob.modifiers.new('Soft edge','BEVEL')
    b.width = r*.001
    b.segments = 3
    ob.modifiers.new('Face normals','WEIGHTED_NORMAL')


def box(name,mat,x,d,z,w,t,h,r=1):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos(x,d,z))
    ob = bpy.context.object
    ob.name = name
    dims = w,t,h
    ob.dimensions = [v*.001 for v in dims]
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(mat)
    if mat == wood:
        shift = rand.uniform(.16,.84)
        uv = ob.data.uv_layers.active
        for face in ob.data.polygons:
            a,b = sorted([i for i in range(3) if abs(face.normal[i])<.5],
                         key=lambda k:dims[k],reverse=True)
            for loop in face.loop_indices:
                p = ob.data.vertices[ob.data.loops[loop].vertex_index].co
                uv.data[loop].uv = (.5+p[a]/2.4,shift+p[b]/1.2)
    if r:
        soften(ob,r)
    return ob


def slab(name,mat,outline,back,front):
    n = len(outline)
    vs = [pos(x,d,z) for d in (back,front) for x,z in outline]
    fs = [list(reversed(range(n))),list(range(n,2*n))]
    fs += [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    ob = mesh(name,mat,vs,fs)
    soften(ob,1.3)
    return ob


def picture(name,mat,points):
    ob = mesh(name,mat,[pos(*p) for p in points],[(0,1,2,3)])
    uv = ob.data.uv_layers.new()
    for i,coord in enumerate([(0,0),(1,0),(1,1),(0,1)]):
        uv.data[i].uv = coord


sand = finish('Warm sand lacquer','EAC298',.55)
reveal = finish('Interior shadow','221912')
terra = finish('Burnished red clay','A65D40',.48)
stem = finish('Olive stems','59452B')
leaf = [finish('Olive foliage',s) for s in ('586136','81804C','414B29')]
cream = finish('Ivory buds','F9E2B8')
# 720 x 270 x 1360. Sides run to the floor around the inset walnut plinth.
for x in (80,780):
    box('Walnut cheek',wood,x,136,670,20,270,1340,1.6)
box('Top',wood,430,136,1350,720,270,20,1.6)
box('Plinth',wood,430,235,38,680,18,76)
box('Carcass',reveal,430,125,707,680,246,1266)
for i in range(4):
    z = 78+i*315
    edge = [(92,z),(768,z),(768,z+311),(509,z+311),(504,z+309),(487,z+292),
            (482,z+290),(378,z+290),(373,z+292),(356,z+309),(351,z+311),(92,z+311)]
    slab('Recessed finger pull',sand,edge,251,270)

# Hand-thrown vase with a rolled lip and hollow neck.
profile = [(0,0),(44,0),(49,3),(61,18),(70,39),(72,62),(68,86),(60,101),
           (46,115),(32,124),(27,133),(27,166),(30,171),(29,175),(22,175),
           (21,168),(21,135),(32,114),(0,98)]
verts = [pos(315+r*cos(i*pi/32),132-r*sin(i*pi/32),1360+h)
         for r,h in profile for i in range(64)]
faces = [(k+i,k+(i+1)%64,k+(i+1)%64+64,k+i+64)
         for k in range(0,len(verts)-64,64) for i in range(64)]
vase = mesh('Terracotta bottle',terra,verts,faces,True)
vase.modifiers.new('Wheel finish','SUBSURF').levels = 1

# Small branches with folded lanceolate leaves and clusters of ivory flowers.
groups = {mat:([],[]) for mat in [stem,*leaf,cream]}
def grid(mat,n,m,point):
    vs,fs = groups[mat]
    for j in range(m+1):
        for i in range(n+1):
            k = len(vs)
            vs.append(point(i/n,j/m))
            if i and j:
                fs.append((k-n-2,k-n-1,k,k-1))


def twig(a,b,r):
    axis = (b-a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    grid(stem,8,1,lambda s,t:a.lerp(b,t)+(u*cos(2*pi*s)+v*sin(2*pi*s))*(r*.001)*(1-.38*t))


for k,(dx,dd,h) in enumerate([(-152,18,225),(-82,-57,187),(-37,31,255),
                               (57,-33,215),(111,18,305),(146,52,153),(12,58,185)]):
    start = pos(315+dx*.045,132+dd*.08,1516)
    def branch(t):
        return start+pos(dx*t+8*sin(k*t),dd*t,h*t-18*t*t)
    for j in range(8):
        twig(branch(j/8),branch((j+1)/8),1.85-.15*j)
        if j<2:
            continue
        a = branch(j/8)
        side = (-1)**j
        b = a+pos(side*rand.uniform(14,32),rand.uniform(-15,15),rand.uniform(18,34))
        twig(a,b,.8)
        if (j+k)%4:
            axis = (b-a).normalized()
            cross = Vector((axis.z,rand.uniform(-.7,.7),-axis.x)).normalized()
            length = rand.uniform(32,53)*.001
            grid(rand.choice(leaf),8,4,lambda s,t:b+axis*s*length+
                 sin(pi*s)*(cross*(t-.5)*.016+Vector((0,.009*abs(t-.5),.004))))
        else:
            for _ in range(5):
                c = b+pos(rand.uniform(-8,8),rand.uniform(-6,6),rand.uniform(3,14))
                twig(b,c,.45)
                grid(cream,8,5,lambda s,t:c+pos(3*cos(s*2*pi)*sin(pi*t),
                    3*sin(s*2*pi)*sin(pi*t),5*cos(pi*t)))
    twig(branch(1),branch(1)+pos(0,0,3),.45)
for mat,(vs,fs) in groups.items():
    mesh(mat.name,mat,vs,fs,True)

# One moulded rubber mat centred on the front door. The tile surface is 2 mm up.
rubber = finish('Charcoal rubber','27292A',.69)
tread = finish('Rubber tread','383B3C',.78)
def mat_ring(w,d,r,h):
    return [pos(470+sx*(w/2-r)+r*cos(a),750+sd*(d/2-r)+r*sin(a),h)
            for corner,(sx,sd) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)])
            for a in [(corner+i/8)*pi/2 for i in range(9)]]

# Sloped perimeter, raised lip and recessed dirt channels.
rings = [mat_ring(*row) for row in [
    (580,780,20,2), (580,780,20,3), (564,764,15,7),
    (549,749,12,8), (546,746,11,8), (540,740,9,5)]]
n = len(rings[0])
faces = [(k*n+i,(k+1)*n+i,(k+1)*n+(i+1)%n,k*n+(i+1)%n)
         for k in range(len(rings)-1) for i in range(n)]
faces.append(list(reversed(range(5*n,6*n))))
mesh('Rubber entrance mat',rubber,sum(rings,[]),faces)

# Split the scraper ribs into four banks with three drainage grooves.
vertices, faces = [], []
for i in range(37):
    for j in range(4):
        x,d = 470+(i-18)*14,750+(j-1.5)*181
        start = len(vertices)
        for z,w,l in [(5,10,173),(8.5,7,170)]:
            vertices.extend(pos(x+sx*w/2,d+sd*l/2,z)
                            for sx,sd in [(1,1),(-1,1),(-1,-1),(1,-1)])
        faces.extend((start+k,start+k+4,start+4+(k+1)%4,start+(k+1)%4) for k in range(4))
        faces.append(tuple(start+k for k in (7,6,5,4)))
soften(mesh('Scraper ribs',tread,vertices,faces),.8)

def export(name):
    bpy.ops.export_scene.gltf(filepath=str(assets/(name+'.glb')),export_apply=True,
                              use_selection=True,export_image_format='JPEG',export_jpeg_quality=94)


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:
        ob.select_set(True)


main = set(scene.objects)
select(main)
export('entry-shoes')
if '--shoes-only' in sys.argv:
    sys.exit(0)

# Alternate portrait above the radiator, in an oak-coloured walnut frame.
y,x = np.indices((960,640))/960
paint = np.full((960,640,3),[226,196,160],float)
paint[x<.26+.18*np.sin(5*y+1.1)] = [144,142,107]
paint[((x-.37)**2/.125**2+(y-.32)**2/.169**2<1)|
      ((x-.237)**2+(y-.397)**2<.072**2)] = [70,53,42]
paint[((x-.42)**2/.09**2+(y-.34)**2/.135**2<1)|
      ((abs(x-.388)<.057)&(y>.38)&(y<.68))|
      ((x-.38)**2/.25**2+(y-.94)**2/.38**2<1)] = [199,145,103]
paint[(x-.51)**2/.177**2+(y-.98)**2/.36**2<1] = [167,87,56]
paint += noise.normal(0,5,x.shape)[:,:,None]
box('Portrait frame',wood,-440,17,1360,570,30,850,2)
box('Deckle mount',finish('Cotton paper','F7E5CB'),-440,32,1360,545,3,825)
picture('Profile',finish('Gouache','FFFFFF',.91,paint),
        [(-680,34,1000),(-200,34,1000),(-200,34,1720),(-680,34,1720)])
art = set(scene.objects)-main
select(art)
export('entry-print')

# Optional Cycles stills use the same entrance geometry and a warm lighting setup.
if '--render' in sys.argv:
    out.mkdir(parents=True, exist_ok=True)
    def load(name,x,d,h,yaw=0):
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.import_scene.gltf(filepath=str(assets/(name+'.glb')))
        from mathutils import Matrix
        for obj in bpy.context.selected_objects:
            if obj.parent is None:
                obj.matrix_world = Matrix.Translation(pos(x,d,h)) @ Matrix.Rotation(yaw,4,'Z') @ obj.matrix_world

    load('house-finished',-2510,400,-600,pi/2)
    load('entry-wardrobe',0,1800,0,pi)
    load('radiators/700',-440,100,400)
    load('living/tv-station',-4560,-355,0,pi)
    load('stair-railing',4990,-4100,-600)
    plaster = finish('Warm limewash','ECDCC7',.91)
    for obj in scene.objects:
        for slot in obj.material_slots:
            if slot.material and slot.material.name.startswith('wall-f1'):
                slot.material = plaster
    # Ground outside the entry.
    box('Paving',finish('Outdoor stone','B6AA91'),3820,600,-610,5400,8900,20)
    # Mirror centred on the radiator. The opposite cabinetry remains in reflections.
    def arch(r,z):
        return [(-440-r,z),(-440+r,z)]+[(-440+r*cos(i*pi/96),1550+r*sin(i*pi/96)) for i in range(97)]
    rim = slab('Arched walnut frame',finish('Dark walnut','65432E'),arch(290,810),3,31)
    silver = finish('Silvered glass','F5F5F2',.018)
    silver.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
    glass = slab('Glass',silver,arch(275,825),31,34)

    scene.world = bpy.data.worlds.new('Outdoor daylight')
    scene.world.color = (.58,.56,.49)
    def light(x,d,z,target,power,size,rgb):
        bpy.ops.object.light_add(type='AREA',location=pos(x,d,z))
        lamp = bpy.context.object
        lamp.rotation_euler = (pos(*target)-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy = power
        lamp.data.size = size
        lamp.data.color = rgb

    light(1520,810,1630,(0,260,650),145,1.3,(1,.86,.69))
    light(-170,805,2650,(0,300,130),56,1.22,(1,.74,.51))
    light(-1980,980,2400,(-1100,680,600),63,1.5,(1,.82,.62))
    light(-4800,900,4500,(-3500,800,600),245,2,(1,.89,.73))
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 18
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 7
    scene.render.resolution_x,scene.render.resolution_y = 1000,1280
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -1.05
    scene.view_settings.look = 'AgX - Medium High Contrast'
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    for name,eye,target,lens,clip in [
        ('arched-mirror',(0,2690,1050),(0,0,1050),34,1.56),
        ('framed-print',(825,1160,1110),(-415,100,1030),16,.025)]:
        if '--print-only' in sys.argv and name != 'framed-print':
            continue
        for obj in art:
            obj.hide_render = name=='arched-mirror'
        glass.hide_render = rim.hide_render = name=='framed-print'
        cam.location = pos(*eye)
        cam.rotation_euler = (pos(*target)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens = lens
        cam.data.clip_start = clip
        scene.render.filepath = str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)

