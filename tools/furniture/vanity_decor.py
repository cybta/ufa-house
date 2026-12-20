"""Blender 4.4 -b --factory-startup -P tools/furniture/vanity_decor.py"""
from collections import defaultdict
from math import cos, sin, pi
from pathlib import Path
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
out = Path(__file__).resolve().parents[2] / 'public/3dmodels/vanity-decor.glb'
# Millimetres from the backboard centre. Positive depth faces the viewer.
bottom, middle, top = -318, -71, 176
parts = defaultdict(lambda: ([], []))


def finish(name, hex_color, roughness=.55, metal=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF']
    rgb = [((c / 255 + .055) / 1.055)**2.4 for c in bytes.fromhex(hex_color)]
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metal
    return mat


ivory = finish('Eggshell stoneware', 'F3E4CD', .36)
clay = finish('Terracotta slip', 'A65D40')
amber = finish('Amber glaze', '71351A', .2)
brass = finish('Champagne brass', 'D5B06C', .31, .75)
dark = finish('Espresso', '32241C', .4)
reed = finish('Natural rattan', 'C99C67')
sage = [finish('Eucalyptus', c, .76) for c in ('66816B', '859A80', '476554')]
cotton = finish('Oat cotton', 'E8D6B8', .97)
hem = finish('Woven trim', 'B89A75', .9)


def surface(mat, n, rows, point, closed=True):
    vertices, faces = parts[mat]
    start = len(vertices)
    for j in range(rows):
        for i in range(n):
            x, d, h = point(i, j)
            vertices.append((x*.001, -d*.001, h*.001))
            if j and (closed or i < n-1):
                a = start + (j-1)*n
                b = (i+1) % n
                faces.append((a+i, a+b, a+b+n, a+i+n))


def turn(mat, x, d, base, profile, ribs=0):
    def point(i, j):
        angle = 2*pi*i/count
        r, h = profile[j]
        if ribs:
            r += .82*cos(angle*ribs)*min(1, r/30)
        return x+r*cos(angle), d-r*sin(angle), base+h
    count = max(40, ribs*5)
    surface(mat, count, len(profile), point)


def cylinder(mat, x, d, z, r, h):
    turn(mat, x, d, z, [(0,0),(r-1,0),(r,1),(r,h-1),(r-1,h),(0,h)])


def stem(mat, start, end, radius):
    a, b = Vector(start), Vector(end)
    axis = (b-a).normalized()
    u = axis.orthogonal().normalized()*radius
    v = u.cross(axis)
    surface(mat, 10, 2, lambda i,j: a.lerp(b,j)+u*cos(i*pi/5)+v*sin(i*pi/5))


# Fluted vase with three sprigs of paired, folded leaves.
turn(ivory,-51,93,top,[(0,0),(34,0),(39,4),(43,16),(44,46),(40,68),
    (30,81),(16,91),(14,98),(14,108),(10,108),(10,90),(0,84)],30)
for k,(dx,dd,h) in enumerate([(-59,10,224),(9,-14,254),(61,15,212)]):
    start = Vector((-51,93,top+96))
    end = start+Vector((dx,dd,h-96))
    stem(sage[2],start,end,1.15)
    for j in range(5):
        base = start.lerp(end,.18+.18*j)
        for side in (-1,1):
            angle = .76*j+1.23*k
            length = 32-2*j
            along = Vector((side*cos(angle),side*sin(angle),.47)).normalized()
            across = Vector((-sin(angle),cos(angle),.5)).normalized()
            def leaf(i,row):
                t, s = i/10, row/4-1
                w = sin(pi*t)**.68
                return base+along*(length*t)+across*(s*w*length*.4)+Vector((0,0,w*(5-3*s*s)))
            surface(sage[(k+j+side)%3],11,9,leaf,False)
turn(clay,61,113,top,[(0,0),(25,0),(32,5),(38,19),(38,29),(34,39),
    (17,51),(14,57),(14,65),(10,65),(9,53),(0,43)])

# Apothecary jar with a fitted lid and a reed diffuser.
cylinder(ivory,-62,102,middle,46,57)
cylinder(brass,-62,102,middle+57,46,3)
turn(ivory,-62,102,middle+60,[(0,0),(46,0),(46,4),(42,8),(12,11),(0,11)])
cylinder(brass,-62,102,middle+71,8,7)
turn(amber,59,96,middle,[(0,0),(35,0),(39,4),(39,51),(36,58),(14,68),(13,77),(0,77)])
cylinder(brass,59,96,middle+72,16,10)
for j in range(7):
    stem(reed,(59+(j-3)*2,96,middle+81),(59+(j-3)*16,96+22*sin(j*4),middle+186-4*abs(j-3)),1.45)

# Three rolled washcloths. Each spiral continues from the front around the barrel.
for x,h in [(-104,34),(-36,34),(-70,92)]:
    def roll(i,j):
        t = i/144
        angle = t*8*pi
        r = 3+31*t+.35*sin(67*angle)
        depth = [0,2,7,10,13,16,19,92,97,100][j]
        return x+r*cos(angle),152-depth+.6*cos(5*angle),bottom+h+r*sin(angle)
    for j in range(9):
        surface(hem if j in (2,4) else cotton,145,2,lambda i,k:roll(i,j+k),False)
    for face in (0,9):
        surface(cotton,145,2,lambda i,k:Vector(roll(i,face))+Vector((
            -8.2*k*cos(i*pi/18),0,-8.2*k*sin(i*pi/18))),False)

# Amber pump bottle with a cream label, brass collar and bent spout.
turn(amber,71,98,bottom,[(0,0),(32,0),(36,4),(36,109),(34,117),(26,125),(14,129),(13,139),(0,139)])
turn(ivory,71,98,bottom,[(36.3,25),(36.3,91)])
for h in (30,86):
    turn(clay,71,98,bottom,[(36.5,h),(36.5,h+2)])
cylinder(brass,71,98,bottom+136,17,17)
cylinder(dark,71,98,bottom+153,6,13)
cylinder(brass,71,98,bottom+166,14,9)
stem(brass,(71,98,bottom+171),(40,118,bottom+171),3.7)
stem(brass,(40,118,bottom+171),(33,123,bottom+166),3.7)

# Batch the collection by finish to keep draw calls low.
for material,(vertices,faces) in parts.items():
    data = bpy.data.meshes.new(material.name)
    data.from_pydata(vertices,[],faces)
    data.materials.append(material)
    for poly in data.polygons:
        poly.use_smooth = True
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(material.name,data))
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB')

