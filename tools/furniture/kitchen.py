"""Run in Blender 4.4. Revise the kitchen fronts without resizing the CAD assembly."""
from pathlib import Path
import math
import bpy
from mathutils import Matrix, Vector

root=Path(__file__).resolve().parents[2]
folder=root/'ref/Models/kitchen'
glb=root/'public/3dmodels/kitchen-revised.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.length_unit='MILLIMETERS'
bpy.ops.import_scene.fbx(filepath=str(folder/'Kitchen-final.fbx'))
original=list(s.objects)

upright=Matrix.Rotation(-math.pi/2,4,'X')

def bounds(points):
    return [(round(min(axis)*1000),round(max(axis)*1000)) for axis in zip(*points)]
source=bounds(upright@o.matrix_world@v.co for o in original if o.type=='MESH' for v in o.data.vertices)

def group(name):
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
    return col
def move(o,col):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
cases=group('01  Original cabinet cases')
tall=group('02  Pantry and oven tower')
lower=group('03  Base doors and drawers')
upper=group('04  Upper doors and corner')
hardware=group('05  Finger pulls')
equipment=group('06  Appliances and worktop')
studio=group('Studio')

def material(name,rgb,rough=.45,metal=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    c=tuple(((v/255+.055)/1.055)**2.4 for v in rgb)+(1,)
    m.diffuse_color=c
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=c
    p.inputs['Roughness'].default_value=rough
    if not metal: p.inputs['Specular IOR Level'].default_value=.22
    p.inputs['Metallic'].default_value=metal
    return m
putty=material('Warm greige lacquer',(194,187,172))
wood=material('Satin American walnut',(116,80,56),.42)
wall=material('Honed beige quartzite',(192,171,149),.42)
glass=material('Obsidian appliance glass',(30,30,31),.21,.17)
graphite=material('Graphite sink and hood',(50,49,48),.36,.35)
steel=material('Brushed nickel',(172,170,165),.3,.77)
pull=material('Dark bronze tab',(69,61,52),.32,.68)
finishes=[]
for mat,file in [(wood,'walnut.jpg'),(wall,'quartzite.png')]:
    t=mat.node_tree
    tex=t.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(folder.parent/'Office'/file))
    tex.location=(-550,280)
    t.links.new(tex.outputs['Color'],t.nodes.get('Principled BSDF').inputs['Base Color'])
    finishes.append(tex.image)

def finish(ob,m,col,radius=.00095):
    move(ob,col)
    me=ob.data
    me.materials.clear()
    me.materials.append(m)
    me.update()
    if m==wall:
        # Unfold the two faces around the inside corner. Rotate the portrait
        # slab along the run, preserving its aspect ratio and vein continuity.
        layer=me.uv_layers.active or me.uv_layers.new()
        for loop in me.loops:
            x,y,z=ob.matrix_world@me.vertices[loop.vertex_index].co
            along=(x+.550 if ob.name=='Back panel' else 2.339+1.239-y)
            layer.data[loop.index].uv=(.40+(z-.88)/2.895,.99-along/3.86)
    if m==wood:
        # Separate the surfaces at the inside corner so UVs can turn 90 degrees.
        is_top=ob.name=='counter top'
        seam=.650 if is_top else .930
        if ob.name in ('counter top','Body143'):
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                  plane_co=(0,seam-ob.location.y,0),plane_no=(0,1,0),dist=.000001)
            bm.to_mesh(me)
            bm.free()
            me.update()
        layer=me.uv_layers.active or me.uv_layers.new()
        for f in me.polygons:
            center=ob.matrix_world@f.center
            across=center.y<seam-.00001 and center.x>1.19
            for j in f.loop_indices:
                x,y,z=ob.matrix_world@me.vertices[me.loops[j].vertex_index].co
                if not is_top and abs(f.normal.z)<.7:
                    # Veneer runs up all doors and exposed end panels.
                    u=.10+(z-1.54)/1.2
                    v=(x+.56)/2.40 if abs(f.normal.y)>.7 else (y+.23)/1.52
                elif across:
                    u=(y+.27)/1.24
                    v=(x-1.18)/.65 if abs(f.normal.z)>.7 else (z-.82)/.12
                else:
                    u=(x+.58)/2.42
                    v=.17+(y-.635)/1.20 if abs(f.normal.z)>.7 else .17+(z-.844)/1.20
                layer.data[j].uv=(u,v)

    if radius:
        cabinet=col in (cases,tall,lower,upper) or ob.name=='counter top'
        b=ob.modifiers.new('1 mm chamfer' if cabinet else 'Edge radius','BEVEL')
        b.width=.001 if cabinet else radius
        b.segments=1 if cabinet else 3
        b.harden_normals=True
        ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return ob

