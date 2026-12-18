"""Generate the vehicle mesh with Blender 4.3 in background mode. Units are metres."""
from pathlib import Path
import bpy, math, struct
from mathutils import Vector
from collections import defaultdict

ink='162533'; ivory='FAF5E7'; steel='85949C'; black='222629'; alu='BBC5C6'; gold='FCAC24'
orange='FF601E'; red='D83627'; green='13665A'; teal='00C6BB'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
out=Path("build/models")
out.mkdir(parents=True,exist_ok=True)
import os
fontdir=Path(os.environ.get('DEJAVU_DIR','/usr/share/fonts/truetype/dejavu'))
fonts=[bpy.data.fonts.load(str(fontdir / ('DejaVuSansCondensed-Bold'+v+'.ttf'))) for v in ('','Oblique')]
mats={}
def linear(col):
    return tuple(round(255*((int(col[i:i+2],16)/255+0.055)/1.055)**2.4) for i in (0,2,4))
def add(obj,c,x,h,d,bev=0):
    if c not in mats:
        m=bpy.data.materials.new(c)
        m.diffuse_color=tuple(a/255 for a in linear(c))+(1,)
        mats[c]=m
    obj.data.materials.append(mats[c])
    obj.location=(x,-d,h)
    if bev:
        mod=obj.modifiers.new('edges','BEVEL')
        mod.width=bev
        mod.segments=1
    return obj
def poly(pts,d,t,c,bev=0):
    # Positive depth faces out from the rear coupler toward the printed side.
    if sum(x*y2-x2*y for (x,y),(x2,y2) in zip(pts,pts[1:]+pts[:1]))<0: pts=pts[::-1]
    n=len(pts)
    verts=[(x,-z,y) for z in (d+t/2,d-t/2) for x,y in pts]
    faces=[list(range(n)),list(reversed(range(n,n*2)))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,i+n,j+n,j))
    mesh=bpy.data.meshes.new('sheet')
    mesh.from_pydata(verts,[],faces)
    ob=bpy.data.objects.new('plate',mesh)
    scene.collection.objects.link(ob)
    return add(ob,c,0,0,0,bev)
def box(x,h,d,w,y,t,c,b=0):
    return poly([(x+u*w/2,h+v*y/2) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]],d,t,c,b)
def disk(x,h,d,r,t,c,n=12):
    return poly([(x+r*math.cos(i*math.tau/n),h+r*math.sin(i*math.tau/n)) for i in range(n)],d,t,c)
def label(s,x,h,d,w,y,c,italic=0,space=1.0):
    f=bpy.data.curves.new('lettering','FONT')
    f.body=s
    f.resolution_u=4
    f.font=fonts[italic]
    f.space_character=space
    f.extrude=.002
    ob=bpy.data.objects.new('type',f)
    scene.collection.objects.link(ob)
    ob.rotation_euler.x=math.pi/2
    bpy.context.view_layer.update()
    xs,ys,_=zip(*ob.bound_box)
    sx=w/(max(xs)-min(xs)); sy=y/(max(ys)-min(ys))
    ob.scale=(sx,sy,1)
    add(ob,c,x-sx*(max(xs)+min(xs))/2,h-sy*(max(ys)+min(ys))/2,d)
from mathutils import Matrix
from math import sin,cos,pi
och='EA9224'; sun='FFB837'; rust='A95218'; cab='FFCC59'; coal='253038'; dark='151A20'; tyre='252627'; tread='303236'; chrome='CAD8DE'; ink='132632'; glass='659495'; red='ED452A'; light='FFF3C6'; jade='136761'
ranges=[];parts=[];verts=[];idx=[]
def part(name,pivot):
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    groups=defaultdict(list)
    px,py,pz=pivot
    for obj in scene.objects:
        col=obj.data.materials[0].name
        ev=obj.evaluated_get(graph)
        me=ev.to_mesh()
        me.transform(obj.matrix_world)

        if name in ('bowl','bridge','apron','rear_frame','ejector','tyre2','tyre3'):
            for v in me.vertices:
                x,d,h=v.co
                if name in ('bowl','bridge','apron') and abs(x)>1.44:
                    if not (name=='bowl' and col in (G,A) and h<.66):
                        x=math.copysign(1.44+(abs(x)-1.44)*.6,x)
                if name in ('rear_frame','ejector','tyre2','tyre3'):d-=.78
                if name=='bowl' and d>2.27:
                    d-=min(.78,(d-2.27)*.78/.98)
                v.co=(x,d,h)
            me.update()
        me.calc_loop_triangles()
        for tri in me.loop_triangles:
            if tri.area<1.e-8: continue
            nx,ny,nz=tri.normal
            for k in tri.vertices:
                x,y,z=me.vertices[k].co
                groups[col].append(struct.pack('<6f4B',x-px,z-py,-y-pz,nx,nz,-ny,*linear(col),255))
        ev.to_mesh_clear()
    for col,vs in groups.items():
        unique={}
        ranges.append(struct.pack('<5I',len(parts),5 if col==glass else 10,len(idx),len(vs),len(verts)))
        idx.extend(unique.setdefault(v,len(unique)) for v in vs)
        verts.extend(unique)
    parts.append(struct.pack('<32si7f',name.encode(),-1,*pivot,0,0,0,1))
    for obj in list(scene.objects): bpy.data.objects.remove(obj,do_unlink=True)
