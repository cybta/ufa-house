"""Blender 4.4 -b --factory-startup -P tools/furniture/living.py [-- --preview].
Local coordinates in metres, relative to the sectional, X towards the window.
"""
import bmesh
import bpy
import numpy as np
import random
import sys
from math import sin, cos, pi, exp
from mathutils import Vector, Matrix
from pathlib import Path

root = Path(__file__).resolve().parents[2]
assets = root / 'public/3dmodels/living'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rng = random.Random(37)
noise = np.random.default_rng(42)


def load(name, location=(0,0,0), angle=0):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=str(assets / (name+'.glb')))
    for ob in bpy.context.selected_objects:
        if not ob.parent:
            ob.matrix_world = Matrix.Translation(location) @ Matrix.Rotation(angle,4,'Z') @ ob.matrix_world


load('dining-set', (-.1,-3.405,0), -pi/2)
wood = bpy.data.materials['Satin walnut']
dining = list(scene.objects)


def material(name, color, rough=.85, pixels=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Base Color'].default_value = (*(color or (1,1,1)),1)
    if pixels is not None:
        h,w = pixels.shape[:2]
        im = bpy.data.images.new(name,w,h,alpha=False)
        data = np.ones((h,w,4),np.float32)
        data[:,:,:3] = np.clip(pixels[::-1]/255,0,1)
        im.pixels.foreach_set(data.ravel())
        im.update()
        im.pack()
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = im
        tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    return m


def weave(n, color, strength):
    y,x = np.indices((n,n))
    shade = noise.normal(0,8,(n,n)) + noise.normal(0,4,(1,n))
    shade += strength*(np.cos(x*pi/3)+.55*np.sin(y*pi/2)*np.cos(x*pi/6))
    return np.array(color)+shade[:,:,None]


linen = material('Flax',(),pixels=weave(384,[217,192,161],12))
# Same sRGB swatch as the TV lacquer, before adding yarn and pigment variation.
terracotta = list(bytes.fromhex('A65D40'))
rust = material('Dusty terracotta boucle',(),pixels=weave(384,terracotta,23))
wool = material('Cinnamon wool',(),pixels=weave(384,[147,101,72],15))
ceramic = material('Wheel thrown stoneware',(),.44,weave(384,[222,193,154],1))
frame = material('Oiled walnut',(.108,.047,.022),.41)
straw = material('Dried oats',(.52,.298,.117))
binding = material('Rug binding',(.43,.279,.169))
rug = material('Striped woven carpet',(1,1,1),.96)
tree = rug.node_tree
carpet = tree.nodes.new('ShaderNodeTexImage')
carpet.image = bpy.data.images.load(str(root/'ref/Models/living-room/Carpet-texture.png'))
tree.links.new(carpet.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])


def mesh(name, mat, nx, ny, point, repeat=(1,1)):
    vs,fs,uv = [],[],[]
    for j in range(ny+1):
        for i in range(nx+1):
            u,v = i/nx,j/ny
            k = len(vs)
            vs.append(point(u,v))
            uv.append((u*repeat[0],v*repeat[1]))
            if i and j:
                fs.append((k-nx-2,k-nx-1,k,k-1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs,[],fs)
    layer = me.uv_layers.new()
    for loop in me.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name,me)
    scene.collection.objects.link(ob)
    me.materials.append(mat)
    return ob


def box(name, pos, size, mat, radius=.003):
    bpy.ops.mesh.primitive_cube_add(location=pos)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(mat)
    bevel = ob.modifiers.new('Soft edge','BEVEL')
    bevel.width,bevel.segments = radius,3
    ob.modifiers.new('Normals','WEIGHTED_NORMAL')
    return ob


def gouache(name, paint):
    height,width = paint.shape[:2]
    for n,amp in [(12,6),(48,4),(256,3),(768,6)]:
        a = noise.normal(0,amp,(n,n))
        def smooth(row):
            return np.interp(np.arange(height)*n/height, np.arange(n), row)
        paint += np.apply_along_axis(smooth,0,np.apply_along_axis(smooth,1,a))[:,:width,None]
    return material(name,(),pixels=paint)


