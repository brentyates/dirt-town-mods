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
def stripes(h):
    box(0,h,.453,2.34,.195,.13,ivory,.01)
    for j in range(-5,6):
        x=.205*j
        poly([(x-.096,h-.094),(x+.004,h-.094),(x+.096,h+.094),(x-.004,h+.094)],.52,.005,orange)
    for x in (-.78,.78):
        disk(x,h,.529,.018,.012,steel,6)
def panel(w,h,y,bg,border):
    box(0,h,.443,w,y,.11,alu,.013)
    box(0,h,.501,w-.02,y-.02,.014,border,.006)
    box(0,h,.512,w-.076,y-.076,.01,bg,.004)
    for x in (-w/2+.064,w/2-.064):
        for z in (-y/2+.069,y/2-.069):
            disk(x,h+z,.521,.012,.01,steel,6)
def road(i):
    hardware(1.48,orange)
    stripes(.49);stripes(1.43)
    panel(2.08,.967,.675,ivory if i=='closed' else orange,ink)
    if i=='closed':
        label('ROAD',0,1.107,.521,.88,.214,ink)
        label('CLOSED',0,.837,.521,1.35,.242,red)
    else:
        s=1 if i=='right' else -1
        label('DETOUR',-.26*s,.963,.521,1.2,.275,ink)
        poly([(s*x,.965+y) for x,y in [(.424,-.067),(.65,-.067),(.65,-.202),(.903,0),(.65,.202),(.65,.067),(.424,.067)]],.521,.008,ink)
    for x in (-.78,.78):
        box(x,1.562,.42,.134,.092,.097,ink,.007)
        disk(x,1.67,.42,.117,.108,black,24)
        disk(x,1.67,.48,.096,.023,orange,24)
        disk(x,1.67,.496,.074,.014,gold,24)
        disk(x,1.67,.507,.037,.012,'FFD568',20)
def yard():
    hardware(1.51,gold)
    panel(2.32,1.045,1.075,ink,gold)
    for j in range(3):
        x=-.978+j*.129
        poly([(x,1.05),(x+.103,1.05),(x+.234,1.392),(x+.131,1.392)],.521,.007,[orange,'FC8729',gold][j])
    label('REDBANK',.268,1.22,.521,1.36,.334,ivory,1)
    box(0,.968,.522,1.928,.013,.006,steel)
    label('EARTHWORKS',0,.814,.521,1.894,.15,gold,0,1.32)
    box(0,.383,.422,1.827,.184,.09,gold,.006)
    label('SITE   OFFICE',0,.383,.472,1.1,.111,ink,0,1.25)
def safety():
    hardware(1.576,green)
    panel(2.16,1.082,1.12,ivory,green)
    box(0,1.404,.521,1.94,.285,.007,green)
    box(-.804,1.404,.528,.064,.18,.006,ivory)
    box(-.804,1.404,.530,.18,.064,.006,ivory)
    label('SAFETY FIRST',.116,1.406,.528,1.465,.174,ivory)
    box(-.669,.925,.528,.485,.528,.026,ink,.012)
    label('0',-.669,.926,.544,.294,.398,ivory)
    label('DAYS SINCE',.293,1.063,.521,1.126,.164,ink)
    label('LAST ROLLOVER',.293,.805,.521,1.245,.184,red)
    box(-.669,.923,.549,.45,.007,.005,black)
def moto(i):
    a=teal if i=='start' else gold
    hardware(1.474,a)
    panel(2.3,1.06,1.014,ink,ivory)
    for s in (-1,1):
        for j in range(2):
            for k in range(8):
                if (j+k)%2: box(s*(.882+j*.106),.688+.106*k,.521,.106,.106,.006,ivory)
    label('QUARRY   MX',0,1.326,.521,1.045,.12,a,1,1.13)
    label(i.upper(),0,1.023,.522,1.498,.351,ivory,1)
    for j in range(-6,7):
        x=j*.115
        poly([(x-.069,.686),(x+.014,.686),(x+.069,.784),(x-.014,.784)],.522,.006,a)
    box(0,.356,.394,1.745,.085,.09,a,.006)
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
def spec(i,name):
    shapes=[]
    def collider(x,y,z,w,h,t):
        shapes.append('    { box = %s, at = %s },'%([round(n/2,5) for n in (w,h,t)],[x,y,z]))
    for x in [-.78,.78]:
        collider(x,.08,.36,.265,.16,1.01)
        collider(x,.54,.34,.095,.76,.09)
    for y in (.305,.76): collider(0,y,.262,1.7,.11,.103)
    if i in ('left','right','closed'):
        collider(0,.49,.453,2.34,.195,.13)
        collider(0,1.08,.453,2.12,.89,.13)
        for x in (-.78,.78): collider(x,1.664,.42,.2,.21,.13)
    else:
        collider(0,1.05,.453,2.16 if i=='safety' else 2.3,1.08,.13)
        if i!='safety': collider(0,.38,.42,1.8,.135,.09)
    return f'''name = "{name}"

[[body]]
name = "stand"
part = "stand"
mass = 185
center_of_mass = [0.0, 0.52, 0.335]
friction = 0.72
shape = [
{chr(10).join(shapes)}
]

[hooks]
offset = [0.0, -0.76, 0.0]
bar = [0.0, 0.0, 0.0]
ear_x = 0.5
seat_radius = 0.056

[model]
file = "sc_{i}.mesh"
'''
for pack,(title,items) in packs.items():
    if "single" in __import__("sys").argv and pack!="sc_redbank": continue
    folder=root/pack
    folder.mkdir(parents=True,exist_ok=True)
    man=f'format = 2\nid = "{pack}"\nname = "Shift Change - {title}"\nauthor = "Shift Change"\nversion = 1\n'
    for iid,name in items.items():
        man+=f'\n[[item]]\nid = "{iid}"\nfile = "{iid}.toml"\n'
        for ob in list(scene.objects): bpy.data.objects.remove(ob,do_unlink=True)
        i=iid[3:]
        if i=='yard': yard()
        elif i=='safety': safety()
        elif pack=='sc_roadworks': road(i)
        else: moto(i)
        export(folder/(iid+'.mesh'))
        (folder/(iid+'.toml')).write_text(spec(i,name))
    (folder/'mod.toml').write_text(man)