replace={'Body1','Body2','Body1.001','Body2.001','Body3','Body4','mid section','Sink','Door - under Gas','Door Gas','Drawer under Overn 1','Drawer under Overn 2',
         'Body129','Body126','Body127','Body128','Body131','Body132','Body133','Body134','Body146','Body147','Body149'}
assert replace.issubset({o.name for o in original})
for ob in original:
    if ob.type!='MESH': continue
    if ob.name in replace:
        bpy.data.objects.remove(ob,do_unlink=True)
        continue
    transform=upright@ob.matrix_world
    ob.parent=None
    ob.matrix_world=Matrix.Identity(4)
    me=ob.data
    me.transform(transform)
    mid=Vector([(min(a)+max(a))/2 for a in zip(*[v.co for v in me.vertices])])
    me.transform(Matrix.Translation(-mid))
    ob.matrix_world=Matrix.Translation(mid)
    tag=me.materials[0].name
    m,col=putty,cases
    if 'Maple' in tag:
        m=wood
        if ob.name=='counter top': col=equipment
        if ob.name=='Body150': col=upper
    elif ob.name in ('Sink','Aspirateur'): m,col=graphite,equipment
    elif 'Opaque(63' in tag: m,col=glass,equipment
    elif 'Opaque(246' in tag: m,col=steel,equipment
    elif ob.name=='Door top Microwave': col=tall


    finish(ob,m,col,.00065 if col==equipment else .00095)
for ob in list(s.objects):
    if ob.type=='EMPTY': bpy.data.objects.remove(ob,do_unlink=True)

def block(name,col,limits,m,r=.0011):
    center=Vector([(a+b)/2000 for a,b in limits])
    dims=[(b-a)/1000 for a,b in limits]
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    ob=bpy.context.object
    ob.data.transform(Matrix.Diagonal((*dims,1)))
    ob.name=name
    ob.data.name=name
    return finish(ob,m,col,r)

# Millimetres in the source coordinate system. Keep 18 mm doors and 3 mm reveals.
def front(name,col,a,b,z,h,side=False,tab=False):
    wall=col==upper
    normal=(1462,1480) if wall and side else (912,930) if wall else (1200,1218) if side else (650,668)
    def axes(u,v,w): return [v,u,w] if side else [u,v,w]
    ob=block(name,col,axes((a,b),normal,(z,h)),wood if wall else putty)
    if tab:
        c=(a+b)/2
        w=min(48,(b-a)*.22)
        d=normal[0]
        handle=block(name+' | lip',hardware,axes((c-w,c+w),(d-17,d+2),(h-3,h-.5)),pull,.0007)
        edge=block(name+' | return',hardware,axes((c-w,c+w),(d-17,d-14),(h-12,h-3)),pull,.0008)
        for obj in [handle,edge]:
            obj.parent=ob
            obj.matrix_parent_inverse=ob.matrix_world.inverted()
    return ob

for i,(a,b) in enumerate([(-1798.5,-1476.5),(-1473.5,-1151.5)]):
    front('Pantry lower %d'%(i+1),tall,a,b,151.5,998.5)
    front('Pantry upper %d'%(i+1),tall,a,b,1001.5,2398.5)
front('Narrow pullout',lower,-548.5,-365.5,151.5,842.5,tab=True)
front('Single oven drawer',tall,-1148.5,-551.5,151.5,598.5,tab=True)
for i,(a,b) in enumerate([(151.5,495.5),(498.5,842.5)]):
    front('Wide hob drawer %d'%(i+1),lower,-362.5,518.5,a,b,tab=True)
