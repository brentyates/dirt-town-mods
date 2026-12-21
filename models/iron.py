"""Prairie Iron gravel train. Run with Blender from the repository root."""
import sys
import tomllib
from math import sin,cos,tau,radians,atan2,hypot
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tracked as t
from tracked import (V,bpy,scene,box,hub,tube,part,plate,logo,finish,
                     black,steel,steel2,rim,trim,coal,white,red,orange)
folder=Path('src/sc_iron')
def spec(name):
    return tomllib.loads((folder/(name+'.toml')).read_text())
truck,bed=spec('c600'),spec('b16')
green,shadow,cream,brass='32655C','1E403B','E9D5A3','D99736'
glass,chrome,tire,lug='375566','CBD1CD','202327','303436'
yellow='DF9A36'
sides=(-1,1)

def beam(x,a,b,w,h,c):
    z,y=a
    dz,dy=b[0]-z,b[1]-y
    box(x,y+dy/2,z+dz/2,w,h,hypot(dz,dy),c,-atan2(dy,dz))

def upright(x,z,lo,hi,r,c,n=12):
    tube((x,lo,z),(x,hi,z),r,c,n)

def roundface(x,y,z,r,c):
    tube((x,y,z-.025),(x,y,z+.025),r,c,12)

def plate_bar(a,b,r,c):
    tube(a,b,r,c,8)

# The body drawings use the hopper centre. Native trailer coordinates
# start at the midpoint of the tandem, including every mesh part pivot.
axle_offset=3.49
def trailer_part(name,origin=(0,0,0)):
    shift=V((0,0,axle_offset))
    for paint,triangles in t.faces.items():
        t.faces[paint]=[tuple(pt+shift for pt in tri) for tri in triangles]
    part(name,V(origin)+shift if name!='chassis' else (0,0,0))

def wheels(item):
    rig=[]
    radius=item['wheels']['radius']
    scale=radius/.61
    w=item['wheels']['width']/2
    for axle in item['axle']:
        y,z=axle['y'],axle['z']
        # Dirt Town indexes right (-X) first on every axle.
        for s in (-1,1):
            x=s*axle['track']/2
            name='wheel'+str(len(rig))
            # Revolved carcass, bead, rolled lip and recessed wheel dish.
            profile=[(-w*.8,.305),(-w,.39),(-w,.49),(-w*.82,.573),
                     (w*.82,.573),(w,.49),(w,.39),(w*.8,.305)]
            for (u,r),(v,q) in zip(profile,profile[1:]):
                rings=[[V((x+off,y+rad*scale*cos(i*tau/32),z+rad*scale*sin(i*tau/32))) for i in range(32)]
                       for off,rad in ((u,r),(v,q))]
                for i in range(32):
                    a,b=rings[0][i-1],rings[0][i]
                    c,d=rings[1][i],rings[1][i-1]
                    t.faces[tire].extend([(a,b,c),(c,d,a)])
            hub(x,y,z,.325*scale,w*1.72,rim,24)
            hub(x+s*w*.88,y,z,.293*scale,.028,chrome,24)
            hub(x+s*w*.94,y,z,.259*scale,.028,steel,24)
            hub(x+s*w,y,z,.185*scale,.052,rim,20)
            hub(x+s*w*1.12,y,z,.116*scale,.077,coal,12)
            hub(x+s*w*1.30,y,z,.078*scale,.014,brass,12)
            for i in range(10):
                u=i*tau/10
                for k,r,c,d in [(1.13,.151,trim,.018),(1.02,.224,coal,.025)]:
                    hub(x+s*w*k,y+scale*r*cos(u),z+scale*r*sin(u),d*scale,.023,c,6)
            for j in range(26):
                for side in sides:
                    u=(j+side*.20)*tau/26
                    box(x+side*w*.46,y+.586*scale*cos(u),z+.586*scale*sin(u),
                        w*.92,.046*scale,.083*scale,lug,u)
            if axle['name']!='steer':
                # Inner tyre within the dual footprint rotates with the hub.
                offset=x-s*(w+.142)
                hub(offset,y,z,.57*scale,.232,tire,28)
                hub(offset,y,z,.31*scale,.253,rim,20)
                for j in range(26):
                    u=j*tau/26
                    box(offset,y+.586*scale*cos(u),z+.586*scale*sin(u),
                        .221,.046*scale,.083*scale,lug,u)
            # A brass valve and a white torque stripe provide one visual
            # reference per turn. Keep both tyres on one native wheel part.
            hub(x+s*w*1.13,y+.228*scale,z,.021*scale,.05,brass,8)
            box(x+s*w*1.145,y+.12*scale,z,.026,.079*scale,.029,white)
            part(name,(x,y,z))
            rig.append(f'[[road_wheel]]\nwheel = {len(rig)}\npart = "{name}"\n')
    return rig

