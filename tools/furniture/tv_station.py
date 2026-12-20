"""Build the living room media wall with Blender 4.4 in background mode."""
import bpy
import math
import random
from mathutils import Vector
from math import sin,cos,pi
from pathlib import Path

root=Path(__file__).resolve().parents[2]
out=root/'ref/Models/TV Station'
out.mkdir(exist_ok=True,parents=True)
glb=root/'public/3dmodels/living/tv-station.glb'
glb.parent.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='CENTIMETERS'
rng=random.Random(86)

def group(name):
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
    return col

def mat(name,rgb,rough=.52,metal=0,alpha=1,glow=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,alpha)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    if glow:
        p.inputs['Emission Color'].default_value=(*rgb,1)
        p.inputs['Emission Strength'].default_value=glow
    if alpha<1:
        p.inputs['Alpha'].default_value=alpha
        m.surface_render_method='BLENDED'
    return m

wood=mat('American walnut',(.29,.12,.06),.4)
tree=wood.node_tree
tex=tree.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(root/'ref/Models/Utility Room F1/walnut-texture.png'))
# Store the material tint in the packed pixels for glTF viewers.
import numpy as np
pixels=np.empty(len(tex.image.pixels),dtype=np.float32)
tex.image.pixels.foreach_get(pixels)
rgb=pixels.reshape(-1,4)[:,:3]
rgb[:]=1.055*(np.maximum((rgb+.055)/1.055,0)**2.4 * [.82,.48,.29])**(1/2.4)-.055
tex.image.pixels.foreach_set(pixels)
tex.image.update()
tex.image.pack()
tex.location=(-500,300)
tree.links.new(tex.outputs[0],tree.nodes.get('Principled BSDF').inputs['Base Color'])
black=mat('Black bronze',(.016,.011,.008),.29,.62)
shadow=mat('Shadow gap',(.009,.005,.003))
# Convert #A65D40 from sRGB to linear RGB.
lacquer=mat('Dusty terracotta lacquer',tuple(((c/255+.055)/1.055)**2.4 for c in (166,93,64)),.55)
screen=mat('Smoked OLED',(.006,.007,.008),.145,.24)
glass=mat('Low iron glass',(.22,.32,.3),.12,.08,.105)
edge=mat('Polished edge',(.09,.17,.13),.2,.15,.57)
led=mat('2700 K LED',(1,.41,.13),glow=8)
stone=mat('Bisque',(.68,.53,.36),.62)
clay=mat('Sand ceramic',(.44,.278,.154),.43)
paper=mat('Uncoated paper',(.81,.698,.53))
cloth=mat('Linen bookcloth',(.41,.285,.18))
green=[mat('Olive %s'%i,col) for i,col in enumerate([(.095,.12,.024),(.21,.245,.046),(.29,.27,.069)])]

def finish(ob,name,material,bevel=0):
    ob.name=name
    ob.data.name=name
    ob.data.materials.append(material)
    for c in list(ob.users_collection): c.objects.unlink(ob)
    collection.objects.link(ob)
    if bevel:
        b=ob.modifiers.new('Softened edges','BEVEL')
        b.width=bevel
        b.segments=3
        b.harden_normals=True
        ob.modifiers.new('Panel normals','WEIGHTED_NORMAL')
    return ob

# All extents are in metres. Positive depth extends out from the wall.
def box(name,x0,x1,d0,d1,z0,z1,m=wood,b=.0015,grain=None):
    sizes=(x1-x0,d1-d0,z1-z0)
    assert min(sizes)>0,(name,sizes)
    bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2,-(d0+d1)/2,(z0+z1)/2))
    ob=bpy.context.object
    for v in ob.data.vertices:
        for i,k in enumerate(sizes): v.co[i]*=k
    if m==wood:
        layer=ob.data.uv_layers.active
        shift=rng.random()*.54
        for face in ob.data.polygons:
            axes=[i for i in range(3) if abs(face.normal[i])<.5]
            along=grain if grain in axes else max(axes,key=lambda i:sizes[i])
            across=next(i for i in axes if i!=along)
            for loop in face.loop_indices:
                p=ob.data.vertices[ob.data.loops[loop].vertex_index].co
                layer.data[loop].uv=(shift+.23+p[across]/1.73,.5+p[along]/2.86)
    return finish(ob,name,m,min(b,min(sizes)*.4))

