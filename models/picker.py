import sys
import tomllib
from pathlib import Path
from math import sin, cos, pi, atan2, tau, dist, hypot
from mathutils import Matrix, Vector as V

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tracked import (X, black, steel, steel2, rim, coal, cab, window, trim, red, darkred,
                     white, orange, part, box, plate, hub, tube, logo, rail, finish)

spec=tomllib.loads(Path('src/sc_r30/r30.toml').read_text())
frames={f['body']:tuple(f['at']) for f in spec['model']['frames']}
crawler=spec['track_pair'][0]
chrome='D9DFDC'

def beam(a,b,x,w,h,c):
    (z,y),(t,u)=a,b
    n=V((0,z-t,u-y)).normalized()*(h/2)
    plate(x,w,[(z+n.z,y+n.y),(t+n.z,u+n.y),(t-n.z,u-n.y),(z-n.z,y-n.y)],c)

box(0,.90,-.15,1.36,.66,3.70,coal)
plate(0,1.62,[(-2.22,1.16),(-2.22,1.98),(-1.98,2.17),(-.50,2.20),(-.42,1.16)],red)
plate(0,1.50,[(-2.10,2.00),(-1.94,2.24),(-.62,2.26),(-.54,2.00)],steel2)
box(0,1.20,-2.28,1.96,.56,.28,steel2)
box(0,.86,-2.46,.36,.20,.14,red)
box(0,1.72,-2.235,1.34,.50,.04,black)
for i in range(9):
    box(0,1.52+i*.05,-2.262,1.30,.02,.03,steel2)
profile=[(-.34,1.24),(-.28,2.86),(-.14,2.99),(1.02,2.99),(1.16,2.86),(1.31,1.92),(1.31,1.24)]
plate(0,1.46,profile,coal)
plate(0,1.50,[(-.17,1.86),(-.14,2.80),(1.00,2.80),(1.15,1.90),(1.15,1.62),(.10,1.62)],window)
box(0,2.36,1.25,1.26,.90,.035,window,-.158)
box(0,1.56,1.315,1.30,.54,.05,steel2)
box(0,3.01,.44,1.60,.09,1.34,black)
box(0,3.07,.40,1.42,.05,1.14,steel2)
box(0,2.02,.40,.52,.56,.40,black)
box(0,2.16,.80,.48,.12,.18,coal)
for s in (-1,1):
    rail(s*.745,[(-.30,1.30),(-.24,2.90),(1.06,2.92),(1.28,1.92),(1.28,1.30)],.045,black)
    tube((s*.755,1.62,.10),(s*.755,2.86,.10),.032,black)
    plate(s*.815,.03,[(-2.10,1.26),(-2.10,1.90),(-1.90,2.06),(-1.72,2.06),(-1.72,1.26)],black)
    for i in range(9):
        box(s*.838,1.38+i*.065,-1.90,.02,.022,.28,steel2)
    plate(s*.89,.17,[(-1.62,1.05),(-1.56,2.16),(-1.40,2.26),(-1.24,2.20),(-.92,1.05)],steel2)
    hub(s*1.00,2.05,-1.35,.085,.09,trim)
    plate(s*.84,.10,[(-.82,.98),(-.66,1.34),(-.44,1.34),(-.28,.98)],steel2)
    box(s*1.125,.50,0,.34,.40,2.96,coal)
    plate(s*1.31,.06,[(-1.48,.40),(-1.24,.66),(1.24,.66),(1.48,.40)],steel2)
    for i in range(7):
        hub(s*1.345,.54,-1.05+i*.35,.04,.05,rim,6)
    for z in (-.95,.85):
        box(s*.86,.72,z,.36,.20,.34,coal)
    box(s*.62,3.03,1.10,.30,.12,.10,steel)
    for i in (-1,0,1):
        box(s*.62+i*.085,3.03,1.155,.068,.07,.014,white)
    box(s*.72,1.62,-2.245,.16,.10,.04,red)
    tube((s*.76,2.52,1.22),(s*.97,2.52,1.36),.018,black,6)
