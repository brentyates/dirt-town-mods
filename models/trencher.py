"""Prairie Channel T320. All parts drawn in the level transport pose."""
import sys
import tomllib
from pathlib import Path
from math import sin, cos, atan2, tau, dist
from mathutils import Vector as V, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tracked import (X, part, box, plate, hub, tube, logo, rail, finish,
                     black, steel, steel2, coal, rim, window, white, red, orange)

# Match the PS14's linear vertex colours after tracked.rgb conversion.
gold, sun, ochre, shadow = 'EAD51C','F8E535','D6BF1C','B7A01C'
track, wear, tread = '383738','A7A498','5C564F'
light = 'DAF5FF'
rig=[]
sides=[(1,'l'),(-1,'r')]
vehicle=tomllib.loads(Path('src/sc_t320/t320.toml').read_text())
frames={f['body']:f['at'] for f in vehicle['model']['frames']}

# Deep belly, front ballast, ducted radiator and service hatches
box(0,.98,.28,1.74,.90,4.44,coal)
box(0,1.35,.32,2.28,.26,4.48,ochre)
plate(0,2.05,[(.04,1.41),(3,1.41),(3,2.37),(2.58,2.63),(.04,2.63)],gold)
plate(0,2.24,[(2.43,.73),(3.03,.73),(3.31,1.02),(3.31,1.48),(2.43,1.48)],shadow)
box(0,1.95,3.012,1.77,.83,.04,black)
for i in range(10):
    box(0,1.58+i*.08,3.05,1.72,.024,.059,steel2)
box(0,1.06,3.35,.29,.18,.22,coal)
box(0,2.64,1.85,1.75,.044,1.02,coal)
for i in range(13):
    box(0,2.67,1.4+i*.075,1.65,.015,.027,steel2)
for x,h in [(-.76,3.43),(-.47,3.06)]:
    tube((x,2.60,.55),(x,h,.55),.082,coal,16)
    tube((x,2.65,.55),(x,2.99,.55),.126,steel,16)
    tube((x,h,.55),(x,h+.07,.66),.078,black,16)
for s,k in sides:
    box(s*1.04,2.04,1.52,.035,.99,2.72,ochre)
    for z,w in [(.70,1),(1.66,.85),(2.54,.83)]:
        box(s*1.064,2.04,z,.035,.95,w,gold)
        box(s*1.091,1.68,z,.02,.05,.17,coal)
    box(s*1.09,2.09,.685,.055,.58,.95,coal)
    logo(s,.685,2.14,1.121,.76,.215,'T320')
    logo(s,.685,1.929,1.121,.72,.064,'P R A I R I E')
    for j in range(11):
        box(s*1.09,2.1,1.42+j*.132,.035,.61,.06,coal,-.16)
    box(s*.89,1.31,3.32,.31,.17,.06,black)
    box(s*.89,1.31,3.36,.22,.11,.035,light)
    box(s*1.46,.51,0,.38,.35,3.74,coal)
    box(s*1.47,.61,0,.43,.20,3.02,steel2)
    for z in (-1.38,-.57,.57,1.38):
        box(s*1.14,.74,z,.67,.30,.30,coal)
    box(s*1.22,1.17,.05,.65,.115,4.32,steel2)
    rail(s*1.50,[(2,1.23),(2,2.08),(1.85,2.22),(1.22,2.22),(1.22,1.23)],.034,gold)
    rail(s*1.5,[(1.22,1.75),(2,1.75)],.024,gold)
    for j in range(3):
        box(s*1.89,.51+j*.26,-.75,.22,.065,.7,steel)
    for z in (-1.11,-.39):
        rail(s*1.92,[(z,.48),(z,1.13)],.029,coal)
        tube((s*1.92,1.13,z),(s*1.49,1.17,z),.035,coal)