def surface(name,verts,faces,m):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.update()
    ob=bpy.data.objects.new(name,me)
    for f in me.polygons: f.use_smooth=True
    return finish(ob,name,m)

def turn(name,x,d,z,profile,m):
    n=48
    verts=[(x+r*cos(i*2*pi/n),-d+r*sin(i*2*pi/n),z+h) for r,h in profile for i in range(n)]
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(profile)-1) for i in range(n)]
    faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    return surface(name,verts,faces,m)

def bowl(x,d,z,k,m):
    profile=[(.045,0),(.055,.002),(.077,.016),(.093,.04),(.1,.07),(.099,.094),(.094,.098),(.089,.094),(.088,.064),(.076,.036),(.051,.017),(.03,.014)]
    turn('Thrown bowl',x,d,z,[(r*k,h*k) for r,h in profile],m)

W,H=2.60,2.80
L,R=-W/2,W/2
A,B=L+.47,R-.60
C=(A+B)/2
base,top=.255,.57
display=collection=group('01  Glass display  |  32 cm')
box('Display back',L,A,0,.014,top,H)
for x in (L,A-.018): box('Display side',x,x+.018,.014,.296,top,H)
for z in (top,H-.018): box('Display end',L+.018,A-.018,.014,.296,z,z+.018)
for x in (L,A-.018): box('Anodized stile',x,x+.018,.296,.32,top,H,black)
for z in (top,H-.018): box('Anodized rail',L+.018,A-.018,.296,.32,z,z+.018,black)
box('Glazed door',L+.018,A-.018,.305,.311,top+.018,H-.018,glass,.0006)
levels=[top+.018]+[top+(H-top)*i/5 for i in range(1,5)]
for z in levels[1:]:
    box('Glass shelf',L+.018,A-.018,.016,.276,z-.009,z,glass)
    box('Shelf lipping',L+.018,A-.018,.276,.278,z-.009,z,edge)
box('LED diffuser',L+.026,A-.026,.145,.154,H-.022,H-.018,led)
for z in levels[1:]:
    box('Recessed shelf LED',L+.026,A-.026,.038,.049,z-.014,z-.009,led)
closet=collection=group('02  Full height cupboard  |  32 cm')
low,high=H/2-.19,H/2+.19
for j,(bottom,cap) in enumerate([(0,low-.018),(high+.018,H)]):
    box('Wardrobe carcass',B,R,0,.296,bottom,cap)
    box('Door reveals',B+.002,R-.002,.296,.3,bottom,cap,shadow)
    for i in range(2):
        box('Walnut door %d.%d'%(i+1,j+1),B+.003+i*.3,B+.297+i*.3,.30,.32,bottom+.003,cap-.003,grain=2)
for z in [low-.018,high]:
    box('Niche slab',B,R,0,.32,z,z+.018)
for x in [B,R-.018]:
    box('Niche side',x,x+.018,0,.32,low,high)
box('Niche back',B+.018,R-.018,0,.014,low,high)
box('Niche strip',B+.033,R-.033,.213,.226,high-.005,high,led)
console=collection=group('03  Floating console  |  42 cm')
for z in (base,top-.019): box('Console slab',L,B,0,.42,z,z+.019)
for x in (L,B-.019): box('End cheek',x,x+.019,0,.42,base+.019,top-.019)
box('Drawer case',L+.019,B-.019,0,.398,base+.019,top-.019,shadow)
step=(B-L-.038)/3
for i in range(3):
    x=L+.019+i*step
    box('Push open front %s'%(i+1),x+.0018,x+step-.0018,.398,.42,base+.022,top-.022,lacquer,.002)
