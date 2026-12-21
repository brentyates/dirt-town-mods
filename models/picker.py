import sys
import tomllib
from pathlib import Path
from math import sin, cos, pi, atan2, tau, dist
from mathutils import Matrix, Vector as V

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tracked import (X, bpy, scene, black, steel, steel2, rim, coal, cab, window, trim, red, darkred,
                     white, orange, part, box, plate, hub, tube, logo, rail, finish)

spec=tomllib.loads(Path('src/sc_r30/r30.toml').read_text())
frames={f['body']:tuple(f['at']) for f in spec['model']['frames']}
crawler=spec['track_pair'][0]
arm_x=next(b for b in spec['body'] if b['name']=='arm')['shape'][0]['at'][0]
chrome='D9DFDC'

def beam(a,b,x,w,h,c):
    (z,y),(t,u)=a,b
    n=V((0,z-t,u-y)).normalized()*(h/2)
    plate(x,w,[(z+n.z,y+n.y),(t+n.z,u+n.y),(t-n.z,u-n.y),(z-n.z,y-n.y)],c)

box(0,.90,-.36,1.36,.66,3.28,coal)
plate(0,1.62,[(-2.22,1.16),(-2.22,1.98),(-1.98,2.17),(-.50,2.20),(-.42,1.16)],red)
plate(0,1.50,[(-2.10,2.00),(-1.94,2.24),(-.62,2.26),(-.54,2.00)],steel2)
# Fixed rear ballast. Cast shoulders flank the recessed draw pin. The
# bevel starts above the track return and clears the radiator grille.
box(0,1.14,-2.235,1.62,.48,.35,steel2)
for s in (-1,1):
    plate(s*.64,.92,[(-2.20,.78),(-2.46,.78),(-2.60,.92),(-2.60,1.39),
                     (-2.53,1.46),(-2.20,1.46)],darkred)
    plate(s*.64,.926,[(-2.195,.965),(-2.608,.965),(-2.608,1.385),
                       (-2.535,1.464),(-2.195,1.464)],red)
    box(s*.64,.928,-2.603,.90,.042,.016,steel2)
    for x in (.258,.485,1.018):
        for y in (1.045,1.316):
            tube((s*x,y,-2.606),(s*x,y,-2.632),.026,steel2,6)
    box(s*.37,1.17,-2.611,.188,.067,.012,white)
box(0,1.112,-2.42,.36,.468,.05,coal)
for y in (.939,1.256):
    box(0,y,-2.503,.35,.068,.166,steel2)
tube((0,.884,-2.514),(0,1.306,-2.514),.047,trim,12)
tube((0,1.299,-2.514),(0,1.333,-2.514),.068,steel,12)
box(0,1.72,-2.235,1.34,.50,.04,black)
for i in range(9):
    box(0,1.52+i*.05,-2.262,1.30,.02,.03,steel2)
# Open cab cavity with separate panes and posts. Keep the eye at
# (0,2.62,.62) clear instead of embedding it in the cab and glass solids.
box(0,1.43,.48,1.46,.42,1.64,cab)
box(0,1.77,1.218,1.45,.30,.18,steel2)
box(0,1.92,-.28,1.45,.63,.11,cab)
box(0,2.51,-.268,1.35,.63,.026,window)
box(0,2.38,1.206,1.33,1.005,.03,window,-.158)
box(0,2.90,.45,1.48,.17,1.39,cab)
box(0,3.01,.44,1.60,.09,1.42,black)
box(0,3.07,.40,1.42,.05,1.14,steel2)
box(0,1.765,.30,.46,.26,.47,steel2)
box(0,1.945,.32,.56,.14,.55,black)
box(0,2.19,.065,.54,.54,.14,black,.12)
box(0,2.52,.02,.34,.16,.14,coal)
box(0,1.92,1.085,1.28,.14,.23,coal)
box(0,2.04,1.036,.40,.15,.085,black)
box(0,2.04,.984,.35,.105,.025,window)
for x in (-.115,0,.115):
    box(x,2.04,.967,.072,.018,.016,orange)
# Lower sill, screen guard and wiper sit outside the inclined glass.
box(0,1.91,1.312,1.47,.074,.07,black)
box(0,2.846,1.15,1.45,.07,.08,black)
tube((.39,1.91,1.355),(.02,2.42,1.276),.013,black,8)
tube((-.32,2.34,1.285),(.36,2.50,1.26),.016,black,8)
# Engine deck hatch, top cooling louvers and service cap.
box(0,2.237,-1.32,1.16,.046,.94,coal)
for i in range(10):
    box(0,2.266,-1.72+i*.087,1.08,.023,.041,steel)