def chassis(axles):
    for ax in axles:
        z,y=ax['z'],ax['y']
        hub(0,y,z,.096,2.08,coal)
        hub(0,y,z,.202,.44,steel2)
        for s in sides:
            for j in range(3):
                box(s*.59,y+.125+j*.026,z,.104,.033,1.03-.16*j,black)
            for off in (-.18,.18):
                upright(s*.59,z+off,y,y+.24,.024,rim)
            plate_bar((s*.45,y+.40,z-.31),(s*.71,y,z+.03),.044,steel)

def fifth_wheel():
    _,y,z=truck['hitch'][0]['at']
    # Station along the truck, throat radius, outer radius, drop at the horn.
    # Split the casting into convex strips so the open slot is real geometry.
    sections=[(-.94,.343,.466,.365),(-.85,.302,.50,.30),(-.64,.205,.505,.151),
              (-.42,.124,.512,.038),(-.29,.089,.524,0),(-.12,.051,.54,0),
              (0,.042,.54,0),(.024,.037,.54,0),(.044,0,.536,0),
              (.16,0,.512,0),(.268,0,.459,0),(.36,0,.371,0),
              (.423,0,.266,0),(.462,0,.138,0),(.474,0,.038,0)]
    for s in sides:
        # Bolted mounting angles, triangulated pedestals and trunnion caps.
        box(s*.46,1.17,z,.218,.067,1.31,steel)
        box(s*.555,1.087,z,.028,.153,1.31,steel2)
        for j in range(6):
            hub(s*.575,1.076,z-.54+j*.216,.026,.028,rim,6)
        for j in (-.568,-.395,.395,.568):
            upright(s*.46,z+j,1.20,1.226,.029,rim,6)
        for x in (.345,.452):
            plate(s*x,.052,[(z-.36,1.198),(z-.107,1.478),(z+.107,1.478),
                             (z+.36,1.198)],steel2)
        box(s*.397,1.224,z,.19,.053,.712,steel2)
        hub(s*.4,1.448,z,.106,.244,coal,24)
        hub(s*.52,1.448,z,.083,.038,steel,20)
        hub(s*.548,1.448,z,.054,.024,rim,16)
        hub(s*.566,1.448,z,.029,.022,steel2,6)
        box(s*.397,1.513,z,.152,.108,.276,coal)
        def strip(row):
            dz,inner,outer,drop=row
            h=y-drop
            return [V((s*x,u,z+dz)) for x,u in [
                (inner,h-.014 if inner else h-.003),(inner+.008 if inner else 0,h),(outer-.012,h),
                (outer,h-.012),(outer,h-.074),(outer-.014,h-.095),(inner,h-.095)]]
        for a,b in zip(sections,sections[1:]):
            t.prism(strip(a),strip(b),'3A4144')
        # Cast ribs under the horns, polished leading edges, inset grease grooves.
        for x in (.364,.431):
            plate(s*x,.035,[(z-.90,1.205),(z-.65,1.40),(z-.32,1.555),
                             (z-.10,1.555),(z-.38,1.43),(z-.76,1.218)],coal)
        for a,b in zip(sections[:6],sections[1:7]):
            def edge(row):
                dz,inside,_,drop=row
                return (s*(inside+.013),y-drop-.006,z+dz)
            tube(edge(a),edge(b),.008,rim,8)
        for radius in (.222,.409):
            arc=[(s*radius*cos(radians(i)),y-.005,z+radius*sin(radians(i)))
                 for i in range(-39,79,9)]
            for a,b in zip(arc,arc[1:]): tube(a,b,.007,black,6)
        for a in (-28,12,51):
            def groove(r):
                return (s*r*cos(radians(a)),y-.005,z+r*sin(radians(a)))
            tube(groove(.134),groove(.47),.007,black,6)
        # Recessed lock mechanism below the throat and matching pin neck.
        box(s*.099,y-.069,z-.003,.138,.04,.133,steel)
        upright(s*.115,z+.018,y-.097,y-.041,.022,coal,10)
    # Tail cross tube and the two mounting saddles carry the back of the casting.
    hub(0,1.195,z-.978,.044,.983,steel)
    # Manual release handle on driver's side, clear of the tyres.
    tube((.21,1.51,z-.164),(.703,1.51,z-.164),.015,chrome)
    tube((.703,1.51,z-.164),(.781,1.49,z-.274),.015,steel)
    tube((.781,1.49,z-.347),(.781,1.49,z-.207),.024,yellow)
    for s in sides:
        # Steel lead rails from frame height into the two dropped horns.
        beam(s*.43,(z-1.36,1.15),(z-.906,1.245),.159,.058,steel)
        plate(s*.43,.043,[(z-1.34,1.12),(z-.881,1.12),(z-.881,1.23)],steel2)