# Tall panoramic cab, overhead work lights, side door and grab rails
box(0,1.66,-.85,1.88,.52,1.86,coal)
plate(0,1.80,[(-1.62,1.84),(-.075,1.84),(.05,3.57),(-1.79,3.57)],window)
box(0,3.57,-.87,2,.185,2.03,black)
box(0,3.72,-.87,2.04,.125,2.06,gold)
for s,k in sides:
    for low,high in [(-1.63,-1.81),(-.08,.065),(-1.22,-1.22)]:
        rail(s*.89,[(low,1.78),(high,3.62)],.066,coal)
    for z in (.15,-1.91):
        box(s*.72,3.61,z,.365,.19,.115,coal)
        box(s*.72,3.61,z+.062*(1 if z>0 else -1),.27,.112,.024,light)
    box(s*.92,2.37,-.85,.05,.055,1.65,coal)
    box(s*.93,2.14,-1.09,.045,.185,.05,black)
    rail(s*1.02,[(-.22,1.52),(-.22,2.7),(-.13,2.81)],.028,gold)
    tube((s*.9,3.4,0),(s*1.34,3.4,.16),.027,coal)
    box(s*1.34,3.25,.16,.19,.38,.068,black)
    box(s*1.34,3.25,.12,.157,.341,.021,rim)
for z in (-1.76,.016):
    box(0,3.0,z,1.78,.054,.052,coal)
tube((.52,3.76,-1.42),(.52,3.84,-1.42),.115,black)
tube((.52,3.84,-1.42),(.52,3.99,-1.42),.089,orange)

# A high portal straddles the discharge pan. Both cylinder bases and
# the fixed chain drive are on the carrier, clear of the moving teeth.
box(0,2.74,-2.45,2.56,.34,1.66,coal)
box(0,2.94,-2.45,2.50,.082,1.62,steel2)
for s,k in sides:
    x=s*1.19
    plate(x,.22,[(-3.70,1.54),(-3.18,1.56),(-1.72,1.96),(-1.72,2.24),(-3.71,1.98)],gold)
    plate(x,.21,[(-3.67,1.61),(-3.35,1.61),(-3.23,3.45),(-3.49,3.60)],ochre)
    rail(x,[(-1.88,2.30),(-3.34,3.42)],.078,steel2)
    rail(x,[(-1.86,2.67),(-3.33,3.41)],.055,coal)
    for j in range(4):
        hub(x+s*.11,1.89+j*.045,-3.14+j*.33,.046,.028,steel2,8)
    hub(x,1.68,-3.55,.31,.357,coal)
    hub(x+s*.205,1.68,-3.55,.23,.127,steel)
    hub(x+s*.287,1.68,-3.55,.14,.071,gold)
    for j in range(8):
        hub(x+s*.278,1.68+.18*sin(j*tau/8),-3.55+.18*cos(j*tau/8),.023,.048,black,6)
    box(s*1.316,2.42,-3.49,.045,.11,.27,red)
    rail(x,[(-1.75,1.18),(-1.75,2.73),(-2.16,2.73)],.085,steel2)
box(.825,.715,-2.55,3.97,.11,1.02,steel)
box(.825,1.06,-2.065,3.97,.58,.07,ochre)
box(-1.16,1.05,-2.55,.07,.56,.96,ochre)
box(.825,.70,-3.055,3.98,.15,.055,gold)
box(.825,1.875,-2.43,4.22,.081,.116,rim)
for x in (-1.24,2.90):
    rail(x,[(-2.05,1.32),(-2.05,1.88),(-2.43,1.88)],.067,coal)
for j in range(6):
    box(1.48+j*.22,.70,-3.087,.097,.142,.018,black,.31)
part('carrier')