for side in [-1,1]:
    cx = side*.556
    y,x = np.indices((768,768))/768
    paint = np.full((768,768,3),[224,193,158],float)
    if side < 0:
        paint[(np.hypot(x-1,y+.18)>.69)&(np.hypot(x+.06,y-.77)>.45)] = terracotta
        paint[np.hypot(x-.45,y-1.04)<.302] = [65,45,34]
        paint[y>.77+.085*np.cos(5*x)] *= .91
    else:
        paint[np.hypot(x+.05,y-.95)<.46] = [200,154,111]
        arch = (x>.39)&(np.hypot(x-.78,np.minimum(y-.48,0))<.39)
        paint[arch] = [75,52,39]
        paint[np.hypot(x-1.03,np.minimum(y-.81,0))<.34] = [196,147,105]
        paint[np.hypot(x-.48,np.minimum(y-.84,0))<.249] = terracotta
    art = gouache('Earth studies '+str(side),paint)
    box('Gallery frame',(cx,.436,1.55),(1.05,.045,1.02),frame)
    box('Cotton mount',(cx,.412,1.55),(1.015,.005,.985),ceramic,.001)
    mesh('Gouache',art,1,1,lambda u,v:(cx+.987*(u-.5),.408,1.55+.957*(v-.5)))

box('Bound edge',(-.67,-1.27,.006),(1.92,1.68,.012),binding,.005)
mesh('Woven pile',rug,1,1,lambda u,v:(-1.625+1.91*u,-2.105+1.67*v,.0125))


def pot(x,y,z,profile):
    def point(u,v):
        r,h = profile[round(v*(len(profile)-1))]
        return x+r*cos(2*pi*u), y+r*sin(2*pi*u), z+h
    mesh('Stoneware',ceramic,64,len(profile)-1,point)


pot(-.55,-1.1,.3475,[(0,0),(.061,0),(.063,.009),(.094,.018),(.123,.038),
    (.136,.062),(.14,.08),(.137,.083),(.132,.082),(.125,.06),(.106,.04),(.073,.025),(0,.021)])
pot(-.1,-3.405,.75,[(0,0),(.065,0),(.071,.006),(.085,.021),(.096,.062),(.093,.116),
    (.083,.15),(.046,.179),(.039,.19),(.039,.214),(.034,.215),(.032,.19),(.04,.16),(0,.12)])