front('Work area door',lower,521.5,1216.5,151.5,842.5,tab=True)
front('Sink door',lower,149.5,647,151.5,842.5,side=True,tab=True)
for i,(a,b) in enumerate([(151.5,466.5),(469.5,654.5),(657.5,842.5)]):
    front('Return drawer %d'%(i+1),lower,-248.5,146.5,a,b,side=True,tab=True)
for i,(a,b) in enumerate([(-550,-157),(-157,236),(236,727),(727,1218)]):
    front('Wall door %d'%(i+1),upper,a+1.5,b-1.5,1601.5 if i<2 else 1565.5,2397.5)
for i,(a,b) in enumerate([(-214,227),(227,668)]):
    front('Return wall door %d'%(i+1),upper,a+1.5,b-1.5,1565.5,2397.5,side=True)

bpy.context.view_layer.update()
# Appliance details use the source millimetre coordinates.
from math import cos,sin,pi
oven=group('07  Fan oven')
micro=group('08  Microwave')
hob=group('09  Induction and extraction')
water=group('10  Sink and mixer')
splash=group('11  Removable backsplash')
black=material('Black enamel',(21,21,22),.31,.24)
chrome=material('Polished stainless',(202,199,192),.23,.86)
ink=material('Etched controls',(154,151,143),.45,.32)
tint=material('Smoked viewing glass',(24,23,23),.115,.22)
tint.surface_render_method='BLENDED'
tint.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.41
tint.diffuse_color=(.045,.04,.04,.41)
led=material('Diffuser',(251,223,185))
shader=led.node_tree.nodes.get('Principled BSDF')
shader.inputs['Emission Color'].default_value=(1,.72,.44,1)
shader.inputs['Emission Strength'].default_value=4
glass.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.135
def box(name,lim,m=black,r=1):
    return block(name,section,[lim[:2],lim[2:4],lim[4:]],m,r/1000)
def shape(name,verts,faces,m,smooth=False):
    me=bpy.data.meshes.new(name)
    center=sum((Vector(p) for p in verts),Vector())/len(verts)
    me.from_pydata([(Vector(p)-center)*.001 for p in verts],[],faces)
    me.update()
    ob=bpy.data.objects.new(name,me)
    section.objects.link(ob)
    ob.location=center*.001
    me.materials.append(m)
    for f in me.polygons: f.use_smooth=smooth
    return ob

def pipe(name,path,r,m=chrome,n=16,closed=False):
    pts=list(map(Vector,path))
    vs=[]; fs=[]
    first=(pts[1]-pts[0]).normalized()
    u=first.orthogonal().normalized()
    for i,p in enumerate(pts):
        d=(pts[(i+1)%len(pts)]-pts[i-1]).normalized() if closed or 0<i<len(pts)-1 else (first if not i else (p-pts[i-1]).normalized())
        u=(u-d*u.dot(d)).normalized()
        v=d.cross(u)
        for j in range(n):
            a=2*pi*j/n
            vs.append(p+r*(u*cos(a)+v*sin(a)))
            if i or closed:
                k=(i-1)%len(pts)*n
                q=(j+1)%n
                fs.append((k+j,k+q,i*n+q,i*n+j))
    if not closed: fs+=[tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))]
    ob=shape(name,vs,fs,m,True)
    if not closed:
        for f in list(ob.data.polygons)[-2:]: f.use_smooth=False
    return ob

def ring(name,x,y,z,r,w,m=ink,vertical=False):
    return pipe(name,[(x+r*cos(a),y if vertical else y+r*sin(a),z+r*sin(a) if vertical else z) for a in [2*pi*k/80 for k in range(80)]],w,m,8,True)
def rod(name,p,q,r,m=chrome,n=24):
    return pipe(name,[p,q],r,m,n)
def disc(name,x,y,z,r,h,m=steel):
    return rod(name,(x,y,z),(x,y,z+h),r,m,64)