def rod(a,b,r,c,n=9):
    p,q=[Vector((x,-z,y)) for x,y,z in (a,b)]
    u=(q-p).normalized()
    v=u.orthogonal().normalized()
    w=u.cross(v)
    vs=[pt+r*(v*cos(j*2*pi/n)+w*sin(j*2*pi/n)) for pt in (p,q) for j in range(n)]
    fs=[list(reversed(range(n))),list(range(n,2*n))]+[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
    me=bpy.data.meshes.new('rod');me.from_pydata(vs,[],fs)
    ob=bpy.data.objects.new('rod',me);scene.collection.objects.link(ob);add(ob,c,0,0,0)
def post(x,z,y1,y2,r,c,n=9):rod((x,y1,z),(x,y2,z),r,c,n)
def hub(x,y,z,r,w,c,n=14):rod((x-w/2,y,z),(x+w/2,y,z),r,c,n)
def side(x,y,z,w,h,s,c):
    ob0=set(scene.objects)
    label(s,0,y,0,w,h,c,1)
    ob=next(iter(set(scene.objects)-ob0))
    ob.matrix_world=Matrix.Translation((x,-z,0)) @ Matrix.Rotation(math.copysign(pi/2,x),4,'Z') @ ob.matrix_basis
def bolt(x,y,z):hub(x,y,z,.032,.028,chrome,6)
def rail(x,y,z,w):
    for h in (y+.51,y+.96):rod((x,h,z-w/2),(x,h,z+w/2),.022,och)
    for v in (-1,0,1):post(x,z+v*w/2,y,y+.96,.026,och)
from math import radians as rad, atan2, sqrt
# Powder coat, castings, undercarriage, rubber and glass.
Y='DDA129'; H='EDB53B'; M='C48B22'; W='A76F21'; K='23272B'; D='171B1E'; F='353A3D'
G='62686A'; A='BFC6BE'; R='B73925'; T='F3DC99'; glass='476574'; tire='363532'
def plate(x,zy,w,c,b=0):
    # Profile in side elevation, swept across the width
    ob=poly(zy,0,w,c,b)
    ob.rotation_euler.z=-pi/2
    ob.location.x=x
    return ob
def tube(points,r,c,n=8):
    for a,b in zip(points,points[1:]):rod(a,b,r,c,n)
def sweep(x,prof,w,c):
    # A sequence of (height, depth, width, horizontal centre) rings.
    vs=[]
    for h,z,width,mid in prof:
        vs.extend([(mid-width/2,-z,h),(mid+width/2,-z,h)])
    quads=[]
    for j in range(len(prof)):
        a=j*2;b=(a+2)%len(vs)
        quads.append((a,a+1,b+1,b))
    quads.extend([tuple(range(0,len(vs),2))[::-1],tuple(range(1,len(vs),2))])
    mesh('plate',vs,quads,c)
def mesh(name,vs,fs,c):
    import bmesh
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs)
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free()
    o=bpy.data.objects.new(name,me);scene.collection.objects.link(o);add(o,c,0,0,0)
def lathe(x,y,z,prof,c,n=18):
    # Closed tyre, rim and flange sections around the axle
    vs=[(x+d,-z+r*sin(k*2*pi/n),y+r*cos(k*2*pi/n)) for d,r in prof for k in range(n)]
    fs=[]
    for j in range(len(prof)):
        for k in range(n):
            a=j*n+k;b=j*n+(k+1)%n
            fs.append((a,b,(b+n)%len(vs),(a+n)%len(vs)))
    mesh('turning',vs,fs,c)
def arch(x,y,z,rad0,rad1,start,end,w,c,n=10):
    ang=[rad(v) for v in [start+(end-start)*k/n for k in range(n+1)]]
    plate(x,[(z+r*cos(a), y+r*sin(a)) for r,L in [(rad1,ang),(rad0,ang[::-1])] for a in L],w,c)
def strap(x,zy,w,h,c):
    a,b=zy
    q=atan2(b[1]-a[1],b[0]-a[0]);u=-sin(q)*h/2;v=cos(q)*h/2
    plate(x,[(z+u*t,y+v*t) for (z,y),t in [(a,1),(b,1),(b,-1),(a,-1)]],w,c)
def grate(x,y,z,w,h,c,n):
    for j in range(n):box(x,y+h*((j+.5)/n-.5),z,w,h*.27/n,.026,c)
def flange(x,y,z,r,c):
    hub(x,y,z,r,.057,c,12)
    hub(x+math.copysign(.043,x),y,z,.59*r,.037,M,10)
