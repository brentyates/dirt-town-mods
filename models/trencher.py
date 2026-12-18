"""Prairie Channel T320. All parts drawn in the level transport pose."""
import sys
import bpy
import tomllib
from pathlib import Path
from math import sin, cos, atan2, tau, dist
from mathutils import Vector as V, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tracked import (X, part, box, plate, prism, hub, tube, logo, rail, finish,
                     black, steel, steel2, coal, rim, window, white, red, orange)

# Match the PS14's linear vertex colours after tracked.rgb conversion.
gold, ochre, shadow = 'EAD51C','D6BF1C','B7A01C'
track, wear = '383738','B8B8AA'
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
box(0,1.50,3.15,2.10,.095,.33,coal)
box(0,2.397,3.005,1.90,.08,.11,ochre)
for x in (-.927,.927):
    box(x,1.966,3.02,.09,.85,.122,ochre)
    tube((x,.99,3.3),(x,.99,3.352),.051,steel2,8)
for x in (-.525,.525):
    box(x,2.652,.971,.68,.044,.41,ochre)
    box(x,2.68,.971,.63,.028,.36,gold)
    box(x,2.697,1.081,.17,.03,.047,coal)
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
    plate(s*1.698,.071,[(-1.49,.494),(1.49,.494),(1.28,.704),(-1.28,.704)],coal)
    for j in range(7):
        hub(s*1.74,.586,(j-3)*.373,.024,.039,steel,6)
    for z in (-1.38,-.57,.57,1.38):
        box(s*1.14,.675,z,.67,.269,.30,coal)
    box(s*1.22,1.17,.05,.65,.115,4.32,steel2)
    rail(s*1.50,[(2,1.23),(2,2.08),(1.85,2.22),(1.22,2.22),(1.22,1.23)],.034,gold)
    rail(s*1.5,[(1.22,1.75),(2,1.75)],.024,gold)
    # Keep the ladder and sill outboard of the moving shoes.
    box(s*1.65,1.173,-.75,.68,.11,.93,steel2)
    for j in range(3):
        box(s*1.981,.429+j*.255,-.75,.217,.065,.693,steel)
        box(s*2.069,.451+j*.255,-.75,.045,.042,.676,wear)
    for z in (-1.116,-.384):
        box(s*1.98,.784,z,.136,.803,.071,coal)
        hub(s*2.049,1.106,z,.027,.03,wear,8)
    for z in (-1.131,-.364):
        box(s*1.72,1.155,z,.42,.145,.097,steel2)
    for j in range(14):
        box(s*1.29,1.237,-1.94+j*.282,.43,.015,.041,steel)

# Tall panoramic cab, overhead work lights, side door and grab rails
box(0,1.66,-.85,1.88,.52,1.86,coal)
plate(0,1.80,[(-1.62,1.84),(-.075,1.84),(.05,3.57),(-1.79,3.57)],window)
box(0,3.57,-.87,2,.185,2.03,black)
box(0,3.706,-.87,2.04,.115,2.06,gold)
box(0,3.768,-.87,1.88,.048,1.91,ochre)
box(0,1.943,-.85,1.87,.132,1.69,coal)
for s,k in sides:
    # ROPS pillars and sealed side door. Mounts at both ends of each handle.
    for low,high in [(-1.63,-1.81),(-.08,.065),(-1.25,-1.25)]:
        plate(s*.897,.121,[(low-.058,1.78),(low+.058,1.78),(high+.058,3.62),(high-.058,3.62)],coal)
    for z in (.15,-1.91):
        box(s*.72,3.61,z,.365,.19,.115,coal)
        box(s*.72,3.61,z+.062*(1 if z>0 else -1),.27,.112,.024,light)
    for h in (2.38,3.34):
        box(s*.957,h,-1.238,.044,.121,.08,steel2)
        hub(s*.984,h,-1.238,.026,.029,wear,8)
    box(s*.917,2.287,-.85,.055,.068,1.65,coal)
    box(s*.912,2.123,-.666,.052,.293,1.093,ochre)
    box(s*.946,2.123,-.666,.019,.249,1.034,gold)
    box(s*.968,2.149,-1.034,.035,.073,.191,black)
    for h in (2.416,3.246):
        box(s*.963,h,-.073,.051,.122,.063,steel2)
    for z in (-1.331,-.119):
        rail(s*1.159,[(z,1.226),(z,2.59),(z+.055,2.697)],.03,gold)
        tube((s*1.159,2.697,z+.055),(s*.913,2.697,z+.055),.031,coal)
    tube((s*.9,3.4,0),(s*1.34,3.4,.16),.027,coal)
    box(s*1.34,3.25,.16,.19,.38,.068,black)
    box(s*1.34,3.25,.12,.157,.341,.021,rim)
    box(s*.866,1.695,-1.747,.112,.147,.12,red)