def bezel(name,outer,inner,depth,m):

    a,c,d,e=inner
    points=[(x,y,z) for y in depth for x0,x1,z0,z1 in (outer,inner) for x,z in [(x0,z0),(x1,z0),(x1,z1),(x0,z1)]]
    faces=[]
    for i in range(4):
        j=(i+1)%4
        faces.extend([(i,j,j+4,i+4),(i+8,i+12,j+12,j+8),(i,i+8,j+8,j),(i+4,j+4,j+12,i+12)])
    ob=shape(name,points,faces,m)
    finish(ob,m,section,.0014)
    shape('Tinted window',[(a,depth[0]+1,d),(c,depth[0]+1,d),(c,depth[0]+1,e),(a,depth[0]+1,e)],[(0,1,2,3)],tint)
def cavity(l,r,b,h,end,m):
    box('Rear liner',(l,r,end,end+10,b,h),m)
    for x in [l-9,r]: box('Side liner',(x,x+9,658,end+10,b,h),m)
    for z in [b-10,h]: box('Enamel liner',(l-9,r+9,658,end+10,z,z+10),m)
section=oven
box('Tower rear',(-1150,-550,1218,1250,600,1603))
for x in [-1150,-563]: box('Tower side',(x,x+13,654,1218,600,1603))
bezel('Oven glass surround',(-1149,-551,602,1083),(-1056,-644,681,987),(642,663),glass)
cavity(-1086,-614,648,1022,1120,black)
box('Oven fascia',(-1149,-551,642,660,1086,1198),glass,2)
box('Cooling slot',(-1139,-561,657,676,1074,1100))
for x in [-1080,-620]: box('Handle bracket',(x-13,x+13,595,643,1025,1058),graphite,3)
box('Oven rail',(-1101,-599,580,607,1027,1055),steel,6)
for x in [-951,-749]:
    rod('Dial base',(x,646,1141),(x,635,1141),29,black,48)
    rod('Rotary selector',(x,635,1141),(x,606,1141),24,steel,64)
    ring('Dial rim',x,606,1141,23,1.1,chrome,True)
    box('Index',(x-1,x+1,605,606,1152,1162),black,.25)
    for i in range(11):
        a=pi*(i/12*1.8-.25)
        u=x+37*cos(a);v=1141+37*sin(a)
        rod('Selector mark',(u,642,v),(u,641,v),1.25,ink,8)
for z in [740,823,906]:
    for x in [-1077,-623]: rod('Rack support',(x,682,z),(x,1090,z),3)
for y in [700,1072]: rod('Rack crossbar',(-1076,y,826),(-624,y,826),3)
for x in range(-1065,-625,22): rod('Wire shelf',(x,700,829),(x,1072,829),1.8)
box('Roasting tray',(-1076,-624,691,1080,728,743),graphite,6)
for r in [38,53,68,83,98]: ring('Fan grille',-850,1112,851,r,2.7,graphite,True)
for i in range(8):
    a=pi*i/4
    rod('Fan guard',(-850,1110,851),(-850+98*cos(a),1110,851+98*sin(a)),2,graphite)
section=micro
bezel('Microwave surround',(-1149,-678,1202,1601),(-1079,-761,1282,1520),(642,660),glass)
box('Microwave touch panel',(-675,-551,642,665,1202,1601),glass,2)
box('Microwave backing',(-697,-563,665,1110,1206,1598))
cavity(-1105,-720,1255,1546,1028,graphite)
for z in [1243,1558]: box('Vertical grip mount',(-737,-704,601,646,z-11,z+11),graphite,2)
box('Microwave grip',(-733,-708,589,610,1230,1571),steel,4)
disc('Roller guide',-913,840,1255,95,6,black)
disc('Turntable',-913,840,1261,156,6,steel)
ring('Turntable edge',-913,840,1267,152,2,chrome)
for j in range(6):
    for i in range(4):
        x=-653+i*11
        box('Rear vent',(x-391,x-387,1025,1029,1358+14*j,1364+14*j),black,.5)
box('Display',(-659,-567,641,642,1490,1550),black,.4)
for x in [-638,-589]:
    for z in [1296,1355,1414]:
        ring('Touch zone',x,641, z,10,.48,ink,True)
# Narrow perforated guard just behind the microwave glass.
mesh_points=[]; mesh_faces=[]
for i in range(158):
    x=-1078+2*i
    k=len(mesh_points)
    mesh_points.extend([(x,645,1282),(x+.34,645,1282),(x+.34,645,1520),(x,645,1520)])
    mesh_faces.append((k,k+1,k+2,k+3))