collection=group('04  Bridge and television')
box('Walnut header',A,B,0,.263,H-.057,H)
shelf=H-.865
box('Floating shelf',A,B,0,.274,shelf-.066,shelf)
box('Mount',C-.23,C+.23,0,.022,.94,1.39,black)
tw=min(1.33,B-A-.11)
tz=(top+shelf-.066)/2
th=tw*9/16
box('Television',C-tw/2,C+tw/2,.022,.061,tz-th/2,tz+th/2,black,.005)
box('Screen',C-tw/2+.008,C+tw/2-.008,.061,.063,tz-th/2+.012,tz+th/2-.008,screen,.0008)
box('IR sensor',C-.035,C+.035,.05,.062,tz-th/2-.006,tz-th/2,black)
collection=group('05  Concealed LED channels')
box('Shelf downlight',A+.022,B-.022,.222,.237,shelf-.072,shelf-.066,led)
box('Console downlight',L+.035,B-.035,.297,.313,base-.006,base,led)
for sign in (-1,1):
    x=C+sign*(tw/2-.017)
    z=tz+sign*(th/2-.017)
    box('TV vertical bias strip',x-.006,x+.006,.016,.022,tz-th/2+.023,tz+th/2-.023,led)
    box('TV horizontal bias strip',C-tw/2+.011,C+tw/2-.011,.016,.022,z-.006,z+.006,led)
collection=group('06  Ceramics and books')
celadon=mat('Celadon glaze',(.22,.287,.128),.23)
turn('Olive bottle',B+.159,.146,low,[(.052,0),(.066,.006),(.077,.035),(.078,.098),(.067,.153),(.038,.19),(.026,.204),(.026,.261),(.029,.265),(.029,.272),(.021,.272),(.021,.21)],celadon)
bowl(B+.397,.17,low+.108,.78,stone)
X=(L+A)/2
bowl(X,.15,levels[0],1.16,clay)
bowl(X,.15,levels[3],1.1,clay)
bowl(A+.203,.281,top,1.07,stone)
turn('Bud vase',X,.15,levels[2],[(.059,0),(.075,.006),(.085,.028),(.088,.098),(.084,.141),(.069,.164),(.037,.175),(.034,.185),(.035,.21),(.03,.213),(.027,.21),(.027,.175)],stone)
z=levels[4]
bpy.ops.mesh.primitive_torus_add(major_radius=.079,minor_radius=.041,major_segments=56,minor_segments=28,location=(X,-.15,z+.116),rotation=(pi/2,0,0))
ob=finish(bpy.context.object,'Pierced ceramic',clay)
ob.scale.z=1.5
for f in ob.data.polygons: f.use_smooth=True
turn('Bottle neck',X,.15,z+.219,[(.036,0),(.029,.013),(.03,.05),(.027,.052),(.024,.05),(.024,.015)],clay)
for x,z,n in [(X,levels[1],2),(A+.525,shelf,3),(B+.397,low,3)]:
    for i in range(n):
        w=.31-.017*i
        h=.042 if n==2 else .033
        d=.144+rng.uniform(-.01,.01)
        box('Book block',x-w/2,x+w/2,d-.09,d+.09,z+.003,z+h-.003,paper)
        for a in (z,z+h-.003): box('Cloth cover',x-w/2-.003,x+w/2+.003,d-.093,d+.093,a,a+.003,cloth if i%2==0 else stone)
        z+=h
for i in range(6):
    x=A+.051+i*.035
    h=rng.uniform(.217,.296)
    box('Bound volume',x,x+.034,.05,.217,shelf,shelf+h,[paper,stone,cloth][i%3])
    for z in (.036,h-.033): box('Spine foil',x+.005,x+.029,.217,.218,shelf+z,shelf+z+.003,clay)