for x in (-.28,0,.28):
    tube((x,1.94,1.315),(x,2.82,1.19),.012,coal,6)
tube((.50,2.20,-1.80),(.50,2.86,-1.80),.075,steel)
tube((.50,2.86,-1.80),(.50,2.99,-1.92),.068,black)
tube((.55,3.09,-.10),(.55,3.24,-.10),.07,orange)
part('carrier')

for s in (-1,1):
    x=s*1.12
    plate(x,.17,[(-1.50,1.94),(-1.46,2.18),(-1.28,2.22),(1.72,1.94),(1.66,1.60),(-1.30,1.88)],red)
    plate(x,.17,[(1.66,1.60),(1.72,1.94),(2.04,1.84),(2.18,1.62),(1.88,1.50)],red)
    plate(x,.17,[(1.88,1.50),(2.18,1.62),(2.74,.74),(2.36,.64)],red)
    plate(x,.17,[(2.36,.64),(2.74,.74),(2.72,.52),(2.52,.50)],red)
    plate(s*1.212,.02,[(-1.10,1.93),(-1.10,2.10),(1.60,1.85),(1.60,1.68)],steel2)
    hub(x,2.05,-1.35,.15,.22,steel2)
    hub(x,2.05,-1.35,.07,.25,trim)
    hub(x,.62,2.62,.13,.21,steel2)
    hub(x,.62,2.62,.062,.24,trim)
    plate(s*.97,.16,[(1.12,1.78),(1.20,1.64),(1.40,1.64),(1.50,1.80)],steel2)
    plate(s*1.00,.11,[(1.36,1.80),(1.40,1.20),(1.58,1.20),(1.72,1.76)],darkred)
    for z in (.10,.75): hub(s*1.225,1.85-.093*(z-.2),z,.026,.03,trim,6)
    logo(s,-.50,1.955,1.224,.86,.12,'ROCKHOUND')
tube((-1.04,1.27,1.49),(1.04,1.27,1.49),.075,steel2,12)
tube((-1.04,.98,2.40),(1.04,.98,2.40),.085,steel2,12)
part('boom',frames['boom'])

tines=[(i-5.5)*.26 for i in range(12)]
for x in tines:
    box(x,.17,3.58,.062,.056,1.60,steel)
    a,b=(4.37,.17),(5.25,.062)
    beam(a,b,x,.066,.060,rim)
    plate(x,.058,[(4.98,.126),(5.235,.092),(5.295,.040),(5.02,.064)],white)
    plate(x,.05,[(4.12,.14),(4.36,.14),(4.36,.10),(4.22,.09)],darkred)
    tube((x,.22,2.76),(x,1.56,2.76),.026,steel,8)
box(0,.17,2.82,3.10,.11,.13,steel2)
box(0,1.57,2.76,3.10,.10,.10,red)
box(0,.86,2.755,3.06,.07,.06,steel2)
box(0,.105,4.34,3.02,.055,.10,steel2)
box(0,.105,3.56,3.02,.05,.08,steel2)
for s in (-1,1):
    x=s*1.55
    plate(x,.07,[(2.74,.18),(2.74,1.50),(4.06,1.50),(4.45,1.22),(4.92,.64),(4.97,.22),(4.45,.14)],red)
    box(x,1.52,3.40,.11,.07,1.34,steel2)
    beam((4.06,1.52),(4.45,1.24),x,.11,.07,steel2)
    beam((4.45,1.24),(4.94,.64),x,.11,.07,steel2)
    beam((2.76,.18),(4.95,.18),x,.10,.07,steel2)
    for z in (3.12,3.75): box(s*1.60,.84,z,.045,1.26,.07,darkred)
    logo(s,4.22,.92,1.588,.50,.23,'R30')
    logo(s,3.44,.96,1.588,.48,.10,'PRAIRIE')
    plate(s*1.04,.07,[(2.70,1.42),(2.72,1.62),(2.94,1.75),(3.10,1.72),(3.10,1.54),(2.80,1.40)],steel2)
    hub(s*1.10,1.62,3.02,.12,.20,coal)
    hub(s*1.21,1.62,3.02,.075,.05,trim,6)
    for e in (-.11,.11):
        plate(s*1.12+e,.035,[(2.50,.56),(2.56,.48),(2.74,.50),(2.74,.92),(2.60,.92)],steel2)
    for e in (-.085,.085):
        plate(s*.55+e,.03,[(2.57,1.00),(2.57,1.14),(2.74,1.22),(2.74,.92)],steel2)
    for z in (4.62,4.78): hub(s*1.60,.48,z,.026,.025,trim,6)