tube((-.56,2.22,-1.89),(-.56,2.31,-1.89),.094,coal,12)
for s in (-1,1):
    box(s*.39,2.015,.41,.145,.14,.56,cab)
    tube((s*.39,2.08,.58),(s*.39,2.235,.64),.025,steel2,8)
    tube((s*.39,2.21,.63),(s*.39,2.295,.66),.044,black,10)
    plate(s*.72,.03,[(-.237,1.65),(-.237,2.825),(1.083,2.825),(1.24,1.90),(1.24,1.65)],window)
    box(s*.72,1.64,.48,.08,.08,1.58,black)
    box(s*.72,1.86,.50,.08,.05,1.55,black)
    box(s*.747,2.20,.22,.054,.06,.218,black)
    box(s*.782,2.20,.22,.03,.036,.165,trim)
    for y in (1.99,2.66):
        tube((s*.768,y,-.235),(s*.768,y+.115,-.235),.029,steel,8)
    # Folded-in mirrors stay inboard of the lifting arms.
    tube((s*.708,2.77,1.14),(s*.898,2.77,1.23),.021,black,8)
    box(s*.899,2.661,1.23,.166,.273,.084,coal)
    box(s*.899,2.661,1.18,.135,.235,.023,rim)
    # Hoist foot and pivot shaft connect the two detachable rams to the chassis.
    hub(s*.795,1.22,-.55,.080,.250,steel2)
    hub(s*.977,2.05,-1.35,.094,.2,steel)
    # Step and side deck over the track, below the boom at full drop.
    box(s*.865,1.051,.399,.45,.065,1.14,steel2)
    for k in range(7):
        box(s*.932,1.096,.05+.135*k,.307,.03,.072,steel)
    rail(s*.745,[(-.30,1.30),(-.24,2.90),(1.06,2.92),(1.28,1.92),(1.28,1.30)],.045,black)
    tube((s*.755,1.62,.10),(s*.755,2.86,.10),.032,black)
    plate(s*.815,.03,[(-2.10,1.26),(-2.10,1.90),(-1.90,2.06),(-1.72,2.06),(-1.72,1.26)],black)
    for i in range(9):
        box(s*.838,1.38+i*.065,-1.90,.02,.022,.28,steel2)
    plate(s*.89,.17,[(-1.62,1.05),(-1.56,2.16),(-1.40,2.26),(-1.24,2.20),(-.92,1.05)],steel2)
    hub(s*1.00,2.05,-1.35,.085,.09,trim)
    plate(s*.795,.055,[(-.82,.98),(-.66,1.34),(-.44,1.34),(-.28,.98)],steel2)
    box(s*1.125,.50,0,.34,.40,2.96,coal)
    plate(s*1.31,.06,[(-1.48,.40),(-1.24,.66),(1.24,.66),(1.48,.40)],steel2)
    for i in range(7):
        hub(s*1.345,.54,-1.05+i*.35,.04,.05,rim,6)
    for z in (-.95,.85):
        box(s*.86,.72,z,.36,.20,.34,coal)
    box(s*.62,3.03,1.10,.30,.12,.10,steel)
    for i in (-1,0,1):
        box(s*.62+i*.085,3.03,1.155,.068,.07,.014,white)
    box(s*.72,1.62,-2.245,.16,.10,.04,darkred)
    # Recessed rear markers, grab bars and service panel.
    box(s*.76,1.224,-2.611,.364,.183,.044,black)
    box(s*.817,1.224,-2.64,.168,.114,.026,red)
    box(s*.655,1.224,-2.64,.118,.114,.026,orange)
    for y in (1.54,1.886):
        tube((s*.735,y,-2.22),(s*.735,y,-2.315),.022,black,8)
    tube((s*.735,1.54,-2.315),(s*.735,1.886,-2.315),.022,black,8)
    box(s*.82,1.68,-.995,.023,.66,.566,darkred)
    box(s*.837,1.68,-.995,.017,.610,.526,red)
    box(s*.85,1.87,-.88,.026,.055,.145,coal)
for x in (-.28,0,.28):
    tube((x,1.91,1.321),(x,2.85,1.175),.014,coal,8)
# Exhaust heat shield and an amber beacon with a dark plinth.
tube((.50,2.20,-1.80),(.50,2.647,-1.80),.102,coal)
for y in (2.32,2.59):
    tube((.50,y,-1.80),(.50,y+.033,-1.80),.109,steel)
