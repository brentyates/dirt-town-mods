"""Original Prairie Dig B410 geometry. Run in Blender from the checkout root."""
from pathlib import Path
import sys
import tomllib
from math import atan2, cos, hypot, radians, sin, tau
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tracked as geom
from tracked import (V,Matrix,X,Y,Z,scene,bpy,box,plate,hub,tube,part,logo,finish,out,
                     trim,rim,steel,steel2,black,coal,red,window,orange,white)

data=tomllib.loads(Path('src/sc_b410/b410.toml').read_text())
bodies={b['name']:b for b in data['body']}
frames=list(bodies)
pin={key:V(b.get('origin',[0,0,0])) for key,b in bodies.items()}
rig=[]
ends={}
sides=(-1,1)
gold,sun,bronze='EFA620','FFBE2F','AB6A1E'
rubber,tread,ink,glass,chrome='191D20','24292E','202930','203747','D0DADE'

def link(x,p,q,width,height,color):
    z,y=p
    u,v=q
    box(x,(y+v)/2,(z+u)/2,width,height,hypot(u-z,v-y),color,-atan2(v-y,u-z))

def post(x,z,a,b,r,c,n=12):
    tube((x,a,z),(x,b,z),r,c,n)

def shaft(x,y,z,r,d):
    hub(x,y,z,r,d,bronze)
    hub(x,y,z,r*.74,d+.022,coal)
    hub(x,y,z,r*.44,d+.045,trim,10)

def frame(key):
    part(key,pin[key])

def decal(s,z,y,x,w,h,caption):
    box(x*s,y,z,.017,h+.083,w+.106,ink)
    logo(s,z,y,x+.011,w,h,caption)

# Full-length box spine, oscillating front axle and differential housings.
box(0,.743,.09,1.03,.559,3.60,coal)
box(0,1.063,-.32,1.35,.276,2.53,gold)
box(0,.717,1.96,1.09,.316,.239,ink)
box(0,.92,-1.78,1.68,.361,.29,steel2)
box(0,1.053,-1.993,.49,.38,.304,bronze)
post(0,-2.1,.85,1.317,.135,steel)
for axle in data['axle']:
    z=axle['z']
    hub(0,.62,z,.114,1.917,steel2)
    hub(0,.62,z,.202,.425,ink)
    for s in sides:
        hub(s*.642,.62,z,.155,.174,steel)
        post(s*.659,z,.48,.776,.05,coal)
        tube((s*.373,.697,z-.30),(s*.663,.66,z-.18),.041,rim)

# Longitudinal loft with sloping shoulders and a recessed radiator surround.
def bonnet(w,h,z):
    return [V((x,y,z)) for x,y in [(-w,1.016),(w,1.016),(w,h-.132),
            (w-.074,h-.037),(w-.144,h),(-w+.144,h),(-w+.074,h-.037),(-w,h-.132)]]
stations=[(.513,1.853,.324),(.553,1.878,.652),(.513,1.756,1.566),(.448,1.616,1.918),(.409,1.487,2.017)]
for a,b in zip(stations,stations[1:]):
    geom.prism(bonnet(*a),bonnet(*b),gold)
link(0,(.646,1.879),(1.57,1.757),.512,.018,sun)
for x in (-.288,.288):
    link(x,(.661,1.878),(1.57,1.76),.029,.034,bronze)
    for j in range(10):box(x*.612,1.893-.0092*j,.779+.068*j,.208,.018,.034,ink,.132)