def kingpin():
    _,y,eye=bed['tow_eye']['eye']
    z=eye-axle_offset
    # Wide, chamfered skid plate with a welded support frame, bearing face
    # flush with the saddle. The stepped pin sits below that plane.
    outline=[(-.745,-.49),(-.65,-.58),(.65,-.58),(.745,-.49),
             (.745,.45),(.621,.58),(-.621,.58),(-.745,.45)]
    t.prism(*[[V((x,h,z+dz)) for x,dz in outline] for h in (y,y+.041)],steel)
    for dz in (-.46,-.18,.18,.46):
        box(0,y+.087,z+dz,1.33,.10,.058,steel2)
    for s in sides:
        box(s*.666,y+.087,z,.065,.106,.883,shadow)
        for dz in (-.40,-.24,.24,.40):
            upright(s*.619,z+dz,y-.006,y+.011,.018,rim,8)
    upright(0,z,y-.002,y+.008,.127,steel2,24)
    upright(0,z,y-.039,y,.037,steel,24)
    upright(0,z,y-.088,y-.039,.0254,chrome,24)
    upright(0,z,y-.108,y-.088,.0365,steel,24)
    upright(0,z,y-.112,y-.108,.033,rim,24)

def tractor():
    chassis(truck['axle'])
    for s in sides:
        box(s*.47,.94,.04,.135,.345,7.48,steel2)
        box(s*.47,1.11,.04,.18,.055,7.48,coal)
    for z in (-3.56,-2.16,-.81,.36,1.8,3.74):
        box(0,.95,z,1.06,.26,.14,steel)
    # Long sloping hood, split windshield and square oilfield day cab.
    plate(0,1.53,[(1.49,1.41),(1.49,2.46),(3.58,2.30),(3.87,2.12),(3.87,1.35)],green)
    box(0,2.356,2.56,.078,.032,2.10,trim,.076)
    box(0,1.83,3.876,1.52,1.12,.12,rim)
    box(0,1.83,3.950,1.40,1.015,.045,black)
    for j in range(-10,11):
        box(.063*j,1.84,3.983,.021,.96,.045,trim)
    for j in (-1,1): box(0,1.83+j*.29,3.99,1.37,.025,.033,steel)
    box(0,2.14,4.014,.39,.118,.052,coal)
    box(0,2.14,4.05,.32,.057,.025,brass)
    # Front bumper, tow clevises, mesh guard and exposed bolts.
    box(0,.94,4.035,2.57,.41,.29,rim)
    box(0,.759,4.125,2.48,.065,.24,steel2)
    box(0,.94,4.193,.65,.155,.038,black)
    box(0,.91,4.222,.38,.07,.05,steel)
    for y in (1.23,1.56,1.92): hub(0,y,4.15,.034,1.68,steel2,10)
    # Cab interior, pillars, backlite, steps and sun visor.
    box(0,1.77,.66,2.07,.95,1.91,green)
    box(0,2.64,-.25,2.07,.88,.09,green)
    box(0,2.65,-.30,1.04,.49,.027,glass)
    box(0,2.55,1.552,1.91,.78,.038,glass,.15)
    box(0,2.61,1.562,.049,.83,.052,rim,.15)
    box(0,3.065,.62,2.19,.147,2.00,green)
    box(0,3.15,.64,2.07,.075,1.81,shadow)
    box(0,3.035,1.692,2.25,.062,.39,cream,.19)
    box(0,2.24,1.34,1.93,.24,.38,coal)
    for j in range(-2,3):
        box(.437*j,3.173,1.425,.124,.093,.21,steel)
        box(.437*j,3.178,1.54,.099,.069,.032,orange)
    for s in sides:
        x=s*1.026
        box(s*.54,2.23,.55,.58,.73,.16,coal)
        box(s*.54,2.62,.55,.33,.20,.15,black)
        box(x,2.60,.67,.046,.81,1.72,glass)
        for z,w in ((-.15,.21),(1.47,.18),(.20,.071),(1.14,.043)):
            box(x,2.59,z,.086,.89,w,green)
        box(x,2.20,.66,.10,.1,1.85,shadow)
        for z in (.19,1.42):
            box(s*1.043,1.78,z,.023,.79,.019,shadow)
        box(s*1.05,1.928,.67,.038,.194,1.89,cream)
        box(s*1.05,1.775,.67,.038,.046,1.89,brass)
        box(s*1.062,2.103,.40,.034,.044,.20,chrome)
        logo(s,.83,1.58,1.048,.70,.145,'PRAIRIE')
        box(s*.77,1.928,2.71,.034,.194,2.19,cream)
        box(s*.77,1.775,2.71,.034,.046,2.19,brass)
        for j in range(9): box(s*.781,2.16,1.83+.068*j,.026,.244,.033,coal,.22)
        logo(s,2.86,2.127,.79,.56,.129,'C600')
        for z in (1.84,3.46): box(s*.789,1.62,z,.042,.195,.063,steel2)
        # Swept front wings, sealed beam lights and turn signals.
        plate(s*1.019,.576,[(2.13,1.10),(2.18,1.47),(2.51,1.64),(3.46,1.64),(3.91,1.49),
                             (3.91,1.10),(3.63,1.10),(3.47,1.39),(2.42,1.39),(2.26,1.10)],green)
        box(s*1.016,1.302,3.917,.53,.36,.094,black)
        for i in (-1,1):
            roundface(s*1.018+i*.115,1.31,3.969,.103,chrome)
            roundface(s*1.018+i*.115,1.31,3.998,.083,'F7ECCB')
        box(s*1.225,1.55,3.72,.121,.089,.168,orange)
        box(s*.746,1.436,4.14,.092,1.23,.108,steel2,.06)
        box(s*.57,.899,4.207,.136,.226,.134,shadow)
        roundface(s*.57,.895,4.29,.057,brass)
        for k in range(3): roundface(s*(.84+.159*k),.991,4.179,.028,coal)
        box(s*1.025,.98,2.13,.51,.82,.045,black)
        # Serrated aluminium steps and cylindrical diesel tank.
        tube((s*.93,.979,-.69),(s*.93,.979,.19),.322,rim,20)
        for z in (-.605,.089): tube((s*.93,.979,z),(s*.93,.979,z+.054),.331,steel2,20)
        for k in range(3):
            box(s*(1.16-.066*k),.627+.261*k,.82,.306,.084,1.10,rim)
            for m in range(10): box(s*(1.16-.066*k),.675+.261*k,.38+m*.098,.224,.019,.045,steel2)
        upright(s*1.043,1.764,1.61,2.486,.179,steel,16)
        for y in (1.79,2.3,2.47): upright(s*1.043,1.764,y,y+.044,.188,chrome)
        upright(s*1.08,-.41,1.26,3.64,.074,steel,14)
        upright(s*1.08,-.41,1.63,2.99,.134,rim,14)
        for j in range(10):upright(s*1.08,-.41,1.72+.125*j,1.75+.125*j,.136,steel,14)
        plate_bar((s*1.08,3.64,-.41),(s*1.08,3.789,-.56),.076,steel)
        for y in (2.374,2.87):
            plate_bar((x,y,1.33),(s*1.413,y,1.13),.024,rim)
        box(s*1.402,2.608,1.131,.173,.492,.105,coal)
        box(s*1.402,2.608,1.073,.14,.438,.015,chrome)
        for z in (-1.51,-2.93):
            box(s*.967,1.334,z,.685,.055,1.25,steel)
            for i in (-1,1):beam(s*.967,(z+i*.603,1.34),(z+i*.724,1.11),.685,.053,steel)
        box(s*1.04,.69,-3.63,.526,.918,.058,black)
        box(s*.77,.99,-3.732,.396,.12,.075,red)
    upright(.78,.72,3.18,3.25,.118,black)
    upright(.78,.72,3.25,3.39,.094,orange)
    box(0,1.53,-.53,1.73,.632,.365,steel2)
    for j in range(-3,4):box(j*.217,1.65,-.74,.115,.13,.04,brass if not j%2 else red)
    box(0,1.11,-2.10,1.12,.13,1.13,coal)
    for s in sides:
        plate_bar((s*.12,2.41,1.61),(s*.65,2.64,1.57),.016,black)
        plate_bar((s*.36,2.59,1.582),(s*.91,2.69,1.565),.021,black)
        upright(s*1.134,-.059,1.50,2.44,.023,chrome)
        for y in (1.50,2.44):hub(s*1.092,y,-.059,.021,.132,chrome)
        for z in (-1.51,-2.93):
            box(s*1.31,1.328,z,.034,.069,1.16,steel2)
            for dz in (-.438,.438):
                hub(s*.891,1.302,z+dz,.023,.837,steel)
                plate_bar((s*.501,1.08,z+dz),(s*.632,1.302,z+dz),.033,steel)
            for i in (-1,1):hub(s*1.34,1.33,z+i*.46,.034,.02,orange)
        # The two amber bands line up in a side view at pickup.
        box(s*1.31,1.33,-2.22,.034,.066,.29,steel2)
        box(s*1.333,1.33,truck['hitch'][0]['at'][2],.024,.066,.094,yellow)
    fifth_wheel()
    part('truck')
    return wheels(truck)

