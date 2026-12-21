"""Generate the vehicle mesh with Blender 4.3 in background mode. Units are metres."""
from pathlib import Path
import bpy, math, struct, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from separate import separate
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
        me.calc_loop_triangles()
        for tri in me.loop_triangles:
            if tri.area<1.e-8: continue
            nx,ny,nz=tri.normal
            for k in tri.vertices:
                x,y,z=me.vertices[k].co
                groups[col].append(struct.pack('<6f4B',x-px,z-py,-y-pz,nx,nz,-ny,*bytes.fromhex(col),255))
        ev.to_mesh_clear()
    for col,vs in groups.items():
        unique={}
        ranges.append(struct.pack('<5I',len(parts),5 if col==glass else 10,len(idx),len(vs),len(verts)))
        idx.extend(unique.setdefault(v,len(unique)) for v in vs)
        verts.extend(unique)
    parts.append(struct.pack('<32si7f',name.encode(),-1,*pivot,0,0,0,1))
    for obj in list(scene.objects): bpy.data.objects.remove(obj,do_unlink=True)
def rod(a,b,r,c,n=12):
    p,q=[Vector((x,-z,y)) for x,y,z in (a,b)]
    u=(q-p).normalized()
    v=u.orthogonal().normalized()
    w=u.cross(v)
    vs=[pt+r*(v*cos(j*2*pi/n)+w*sin(j*2*pi/n)) for pt in (p,q) for j in range(n)]
    fs=[list(reversed(range(n))),list(range(n,2*n))]+[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
    me=bpy.data.meshes.new('rod');me.from_pydata(vs,[],fs)
    ob=bpy.data.objects.new('rod',me);scene.collection.objects.link(ob);add(ob,c,0,0,0)
def post(x,z,y1,y2,r,c,n=12):rod((x,y1,z),(x,y2,z),r,c,n)
def hub(x,y,z,r,w,c,n=24):rod((x-w/2,y,z),(x+w/2,y,z),r,c,n)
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
Y='D4A305';H='F2C411';M='9F7003';W='583804';D='1D2226';K='303437'; F='414748';G='626B6E';A='B8C1BE';chrome='DCE3DE';R='C93724';glass='456775'; lamp='FFF3CE';amber='F88920'
def rail3(points,c=K,r=.022):
    tube(points,r,c,8)
def stud(x,y,z,r=.025):
    hub(x,y,z,r,.026,A,6)
def lamps(x,y,z):
    box(x,y,z,.215,.142,.143,D,.022)
    box(x,y,z+.073,.18,.10,.012,lamp,.008)
def pin(x,y,z,r=.086):
    hub(x,y,z,r,.10,W,12)
    hub(x,y,z,.72*r,.128,A,10)
def cross_section(y,z,w,d,clip):
    return [(x,y,p) for x,p in [(-w+clip,z+d),(w-clip,z+d),(w,z+d-clip),(w,z-d+clip),(w-clip,z-d),(-w+clip,z-d),(-w,z-d+clip),(-w,z+d-clip)]]
def panels(rings,c,cap=True):
    n=len(rings[0]); L=len(rings)
    v=[(x,-z,y) for ring in rings for x,y,z in ring]
    fs=[]
    for k in range(L-1):
        for j in range(n):
            i=k*n+j;b=k*n+(j+1)%n;fs.append((i,b,b+n,i+n))
    if cap:fs+=[list(range(n)),list(range(n*(L-1),L*n))]
    mesh('skin',v,fs,c)
def ring(y,z,r,w,h,c,n=32):
    pts=[[(q*cos(i*2*pi/n),dy,z+q*sin(i*2*pi/n)) for q,dy in [(r,y),(r+w,y),(r+w,y+h),(r,y+h)]] for i in range(n+1)]
    panels(pts,c,False)
def slab(c,pr,width,x=0,b=0):
    plate(x,pr,width,c,b)
# Raised, tapered continuous backbone. Drawbar hangs below the curved nose.
outline=[(-2.17,1.12),(-2.05,.79),(-1.09,.84),(-.74,1.40),(-.40,1.82),(.14,1.98),(1.50,1.98),(2.26,1.82),(2.90,1.45),(3.24,1.10),(4.10,1.10),(4.16,1.63),(3.38,1.65),(2.74,2.06),(1.64,2.43),(.07,2.48),(-.61,2.27),(-1.24,1.57),(-2.0,1.47)]
slab(Y,outline,.47,b=.046)
for s in [-1,1]:
    slab(M,[(.05,2.025),(1.48,2.035),(2.28,1.88),(2.91,1.53),(2.2,1.97),(1.53,2.17),(.05,2.15)],.014,s*.236)
    slab(K,[(.93,2.195),(1.48,2.174),(1.94,2.10),(1.68,2.33),(.93,2.367)],.014,s*.237)
    side(s*.249,2.266,1.292,.533,.074,'PRAIRIE',H)
    for j in range(3):
        rail3([(s*(.08+j*.05),2.49,.01),(s*(.08+j*.05),2.45,1.63),(s*(.08+j*.05),2.09,2.74),(s*(.08+j*.05),1.68,3.4)],D,.015)
    for z,h in [(.5,2.495),(1.58,2.467),(2.74,2.099)]:box(s*.13,h,z,.155,.032,.041,A)
# pivot, steer linkage, front weight pack, light stanchions
box(0,.70,3.65,1.72,.205,.23,K,.028)
hub(0,.73,3.65,.19,.58,M,14)
disk(0,.83,3.70,.18,.55,W)
box(0,.974,3.68,.40,.27,.50,Y,.023)
rod((-.84,.723,3.41),(.84,.723,3.41),.036,A)
box(0,1.24,4.12,1.13,.42,.48,Y,.052)
box(0,1.04,4.16,1.18,.15,.54,M,.032)
box(0,1.23,4.373,.74,.202,.016,K,.01)
label('G 14',0,1.23,4.388,.49,.123,H,1)
for s in [-1,1]:
    post(s*.81,3.65,.53,.93,.085,D)
    tube([(s*.81,.68,3.39),(s*.815,.74,3.65),(s*1.05,.70,3.65)],.055,K)
    slab(Y,[(3.42,1.45),(3.89,1.45),(3.85,1.66),(3.45,1.66)],.085,s*.35,.017)
    rail3([(s*.26,1.56,3.58),(s*.72,1.58,3.58),(s*.88,1.94,3.56)],K,.042)
    lamps(s*.88,1.99,3.56)
    box(s*.88,2.085,3.57,.14,.042,.09,amber)
    for z in [4.13,4.25]:stud(s*.566,1.25,z)
def moveAll(dz):
    for ob in scene.objects: ob.location.y-=dz
before=set(scene.objects)
# Standoff for the diagonal centershift ram
box(.497,2.29,.385,.609,.133,.149,W,.024)
pin(.78,2.29,.32)
for ob in set(scene.objects)-before:ob.location.y-=.52
# cab platform, surround glass, slanted panoramic windshield
box(0,1.35,-1.51,1.89,.30,1.57,Y,.054)
box(0,1.539,-1.51,1.93,.094,1.65,K,.018)
base=cross_section(1.60,-1.50,.825,.716,.18)
waist=cross_section(2.01,-1.48,.85,.752,.207)
top=cross_section(3.17,-1.37,.872,.871,.235)
panels([base,waist],K);panels([waist,top],glass,False)
for a,b,c in zip(base,waist,top):
    tube([a,b,c],.042,D)
for ringpts in (waist,top):rail3(ringpts+ringpts[:1],D,.036)
panels([cross_section(3.16,-1.37,.932,.924,.231),cross_section(3.237,-1.37,.942,.943,.24)],D)
panels([cross_section(3.237,-1.37,.944,.943,.24),cross_section(3.337,-1.37,.878,.875,.23)],Y)
box(0,3.355,-1.6,1.13,.079,.81,K,.035)
for s in [-1,1]:
    rail3([(s*.85,2,-1.82),(s*.88,3.17,-1.82)],K,.031)
    box(s*.84,1.82,-1.32,.03,.305,.86,Y,.01)
    side(s*.867,1.81,-1.32,.53,.13,'G14',K)
    rod((s*.872,2.08,-1.67),(s*.872,2.23,-1.67),.021,A)
    rail3([(s*.89,1.43,-1.94),(s*1.065,1.6,-1.94),(s*1.065,2.64,-1.94),(s*.86,2.69,-1.94)],Y,.027)
    rail3([(s*.885,1.43,-.97),(s*1.07,1.57,-.97),(s*1.07,2.46,-.97),(s*.86,2.51,-.97)],Y,.025)
    for z in [-1.76,-1.32]:
        rail3([(s*.86,1.3,z),(s*1.074,1.07,z),(s*1.074,.504,z)],K,.033)
    for y in [.50,.82,1.14,1.46]:
        box(s*1.059,y,-1.54,.325,.058,.52,K,.013)
        box(s*1.218,y,-1.54,.02,.05,.52,Y)
        for j in range(5):box(s*1.09,y+.032,-1.72+.092*j,.215,.013,.075,G)
    rail3([(s*.72,3.16,-.741),(s*1.176,3.13,-.602),(s*1.23,2.82,-.55)],D,.022)
    box(s*1.22,2.846,-.548,.155,.313,.075,K,.021)
    box(s*1.22,2.846,-.589,.127,.278,.012,A)
    lamps(s*.461,3.194,-.42)
    box(s*.679,3.216,-2.225,.22,.11,.123,lamp,.016)
    post(s*.771,-1.86,3.30,3.40,.089,K)
    post(s*.771,-1.86,3.40,3.523,.069,amber)
    post(s*.771,-1.86,3.523,3.536,.061,H)
    # cab interior, paired control pods
    box(s*.382,2.047,-1.52,.202,.19,.57,D,.043)
    box(s*.382,2.147,-1.52,.181,.033,.48,G)
    for j in range(3):
        rail3([(s*(.306+j*.067),2.159,-1.39),(s*(.306+j*.067),2.313,-1.323)],K,.017)
        post(s*(.306+j*.067),-1.323,2.309,2.37,.025,[amber,D,D][j])
    box(s*.56,2.325,-.70,.22,.238,.10,K,.02)
    box(s*.56,2.325,-.754,.19,.18,.009,'77A7AC')
box(0,1.79,-1.68,.407,.375,.437,D,.023)
box(0,2.018,-1.68,.61,.19,.53,G,.064)
box(0,2.314,-1.958,.576,.693,.138,F,.043)
box(0,2.72,-1.967,.346,.204,.14,D,.041)
rod((0,1.64,-.948),(0,2.24,-1.119),.072,K)
ring(2.24,-1.12,.204,.025,.026,D,18)
for s in [-1,1]:rod((0,2.24,-1.12),(s*.208,2.24,-1.12),.016,K)
rail3([(-.55,2.02,-.672),(.17,2.64,-.56)],D,.014)
rail3([(-.02,2.29,-.617),(.384,2.958,-.491)],D,.013)
post(0,-2.13,.82,1.42,.216,K)
for s in [-1,1]:
    pin(s*.61,1.17,-1.61)
    box(s*.53,1.15,-1.60,.31,.162,.33,W,.022)
part('spine',(0,0,0))
# Power pack on a separate frame. Radiator, stack, air intake, tandem chain cases.
slab(K,[(-2.035,1.29),(-2.21,.82),(-2.88,.49),(-4.89,.51),(-5.58,.86),(-5.48,1.41),(-3.09,1.47)],1.09,b=.054)
slab(Y,[(-2.49,1.28),(-2.45,1.88),(-2.74,2.287),(-3.55,2.251),(-4.28,2.11),(-5.40,2.092),(-5.51,1.85),(-5.48,1.09),(-5.07,.91),(-4.67,1.29)],1.47,b=.07)
slab(M,[(-2.62,1.45),(-2.62,1.72),(-5.41,1.70),(-5.41,1.43)],1.498,b=.015)
box(0,1.769,-5.504,1.277,.602,.074,K,.035)
for j in range(9):box(0,1.521+j*.061,-5.55,1.23,.026,.032,F)
box(0,1.02,-5.501,1.712,.262,.474,Y,.032)
box(0,.887,-5.635,.69,.173,.282,K,.025)
for s in [-1,1]:
    x=s*.753
    box(x,1.872,-4.902,.064,.393,.8,K,.021)
    for j in range(10):box(s*.79,1.869,-5.217+j*.071,.042,.337,.029,F,.006)
    for z in [-3.216,-4.023]:
        box(x,1.893,z,.023,.348,.748,K,.014)
        for j in range(5):box(s*.77,1.762+.063*j,z,.014,.027,.70,F)
        box(x,1.56,z,.022,.227,.735,Y,.009)
        box(s*.778,1.59,z+.21,.025,.046,.137,D)
    box(s*.771,2.12,-3.364,.05,.212,1.262,D,.008)
    side(s*.801,2.117,-3.344,.934,.141,'G14   -   6x4',H)
    box(s*.71,.715,-3.795,.268,.38,1.686,M,.057)
    hub(s*.736,.685,-3.795,.338,.26,K,16)
    hub(s*.849,.685,-3.795,.252,.086,Y,16)
    for k in range(8):stud(s*.901,.685+.17*sin(k*pi/4),-3.795+.17*cos(k*pi/4))
    for z in [-2.98,-4.61]:hub(s*.784,.685,z,.22,.45,F,14)
    box(s*.655,1.275,-5.49,.294,.158,.161,D,.028)
    box(s*.687,1.275,-5.574,.159,.091,.015,R)
    box(s*.55,1.275,-5.574,.094,.091,.015,lamp)
    rail3([(s*.491,2.23,-2.82),(s*.49,2.42,-2.82),(s*.49,2.42,-3.535),(s*.491,2.24,-3.535)],K,.021)
    box(s*.526,1.149,-2.83,.24,.18,.366,Y,.02)
post(.378,-2.858,2.16,2.44,.122,D)
post(.378,-2.858,2.378,2.895,.145,G)
for i in range(5):post(.378,-2.858,2.43+i*.092,2.47+i*.092,.15,K)
rail3([(.378,2.881,-2.858),(.378,3.113,-2.858),(.378,3.195,-2.98)],D,.081)
post(-.39,-3.007,2.19,2.73,.11,D)
post(-.39,-3.007,2.70,2.85,.159,K)
post(-.39,-3.007,2.85,2.9,.175,F)
part('power',(0,1.12,-2.13))
for s in [-1,1]:
    a=(s*.07,1.04,3.065);b=(s*.82,1.043,.126)
    tube([a,b,(s*.74,1.045,-.524),(s*.5,1.045,-.706),(0,1.045,-.74)],.115,Y,8)
    tube([(s*.036,1.01,2.38),(s*.038,1.0,.804),(s*.594,1.017,.418)],.074,M,8)
    pin(s*.837,1.108,.104,.101)
    box(s*.71,1.004,.13,.301,.15,.42,Y,.032)
box(0,1.034,.776,1.45,.18,.217,Y,.019)
box(0,1.05,.084,1.686,.164,.16,M,.023)
post(0,.08,.89,1.18,.166,D,16)
ring(.904,.08,.642,.227,.093,W)
post(-.584,.56,.90,1.288,.153,K)
post(-.584,.56,1.264,1.356,.162,Y)
for ob in scene.objects:
    # Translate the A frame, keeping front ball fixed and tapering its arms.
    ob.location.y-=.52
    for vertex in ob.data.vertices:
        z = -vertex.co.y-ob.location.y-.52
        if z>1.05:vertex.co.y+=.52*(z-1.05)/(3.08-1.05)
# Ball and cross pin share the drawbar's gimbal. Add them after tapering the arms.
post(0,3.08,.888,1.196,.147,K,16)
hub(0,1.04,3.08,.112,.414,M,14)
part('drawbar',(0,1.04,3.08))
# Roller circle with individually modelled gear teeth
ring(.80,.08,.634,.214,.111,K,40)
ring(.813,.08,.833,.046,.074,G,40)
ring(.736,.08,.62,.238,.068,Y,40)
for i in range(44):
    q=i*2*pi/44
    ob=box(0,0,0,.065,.055,.089,F)
    ob.location=(.64*sin(q),-.08-.64*cos(q),.85)
    ob.rotation_euler.z=q
for s in [-1,1]:
    slab(Y,[(.504,.798),(.382,.643),(-.282,.292),(-.492,.277),(-.589,.44),(-.509,.801)],.153,s*.585,.015)
    pin(s*.698,.348,-.438)
    box(s*.58,.60,-.219,.172,.095,.565,W)
box(0,.726,-.172,1.32,.141,.296,M,.016)
box(0,.735,.421,1.254,.153,.19,Y,.026)
moveAll(.52)
part('circle',(0,1.04,.60))
# Rails, slide shoes, backside tip yoke
for s in [-1,1]:
    slab(M,[(-.392,.227),(-.35,.233),(-.351,.553),(-.418,.624),(-.512,.551),(-.542,.353)],.133,s*.432,.018)
    for y in [.307,.576]:box(s*.437,y,-.354,.239,.117,.115,K,.016)
box(0,.421,-.437,.921,.107,.117,Y,.021)
post(0,-.525,.35,.621,.063,Y)
moveAll(.52)
part('yoke',(0,.348,.082))
# Rolled 14 ft moldboard, replaceable knife, end bits and twin slide rails
profile=[(-.115,.14),(-.199,.23),(-.251,.326),(-.278,.419),(-.28,.522),(-.263,.62),(-.222,.717),(-.155,.805)]
slab(Y,profile+[(z-.052,y) for z,y in reversed(profile)],4.27)
slab('A2A8A4',[(-.111,.14),(-.211,.253),(-.245,.253),(-.159,.14)],4.275)
slab(G,[(-.106,.135),(-.141,.176),(-.183,.176),(-.154,.135)],4.275)
box(0,.799,-.186,4.26,.048,.076,H,.008)
for i in range(27):disk(-2.06+i*4.12/26,.207,-.166,.018,.034,K,8)
for s in [-1,1]:
    slab(W,profile+[(z-.07,y) for z,y in reversed(profile)],.052,s*2.103)
    slab(G,[(-.117,.137),(-.251,.326),(-.296,.326),(-.19,.137)],.14,s*2.066)
    for y,z in [(.289,-.243),(.42,-.272),(.565,-.271),(.699,-.22)]:
        disk(s*2.064,y,z,.022,.029,W,8)
    box(s*1.796,.741,-.217,.434,.058,.016,'FFEB85')
for y in [.307,.576]:box(0,y,-.326,3.49,.059,.069,G,.006)
for x in [-1.79,-1.59,-.918,0,.918,1.59,1.79]:
    slab(M,[(-.24,.242),(-.316,.29),(-.342,.605),(-.186,.784),(-.267,.544),(-.275,.389)],.048,x)
# Slide actuator runs along the back of the moldboard.
rod((-1.786,.47,-.38),(.124,.47,-.38),.043,K)
rod((.124,.47,-.38),(1.63,.47,-.38),.029,A)
moveAll(.52)
part('board',(0,.14,.405))
# Revolving support around the spine, with indexed bores
for i in range(28):
    a=i*pi/14;b=(i+1)*pi/14
    poly([(r*cos(q),2.282+r*sin(q)) for r,q in [(.405,a),(.515,a),(.515,b),(.405,b)]],.15,.181,Y)
    if i%2==0:disk(.458*cos(a),2.282+.458*sin(a),.247,.031,.022,D,8)
for s in [-1,1]:
    rail3([(s*.47,2.283,.15),(s*.757,2.30,.15),(s*.95,2.5,.16)],M,.098)
    rail3([(s*.42,2.478,.15),(s*.73,2.472,.15),(s*.94,2.5,.16)],Y,.072)
    pin(s*.948,2.5,.16,.122)
    rail3([(s*.454,2.485,.193),(s*.616,2.598,.188),(s*.948,2.6,.211)],K,.02)
moveAll(.52)
part('saddle',(0,2.282,.67))
# 17.5 class grader wheels with dished centres and alternating traction bars
for j in range(6):
    s=1 if j%2==0 else -1
    x=s*1.06;y=.685;z=[3.65,-2.98,-4.61][j//2]
    lathe(x,y,z,[(-.153,.307),(-.198,.351),(-.218,.469),(-.216,.563),(-.173,.632),(-.12,.652),(.12,.652),(.173,.632),(.216,.563),(.218,.469),(.198,.351),(.153,.307)],'303134',24)
    hub(x,y,z,.324,.262,W,18)
    for d in [-1,1]:
        lathe(x,y,z,[(d*a,r) for a,r in [(.092,.24),(.123,.254),(.188,.286),(.217,.299),(.214,.335),(.174,.344),(.075,.305)]],Y,20)
        lathe(x,y,z,[(d*a,r) for a,r in [(.204,.389),(.219,.406),(.223,.422),(.206,.432)]],K,22)
        for k in range(18):
            q=(k+(.5 if d<0 else 0))*pi/9
            vs=[]
            for u,r,lag,h in [(.004,.685,0,.051),(.175,.668,.14,.072),(.218,.562,.199,.065)]:
                for l,v in [(-h,0),(h,0),(h,-.05),(-h,-.05)]:
                    a=q+lag+l
                    vs.append((x+d*u,-z+(r+v)*sin(a),y+(r+v)*cos(a)))
            faces=[(0,1,2,3),(8,9,10,11)]
            for i in range(8):
                b=i//4*4+(i+1)%4
                faces.append((i,b,b+4,i+4))
            mesh('cleat',vs,faces,'404043')
    hub(x+s*.134,y,z,.22,.094,Y,16);hub(x+s*.195,y,z,.144,.101,M,14)
    hub(x+s*.253,y,z,.114,.032,Y,12)
    for i in range(10):stud(x+s*.188,y+.186*sin(i*pi/5),z+.186*cos(i*pi/5),.018)
    part('tyre'+str(j),(x,y,z))
import json
params=json.loads(Path('models/rams.json').read_text())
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
for a in params:ram(*a)
with (out/'line.mesh').open('wb') as f:
    f.write(struct.pack('<4s5I',b'DIGM',2,len(parts),len(ranges),len(verts),len(idx)))
    f.write(b''.join(parts+ranges+verts))
    f.write(struct.pack('<%dI'%len(idx),*idx))
separate(out/'line.mesh')
print(len(parts),'parts',len(idx)//3,'triangles')
