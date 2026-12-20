"""Blender 4.4: -b --factory-startup -P tools/furniture/utility_cabinets.py
Dimensions in mm. Both origins sit on the back wall at the cabinet base.
"""
from pathlib import Path
from math import cos, sin, pi
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
folder = root / 'ref/Models/tility-room-closets'
folder.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
with bpy.data.libraries.load(str(root / 'ref/Models/table-chairs/Table.blend')) as (_, data):
    data.materials = ['Satin walnut']
wood = data.materials[0]


def finish(name, rgb, rough=.5, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*rgb,1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    return m


shade = finish('Dark joints', (.014,.01,.007))
steel = finish('Stainless steel', (.54,.56,.58),.24,1)
graphite = finish('Graphite', (.028,.027,.026),.27,.45)
linen = finish('Flax', (.72,.574,.412),.93)
hem = finish('Bound edge', (.54,.39,.245),.85)
cream = finish('Stoneware', (.78,.66,.5),.44)
green = finish('Sage leaves', (.161,.219,.108),.72)
olive = finish('Olive leaves', (.235,.282,.145),.7)
twig = finish('Stems', (.15,.117,.045))
amber = finish('Amber resin', (.23,.057,.009),.16,.19)
diffuser = finish('Warm white diffuser', (1,.65,.27))
p = diffuser.node_tree.nodes['Principled BSDF']
p.inputs['Emission Color'].default_value = (1,.50,.17,1)
p.inputs['Emission Strength'].default_value = 3.5


def shape(name,verts,faces,mat,smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(p)*.001 for p in verts],[],faces)
    me.update()
    me.materials.append(mat)
    for f in me.polygons:
        f.use_smooth = smooth and len(f.vertices)==4
    obj = bpy.data.objects.new(name,me)
    scene.collection.objects.link(obj)
    return obj


def panel(name,x,y,z,w,d,h,mat=wood,r=1.1,vertical=True):
    bpy.ops.mesh.primitive_cube_add(size=1,location=Vector((x,y,z))*.001)
    o = bpy.context.object
    o.name = name
    o.dimensions = Vector((w,d,h))*.001
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat)
    if mat==wood:
        for f in o.data.polygons:
            for i in f.loop_indices:
                a,b,c = o.data.vertices[o.data.loops[i].vertex_index].co
                # The table veneer isn't seamless. Keep each board on one sheet
                # and run a continuous cut across pairs of adjacent doors.
                if vertical:
                    u = c / max(1.76, h*.00104) + .5
                    v = (a+x*.001 if abs(f.normal.y)>.5 else b) / 1.13 + .5
                else:
                    u = a / 1.76 + .5
                    v = (c if abs(f.normal.y)>.5 else b) / 1.13 + .5
                o.data.uv_layers.active.data[i].uv = (u,v)
    if r:
        for f in o.data.polygons:
            f.use_smooth=True
        mod=o.modifiers.new('Softened edges','BEVEL')
        mod.width=r/1000
        mod.segments=3
        mod.harden_normals=True
        o.modifiers.new('Panel normals','WEIGHTED_NORMAL')


def loft(name,rings,mat,closed=False):
    n=len(rings[0])
    faces=[]
    for i in range(len(rings) if closed else len(rings)-1):
        a,b=i*n,(i+1)%len(rings)*n
        for j in range(n):
            k=(j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    if not closed:
        faces.extend([tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))])
    return shape(name,sum(rings,[]),faces,mat)


def lathe(name,x,y,z,profile,mat,front=False,n=36,closed=False):
    rings=[]
    for h,r in profile:
        rings.append([(x+r*cos(a),y-h,z+r*sin(a)) if front else (x+r*cos(a),y+r*sin(a),z+h)
                      for a in [2*pi*i/n for i in range(n)]])
    return loft(name,rings,mat,closed)


def cord(name,pts,radius,mat,loop=False):
    data=bpy.data.curves.new(name,'CURVE')
    data.dimensions='3D'
    data.bevel_depth=radius*.001
    data.bevel_resolution=1
    spline=data.splines.new('POLY')
    spline.points.add(len(pts)-1)
    for p,co in zip(spline.points,pts):
        p.co=(*[a*.001 for a in co],1)
    spline.use_cyclic_u=loop
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    data.materials.append(mat)