def trailer():
    chassis([dict(a,z=a['z']-axle_offset) for a in bed['axle']])
    ivory,edge='EEE9D8','B9BDB4'
    for s in sides:
        # Continuous main sill, closed rear bolster and goose-neck webs.
        box(s*.52,1.21,-3.56,.164,.29,3.6,steel2)
        box(s*1.221,1.52,-.93,.12,.31,8.70,shadow)
        box(s*1.04,1.143,-3.56,.57,.076,3.78,steel)
        box(s*.62,1.83,3.89,.28,.28,2.28,shadow)
        plate(s*.94,.135,[(2.01,1.39),(3.32,1.39),(5.4,1.74),(5.4,1.99),(2.84,1.99)],green)
        beam(s*.94,(3.30,1.40),(5.38,1.75),.19,.064,shadow)
        box(s*.59,1.84,5,.34,.24,1.08,steel2)
        box(s*1.01,1.87,5,.025,.208,.15,yellow)
        box(s*.689,1.84,5.495,.115,.21,.122,brass)
        # Two braced square drop legs, pads and cross shaft.
        x=s*.91
        box(x,1.32,2.50,.214,.74,.214,shadow)
        box(x,.997,2.50,.236,.094,.236,green)
        beam(x,(2.5,1.06),(2.04,1.47),.072,.08,steel)
        plate_bar((x,1.06,2.5),(0,1.62,2.5),.035,steel)
        hub(x,1.05,2.5,.106,.25,steel)
        # Front and rear gravel guards, mudflaps and under-run bar.
        for z in (-1.63,-5.305):
            box(s*1.01,.68,z,.58,.856,.058,black)
            box(s*1.01,1.077,z,.58,.09,.096,rim)
            box(s*1.01,.39,z-.032,.425,.055,.014,cream)
        box(s*.80,.75,-5.41,.128,.66,.132,steel)
        for j in range(3):
            x=s*(.665+.195*j)
            roundface(x,.911,-5.558,.092,black)
            roundface(x,.911,-5.586,.071,red if j!=2 else orange)
        # End slopes shed gravel away from the suspension and coupler.
        end=5.29 if s<0 else 4.48
        beam(0,(s*3.04,3.49),(s*end,2.02),2.49,.066,ivory)
        for side in sides:
            plate(side*1.207,.088,[(s*3,3.50),(s*end,2.02),(s*end,1.81),(s*3,1.81)],ivory)
            beam(side*1.234,(s*3.04,3.49),(s*end,2.02),.094,.089,edge)
    hub(0,1.05,2.5,.035,2.33,steel)
    beam(1.17,(2.50,1.05),(2.29,.85),.035,.039,rim)
    hub(1.21,.85,2.29,.031,.14,black)
    kingpin()
    # The forward crossmember runs on top of the gooseneck over the drives.
    box(0,1.832,3.50,1.995,.195,.117,steel2)
    for z in (-5.26,-3.51,-2.23,2.51):box(0,1.50,z,2.36,.21,.117,steel2)
    box(0,1.82,-5.26,2.50,.49,.15,green)
    box(0,.86,-5.42,2.44,.28,.26,shadow)
    box(0,.486,-5.41,2.43,.126,.148,steel)
    box(0,1.258,-5.39,2.51,.186,.295,green)
    for j in range(-5,6):box(.211*j,.49,-5.49,.208,.082,.02,red if j%2 else white)
    for x in (-.18,0,.18):roundface(x,1.78,-5.34,.043,red)
    for x in (.56,.98):
        upright(x,-5.53,1.14,2.21,.029,trim)
        for y in (1.24,1.91):plate_bar((x,y,-5.53),(x,y,-5.24),.028,steel)
        plate_bar((x,2.21,-5.53),(x,3.69,-3.07),.03,rim)
        upright(x,-3.07,3.46,3.69,.03,rim)
    for j in range(4):hub(.77,1.22+.279*j,-5.53,.023,.44,trim)
    for j in range(8):hub(.77,2.25+.19*j,-5.46+.316*j,.022,.44,rim)
    # Brake tank and protected manifold on the headboard.
    hub(0,1.76,4.13,.179,1.43,steel)
    for x in (-.91,.91):box(x,1.831,5.54,.50,.292,.125,shadow)
    for s in sides:
        roundface(s*.81,1.83,5.62,.066,red if s<0 else '4489B8')
    trailer_part('chassis')
    for s in sides:
        x=s*.91
        box(x,1.62,2.50,.15,1.30,.15,rim)
        box(x,.91,2.50,.38,.12,.44,steel2)
        box(x,.994,2.50,.222,.056,.29,steel)
        for y in (1.10,1.23,1.36):hub(x+s*.078,y,2.50,.023,.013,coal)
    trailer_part('legs',(0,.91,2.5))
    # Straight side sheets with a long, reinforced top rail. The lower
    # cheeks are tapered in elevation to meet the sloping floor sheets.
    for sh in bed['body'][1]['shape'][:4]:
        box(*sh['at'][:2],sh['at'][2]-axle_offset,*(2*d for d in sh['box']),ivory,radians(sh.get('rot_deg',[0])[0]))
    for s in sides:
        box(0,3.50,s*2.94,2.60,.105,.166,green)
        plate(s*1.22,.12,[(-.37,.90),(.37,.90),(3.01,2.42),(3.01,3.49),
                            (-3.01,3.49),(-3.01,2.42)],ivory)
        # Exterior skirt hides the working crank between the two sheets.
        plate(s*1.362,.046,[(-5.29,1.64),(4.47,1.64),(4.47,2.02),
                              (3.02,3.50),(-3.02,3.50),(-5.29,2.02)],ivory)
        box(s*1.282,3.492,0,.251,.111,6.10,green)
        box(s*1.38,3.327,0,.019,.054,6.23,green)
        box(s*1.38,3.252,0,.019,.028,6.32,brass)
        box(s*1.367,1.585,-.404,.09,.192,9.87,green)
        box(s*1.372,1.705,-.404,.083,.052,9.87,edge)
        for j in range(16):
            z=-4.99+.615*j
            box(s*1.418,1.582,z,.015,.069,.30,red)
            box(s*1.418,1.582,z+.30,.015,.069,.30,white)
        for end in (-5.29,4.47):
            beam(s*1.37,(end,2.02),(3.03 if end>0 else -3.03,3.5),.079,.082,edge)
            box(s*1.364,1.83,end,.092,.441,.082,green)
        for z in (-3.01,-.79,.79,3.01):
            box(s*1.399,2.557,z,.067,1.715,.068,edge)
            for y in (1.79,3.18):hub(s*1.44,y,z,.018,.014,rim,6)
        box(s*1.394,2.58,-1.91,.029,.415,1.66,green)
        logo(s,-1.91,2.58,1.415,1.355,.213,'PRAIRIE')
        box(s*1.391,2.55,2.23,.025,.36,.988,shadow)
        logo(s,2.23,2.55,1.415,.67,.245,'B16')
        hub(s*1.339,3.48,0,.127,.172,steel)
        hub(s*1.44,3.48,0,.066,.064,brass,12)
        for z in (-4.95,-3.46,-1.87,2.63,4.30):
            hub(s*1.432,1.775,z,.044,.053,orange if z>-4 else red)
        for end in sides:
            beam(s*1.255,(end*.37,.92),(end*1.78,1.73),.065,.071,edge)
    # Open roll tarp leaves the entire mouth accessible to a loader.
    tube((-1.29,3.65,-3.19),(-1.29,3.65,3.21),.105,coal,20)
    for z in (-3.08,3.08):
        box(-1.29,3.58,z,.169,.277,.081,steel)
        roundface(-1.29,3.65,z*1.05,.067,rim)
    trailer_part('bin',(0,1.63,0))
    box(0,.83,0,2.47,.15,.86,steel2)
    for s in sides:
        x=s*1.314
        beam(x,(0,3.48),(0,.811),.062,.153,steel)
        box(s*1.247,.806,0,.204,.117,.229,steel)
        plate(x,.074,[(-.43,.77),(.43,.77),(.31,1.38),(0,1.71),(-.31,1.38)],green)
        hub(x,1.34,0,.071,.105,brass,10)
    trailer_part('sector',(0,3.48,0))
    return wheels(bed)