collection=group('07  Trailing olive')
px=B-.324
turn('Stoneware planter',px,.14,shelf,[(.06,0),(.076,.003),(.105,.044),(.116,.115),(.112,.155),(.102,.17),(.093,.17),(.092,.15)],stone)
turn('Soil',px,.14,shelf+.15,[(.092,0),(.092,.006)],shadow)
verts=[]; faces=[]
leaves=[([],[]) for _ in green]
for i in range(19):
    a=2*pi*i/19
    reach=rng.uniform(.12,.245)
    height=rng.uniform(.045,.22)
    drop=rng.uniform(.21,.45) if i in (3,4,5,6) else rng.uniform(.01,.17)
    if i in (3,4,5,6): reach=.225
    def path(t):
        return Vector((px+reach*cos(a)*t+.012*sin(t*9+a),-.14-reach*max(sin(a),-.19)*t,shelf+.156+height*sin(t*2.35)-drop*t**3))
    for j in range(19):
        t=j/18
        p=path(t)
        tangent=(path(t+.01)-p).normalized()
        u=tangent.cross(Vector((0,1,0))).normalized()
        v=tangent.cross(u)
        k=len(verts)
        for l in range(5): verts.append(p+.0016*(u*cos(l*2*pi/5)+v*sin(l*2*pi/5)))
        if j:
            for l in range(5): faces.append((k-5+l,k-5+(l+1)%5,k+(l+1)%5,k+l))
        if j<3 or j%2: continue
        vs,fs=rng.choice(leaves)
        k=len(vs)
        phi=a+(-1 if j%4 else 1)*rng.uniform(.7,1.7)
        direction=Vector((cos(phi),-sin(phi),rng.uniform(-1,.45))).normalized()*rng.uniform(.044,.088)
        side=Vector((sin(phi),cos(phi),0))*rng.uniform(.011,.022)
        for m in range(5):
            f=m/4
            mid=p+direction*f+Vector((0,0,.014*sin(f*pi)-.017*f*f))
            for l in (-1,0,1): vs.append(mid+side*l*(.025+sin(f*pi)) - Vector((0,0,.005*abs(l)*sin(f*pi))))
            if m:
                for l in (0,1):
                    q=k+3*m+l
                    fs.append((q-3,q-2,q+1,q))
surface('Stems',verts,faces,green[0])
for i,(vs,fs) in enumerate(leaves): surface('Leaves',vs,fs,green[i])

bpy.context.view_layer.update()
for col,depth in [(display,.32),(closet,.32),(console,.42)]:
    ys=[(ob.matrix_world@Vector(p)).y for ob in col.objects for p in ob.bound_box]
    assert abs(min(ys)+depth)<1e-6 and abs(max(ys))<1e-6
    print('Verified',col.name)
assert all(-.42001 <= (ob.matrix_world@v.co).y <= .00001 for ob in s.objects for v in ob.data.vertices)
# glTF has no rectangular emitters. Give the viewer soft light falloff
# on the backing wall using a translucent vertex-alpha mesh.
collection=group('08  Real-time light spill')
spill=mat('Warm reflected light',(1,.49,.17),1,alpha=.99,glow=1.65)
nodes=spill.node_tree.nodes
vc=nodes.new('ShaderNodeVertexColor')
vc.layer_name='Falloff'
spill.node_tree.links.new(vc.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
spill.node_tree.links.new(vc.outputs['Alpha'],nodes.get('Principled BSDF').inputs['Alpha'])
def wash(name,left,right,bottom,upper,depth,cols,rows,falloff):
    points=[]; quads=[]; colors=[]
    for j in range(rows+1):
        for i in range(cols+1):
            x=left+(right-left)*i/cols
            z=bottom+(upper-bottom)*j/rows
            k=len(points)
            points.append((x,-depth,z))
            colors.append((1,.49,.17,falloff(x,z)))
            if i and j: quads.append((k-cols-2,k-cols-1,k,k-1))
    ob=surface(name,points,quads,spill)
    ob.hide_render=True
    attr=ob.data.color_attributes.new(name='Falloff',type='FLOAT_COLOR',domain='POINT')
    for item,color in zip(attr.data,colors): item.color=color

def backlight(x,z):
    dx=max(abs(x-C)-tw/2,0)
    dz=max(abs(z-tz)-th/2,0)
    halo=.69*math.exp(-math.hypot(dx,dz)/.049)
    down=.40*math.exp(-((shelf-.066-z)/.20)**2)
    return min(.9,halo+down)
wash('Screen and shelf glow',A,B,top,shelf-.066,.001,62,64,backlight)
wash('Console glow',L,B,0,base,.001,36,6,
     lambda x,z:.39*min(1,(x-L)/.18,(B-x)/.18)*(.72+.28*z/base))
wash('Niche glow',B+.018,R-.018,low,high,.015,8,12,
     lambda x,z:.29*math.exp(-((high-z)/.22)**2))
for bottom, cap in zip(levels, levels[1:]+[H]):
    wash('Display light',L+.018,A-.018,bottom,cap-.01,.015,8,18,
         lambda x,z:.53*math.exp(-(cap-z)/.105)*min(1,(x-L)/.055,(A-x)/.055))
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=str(glb),export_apply=True,export_image_format='JPEG',export_jpeg_quality=92)
if '--glb-only' in __import__('sys').argv:
    raise SystemExit(0)