# Wiper rests below the driver's eye line.
tube((.63,2.616,.006),(-.12,2.946,.036),.018,black)
tube((-.58,2.845,.03),(.3,3.024,.046),.022,coal)
tube((.63,2.616,-.06),(.63,2.616,.02),.046,coal)
tube((.52,3.76,-1.42),(.52,3.84,-1.42),.115,black)
tube((.52,3.84,-1.42),(.52,3.99,-1.42),.089,orange)

# A high portal straddles the discharge pan. Both cylinder bases and
# the fixed chain drive are on the carrier, clear of the moving teeth.
# Portal cross members leave the cab glass and sliding paddle unobstructed.
for z in (-1.98,-3.134):
    box(0,2.719,z,2.83,.293,.224,coal)
for s,k in sides:
    x=s*1.36
    box(x,2.736,-2.55,.207,.318,1.47,steel2)
    plate(x,.22,[(-3.70,1.54),(-3.30,1.62),(-2.943,2.58),(-3.12,2.845),(-3.7,2.643)],gold)
    plate(x,.21,[(-3.67,1.61),(-3.35,1.61),(-3.23,3.45),(-3.49,3.60)],ochre)
    plate(x,.22,[(-2.067,2.555),(-1.85,1.18),(-1.586,1.18),(-1.70,2.811),(-2.067,2.86)],ochre)
    rail(x,[(-1.867,2.714),(-3.34,3.42)],.078,steel2)
    rail(x,[(-1.89,2.907),(-3.33,3.41)],.036,coal)
    for j in range(4):
        hub(x+s*.11,2.731,-3.14+j*.372,.046,.028,wear,8)
    hub(x,1.68,-3.55,.31,.357,coal)
    hub(x+s*.205,1.68,-3.55,.23,.127,steel)
    hub(x+s*.287,1.68,-3.55,.14,.071,gold)
    for j in range(8):
        hub(x+s*.278,1.68+.18*sin(j*tau/8),-3.55+.18*cos(j*tau/8),.023,.048,black,6)
    box(s*1.486,2.42,-3.49,.045,.11,.27,red)

# Pan dimensions and the cross slide use the collision model as the datum.
# The outside of the rear idler now passes under the trough.
apron,floor,wall,end=vehicle['body'][0]['shape'][-4:]
box(*apron['at'],*(2*d for d in apron['box']),wear,apron['rot_deg'][0]*tau/360)
for shape,color in [(floor,steel2),(wall,gold),(end,ochre)]:
    box(*shape['at'],*(2*d for d in shape['box']),color)
px,py,pz=floor['at']
hx,hy,hz=floor['box']
edge=pz-hz
for z in (edge+.032,pz+hz):
    box(px,py,z,2*hx,.149,.065,ochre)
for x in (-.79,.79):
    box(x,1.20,-1.951,.19,.182,.23,coal)
    plate(x,.16,[(edge,1.07),(-2.13,.928),(-1.86,.927),(-1.86,1.145),(edge,1.122)],steel2)
