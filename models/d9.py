"""Prairie D9. Authored in metres in the neutral pose, +X left, +Z forward."""
import sys
import bpy
from pathlib import Path
from math import sin, cos, atan2, tau, dist
from mathutils import Vector as V, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tracked import (X, faces, part, box, plate, hub, tube, logo, rail, prism, finish,
                     black, steel, steel2, coal, rim, window, white, red, orange, scene)

gold, sun, ochre, shadow = 'D2AA03','EFC809','AB8503','795A03'
track, wear, tread = '383738','A7A498','5C564F'
light = 'DAF5FF'
rig=[]
sides=[(1,'l'),(-1,'r')]
def line(points,r,c,n=10):
    for a,b in zip(points,points[1:]):
        tube(a,b,r,c,n)

def post(x,y,z,r,h,c,n=16):
    tube((x,y,z),(x,y+h,z),r,c,n)

def cap(x,y,z,r,w,c,n=16):
    tube((x,y,z-w/2),(x,y,z+w/2),r,c,n)

def chamfer(y,h,z,w,d,b,c):
    ring=[(-w/2+b,d/2),(w/2-b,d/2),(w/2,d/2-b),(w/2,-d/2+b),
          (w/2-b,-d/2),(-w/2+b,-d/2),(-w/2,-d/2+b),(-w/2,d/2-b)]
    prism(*[[V((x,y+a*h/2,z+t)) for x,t in ring] for a in [-1,1]],c)

def studs(x,y,z,r,size,count,c):
    for i in range(count):
        a=tau*i/count
        hub(x,y+r*cos(a),z+r*sin(a),size,size*1.2,c,6)

# Belly, bevelled track trucks, equalizer bar, saddle and rear drive cases.
plate(0,1.54,[(-2.33,1.44),(-2.25,.81),(-1.67,.459),(1.85,.459),
              (2.41,.88),(2.41,1.54),(.48,1.89),(-1.15,1.98)],ochre)
box(0,.494,0,1.53,.064,3.33,steel2)
box(0,1.42,-1.62,1.61,1.37,1.37,gold)
for s,_ in sides:
    x=1.125*s
    plate(x,.385,[(-1.78,.42),(-1.64,.745),(-.89,.94),(.26,.875),
                   (1.45,.67),(1.79,.53),(1.6,.374),(-1.57,.37)],ochre)
    plate(1.337*s,.072,[(-1.66,.39),(-1.57,.657),(-.83,.844),(.43,.796),
                       (1.56,.6),(1.68,.41)],gold)
    for j in range(4):
        z=(j-1.5)*.698
        plate(s*1.32,.11,[(z-.34,.39),(z-.21,.524),(z+.21,.524),(z+.34,.39),
                           (z+.25,.311),(z-.25,.311)],shadow)
        hub(s*1.4,.51,z,.092,.069,ochre)
        hub(s*1.445,.51,z,.055,.03,steel2)
    for z in (-1.43,-.98,-.68,.16,.67,1.12):
        hub(1.384*s,.604,z,.032,.022,shadow,6)
    hub(s*.89,1.675,-1.03,.335,.49,ochre,28)
    hub(s*1.36,1.675,-1.03,.266,.16,gold,32)
    hub(s*1.46,1.675,-1.03,.215,.065,sun,32)
    hub(s*1.5,1.675,-1.03,.114,.027,ochre,24)
    studs(s*1.509,1.675,-1.03,.177,.018,12,steel2)
    hub(s*1.42,.73,-.6,.171,.36,ochre)
    # Front saddle cheeks and two projecting radiator trunnions.
    plate(s*.805,.15,[(1.05,1.45),(1.55,1.09),(2.4,.95),(2.515,1.21),
                       (2.515,2.405),(2.296,2.62),(1.89,2.63)],gold)
    hub(s*.91,2.29,2.35,.198,.36,ochre)
    hub(s*1.113,2.29,2.35,.116,.09,sun)
    for j in range(4):
        hub(s*.9,1.57+.16*j,2.339,.022,.05,steel2,6)