def wheel(j):
    # 23.5-class open chevron flotation tyres. Dished, mirrored rims.
    x=1.2*(-1 if j%2 else 1);y=.985;z=3.63 if j<2 else -5.15
    lathe(x,y,z,[(-.322,.426),(-.365,.5),(-.399,.625),(-.405,.707),(-.381,.837),(-.319,.914),(-.24,.937),(.24,.937),(.319,.914),(.381,.837),(.405,.707),(.399,.625),(.365,.5),(.322,.426)],tire,24)
    hub(x,y,z,.433,.44,W,24)
    for d in [-1,1]:
        lathe(x,y,z,[(d*a,r) for a,r in [(.17,.345),(.23,.347),(.315,.388),(.353,.435),(.381,.436),(.38,.473),(.327,.47),(.196,.42)]],Y)
        lathe(x,y,z,[(d*a,r) for a,r in [(.377,.493),(.386,.51),(.38,.527),(.366,.52)]],D)
        hub(x+d*.235,y,z,.292,.091,Y,16)
        hub(x+d*.302,y,z,.186,.095,M,14)
        hub(x+d*.362,y,z,.145,.05,Y,14)
        for k in range(8) if x*d>0 else ():
            q=k*pi/4
            hub(x+d*.287,y+.235*sin(q),z+.235*cos(q),.022,.037,F,6)
        for k in range(19):
            # Tread bars follow the rounded shoulder instead of squared blocks.
            phi=(k+(.5 if d<0 else 0))*2*pi/19
            vs=[]
            for u,r,lag,h in [(.018,.985,0,.059),(.322,.966,.147,.085),(.403,.83,.20,.062)]:
                for l,v in [(-h,0),(h,0),(h,-.061),(-h,-.061)]:
                    a=phi+lag+l
                    vs.append((x+d*u,-z+(r+v)*sin(a),y+(r+v)*cos(a)))
            fs=[(0,1,2,3),(8,9,10,11)]
            for m in range(2):
                for n in range(4):
                    a=m*4+n;b=m*4+(n+1)%4
                    fs.append((a,b,b+4,a+4))
            mesh('lug',vs,fs,'41403D')
    part('tyre'+str(j),(x,y,z if j<2 else z+.78))
# Asymmetric power unit. Central draw casting and sloped engine pack.
plate(0,[(2.13,1.60),(2.27,1.09),(2.85,.74),(4.83,.70),(5.97,.89),(6.13,1.24),(5.62,1.55),(3.07,1.88)],1.28,W,.035)
hub(0,.985,3.63,.345,2.03,F,16)
plate(-.29,[(4.15,1.98),(4.58,1.535),(4.713,1.08),(5.87,1.05),(6.08,1.43),(6.14,2.09),(5.94,2.27),(4.38,2.46),(4.15,2.39)],1.70,K,.037)
plate(-.29,[(4.15,2.38),(5.98,2.15),(6.15,2.09),(6.07,2.25),(5.91,2.31),(4.32,2.51),(4.15,2.48)],1.78,Y,.02)
plate(-.29,[(5.87,1.03),(6.08,1.03),(6.175,2.16),(6.06,2.20)],1.41,D)
for k in range(10):box(-.29,1.205+.092*k,6.106+.008*k,1.35,.021,.042,F)
label('P S',-.29,1.89,6.176,.37,.119,H,1)
for s in [-1,1]:
    x=-.29+s*.759
    plate(x,[(5.86,1.08),(6.12,1.10),(6.21,2.15),(6.05,2.24),(5.89,2.13)],.107,G)
# A high, flat push cushion carries the compressive load with the bail parked.
plate(0,[(4.69,.90),(5.74,.885),(6.22,.97),(6.21,1.19),(4.65,1.18)],3.24,Y,.024)
plate(0,[(5.97,.985),(6.41,1.044),(6.64,1.08),(6.64,1.34),(6.26,1.41),(6.11,1.38)],.88,M,.019)
box(0,1.215,6.618,.98,.39,.089,Y,.016)
box(0,1.215,6.665,.92,.35,.07,F,.012)
for s in [-1,1]:
    # Pin clevis, hoist cylinder base and short gusset, clear of the headlamps.
    plate(s*.54,[(6.0,1.00),(6.39,1.11),(6.36,1.335),(6.27,1.422),(6.05,1.36)],.118,Y,.014)
    hub(s*.55,1.30,6.25,.086,.224,W)
    plate(s*.755,[(6.08,.99),(6.455,.99),(6.479,1.078),(6.18,1.177)],.12,M,.014)
    hub(s*.785,1.045,6.42,.065,.21,Y)
    hub(s*.908,1.045,6.42,.033,.043,G,10)
    for h in (1.112,1.318):
        disk(s*.39,h,6.696,.021,.011,K,8)
    # shaped mudguards
    arch(s*1.2,.985,3.63,1.055,1.12,18,160,.929,K,9)
    arch(s*1.66,.985,3.63,1.035,1.125,25,160,.038,F,9)
    # steps ahead of the drive tyre
    for z in (4.815,5.18):post(s*1.677,z,.584,1.143,.024,K,7)
    for h in (.593,.815,1.07):box(s*1.673,h,4.998,.193,.045,.426,G)
    # applied light clusters
    x=1.135*s if s>0 else -1.396
    w=.94 if s>0 else .48
    plate(x,[(5.47,1.16),(6.039,1.16),(6.012,1.59),(5.91,1.74),(5.56,1.76)],w,Y,.045)
    box(x,1.5,6.037,w*.78,.153,.06,K,.013)
    for i in [-1,1]:box(x+i*w*.18,1.505,6.075,w*.26,.102,.019,T,.004)
    box(x+s*w*.397,1.5,6.048,.06,.115,.078,orange)