for j in range(6):
    box(1.48+j*.22,py,edge-.004,.097,.142,.018,black,.31)
for j in range(5):
    # Painted stripes run in the plane of the wall, clear of the paddle.
    x=1.73+j*.22
    outline=[(x-.109,1.28),(x-.025,1.28),(x+.109,1.648),(x+.025,1.648)]
    prism(*[[V((u,v,z)) for u,v in outline] for z in (-2.103,-2.098)],coal)
_,gy,gz=frames['shuttle']
box(.825,gy,gz,4.49,.094,.13,steel)
for x in (-1.291,3.004):
    box(x,gy,gz,.156,.207,.173,coal)
    box(x,gy,-2.254,.128,.14,.475,coal)
    box(x,1.722,-2.06,.144,1.153,.14,steel2)
    box(x,1.149,-2.313,.148,.161,.677,steel2)
    box(x-.13 if x>0 else x+.075,1.131,-2.297,.291,.141,.612,steel2)
    box(x,1.47,-2.06,.261,.516,.107,steel2)
    hub(x,gy,gz,.07,.173,ochre,10)
# Left outfeed, under-bracing and a wear edge at the mouth.
box(2.79,py,pz,.117,.134,2*hz,wear)
for z in (-2.22,edge+.063):
    box(2.214,py-.078,z,1.161,.125,.127,coal)
    box(1.715,py-.05,z,.33,.085,.12,steel2)
part('carrier')

# Long chain bed with paired guide rails, wear strips, pins and idlers.
box(0,1.68,-6.05,.4,.64,5.12,steel2)
# The return guard, nose shroud and curved throat follow the grain surfaces.
shapes=vehicle['body'][1]['shape']
for section in shapes[3:-1]:
    angle=section.get('rot_deg',[0])[0]*tau/360
    box(*section['at'],*(2*v for v in section['box']),steel2,angle)
for x in (-.16,.16):
    box(x,2.133,-6.05,.086,.006,4.99,steel)
    # Tie the pickup hood into the back of the clean-out shoe.
    rail(x,[(-9.17,2.14),(-9.86,2.48)],.047,ochre)