box(0,1.247,2.022,.794,.486,.054,ink)
for i in range(10):box(0,1.047+.044*i,2.054,.733,.015,.029,steel)
for x in (-.385,.385):post(x,2.052,1.003,1.486,.022,black)
box(0,1.304,2.078,.184,.125,.023,coal)
box(0,1.304,2.096,.143,.067,.021,sun)
for i in range(6):box(0,.627+.038*i,2.085,.674,.018,.021,steel)
for s in sides:
    x=s*.52
    for j in range(8):box(x,1.49,1.098+.082*j,.023,.228-.012*j,.042,coal,-.21)
    box(x,1.29,1.424,.028,.078,.85,bronze)
    box(s*.474,.739,2.078,.112,.179,.149,gold)
    hub(s*.474,.732,2.108,.043,.16,steel,10)
    for j in range(3):hub(s*.553,.677+.065*j,2.02,.018,.016,rim,6)
    # Loader towers and service panels.
    plate(s*.618,.214,[(.15,1.04),(.166,1.586),(.287,1.812),(.46,1.812),(.78,1.042)],gold)
    box(s*.685,1.015,.194,.159,.379,.53,ink)
    box(s*.747,.88,-.076,.19,.41,.536,steel2)
    for j in range(3):
        box(s*(.952-.065*j),.472+.225*j,-.006,.277,.067,.617,steel)
        for k in range(7):
            box(s*(.952-.065*j),.51+.225*j,-.253+.082*k,.22,.019,.035,trim)
    # Rear fender, rubber apron and combination lamp.
    plate(s*.902,.499,[(-1.704,.931),(-1.652,1.266),(-1.465,1.421),
          (-.643,1.421),(-.422,1.267),(-.405,1.108),(-.713,1.307),
          (-1.411,1.307),(-1.58,1.215),(-1.622,.931)],gold)
    box(s*.925,.80,-1.681,.431,.535,.037,rubber)
    box(s*.93,1.232,-1.677,.334,.158,.087,coal)
    box(s*.865,1.234,-1.73,.167,.105,.037,red)
    box(s*1.013,1.234,-1.73,.094,.105,.037,orange)
    for i in range(14):
        a,b=[radians(12+(k/14)*155) for k in (i,i+1)]
        link(s*1.145,(-1.02+.694*cos(a),.62+.694*sin(a)),
             (-1.02+.694*cos(b),.62+.694*sin(b)),.033,.059,ink)
    # Rear leg pins and folded hydraulic manifold.
    hub(s*.829,.94,-1.81,.123,.202,bronze)
    box(s*.54,1.274,-1.54,.233,.336,.297,coal)
    box(s*.548,1.191,-1.837,.121,.223,.239,steel2)
    for j in range(3):
        tube((s*(.45+.067*j),1.43,-1.591),(s*(.45+.067*j),1.205,-1.938),.021,steel)

# A low wraparound cowl, faceted glazing and tapered corner posts.
def section(w,front,back,y,corner):
    return [V((x,y,z)) for x,z in [(w-corner,front),(w,front-corner),
             (w,back+corner),(w-corner,back),(-w+corner,back),
             (-w,back+corner),(-w,front-corner),(-w+corner,front)]]

def tier(a,b,c):
    geom.prism(section(*a),section(*b),c)

tier((.725,.32,-1.28,1.169,.14),(.816,.398,-1.338,1.427,.163),ink)
tier((.816,.398,-1.338,1.427,.163),(.823,.394,-1.336,1.488,.154),bronze)
bottom=section(.783,.362,-1.286,1.48,.172)
waist=section(.826,.423,-1.322,1.941,.184)
top=section(.748,.204,-1.184,2.901,.171)
geom.prism(bottom,waist,glass)
geom.prism(waist,top,window)
for j in range(8):
    for ring,nxt in [(bottom,waist),(waist,top)]:
        tube(ring[j],nxt[j],.041 if j%4<2 else .046,ink,8)
    for points,r in [(bottom,.058),(waist,.022),(top,.055)]:
        tube(points[j-1],points[j],r,black,8)
for j in (1,3,5,7):
    for a,b in [(bottom,waist),(waist,top)]:
        tube((a[j]+a[j-1])/2,(b[j]+b[j-1])/2,.016,ink,8)