# Operator side. Cab overlaps the front of the wheel, raked windscreen and cut-back step.
cabx=1.005
cabout=[(3.23,2.19),(3.30,3.52),(3.47,3.72),(5.15,3.72),(5.30,3.60),(5.60,1.89),(5.47,1.55),(4.68,1.55),(4.33,1.95),(4.02,2.127)]
plate(cabx,[(3.24,2.117),(3.24,2.26),(4.44,2.26),(4.72,1.865),(5.58,1.85),(5.54,1.133),(4.79,1.133),(4.67,1.54),(4.31,2.014),(3.96,2.097)],1.257,M)
plate(cabx,cabout,1.248,glass)
# Open interior. Thin glazed surfaces stay see-through in the cab.
plate(cabx,[(3.12,3.54),(3.35,3.762),(3.66,3.82),(5.27,3.804),(5.48,3.736),(5.38,3.62),(3.46,3.625)],1.428,K,.028)
plate(cabx,[(3.39,3.747),(5.35,3.748),(5.25,3.824),(3.55,3.845)],1.335,F,.015)
for s in [-1,1]:
    x=cabx+s*.638
    for seg in zip(cabout,cabout[1:]+cabout[:1]):strap(x,seg,.071,.092,K)
    plate(x,[(3.23,2.12),(3.25,3.58),(3.44,3.74),(3.60,3.7),(3.50,2.11)],.11,K)
    plate(x,[(3.34,2.134),(4.08,2.096),(4.31,1.926),(4.60,1.707),(4.82,1.625),(4.79,2.35),(3.34,2.42)],.079,K)
    plate(x+s*.047,[(3.66,2.2),(4.012,2.17),(4.41,1.915),(4.624,1.849),(4.61,2.273),(3.66,2.303)],.023,F)
    strap(x,[(3.633,2.20),(3.68,3.683)],.109,.121,K)
    strap(x,[(4.81,1.623),(4.688,3.667)],.09,.116,K)
    strap(x,[(3.61,2.945),(4.74,2.945)],.08,.048,K)
    strap(x,[(4.74,2.01),(5.602,2.091)],.079,.068,K)
    strap(x,[(3.26,3.555),(5.285,3.54)],.094,.102,K)
    box(x+s*.063,2.49,4.56,.039,.196,.041,G)
    tube([(x,3.42,5.11),(x+s*.06,3.43,5.20),(x+s*.075,3.27,5.28)],.023,K)
    box(x+s*.067,3.14,5.28,.156,.396,.095,K,.026)
    box(x+s*.067,3.14,5.224,.126,.337,.014,A)
    box(x,3.675,5.416,.175,.099,.086,K)
    box(x,3.68,5.467,.138,.073,.014,T)
side(1.706,2.276,3.45,.29,.138,'PS',ivory)
box(cabx,2.285,3.99,.63,.207,.72,F,.055)
plate(cabx,[(3.554,2.335),(3.496,3.013),(3.678,3.028),(3.762,2.336)],.592,K,.042)
box(cabx,2.985,3.592,.329,.347,.155,K,.045)
plate(cabx,[(5.045,1.81),(5.45,1.90),(5.448,2.41),(5.102,2.578),(4.98,2.561)],1.18,K)
rod((1.003,2.36,5.17),(1.003,2.61,4.89),.051,F)
for a in range(12):
    ring=lambda i:(1.003+.202*sin(i*pi/6),2.61+.13*cos(i*pi/6),4.89+.11*cos(i*pi/6))
    rod(ring(a),ring(a+1),.019,K,6)
post(.73,4.188,3.824,3.913,.095,K)
post(.73,4.188,3.913,4.032,.071,orange)
# Right hand sloping tank and air cleaner
plate(-.775,[(2.91,2.04),(3.13,2.62),(3.34,2.746),(4.46,2.704),(4.689,2.47),(4.685,1.77),(4.199,2.044)],1.507,Y,.036)
plate(-1.549,[(3.268,2.192),(3.369,2.62),(4.403,2.62),(4.491,2.192)],.022,K)
for i in range(8):strap(-1.568,[(3.345+i*.137,2.222),(3.43+i*.137,2.59)],.022,.041,G)
post(-1.02,4.96,2.15,2.97,.122,K,12)
post(-1.02,4.96,2.97,3.433,.072,F)
rod((-1.02,3.407,4.96),(-1.02,3.57,4.837),.074,F)
post(-.477,4.54,2.44,2.976,.17,D)
post(-.477,4.54,2.955,3.075,.205,K)
tube([(-1.613,1.158,5.414),(-1.613,2.543,5.414),(-1.613,2.929,5.02),(-1.613,2.929,3.75),(-1.613,2.67,3.75)],.029,K)
# Articulation castings, flanges and top plate
plate(0,[(2.024,1.16),(2.083,1.64),(2.548,2.003),(3.033,2.1),(3.206,1.136)],.875,M,.045)
post(0,2.3,1.02,2.17,.253,W)
for h in [1.239,1.77,2.015]: post(0,2.30,h,h+.099,.341,K)
for s in [-1,1]:
    box(s*.42,1.828,2.293,.462,.162,.278,M,.023)
    post(s*.575,2.307,1.715,1.94,.089,W)
