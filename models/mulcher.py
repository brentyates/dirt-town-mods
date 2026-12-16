"""Generate the original M800 DIGM, moving track rig and station photo in Blender."""
from math import sin, cos, pi, atan2, tau, dist
from pathlib import Path
from collections import defaultdict
import struct
import bpy
from mathutils import Vector as V, Matrix, Quaternion

out = Path('build/models')
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
coal, steel, rim, black = '22262A','545D62','879197','111418'
cab, window, trim, steel2 = '30383D','49707D','A5A79B','42494E'
red, darkred, white, orange = 'D72E25','90241F','E8E7DB','FF9116'
parts, groups, vertices, indices, pins = [], [], [], [], []
materials = {}
faces = defaultdict(list)
X,Y,Z = V((1,0,0)),V((0,1,0)),V((0,0,1))
def rgb(c):
    return [((int(c[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]

def part(name, origin=(0,0,0), parent=-1, basis=None):
    # Child geometry is in pin space. The preview uses the identical world triangles.
    o=V(origin)
    basis=basis or Matrix.Identity(3)
    rot=basis.to_quaternion()
    offset=o-pins[parent] if parent>=0 else o
    parts.append(struct.pack('<32si7f',name.encode(),parent,*offset,rot.x,rot.y,rot.z,rot.w))
    pins.append(o)
    for paint,tris in faces.items():
        col=rgb(paint)
        if paint not in materials:
            m=bpy.data.materials.new(paint)
            m.diffuse_color=(*col,1)
            m.use_nodes=True
            shader=m.node_tree.nodes.get('Principled BSDF')
            shader.inputs['Base Color'].default_value=(*col,1)
            shader.inputs['Roughness'].default_value=.21 if paint==window else .55
            shader.inputs['Metallic'].default_value=.35 if paint in (steel,rim,trim) else .08
            materials[paint]=m
        pts=[]
        unique={}
        start=len(indices)
        for tri in tris:
            a,b,c=tri
            normal=(b-a).cross(c-a)
            if normal.length<1e-8: continue
            n=basis.transposed()@normal.normalized()
            for p in tri:
                pts.append((p.x,-p.z,p.y))
                key=struct.pack('<6f4B',*(basis.transposed()@(p-o)),*n,
                                *(round(v*255) for v in col),255)
                indices.append(unique.setdefault(key,len(unique)))
        groups.append(struct.pack('<5I',len(parts)-1,5 if paint==window else 10,
                                  start,len(indices)-start,len(vertices)))
        vertices.extend(unique)
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(pts,[],[(i,i+1,i+2) for i in range(0,len(pts),3)])
        obj=bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(obj)
        mesh.materials.append(materials[paint])
    faces.clear()

def prism(a,b,c):
    n=len(a)
    mid=(sum(a,V())+sum(b,V()))/(2*n)
    def face(poly):
        q,r,s=poly[:3]
        if (r-q).cross(s-q).dot(q-mid)<0: poly=poly[::-1]
        for k in range(2,len(poly)):
            faces[c].append((poly[0],poly[k-1],poly[k]))
    face(a)
    face(b)
    for i in range(n):
        face([a[i-1],a[i],b[i],b[i-1]])

def plate(x,w,zy,c):
    prism(*[[V((x+s*w/2,y,z)) for z,y in zy] for s in (-1,1)],c)

def box(x,y,z,w,h,d,c,angle=0):
    a,b=cos(angle),sin(angle)
    plate(x,w,[(z+v*d*a/2+u*h*b/2,y+u*h*a/2-v*d*b/2)
               for u,v in ((1,1),(1,-1),(-1,-1),(-1,1))],c)

def tube(a,b,r,c,n=10):
    p,q=V(a),V(b)
    axis=(q-p).normalized()
    u=axis.orthogonal().normalized()*r
    v=axis.cross(u)
    prism(*[[t+u*cos(k*tau/n)+v*sin(k*tau/n) for k in range(n)] for t in (p,q)],c)

def hub(x,y,z,r,w,c,n=20):
    tube((x-w/2,y,z),(x+w/2,y,z),r,c,n)

def rail(x,points,r,c):
    for (a,b),(d,e) in zip(points,points[1:]):
        tube((x,b,a),(x,e,d),r,c)

def logo(s,z,y,x,w,h,text):
    data=bpy.data.curves.new('mark','FONT')
    data.body=text
    data.resolution_u=3
    obj=bpy.data.objects.new('temp',data)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    mesh=obj.to_mesh()
    mesh.calc_loop_triangles()
    xy=[v.co for v in mesh.vertices]
    l,r=min(v.x for v in xy),max(v.x for v in xy)
    low,high=min(v.y for v in xy),max(v.y for v in xy)
    for tri in mesh.loop_triangles:
        abc=[V((s*x,y+h*((xy[k].y-low)/(high-low)-.5),
                z-s*w*((xy[k].x-l)/(r-l)-.5))) for k in tri.vertices]
        if (abc[1]-abc[0]).cross(abc[2]-abc[0]).x*s<0: abc.reverse()
        faces[white].append(abc)
    obj.to_mesh_clear()
    bpy.data.objects.remove(obj,do_unlink=True)

# Long tapered engine doghouse, rear service grille and counterweight.
box(0,.945,-.55,1.33,.81,3.94,coal)
box(0,.85,-2.43,1.77,.47,.49,steel2)
box(0,.83,-2.68,.41,.19,.16,red)
plate(0,1.92,[(-2.7,1.14),(-2.71,1.97),(-2.42,2.30),(-.38,2.49),
               (-.09,2.34),(-.08,1.14)],cab)
box(0,1.77,-2.722,1.52,.62,.045,black)
for i in range(10):
    box(0,1.51+i*.056,-2.75,1.48,.023,.03,steel2)
for x in (-.66,0,.66):
    box(x,1.77,-2.778,.042,.66,.042,steel)
# Cab glazing and the sloping front forestry cage.
profile=[(-.20,1.43),(-.09,2.91),(.10,3.08),(1.44,3.08),(1.58,2.94),(1.39,1.43)]
plate(0,1.61,profile,coal)
plate(0,1.65,[(.01,1.81),(.04,2.86),(1.37,2.86),(1.27,1.81)],window)
box(0,2.41,1.536,1.42,1.09,.04,window,.124)
box(0,3.095,.77,1.88,.18,1.8,black)
box(0,3.198,.78,1.81,.041,1.70,steel2)
for i in range(-6,7):
    x=i*.107
    tube((x,1.82,1.536),(x,2.97,1.682),.012,coal,6)
for i in range(7):
    box(0,1.88+i*.164,1.55+i*.021,1.5,.02,.024,coal)
box(0,1.59,1.46,1.29,.41,.16,steel2)
for i in range(6):
    box(0,1.46+.052*i,1.551,1.03,.027,.031,black)
box(0,2.15,.65,.53,.58,.4,black)
box(0,2.29,.98,.5,.14,.2,coal)
for s in (-1,1):
    x=.835*s
    rail(x,[(-2.51,2.24),(-.52,2.6),(-.07,3.15),(1.57,3.15),(1.68,2.97),(1.49,1.46)],.071,steel2)
    rail(x,[(.0,1.46),(.0,2.98)],.06,coal)
    for z in (.17,1.21):
        box(x,2.35,z,.058,1.09,.063,black)
    for i in range(5):
        box(x,2.0+i*.185,.75,.036,.022,1.37,coal)
    box(x,1.672,.615,.077,.27,1.25,red)
    box(x,1.407,.72,.18,.081,1.29,steel)
    tube((x,2.09,.19),(x,2.36,.19),.023,trim)
    box(s*.70,3.07,1.654,.35,.151,.108,steel)
    for i in (-1,0,1):
        box(s*.70+i*.095,3.07,1.713,.078,.083,.016,white)
    box(.745*s,1.39,-2.735,.258,.113,.063,red)
    plate(s*.976,.04,[(-2.62,1.27),(-2.6,1.93),(-2.38,2.209),(-1.28,2.30),(-1.28,1.27)],black)
    for i in range(16):
        box(s*1.012,1.747,-2.46+.071*i,.044,.73,.029,steel2,-.22)
    plate(s*.983,.06,[(-1.33,1.32),(-1.28,2.31),(-.43,2.388),(-.24,2.25),(-.24,1.32)],steel2)
    plate(s*1.02,.025,[(-2.59,1.21),(-2.4,1.405),(-.27,1.52),(-.27,1.30)],red)
    logo(s,-.79,1.96,1.021,.789,.209,'M800')
    logo(s,-.79,1.737,1.021,.735,.093,'PRAIRIE')
    for z in (-2.32,-.39):
        for y in (1.53,2.119):
            hub(s*1.045,y,z,.028,.024,rim,6)
    # Undercarriage guards between the rolling gear.
    box(s, .55,0,.35,.46,3.37,coal)
    plate(s*1.18,.064,[(-1.59,.48),(-1.35,.73),(1.30,.73),(1.61,.49)],steel2)
    for i in range(7):
        hub(s*1.22,.605,-1.11+.37*i,.045,.054,rim,6)
    hub(s*.62,1.2,1.48,.168,.267,black)
tube((-.69,2.15,-.78),(-.69,2.93,-.78),.106,steel)
tube((-.69,2.93,-.78),(-.69,3.084,-.94),.096,black)
tube((.61,3.2,.09),(.61,3.363,.09),.074,orange)
part('carrier')

# Sloped cheek plates, sector shields, lift arms and comb.
axis=(0,.64,3.32)
box(0,.782,2.72,2.344,.691,.16,coal)
plate(0,2.43,[(2.66,1.057),(2.985,1.343),(3.59,1.343),(3.845,1.137),
               (3.66,1.095),(2.97,1.11)],steel2)
box(0,1.241,3.727,2.42,.135,.147,red,-.60)
box(0,2.019,4.055,2.27,.176,.182,steel2)
box(0,2.025,4.155,2.05,.071,.025,red)
for i in range(-6,7):
    plate(i*.167,.045,[(4.12,1.97),(4.242,1.907),(4.12,2.09)],rim)
for i in range(-21,22):
    x=i*.052
    for j in range(4):
        tube((x,1.15-j*.07,3.80),(x,1.08-j*.07,3.80),.015 if j%2 else .021,steel if j%2 else rim,6)
for s in (-1,1):
    plate(.616*s,.192,[(1.38,1.30),(1.46,1.059),(2.65,.612),(2.788,1.026),(2.29,1.21)],steel2)
    hub(.723*s,1.20,1.48,.112,.074,red)
    hub(.768*s,1.20,1.48,.063,.053,rim)
    plate(s*1.276,.181,[(2.709,.242),(2.709,1.044),(3.02,1.324),(3.63,1.324),
                         (3.90,1.04),(3.81,.416),(3.56,.235)],coal)
    plate(s*1.278,.246,[(2.69,.236),(2.79,.172),(3.76,.172),(3.949,.35),(2.82,.298)],steel)
    for r,w,x,c in ((.339,.058,1.377,steel2),(.263,.05,1.419,darkred),(.196,.076,1.461,red),(.095,.042,1.51,steel)):
        hub(s*x,.64,3.32,r,w,c)
    for i in range(8):
        hub(s*1.506,.64+.155*cos(i*pi/4),3.32+.155*sin(i*pi/4),.021,.024,trim,6)
    rail(s*1.044,[(3.03,1.23),(3.47,1.46),(4.06,2.02)],.093,steel2)
    tube((s*1.044,1.27,3.59),(s*1.044,2.02,4.03),.075,coal)
    tube((s*1.044,1.28,2.94),(s*1.044,1.635,3.661),.06,black)
    tube((s*1.044,1.635,3.661),(s*1.044,1.90,3.974),.037,rim)
    rail(s*.479,[(1.57,1.49),(2.17,1.38),(2.76,1.06)],.038,black)
part('head',axis)

# 13 rows of four staggered tools. Teeth at the ends run flush with the mouth.
hub(0,.64,3.32,.326,2.29,steel2,32)
for i in range(13):
    x=(i-6)*.18
    hub(x,.64,3.32,.346,.087,coal,24)
    for j in range(4):
        a=j*pi/2+abs(i-6)*.352
        for radius,w,h,d,c in ((.366,.134,.092,.125,steel),(.416,.089,.058,.081,trim),(.442,.074,.016,.057,white)):
            box(x,.64+cos(a)*radius,3.32+sin(a)*radius,w,h,d,c,a)
        hub(x,.64+cos(a)*.381,3.32+sin(a)*.381,.023,.154,black,6)
part('drum',axis)

# Pin frames point along each cylinder bore in local +Z with X as reference up.
rig=[]
for s,which in ((1,'l'),(-1,'r')):
    u,v=V((s*.595,1.936,1.53)),V((s*.595,1.121,2.689))
    for name,parent,p,q,l,r,c in [('barrel',0,u,v,.835,.079,red),('rod',1,v,u,.762,.047,'D9DFDC')]:
        z=(q-p).normalized()
        x=X.cross(z).normalized()
        y=z.cross(x)
        tube(p,p+l*z,r,c,14)
        tube(p+(l-.075)*z,p+l*z,r*1.08,coal)
        hub(*p,.103,.191,steel2)
        hub(*p,.06,.219,trim)
        part(which+'_'+name,p,parent,Matrix([x,y,z]).transposed())
    rig.append(f'[[pinned_ram]]\nframe = 0\nup = "x"\nbarrel = "{which}_barrel"\nrod = "{which}_rod"\n')

# Shoe centres run from the toe to the heel along the ground.
path=[]
for s in (-1,1):
    for i in range(11):
        a=i*pi/10
        path.append((s*(1.56+.448*sin(a)),.5+s*.448*cos(a)))
edges=list(zip(path,path[1:]+path[:1]))
length=sum(dist(a,b) for a,b in edges)
rig.insert(0,'[path]\npoints = ['+', '.join(f'[{z:.6f},{y:.6f}]' for z,y in path)+']\n')
count=44
for s,label in ((1,'l'),(-1,'r')):
    for i in range(count):
        phase=(i+.5)*length/count
        rest=phase
        for a,b in edges:
            l=dist(a,b)
            if rest<l: break
            rest-=l
        z,y=[p+rest/l*(q-p) for p,q in zip(a,b)]
        angle=atan2(b[1]-a[1],a[0]-b[0])
        name=f'{label}_pad{i}'
        box(s,y,z,.60,.058,.195,steel2,angle)
        box(s,y-.039*cos(angle),z-.039*sin(angle),.588,.024,.038,steel,angle)
        box(s,y+.049*cos(angle),z+.049*sin(angle),.197,.049,.193,black,angle)
        part(name,(s,y,z),basis=Matrix.Rotation(angle,3,'X'))
        rig.append(f'[[track]]\nnode = "{name}"\nside = {s}\nphase_m = {phase:.6f}\n')
    for i,(z,y,r) in enumerate([(-1.56,.5,.363),(1.56,.5,.363)]+[(k*.38,.269,.155) for k in range(-3,4)]):
        name=f'{label}_roller{i}'
        hub(s,y,z,r,.405,black)
        hub(s*1.193,y,z,r*.87,.073,steel)
        hub(s*1.24,y,z,r*.68,.052,coal)
        hub(s*1.27,y,z,r*.36,.035,darkred if i<2 else steel2)
        if i<2:
            for k in range(10):
                hub(s*1.275,y+.19*cos(k*tau/10),z+.19*sin(k*tau/10),.022,.03,trim,6)
        part(name,(s,y,z))
        rig.append(f'[[wheel]]\nnode = "{name}"\nside = {s}\nradius_m = {r}\n')

(out/'track_rig.toml').write_text('\n'.join(rig))
with (out/'breaker.mesh').open('wb') as f:
    f.write(struct.pack('<4s5I',b'DIGM',2,len(parts),len(groups),len(vertices),len(indices)))
    f.write(b''.join(parts+groups+vertices))
    f.write(struct.pack(f'<{len(indices)}I',*indices))
print(len(parts),'parts',len(indices)//3,'triangles',flush=True)

# Station photograph from the same mesh. No texture or asset dependencies.
scene.world=bpy.data.worlds.new('Overcast')
scene.world.color=(.46,.52,.61)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.013))
mat=bpy.data.materials.new('floor')
mat.use_nodes=True
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.30,.33,.35,1)
bpy.context.object.data.materials.append(mat)
for pos,power,size in [((4,-4,8),1350,5),((-3,1,6),1070,4),((0,-6,3),490,3)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp=bpy.context.object
    lamp.data.energy=power
    lamp.data.shape='DISK'
    lamp.data.size=size
    lamp.rotation_euler=(V((0,0,1))-lamp.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(8.8,-10.8,5.7))
cam=bpy.context.object
scene.camera=cam
cam.data.lens=51
cam.rotation_euler=(V((0,-.88,1.36))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.render.resolution_x=1280
scene.render.resolution_y=800
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=94
scene.render.filepath=str(out.resolve()/'M800.jpg')
bpy.ops.render.render(write_still=True)
scene.render.resolution_percentage=50
scene.render.filepath=str(out.resolve()/'sc_breaker800.jpg')
bpy.ops.render.render(write_still=True)
