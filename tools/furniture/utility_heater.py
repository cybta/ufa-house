"""Blender 4.4: run with -b --factory-startup -P tools/furniture/utility_heater.py.
Millimetres, front toward -Y, origin at the wall on the bottom centreline.
"""
import bpy
import math
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parents[2]
folder = root / 'ref/Models/utility-room-heater'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'MILLIMETERS'


def material(name, color, roughness, metallic=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = roughness
    p.inputs['Metallic'].default_value = metallic
    return m


gold = material('Brushed gold', (.82, .52, .145), .34, .94)
bronze = material('Dark brass', (.23, .12, .035), .42, .85)
glass = material('Touch glass', (.009, .011, .015), .2)
ink = material('Silver print', (.75, .76, .71), .38)
led = material('Amber indicator', (1, .53, .09), .31)
led.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, .45, .05, 1)
led.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .7


def finish(obj, name, mat, radius=0):
    obj.name = name
    obj.data.materials.append(mat)
    if radius:
        for f in obj.data.polygons:
            f.use_smooth = True
        mod = obj.modifiers.new('Edge radius', 'BEVEL')
        mod.width = radius/1000
        mod.segments = 4
        mod.harden_normals = True
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')


def block(name, x, y, z, width, depth, height, radius, mat=gold):
    bpy.ops.mesh.primitive_cube_add(size=1, location=Vector((x,y,z))/1000)
    obj = bpy.context.object
    obj.dimensions = Vector((width,depth,height))/1000
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    finish(obj, name, mat, radius)


for x in (-250,250):
    block('Upright 30', x,-65,370,30,30,740,1.3)
    for z in (100,640):
        block('Wall foot', x,-1.5,z,27,3,27,.8)
        block('Stand-off', x,-26.5,z,25,47,25,1)
        block('Collar', x,-48,z,26,3,26,.55)
for i in range(4):
    for z in (40+89*i, 700-89*i):
        block('Crossbar 20', 0,-65,z,470,20,20,.95)


# Rounded glass inset and flush icon strokes on the right-hand control strip.
def panel(name, w, h, r, y, depth, mat):
    points = []
    for q,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for i in range(9):
            a = (q+i/8)*math.pi/2
            points.append((250+sx*(w/2-r)+r*math.cos(a),370+sz*(h/2-r)+r*math.sin(a)))
    n = len(points)
    vs = [(x/1000,t/1000,z/1000) for t in (y,y-depth) for x,z in points]
    faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    for i in range(n):
        j = (i+1)%n
        faces.append((i,j,j+n,i+n))
    data = bpy.data.meshes.new(name)
    data.from_pydata(vs,[],faces)
    obj = bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    finish(obj,name,mat,.14)


panel('Inset surround',26,72,3,-80,.55,bronze)
panel('Control glass',25,71,2.7,-80.55,.65,glass)


def stroke(name, points, radius=.26, mat=ink):
    curve = bpy.data.curves.new(name,'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius/1000
    curve.bevel_resolution = 1
    curve.use_fill_caps = True
    spline = curve.splines.new('POLY')
    spline.points.add(len(points)-1)
    for p,(x,z) in zip(spline.points,points):
        p.co = ((250+x)/1000,-.08124,(370+z)/1000,1)
    obj = bpy.data.objects.new(name,curve)
    scene.collection.objects.link(obj)
    curve.materials.append(mat)


def arc(name,z,r,gap=0):
    pts = []
    for i in range(33):
        a = gap+(2*math.pi-2*gap)*i/32
        pts.append((r*math.sin(a),z+r*math.cos(a)))
    stroke(name,pts)


arc('Power',-16,4.1,.62)
stroke('Power key',[(0,-11),(0,-16)],.35)
arc('Timer',2,4.4)
stroke('Clock hands',[(0,5),(0,2),(2,.6)])
for i in (-1,0,1):
    stroke('Heat',[(3*i+.54*math.sin(j*.7),19+j*.52) for j in range(11)],.3)
    stroke('Indicator',[(5*i-.7,13),(5*i+.7,13)],.55,led if i==0 else ink)
    stroke('Timer level',[(5*i-.7,-6),(5*i+.7,-6)],.4)
stroke('Standby',[(-3,-26),(3,-26)],.45,led)

bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = bpy.data.objects['Upright 30']
bpy.ops.object.convert(target='MESH')
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_location = (0,-.04,.37)
        area.spaces.active.region_3d.view_distance = 1.18
        area.spaces.active.region_3d.view_rotation = Vector((-.28,1,-.16)).to_track_quat('-Z','Y')
        area.spaces.active.shading.color_type = 'MATERIAL'
        area.spaces.active.overlay.show_overlays = False
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Utility heater.blend'))
bpy.ops.object.join()
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
bpy.context.object.name = 'Towel radiator 530 x 740'
bpy.ops.export_scene.gltf(filepath=str(folder/'utility-heater.glb'), export_format='GLB')