# Long tapered hood, service doors, fine louvres and recessed radiator.
plate(0,1.55,[(.02,1.5),(2.415,1.2),(2.415,2.50),(2.27,2.62),
              (.49,2.772),(.02,2.772)],gold)
plate(0,1.598,[(.08,2.76),(2.28,2.60),(2.22,2.678),(.41,2.855),(.08,2.855)],sun)
box(0,1.85,2.44,1.49,1.33,.106,black)
for i in range(23):
    box(0,1.256+i*.053,2.502,1.412,.017,.032,steel2,.31)
for x in [-.68,-.353,0,.353,.68]:
    box(x,1.83,2.52,.036,1.25,.02,coal)
for y in [1.157,2.495]:
    box(0,y,2.518,1.628,.08,.12,gold)
box(0,2.247,2.548,.741,.173,.034,coal)
first=len(faces[white])
logo(1,0,2.245,2.568,.62,.105,'PRAIRIE')
for tri in faces[white][first:]:
    for v in tri: v.x,v.z=-v.z,v.x
for s,_ in sides:
    x=s*.794
    for z,w in [(1.574,.617),(.835,.792),(.237,.342)]:
        box(x,2.17,z,.062,.91,w,shadow)
        box(s*.831,2.17,z,.018,.886,w-.021,gold)
        box(s*.854,2.004,z+w*.34,.032,.063,.109,black)
        box(s*.873,2.004,z+w*.34,.017,.022,.067,rim)
    for z,w in [(1.61,.388),(.839,.59)]:
        box(s*.85,2.308,z,.018,.364,w,coal)
        for j in range(9):
            box(s*.865,2.144+j*.04,z,.022,.012,w,steel2)
    box(s*.859,1.846,1.04,.045,.185,1.57,coal)
    box(s*.884,1.758,1.04,.015,.011,1.57,white)
    logo(s,1.61,1.852,.885,.374,.138,'D9')
    for z in [.269,.65,1.382,1.687]:
        box(s*.863,2.564,z,.028,.032,.105,ochre)
    rail(s*.807,[(.225,2.793),(.225,2.99),(.32,3.055),
                  (.672,3.055),(.752,2.985),(.752,2.75)],.022,coal)

# C18 exhaust, rain lip and intake with separate cyclonic precleaner.
for x,z in [(-.42,1.28),(.43,.98)]:
    post(x,2.69,z,.206,.16,coal)
    post(x,2.85,z,.167,.20,steel2)
    if x<0:
        post(x,3.04,z,.11,.617,black,22)
        for h in (3.07,3.49): post(x,h,z,.119,.031,steel)
        tube((x,3.613,z),(x,3.765,z-.154),.109,coal,20)
        tube((x,3.745,z-.134),(x,3.772,z-.161),.091,black,20)
    else:
        post(x,3.03,z,.119,.27,black)
        post(x,3.282,z,.191,.19,steel2)
        for h in (3.29,3.429,3.477): post(x,h,z,.211,.026,black)
        post(x,3.504,z,.159,.04,coal)
# Rear fuel saddle, inspection strips, mudguards and serrated access steps.
chamfer(2.029,.78,-1.927,2.044,.866,.095,gold)
chamfer(2.438,.084,-1.927,2.094,.886,.095,sun)
post(.667,2.479,-2.028,.116,.062,coal)
box(0,2.089,-2.368,1.742,.485,.045,coal)
for i in range(7): box(0,1.886+.06*i,-2.396,1.602,.021,.025,steel2)
for s,_ in sides:
    box(s*.889,2.336,-.68,.77,.168,1.994,gold)
    box(s*.934,2.437,-.68,.677,.045,1.932,steel2)
    box(s*1.141,2.315,-.674,.294,.101,1.994,sun)
    for i in range(8):
        box(s*1.132,2.468,.152-.204*i,.253,.026,.04,rim)
    for i in range(3):
        box(s*1.146,2.258-i*.24,.441+.456*i,.51,.071,.373,ochre)
        for j in range(4):
            box(s*1.151,2.301-i*.24,.313+.456*i+.082*j,.46,.018,.031,steel2)
    rail(s*1.338,[(-1.491,2.3),(-1.491,3.329),(-1.413,3.406),(-.994,3.406),
                  (-.925,3.329),(-.925,2.345)],.026,black)
    rail(s*1.338,[(.175,2.355),(.175,3.269),(.241,3.338),
                  (.344,3.322),(1.388,2.649),(1.388,1.766)],.026,black)
    rail(s*1.338,[(.175,2.807),(1.388,2.187)],.019,coal)
    rail(s*1.338,[(-1.491,2.904),(-.925,2.904)],.019,coal)
    for z in [-1.49,-.928,.175]:
        tube((s*1.19,2.361,z),(s*1.339,2.361,z),.047,ochre)
    box(s*.747,2.325,-2.399,.234,.114,.055,black)
    box(s*.747,2.325,-2.434,.176,.085,.02,red)
    # Two feet transfer the counterweight load to the rear saddle.
    plate(s*.69,.211,[(-2.10,.98),(-2.10,1.54),(-2.54,1.58),(-2.54,1.04)],steel2)

