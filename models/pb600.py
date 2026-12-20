"""Build a full-resolution local PB600 from the user's Godot export in Blender."""
from pathlib import Path
from math import atan2, cos, sin, dist, pi
from functools import lru_cache
import json
import os
import struct
import tomllib
import sys
import bpy
import numpy as np
from mathutils import Vector as V, Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
import tracked as t

# The simulator GLBs and converted geometry stay local, outside version control.
source=Path(os.getenv('PB600_MODELS',Path.home()/'projects/pistenbully/sim/assets/models'))
data=json.loads((source/'rig.json').read_text())
groups={item['name']:item for item in data['groups']}
ground=data['track']['common']['ground_plane_y_m']
scale=np.array([-7,7,-7])
def world(point):
    return (np.asarray(point)-[0,ground,0])*scale

def pivot(group):
    return world(groups[group]['pivot'])

@lru_cache(None)
def glb(filename):
    raw=(source/filename).read_bytes()
    magic,version,size,n,kind=struct.unpack_from('<4s3I4s',raw)
    assert magic==b'glTF' and version==2 and size==len(raw) and kind==b'JSON'
    doc=json.loads(raw[20:20+n])
    assert len(doc['nodes'])==1 and set(doc['nodes'][0])<={'mesh','name'}
    def read(index,vector=True):
        a=doc['accessors'][index]
        view=doc['bufferViews'][a['bufferView']]
        assert (a['componentType'],a['type'])==((5126,'VEC3') if vector else (5125,'SCALAR'))
        assert not view.get('byteStride') and not a.get('sparse')
        offset=28+n+view.get('byteOffset',0)+a.get('byteOffset',0)
        return np.frombuffer(raw,'<f4' if vector else '<u4',a['count']*(3 if vector else 1),offset).reshape(-1,3)
    result=[]
    for prim in doc['meshes'][0]['primitives']:
        assert prim.get('mode',4)==4
        attr=prim['attributes']
        result.append((doc['materials'][prim['material']]['name'],read(attr['POSITION']),
                       read(attr['NORMAL']),read(prim['indices'],False)))
    return result

paints={'red_body':'D51D16','silver':'BBC4C6','light_grey':'AEB4BB','black':'25272B',
        'tpu_black':'14161A','tpu_yellow':'FCCC1B','dark_grey':'4C5156','blue':'31539B',
        'glass':t.window,'orange':'FF9915','white':'FCF9E9'}
# Keep original indices, split normals, fine detail and pivots. Positions are
# relative to the moving DIGM part. Draw the same geometry at rest for review.
source_groups=set()
rear_objects=[]
def add(filename,offset=(0,0,0),sign=scale):
    origin=np.asarray(t.pins[-1])
    basis=np.asarray(struct.unpack_from('<4f',t.parts[-1],48))
    rot=np.asarray(t.Quaternion((basis[3],*basis[:3])).to_matrix())
    for paint,pos,norm,tris in glb(filename):
        col=paints[paint]
        xyz=pos*sign+offset
        normals=norm*(sign/7)
        packed=np.empty(len(xyz),dtype=[('v','<f4',3),('n','<f4',3),('c','u1',4)])
        packed['v'],packed['n']=xyz,normals
        packed['c']=[*(round(v*255) for v in t.rgb(col)),255]
        source_groups.add(len(t.groups))
        t.groups.append(struct.pack('<5I',len(t.parts)-1,5 if paint=='glass' else 10,
                                    len(t.indices),tris.size,len(t.vertices)))
        t.vertices.extend(bytes(v) for v in packed)
        t.indices.extend(tris.ravel().tolist())
        mesh=bpy.data.meshes.new(filename)
        def blender(v):return (v[:,[0,2,1]]*[1,-1,1]).tolist()
        mesh.from_pydata(blender(xyz@rot.T+origin),[],tris.tolist())
        mesh.shade_smooth()
        mesh.normals_split_custom_set_from_vertices(blender(normals@rot.T))
        if col not in t.materials:
            m=bpy.data.materials.new(paint)
            m.use_nodes=True
            shader=m.node_tree.nodes.get('Principled BSDF')
            shader.inputs['Base Color'].default_value=(*t.rgb(col),1)
            shader.inputs['Roughness'].default_value=.16 if paint=='glass' else .47
            shader.inputs['Metallic'].default_value=.44 if paint in ('silver','light_grey') else .08
            t.materials[col]=m
        mesh.materials.append(t.materials[col])
        obj=bpy.data.objects.new(filename,mesh)
        t.scene.collection.objects.link(obj)
        if t.parts[-1].startswith(b'finisher'):
            rear_objects.append(obj)

roots={}
def assembly(name,origin,*names):
    roots[name]=len(t.parts)
    t.part(name,origin)
    for g in names:
        add(groups[g]['file'],pivot(g)-origin)