tube((.50,2.20,-1.80),(.50,2.86,-1.80),.075,steel)
tube((.50,2.86,-1.80),(.50,2.99,-1.92),.068,black)
tube((.55,3.09,-.10),(.55,3.139,-.10),.094,black,12)
tube((.55,3.135,-.10),(.55,3.24,-.10),.07,orange)
part('carrier')

for s in (-1,1):
    x=s*1.12
    plate(x,.17,[(-1.50,1.94),(-1.46,2.18),(-1.28,2.22),(1.72,1.94),(1.66,1.60),(-1.30,1.88)],red)
    plate(x,.17,[(1.66,1.60),(1.72,1.94),(2.04,1.84),(2.18,1.62),(1.88,1.50)],red)
    plate(x,.17,[(1.88,1.50),(2.18,1.62),(2.665,.693),(2.36,.64)],red)
    plate(x,.17,[(2.36,.64),(2.665,.693),(2.67,.54),(2.52,.50)],red)
    plate(s*1.212,.02,[(-1.10,1.93),(-1.10,2.10),(1.60,1.85),(1.60,1.68)],steel2)
    hub(x,2.05,-1.35,.15,.22,steel2)
    hub(x,2.05,-1.35,.07,.25,trim)
    hub(x,.62,2.62,.098,.21,steel2)
    hub(x,.62,2.62,.062,.24,trim)
    plate(s*.97,.16,[(1.12,1.78),(1.20,1.64),(1.40,1.64),(1.50,1.80)],steel2)
    plate(s*1.00,.11,[(1.36,1.80),(1.40,1.20),(1.58,1.20),(1.72,1.76)],darkred)
    hub(s*.965,1.73,1.30,.08,.256,steel2)
    for z in (-.94,1.32):
        for j in range(3):
            box(s*1.225,2.005-.091*z,z+.068*j,.008,.12,.035,orange,.40)
    for z in (.42,.87): hub(s*1.225,1.85-.093*(z-.2),z,.026,.03,trim,6)
    logo(s,-.25,1.955,1.224,.90,.116,'ROCKHOUND')
tube((-1.04,1.27,1.49),(1.04,1.27,1.49),.075,steel2,12)
tube((-1.115,1.426,2.11),(1.115,1.426,2.11),.085,steel2,12)
part('boom',frames['boom'])

tines=[(i-5.5)*.26 for i in range(12)]
for x in tines:
    box(x,.17,3.58,.095,.060,1.60,steel)
    a,b=(4.37,.17),(5.25,.062)
    beam(a,b,x,.070,.060,rim)
    plate(x,.058,[(4.98,.126),(5.235,.092),(5.295,.040),(5.02,.064)],white)
    plate(x,.05,[(4.12,.14),(4.36,.14),(4.36,.10),(4.22,.09)],darkred)
    tube((x,.22,2.76),(x,1.56,2.76),.026,steel,8)
box(0,.17,2.82,3.10,.11,.13,steel2)
box(0,1.57,2.76,3.10,.10,.10,red)
box(0,.86,2.755,3.06,.07,.06,steel2)
box(0,1.075,2.75,1.53,.102,.085,steel2)
# Tie the comb spars and the rear grille into both cheek plates.
box(0,.193,2.781,3.10,.096,.086,steel)
box(0,1.506,2.766,3.10,.089,.087,steel2)
box(0,.105,4.34,3.02,.055,.10,steel2)
box(0,.105,3.56,3.02,.05,.08,steel2)
for s in (-1,1):
    x=s*1.55
    plate(x,.07,[(2.74,.14),(2.74,1.50),(4.06,1.50),(4.45,1.22),(4.92,.64),(4.97,.22),(4.45,.14)],red)
    box(x,1.52,3.40,.11,.07,1.34,steel2)
    beam((4.06,1.52),(4.45,1.24),x,.11,.07,steel2)
    beam((4.45,1.24),(4.94,.64),x,.11,.07,steel2)
    beam((2.76,.18),(4.95,.18),x,.10,.07,steel2)
    for z in (3.12,3.75): box(s*1.60,.84,z,.045,1.26,.07,darkred)
    logo(s,4.22,.92,1.588,.50,.23,'R30')
    logo(s,3.44,.96,1.588,.48,.10,'PRAIRIE')
    plate(s*1.45,.09,[(2.70,1.42),(2.72,1.62),(2.94,1.75),(3.10,1.72),(3.10,1.54),(2.80,1.40)],steel2)
    hub(s*1.49,1.62,3.02,.12,.20,coal)
    hub(s*1.60,1.62,3.02,.075,.05,trim,6)
    for e in (-.11,.11):
        plate(s*1.12+e,.035,[(2.50,.56),(2.56,.48),(2.74,.50),(2.74,.92),(2.60,.92)],steel2)
    for e in (-.098,.098):
        plate(s*.55+e,.03,[(2.57,1.00),(2.57,1.14),(2.74,1.22),(2.74,.92)],steel2)
    # Wear shoes and replaceable keeper bolts stand proud of each cheek.
    beam((2.79,.27),(4.88,.27),s*1.595,.035,.138,darkred)
    for z in (2.88,3.34,3.93,4.30,4.75):
        hub(s*1.62,.27,z,.029,.024,trim,6)
    for z in (4.62,4.78): hub(s*1.60,.48,z,.026,.025,trim,6)