for s,k in sides:
    for z in (-5.045,-4.18,-3.59):
        # Carry the throat from outside the travelling cups.
        box(s*.49,1.212,z,.03,.64,.082,ochre)
        box(s*.457,.891,z,.09,.032,.082,steel)
        box(s*.455,1.51,z,.086,.04,.082,steel)
    x=s*.31
    box(x,1.68,-6.05,.22,.68,4.87,gold)
    box(x,1.345,-6.03,.24,.086,4.84,steel)
    box(x,2.01,-6.03,.24,.09,4.84,coal)
    box(s*.419,1.68,-6.05,.028,.55,4.41,ochre)
    box(s*.44,1.68,-7.341,.017,.23,1.32,coal)
    logo(s,-7.341,1.68,.451,1.17,.104,'T320   /   CHANNEL')
    # Step down from the existing portal bearings to the narrow bar.
    # Bring the rod eyes inward to the shorter clevises.
    hub(s*.583,1.72,-5.55,.153,.36,steel2)
    hub(s*.79,1.68,-3.55,.134,.764,steel2)
    hub(s*1.142,1.68,-3.55,.151,.044,rim)
    for at in (-6.48,-5.99):
        hub(s*.503,1.71,at,.125,.204,steel2)
    hub(s*.581,1.71,-5.99,.098,.078,ochre)
    hub(s*.626,1.71,-5.99,.046,.022,wear,8)
    for z in (-8.55,-3.55):
        hub(x,1.68,z,.42,.243,black,24)
        hub(s*.429,1.68,z,.342,.034,steel2)
        hub(s*.447,1.68,z,.225,.021,shadow)
        hub(s*.459,1.68,z,.113,.032,rim)
        for j in range(10):
            a=tau*j/10
            hub(s*.455,1.68+.278*sin(a),z+.278*cos(a),.029,.05,black,8)
    # Fixed side chains outline the full return, including the nose.
    # Transverse rakes pass inside the large outside picks.
    # Continuous inner race for guide rollers under the moving flights.
    box(x,1.68,-6.05,.17,.927,5,track)
    for z in (-8.55,-3.55):
        hub(x,1.68,z,.464,.168,track,32)
    for d in (-1,1):
        points=[(-8.55+(j+.5)*5/23,1.68+d*.406,0 if d==1 else tau/2) for j in range(23)]
        for j in range(7):
            a=(j+.5)*tau/14+(0 if d==1 else tau/2)
            points.append((-6.05+d*2.5+.406*sin(a),1.68+.406*cos(a),a))
        for j,(z,y,a) in enumerate(points):
            box(s*.328,y,z,.204,.074,.179,steel2 if j%2 else track,a)
            box(s*.447,y,z,.068,.10,.185,track,a)
            hub(s*.486,y,z,.035,.027,wear,8)
            # Staggered pointed tungsten inserts on angled holders.
            t=a-.47
            ox=s*.496
            base=(ox,y+.033*cos(a),z+.033*sin(a))
            root=V(base)
            axis=V((0,cos(t),sin(t)))
            box(ox,y+.068*cos(a),z+.068*sin(a),.044,.113,.102,steel2,t)
            tube(root+axis*.04,root+axis*.135,.022,coal,8)
            tube(root+axis*.135,root+axis*.188,.017,wear,8)
            tube(root+axis*.188,root+axis*.211,.014,white,7)
    for j in range(11):
        hub(s*.438,1.46,-3.98-j*.412,.027,.034,steel2,6)
    # Pinned trailing arch carries the clean-out shoe clear of the cutter.
    x=s*.58
    plate(x,.094,[(-6.58,1.59),(-6.29,1.59),(-6.80,2.78),(-7.07,2.78)],gold)
    hub(x,1.71,-6.48,.142,.15,steel2)
    hub(x+s*.09,1.71,-6.48,.076,.048,wear,10)
    rail(x,[(-6.86,2.73),(-5.99,1.71)],.047,steel2)
tube((-.61,2.73,-6.91),(.61,2.73,-6.91),.097,ochre)
# Rigid, arched crumber. It follows boom pitch and spans the back of the trench.
arch=[(-6.91,2.73),(-7.47,3.31),(-7.94,3.67),(-8.36,3.81),(-8.74,3.82),
      (-9.10,3.73),(-9.39,3.54),(-9.63,3.24),(-9.79,2.91),(-9.88,2.62)]
def arch_edge(i,offset):
    p=V(arch[i])
    tangent=(V(arch[min(i+1,len(arch)-1)])-V(arch[max(i-1,0)])).normalized()
    return tuple(p+offset*V((tangent.y,-tangent.x)))

for i in range(len(arch)-1):
    for low,high,width,color in [(-.076,.076,.231,gold),(-.11,-.076,.275,steel2),(.076,.093,.252,ochre)]:
        plate(0,width,[arch_edge(i,low),arch_edge(i+1,low),
                       arch_edge(i+1,high),arch_edge(i,high)],color)
hub(0,2.73,-6.91,.162,.49,steel2)
for s,k in sides:
    x=s*.179
    # Stiffener ends share actual pin bosses on the curved beam.
    hub(x,2.73,-6.91,.109,.171,ochre)
    hub(x,3.67,-7.94,.104,.172,steel2)
    hub(s*.272,3.67,-7.94,.054,.038,wear,8)
    rail(x,[(-6.91,2.73),(-7.675,3.098),(-7.94,3.67)],.045,coal)
    rail(x,[(-6.91,2.73),(-7.675,3.098)],.075,ochre)
    hub(x,3.098,-7.675,.086,.15,steel2)
    hub(s*.259,3.098,-7.675,.042,.025,wear)
