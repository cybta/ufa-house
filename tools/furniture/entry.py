"""Blender 4.4 -b --factory-startup -P tools/furniture/entry.py
Millimetres from the centre of the alcove's back wall. Depth faces the hall.
"""
from pathlib import Path
from math import sin, cos, pi
from random import Random
import bpy
from mathutils import Vector

assets = Path(__file__).resolve().parents[2] / 'public/3dmodels'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rand = Random(23)
bpy.ops.import_scene.gltf(filepath=str(assets/'living/dining-set.glb'))
wood = bpy.data.materials['Satin walnut']
linen = bpy.data.materials['Biscuit linen']
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)


def finish(name, rgb, rough=.54, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*[((c/255+.055)/1.055)**2.4 for c in bytes.fromhex(rgb)],1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    return m


sage = finish('Olive grey matte lacquer','89896C',.63)
gap = finish('Dark reveals','26211C')
back = finish('Recessed taupe lining','847461')
steel = finish('Blackened steel','292725',.38,.68)
gold = finish('Antique brass','C69B5F',.32,.75)
hide = finish('Espresso leather','422D23',.41)
sole = finish('Rubber sole','241F1D',.8)
suede = finish('Camel suede','A07452',.8)
charcoal = finish('Charcoal wool','343532',.94)
moss = finish('Moss knit','576248',.94)
stripe = finish('Oat stripe','B6AA86',.94)


def xyz(x,d,h):
    return Vector((x*.001,-d*.001,h*.001))


def box(name, mat, x,d,h, w,depth,height, radius=1.5):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz(x,d,h))
    ob = bpy.context.object
    ob.name = name
    dims = (w,depth,height)
    for vertex in ob.data.vertices:
        for i in range(3):
            vertex.co[i] *= dims[i]*.001
    ob.data.materials.append(mat)
    if mat in (wood,linen):
        uv = ob.data.uv_layers.active
        shift = rand.uniform(.15,.85)
        for face in ob.data.polygons:
            axes = [i for i in range(3) if abs(face.normal[i])<.5]
            a,b = sorted(axes,key=lambda i:dims[i],reverse=True)
            for loop in face.loop_indices:
                p = ob.data.vertices[ob.data.loops[loop].vertex_index].co
                uv.data[loop].uv = (.5+p[a]/2.85,shift+p[b]/1.41) if mat==wood else (p[a]*4,p[b]*4)
    if radius:
        bevel = ob.modifiers.new('Eased edges','BEVEL')
        bevel.width = min(radius,min(dims)*.48)*.001
        bevel.segments = 5 if radius>6 else 3
        ob.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return ob


def cord(name,mat,radius,paths):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius*.001
    data.bevel_resolution = 2
    for path in paths:
        spline = data.splines.new('POLY')
        spline.points.add(len(path)-1)
        for point,co in zip(spline.points,path):
            point.co = (*xyz(*co),1)
    ob = bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    data.materials.append(mat)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target='MESH')


# 1680 x 2800 recess. Leave 2 mm at the sides and a 4 mm ceiling tolerance.
for x in (-416,0,416):
    base = 2157 if x!=416 else 70
    box('Vertical reveal',gap,x,562,(2780+base)/2,4,4,2780-base,.3)
for z in (462,2158):
    box('Drawer reveal',gap,416,562,z,828,4,4,.3)
box('Tall carcass',gap,419,278,1426,834,544,2728)
box('Overhead carcass',gap,-419,278,2474,834,544,632)
box('Recessed plinth',sage,418,265,34,826,504,68)
for x in (-834,834):
    box('Scribe',sage,x,280,1398,8,560,2796)
box('Top trim',sage,0,281,2789,1662,562,14)
for i in range(4):
    x = (i-1.5)*416
    box('Push open overhead',sage,x,559,2470,411,18,619)
    if i>=2:
        box('Full length door',sage,x,559,1310,411,18,1691)
        box('Shoe drawer',sage,x,559,267,411,18,385)
        handle = 416 + (i-2.5)*48
        for z in (702,1122):
            box('Grip spacer',wood,handle,576,z,22,16,42,2)
        box('Walnut pull',wood,handle,592,912,32,16,514,3)

# Matching wood returns, full depth bench and a continuous open shoe bay.
box('Walnut divider',wood,0,277,1593,6,550,2378)
box('Recess backing',back,-416,10,1090,828,18,2180)
for x in (-816,-16):
    box('Veneered return',wood,x,290,1306,24,556,1698)
box('Niche canopy',wood,-416,289,2141,778,558,28)
for i in range(11):
    box('Walnut batten',wood,-766+i*70,36,1284,38,34,1690,2)
box('Shoe bay back',wood,-416,25,206,808,16,412)
box('Bench slab',wood,-416,292,415,824,552,32,3)
box('Upholstered seat',linen,-416,313,461,770,514,60,14)
for x in (-813,-19):
    for d in (57,541):
        box('Bench leg',steel,x,d,200,26,26,400,2)
    box('Lower stretcher',steel,x,299,48,22,478,23)
for x in (-696,-486,-276,-136):
    box('Hook plate',steel,x,57,1770,23,9,94,4)
    cord('Coat hook',steel,6,[[(x,59,1757),(x,109,1757),(x,117,1766),(x,117,1791)]])
    box('Hook cap',steel,x,117,1792,17,17,13,5)

# Leather crossbody bag, flap, strap and brass hardware.
box('Satchel',hide,-665,128,1197,224,84,165,24)
box('Envelope flap',hide,-665,169,1232,220,16,93,7)
box('Clasp',gold,-665,180,1188,29,7,17,3)
cord('Shoulder strap',hide,6,[[(-766,124,1255),(-703,96,1773),(-696,94,1779),
     (-689,96,1773),(-564,124,1255)]])
