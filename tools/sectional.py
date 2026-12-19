"""Run in Blender 4.4 background mode from the repository root."""
import bpy, bmesh, numpy as np
from math import sin, cos, pi, exp, radians
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'ref/Models/Sectional'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
def group(name):
    c=bpy.data.collections.new(name)
    s.collection.children.link(c)
    return c
frame=group('01   Upholstered frame')
seats=group('02   Seat pads and chaise')
backs=group('03   Back cushions')
throws=group('04   Accent pillows')
feet=group('05   Walnut feet')
studio=group('Studio | render only')

# Tile of irregular interlocking yarn, in linear light
rng=np.random.default_rng(42)
N=1024
y,x=np.mgrid[:N,:N]/N
def field(k):
    a=rng.standard_normal((k,k))
    def interp(axis,t):
        i=(t*k).astype(int)
        f=t*k-i
        f=f*f*(3-2*f)
        return np.take(axis,i,axis=0)*(1-f)[:,None]+np.take(axis,(i+1)%k,axis=0)*f[:,None]
    return interp(interp(a,x[0]).T,x[0])
u=x*93+.14*field(54)+.06*field(190)
v=y*93+.14*field(47)+.06*field(176)
h=np.maximum(np.cos(2*pi*u)+.62*np.cos(pi*v)*np.cos(pi*u),
             np.cos(2*pi*v)-.62*np.cos(pi*v)*np.cos(pi*u))
grain=field(512)
shade=np.clip(.85+.148*h+.085*field(124)+.055*grain+.026*field(16)+.033*field(N),.36,1.28)
def bitmap(name,data,raw=False):
    im=bpy.data.images.new(name,N,N,alpha=False)
    if raw: im.colorspace_settings.name='Non-Color'
    arr=np.ones((N,N,4),dtype=np.float32)
    arr[:,:,:3]=data
    im.pixels.foreach_set(arr.ravel())
    im.update()
    im.pack()
    return im
dy,dx=[(np.roll(h+.28*grain,1,i)-np.roll(h+.28*grain,-1,i))*.32 for i in [0,1]]
normal=np.stack([dx,dy,np.ones_like(dx)],axis=2)
bump=bitmap('Basketweave | normal',.5+.5*normal/np.linalg.norm(normal,axis=2,keepdims=True),True)
def fabric(name,color,wood=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*color,1)
    t=m.node_tree
    p=t.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.43 if wood else .84
    p.inputs['Sheen Weight'].default_value=0 if wood else .17
    tex=t.nodes.new('ShaderNodeTexImage')
    tex.location=(-600,300)
    val=1+.092*np.sin(2*pi*(x*26+.55*field(4)))+.1*grain if wood else shade
    tex.image=bitmap(name+' | color',np.clip(val[:,:,None]*color,0,1))
    t.links.new(tex.outputs[0],p.inputs['Base Color'])
    if not wood:
        tex=t.nodes.new('ShaderNodeTexImage')
        tex.image=bump
        tex.location=(-650,-40)
        n=t.nodes.new('ShaderNodeNormalMap')
        n.location=(-340,-40)
        t.links.new(tex.outputs[0],n.inputs['Color'])
        t.links.new(n.outputs[0],p.inputs['Normal'])
    return m
oat=fabric('Oat | basketweave',(.691,.557,.416))
cream=fabric('Ivory | basketweave',(.923,.82,.703))
clay=fabric('Caramel | basketweave',(.635,.426,.246))
nut=fabric('Walnut',(.39,.237,.128),True)

def mesh(name,verts,faces,mat,col,uv=None,sub=1):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.update()
    ob=bpy.data.objects.new(name,me)
    col.objects.link(ob)
    me.materials.append(mat)
    layer=me.uv_layers.new()
    for f in me.polygons:
        f.use_smooth=True
        for j,l in enumerate(f.loop_indices):
            pt=me.vertices[f.vertices[j]].co
            layer.data[l].uv=uv[f.index][j] if uv else (pt.x*4+pt.y*2,pt.z*4+pt.y*2)
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges) and all(len(f.verts)==4 for f in bm.faces)
    assert bm.calc_volume(signed=True)>0
    bm.to_mesh(me)
    bm.free()
    if sub:
        mod=ob.modifiers.new('Upholstery smoothing','SUBSURF')
        mod.levels=1
        mod.render_levels=2
    return ob