# Cast ballast with bevelled lower corners, a stepped top and a rear draw pin.
chamfer(1.289,.566,-2.68,2.21,.666,.124,gold)
chamfer(1.603,.064,-2.68,2.16,.635,.134,sun)
chamfer(.977,.064,-2.66,2.04,.54,.138,ochre)
box(0,1.19,-3.016,1.856,.062,.012,ochre)
for s,_ in sides:
    for x in (.34,.876):
        for y in (1.079,1.482):
            cap(s*x,y,-3.022,.053,.021,ochre,12)
            cap(s*x,y,-3.044,.034,.036,steel2,6)
    # Recessed steps and contrasting corner reflectors.
    box(s*.617,1.322,-3.022,.391,.152,.029,coal)
    box(s*.617,1.274,-3.043,.353,.034,.057,steel2)
    box(s*.617,1.484,-3.026,.277,.041,.024,red)
    box(s*1.107,1.297,-2.68,.013,.166,.305,black)
    logo(s,-2.68,1.30,1.116,.227,.103,'D9')
    for j in range(4):
        box(s*.631,1.642,-2.528-j*.091,.452,.016,.045,steel2)
    for y in (1.12,1.406):
        box(s*.137,y,-3.034,.073,.135,.148,ochre)
for y in (1.175,1.345):
    chamfer(y,.056,-3.08,.323,.244,.043,steel2)
post(0,1.106,-3.11,.046,.317,steel,12)
post(0,1.417,-3.11,.059,.035,wear,12)

# ROPS, chamfered corner glass and split doors.
chamfer(2.592,.345,-.632,1.789,1.557,.119,gold)
chamfer(3.307,1.194,-.651,1.741,1.475,.163,black)
chamfer(3.331,1.064,-.651,1.754,1.491,.16,window)
chamfer(3.915,.141,-.657,2.027,1.754,.128,coal)
chamfer(3.991,.018,-.657,1.952,1.675,.12,steel2)
for s,_ in sides:
    for z in [-1.231,-.067,-.873]:
        box(s*.889,3.325,z,.06,1.16,.062,coal)
    for z in [.098,-1.401]:
        box(s*.711,3.325,z,.065,1.16,.048,black)
    box(s*.892,3.86,-.567,.047,.137,1.242,coal)
    box(s*.89,2.969,-.65,.056,.044,1.174,black)
    box(s*.919,2.837,-.748,.021,.062,.152,black)
    box(s*.937,2.838,-.744,.022,.021,.108,rim)
    box(s*.86,3.171,-1.446,.228,1.512,.189,gold)
    plate(s*.871,.242,[(-1.557,3.791),(-1.55,3.99),(-1.16,3.99),(-1.16,3.904)],sun)
    box(s*.848,3.89,-1.043,.275,.162,.784,gold)
    for z in [.219,-1.529]:
        box(s*.83,3.809,z,.291,.18,.162,black)
        box(s*.83,3.813,z+(.089 if z>0 else -.089),.23,.123,.033,light)
        for j in range(3): box(s*.83+j*.061-.061,3.81,z+(.107 if z>0 else -.107),.009,.11,.01,rim)
    line([(s*.864,3.764,-.041),(s*1.219,3.764,.111),(s*1.238,3.465,.111)],.018,black)
    box(s*1.229,3.511,.101,.162,.319,.069,coal)
    box(s*1.229,3.511,.062,.123,.271,.018,rim)
    line([(s*.749,2.775,.112),(s*.525,3.379,.112),(s*.321,3.459,.112)],.012,black)
    tube((s*.137,3.519,.118),(s*.546,3.386,.118),.017,black)
    # Grab handles on the tank and overlapping hose guards at the final drive.
    rail(s*.892,[(-1.803,2.466),(-1.803,2.582),(-2.222,2.582),(-2.222,2.466)],.021,black)
    box(s*1.03,2.052,-1.945,.021,.491,.637,ochre)
    box(s*1.049,2.052,-1.945,.022,.459,.606,gold)
    for j in range(5):
        box(s*1.071,2.014+.055*j,-1.952,.027,.023,.412,coal)
    box(s*.979,3.196,-1.443,.017,.42,.172,coal)
    logo(s,-1.442,3.195,.993,.139,.104,'D9')