part('box',frames['box'])

pivot=(frames['arm'][2],frames['arm'][1])
elbow=(frames['rake'][2],frames['rake'][1])
for s in (-1,1):
    x=s*arm_x
    beam(pivot,elbow,x,.14,.19,red)
    beam((pivot[0]+.30,pivot[1]+.07),(elbow[0]-.30,elbow[1]-.07),x,.155,.07,steel2)
    hub(x,pivot[1],pivot[0],.135,.17,steel2)
    hub(x,pivot[1],pivot[0],.06,.20,trim)
    hub(x,elbow[1],elbow[0],.125,.16,coal)
    hub(x+s*.09,elbow[1],elbow[0],.075,.05,trim,6)
    # Short steel lines drop into both rotary drive housings.
    rail(x,[(3.06,1.69),(3.17,1.79),(4.45,2.085),(4.60,2.04)],.024,black)
    for z in (3.32,4.28):
        box(x,1.77+(z-3.06)*.231,z,.131,.142,.045,steel)
    hub(s*1.20,1.62,3.02,.133,.036,coal,12)
    hub(s*1.174,1.62,3.02,.089,.018,red,10)
    hub(s*1.425,elbow[1],elbow[0],.132,.054,steel2,12)
    hub(s*1.46,elbow[1],elbow[0],.087,.018,red,12)
    for k in range(6):
        hub(s*1.474,elbow[1]+.065*cos(k*tau/6),elbow[0]+.065*sin(k*tau/6),.012,.015,trim,6)
# Tie the arms together at the raised elbow, clear of the hopper throat.
hub(0,elbow[1],elbow[0],.05,2*arm_x,steel2,10)
part('arm',frames['arm'])

tip=(4.45,.45)
middle=(elbow[0]+.42*(tip[0]-elbow[0]),elbow[1]+.42*(tip[1]-elbow[1]))
for s in (-1,1):
    x=s*arm_x
    beam(elbow,middle,x,.14,.17,red)
    hub(x,elbow[1],elbow[0],.115,.18,steel2)
    hub(x,elbow[1],elbow[0],.05,.20,trim)
    plate(x,.16,[(middle[0]-.16,middle[1]+.10),(middle[0]-.07,middle[1]+.30),(middle[0]+.12,middle[1]+.28),
                 (middle[0]+.14,middle[1]+.06)],darkred)
box(0,middle[1],middle[0],2.64,.17,.17,red)
box(0,middle[1]+.095,middle[0],2.50,.03,.11,steel2)
for i in range(11):
    x=(i-5)*.26
    beam(middle,(tip[0]+.03,tip[1]+.22),x,.056,.085,steel)
    plate(x,.052,[(tip[0]-.015,tip[1]+.26),(tip[0]+.075,tip[1]+.26),(tip[0]+.035,tip[1]+.02),(tip[0]-.055,tip[1]-.02)],rim)
    box(x,middle[1]-.10,middle[0]-.006,.095,.06,.15,steel2)
part('rake',frames['rake'])

names=[f['body'] for f in spec['model']['frames']]
rig=[]
for s,side in ((1,'l'),(-1,'r')):
    for kind,base,head,u,v,l,r,a,b in [
            ('hoist','carrier','boom',(s*.90,1.22,-.55),(s*.90,1.73,1.30),1.60,1.56,.072,.044),
            ('tip','boom','box',(s*.55,1.27,1.49),(s*.55,1.07,2.64),.879,.88,.066,.042)]:
        u,v=V(u),V(v)
        for name,parent,p,q,length,radius,c in [('case',base,u,v,l,a,steel2),('rod',head,v,u,r,b,chrome)]:
            z=(q-p).normalized()
            x=X.cross(z).normalized()
            y=z.cross(x)
            tube(p,p+length*z,radius,c,14)
            if name=='case': tube(p+(length-.07)*z,p+length*z,radius*1.12,coal,14)
            hub(*p,.085,.12,steel2)
            hub(*p,.045,.235 if kind=="tip" and name=="rod" else .16,trim)
            part(f'{side}_{kind}_{name}',p,names.index(parent),Matrix([x,y,z]).transposed())
        rig.append(f'[[pinned_ram]]\nframe = {names.index(base)}\nup = "x"\n'
                   f'barrel = "{side}_{kind}_case"\nrod = "{side}_{kind}_rod"\n')