def thread(name,mat,radius,paths):
    cu = bpy.data.curves.new(name,'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 0
    cu.materials.append(mat)
    for path in paths:
        spline = cu.splines.new('POLY')
        spline.points.add(len(path)-1)
        for p,co in zip(spline.points,path):
            p.co = (*co,1)
    ob = bpy.data.objects.new(name,cu)
    scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    ob.select_set(False)


bpy.ops.object.select_all(action='DESELECT')
stems, husks = [],[]
for i in range(17):
    angle = i*2.4
    reach,h = rng.uniform(.04,.18),rng.uniform(.37,.55)
    def stalk(t):
        return (-.1+cos(angle)*reach*t*t,-3.405+sin(angle)*reach*t*t,.91+h*t)
    stems.append([stalk(j/16) for j in range(17)])
    for j in range(21):
        t = .7+j*.014
        a = j*2.4
        p = Vector(stalk(t))
        q = Vector(stalk(t+.05))+Vector((.013*cos(a),.013*sin(a),.007))
        husks.append([p,(p+q)/2+Vector((.002*cos(a),.002*sin(a),0)),q])
thread('Stalks',straw,.0016,stems)
thread('Seed heads',straw,.003,husks)

for sign in [-1,1]:
    def pillow(u,v):
        # Pinched corners and puckering along the seam
        a,b = u*2-1,v*2-1
        loft = max(0,(1-a*a)*(1-b*b))**.45
        depth = loft*(.098+.009*sin(25*a+4*b)*b**4+.007*cos(23*b)*a**4)
        return (.58*sign+.174*a*(1+.07*b*b)+.036*sign*b,
                -.252+.053*b-depth,.563+.171*b*(1+.075*a*a)-sign*.027*a)
    mesh('Embroidered cushion',rust,42,42,pillow,(2,2))
    def back(u,v):
        x,y,z = pillow(1-u,v)
        return x,2*(-.252+.053*(2*v-1))-y,z
    mesh('Cushion reverse',rust,22,22,back,(2,2))
    thread('Piping',rust,.003,[[pillow(i/42,j) for i in range(43)] for j in (0,1)]+
           [[pillow(j,i/42) for i in range(43)] for j in (0,1)])

# Folded wool over the bullnose of the chaise and down its front.
def throw(u,v):
    t = v*1.04
    fold = .024+.011*sin(25*u+3*t)+.006*cos(54*u-2*t)+.004*sin(11*u+7*t)
    a = min(pi/2,max(0,(t-.68)/.075))
    x = .46+.478*u+.025*sin(4*t+u)+.007*cos(19*t+u)
    y = -.356-min(t,.68)-(.075+fold)*sin(a)+.045*cos(6*u)*max(0,1-4*t)
    z = .343+(.075+fold)*cos(a)-max(0,t-.68-.075*pi/2)
    return x,y,z+.013*sin(13*u)*v**6


cloth = mesh('Folded throw',wool,70,56,lambda u,v:throw(1-u,v),(3,6))
cloth.modifiers.new('Hem','SOLIDIFY').thickness = .004
fringe = []
for i in range(92):
    x,y,z = throw(i/91,1)
    length = rng.uniform(.062,.078)
    fringe.append([(x+.003*sin(i+j),y+.002*cos(j+i),z-length*j/6) for j in range(7)])
thread('Twisted fringe',wool,.0023,fringe)

# Terrace openings are 140 and 160 cm wide. Keep 8 cm of fabric past each jamb.
for centre, width in [(-1.34,1.56),(-4.34,1.76)]:
    box('Headrail',(1.315,centre,2.51),(.065,width,.055),frame)
    for j in range(5):
        h = [.26,.235,.21,.18,.15][j]
        top = [2.54,2.315,2.11,2.015,1.94][j]
        def pleat(u,v):
            sag = .009*sin(4*pi*u)**2
            return (1.30-.016*j-.017*cos(pi*v)-.006*sin(38*u)-.024*sin(pi*v),
                    centre+width*(.5-u),top-h*(1-v)-sag)
        panel = mesh('Linen cascade',linen,64,14,pleat,(width/.26,h*4))
        panel.modifiers.new('Lining','SOLIDIFY').thickness = .003
        thread('Stitched hem',linen,.003,[[pleat(i/64,.03) for i in range(65)]])


def walnut(name, pos, size):
    """Run the dining set's walnut grain along the length of each board."""
    ob = box(name,pos,size,wood,.002)
    me = ob.data
    axis = size.index(max(size))
    for face in me.polygons:
        normal = max(range(3),key=lambda i:abs(face.normal[i]))
        along = axis if axis != normal else (axis+1)%3
        across = 3-normal-along
        for i in face.loop_indices:
            p = me.vertices[me.loops[i].vertex_index].co
            me.uv_layers.active.data[i].uv = (.5+p[along]/2.4,.5+p[across]/1.18+pos[1]*.23)
    return ob


# Round the four corners in plan independently of the smaller edge bevel.
top = walnut('Coffee table top',(-.57,-1.09,.325),(1.04,.61,.045))
bm = bmesh.new()
bm.from_mesh(top.data)
corners = [e for e in bm.edges if e.verts[0].co.z != e.verts[1].co.z]
bmesh.ops.bevel(bm,geom=corners,offset=.085,profile=.5,segments=16,affect='EDGES')
bm.to_mesh(top.data)
bm.free()
top.modifiers['Soft edge'].width = .009
top.modifiers['Soft edge'].segments = 5

# Taper from 46 mm to 30 mm, keeping both ends level against the top and rug.
for sx in (-1,1):
    for sy in (-1,1):
        leg = walnut('Coffee table leg',(-.57+sx*.305,-1.09+sy*.14,.1575),(.046,.046,.29))
        for vertex in leg.data.vertices:
            p = vertex.co
            if p.z < 0:
                p.x = p.x*30/46 + sx*.027
                p.y = p.y*30/46 + sy*.019


# Wrap the 120 x 210 cm hall opening through the full 35 cm of plaster.
for sign in [-1,1]:
    walnut('Door lining',(-2.425,-3.14+sign*.59,1.04),(.354,.02,2.08))
walnut('Soffit',(-2.425,-3.14,2.09),(.354,1.2,.02))
for face in [-2.239,-2.611]:
    for sign in [-1,1]:
        walnut('Walnut casing',(face,-3.14+sign*.622,1.043),(.018,.074,2.086))
    walnut('Walnut lintel',(face,-3.14,2.124),(.018,1.318,.074))

# A companion landscape centred on the radiator at world X = -7.60.
y,x = np.indices((768,640))/768
paint = np.full((768,640,3),[230,205,172],float)
paint[np.hypot(x-.49,y-.34)<.153] = terracotta
paint[y>.52-.16*np.cos(4*x)] = [195,149,109]
paint[y>.64+.17*np.cos(4.4*x)] = [137,87,59]
paint[y>.76-.14*np.cos(5*x-.58)] = terracotta
paint[y>.92+.115*np.cos(5*x)] = [70,49,38]
landscape = gouache('Evening hills',paint)
walnut('Landscape frame',(1.326,-2.79,1.45),(.044,.75,.9))
box('Linen mount',(1.302,-2.79,1.45),(.005,.717,.867),ceramic,.001)
mesh('Evening hills',landscape,1,1,lambda u,v:(1.298,-2.79+.664*(.5-u),1.45+.797*(v-.5)))

for ob in dining:
    bpy.data.objects.remove(ob,do_unlink=True)
for ob in scene.objects:
    if not ob.name.startswith('Coffee table '):
        ob['visualOnly'] = True
bpy.ops.export_scene.gltf(export_extras=True,filepath=str(assets/'accents.glb'),export_apply=True,
                          export_image_format='JPEG',export_jpeg_quality=92)

if '--preview' in sys.argv:
    load('sectional')
    load('tv-station',(-2.245,-.84,0),pi/2)
    load('dining-set',(-.1,-3.405,0),-pi/2)
    plaster = material('Buff',(.73,.57,.422))
    box('West',(0,.51,1.4),(5,.1,3),plaster)
    box('South',(-2.3,-1,1.4),(.1,5,3),plaster)
    box('Floor',(0,-2,-.051),(6,6,.1),wood)
    for y,width in [(0,1.28),(-3,1.92)]:
        box('North',(1.4,y,1.4),(.1,width,3),plaster)
    box('Lintel',(1.4,-1.34,2.46),(.1,1.4,.72),plaster)
    scene.world = bpy.data.worlds.new('Day')
    scene.world.color = (.65,.57,.48)
    bpy.ops.object.light_add(type='AREA',location=(1.68,-1.34,1.65))
    light = bpy.context.object
    light.rotation_euler = (0,pi/2,0)
    light.data.energy,light.data.size = 95,1.45
    bpy.ops.object.camera_add(location=(.94,-4.25,1.43))
    scene.camera = bpy.context.object
    scene.camera.rotation_euler = (Vector((-.87,0,1.08))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.lens = 26
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 5
    scene.render.resolution_x,scene.render.resolution_y = 900,560
    scene.render.filepath = str(root/'ref/Models/living-room/dining-view.png')
    bpy.ops.render.render(write_still=True)