# Overhanging roof cap with rounded corners, gutter and inset condenser.
tier((.816,.332,-1.352,2.865,.21),(.877,.394,-1.384,2.985,.233),ink)
tier((.877,.394,-1.384,2.985,.233),(.882,.399,-1.389,3.015,.233),black)
tier((.872,.389,-1.379,3.015,.231),(.806,.326,-1.311,3.085,.195),gold)
tier((.59,-.064,-1.141,3.084,.108),(.54,-.113,-1.091,3.154,.113),steel2)
for j in range(9):box(0,3.155,-.958+.084*j,.851,.023,.052,black)
for s in sides:
    # Door frame, service step, latch, external handrail and rubber seals.
    x=.822*s
    tube((s*.785,1.493,-.749),(x,1.942,-.768),.044,ink)
    tube((x,1.942,-.768),(s*.753,2.915,-.81),.039,ink)
    tube((s*.796,1.506,-.69),(s*.836,1.958,-.706),.016,trim,8)
    tube((s*.836,1.958,-.706),(s*.769,2.909,-.747),.014,trim,8)
    tube((s*.812,2.112,-1.113),(s*.812,2.112,-.804),.021,coal)
    for y in (1.766,2.344,2.741):
        px=s*(.818-abs(y-1.941)*.066)
        box(px,y,-.789,.074,.115,.053,steel2)
        post(px,-.789,y-.052,y+.052,.031,black)
    box(s*.836,1.928,-.56,.055,.115,.212,black)
    box(s*.872,1.946,-.564,.029,.042,.157,trim)
    hub(s*.871,1.903,-.616,.018,.035,rim,10)
    tube((s*.911,1.474,.11),(s*.908,2.159,.152),.025,coal)
    tube((s*.908,2.159,.152),(s*.84,2.257,.149),.025,coal)
    hub(s*.855,1.474,.11,.023,.156,coal)
    # Thin convex mirror shells and bent mounting arms.
    for y in (2.49,2.732):
        tube((s*.736,y,.102),(s*.973,y+.057,.34),.017,coal)
        tube((s*.973,y+.057,.34),(s*1.102,y+.03,.354),.022,ink)
    plate(s*1.097,.173,[(.315,2.316),(.393,2.359),(.407,2.682),
                          (.38,2.777),(.301,2.785),(.289,2.361)],ink)
    box(s*1.097,2.584,.287,.153,.318,.023,chrome,-.026)
    box(s*1.097,2.384,.286,.15,.064,.027,rim)
    # Twin sealed beams and amber side flashers.
    for z,sign in ((.368,1),(-1.362,-1)):
        x=s*.491
        box(x,2.93,z,.292,.155,.133,black)
        for j in sides:
            a=x+j*.065
            for i,r,c in ((.061,.061,steel),(.076,.051,chrome),(.086,.04,'FAF2DB')):
                tube((a,2.93,z+sign*i),(a,2.93,z+sign*(i+.018)),r,c,14)
        tube((s*.671,2.959,z-.09*sign),(s*.732,2.959,z-.052*sign),.048,orange)
    for y in (1.362,1.497):box(s*.645,y,-1.332,.165,.084,.209,steel2)
    for j in range(3):box(s*.801,1.341,-.975+j*.117,.034,.093,.061,steel)
    box(s*.829,1.565,-.236,.023,.176,.561,black)
    logo(s,-.236,1.565,.847,.454,.078,'PRAIRIE')
# Suspended seat, headrest, console and pilot sticks.
box(0,1.722,-.58,.553,.14,.48,rubber)
box(0,2.013,-.804,.543,.52,.106,coal)
box(0,2.331,-.824,.322,.171,.121,ink)
post(0,-.58,1.43,1.671,.105,steel)
tube((0,1.50,.16),(0,1.977,-.026),.039,steel2)
for s in sides:
    box(s*.368,1.85,-.499,.145,.164,.464,ink)
    tube((s*.387,1.903,-.383),(s*.354,2.12,-.322),.024,black)
    post(s*.354,-.322,2.062,2.149,.039,coal)
post(.427,.677,1.74,2.722,.059,black)
post(.427,.677,1.80,2.40,.086,steel)
for j in range(9):post(.427,.677,1.837+j*.06,1.851+j*.06,.089,steel2)
tube((.427,2.717,.677),(.427,2.824,.584),.06,black)
post(.54,-.93,3.04,3.164,.105,coal)
post(.54,-.93,3.16,3.287,.081,orange,16)
post(.54,-.93,3.276,3.292,.073,'FFD074')
for z,sign in ((.25,1),(-1.202,-1)):
    tube((.484,2.823,z),(.061,2.184,z+.151*sign),.015,coal)
    tube((-.37,2.208,z+.143*sign),(.407,2.146,z+.154*sign),.019,black)