line([(-.389,2.79,-1.437),(-.063,3.377,-1.437),(.282,3.523,-1.437)],.016,black)
box(0,3.87,-1.482,1.887,.221,.191,gold)
box(0,3.907,.193,1.235,.115,.068,black)
for i in range(9): box(.124*(i-4),3.91,.232,.098,.074,.017,light)
post(.707,4,-1.165,.09,.053,black)
post(.707,4.053,-1.165,.069,.119,orange)
post(-.814,3.966,-1.279,.014,.414,black,8)
part('tractor')

# C-frame with replaceable trunnion covers, narrowed for blade angling.
for s,_ in sides:
    plate(s*1.630,.237,[(-.612,.54),(-.746,.701),(-.631,.91),
                        (2.5,.81),(2.627,.525),(1.971,.471)],gold)
    for r,w,x,c in [(.206,.097,1.734,ochre),(.162,.048,1.792,gold),(.096,.04,1.820,steel2)]:
        hub(s*x,.73,-.6,r,w,c)
    studs(s*1.821,.73,-.6,.129,.021,8,steel)
    box(s*1.757,.639,1.007,.021,.078,2.811,ochre)
    box(s*1.744,.746,.688,.024,.26,.91,black)
    logo(s,.718,.756,1.761,.596,.115,'PRAIRIE')
    tube((s*1.626,.695,2.441),(s*.287,.856,3.112),.186,gold,8)
    tube((s*1.636,.595,2.413),(s*.267,.836,3.066),.094,ochre)
    hub(s*1.003,.783,2.75,.119,.214,ochre)
    post(s*1.558,.897,1.827,.085,.112,steel2)
box(0,.74,2.633,3.164,.312,.281,gold)
cap(0,.92,3.212,.236,.366,ochre)
part('push',(0,.73,-.6))

# Keep the full knife on the straight physical edge at z=4.02. Blend
# the side return into the mouldboard above the replaceable segments.
curve=[(0,0),(.243,-.149),(.535,-.279),(.832,-.353),(1.139,-.349),
       (1.435,-.28),(1.709,-.154),(1.934,.018)]
def sheet(x1,x2,d1,d2,y1,z1,y2,z2,t,c):
    prism(*[
            [V((x,.16+y,4.02+d*min(1,max(0,(y-.243)/.589))+z+off)) for x,d,y,z in
             [(x1,d1,y1,z1),(x2,d2,y1,z1),(x2,d2,y2,z2),(x1,d1,y2,z2)]]
            for off in (0,-t)],c)
for x1,x2,d1,d2 in [(-2.188,-1.525,.258,0),(-1.525,1.525,0,0),(1.525,2.188,0,.258)]:
    for a,b in zip(curve,curve[1:]):
        sheet(x1,x2,d1,d2,*a,*b,.081,gold)
    sheet(x1,x2,d1,d2,1.87,-.037,1.945,.033,.158,sun)
    n=4 if d1==d2 else 1
    for i in range(n):
        f,g=i/n,(i+1)/n
        sheet(x1+(x2-x1)*f+.006,x1+(x2-x1)*g-.006,d1+(d2-d1)*f,d1+(d2-d1)*g,
              0,0,.234,-.109,.047,wear if n>1 else steel)
        for k in range(4):
            u=(i+(k+.5)/4)/n
            cap(x1+(x2-x1)*u,.294,3.967,.026,.042,steel2,6)