for i in range(119):
    z=1282+2*i
    k=len(mesh_points)
    mesh_points.extend([(-1079,646,z),(-761,646,z),(-761,646,z+.34),(-1079,646,z+.34)])
    mesh_faces.append((k,k+1,k+2,k+3))
shape('Microwave mesh',mesh_points,mesh_faces,black)
# Recessed digital clock.
display=material('White segment display',(207,221,222),.42)
p=display.node_tree.nodes.get('Principled BSDF')
p.inputs['Emission Color'].default_value=(.64,.76,.8,1)
p.inputs['Emission Strength'].default_value=.60
for x,mask in zip([-644,-630,-607,-593],['bc','abged','abgcd','abcdef']):
    for key,(a,b,c,d) in zip('abcdefg',[(1,9,19,20),(9,10,10.5,19),(9,10,1,9.5),(1,9,0,1),(0,1,1,9.5),(0,1,10.5,19),(1,9,9.5,10.5)]):
        if key in mask:
            box('Clock segment',(x+a,x+b,640.4,641,1510+c,1510+d),display,.12)
for z in [1516,1524]:
    rod('Clock separator',(-613,641,z),(-613,640.4,z),.87,display,12)
# Induction markings on the original CAD glass top.
section=hob
for x,y,r in [(-211,844,96),(83,844,86),(-211,1071,82),(83,1071,102)]:
    ring('Induction zone',x,y,886.2,r,.68)
    box('Centre mark',(x-8,x+8,y-.6,y+.6,886.1,886.45),ink,.1)
    box('Centre mark',(x-.6,x+.6,y-8,y+8,886.1,886.45),ink,.1)
ring('Power',-145,719,886.25,6,.83)
for i in range(10):
    disc('Touch slider',-98+10*i,719,886.05,1.35,.35,ink)
for x in [-117,12]: box('Touch control',(x-5,x+5,718.3,719.7,886.05,886.4),ink,.1)
box('Plus',(11.3,12.7,714,724,886.05,886.4),ink,.1)
box('Extractor glass',(-363,235,810,835,1565,1599),glass,1.5)
box('Task light',(-301,173,812,826,1559,1565),led,1)
for i in range(17):
    y=910+16*i
    box('Filter slat',(-328,200,y,y+6,1562,1564),black,.7)

section=water
# Form the lip, sloping sides and radiused floor from concentric outlines.
def outline(x0,x1,y0,y1,z,r):
    points=[]
    for i,(x,y) in enumerate([(x1-r,y1-r),(x0+r,y1-r),(x0+r,y0+r),(x1-r,y0+r)]):
        for j in range(13):
            a=pi*.5*(i+j/12)
            points.append((x+r*cos(a),y+r*sin(a),z))
    return points
# Graphite composite with fine aggregate, shared by all export formats.
import numpy as np
rng=np.random.default_rng(42)
stone=material('Graphite composite',(55,54,55),.39)
grain=bpy.data.images.new('Graphite aggregate',1024,1024,alpha=False)
pixels=np.ones((1024,1024,4),dtype=np.float32)
noise=rng.normal(.22,.015,(1024,1024))
speck=rng.random(noise.shape)
noise+=np.where(speck>.988,.29,np.where(speck<.024,-.115,0))
pixels[:,:,:3]=np.clip(noise[:,:,None]*[1,.98,.99],0,1)
grain.pixels.foreach_set(pixels.ravel())
grain.update()
grain.filepath_raw=str(folder/'graphite.png')
grain.file_format='PNG'
grain.save()
tree=stone.node_tree
chip=tree.nodes.new('ShaderNodeTexImage')
chip.image=grain
chip.location=(-540,320)
tree.links.new(chip.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])
stone.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.44
# Follow the outer edge, inset draining board, bowl and underside around
# the waste opening. At counter height the shell fits the original cutout.
cx,cy=1495,424
profiles=[(1250,1750,0,860,880,12),(1250,1750,0,860,888.5,12),
          (1250.4,1749.6,.4,859.6,889.5,11.6),(1251.5,1748.5,1.5,858.5,890,10.5),
          (1264,1736,14,846,890,10),(1265,1735,15,845,889,10),
          (1266,1734,16,844,886,10),(1268,1732,18,842,885,11),
          (1272,1728,22,570,885,39),(1275,1725,25,567,884,37),
          (1279,1721,29,563,880,34),(1281,1719,31,561,874,33),
          (1287,1713,37,555,763,32),(1289,1711,39,553,756,31),
          (1294,1706,44,548,749,30),(1302,1698,52,540,744,27),
          (1312,1688,62,530,742,25)]