frame('tractor')
# Loader pair. A forged knee above each front wheel joins the cross tube.
for s in sides:
    x=.67*s
    plate(x,.173,[(.29,1.61),(.31,1.822),(.77,1.844),(1.757,1.682),
                 (2.49,.608),(2.356,.47),(1.587,1.447),(.809,1.521)],gold)
    link(x,(.76,1.819),(1.73,1.664),.18,.031,sun)
    link(x,(1.682,1.562),(2.38,.626),.18,.048,bronze)
    decal(s,.697,1.67,.762,.392,.084,'B410')
    # Service hard lines and swivel fittings on both lift arms.
    for i in range(2):
        line=[(.394,1.548+i*.043),(.823,1.483+i*.043),(1.483,1.402+i*.043),
              (1.712,1.264+i*.043),(2.229,.613+i*.043),(2.378,.548+i*.043)]
        geom.rail(.768*s,line,.013,coal if i else steel)
    for z,y in ((.818,1.506),(1.383,1.433),(1.732,1.292)):
        box(.773*s,y,z,.045,.123,.036,rim)
    for z,y in ((1.772,1.419),(2.303,.691)):
        hub(s*.768,y,z,.041,.035,steel2,8)
    shaft(x,1.71,.37,.118,.215)
    shaft(x,1.56,1.676,.092,.209)
    shaft(x,.55,2.43,.098,.198)
    box(x,1.683,1.524,.118,.188,.203,gold)
    box(s*.754,1.812,1.007,.186,.221,.123,gold)
    shaft(s*.761,1.905,1.007,.074,.212)
hub(0,1.035,2.124,.081,1.377,ink)
hub(0,1.657,1.736,.085,1.39,gold)
frame('loader')

# Both bucket interiors use the same plates as the grain contact shells.
def bucket(key,half,z,y,num,step):
    front=key=='scoop'
    for sh,c in zip(bodies[key]['shape'][:3],(steel2,steel2,steel)):
        box(*sh['at'],*(2*d for d in sh['box']),c,radians(sh.get('rot_deg',[0])[0]))
    bx,by,bz=pin[key]
    box(0,y+.032,z-.059,2*half+.015,.065,.139,trim)
    for j in range(num):
        x=(j-(num-1)/2)*step
        plate(x,.112 if front else .083,[(z-.189,y+.006),(z-.135,y+.089),(z+.043,y+.031),(z+.043,y)],steel)
        box(x,y+.096,z-.126,.04,.027,.043,rim)
        if not front:
            plate(x,.069,[(z-.098,y+.014),(z-.081,y+.094),(z+.114,y+.025),(z+.114,y)],trim)
    for s in sides:
        sx=half*s
        if front:
            outline=[(2.406,.212),(2.531,1.178),(2.728,1.115),(3.404,.236)]
            hub(s*.66,.55,2.38,.076,.27,ink)
            box(s*.724,.722,2.323,.131,.651,.128,steel2)
            link(s*.724,(2.32,.52),(2.446,1.143),.134,.135,steel2)
            shaft(s*.753,.93,2.345,.07,.219)
        else:
            outline=[(-3.344,.966),(-3.349,1.531),(-3.05,1.405),(-2.461,.902)]
            plate(s*.125,.061,[(-3.576,1.474),(-3.259,1.566),(-3.165,1.254),(-3.394,1.188)],steel2)
            shaft(.125*s,1.39,-3.25,.087,.115)
        plate(s*(half-.032),.067,outline,steel2)
        link(s*(half-.027),outline[2],outline[3],.086,.046,rim)
        for i in range(3):
            hub(sx+s*.022,y+.16+i*.09,bz+.15,.02,.026,trim,6)
    if front:
        box(0,1.181,2.538,2.358,.084,.132,coal)
        # Solid wear liner over the centre of the back and slotted spill rail.
        box(0,.862,2.511,2.196,.653,.026,steel2,radians(14))
        box(0,1.352,2.52,2.332,.043,.066,ink)
        for j in range(-9,10):
            box(j*.126,1.275,2.518,.031,.138,.041,steel2)
        for x in (-.95,-.4,.4,.95):box(x,1.19,2.539,.093,.11,.156,steel)
    else:
        hub(0,1.49,-3.51,.066,.35,steel)
    # Welded cheek doublers and sacrificial wear strips under the sole.
    for s in sides:
        if front:
            plate(s*1.166,.028,[(2.483,.285),(2.547,.991),(2.681,.974),(3.204,.285)],coal)
            link(s*1.187,(2.642,.882),(3.052,.327),.028,.059,steel)
        else:
            plate(s*.363,.032,[(-3.292,1.037),(-3.231,1.43),(-3.041,1.323),(-2.61,.964)],coal)
            shaft(s*.369,1.166,-3.134,.063,.048)
        for j in range(3 if front else 2):
            x=s*(.24+j*.333 if front else .098+j*.166)
            box(x,y-.011,z-.47 if front else z-.38,.064,.025,.796 if front else .602,steel)
    frame(key)