part('tractor',(0,0,0))
# The goose neck wraps above the king pin and fans into an axle-like draft tube.
neck=[(2.526,1.617),(2.494,2.202),(2.395,2.502),(2.18,2.758),(1.87,2.90),(1.496,2.895),(1.232,2.808),(.973,2.60),(.795,2.27),(.744,1.874),(1.222,1.774),(1.316,2.047),(1.509,2.198),(1.754,2.242),(1.949,2.158),(2.053,1.94),(2.062,1.582)]
plate(0,neck,.649,M,.022)
for s in [-1,1]:
    plate(s*.355,neck,.095,Y,.012)
    hub(s*.372,2.621,1.707,.130,.139,M)
    hub(s*.477,2.621,1.707,.079,.08,G)
    for j in range(3):
        x=s*(.445+.066*j)
        tube([(x,2.258,2.12),(x+.04*s,2.346,2.285),(x+.055*s,2.473+j*.063,2.254),(x+.035*s,2.547+j*.061,2.097),(x,2.615+j*.052,1.788),(x,2.573+j*.051,1.439),(x,2.39+j*.063,1.225),(x,2.055,1.128)],.026,D)
    # twin sloping draft arms, outside the apron pivots
    arm=[(1.25,2.04),(1.187,2.206),(.987,2.313),(.771,2.31),(-1.884,1.423),(-2.18,1.32),(-2.292,1.132),(-2.24,.93),(-2.075,.818),(-1.887,.809),(.937,1.703),(1.16,1.814)]
    plate(s*1.789,arm,.25,Y,.029)
    plate(s*1.92,[(.636,2.18),(-1.90,1.338),(-1.878,.899),(.628,1.714)],.016,M)
    strap(s*1.937,[(.508,1.925),(-.786,1.509)],.025,.351,K)
    strap(s*1.954,[(-.709,1.53),(-.794,1.504)],.014,.351,R)
    # short fleet number on the slope, text faces outward
    before=set(scene.objects)
    side(s*1.961,1.756,.035,.612,.198,'PS14',ivory)
    ob=next(iter(set(scene.objects)-before))
    ob.matrix_world=Matrix.Translation((s*1.961,-.035,1.756)) @ Matrix.Rotation(-.311,4,'X') @ Matrix.Translation((-s*1.961,.035,-1.756)) @ ob.matrix_world
    hub(s*1.786,2.011,.939,.328,.314,Y,16)
    flange(s*1.965,2.011,.939,.25,M)
    hub(s*1.78,1.125,-1.996,.305,.332,M,16)
    flange(s*1.968,1.125,-1.996,.207,Y)
    for n in range(6):
        a=n*pi/3
        hub(s*2.002,2.011+.194*sin(a),.939+.194*cos(a),.026,.029,W,6)
    # hard lines and flexible hoses at the draft tube
    tube([(s*.55,2.345,1.044),(s*1.42,2.345,1.044),(s*1.63,2.315,.928),(s*1.725,2.294,.707),(s*1.765,2.037,-.108),(s*1.759,1.631,-1.539),(s*1.756,1.401,-1.81)],.029,K)
    hub(s*1.14,1.92,1.005,.123,.228,Y)
    hub(s*1.452,1.867,1.211,.122,.233,M)
    plate(s*1.452,[(1.219,1.787),(1.254,1.913),(1.019,2.114),(.868,1.809)],.19,M)
hub(0,2.011,.939,.276,3.588,Y,16)
for x in [-1.474,-.48,.48,1.474]:hub(x,2.011,.939,.303,.114,M)
part('bridge',(0,1.63,2.30))
# Low rolled pan, replaceable steel edge and tapered side cheeks
plate(0,[(0,.48),(-.64,.478),(-2.876,.519),(-3.355,.548),(-3.745,.681),(-3.745,.742),(-3.556,.648),(-.383,.648),(0,.572)],2.994,W)
plate(0,[(.035,.477),(-.065,.46),(-.416,.601),(-.506,.65),(-.313,.651),(.035,.509)],3.03,G)
plate(0,[(.038,.479),(-.012,.458),(-.066,.482),(.037,.509)],3.04,A)
box(0,.643,-2.011,2.897,.019,3.122,'95744B')
for s in [-1,1]:
    cheek=[(.043,.482),(.041,.789),(-.072,1.21),(-.029,1.94),(-.253,2.283),(-.57,2.361),(-2.943,2.378),(-3.427,2.481),(-3.676,2.459),(-3.781,2.32),(-3.766,.711),(-3.416,.531),(-1.84,.469)]
    plate(s*1.498,cheek,.119,Y,.014)
    plate(s*1.432,[(-.115,.655),(-.174,1.974),(-.51,2.265),(-3.607,2.289),(-3.679,.657)],.016,'AD7D34')
    strap(s*1.496,[(-.506,2.36),(-2.993,2.381)],.159,.061,H)
    for j in range(5):
        hub(1.563*s,.864,-(.702,1.14,1.578,2.016,2.788)[j],.027,.014,W,6)
    plate(s*1.564,[(-.174,.603),(-.278,.744),(-3.655,.868),(-3.653,.668)],.046,M)
    strap(s*1.565,[(-.63,1.282),(-3.709,1.459)],.043,.072,H)
    plate(s*1.553,[(.061,.475),(.023,.888),(-.278,.984),(-.55,.605),(-.334,.482)],.095,M)
    for k in range(4):bolt(s*1.608,.616+.079*k,-.18-.028*k)
    plate(s*1.572,[(-3.04,1.362),(-3.614,2.4),(-3.759,2.356),(-3.699,1.071)],.042,M)
    # Pan-side trunnion boss, casting and rear rails
    plate(s*1.612,[(-1.903,1.245),(-3.861,1.555),(-4.013,1.14),(-2.022,.917)],.116,M,.017)
    plate(s*1.605,[(-3.267,1.373),(-3.497,2.204),(-3.951,1.684),(-4.132,1.275)],.122,Y)
    hub(s*1.605,1.125,-1.996,.231,.155,W)
    strap(s*1.675,[(-2.99,1.27),(-3.53,1.34)],.016,.072,T)
    strap(s*1.685,[(-3.173,1.294),(-3.345,1.316)],.016,.075,R)
    # Lift lugs and apron cylinder heel
    plate(s*1.484,[(-.325,.501),(.939,.636),(1.043,.71),(1.023,.824),(.933,.865),(-.175,.792)],.108,Y,.014)
    hub(s*1.452,.742,.948,.092,.209,W)
    hub(s*1.634,2.316,-3.38,.115,.178,M)
    # Ejector wear rails against both sides of the pan
    box(s*1.407,.663,-2.02,.03,.024,3.28,G)
    hub(1.557*s,1.75,-1.62,.172,.042,W)
    # Pan lugs behind the ejector. part() corrects the pin to Z = -3.16.
    box(s*1.326,2.36,-3.94,.466,.145,.168,Y,.015)
    disk(s*1.14,2.36,-3.94,.089,.208,W,16)
    disk(s*1.14,2.36,-3.94,.044,.223,A,12)
    strap(s*1.51,[(-3.50,1.79),(-3.94,2.36)],.114,.134,M)
    # Slide guides flush with the cheeks outside the ejector sweep.
    for dy,c,w in ((0,F,.080),(.017,A,.024)):
        strap(s*1.458,[(-.064,2.011+dy),(-1.36,2.141+dy)],.032,w,c)