for x in (-766,-564):
    box('Strap keeper',gold,x,129,1267,18,16,24,4)


def cloth(name,mat,point,n=48,m=32):
    verts,faces = [],[]
    for j in range(m+1):
        for i in range(n+1):
            k = len(verts)
            verts.append(xyz(*point(i/n,j/m)))
            if i and j:
                faces.append((k-n-2,k-n-1,k,k-1))
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.materials.append(mat)
    for poly in data.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.modifiers.new('Fabric weight','SOLIDIFY').thickness = .002


# Soft scarf hanging over one peg.
for side in (-1,1):
    def scarf(u,v):
        wave = sin(17*u+v*3)
        return (-276+side*(4+47*v)+(u-.5)*(28+92*v)+12*sin(v*6),
                101+v*(44+side*22+13*wave+5*cos(31*u)),
                1783-v*(859+side*81)+8*wave)
    cloth('Wool scarf',charcoal,scarf)
    tassels=[]
    for i in range(30):
        x,d,z = scarf(i/29,1)
        tassels.append([(x,d,z),(x+2,d,z-18),(x+rand.uniform(-4,4),d+2,z-rand.uniform(43,58))])
    cord('Scarf fringe',charcoal,1.3,tassels)


# Folded knit with two woven stripes and a fringe over the seat edge.
def throw(u,v):
    a = max(0,min(pi/2,(v-.60)*7))
    fold = 9+5*sin(25*u+v)+3*cos(46*u-3*v)
    return (-740+286*u+13*sin(6*v+u),226+min(v,.60)*540+(27+fold)*sin(a),
            473+(27+fold)*cos(a)-max(0,v-.60-pi/14)*810+5*sin(9*u)*v)
cloth('Knit throw',moss,throw)
for start in (.91,.945):
    cloth('Contrast yarn',stripe,lambda u,v:(lambda x,d,h:(x,d+2,h))(*throw(u,start+v*.013)),48,2)
ends=[]
for i in range(74):
    x,d,z = throw(i/73,1)
    ends.append([(x,d,z),(x+1,d+1,z-13),(x+rand.uniform(-3,3),d,z-rand.uniform(29,40))])
cord('Twisted yarn',moss,1.15,ends)

# Round woven handbag resting on the folded textile.
cane = finish('Honey cane','BA8755',.7)
straw = finish('Woven raffia','D3AF76',.8)
cx,cz = -574,626
def circle(r,d):
    return [(cx+r*cos(i*pi/40), d, cz+r*sin(i*pi/40)) for i in range(81)]
cloth('Rattan body',hide,lambda u,v:(cx+120*cos(2*pi*u),322+99*v,cz+120*sin(2*pi*u)),64,2)
for d in (320,423):
    cloth('Wicker face',cane,lambda u,v:(cx+120*v*cos(2*pi*u),d,cz+120*v*sin(2*pi*u)),64,6)
    cord('Leather piping',suede,5,[circle(119,d)])
cord('Coiled raffia',straw,2.1,[circle(r,425) for r in range(5,117,6)])
cord('Basket ribs',cane,1.8,[[(cx+r*cos(i*pi/24),425+2*cos(r*pi/6+i*pi),cz+r*sin(i*pi/24))
    for r in range(17,117,3)] for i in range(48)])
for d in (323,419):
    cord('Palm handle',suede,7,[[(cx+34*cos(i*pi/32),d,cz+109+68*sin(i*pi/32)) for i in range(33)]])
box('Leather tab',suede,cx,431,cz+82,28,8,90,4)
box('Brass stud',gold,cx,436,cz+55,10,3,10,1)

# Cross sections give the soles and uppers the same rounded toe.
def shoe(name,mat,x,sections):
    def point(u,v):
        d,w,base,cap=sections[round(v*(len(sections)-1))]
        a=2*pi*u
        def rounded(t):
            return abs(t)**.6*(1 if t>0 else -1)
        return x+w*rounded(cos(a)),d,(base+cap+(cap-base)*rounded(sin(a)))/2
    cloth(name,mat,point,28,len(sections)-1)

for x,mat in [(-682,hide),(-546,hide),(-314,suede),(-184,suede)]:
    boot = mat==hide
    outline=[(194,1,69),(199,32,89),(211,44,102),(260,48,119),(314,45,119),
             (365,52,79),(412,53,64),(438,46,57),(454,30,49),(460,1,29)]
    shoe('Rubber sole',sole,x,[(d,w+1,1,20) for d,w,_ in outline])
    shoe('Upper',mat,x,[(d,w,16,h) for d,w,h in outline])
    h = 146 if boot else 71
    box('Collar',mat,x,250,86+h/2,99,112,h,24)
    box('Lining',sole,x,250,86+h,74,85,5,2)
    if not boot:
        cord('Laces',linen,2,[[(x-24,322+j*8,114-j*6),(x+24,322+j*8,114-j*6)] for j in range(4)])

bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()
points = [o.matrix_world@v.co for o in scene.objects for v in o.evaluated_get(graph).data.vertices]
for row,limit in zip(zip(*points),[(-.84,.84),(-.60,0),(0,2.8)]):
    assert min(row)>=limit[0]-.0001 and max(row)<=limit[1]+.0001, (min(row),max(row))
bpy.ops.export_scene.gltf(filepath=str(assets/'entry-wardrobe.glb'), export_apply=True,
                          export_image_format='JPEG', export_jpeg_quality=92)