bucket('scoop',1.16,3.41,.16,8,.288)

# Curved centre-mounted hoe. Boom and dipper each have their own live origin.
plate(0,.327,[(-1.946,1.119),(-2.151,2.531),(-2.404,2.907),(-3.147,3.725),
              (-3.312,3.532),(-2.586,2.319),(-2.233,1.074)],gold)
for s in sides:
    x=s*.17
    # Lower boom reinforcement, grease points and hard lines.
    plate(x,.035,[(-2.077,1.269),(-2.194,2.307),(-2.371,2.552),(-2.472,2.442),(-2.23,1.326)],bronze)
    plate(x+s*.023,.018,[(-2.109,1.311),(-2.22,2.287),(-2.347,2.464),(-2.418,2.427),(-2.213,1.336)],sun)
    for n in range(3):
        offset=.041*n
        geom.rail(s*.194,[(-2.145-offset,1.144),(-2.194-offset,1.326),
                          (-2.338-offset,2.408),(-2.477-offset,2.682),
                          (-2.959-offset,3.354)],.012,steel2)
    for z,y in ((-2.331,1.864),(-2.417,2.335),(-2.921,3.265)):
        box(s*.206,y,z,.036,.055,.177,rim,-.144)
    plate(x,.026,[(-2.117,1.268),(-2.288,2.431),(-2.365,2.48),(-2.235,1.303)],bronze)
    link(x,(-2.463,2.705),(-3.179,3.608),.024,.043,sun)
    link(x,(-2.305,2.609),(-2.812,3.211),.019,.159,ink)
    for j in range(3):link(x,(-2.411-.08*j,2.667+.094*j),(-2.489-.08*j,2.765+.094*j),.027,.037,white)
    for i in range(2):
        geom.rail(x+s*.017,[(-2.132+i*.062,1.20),(-2.35+i*.061,2.479),
                          (-2.929+i*.062,3.368),(-3.227+i*.055,3.552)],.018,rubber)
shaft(0,1.12,-2.10,.155,.436)
shaft(0,3.59,-3.18,.139,.40)
hub(0,2.547,-2.404,.093,.462,bronze)
frame('boom')
plate(0,.205,[(-3.054,3.841),(-3.009,3.504),(-3.173,1.371),
              (-3.349,1.373),(-3.371,3.498),(-3.309,3.851)],gold)
for s in sides:
    plate(s*.11,.031,[(-3.119,3.743),(-3.083,3.431),(-3.192,2.904),(-3.309,3.451),(-3.268,3.776)],bronze)
    link(.126*s,(-3.233,3.147),(-3.242,2.223),.019,.118,ink)
    for k in range(3):
        link(s*.14,(-3.247,2.81+.081*k),(-3.203,2.84+.081*k),.016,.041,sun)
    link(.11*s,(-3.179,3.404),(-3.224,1.61),.018,.064,bronze)
    geom.rail(s*.13,[(-3.291,3.766),(-3.408,3.362),(-3.411,2.183),(-3.36,1.765)],.018,coal)