# Long chain bed with paired guide rails, wear strips, pins and idlers.
box(0,1.68,-6.05,.4,.64,5.12,steel2)
# Recessed web with open chain windows and twin replaceable wear rails.
for s,k in sides:
    x=s*.66
    box(x,1.68,-6.05,.35,.68,4.87,gold)
    box(x,1.345,-6.03,.42,.086,4.84,steel)
    box(x,2.01,-6.03,.42,.09,4.84,coal)
    box(s*.85,1.68,-6.05,.049,.55,4.41,ochre)
    box(s*.883,1.68,-7.22,.026,.23,1.50,coal)
    logo(s,-7.22,1.68,.901,1.26,.104,'T320   /   CHANNEL')
    hub(s*1.012,1.72,-5.55,.18,.395,steel2)
    for z in (-8.55,-3.55):
        hub(x,1.68,z,.42,.44,black,24)
        hub(s*.883,1.68,z,.342,.060,steel2)
        hub(s*.914,1.68,z,.225,.036,shadow)
        hub(s*.932,1.68,z,.113,.054,rim)
        for j in range(10):
            a=tau*j/10
            hub(s*.925,1.68+.278*sin(a),z+.278*cos(a),.029,.05,black,8)
    # Fixed side chains outline the full return, including the nose.
    # Transverse rakes pass inside the large outside picks.
    for d in (-1,1):
        points=[(-8.55+(j+.5)*5/23,1.68+d*.406,0 if d==1 else tau/2) for j in range(23)]
        for j in range(7):
            a=(j+.5)*tau/14+(0 if d==1 else tau/2)
            points.append((-6.05+d*2.5+.406*sin(a),1.68+.406*cos(a),a))
        for j,(z,y,a) in enumerate(points):
            box(s*.724,y,z,.446,.074,.179,steel2 if j%2 else track,a)
            box(s*.952,y,z,.114,.10,.185,track,a)
            hub(s*1.017,y,z,.039,.042,wear,8)
            # Staggered pointed tungsten inserts on angled holders.
            t=a-.47
            ox=s*1.032
            base=(ox,y+.033*cos(a),z+.033*sin(a))
            root=V(base)
            axis=V((0,cos(t),sin(t)))
            box(ox,y+.068*cos(a),z+.068*sin(a),.091,.113,.102,steel2,t)
            tube(root+axis*.04,root+axis*.135,.039,coal,8)
            tube(root+axis*.135,root+axis*.188,.027,wear,8)
            tube(root+axis*.188,root+axis*.211,.014,white,7)
    for j in range(11):
        hub(s*.896,1.46,-3.98-j*.412,.034,.055,steel2,6)
    # Pinned trailing arch carries the clean-out shoe clear of the cutter.
    x=s*1.116
    plate(x,.094,[(-6.58,1.59),(-6.29,1.59),(-6.80,2.78),(-7.07,2.78)],gold)
    hub(x,1.71,-6.48,.142,.15,steel2)
    hub(x+s*.09,1.71,-6.48,.076,.048,wear,10)
    rail(x,[(-6.86,2.73),(-5.99,1.72)],.047,steel2)
tube((-1.16,2.73,-6.91),(1.16,2.73,-6.91),.097,ochre)
# Rigid, arched crumber. It follows boom pitch and spans the back of the trench.
arch=[(-6.91,2.73),(-7.47,3.31),(-7.94,3.67),(-8.36,3.81),(-8.74,3.82),
      (-9.10,3.73),(-9.39,3.54),(-9.63,3.24),(-9.79,2.91),(-9.88,2.62)]
for (z,y),(v,h) in zip(arch,arch[1:]):
    plate(0,.25,[(z-.055,y+.084),(z+.055,y-.084),(v+.055,h-.084),(v-.055,h+.084)],ochre)
    plate(0,.18,[(z+.055,y-.084),(z+.088,y-.137),(v+.088,h-.137),(v+.055,h-.084)],steel2)
for s,k in sides:
    rail(s*.16,[(-6.91,2.73),(-7.76,3.08),(-8.30,3.78)],.05,coal)
    rail(s*.16,[(-6.92,2.78),(-7.58,3.07)],.071,gold)
    rail(s*.16,[(-7.58,3.07),(-8.3,3.78)],.039,white)
    plate(s*.41,.065,[(-9.99,2.36),(-9.63,2.53),(-9.74,2.87)],gold)
tube((-.88,2.62,-9.89),(.88,2.62,-9.89),.078,steel2)
box(0,2.535,-9.88,1.82,.385,.086,steel2,-.24)
box(0,2.35,-9.835,1.86,.065,.115,wear,-.24)
box(0,1.425,-8.635,2,.11,.37,wear)
for j in range(20):
    box(0,1.98,-3.79-j*.237,1.38,.092,.105,steel2)
part('bar',frames['bar'])

# Each transverse cutting flight is a separate driven body.
for i in range(1,5):
    runner,flight='runner'+str(i),'flight'+str(i)
    x,y,z=frames[runner]
    box(x,y,z,.09,.15,.22,coal)
    part(runner,frames[runner])
    _,h,z=frames[flight]
    box(0,h,z,1.97,.135,.105,track)
    for j in range(12):
        x=(j-5.5)*.162
        box(x,h,z,.103,.175,.126,steel2)
        for sign in (-1,1):
            box(x,h+sign*.101,z,.078,.046,.109,wear,sign*.36)
    part(flight,frames[flight])