part('bowl',(0,.48,0))
# The cutting side of the curved apron is tangent to the wear strip.
arc=[(-.087,.622),(.072,.775),(.235,1.019),(.33,1.269),(.371,1.542),(.335,1.807),(.216,2.081),(.087,2.224)]
plate(0,arc+[(z-.087,y+.015) for z,y in arc[::-1]],2.822,M)
plate(0,[(-.119,.62),(.064,.718),(.105,.817),(.027,.852),(-.155,.667)],2.842,G)
hub(0,2.206,.047,.102,2.889,H,12)
for x in [-1.342,-.705,0,.705,1.342]:
    plate(x,arc+[(z+.054,y-.012) for z,y in arc[::-1]],.054,Y)
for s in [-1,1]:
    # Segmented cheek end caps seal the gap where the curved apron passes the pan.
    plate(s*1.392,[(-.12,.649),(.057,.771),(.228,1.01),(.323,1.263),(.36,1.537),(.325,1.80),(.204,2.076),(.077,2.199),(-.1,2.162),(-.135,1.81),(-.12,1.17)],.032,Y)
    # Saddle arm joins the apron over the cheek, on the outside of the pan.
    plate(s*1.595,[(.037,1.746),(.347,1.573),(.372,1.273),(.167,1.121),(-1.751,1.596),(-1.808,1.75),(-1.686,1.91),(-1.374,1.91)],.056,M)
    hub(s*1.611,1.75,-1.62,.154,.076,Y,14)
    hub(s*1.644,1.75,-1.62,.077,.018,K,10)
    hub(s*1.503,1.516,.321,.136,.252,Y,12)
    hub(s*1.618,1.816,-.82,.079,.069,Y)
    plate(s*1.605,[(-.96,1.458),(-.912,1.775),(-.83,1.854),(-.73,1.79),(-.627,1.411)],.054,M)
part('apron',(0,1.75,-1.62))
# Rolled ejector and perforated spill guard
plate(0,[(-3.519,.682),(-3.499,.777),(-3.554,1.083),(-3.592,1.558),(-3.613,2.183),(-3.714,2.24),(-3.713,1.341),(-3.674,.736)],2.742,W)
for x in [-1.321,-.65,0,.65,1.321]:
    plate(x,[(-3.627,.735),(-3.723,.863),(-3.742,2.247),(-3.655,2.238)],.071,M)
box(0,2.211,-3.647,2.806,.105,.18,Y)
for k in range(-9,10):
    rod((k*.146,2.228,-3.658),(k*.146,2.686,-3.743),.014 if k%3 else .028,M,6)
box(0,2.693,-3.743,2.747,.069,.082,H)
for s in [-1,1]:
    box(s*1.393,.726,-3.548,.047,.056,.153,K,.012)
part('ejector',(0,.66,-2.83))
for j in range(4):wheel(j)
# Each cylinder half has its own local +Z along its bore, and a parent pin.
from mathutils import Quaternion
origins=[Vector(struct.unpack_from('<3f',b,36)) for b in parts]
def pinpart(name,parent,pin,dirn,up):
    n=len(verts)
    part(name,pin)
    # Basis with local +Y on the selected up axis, +Z along the bore.
    z=dirn.normalized();x=up.cross(z).normalized();y=z.cross(x)
    rot=Matrix([x,y,z]).transposed()
    q=rot.to_quaternion()
    parts[-1]=struct.pack('<32si7f',name.encode(),parent,*(pin-origins[parent]),q.x,q.y,q.z,q.w)
    for i in range(n,len(verts)):
        v=struct.unpack('<6f4B',verts[i])
        verts[i]=struct.pack('<6f4B',*(rot.transposed()@Vector(v[:3])),*(rot.transposed()@Vector(v[3:6])),*v[6:])