def subdivide_sides(points):
    out=[]
    for i,p in enumerate(points):
        q=points[(i+1)%len(points)]
        count=18 if (i+1)%13==0 else 1
        for j in range(count):
            out.append(tuple(a+(b-a)*j/count for a,b in zip(p,q)))
    return out
rings=[subdivide_sides(outline(*p)) for p in profiles]
count=len(rings[0])
angles=[math.atan2(y-cy,x-cx) for x,y,z in rings[-1]]
for r,z in [(62,737.5),(44,737),(44,729),(62,729)]:
    rings.append([(cx+r*cos(a),cy+r*sin(a),z) for a in angles])
rings.extend([subdivide_sides(outline(*p)) for p in [(1300,1700,50,542,734,32),(1280,1720,30,562,751,41),(1270,1730,20,570,880,43)]])
vs=[v for loop in rings for v in loop]
fs=[]
for k in range(len(rings)):
    a=k*count
    b=(k+1)%len(rings)*count
    for i in range(count):
        j=(i+1)%count
        fs.append((a+i,a+j,b+j,b+i))
basin=shape('Inset graphite basin',vs,fs,stone,True)
bpy.context.view_layer.objects.active=basin
for j in range(4):
    y=600+41*j
    tool=rod('Groove cutter',(1300,y,887.5),(1700,y,887.5),4.6,black,32)
    cut=basin.modifiers.new('Draining channel','BOOLEAN')
    cut.operation='DIFFERENCE'
    cut.object=tool
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(tool,do_unlink=True)
me=basin.data
me.update()
layer=me.uv_layers.new(name='Granite')
for f in me.polygons:
    axis=max(range(3),key=lambda j:abs(f.normal[j]))
    if abs(f.normal.z)>.999: f.use_smooth=False
    for loop in f.loop_indices:
        p=me.vertices[me.loops[loop].vertex_index].co
        layer.data[loop].uv=tuple(p[j]/.624 for j in range(3) if j!=axis)
# Waste flange and stainless basket with open radial slots.
def turned(name,coords,m):
    points=[];faces=[]
    for i,(r,z) in enumerate(coords):
        for j in range(96):
            a=2*pi*j/96
            points.append((cx+r*cos(a),cy+r*sin(a),z))
            if i:
                k=96*(i-1)
                q=(j+1)%96
                faces.append((k+j,k+q,k+96+q,k+96+j))
    return shape(name,points,faces,m,True)
turned('Rolled drain lip',[(57,737),(56,739),(54,739.5),(45,739.5),(43,738),(42,736),(42,729),(39,726),(36,726)],chrome)
disc('Drain body',cx,cy,709,42,9,black)
turned('Basket rim',[(38,725),(37,728),(35,728),(33,726)],steel)
disc('Basket centre',cx,cy,718,19,4,steel)
for i in range(24):
    a=2*pi*i/24
    pts=[(cx+r*cos(a+t),cy+r*sin(a+t),z) for z0 in [-1.4,0] for r,h in [(18,722),(35,727)] for t in [-.076,.076] for z in [h+z0]]
    shape('Basket vane',pts,[(4,6,7,5),(0,1,3,2),(0,2,6,4),(1,5,7,3),(0,4,5,1),(2,3,7,6)],steel)