def save(name):
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active.region_3d
            view.view_location=(0,-.24,.9 if name=='toilet-cabinet' else 1.4)
            view.view_distance=2.7 if name=='toilet-cabinet' else 3.9
            view.view_rotation=Vector((.32,1,-.07)).to_track_quat('-Z','Y')
            area.spaces.active.overlay.show_overlays=False
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(name+'.blend')))
    bpy.ops.object.select_all(action='DESELECT')
    parts=[o for o in scene.objects if o.type in ('MESH','CURVE')]
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.context.object.name=name
    bpy.ops.export_scene.gltf(filepath=str(root/'public/3dmodels'/(name+'.glb')),
                              export_format='GLB',export_lights=True)
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj,do_unlink=True)


# Over the concealed cistern. Two full-height fronts and a recessed lit niche.
for side in (-1,1):
    panel('Gable',side*440,-188,898,18,376,1796)
    panel('Flush door',side*225,-389,1125,446,20,1340,r=1.6)
panel('Carcase back',0,-9,897,862,18,1794,vertical=False)
panel('Niche base',0,-208,9,862,380,18,vertical=False)
panel('Niche soffit',0,-208,442,862,380,18,vertical=False)
panel('Shadow reveal',0,-372,1124,861,8,1340,shade)
panel('LED channel',0,-292,430,832,20,6,graphite)
panel('Diffuser',0,-292,426,826,16,3,diffuser)
for x in (-.26,0,.26):
    light=bpy.data.lights.new('Shelf wash','POINT')
    light.energy=.006
    light.color=(1,.54,.24)
    light.use_custom_distance=True
    light.cutoff_distance=.51
    light.shadow_soft_size=.06
    o=bpy.data.objects.new('Shelf wash',light)
    scene.collection.objects.link(o)
    o.location=(x,-.238,.368)

# Double-folded towels with a rolled edge and stitched end bands.
for level in range(2):
    cx=-228+level*5
    cz=47+level*58
    panel('Towel fold',cx,-216,cz,280,204,58,linen,24)
    for dz in (-13,13):
        panel('Towel edge',cx-126,-216,cz+dz,34,182,24,linen,11)
    for x in (cx+102,cx+108):
        cord('Woven band',[(x,-318,cz-10),(x,-318,cz+10),(x,-315,cz+20),
              (x,-306,cz+27),(x,-294,cz+29),(x,-138,cz+29)],.95,hem)

lathe('Amber soap',145,-227,18,[(0,38),(4,43),(11,44),(125,44),(134,41),
      (142,33),(147,17),(161,16)],amber)
lathe('Pump',145,-227,170,[(0,20),(26,20),(28,10),(50,10),(51,14),(57,14)],graphite)
panel('Dispenser spout',125,-227,224,61,13,7,graphite,3)
panel('Spout end',97,-227,220,7,12,10,graphite,2)
lathe('Vase',306,-179,18,[(0,32),(4,39),(11,42),(108,42),(119,38),(125,27),
      (136,26),(137,22),(130,21),(116,21)],cream)
lathe('Vase interior',306,-179,134,[(0,21),(1,21)],shade)
for i,(dx,dy,h) in enumerate([(-62,-20,125),(10,22,171),(72,-13,144)]):
    base=Vector((306,-179,137))
    direction=Vector((dx,dy,h))
    cord('Eucalyptus stem',[base,base+direction],1.3,twig)
    for j in range(7):
        a=base+direction*(.21+j*.12)
        sign=(-1)**j
        u=Vector((sign*31,(-1)**i*10,20))
        v=Vector((-sign*8,6,14))
        pts=[]
        for k in range(8):
            t=k/7
            m=a+u*t+Vector((0,-5*sin(pi*t),0))
            pts.extend([m+v*side*(.04+sin(pi*t)**.66) for side in (-1,0,1)])
        shape('Silver dollar leaf',pts,[(k,k+3,k+4,k+1) for k in range(21) if k%3<2],
              green if (i+j)%3 else olive)
        cord('Midrib',[pts[k] for k in range(1,23,3)],.4,twig)