def ram(name,ba,bb,u,v,L,R,r,steer=False):
    a,b=Vector(u),Vector(v)
    axis=(b-a).normalized()
    up=Vector((0,1,0) if steer else (1,0,0))
    def section(pin,d,l0,l1,radius,paint):
        rod(pin+d*l0,pin+d*l1,radius,paint,12)
    section(a,axis,.015,L,r,Y)
    section(a,axis,.088,.136,r*1.13,W)
    section(a,axis,L-.116,L-.042,r*1.08,M)
    section(a,axis,L-.035,L,r*1.07,K)
    pinpart(name+'_barrel',ba,a,axis,up)
    section(b,-axis,.006,R,r*.571,chrome)
    section(b,-axis,0,.111,r*.819,W)
    pinpart(name+'_rod',bb,b,-axis,up)
for s,tag in [(1,'l'),(-1,'r')]:
    ram('lift_'+tag,1,2,(s*1.4472,1.867,1.211),(s*1.4472,.742,.948),.941,.963,.072)
for s,tag in [(1,'l'),(-1,'r')]:
    ram('gate_'+tag,2,3,(s*1.5564,2.316,-2.60),(s*1.5468,1.816,-.82),1.095,1.035,.030)
for s,tag in [(1,'l'),(-1,'r')]:
    ram('steer_'+tag,1,0,(s*1.14,1.92,1.005),(s*.575,1.828,2.307),.924,1.048,.064,True)

# Rear power pack, fuel tank, rear radiator, fender and push pad
box(0,1.354,-3.92,3.585,.439,.236,Y,.029)
# Centre journal and opposed lower clevises on the rocking rear carrier.
disk(0,.985,-3.96,.183,.32,W,18)
disk(0,.985,-3.96,.105,.35,G,16)
box(0,1.154,-3.94,.31,.345,.206,M,.02)
for s in (-1,1):
    disk(s*1.14,1.35,-3.94,.088,.244,W,16)
    disk(s*1.14,1.35,-3.94,.044,.262,A,12)
plate(0,[(-3.824,1.183),(-4.174,.824),(-4.852,.744),(-5.57,.776),(-6.495,.87),(-6.393,1.79),(-5.979,2.031),(-4.064,1.901)],1.451,W)
hub(0,.985,-5.15,.32,1.945,F,12)
plate(0,[(-3.857,1.728),(-3.92,2.334),(-4.144,2.541),(-5.676,2.464),(-6.23,2.208),(-6.39,1.159),(-6.308,1.134),(-6.01,1.991)],1.434,K)
plate(0,[(-3.921,2.282),(-4.048,2.562),(-4.211,2.61),(-5.775,2.51),(-6.28,2.241),(-6.194,2.164),(-5.644,2.345),(-4.123,2.413)],1.593,Y,.024)
for s in [-1,1]:
    arch(s*1.2,.985,-5.15,1.064,1.131,40,145,.903,Y,7)
    plate(s*1.176,[(-4.241,2.218),(-5.855,2.158),(-6.18,1.531),(-6.08,1.502),(-5.726,2.012),(-4.341,2.086)],.894,M)
    plate(s*.743,[(-4.026,2.412),(-4.127,2.045),(-5.038,2.104),(-5.19,2.417)],.042,Y)
    for n in range(5):
        strap(s*.775,[(-4.695-.077*n,2.15),(-4.634-.077*n,2.356)],.023,.036,F)
    plate(s*.751,[(-5.222,2.38),(-5.236,2.145),(-6.283,1.437),(-6.235,2.16),(-5.882,2.392)],.055,F)
    tube([(s*.763,2.481,-4.374),(s*.763,2.759,-4.442),(s*.76,2.871,-4.568),(s*.76,2.821,-5.367),(s*.76,2.43,-5.427)],.024,K)
    box(s*1.211,1.762,-6.08,.57,.176,.131,K,.024)
    for xi in [-.119,.119]:disk(s*1.211+xi,1.77,-6.156,.064,.044,R,10)
    box(s*1.219,1.588,-6.061,.604,.077,.073,Y)
    # Rear-frame vertices receive the legacy +0.78 m axle correction in part().
    plate(s*.332,[(-6.028,.98),(-6.30,.825),(-7.31,1.025),(-7.31,1.365),(-6.219,1.379)],.128,Y,.014)
post(-.547,-4.768,2.48,2.86,.108,K)
post(-.547,-4.768,2.86,3.131,.062,F)
rod((-.547,3.114,-4.768),(-.547,3.246,-4.855),.062,K)
for j in range(11):box(0,1.291+j*.078,-6.4+.012*j,1.303,.022,.074,G)
# Rear thrust face at z=-6.59. The short upright tooth opens toward the sky.
box(0,1.19,-7.263,1.02,.39,.104,Y,.014)
box(0,1.19,-7.334,.96,.36,.072,F,.012)
box(0,1.302,-6.829,.47,.126,.826,W,.014)
plate(0,[(-7.26,1.34),(-7.222,1.85),(-7.17,1.91),(-7.070,1.91),
         (-7.070,1.407),(-6.765,1.35),(-6.666,1.236),(-7.243,1.212)],.258,Y,.013)