disc('Pop-up spindle',cx,cy,722,7,15,steel)
disc('Strainer button',cx,cy,737,10,6,chrome)
# A single satin black mixer with the valve and lever facing the bowl.
satin=material('Satin black brass',(36,35,34),.305,.57)
x,y=1586,791
disc('Foot gasket',x,y,885,27,2,black)
disc('Tap escutcheon',x,y,887,26,6,satin)
ring('Base chamfer',x,y,893,24.8,1.1,satin)
disc('Mixer column',x,y,893,20,95,satin)
ring('Swivel seam',x,y,988,19,.9,satin)
path=[(x,y,988),(x,y,1102)]
for i in range(1,65):
    a=i*pi/64
    path.append((x,y-139+139*cos(a),1102+139*sin(a)))
pipe('High arc spout',path,12,satin,48)
disc('Aerator joint',x,y-278,1099,11.6,3,black)
disc('Nozzle',x,y-278,1073,12,26,satin)
disc('Recessed aerator',x,y-278,1072,10,1,black)
rod('Valve stem',(x,y-9,955),(x,y-39,955),17,satin,48)
rod('Valve seam',(x,y-39,955),(x,y-41,955),16,black,48)
rod('Valve cap',(x,y-41,955),(x,y-61,955),18,satin,48)
disc('Pin lever',x,y-51,971,4.2,62,satin)

section=splash
box('Back panel',(-550,1800,1239,1250,880,1564),wall)
box('Return panel',(1789,1800,-214,1239,880,1564),wall)

bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
evaluated=[ob.evaluated_get(dg) for ob in s.objects if ob.type=='MESH']
final=bounds(ob.matrix_world@v.co for ob in evaluated for v in ob.data.vertices)
print('Original and revised limits (mm)',source,final,flush=True)
assert final==source
# Freestanding cabinet, separately selectable from the original kitchen.
section=fridge=group('12  Beige refrigerator')
body=box('Refrigerator body',(1158,1780,-975,-275,34,1896),putty,9)
box('Recessed toe',(1140,1765,-954,-296,9,47),black,6)
for x in [1190,1710]:
    for y in [-913,-337]:
        disc('Adjustable foot',x,y,0,23,15,graphite)
for label,z0,z1 in [('Freezer',25,718),('Fresh food',729,1900)]:
    box(label+' gasket',(1145,1163,-967,-283,z0+8,z1-8),black,4)
    door=box(label+' door',(1080,1149,-974,-276,z0,z1),putty,8)
    door.modifiers[0].segments=6
box('Recessed grip',(1107,1159,-968,-282,718,729),pull,3)
box('Touch strip surround',(1077,1082,-653,-597,1494,1698),graphite,2)
box('Black display glass',(1076,1078,-651,-599,1496,1696),glass,.9)
def numeral(y,z,segments):
    for key,(a,b,c,d) in zip('abcdefg',[(1,9,19,20),(9,10,10.5,19),(9,10,1,9.5),(1,9,0,1),(0,1,1,9.5),(0,1,10.5,19),(1,9,9.5,10.5)]):
        if key in segments:
            box('Temperature',(1075.7,1076.1,y-b,y-a,z+c,z+d),display,.1)
numeral(-617,1650,'bcfg')
numeral(-615,1603,'bc')
numeral(-629,1603,'abcdefg')
box('Minus',(1075.7,1076.1,-615,-610,1612,1613),display,.1)
for z in [1671,1624]:
    rod('Degree mark',(1075.6,-642,z),(1076,-642,z),1.6,display,12)
for z in [1528,1558,1588]:
    box('Touch key',(1075.8,1076.1,-636,-614,z,z+1),ink,.1)
bpy.context.view_layer.update()
for child in fridge.objects:
    if child!=body:
        child.parent=body
        child.matrix_parent_inverse=body.matrix_world.inverted()
bpy.context.view_layer.update()
print('Full limits',bounds(o.matrix_world@v.co for o in s.objects for v in o.data.vertices))

bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.fbx(filepath=str(folder/'Kitchen - revised.fbx'),object_types={'MESH'},path_mode='COPY',embed_textures=True,bake_anim=False)
bpy.ops.export_scene.gltf(filepath=str(glb),export_apply=True,export_image_format='JPEG',export_jpeg_quality=94)
for image in finishes: image.pack()
grain.pack()
def place(data,pos,focus):
    ob=bpy.data.objects.new(data.name,data)
    studio.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector(focus)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