# Keep each station mesh in its own local frame. Compose the preview
# with the fixed fifth wheel and kingpin at the same point.
first=tractor()
tractor_objects=list(scene.objects)
finish(first,'tractor.toml','c600.mesh','C600.jpg','sc_c600.jpg',(9,-10,4.57),(0,-.18,1.62))
cam=scene.camera
for ob in tractor_objects: ob.hide_render=True
for collection in (t.parts,t.groups,t.vertices,t.indices,t.pins): collection.clear()
old=set(scene.objects)
second=trailer()
trailer_objects=[obj for obj in scene.objects if obj not in old]
for obj in list(scene.objects):
    if obj not in trailer_objects and obj not in tractor_objects: bpy.data.objects.remove(obj,do_unlink=True)
finish(second,'trailer.toml','b16.mesh','B16.jpg','sc_b16.jpg',(12.2,11.3-axle_offset,6.82),(0,-.25-axle_offset,1.68))
for ob in tractor_objects:
    ob.hide_render=False

for ob in trailer_objects:
    ob.location.y=bed['tow_eye']['eye'][2]-truck['hitch'][0]['at'][2]
cam=scene.camera
bpy.ops.object.light_add(type='AREA',location=(5,9,8))
fill=bpy.context.object
fill.data.energy=1210
fill.data.size=6
fill.rotation_euler=(V((0,7,1))-fill.location).to_track_quat('-Z','Y').to_euler()
cam.location=(18.4,-14.4,6.26)
cam.rotation_euler=(V((0,3.36,1.49))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_percentage=125
scene.render.filepath=str(t.out.resolve()/'Iron.jpg')
bpy.ops.render.render(write_still=True)

# Detail view from the tail with the trailer clear of the saddle.
for ob in trailer_objects: ob.hide_render=True
cam.location=(1.91,4.84,3.84)
cam.data.lens=55
cam.rotation_euler=(V((0,2.29,1.46))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_percentage=100
scene.render.filepath=str(t.out.resolve()/'C600-fifth-wheel.jpg')
bpy.ops.render.render(write_still=True)

for ob in tractor_objects: ob.hide_render=True
for ob in trailer_objects:
    ob.hide_render=False
    ob.location.y=0
bpy.ops.object.light_add(type='AREA',location=(1.6,-9.1,.35))
key=bpy.context.object
key.data.energy=84
key.data.size=1.5
key.rotation_euler=(V((0,-bed['tow_eye']['eye'][2],1.645))-key.location).to_track_quat('-Z','Y').to_euler()
cam.location=(1.25,-10.01,.51)
cam.rotation_euler=(V((0,-bed['tow_eye']['eye'][2],1.645))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(t.out.resolve()/'B16-kingpin.jpg')
bpy.ops.render.render(write_still=True)