box(-1.05,1.875,-2.43,.17,.18,.48,coal)
part('shuttle',frames['shuttle'])
box(-1.05,1.015,-2.43,.094,.44,.63,gold)
for z in (-2.64,-2.22):
    tube((-1.05,1.13,z),(-1.05,1.865,z),.038,steel)
part('sweep',frames['sweep'])
def cylinder(key,frame,rod,a,b,length,shaft,r,overhang=0):
    a,b=V(a),V(b)
    for parent,p,q,name in [(frame,a,b,'case'),(rod,b,a,'rod')]:
        axis=(q-p).normalized()
        side=X.cross(axis).normalized()
        if name=='case':
            tube(p-overhang*axis,p+length*axis,r,gold,16)
            tube(p-(overhang+.038)*axis,p-overhang*axis,r*1.035,ochre,16)
            for t in [-overhang+.058,length-.094]:
                tube(p+axis*t,p+axis*(t+.064),r*1.059,coal,16)
            tube(p+side*r-axis*(overhang-.028),p+side*r+axis*(length-.118),.015,black)
        else:
            tube(p,p+axis*shaft,r*.604,'CFD5CF',14)
        hub(*p,r*1.171,r*2.21,ochre,16)
        hub(*p,r*.666,r*2.48,steel2,14)
        part(key+'_'+name,p,parent,Matrix([side,axis.cross(side),axis]).transposed())
    rig.append(f'[[pinned_ram]]\nframe = {frame}\nup = "x"\nbarrel = "{key}_case"\nrod = "{key}_rod"\n')

for s,k in sides:
    cylinder('lift_'+k,0,1,(s*1.19,3.42,-3.42),(s*1.19,1.72,-5.55),2.20,1.81,.122)

# Shoe centres run from the toe to the heel along the ground.
path=[]
for s in (-1,1):
    for i in range(11):
        a=i*tau/20
        path.append((s*(1.90+.41*sin(a)),.5+s*.41*cos(a)))
edges=list(zip(path,path[1:]+path[:1]))
length=sum(dist(a,b) for a,b in edges)
rig_path=path[:1]+path[:0:-1]
rig.insert(0,'[path]\npoints = ['+', '.join(f'[{z:.6f},{y:.6f}]' for z,y in rig_path)+']\n')
count=48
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
        box(s*1.46,y,z,.72,.081,.196,steel2,angle)
        box(s*1.46,y-.068*cos(angle),z-.068*sin(angle),.704,.042,.038,steel,angle)
        box(s*1.46,y+.049*cos(angle),z+.049*sin(angle),.197,.049,.193,black,angle)
        part(name,(s*1.46,y,z),basis=Matrix.Rotation(angle,3,'X'))
        rig.append(f'[[track]]\nnode = "{name}"\nside = {s}\nphase_m = {length-phase:.6f}\n')
    for i,(z,y,r) in enumerate([(-1.90,.5,.328),(1.90,.5,.328)]+[(k*.374,.258,.139) for k in range(-4,5)]):
        name=f'{label}_roller{i}'
        hub(s*1.46,y,z,r,.42,black)
        hub(s*1.67,y,z,r*.87,.073,steel)
        hub(s*1.72,y,z,r*.68,.052,coal)
        hub(s*1.75,y,z,r*.43,.035,ochre)
        if i<2:
            for k in range(10):
                a=k*tau/10
                box(s*1.754,y+.20*cos(a),z+.20*sin(a),.04,.18,.052,ochre,a)
                hub(s*1.783,y+.19*cos(k*tau/10),z+.19*sin(k*tau/10),.022,.03,wear,6)
        part(name,(s*1.46,y,z))
        rig.append(f'[[wheel]]\nnode = "{name}"\nside = {s}\nradius_m = {r}\n')

finish(rig,'t320_rig.toml','t320.mesh','T320.jpg','sc_t320.jpg',
       (17.65,13.0,8.63),(0,3.84,1.86))