for s in (-1,1):
    plate(s*.152,[(-7.23,1.29),(-7.205,1.70),(-7.12,1.40),(-6.90,1.29)],.05,M,.008)
    hub(s*.196,1.324,-7.137,.048,.076,F,10)
part('rear_frame',(0,.985,-4.37))

# Native +X hinge. The mesh and zero joint pose are both fully stowed.
# Both cylinder caps stay on the tractor. The rod eyes rotate with the U.
pivot=(0,1.30,6.25)
def along_bail(radius):
    return pivot[1]+radius*sin(rad(72)),pivot[2]+radius*cos(rad(72))
end_y,end_z=along_bail(1.13)
eye_y,eye_z=along_bail(.48)
for s in (-1,1):
    x=s*.67
    hub(x,1.30,6.25,.107,.122,F,14)
    hub(s*.749,1.30,6.25,.064,.052,A,10)
    rod((x,1.30,6.25),(x,end_y,end_z),.068,F,10)
    rod((x,*along_bail(.12)),(x,*along_bail(.41)),.077,M,10)
    hub(s*.742,eye_y,eye_z,.072,.254,Y,12)
    hub(s*.88,eye_y,eye_z,.032,.042,G,10)
    hub(x,end_y,end_z,.086,.126,F,12)
    hub(s*.599,end_y,end_z,.073,.096,M,12)
hub(0,end_y,end_z,.061,1.35,F,16)
hub(0,end_y,end_z,.065,.45,G,16)
part('bail',pivot)
origins=[Vector(struct.unpack_from('<3f',b,36)) for b in parts]
for s,tag in [(1,'l'),(-1,'r')]:
    ram('bail_'+tag,0,22,(s*.812,1.045,6.42),(s*.812,eye_y,eye_z),.399,.393,.047)
for s,tag in [(1,'l'),(-1,'r')]:
    ram('bank_'+tag,2,21,(s*1.14,2.36,-3.16),(s*1.14,1.35,-3.16),.688,.61,.068)
# A raked wear plate carried by opposed lift cylinders. Slider zero is
# high and forward, in the space between the apron and the ejector.
for s in (-1,1):
    box(s*1.305,2.136,-.186,.24,.32,.07,Y,.012)
    for dy in (0,.15):
        hub(s*1.403,2.02+dy,-.186,.043,.06,F,14)
        hub(s*1.369,2.02+dy,-.186,.025,.028,A,10)
    disk(s*1.235,2.25,-.186,.063,.076,W,12)
box(0,2.25,-.186,2.5,.088,.07,M,.008)
carrier_index=len(parts)
part('carriage',(0,2.25,-.186))
def flight_point(y,z):
    return (-.156+y*sin(rad(9))+z*cos(rad(9)),1.49+y*cos(rad(9))-z*sin(rad(9)))
def lip(lo,hi,depth,width,c):
    plate(0,[flight_point(y,z) for y,z in ((lo,-depth),(hi,-depth),(hi,depth),(lo,depth))],width,c)
lip(-.155,.155,.032,2.64,Y)
lip(-.157,-.095,.034,2.645,G)
for k in range(-6,7):
    z,y=flight_point(-.124,.036)
    disk(k*.195,y,z,.012,.012,A,6)
for s in (-1,1):
    disk(s*1.235,1.49,-.156,.063,.10,W,12)
flight_index=len(parts)
part('flight',(0,1.49,-.156))
origins=[Vector(struct.unpack_from('<3f',b,36)) for b in parts]
for s,tag in [(1,'l'),(-1,'r')]:
    ram('plunge_'+tag,carrier_index,flight_index,(s*1.235,2.25,-.186),
        (s*1.235,1.49,-.156),.731,.726,.041)
with (out/'prairie.mesh').open('wb') as f:
    f.write(struct.pack('<4s5I',b'DIGM',2,len(parts),len(ranges),len(verts),len(idx)))
    f.write(b''.join(parts+ranges+verts))
    f.write(struct.pack('<%dI'%len(idx),*idx))
print(len(parts),'parts',len(idx)//3,'triangles')
from pathlib import Path
from collections import Counter
import struct
dst=out
paint={
 (184,91,6):(210,169,3),
 (141,66,4):(171,133,3),
 (99,41,4):(121,90,3),
 (216,118,11):(239,200,9),
 (107,52,9):(130,102,6)
}
data=bytearray((dst/'prairie.mesh').read_bytes())
magic,version,n,r,v,ni=struct.unpack_from('<4s5I',data)
assert (magic,version,n)==(b'DIGM',2,37)
off=24+64*n+20*r
assert len(data)==off+v*28+ni*4
hits=Counter()
for i in range(off+24,off+28*v,28):
    col=tuple(data[i:i+3])
    if col in paint:
        hits[col]+=1
        data[i:i+3]=bytes(paint[col])
assert len(hits)==5
print(hits,sum(hits.values()))
(dst/'prairie.mesh').write_bytes(data)