assembly('carrier',(0,0,0),'chassis','cab','light_bars','spotlight','beacons','tail_lights')
assembly('push',pivot('push_frame'),'push_frame')
assembly('blade',(0,.314,3.8854),'blade_slew','blade_tilt','blade_pitch','blade_center')
for side in ('left','right'):
    assembly(side,pivot('wing_'+side),'wing_'+side)
assembly('finisher',pivot('stinger_arms'),'stinger_arms','stinger','tiller_frame',
         'tiller_shaft_left','tiller_shaft_right')
for side in ('left','right'):
    name='finisher_'+side
    assembly(name,pivot(name),name)
assert len(t.indices)==3*data['triangle_counts']['group_files_total']

rig=[]
# Cylinder pin locations come from the simulator rather than the collision boxes.
actuators={a['name']:a for a in data['actuators']}
def cylinder(name,parent,child):
    actuator=actuators[name]
    u,v=[V(world(actuator[k]['world'])) for k in ('eye_a','eye_b')]
    length=(v-u).length
    # Keep the original clevises. The extended lift needs longer overlapping
    # sleeves to cover the stroke at transport height, including yaw.
    barrel,rod=(.78,.75) if name.startswith('tiller_lift_') else (.62,.68)
    for suffix,base,p,q,l,r,color in [('b',parent,u,v,barrel,.0035*actuator['body_diameter_mm'],t.black),
                                     ('r',child,v,u,rod,.0035*actuator['rod_diameter_mm'],t.rim)]:
        z=(q-p).normalized()
        ref=t.X if abs(z.x)<.92 else t.Y
        x=ref.cross(z).normalized()
        y=z.cross(x)
        # Only the added hydraulic sleeves and pins use procedural rings.
        t.tube(p,p+length*l*z,r,color,16)
        t.tube(p+length*(l-.065)*z,p+l*length*z,r*1.13,t.steel,16)
        t.tube(p-t.X*r*1.15,p+t.X*r*1.15,r*1.18,t.steel,12)
        t.part(name+suffix,p,roots[base],Matrix([x,y,z]).transposed())
    up='x' if ref==t.X else 'y'
    rig.append(f'[[pinned_ram]]\nframe = {roots[parent]}\nup = "{up}"\nbarrel = "{name}b"\nrod = "{name}r"\n')

for side in ('left','right'):
    cylinder('blade_lift_'+side,'carrier','push')
    cylinder('blade_slew_'+side,'carrier','blade')
    cylinder('blade_tilt_'+side,'push','blade')
    cylinder('wing_'+side,'blade',side)
    cylinder('tiller_lift_'+side,'carrier','finisher')
    cylinder('finisher_'+side,'finisher','finisher_'+side)
cylinder('blade_pitch','carrier','blade')

# The loop is the convex hull of the wheel circles at their actual stations.
def wheels(track):
    return [track['sprocket'],track['idler'],*track['road_wheels']]
def hull(points):
    def chain(seq):
        h=[]
        for x,y in seq:
            while len(h)>=2:
                a,b=h[-2]
                c,d=h[-1]
                if (c-a)*(y-b)>(d-b)*(x-a): break
                h.pop()
            h.append((x,y))
        return h[:-1]
    return chain(points)+chain(points[::-1])

points=[]
for wheel in wheels(data['track']['left']):
    _,y,z=world(wheel['center'])
    r=7*(wheel.get('radius_m') or wheel['root_radius_m'])
    for i in range(40):
        a=i*pi/20
        points.append((z+r*cos(a),y+r*sin(a)))
path=hull(sorted(points))[::-1]
edges=list(zip(path,path[1:]+path[:1]))
length=sum(dist(a,b) for a,b in edges)
common=data['track']['common']
count=common['grousers_per_side']
rig.insert(0,'[path]\npoints = ['+', '.join(f'[{z:.6f},{y:.6f}]' for z,y in path)+']\n')
for s,label in ((1,'left'),(-1,'right')):
    track=data['track'][label]
    for i in range(count):
        phase=(i+.5)*length/count
        rest=phase
        for a,b in edges:
            span=dist(a,b)
            if rest<span: break
            rest-=span
        z,y=[p+rest/span*(q-p) for p,q in zip(a,b)]
        angle=atan2(b[1]-a[1],a[0]-b[0])
        name=f'{label}_bar{i}'
        thick=7*common['belt_thickness_m']
        for belt in track['belts']:
            t.box(-7*belt['center_x'],y-.5*thick*cos(angle),z-.5*thick*sin(angle),
                  7*belt['width_m'],thick,length/count+.003,t.black,angle)
        t.part(name,(s*1.281,y,z),basis=Matrix.Rotation(angle,3,'X'))
        kind='outer' if i%2 else 'inner'
        variant=2 if i//2%3==2 else 1
        def shoe(key,dx=0):
            add(data['track_parts'][key+'_'+label]['file'],(-7*dx-s*1.281,0,0),np.array([-7,-7,7]))
        shoe(f'grouser_{kind}_{variant}')
        shoe('guide_inner')
        shoe('guide_outer')
        for dx in track['belt_clamp_x_offsets_m'][kind+'_grouser']:
            shoe('belt_clamp',dx)
        rig.append(f'[[track]]\nnode = "{name}"\nside = {s}\nphase_m = {phase:.6f}\n')
    for i,wheel in enumerate(wheels(track)):
        name=f'{label}_axle{i}'
        r=7*(wheel.get('radius_m') or wheel['pitch_radius_m'])
        t.part(name,world(wheel['center']))
        add(wheel['file'])
        rig.append(f'[[wheel]]\nnode = "{name}"\nside = {s}\nradius_m = {r:.6f}\n')