def cord(parent,pts,mat,col,r):
    pts=[(pts[i-1]+4*p+pts[(i+1)%len(pts)])/6 for i,p in enumerate(pts)]
    verts=[]; faces=[]; uv=[]
    length=0
    axis=min(range(3),key=lambda a:np.ptp([p[a] for p in pts]))
    up=Vector(tuple(int(i==axis) for i in range(3)))
    for i,p in enumerate(pts):
        d=(pts[(i+1)%len(pts)]-pts[i-1]).normalized()
        a=d.cross(up).normalized()
        b=d.cross(a)
        step=(p-pts[i-1]).length
        for j in range(6):
            t=j*pi/3
            verts.append(p+r*(a*cos(t)+b*sin(t)))
            k=(j+1)%6
            m=(i-1)%len(pts)
            faces.append((6*m+j,6*m+k,6*i+k,6*i+j))
            uv.append([(l/.32,w*r/.32) for l,w in [(length,j),(length,j+1),(length+step,j+1),(length+step,j)]])
        length+=step
    ob=mesh(parent.name+' | welt',verts,faces,mat,col,uv,0)
    ob.parent=parent

def pad(name,col,loc,size,r,puff,axis=None,angles=(0,0,0),mat=oat,kind='',seed=1):
    half=np.array(size)*.5
    def grid(a):
        e=a-r
        n=max(3,round(2*e/(.026 if kind=='pillow' else .059)))
        return np.r_[-a,-a+.46*r,np.linspace(-e,e,n+1),a-.46*r,a]
    grids=[grid(a) for a in half]
    if kind=='long':
        grids[1]=np.unique(np.r_[grids[1],[-.09,-.065,-.049,-.038,-.023,-.01,0,.02]])
    counts=[len(g)-1 for g in grids]
    def shape(q):
        core=np.clip(q,-half+r,half-r)
        delta=q-core
        p=core+delta*r/np.linalg.norm(delta)
        x,y,z=q/half
        for i,(a,b,c) in enumerate([(x,y,z),(y,x,z),(z,x,y)]):
            p[i]+=puff[i]*a*(1-b*b)*(1-c*c)
        if kind=='long':
            p[0]+=.201*(x+1)*.5*max(0,min(1,(-q[1]-.007)/.047))
        if kind=='pillow':
            p[0]+=x*(.029*z*z+.017*y*y)
            p[2]+=z*(.028*x*x+.014*y*y)
            p[1]+=y*(.018*(1-z*z)+.011*(1-x*x))
            for a,b in [(x,z),(z,x)]:
                w=1-abs(a)
                p[1]+=y*.009*sin(25*b+seed+6*a)*exp(-6*w)*sin(11*w)
            p[1]+=.016*x*z
        elif kind in ['back','seat','long']:
            a,b=(z,y) if kind=='back' else (y,z)
            t=1-abs(x)
            p[1 if kind=='back' else 2]+=b*(.003*sin(5*x+seed)*cos(3*a)+.0035*sin(14*a+seed+4*x)*exp(-6*t)*sin(10*t))
            if kind=='back':
                p[2]+=.013*(1-x*x)*max(0,-z)+.004*sin(4*x+seed)
        return Vector(p)
    verts=[]; faces=[]; uv=[]; ids={}
    def point(idx):
        key=tuple(idx)
        if key not in ids:
            ids[key]=len(verts)
            verts.append(shape(np.array([g[k] for g,k in zip(grids,key)])))
        return ids[key]
    for a in range(3):
        b,c=[i for i in range(3) if i!=a]
        for side in [0,counts[a]]:
            for i in range(counts[b]):
                for j in range(counts[c]):
                    face=[]; tex=[]
                    for u,v in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
                        idx=[0]*3
                        idx[a],idx[b],idx[c]=side,u,v
                        k=point(idx)
                        face.append(k)
                        tex.append(((verts[k][b] if kind=='long' and b==0 else grids[b][u])/.32,grids[c][v]/.32))
                    faces.append(face); uv.append(tex)
    ob=mesh(name,verts,faces,mat,col,uv)
    ob.location=loc
    ob.rotation_euler=tuple(map(radians,angles))
    if axis is not None:
        b,c=[i for i in range(3) if i!=axis]
        B,C=counts[b],counts[c]
        for side in ([0] if kind=='pillow' else [-1,1]):
            pts=[]
            for u,v in ([(i,0) for i in range(B)]+[(B,i) for i in range(C)]+[(i,C) for i in range(B,0,-1)]+[(0,i) for i in range(C,0,-1)]):
                q=np.zeros(3)
                q[axis]=side*(half[axis]-.46*r)
                q[b],q[c]=grids[b][u],grids[c][v]
                pts.append(shape(q))
            cord(ob,pts,mat,col,.00225 if kind!='pillow' else .0018)
    return ob