collection=group('Studio lighting')
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(loc,target,power,size,rgb=(1,.88,.79),width=None):
    data=bpy.data.lights.new('Softbox','AREA')
    data.energy=power
    data.color=rgb
    data.size=size
    if width:
        data.shape='RECTANGLE'
        data.size_y=width
    obj=bpy.data.objects.new('Softbox',data)
    collection.objects.link(obj)
    obj.location=loc
    aim(obj,target)
    if width and loc[2]==target[2]: obj.rotation_euler.rotate_axis("Z",pi/2)
light((-2.5,-3.6,3.8),(0,0,1.3),220,3.4)
light((2.7,-2.1,2.1),(0,0,1.1),110,2.5)
warm=(1,.54,.22)
light((C,-.22,shelf-.077),(C,0,shelf-.30),7,1.45,warm,.018)
light(((L+B)/2,-.30,base-.012),((L+B)/2,0,0),11,1.9,warm,.019)
light((B+.3,-.21,high-.011),(B+.3,-.08,low),2.4,.51,warm,.015)
for sign in (-1,1):
    z=tz+sign*(th/2-.006)
    light((C,-.014,z),(C,0,z+sign*.047),2.3,tw-.034,warm,.012)
    x=C+sign*(tw/2-.006)
    light((x,-.014,tz),(x+sign*.047,0,tz),1.3,th-.038,warm,.012)
for z in levels[1:]+[H]:
    light((X,-.21,z-.031),(X,-.12,z-.3),1.25,.18,(1,.52,.245))
cam=bpy.data.cameras.new('Architectural portrait')
s.camera=bpy.data.objects.new('TV wall',cam)
collection.objects.link(s.camera)
cam.lens=64
s.camera.location=(-2.01,-6.54,1.41)
aim(s.camera,(-.064,-.18,H/2))
collection.hide_viewport=True
s.world=bpy.data.worlds.new('Daylight')
s.world.color=(.32,.29,.26)
s.render.engine='CYCLES'
s.cycles.samples=10
s.cycles.use_denoising=True
s.cycles.max_bounces=6
s.render.resolution_x=1000
s.render.resolution_y=1180
s.render.resolution_percentage=100
s.render.filepath=str(out/'TV Station.png')
s.view_settings.look='AgX - Medium High Contrast'
for screen_data in bpy.data.screens:
    for area in screen_data.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=True
            space.shading.color_type='MATERIAL'
            space.region_3d.view_distance=4.8
            space.region_3d.view_location=(0,-.17,H/2)
            space.region_3d.view_rotation=(Vector((0,-.2,1.4))-Vector((-2,-6,2.25))).to_track_quat('-Z','Y')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'TV Station.blend'))
# Context for the product image only, excluded from both assets.
collection=group('Preview room')
plaster=mat('Warm plaster',(.63,.53,.44))
box('Wall',-6,6,-.12,-.001,-.15,4,plaster,0)
box('Floor',-6,6,0,9,-.08,0,wood,0)
box('Ceiling',-6,6,0,9,H+.001,H+.1,plaster,0)
bpy.ops.render.render(write_still=True)