for s,_ in sides:
    plate(2.155*s,.073,[(3.905,.207),(4.007,.195),(4.525,.63),
                         (4.525,1.88),(4.284,2.094),(3.78,1.318),(3.70,.692)],ochre)
    plate(2.178*s,.041,[(4.001,.21),(4.538,.63),(4.538,.84),(4.315,.712)],steel)
    for j in range(3):
        hub(s*2.206,.666+j*.408,4.42,.039,.024,steel,6)
    for x in [.375,.816,1.272,1.491]:
        # End the gussets above the replaceable wear strip. Taper the
        # heel clear of the ground as the cutting edge pitches forward.
        for (y1,d1),(y2,d2) in zip(curve[1:],curve[2:]):
            plate(s*x,.072,[(3.947+d1,.16+y1),(3.947+d2,.16+y2),
                            (3.406,.16+y2),(3.69 if y1==.243 else 3.406,.16+y1)],ochre)
    for x,y in [(1.337,.802),(.762,1.611)]:
        hub(s*x,y,3.407,.142,.226,gold)
        hub(s*x,y,3.407,.083,.259,steel2)
    # Spill guard and upper hand holes.
    for k in range(5):
        box(s*(.123+.269*k),2.196,3.999,.061,.224,.099,ochre)
    for x in [.45,1.12,1.49]:
        for y in [.713,1.524]: cap(s*x,y,3.377,.038,.052,steel2,6)
box(0,2.301,3.999,2.688,.069,.121,gold)
for y in [.718,1.524]: box(0,y,3.517,3.216,.244,.253,gold)
cap(0,.92,3.391,.302,.245,shadow)
part('blade',(0,.16,4.02))

# Cylinder pairs follow both actual pin positions on the articulated bodies.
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
    cylinder('lift_'+k,0,1,(s*1.003,2.29,2.35),(s*1.003,.783,2.75),.37,1.92,.124,1.599)
    cylinder('brace_'+k,1,2,(s*1.585,.843,.171),(s*1.337,.802,3.407),1.994,1.858,.101)
    cylinder('tilt_'+k,1,2,(s*1.558,.927,1.827),(s*.762,1.611,3.407),1.261,1.223,.089)

# Common external tangents around the elevated sprocket and both idlers.
# Build the stationary mesh from toe to heel along the ground.
R=.393
centres=[(1.735,.503),(-1.735,.503),(-1.03,1.675)]
path=[]
for i,(z,y) in enumerate(centres):
    a,b=centres[i-1],centres[(i+1)%3]
    start=atan2(z-a[0],a[1]-y)
    end=atan2(b[0]-z,y-b[1])
    sweep=(start-end)%tau
    steps=round(sweep*6)
    for j in range(steps+1):
        angle=start-sweep*j/steps
        path.append((z+R*cos(angle),y+R*sin(angle)))