# Backing ribs sit on the back of the trailing shoe. Follow its actual pitch.
shoe=vehicle['body'][1]['shape'][-1]
_,sy,sz=shoe['at']
tilt=shoe['rot_deg'][0]*tau/360
def shoe_point(h,d):
    return sz+h*sin(tilt)+d*cos(tilt),sy+h*cos(tilt)-d*sin(tilt)
box(*shoe['at'],*(2*v for v in shoe['box']),steel2,tilt)
z,y=shoe_point(-.163,.012)
box(0,y,z,.93,.064,.121,wear,tilt)
z,y=shoe_point(.097,.094)
hub(0,y,z,.078,.81,steel)
for x in (-.35,-.14,.14,.35):
    plate(x,.054,[shoe_point(-.107,.036),shoe_point(.144,.036),shoe_point(.108,.154)],ochre)
for x in (-.37,-.185,0,.185,.37):
    z,y=shoe_point(-.163,-.052)
    tube((x,y,z),(x,y,z-.021),.024,black,6)
box(*shapes[1]['at'],*(2*v for v in shapes[1]['box']),steel2)
box(0,1.303,-8.662,1,.066,.047,wear)
for x in (-.437,.437):
    hub(x,1.411,-8.635,.032,.113,black,8)
for j in range(20):
    box(0,1.98,-3.79-j*.237,.69,.092,.105,steel2)
part('bar',frames['bar'])

# Each transverse cutting flight is a separate driven body.
for i in range(1,5):
    runner,flight='runner'+str(i),'flight'+str(i)
    x,y,z=frames[runner]
    box(x,y,z,.09,.15,.22,coal)
    part(runner,frames[runner])
    _,h,z=frames[flight]
    # Open toward the tractor on the lower run. A shared back, bottom
    # and outer cheeks carry six replaceable cupped teeth.
    for section in vehicle['body'][1+2*i]['shape']:
        box(*section['at'],*(2*v for v in section['box']),steel2)
    for j in range(6):
        x=(j-2.5)*.154
        plate(x,.135,[(z-.014,h+.085),(z-.014,h-.092),(z+.074,h-.092),
                      (z+.074,h-.061),(z+.021,h-.042),(z+.005,h-.012),
                      (z+.005,h+.085)],wear)
        box(x,h+.052,z+.012,.04,.031,.014,track)
    part(flight,frames[flight])
# Nested sleeves retract with the paddle under the portal cross members.
sx,sy,sz=frames['shuttle']
# Split the block around the square rail to leave a through bore.
for sign in (-1,1):
    box(sx,sy,sz+sign*.157,.17,.18,.166,coal)
    box(sx,sy+sign*.072,sz,.17,.036,.148,steel2)
for z in (sz-.192,sz+.192):
    tube((sx,sy+.14,z),(sx,sy-.276,z),.055,steel2)
    tube((sx,sy-.276,z),(sx,sy-.246,z),.064,ochre)
part('shuttle',frames['shuttle'])
x,h,z=frames['sweep']
box(x,h,z,.094,.44,.51,gold)
box(x+.042,h-.181,z,.032,.059,.496,wear)
for j in (z-.192,z+.192):
    tube((x,h+.164,j),(x,h+.61,j),.033,wear)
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
    cylinder('lift_'+k,0,1,(s*1.36,3.42,-3.42),(s*.742,1.72,-5.55),2.20,1.81,.122)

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

# Fill light on the rear tool and the outfeed.
bpy.ops.object.light_add(type='AREA',location=(4.6,8.75,6.7))
lamp=bpy.context.object
lamp.data.energy=940
lamp.data.shape='DISK'
lamp.data.size=5
lamp.rotation_euler=(V((0,6.8,1.68))-lamp.location).to_track_quat('-Z','Y').to_euler()

finish(rig,'t320_rig.toml','t320.mesh','T320.jpg','sc_t320.jpg',
       (17.65,13.0,8.63),(0,3.84,1.86))
