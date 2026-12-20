"""Blender 4.4. Wall origin at mixer height. All dimensions in mm."""
import bpy
import sys
from math import sin, cos, pi
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parents[2]
folder = root / 'ref/Models/Shower'
folder.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0


def finish(name, rgb, rough, metallic):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*rgb,1)
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Roughness'].default_value = rough
    return m


upstairs = 'upstairs' in sys.argv
variant = 'chrome' if upstairs else 'gold'
color = (.58,.60,.62) if upstairs else (.83,.55,.245)
metal = finish('Polished chrome' if upstairs else 'Champagne gold | satin PVD',
               color, .12 if upstairs else .32, 1)
trim = finish('Polished trim', color, .09 if upstairs else .2, 1)
face = finish('Satin spray plates', color, .29 if upstairs else .4, 1)
hose = finish('Flexible metal hose', color, .42, .88)
rubber = finish('Silicone', (.018,.019,.021), .56, .05)
silver = finish('Laser etch', (.62,.63,.64), .4, .28)
red = finish('Warm', (.53,.045,.02), .35, .1)
blue = finish('Cold', (.025,.16,.51), .35, .1)
Z = Vector((0,0,1))
X = Vector((1,0,0))
F = Vector((0,-1,0))


def body(name,verts,faces,mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata([v*.001 for v in verts],[],faces)
    data.materials.append(mat)
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    for f in data.polygons:
        f.use_smooth = len(f.vertices)==4
    return obj


def lathe(name, origin, axis, profile, mat=metal, n=40):
    # Axial distance and radius pairs, including the bevel highlights.
    d = axis.normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    rings = [u*cos(i*2*pi/n)+v*sin(i*2*pi/n) for i in range(n)]
    points = [Vector(origin)+d*h+r*p for h,r in profile for p in rings]
    faces = [tuple(reversed(range(n)))]
    for j in range(len(profile)-1):
        for i in range(n):
            a,b = j*n+i,j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    faces.append(tuple(range(len(points)-n,len(points))))
    return body(name, points, faces, mat)


def rod(name,a,b,r,mat=metal,bevel=.55,n=32):
    axis = Vector(b)-Vector(a)
    h = axis.length
    q = min(bevel,h*.3,r*.25)
    lathe(name,a,axis,[(0,r-q),(q,r),(h-q,r),(h,r-q)],mat,n)


def curve(name,pts,r,mat):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = r*.001
    data.bevel_resolution = 4
    data.resolution_u = 10
    spline = data.splines.new('BEZIER')
    spline.bezier_points.add(len(pts)-1)
    for p,co in zip(spline.bezier_points,pts):
        p.co = Vector(co)*.001
        p.handle_left_type = p.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)


# Twin feeds, escutcheons and thermostatic bar.
for x in (-75,75):
    lathe('Rosette',(x,0,0),F,[(0,31),(6,31),(8,29),(9,20)])
    rod('Union',(x,-8,0),(x,-72,0),15)
    rod('Coupler',(x,-38,0),(x,-58,0),18,trim,1,12)
rod('Mixer',(-106,-76,0),(106,-76,0),22,metal,1.3,56)
for side,mark in [(-1,blue),(1,red)]:
    o = Vector((105*side,-76,0))
    rod('Index ring',o,o+X*side*5,21,trim)
    lathe('Dial',o,X*side,[(4,21),(5,22),(43,22),(45,21.5),(46,20)],metal,56)
    rod('Dial cap',o+X*side*46,o+X*side*47,17,face)
    for i in range(13):
        a = (i-6)*.18
        p = o+X*side*7+(Z*cos(a)+F*sin(a))*22
        rod('Graduation',p,p+X*side*(7 if i%3==0 else 3),.45,silver,.1,6)
    rod('Temperature index',o+F*22+X*side*21,o+F*22+X*side*34,1,mark,.2,10)