for i,(pos,width,power) in enumerate([((-2.5,-3,3.8),3.7,175),((2,-2,2.4),3,71),((0,1,4.7),2.6,100)]):
    light=bpy.data.lights.new('Softbox %d'%i,'AREA')
    light.energy=power
    light.size=width
    place(light,pos,(0,.6,1.15))
for pos,aim,power,width in [((-.31,.85,1.556),(-.24,1.12,.88),5.5,.44),((-.85,.79,.991),(-.85,.88,.79),.35,.28),((-.91,.78,1.535),(-.92,.83,1.28),1.1,.25)]:
    lamp=bpy.data.lights.new('Task lighting','AREA')
    lamp.shape='RECTANGLE'
    lamp.size=width
    lamp.size_y=.025
    lamp.energy=power
    lamp.color=(1,.76,.53)
    place(lamp,pos,aim)
# Vertical studio softboxes for specular highlights on the smoked glass.
for x,w in [(-.29,.34),(.02,.16)]:
    panel=bpy.data.lights.new('Window reflection','AREA')
    panel.shape='RECTANGLE'
    panel.size=w
    panel.size_y=1.6
    panel.energy=23*w
    panel.diffuse_factor=0
    place(panel,(x,-2,1.06),(-.85,.64,1.1))
lamp=bpy.data.lights.new('Sink fill','AREA')
lamp.energy=5
lamp.size=.52
place(lamp,(1.46,.30,1.548),(1.5,.29,.80))
edge_light=bpy.data.lights.new('Mixer highlight','AREA')
edge_light.shape='RECTANGLE'
edge_light.size=.24
edge_light.size_y=.35
edge_light.energy=5
place(edge_light,(.78,.62,1.36),(1.5,.54,1.0))
s.world=bpy.data.worlds.new('Studio fill')
s.world.color=(.39,.39,.39)
s.camera=place(bpy.data.cameras.new('Kitchen overview'),(-4.75,-7.2,3.52),(.0,.32,1.18))
s.camera.data.type='ORTHO'
s.camera.data.ortho_scale=4.68
studio.hide_viewport=True
s.render.engine='CYCLES'
s.cycles.samples=14
s.cycles.use_denoising=True
s.render.film_transparent=True
s.render.resolution_x=1440
s.render.resolution_y=1050
s.render.resolution_percentage=100
s.render.filepath=str(folder/'Kitchen - preview.png')
s.view_settings.view_transform='Standard'
s.view_settings.exposure=-.52
s.view_settings.look='None'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=True
            space.shading.color_type='TEXTURE'
            space.region_3d.view_distance=5.1
            space.region_3d.view_location=(0,.54,1.2)
            space.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion()
active=s.objects['Wide hob drawer 2']
active.select_set(True)
bpy.context.view_layer.objects.active=active
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Kitchen - revised.blend'))
import sys
check='sink-check' in sys.argv
if not check:
    bpy.ops.render.render(write_still=True)
    s.camera.location=(-6.3,-4.7,2.63)
    s.camera.rotation_euler=(Vector((.01,.29,1.17))-s.camera.location).to_track_quat('-Z','Y').to_euler()
    s.camera.data.ortho_scale=4.42
    s.render.resolution_percentage=72
    s.render.filepath=str(folder/'Kitchen - return.png')
    bpy.ops.render.render(write_still=True)
    
    
    
    
for title,loc,target,scale in [
    ('Appliances',(-1.45,-3.3,1.68),(-.435,.79,1.115),1.68),
    ('Chamfer',(-.12,-.35,1.35),(.515,.65,.82),.32),
    ('Fridge',(-2.2,-1.94,1.62),(1.45,-.60,.955),2.93),
    ('Sink',(-.15,-1.89,2.38),(1.5,.4,.982),1.16)]:
    if check and title!="Sink": continue
    s.camera.location=loc
    s.camera.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    s.camera.data.ortho_scale=scale
    s.render.resolution_percentage=85
    if title=='Sink':
        fridge.hide_render=True
        s.cycles.samples=24
    s.render.filepath=str(folder/('Kitchen - '+title+'.png'))
    bpy.ops.render.render(write_still=True)





