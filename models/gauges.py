"""Generate the worksite set with Blender 4.3 in background mode. Units are metres."""
from pathlib import Path
import bpy, math, struct
from mathutils import Vector
from collections import defaultdict

root=Path('build/models/ShiftChange')
packs={
    'sc_roadworks':('Roadworks',{'sc_closed':'Road Closed','sc_left':'Detour Left','sc_right':'Detour Right'}),
    'sc_redbank':('Redbank Earthworks',{'sc_yard':'Redbank Yard Sign','sc_safety':'Days Since Last Rollover'}),
    'sc_motoclub':('Quarry Moto Club',{'sc_start':'Quarry MX Start','sc_finish':'Quarry MX Finish'})}
ink='162533'; ivory='FAF5E7'; steel='85949C'; black='222629'; alu='BBC5C6'; gold='FCAC24'
orange='FF601E'; red='D83627'; green='13665A'; teal='00C6BB'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
import os
fontdir = Path(os.environ.get('DEJAVU_DIR','/usr/share/fonts/truetype/dejavu'))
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
        mod.segments=2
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
def hardware(top,accent):
    for s in (-1,1):
        x=s*.78
        box(x,.035,.36,.28,.07,1.02,black,.014)
        box(x,.113,.36,.22,.096,.98,ink,.014)
        box(x,.127,.853,.17,.045,.007,accent)
        box(x,(top+.16)/2,.34,.085,top-.16,.09,steel,.005)
        box(x,top,.34,.105,.032,.105,ink,.005)
        box(x,.235,.34,.13,.18,.14,ink,.006)
        for z in (.03,.68):
            box(x,.17,z,.18,.02,.086,steel,.004)
        for h in (.24,.77):
            disk(x,h,.426,.021,.02,alu,6)
    for h in (.305,.76):
        box(0,h,.262,1.7,.11,.103,ink,.008)
    # Welded rear lugs, opening downwards around the loader shaft.
    for x in (-.5,.5):
        hook=poly([(-.214,.25),(-.1,.25),(-.1,.74),(-.075,.816),(.07,.816),(.07,.69),(.128,.69),(.128,.835),(.074,.89),(-.214,.89)],0,.048,steel,.004)
        hook.rotation_euler.z=math.pi/2
        hook.location.x=x
        box(x,.37,.108,.06,.19,.215,steel,.006)
        disk(x,.365,-.006,.036,.022,ink,8)
    box(0,.76,.199,.31,.078,.025,alu,.004)