part('box',frames['box'])

pivot=(frames['arm'][2],frames['arm'][1])
elbow=(frames['rake'][2],frames['rake'][1])
for s in (-1,1):
    x=s*.95
    beam(pivot,elbow,x,.14,.19,red)
    beam((pivot[0]+.30,pivot[1]+.07),(elbow[0]-.30,elbow[1]-.07),x,.155,.07,steel2)
    hub(x,pivot[1],pivot[0],.135,.17,steel2)
    hub(x,pivot[1],pivot[0],.06,.20,trim)
    hub(x,elbow[1],elbow[0],.125,.16,coal)
    hub(x+s*.09,elbow[1],elbow[0],.075,.05,trim,6)
    rail(x,[(pivot[0]+.18,pivot[1]+.17),(pivot[0]+.9,pivot[1]+.33),(elbow[0]-.10,elbow[1]+.12)],.02,black)
tube((-.95,1.72,3.46),(.95,1.72,3.46),.05,steel2,10)
part('arm',frames['arm'])

tip=(4.45,.45)
middle=(elbow[0]+.42*(tip[0]-elbow[0]),elbow[1]+.42*(tip[1]-elbow[1]))
for s in (-1,1):
    x=s*.95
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
    for kind,frame,u,v,l,r,a,b in [
            ('hoist','boom',(s*.90,1.22,-.55),(s*.90,1.73,1.30),1.60,1.56,.072,.044),
            ('tip','boom',(s*.55,1.27,1.49),(s*.55,1.07,2.64),.89,.91,.066,.042)]:
        base='carrier' if kind=='hoist' else 'boom'
        head='boom' if kind=='hoist' else 'box'
        u,v=V(u),V(v)
        for name,parent,p,q,length,radius,c in [('case',base,u,v,l,a,steel2),('rod',head,v,u,r,b,chrome)]:
            z=(q-p).normalized()
            x=X.cross(z).normalized()
            y=z.cross(x)
            tube(p,p+length*z,radius,c,14)
            if name=='case': tube(p+(length-.07)*z,p+length*z,radius*1.12,coal,14)
            hub(*p,.085,.12,steel2)
            hub(*p,.045,.16,trim)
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
rig.insert(0,'[path]\npoints = ['+', '.join(f'[{z:.6f},{y:.6f}]' for z,y in path)+']\n')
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
        rig.append(f'[[track]]\nnode = "{name}"\nside = {s}\nphase_m = {phase:.6f}\n')
    for i,(z,y,r) in enumerate([(-reach,.5,.363),(reach,.5,.363)]+[(k*.38,.269,.155) for k in range(-3,4)]):
        name=f'{label}_roller{i}'
        x=s*gauge
        hub(x,y,z,r,.405,black)
        hub(x+s*.193,y,z,r*.87,.073,steel)
        hub(x+s*.24,y,z,r*.68,.052,coal)
        hub(x+s*.27,y,z,r*.36,.035,darkred if i<2 else steel2)
        if i<2:
            for k in range(10):
                hub(x+s*.275,y+.19*cos(k*tau/10),z+.19*sin(k*tau/10),.022,.03,trim,6)
        part(name,(x,y,z))
        rig.append(f'[[wheel]]\nnode = "{name}"\nside = {s}\nradius_m = {r}\n')

finish(rig,'r30_rig.toml','r30.mesh','R30.jpg','sc_r30.jpg',
       (9.6,-12.2,5.6),(0,-1.25,1.22))