gauge=crawler['x']
reach=crawler['spacing']*(crawler['stations']-1)/2
path=[]
for s in (-1,1):
    for i in range(11):
        a=i*pi/10
        path.append((s*(reach+.448*sin(a)),.5+s*.448*cos(a)))
edges=list(zip(path,path[1:]+path[:1]))
length=sum(dist(a,b) for a,b in edges)
# The Mac renderer subtracts travel from the phase. Reverse both the path
# and the phases so a forward drive moves the ground run rearward.
rig_path=path[:1]+path[:0:-1]
rig.insert(0,'[path]\npoints = ['+', '.join(f'[{z:.6f},{y:.6f}]' for z,y in rig_path)+']\n')
count=46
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
        box(s*gauge,y,z,crawler['width'],.058,.195,steel2,angle)
        box(s*gauge,y-.039*cos(angle),z-.039*sin(angle),crawler['width']-.012,.024,.038,steel,angle)
        box(s*gauge,y+.049*cos(angle),z+.049*sin(angle),.197,.049,.193,black,angle)
        part(name,(s*gauge,y,z),basis=Matrix.Rotation(angle,3,'X'))
        rig.append(f'[[track]]\nnode = "{name}"\nside = {s}\nphase_m = {length-phase:.6f}\n')
    for i,(z,y,r) in enumerate([(-reach,.5,.363),(reach,.5,.363)]+[(k*.38,.269,.155) for k in range(-3,4)]):
        name=f'{label}_roller{i}'
        x=s*gauge
        hub(x,y,z,r,.405,black)
        hub(x+s*.193,y,z,r*.87,.073,steel)
        hub(x+s*.24,y,z,r*.68,.052,coal)
        hub(x+s*.27,y,z,r*.36,.035,darkred if i<2 else steel2)
        if i>=2:
            hub(x+s*.29,y,z,.031,.019,trim,8)
        if i<2:
            for k in range(10):
                hub(x+s*.275,y+.19*cos(k*tau/10),z+.19*sin(k*tau/10),.022,.03,trim,6)
        part(name,(x,y,z))
        rig.append(f'[[wheel]]\nnode = "{name}"\nside = {s}\nradius_m = {r}\n')

finish(rig,'r30_rig.toml','r30.mesh','R30.jpg','sc_r30.jpg',
       (9.6,-12.2,5.6),(0,-1.25,1.22))
cam=scene.camera
cam.location=(-8.7,10.3,4.85)
cam.rotation_euler=(V((0,-.46,1.24))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_percentage=100
scene.render.filepath=str(Path('build/models/R30-rear.jpg').resolve())
bpy.ops.render.render(write_still=True)

# Render the E stop from the same two pivots as the packaged controller.
# The exported mesh and station thumbnail stay at the neutral spawn pose.
from math import acos
def around(point,angle):
    z,y=point
    origin=Matrix.Translation((0,-z,y))
    return origin @ Matrix.Rotation(-angle,4,'X') @ origin.inverted()

open_line=next(line for line in Path('src/picker.luau').read_text().splitlines()
               if line.startswith('local OPEN_Z,OPEN_Y='))
goal=tuple(map(float,open_line.split('=')[1].split(',')))
a,b=dist(pivot,elbow),dist(elbow,tip)
bend=-acos((dist(pivot,goal)**2-a*a-b*b)/(2*a*b))
def slope(start,end):
    return atan2(end[1]-start[1],end[0]-start[0])
upper=around(pivot,slope(pivot,goal)-atan2(b*sin(bend),a+b*cos(bend))-slope(pivot,elbow))
lower=around(elbow,bend-slope(elbow,tip)+slope(pivot,elbow))
for obj in scene.objects:
    name=obj.name.split('.')[0]
    if name=='arm': obj.matrix_world=upper
    if name=='rake': obj.matrix_world=upper @ lower
cam.location=(8.7,-12.6,4.5)
cam.rotation_euler=(V((0,-1.5,1.52))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(Path('build/models/R30-open.jpg').resolve())
bpy.ops.render.render(write_still=True)