# Each primitive needs a separate index range. Share part-local vertices
# across repeated track shoes, wheels and pins to fit the 16 MiB mesh limit.
# The GLB data use exact keys. Allow for roundoff only when undoing the
# world transforms of the Blender-generated belt boxes and cylinder faces.
def pack_mesh():
    unique={}
    vertices=[]
    batches=[]
    for number,group in enumerate(t.groups):
        node,slot,start,size,base=struct.unpack('<5I',group)
        indices=t.indices[start:start+size]
        remap={}
        procedural=number not in source_groups
        for i in sorted(set(indices)):
            raw=t.vertices[base+i]
            key=raw
            if procedural:
                x,y,z,a,b,c,color=struct.unpack('<6fI',raw)
                key=(round(x,5),round(y,5),round(z,5),round(a,4),round(b,4),round(c,4),color)
            if key not in unique:
                unique[key]=len(vertices)
                vertices.append(raw)
            remap[i]=unique[key]
        t.indices[start:start+size]=[remap[i] for i in indices]
        if batches and batches[-1][:2]==[node,slot]:
            dst=batches[-1]
            assert dst[2]+dst[3]==start
            dst[3]+=size
        else:
            batches.append([node,slot,start,size,0])
    t.vertices[:]=vertices
    t.groups[:]=[struct.pack('<5I',*g) for g in batches]
    print('PB600',len(vertices),'shared vertices',flush=True)

pack_mesh()
t.finish(rig,'snowcat_rig.toml','pb600.mesh','PB600.jpg','sc_pb600.jpg',
         (11.8,-12.45,5.96),(0,-.02,1.064))


# A second, local review angle for the rear assembly.
cam=t.scene.camera
cam.location=(-10.65,13.75,7.1)
cam.rotation_euler=(V((0,.63,1.17))-cam.location).to_track_quat('-Z','Y').to_euler()
t.scene.render.resolution_percentage=100
t.scene.render.filepath=str(t.out.resolve()/'PB600-rear.jpg')
bpy.ops.render.render(write_still=True)


# Private side view at the actual upper stop. Rotate each cylinder half
# around its own eye to follow the moving linkage without stretching it.
spec=tomllib.loads(Path('src/sc_pb600/pb600.toml').read_text())
joint=next(j for j in spec['joint'] if j['name']=='stinger')
angle=next(a['max_deg'] for a in joint['axes'] if a['name']=='raise')
def scene_point(p):
    return V((p[0],-p[2],p[1]))

centre=scene_point(joint['at'])
turn=Matrix.Rotation(angle*pi/180,4,'X')
raised=Matrix.Translation(centre)@turn@Matrix.Translation(-centre)
for ob in rear_objects:
    ob.matrix_world=raised@ob.matrix_world
for ob in t.scene.objects:
    name=ob.name.split('.')[0]
    if name.startswith('finisher_') and name.endswith(('leftb','leftr','rightb','rightr')):
        ob.matrix_world=raised@ob.matrix_world
    if name.startswith('tiller_lift_'):
        ram=actuators[name[:-1]]
        u,v=[scene_point(world(ram[k]['world'])) for k in ('eye_a','eye_b')]
        end=raised@v
        rotation=(v-u).rotation_difference(end-u).to_matrix().to_4x4()
        a,b=(u,u) if name.endswith('b') else (v,end)
        ob.matrix_world=Matrix.Translation(b)@rotation@Matrix.Translation(-a)@ob.matrix_world
cam.location=(-14.3,6.9,4.6)
cam.rotation_euler=(V((0,-.45,1.6))-cam.location).to_track_quat('-Z','Y').to_euler()
t.scene.render.filepath=str(t.out.resolve()/'PB600-transport.jpg')
bpy.ops.render.render(write_still=True)