rod('Safety stop',(136,-76,20),(136,-76,26),5,face)

# Telescopic riser and a swept overhead arm.
rod('Column',(0,-76,15),(0,-76,790),12)
rod('Lock nut',(0,-76,770),(0,-76,800),15)
rod('Lock ring',(0,-76,794),(0,-76,797),15.2,trim)
rod('Wall plate',(0,0,855),(0,-9,855),25)
rod('Stay',(0,-8,855),(0,-76,855),9)
rod('Wall clamp',(0,-76,837),(0,-76,873),15)
curve('Rain arm',[(0,-76,790),(0,-76,1040),(0,-76,1100),(0,-90,1134),
                  (0,-124,1148),(0,-190,1148),(0,-394,1148),(0,-420,1138),(0,-430,1110)],10,metal)
lathe('Ball joint',(0,-430,1070),Z,[(0,21),(12,18),(18,13),(26,16),(40,16),(42,14)])


def spray(name,base,normal,r,count):
    d = normal.normalized()
    v = d.cross(X)
    lathe(name,base,d,[(-13,r*.42),(-9,r-4),(-8,r-1),(-7,r),(-2,r),(0,r-2)],metal,72)
    rod('Inset lip',base,base+d*1.1,r-4,trim,.25,72)
    rod('Spray plate',base+d,base+d*2,r-6,face,.3,72)
    for j,num in enumerate(count,1):
        for i in range(num):
            a = (i+.5*(j%2))*2*pi/num
            p = base+(X*cos(a)+v*sin(a))*((r-12)*j/len(count))
            lathe('Jet',p,d,[(1.9,2.4),(4.1,1.75),(4.1,.85),(3,.78)],rubber,8)
    rod('Hub',base+d*2,base+d*3,6,metal,.2,20)


spray('Rain disc 260',Vector((0,-430,1060)),-Z,130,[6,12,18,24,30,36])
rod('Rail slider',(0,-76,440),(0,-76,505),19)
rod('Slider arm',(0,-76,473),(103,-100,473),11)
rod('Release',(-25,-76,473),(-14,-76,473),10,trim)
handle = Vector((103,-100,473))
tilt = Vector((0,-.26,.966)).normalized()
nozzle = Vector((0,-.966,-.26)).normalized()
lathe('Handset',handle,tilt,[(-87,12),(-82,13),(-30,14),(65,16),(95,19),(128,17)])
rod('Cradle',handle-tilt*24,handle+tilt*25,19)
rod('Swivel',handle+X*17,handle+X*25,12,trim)
spray('Hand spray',handle+tilt*132+nozzle*19,nozzle,55,[6,12,18])
lathe('Hose outlet',(0,-76,-18),-Z,[(0,15),(14,15),(17,11),(36,10)],trim)
lathe('Handle ferrule',handle,-tilt,[(85,13),(93,13),(118,9)],trim)
curve('Flexible hose',[(0,-76,-51),(0,-77,-101),(7,-102,-268),(55,-135,-333),
                        (125,-153,-319),(166,-143,-209),(157,-106,106),
                        (109,-75,313),tuple(handle-tilt*115)],6.5,hose)

bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = bpy.data.objects['Mixer']
bpy.ops.object.convert(target='MESH')
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        view = area.spaces.active.region_3d
        view.view_location = (0,-.18,.4)
        view.view_distance = 2.2
        view.view_rotation = Vector((-.55,1,.12)).to_track_quat('-Z','Y')
        area.spaces.active.overlay.show_overlays = False
bpy.ops.wm.save_as_mainfile(filepath=str(folder/f'Rain shower {variant}.blend'))
bpy.ops.object.join()
bpy.context.object.name='Thermostatic rain shower'
filename = 'rain-shower-chrome.glb' if upstairs else 'rain-shower.glb'
bpy.ops.export_scene.gltf(filepath=str(root/'public/3dmodels'/filename),export_format='GLB')