shaft(0,3.797,-3.179,.096,.274)
shaft(0,1.39,-3.25,.092,.309)
frame('stick')
bucket('hoe',.36,-2.44,.87,4,.169)
for s,key in ((1,'left'),(-1,'right')):
    # Draw each shoe in its deployed attitude then swing it up with its beam.
    for sh,c in zip(bodies[key]['shape'],(gold,steel2)):
        centre=V(sh['at'])
        R=Matrix.Rotation(radians(sh['rot_deg'][2]),3,'Z')
        w,h,d=sh['box']
        geom.prism(*[[centre+R@V((i*w,j*h,k*d)) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
                    for k in sides],c)
    for y,x in ((.94,.87),(1.794,1.055),(2.23,1.15)):
        tube((s*x,y,-1.953),(s*x,y,-1.67),.061,steel)
    # Triangular pad gussets, clevis, anti-slip bars and cross pins.
    shoe=bodies[key]['shape'][1]
    foot=V(shoe['at'])
    basis=Matrix.Rotation(radians(120*s),3,'Z')
    for side in sides:
        geom.prism(*[[foot+basis@V((u,v,side*.128+i*.022)) for u,v in
                     [(-.182,.057),(.191,.057),(.082,.266),(-.041,.293)]] for i in sides],gold)
        tube((s*.893,1.066,-1.81+side*.092),(s*1.107,2.087,-1.81+side*.092),.026,bronze)
    for j in range(-2,3):
        geom.prism(*[[foot+basis@V((j*.078+.029*m,-.061+.012*n,k*.186))
                     for m,n in ((1,1),(-1,1),(-1,-1),(1,-1))] for k in sides],coal)
    tube((s*1.15,2.23,-2.044),(s*1.15,2.23,-1.576),.042,rim)
    shaft(s*.87,.94,-1.81,.107,.21)
    frame(key)

# Cylinders are pinned to the two moving bodies in the game rig.
def ram(key,base,head,a,b,case,rod,r,up='x'):
    a,b=V(a),V(b)
    ends[key]=(base,head,a,b)
    for end,parent,p,q,length,radius,c in [('case',base,a,b,case,r,steel2),
                                           ('rod',head,b,a,rod,r*.63,chrome)]:
        z=(q-p).normalized()
        x=(X if up=='x' else Z).cross(z).normalized()
        y=z.cross(x)
        tube(p,p+z*length,radius,c,14)
        if end=='case':
            line=p+y*radius*1.12
            tube(line+z*.094,line+z*length*.89,.012,rim,7)
            for along in (.126,length*.843):
                tube(p+z*along,line+y*.023+z*along,.023,steel,8)
            tube(p+z*(length-.068),p+z*(length-.025),radius*1.044,bronze,14)
        if end=='case':
            for frac in (.09,.91):
                tube(p+z*(frac*length),p+z*(frac*length+.041),radius*1.12,coal,14)
        axis=X if up=='x' else Z
        tube(p-axis*.078,p+axis*.078,radius*1.17,steel,12)
        tube(p-axis*.089,p+axis*.089,radius*.67,trim,10)
        part(key+'_'+end,p,frames.index(parent),Matrix([x,y,z]).transposed())
    rig.append(f'[[pinned_ram]]\nframe = {frames.index(base)}\nup = "{up}"\n'
               f'barrel = "{key}_case"\nrod = "{key}_rod"\n')

for s,key in ((1,'left'),(-1,'right')):
    ram(key+'_lift','tractor','loader',(s*.612,.922,.565),(s*.612,1.56,1.676),1.04,1.04,.064)
    ram(key+'_tilt','loader','scoop',(s*.79,1.905,1.007),(s*.79,.93,2.345),1.287,1.156,.052)
    ram(key+'_leg','tractor',key,(s*.548,1.262,-1.948),(s*1.055,1.794,-1.948),.687,.69,.052,'z')
ram('boom','tractor','boom',(0,.69,-2.09),(0,2.547,-2.404),1.11,1.041,.083)
ram('extend','boom','stick',(0,2.546,-2.206),(0,3.797,-3.179),1.07,.976,.068)
ram('curl','stick','hoe',(0,3.174,-3.367),(0,1.49,-3.51),1.338,1.247,.061)

# Dish, lock ring, hub bolts and interleaved agricultural chevrons.
for axle in data['axle']:
    y,z=axle['y'],axle['z']
    for s in (-1,1):
        x=s*axle['track']/2
        w=data['wheels']['width']/2
        rings=[(-w*.82,.277),(-w,.357),(-w,.501),(-w*.806,.579),
               (w*.806,.579),(w,.501),(w,.357),(w*.82,.277)]
        for (u,r),(v,q) in zip(rings,rings[1:]):
            loops=[[V((x+offset,y+radius*cos(j*tau/36),z+radius*sin(j*tau/36))) for j in range(36)]
                   for offset,radius in [(u,r),(v,q)]]
            for j in range(36):
                a,b=loops[0][j-1],loops[0][j]
                c,d=loops[1][j],loops[1][j-1]
                geom.faces[rubber].extend(((a,b,c),(a,c,d)))
        for i in range(16):
            for t in sides:
                a=(i+.12*t)*tau/16
                R=Matrix.Rotation(a,3,'X')
                start=V((x,y,z))+R@V((-.007*t,.593,.067))
                end=V((x,y,z))+R@V((t*.194,.578,-.082))
                axis=(end-start).normalized()
                cross=(R@Y).cross(axis).normalized()
                geom.prism(*[[p+cross*.05*e+(R@Y)*.026*k
                               for e,k in ((1,1),(-1,1),(-1,-1),(1,-1))] for p in (start,end)],tread)
                # Lugs wrap over the shoulder of the tyre.
                geom.prism(*[[V((x,y,z))+R@V((t*u,v,-.078+.049*k)) for u,v in
                    [(.147,.589),(.19,.607),(.217,.516),(.201,.493)]] for k in sides],tread)
        for r,c in ((.343,rubber),(.361,tread),(.471,tread)):
            for j in range(36):
                a,b=(tau*k/36 for k in (j,j+1))
                tube((x+s*.208,y+r*cos(a),z+r*sin(a)),(x+s*.208,y+r*cos(b),z+r*sin(b)),.006,c,6)
        hub(x,y,z,.313,.367,gold,28)
        for off,r,d,c in ((.194,.301,.027,sun),(.21,.269,.018,bronze),(.218,.244,.023,gold),
                          (.231,.147,.047,ink),(.266,.109,.048,steel2),(.295,.063,.017,trim)):
            hub(x+s*off,y,z,r,d,c,24)
        for j in range(10):
            a=j*tau/10
            hub(x+s*.241,y+.17*cos(a),z+.17*sin(a),.018,.031,steel,6)
            hub(x+s*.231,y+.223*cos(a),z+.223*sin(a),.024,.014,bronze,10)
        n=len([line for line in rig if 'road_wheel' in line])
        part('wheel'+str(n),(x,y,z))
        rig.append(f'[[road_wheel]]\nwheel = {n}\npart = "wheel{n}"\n')

finish(rig,'backhoe_rig.toml','b410.mesh','B410.jpg','sc_b410.jpg',
       (11.46,-7.52,4.40),(0,0,1.666))

# Second view uses the actual joints, with the front lip and both pads planted.
def pivot(key,axis,angle):
    T=Matrix.Translation(pin[key])
    return T @ Matrix.Rotation(radians(angle),4,axis) @ T.inverted()

pose={'tractor':Matrix.Identity(4)}
pose['loader']=pivot('loader','X',4.32)
pose['scoop']=pose['loader'] @ pivot('scoop','X',-4.32)
pose['boom']=pivot('boom','Y',-18) @ pivot('boom','X',-25)
pose['stick']=pose['boom'] @ pivot('stick','X',56)
pose['hoe']=pose['stick'] @ pivot('hoe','X',24)
pose['left']=pivot('left','Z',-120)
pose['right']=pivot('right','Z',120)
for key,(base,head,a,b) in ends.items():
    start,end=pose[base]@a,pose[head]@b
    turn=(b-a).rotation_difference(end-start).to_matrix().to_4x4()
    for name,bind,moved in [('case',a,start),('rod',b,end)]:
        pose[key+'_'+name]=Matrix.Translation(moved) @ turn @ Matrix.Translation(-bind)
basis=Matrix.Rotation(radians(90),4,'X')
for ob in scene.objects:
    key=ob.name.split('.')[0]
    if key in pose:
        ob.matrix_world=basis @ pose[key] @ basis.inverted()
cam=scene.camera
cam.location=(13.20,7.02,4.22)
cam.rotation_euler=(V((.48,1.22,1.55))-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA',location=(3,7,6))
lamp=bpy.context.object
lamp.data.energy=810
lamp.data.size=4
lamp.rotation_euler=(V((1,3,1.4))-lamp.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_percentage=100
scene.render.filepath=str(out.resolve()/'B410-dig.jpg')
bpy.ops.render.render(write_still=True)