def export(path):
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    groups=defaultdict(list)
    for obj in scene.objects:
        col=obj.data.materials[0].name
        ev=obj.evaluated_get(graph)
        me=ev.to_mesh()
        me.transform(obj.matrix_world)
        me.calc_loop_triangles()
        for tri in me.loop_triangles:
            if tri.area < 1e-10: continue
            nx,ny,nz=tri.normal
            for k in tri.vertices:
                x,y,z=me.vertices[k].co
                groups[col].append(struct.pack('<6f4B',x,z,-y,nx,nz,-ny,*linear(col),255))
        ev.to_mesh_clear()
    verts=[];idx=[];ranges=[]
    for col,points in groups.items():
        local={}
        ranges.append(struct.pack('<5I',0,10,len(idx),len(points),len(verts)))
        for v in points: idx.append(local.setdefault(v,len(local)))
        verts.extend(local)
    with path.open('wb') as f:
        f.write(struct.pack('<4s5I',b'DIGM',2,1,len(groups),len(verts),len(idx)))
        f.write(struct.pack('<32si7f',b'stand',-1,0,0,0,0,0,0,1))
        f.write(b''.join(ranges+verts))
        f.write(struct.pack('<%dI'%len(idx),*idx))
    print(path,len(idx)//3,'triangles',flush=True)
folder=Path('build/models/RoadKit/sc_road_gauges')
folder.mkdir(parents=True,exist_ok=True)
man='format = 2\nid = "sc_road_gauges"\nname = "Shift Change - Road Gauges"\nauthor = "Shift Change"\nversion = 1\n'
for crown,iid,title in [(False,'sc_straightedge','Straightedge - 4 m'),(True,'sc_crown','Crown template - 4 m at 2%')]:
    for ob in list(scene.objects): bpy.data.objects.remove(ob,do_unlink=True)
    accent=gold if not crown else teal
    rise=.04 if crown else 0.
    def y(x):return rise*(1-abs(x)/2)
    shapes=[]
    def shape(x,h,d,w,t,z):
        shapes.append('    { box = %s, at = %s },'%([round(a/2,6) for a in (w,t,z)],[round(a,6) for a in (x,h,d)]))
    # Two tapered faces share the crest. The contact blocks follow the underside.
    for s in (-1,1):
        poly([(0,rise),(s*2,0),(s*2,.177),(0,.177)],.475,.52,ink)
        poly([(0,rise+.008),(s*2,.008),(s*2,.036),(0,rise+.036)],.737,.006,ivory)
        poly([(0,rise+.008),(s*2,.008),(s*2,.036),(0,rise+.036)],.213,.006,ivory)
    n=32 if crown else 1
    for k in range(n):
        x=-2+(k+.5)*4/n
        shape(x,(.177+y(x))/2,.475,4/n,.177-y(x),.52)
    box(0,.18,.475,4,.028,.55,steel,.004)
    box(0,.205,.48,3.81,.046,.124,ink,.005)
    for j in range(-19,20):
        x=j/10
        l=.067 if j%5==0 else .036
        box(x,.168-l/2,.738,.014 if j%5 else .022,l,.008,accent)
        if j%5==0:
            label(str(abs(j)//10)+('.5' if j%10 else ''),x,.084,.744,.086 if j%10 else .042,.041,ivory)
    for s in (-1,1):
        x=s*.65
        box(x,.55,.39,.09,.73,.124,steel,.006)
        shape(x,.55,.39,.09,.73,.124)
        box(x,.91,.39,.115,.044,.14,ink,.006)
        box(x,.257,.433,.153,.125,.185,ink,.009)
        for h in (.314,.76):
            disk(x,h,.468,.036,.04,ink)
            disk(x,h,.491,.021,.016,alu,6)
        # Rear hook and lower stop
        x=s*.5
        hook=poly([(-.214,.25),(-.1,.25),(-.1,.74),(-.075,.816),(.07,.816),(.07,.69),(.128,.69),(.128,.835),(.074,.89),(-.214,.89)],0,.048,steel,.004)
        hook.rotation_euler.z=math.pi/2
        hook.location.x=x
        box(x,.37,.108,.06,.19,.215,steel,.006)
        disk(x,.365,-.006,.036,.022,ink,8)
        # Sight posts with striped tips show the 4 m width.
        x=s*1.96
        box(x,.438,.48,.052,.49,.055,orange,.005)
        for h in [.47,.598]: box(x,h,.48,.054,.064,.057,ivory)
        box(x,.695,.48,.058,.031,.06,ink,.003)
        shape(x,.45,.48,.052,.51,.055)
        box(s*1.96,.092,.743,.055,.14,.008,orange)
        for j in range(5):
            x=s*(.96+j*.18)
            poly([(x-.084,.2),(x-.001,.2),(x+.076,.317),(x-.007,.317)],.548,.008,accent)
    for h in (.305,.76):
        box(0,h,.262,1.55,.11,.103,ink,.008)
        shape(0,h,.262,1.55,.11,.103)
    box(0,.261,.475,3.8,.13,.14,ink,.006)
    shape(0,.261,.475,3.8,.13,.14)
    box(0,.616,.472,1.17,.327,.09,ink,.01)
    shape(0,.616,.472,1.17,.327,.09)
    box(0,.747,.52,1.125,.023,.01,accent)
    label('2%  CROWN' if crown else 'STRAIGHT',0,.636,.524,1.006,.124,ivory,1)
    label('4 M    /    40 MM RISE' if crown else '4 M    /    FLAT',0,.517,.524,.808,.056,accent,0,1.17)
    label('CENTRE',0,.269,.552,.612,.073,ivory,0,1.15)
    poly([(-.045,.226),(.045,.226),(0,.187)],.552,.01,accent)
    export(folder/(iid+'.mesh'))
    man+=f'\n[[item]]\nid = "{iid}"\nfile = "{iid}.toml"\n'
    (folder/(iid+'.toml')).write_text(f'''name = "{title}"

[[body]]
name = "stand"
part = "stand"
mass = 285
center_of_mass = [0.0, 0.23, 0.425]
friction = 0.7
shape = [
{chr(10).join(shapes)}
]

[hooks]
bar = [0.0, 0.0, 0.0]
offset = [0.0, -0.76, 0.0]
ear_x = 0.5
seat_radius = 0.056

[model]
file = "{iid}.mesh"
''')
(folder/'mod.toml').write_text(man)