edges=list(zip(path,path[1:]+path[:1]))
length=sum(dist(a,b) for a,b in edges)
# Dirt Town samples phase minus signed belt travel, so the rig must
# progress forward on the ground. Keep the seam and mirror each shoe's
# phase to preserve its bind position and outward-facing grouser.
rig_path=path[:1]+path[:0:-1]
rig.insert(0,'[path]\npoints = ['+', '.join(f'[{z:.6f},{y:.6f}]' for z,y in rig_path)+']\n')
for s,k in sides:
    x=s*1.125
    for i in range(43):
        name=f'{k}_shoe{i}'
        phase=(i+.5)*length/43
        remain=phase
        for a,b in edges:
            span=dist(a,b)
            if remain<span: break
            remain-=span
        z,y=[p+remain/span*(q-p) for p,q in zip(a,b)]
        angle=atan2(b[1]-a[1],a[0]-b[0])
        def pad(dx,h,t,w,depth,d,c):
            box(x+dx,y+h*cos(angle)-t*sin(angle),z+h*sin(angle)+t*cos(angle),
                w,depth,d,c,angle)
        pad(0,0,0,.710,.052,.227,tread)
        pad(0,-.064,.031,.704,.076,.041,track)
        pad(0,-.105,.031,.707,.01,.042,wear)
        for side in (-1,1):
            pad(side*.117,.059,0,.064,.072,.204,track)
            for u in [-.059,.074]:
                pad(side*.119,-.034,u,.047,.017,.031,steel2)
        hub(x,y+.068*cos(angle)-.101*sin(angle),z+.068*sin(angle)+.101*cos(angle),
            .033,.331,steel,8)
        part(name,(x,y,z),basis=Matrix.Rotation(angle,3,'X'))
        rig.append(f'[[track]]\nnode = "{name}"\nside = {s}\nphase_m = {length-phase:.6f}\n')
    for i,(z,y) in enumerate(centres+[((j-3.5)*.349,.307) for j in range(8)]):
        name=f'{k}_wheel{i}'
        r=.344 if i<3 else .149
        hub(x,y,z,r,.358,track,24)
        hub(s*1.327,y,z,r*.86,.069,steel2,22)
        if i<2:
            hub(s*1.374,y,z,.249,.041,shadow)
            hub(s*1.399,y,z,.124,.063,gold)
            hub(s*1.439,y,z,.066,.046,steel2)
            studs(s*1.434,y,z,.098,.014,8,steel)
        elif i==2:
            for j in range(10):
                a=tau*j/10
                box(x,y+.36*cos(a),z+.36*sin(a),.177,.084,.099,steel,a)
            studs(s*1.372,y,z,.289,.025,12,rim)
        else:
            hub(s*1.363,y,z,.074,.07,ochre,14)
            hub(s*1.409,y,z,.048,.038,steel2,10)
        part(name,(x,y,z))
        rig.append(f'[[wheel]]\nnode = "{name}"\nside = {s}\nradius_m = {r}\n')

# Cab-only nodes. Keep the sightline through the centre clear above the hood.
# The dials and hand controls pivot in their own coordinates on the tractor.
box(.174,3.306,.031,.21,.18,.076,coal)
cap(.174,3.310,-.013,.081,.016,steel,32)
cap(.174,3.310,-.025,.074,.010,black,32)
for i in range(21):
    a=tau*(i/30-1/3)
    x,y=.174-.061*sin(a),3.310+.061*cos(a)
    cap(x,y,-.032,.004 if i%5==0 else .002,.003,red if i>=18 else white,8)
for s,_ in sides:
    box(s*.264,2.982,-.151,.147,.431,.275,steel2)
    box(s*.264,3.193,-.151,.161,.04,.288,coal)
    post(s*.264,3.214,-.134,.056,.031,black)
box(0,2.764,-.22,.95,.026,.58,steel2)
part('desk',(0,2.764,0),0)
for s,key in [(1,'drive_stick'),(-1,'blade_stick')]:
    x=s*.264
    post(x,3.233,-.134,.016,.086,rim)
    post(x,3.314,-.134,.029,.081,black,12)
    post(x,3.395,-.134,.024,.009,sun if s<0 else orange,12)
    part(key,(x,3.233,-.134),0)
tube((-.105,2.78,-.118),(-.105,2.892,-.058),.015,steel)
box(-.105,2.906,-.061,.112,.069,.027,black)
for i in (-1,0,1):
    box(-.105,2.906+.018*i,-.077,.096,.006,.006,rim)
part('foot_brake',(-.105,2.78,-.118),0)
box(.174,3.336,-.037,.005,.056,.005,orange)
cap(.174,3.310,-.041,.009,.007,rim,12)
part('tach',(.174,3.310,-.037),0)

finish(rig,'d9_rig.toml','d9.mesh','D9.jpg','sc_d9.jpg',(11.2,-12.2,6.38),(0,-.63,1.56))
cam=scene.camera
cam.location=(-11.4,9.84,5.91)
cam.rotation_euler=(V((0,-.2,1.73))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_percentage=100
scene.render.filepath=str(Path('build/models/D9-rear.jpg').resolve())
bpy.ops.render.render(write_still=True)