for sign,label in [(-1,'Left'),(1,'Right')]:
    pad(label+' arm',frame,(sign*1.27,0,.359),(.176,.99,.518),.041,(.005,.004,.009),0)
pad('Rear bolster rail',frame,(0,.42,.424),(2.37,.157,.632),.04,(.003,.004,.004))
pad('Seat deck',frame,(-.395,-.075,.196),(1.58,.836,.176),.031,(.002,.005,.002))
pad('Chaise deck',frame,(.79,-.49,.196),(.79,1.666,.176),.034,(.002,.004,.003),kind='long')
for i,x in enumerate([-.79,0,.79]):
    label=['Left','Middle','Right'][i]
    if i<2:
        pad(label+' seat',seats,(x,-.085,.371),(.789,.827,.17),.041,(.006,.009,.038),2,kind='seat',seed=i*3)
    else:
        pad('Chaise seat',seats,(x,-.49,.371),(.789,1.666,.17),.042,(.006,.008,.04),2,kind='long')
    pad(label+' back',backs,(x,.209,.659),(.791,.204,.433),.055,(.009,.047,.012),1,(-11+i,0,0),kind='back',seed=i*2)
pad('Ivory pillow',throws,(-.961,-.045,.641),(.354,.11,.355),.039,(.009,.077,.01),1,(-21,-11,16),cream,'pillow',2)
pad('Caramel pillow',throws,(.95,-.061,.641),(.36,.11,.357),.039,(.009,.077,.01),1,(-23,14,-23),clay,'pillow',6)

# Square tapered legs with small corner radii
for i,(x,y) in enumerate([(x,y) for x in [-1.273,1.273] for y in [-.405,.403]]+[(.477,-1.24),(1.29,-1.24),(.32,.392),(.32,-.41)]):
    verts=[]
    for z,r in [(0,.02),(.004,.021),(.106,.035),(.12,.035)]:
        for a,b in [(-1,-.8),(-.8,-1),(.8,-1),(1,-.8),(1,.8),(.8,1),(-.8,1),(-1,.8)]:
            verts.append((a*r+.013*np.sign(x)*(1-z/.12),b*r+.011*np.sign(y)*(1-z/.12),z))
    faces=[(8*k+j,8*k+(j+1)%8,8*k+(j+1)%8+8,8*k+j+8) for k in range(3) for j in range(8)]
    for k in (0,24):
        faces.extend(tuple(k+j for j in face) for face in [(0,1,2,3),(3,4,7,0),(4,5,6,7)])
    mesh('Foot %02d'%(i+1),verts,faces,nut,feet).location=(x,y,0)
print('Verified closed quad meshes',len(s.objects),sum(len(o.data.polygons) for o in s.objects),flush=True)
for ob in s.objects: ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(root/'public/3dmodels/big-room/sectional.glb'),use_selection=True,export_apply=True,export_yup=True)
bpy.ops.object.select_all(action='DESELECT')
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.cameras.new('Portrait lens')
cam.lens=88
s.camera=bpy.data.objects.new('Sectional | hero',cam)
studio.objects.link(s.camera)
s.camera.location=(1.04,-7.72,1.64)
aim(s.camera,(0,-.31,.422))
for loc,power,width in [((-2,-2.4,3.8),285,3.1),((3,-1,2.1),105,2.6),((0,2,3.8),320,3)]:
    light=bpy.data.lights.new('Softbox','AREA')
    light.energy=power
    light.shape='DISK'
    light.size=width
    obj=bpy.data.objects.new('Softbox',light)
    studio.objects.link(obj)
    obj.location=loc
    aim(obj,(0,0,.4))
studio.hide_viewport=True
s.world=bpy.data.worlds.new('Studio fill')
s.world.color=(.42,.42,.42)
s.render.engine='CYCLES'
s.cycles.samples=16
s.cycles.use_denoising=True
s.cycles.max_bounces=3
s.render.film_transparent=True
s.render.resolution_x=1800
s.render.resolution_y=920
s.render.resolution_percentage=100
s.render.filepath=str(out/'Sectional.png')
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=True
            space.shading.color_type='MATERIAL'
            space.region_3d.view_distance=3.6
            space.region_3d.view_location=(0,-.32,.42)
            space.region_3d.view_rotation=(Vector((0,-.32,.42))-Vector((2,-5,2.3))).to_track_quat('-Z','Y')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Sectional.blend'))
bpy.ops.render.render(write_still=True)
s.camera.location=(4.5,-7.3,4.1)
s.camera.data.lens=72
aim(s.camera,(0,-.34,.4))
s.render.resolution_y=1240
s.render.resolution_percentage=65
s.render.filepath=str(out/'angle.png')
bpy.ops.render.render(write_still=True)

