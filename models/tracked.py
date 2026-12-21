"""Shared Blender primitives, DIGM writer and studio for tracked machines."""
from math import sin, cos, pi, atan2, tau, dist
from pathlib import Path
from collections import defaultdict
import struct
import bpy
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.geometry import tessellate_polygon
from separate import separate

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
        stored=bytes.fromhex(paint)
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
                                *stored,255)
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

def notched(ring):
    normal=sum((ring[i-1].cross(ring[i]) for i in range(len(ring))),V())
    if normal.length<1e-9: return False
    normal.normalize()
    edges=[(ring[i]-ring[i-1]).normalized() for i in range(len(ring))]
    return any(edges[i-1].cross(edges[i]).dot(normal)<-1e-3 for i in range(len(ring)))

def prism(a,b,c):
    n=len(a)
    if notched(a) or notched(b):
        def area(ring): return sum((ring[i-1].cross(ring[i]) for i in range(n)),V())
        if area(a).dot(sum(b,V())-sum(a,V()))<0: a,b=a[::-1],b[::-1]
        for ring,out in ((a,-area(a)),(b,area(b))):
            for i,j,k in tessellate_polygon([ring]):
                p,q,r=ring[i],ring[j],ring[k]
                faces[c].append((p,q,r) if (q-p).cross(r-p).dot(out)>0 else (p,r,q))
        for i in range(n):
            faces[c].extend([(a[i-1],a[i],b[i]),(a[i-1],b[i],b[i-1])])
        return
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

def finish(rig, rig_file, mesh_file, photo, thumbnail, camera, target):
    (out/rig_file).write_text('\n'.join(rig))
    with (out/mesh_file).open('wb') as f:
        f.write(struct.pack('<4s5I',b'DIGM',2,len(parts),len(groups),len(vertices),len(indices)))
        f.write(b''.join(parts+groups+vertices))
        f.write(struct.pack(f'<{len(indices)}I',*indices))
    separate(out/mesh_file)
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
    bpy.ops.object.camera_add(location=camera)
    cam=bpy.context.object
    scene.camera=cam
    cam.data.lens=51
    cam.rotation_euler=(V(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='CYCLES'
    scene.cycles.samples=16
    scene.render.resolution_x=1280
    scene.render.resolution_y=800
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=94
    scene.render.filepath=str(out.resolve()/photo)
    bpy.ops.render.render(write_still=True)
    scene.render.resolution_percentage=50
    scene.render.filepath=str(out.resolve()/thumbnail)
    bpy.ops.render.render(write_still=True)