save('toilet-cabinet')


# Laundry tower: 680 mm alcove, 2 mm fitting allowance per side.
white=finish('Porcelain enamel',(.81,.8,.775),.27)
glass=finish('Smoked glass',(.018,.022,.025),.095,.41)
rope=finish('Cotton rope',(.58,.42,.25),.9)
for side in (-1,1):
    panel('Full side',side*329,-305,1398,18,610,2796)
    panel('Upper door',side*160,-599,2100,316,20,1388,r=1.6)
    panel('Telescopic runner',side*311,-421,445,12,784,21,steel)
    panel('Tray lip',side*300,-428,448,11,765,34)
panel('Tower back',0,-8,1400,640,16,2792,shade)
panel('Upper reveal',0,-577,2098,640,11,1392,shade)
panel('Pull-out tray',0,-425,432,590,768,16,vertical=False)
panel('Tray front',0,-820,439,630,20,40,vertical=False)
panel('Appliance platform',0,-303,485,640,582,32,vertical=False)
panel('Top shelf',0,-313,1393,640,594,19,vertical=False)
panel('Plinth',0,-544,34,640,18,68,vertical=False)
panel('Base drawer',0,-599,243,634,20,346,r=1.5)
for x in (-242,242):
    for y in (-108,-530):
        lathe('Levelling foot',x,y,501,[(0,22),(11,22)],graphite,n=12)
panel('Enamel shell',0,-301,932,596,526,840,white,10)
panel('Front apron',0,-572,869,594,22,710,white,5)
panel('Console',0,-572,1288,594,23,125,white,5)
panel('Detergent drawer',-191,-585,1288,196,5,116,white,2)
panel('Finger recess',-192,-589,1284,137,5,27,graphite,2)
panel('Drawer grip',-192,-594,1297,145,10,9,white,3)
panel('Display',150,-585,1304,130,6,63,glass,2)
for i in range(3):
    panel('Function key',107+i*44,-586,1255,36,5,12,white,2)
for z in (1283,1320):
    lathe('Power switch',256,-583,z,[(0,14),(3,14),(5,12)],steel,True,24)
    lathe('Power key',256,-588,z,[(0,11),(1,11)],white,True,24)
lathe('Program dial',-4,-583,1290,[(0,37),(3,37),(5,32),(20,32),(23,29)],steel,True,48)
lathe('Knob face',-4,-606,1290,[(0,27),(1,27)],white,True,48)
panel('Index',-4,-608,1310,2,1,11,graphite,0)
for i in range(7):
    for side in (-1,1):
        panel('Cycle mark',-4+side*58,-584,1251+i*13,14+(i%3)*5,1,1.5,graphite,0)

# Concentric door, rubber boot and inset dark window.
def port(name,profile,mat,loop=True):
    lathe(name,0,-582,905,profile,mat,True,72,loop)


port('Chrome bezel',[(0,239),(6,244),(14,244),(18,241),(20,233),(8,231)],steel)
port('Porthole',[(8,232),(16,237),(24,234),(31,224),(35,182),(32,171),(18,163),(5,163)],graphite)
port('Gasket',[(5,170),(29,171),(31,165),(26,157),(14,151),(5,150)],shade)
port('Inner rim',[(6,154),(16,155),(19,151),(16,148),(7,147)],steel)
port('Window',[(1,146),(16,149),(23,135),(32,105),(40,62),(42,12)],glass,False)
lathe('Filter access',211,-583,597,[(0,41),(1,41),(2,40)],white,True,40)

# Coiled cotton basket on the extended pull-out.
panel('Basket base',137,-714,447,229,155,14,rope,6)
for layer in range(8):
    pts=[]
    for q,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for i in range(7):
            a=pi*.5*(q+i/6)
            radius=30+layer*.62
            pts.append((137+sx*85+radius*cos(a),-714+sy*47+radius*sin(a),446+layer*10.4))
    cord('Coiled rim',pts,5.6,rope if layer%2 else hem,True)
save('laundry-tower')

