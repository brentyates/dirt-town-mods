"""Offline tests against a local retail executable plus the built fleet ZIPs."""
from itertools import product
from math import atan2, cos, exp, hypot, pi, radians, sin, sqrt
from pathlib import Path
import os
import sys
import shutil
import subprocess
import tempfile
import tomllib
from zipfile import ZipFile

from mac_controls import Retail
from mac_game import CELLS, SITE, main as basics

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent


def fleet(archives=None, implements=None):
    result={}
    for archive in sorted(archives or (ROOT/'dist').glob('*.zip')):
        with ZipFile(archive) as package:
            manifest,=[f for f in package.namelist() if f.endswith('/mod.toml')]
            meta=tomllib.loads(package.read(manifest).decode())
            name=meta['id']
            if name in {'sc_iron','sc_b410'}:
                # These road-drive items have no fleet range selector.
                key='sc_b16' if name=='sc_iron' else name
                entry,=[i for i in meta['item'] if i['id']==key]
                if implements is not None:
                    assert name not in implements
                    implements[name]=tomllib.loads(package.read(name+'/'+entry['file']).decode())
                continue
            assert name not in result, f'Duplicate {name} release'
            item=tomllib.loads(package.read(name+'/'+meta['item'][0]['file']).decode())
            source=package.read(name+'/'+item['scripts']['step']).decode()
            result[name]=(item,source)
    assert {'sc_d9','sc_prairie','sc_g14','sc_t320','sc_m800'}<=result.keys()
    return result


def near(actual,expected,eps=.00002):
    assert abs(expected-actual)<eps,(actual,expected)


def controls(g,item):
    g.seat(item)
    controls=[c for c in item['control'] if c['kind']!='select']
    assert g.toggle_index('absent')==-1 and g.lever('absent') is None
    for i,c in enumerate(controls):
        key,kind=c['name'],c['kind']
        assert g.toggle_index(key)==(i if kind=='toggle' else -2)
        for v in (-1.2,-.25,0,.499,.5,1.2):
            g.drive(g.ranges[0],{key:v})
            value,pressed=g.lever(key)
            assert pressed==(kind=='press')
            expected=float(v>=.5) if kind=='toggle' else min(1,max(-1 if kind=='axis' else 0,v))
            near(value,expected)
            near(g.input_value(i),expected)
    # Mix travel, braking and tool commands. Release each control in
    # turn while all neighbours stay live, including after a range change.
    for share in g.ranges:
        for released in [None,*g.keys]:
            active={c['name']:(.75 if c['kind']!='axis' else (-1)**i*(i+1)/len(controls))
                    for i,c in enumerate(controls) if c['name']!=released}
            g.drive(share,active)
            near(g.lever('speed')[0],share)
            for i,c in enumerate(controls):
                value=active.get(c['name'],0)
                expected=float(value>=.5) if c['kind']=='toggle' else value
                near(g.lever(c['name'])[0],expected)
                near(g.input_value(i),expected)
    g.drive(1,dict.fromkeys(g.keys,1),powered=False)
    for i,key in enumerate(g.keys):
        assert g.lever(key)[0]==g.input_value(i)==0
    assert g.lever('speed')[0]==0
    assert g.motion((0,0,1),(0,0,0),(0,0))[-1]==0
    n=0
    for pos,share in enumerate(g.ranges):
        for travel,turn in product((-1,-.6,0,.6,1),(-1,-.4,-.01,0,.01,.4,1)):
            out=g.drive(share,{'travel':travel,'steering':turn})
            near(out[0],share)
            assert out[1]==pos
            near(g.lever('speed')[0],share)
            near(g.lever('travel')[0],travel)
            near(g.lever('steering')[0],turn)
            if g.tracked:
                # Magnitude/angle model used by the old offline mixer.
                power=min(1,hypot(travel,turn))*(-1 if travel<0 else 1)
                ratio=1-2*min(1,max(0,(atan2(abs(turn),abs(travel))*2/pi-.08)/.84))
                inner=0 if abs(ratio)<.1 else power*ratio
                left,right=(inner,power) if (travel>=0)==(turn<=0) else (power,inner)
                near(out[2],left)
                near(out[3],right)
            n+=1
    return n


def motion_tests(g):
    g.drive(g.ranges[0],{'travel':1},powered=True)
    velocity=(1.4,-.3,-2.1)
    count=0
    for pitch,yaw,brake in product((-.3,0,.3),(0,1.3,pi),(0,.04,.06,1)):
        forward=orientation(pitch,0,yaw)[2]
        speed,left,right,held,engine=g.motion(forward,velocity,(-1.2,2.4),brake)
        near(speed,sum(x*v for x,v in zip(forward,velocity)))
        near(left,-1.2)
        near(right,2.4)
        assert held==(brake>(0 if g.tracked else .05)) and engine==2
        count+=1
    for moving,body in [(False,0),(True,-1),(True,1),(True,1<<24)]:
        assert g.motion(forward,velocity,(0,0),moving=moving,body_id=body)[0]==0
        count+=1
    return count


def valves(g,item):
    axes={}
    groups={}
    for joint in item['joint']:
        name=joint['name']
        axes[name]=joint
        for axis in joint.get('axes',[]):
            axes[name+'.'+axis['name']]=axis
            groups[name+'.'+axis['name']]=joint['axes']
    count=0
    for ram in item['ram']:
        axis=axes[ram['joint']]
        group=groups.get(ram['joint'])
        linear='rate' in ram
        rate=ram['rate'] if linear else ram['rate_deg']
        lo,hi=(axis['min'],axis['max']) if linear else (axis['min_deg'],axis['max_deg'])
        margin=.005 if linear else .005*180/pi
        mid=(lo+hi)/2
        for hz,sign,share in product((30,60,120),(-1,1),(.25,1)):
            for command,measured in [(mid,mid),(mid+.1*sign,mid),(mid,mid+sign*.04),
                                     (hi,hi),(lo,lo)]:
                q,v=g.valve(axis,rate,command,measured,sign,1/hz,share,group=group)
                goal=command+rate*share*sign/hz
                limited=min(hi,max(lo,min(measured+margin,max(measured-margin,goal))))
                near(q,limited,.00015)
                blocked=(limited>=hi and sign>0) or (limited<=lo and sign<0)
                near(v,0 if blocked else rate*share*sign,.0001)
                count+=1
        q,v=g.valve(axis,rate,mid,mid,1,1/60,powered=False,group=group)
        near(q,mid)
        near(v,0)
    return count


def orientation(pitch,roll,yaw):
    c,s=cos(pitch),sin(pitch)
    a,b=cos(roll),sin(roll)
    def rotate(x,y,z):
        return (x*cos(yaw)+z*sin(yaw),y,z*cos(yaw)-x*sin(yaw))
    return rotate(a,b*c,-b*s),rotate(-b,a*c,-a*s),rotate(0,s,c)


def low_point(g,axes):
    # Compare the retail tool reader with the lower Y/Z corner convention
    # used by tests/knife.lua. The face itself is always a candidate.
    points=[(0,0,0)]
    for box in g.boxes:
        x,y,z=(p-o for p,o in zip(box['at'],g.origin))
        _,h,d=box['box']
        angle=radians(box.get('rot_deg',[0])[0])
        for dy,dz in product((-h,h),(-d,d)):
            local=(x,y+dy*cos(angle)-dz*sin(angle),z+dy*sin(angle)+dz*cos(angle))
            points.append(tuple(sum(w*v[i] for w,v in zip(local,axes)) for i in range(3)))
    return min(points,key=lambda p:p[1])


def grades(g,item):
    g.tool(item)
    bank=item['grade_hold'][0]['tilt_lock']
    n=0
    for angles in product((-.25,-.03,0,.11,.25),(-.10,0,.10),(-.65,0,.65)):
        axes=orientation(*angles)
        x,y,z=low_point(g,axes)
        a,b,c=axes[0]
        for slope,side,offset in product((-.16,0,.22),(-.06,0,.06),(-.02,0,.02)):
            target=10+slope*z+side*x
            on,lock,h,r=g.grade(axes,(0,10,0),target,offset,side,slope)
            assert on and lock==bank
            near(h,target+offset-10-y)
            k=(a*side+c*slope)/hypot(a,c)
            near(r,g.width*(b-k/hypot(1,k)))
            n+=1
    for held,powered,locked in product((False,True),repeat=3):
        on,lock,h,r=g.grade(axes,(0,10,0),11,0,.05,0,locked,held,powered)
        assert on==(held and powered) and lock==(bank and locked)
        if not on:
            assert h==r==0
    return n


def trim_tests(g,item):
    # The plugin edits a private copy of the seat. Send its actual outputs
    # to the original track mixer and compare both belts independently.
    with tempfile.TemporaryDirectory() as temp:
        exe=Path(temp)/'seat'
        subprocess.run(['c++','-std=c++17','-O2','-DPRAIRIE_RETAIL',
                        HERE/'m800_site.cpp','-o',exe],check=True)
        lines=subprocess.check_output([exe],text=True).splitlines()
    g.seat(item)
    n=0
    for line in lines:
        if line.startswith('trim '):
            dead,travel,steer,left,right=map(float,line.split()[1:])
            _,_,l,r=g.drive(g.ranges[0],dict(travel=travel,steering=steer),dead=dead)
            near(l,left)
            near(r,right)
            n+=1
    assert n==264
    print(n,'D9 plugin adjustments through retail track mixer passed')


def wheel_tests(g,machines):
    curves={}
    cases=0
    for name,label in [('sc_prairie','PS14'),('sc_g14','G14')]:
        item=machines[name][0]
        w=item['wheels']
        gears={}
        if 'road_drive' in item:
            drive,=item['road_drive']
            neutral=g.road_inertia(item,0)
            for ratio in drive['gear_ratios']+drive['reverse_ratios']:
                values=gears[ratio]=g.road_inertia(item,ratio)
                reflected=drive['engine_inertia']*(ratio*drive['differential_ratio'])**2/len(values)
                for base,engaged in zip(neutral,values):
                    near(base,.5*w['mass']*w['radius']**2,.0001)
                    near(engaged,base+reflected,engaged*1e-6)
            print(label,'road-drive neutral and all fixed gear inertias passed')
        else:
            # No confirmed inertia setter for the PS14 wheel_drive yet.
            neutral=[.5*w['mass']*(w['radius']**2+w['rim_radius']**2)]*(2*len(item['axle']))
        for index,axle in enumerate(item['axle']):
            for sign in (-1,1):
                wheel=2*index+int(sign<0)
                trials,curve=wheel_contact(g,item,axle,sign,neutral[wheel],
                                          {r:values[wheel] for r,values in gears.items()})
                cases+=trials
                key=label+' '+axle['name']
                if sign<0:
                    curves[key]=curve
                else:
                    assert curves[key]==curve, key
    print(cases,'retail wheel traction and brake cases plus',3*len(curves),'axle torque sweeps passed')
    return curves


def wheel_contact(g,item,axle,side,spin_inertia,gears):
    from mac_dynamics import RigidBody
    w=item['wheels']
    radius=w['radius']
    owner=next(b for b in item['body'] if b['name']==axle['body'])
    mass=owner['mass']
    x,y,z=owner['inertia_box']
    inertia=[mass*(u*u+v*v)/3 for u,v in ((y,z),(x,z),(x,y))]
    centre=owner['center_of_mass']
    point=(side*axle['track']/2,axle['y']-radius,axle['z'])
    # Isolate the upright axle owner. The effective inverse mass for a
    # longitudinal impulse depends on height and lateral offset.
    expected=1/mass+(point[1]-centre[1])**2/inertia[0]+(point[0]-centre[0])**2/inertia[1]
    body=RigidBody(g,mass,inertia,1/60,gravity=(0,0,0))
    zero=(0,0,0)
    body.forces((0,0,0,1),zero,zero,zero,zero)
    def solve(*inputs,rotation=spin_inertia):
        cap,force,spin,inverse=g.wheel(w,*inputs,centre,point,rotation)
        near(inverse,expected,1e-9)
        return cap,force,spin
    cases=0
    for load,grip,hz in product((0,10000,40000),(.15,.5,.85),(30,60,120)):
        limit=load*grip*w['friction']
        for sign in (-1,1):
            v=sign*2
            spin=v/radius
            for speed,omega,torque,brake in [
                (v,spin,0,0),(0,0,sign*1000,0),(0,0,sign*100000,0),
                (v,spin,0,100000),(v,0,0,0),(0,spin,0,0)]:
                cap,force,new=solve(load,grip,speed,omega,torque,brake,1/hz)
                near(cap,limit,.01)
                assert abs(force)<=cap+.001 and abs(new)<100
                if speed and omega and not brake:
                    near(force,0,.01)
                    near(new,omega)
                if brake:
                    # The high-inertia PS14 can still be turning after
                    # one 120 Hz brake tick. No reversal or acceleration.
                    assert 0<=sign*new<abs(omega)
                    near(force,-sign*limit,.02)
                if torque:
                    assert sign*new>0 and (sign*force>0 if limit else force==0)
                    if abs(torque)==100000:
                        near(force,sign*limit,.02)
                if not torque and not brake and bool(speed)!=bool(omega):
                    assert (force*(omega*radius-speed)>0 if limit else force==0)
                cases+=1
    # Hold wheel torque constant to isolate reflected inertia. A larger
    # reduction slows the first tick in either direction at this torque.
    for sign in (-1,1):
        prior=float('inf')
        for ratio in sorted((r for r in gears if sign*r>0),key=abs):
            cap,force,new=solve(10000,.5,0,0,sign*1000,0,1/60,rotation=gears[ratio])
            assert 0<force*sign<cap and 0<new*sign<prior
            prior=abs(new)
    # Fresh samples at the same imposed load on each tyre.
    curves=[]
    for grip in (.15,.5,.85):
        curve=[]
        for torque in range(0,12001,250):
            cap,force,spin=solve(10000,grip,0,0,torque,0,1/60)
            assert not curve or force>=curve[-1][1]-.01
            curve.append([torque,force,spin*radius])
        near(force,cap,.01)
        curves.append(curve)
    return cases,curves


def run_fleet(path,archives=None):
    from mac_hydraulics import check_load
    from mac_drawbar import compare
    g=Retail(path)
    implements={}
    machines=fleet(archives,implements)
    if 'sc_b410' in implements:
        digger=implements['sc_b410']
        print('B410',valves(g,digger),'valve commands,',gimbals(g,digger),'tower poses passed')
    from playtest import retail
    retail(path,machines)
    for name,(item,source) in machines.items():
        samples=controls(g,item)
        print(name,check_load(g,item),"retail hydraulic load checks passed")
        moves=valves(g,item)
        holds=grades(g,item) if 'grade_hold' in item else 0
        print(name,samples,'drives,',motion_tests(g),'motion readings,',moves,'valve commands,',holds,'grade poses,',
              gimbals(g,item),'gimbal poses passed')
    from mac_tracks import pivot_sweep, track_tests
    for name,(item,_) in machines.items():
        if 'hydrostatic_drive' in item:
            print(name,track_tests(g,item),'paired track cases passed')
            print(name,'pivot degrees in 1 s (even, ends L/R, ends high, ends lateral 0.60)',
                  pivot_sweep(g,item,d9=name=='sc_d9'))
    trim_tests(g,machines['sc_d9'][0])
    moving_tests(g,machines)
    curves=wheel_tests(g,machines)
    from mac_courses import run as run_courses
    courses=run_courses(g,machines)
    compare(g,machines)
    if sys.platform=="darwin":
        from mac_soil import run_metal
        run_metal(path,machines,curves,g,courses["sc_t320"]["shoulder"]["residual"],
                  implements.get('sc_iron'),implements.get('sc_b410'))


def compose(axes,angles):
    # Apply the declared sequence in local coordinates.
    x,y,z,w=0,0,0,1
    for axis,angle in zip(axes,angles):
        a,b,c=(u*sin(angle/2) for u in axis['axis'])
        d=cos(angle/2)
        x,y,z,w=(w*a+x*d+y*c-z*b,w*b+y*d+z*a-x*c,w*c+z*d+x*b-y*a,w*d-x*a-y*b-z*c)
    return x,y,z,w


def gimbals(g,item):
    n=0
    for joint in item['joint']:
        axes=joint.get('axes')
        if not axes:
            continue
        samples=[]
        for a in axes:
            if a.get('set'):
                pin=next(j for j in item['joint'] if j['name']==a['reads'])
            else:
                pin=a
            samples.append([radians(pin[k]) for k in ('min_deg','max_deg')]+[0])
        for angles in product(*samples):
            result=g.gimbal(axes,compose(axes,angles),angles[0] if axes[0].get('set') else 0)
            for actual,expected in zip(result,angles):
                near(actual,expected,.0001)
            n+=1
    return n


def road(g,slope,side):
    # Four tiles along Z. Keep the layer tables beyond the expanded cell grid.
    g.put(SITE+0x2a28,'4i',0,-16,32,128)
    g.put(SITE+0x37a4,'3i',32,128,1)
    g.put(SITE+0x37c4,'ii',0,-16)
    for field,offset in [(0x3908,0x5000),(0x3f28,0x6000),(0x3f40,0x6100)]:
        g.put(SITE+field,'Q',CELLS+offset)
    samples=[]
    for row in range(128):
        z=(row-15.5)*.25
        bump=.10*max(0,1-abs(z-3)/.75)-.13*max(0,1-abs(z-8)/.9)
        for col in range(32):
            samples.append(10+slope*z+side*((col+.5)*.25-4)+bump)
    g.put(CELLS,'4096f',*samples)
    for row in range(128):
        near(g.ground(4.125,(row-15.5)*.25),samples[32*row+16])


def profile(g,driver,start,lip,left):
    print(int(start),g.width/2,*lip,*left,file=driver.stdin,flush=True)
    for line in driver.stdout:
        op,*values=line.split()
        if op=='target':
            assert len(values)==11
            return list(map(float,values))
        assert op=='ground'
        print(g.ground(*map(float,values)),file=driver.stdin,flush=True)
    raise RuntimeError('Sampler stopped unexpectedly')


def actuator(item,name):
    ram=next(r for r in item['ram'] if r['name']==name)
    key,_,sub=ram['joint'].partition('.')
    axis=next(j for j in item['joint'] if j['name']==key)
    group=axis.get('axes')
    if sub:
        axis=next(a for a in group if a['name']==sub)
    return axis,ram['rate_deg'],group


def drive_pass(g,driver,script,item,name,arm,smoothing,hz,speed,lag,course=None):
    # Model the unsolved parts explicitly. The carrier heaves and rolls
    # over a fixed road. Each joint follows part of its new position demand.
    slope,side=(.08,.02) if hz==30 else (-.08,-.02)
    if course:
        slope,side=course.slope,course.side
    road(g,slope,side)
    span,offset=arm
    keys={'sc_prairie':('height','cross_level'),'sc_g14':('raise','roll')}
    rams=[actuator(item,key) for key in keys.get(name,('hoist','roll'))]
    command=[0.,0.]
    measured=[0.,0.]
    errors=[]
    trace=[]
    dt=1/hz
    fraction=1-exp(-dt/lag) if lag else .7
    length=course.length if course else 12
    for tick in range(int(length*hz/speed)+1):
        z=tick*dt*speed
        design=10+slope*z
        pin,roll=map(radians,measured)
        heave,bank=course.motion(z) if course else (.025*sin(z*1.6),.01*sin(z*.9))
        y=design+heave+span*sin(pin)+offset*(cos(pin)-1)
        lip=(4,y,z)
        axes=orientation(0,roll+bank,0)
        body=[p-sum(o*v[k] for o,v in zip(g.origin,axes)) for k,p in enumerate(lip)]
        g.drive(g.ranges[0],{'travel':1,'smooth':int(smoothing and tick==0)})
        v,left,right,braking,state=g.motion(axes[2],(0,slope*speed,speed),(speed,speed))
        x0,_,z0=low_point(g,axes)
        on,lock,h,b=g.grade(axes,lip,design+slope*z0+side*x0,0,side,slope,held=not smoothing)
        target=profile(g,driver,tick==0,lip,axes[0])
        ready=(29 if tick==0 else 30) if smoothing else 0
        row=[dt,g.lever('travel')[0],g.lever('speed')[0],v,g.input_value(g.keys.index('smooth')),
             on,lock,h,b,*measured,*body,*axes[1],body[1]-g.ground(body[0],body[2]),command[0],
             ready,*target,left,right,braking,state]
        print(*row,file=script.stdin,flush=True)
        asks=list(map(float,script.stdout.readline().split()))
        assert len(asks)==2,(name,tick)
        trace.append(row+asks)
        for i,(axis,rate,group) in enumerate(rams):
            command[i],_=g.valve(axis,rate,command[i],measured[i],asks[i],dt,group=group)
            measured[i]+=fraction*(command[i]-measured[i])
        if tick>=hz:
            errors.append((y-design,g.width*(axes[0][1]-side/hypot(1,side))))
    if course:
        return trace,errors
    rms=[sqrt(sum(v*v for v in axis)/len(errors)) for axis in zip(*errors)]
    peak=max(abs(v) for pair in errors for v in pair)
    print(name,'Smooth' if smoothing else 'AUTO',hz,'Hz',lag or 'fast',len(trace),'ticks, RMS centre/bank and peak (mm)',
          *(round(v*1000,1) for v in (*rms,peak)),flush=True)
    # A disabled lift could stay within the peak bound just from the
    # prescribed chassis motion. Require corrections in both directions.
    for requests in zip(*(row[-2:] for row in trace)):
        assert min(requests)<-.001 and max(requests)>.001,(name,min(requests),max(requests))
    assert rms[0]<.025 and rms[1]<.025 and peak<.06,(name,rms,peak)
    return trace


ARMS={'sc_d9':(3.9,.19),'sc_g14':(2.675,-.9),'sc_prairie':(-1.996,-.645),'sc_pb600':(1.379,0)}


def moving_tests(g,machines):
    lua=os.environ.get('LUA','lua')
    luau=os.environ.get('LUAU') or shutil.which('luau')
    fixture=HERE/'retail_pass.lua'
    pipes=dict(text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    with tempfile.TemporaryDirectory() as temp:
        exe=Path(temp)/'profiles'
        step=Path(temp)/'step.lua'
        replay=Path(temp)/'replay.luau'
        subprocess.run(['c++','-std=c++17',HERE/'game_ground.cpp','-o',exe],check=True)
        with subprocess.Popen([exe,'--passes'],**pipes) as driver:
            for name,arm in ARMS.items():
                if name not in machines:
                    continue
                item,source=machines[name]
                g.tool(item)
                g.seat(item)
                step.write_text(source)
                for smooth,(hz,speed,lag) in product((True,False),((30,1.03,0),(60,1.78,0),(60,1.78,.15))):
                    with subprocess.Popen([lua,fixture,name,step],**pipes) as script:
                        trace=drive_pass(g,driver,script,item,name,arm,smooth,hz,speed,lag)
                    assert script.returncode==0
                    if luau:
                        data=',\n'.join('{'+','.join(map(str,row))+'}' for row in trace)
                        replay.write_text('local replay={'+data+'}\nlocal arg={"'+name+
                                          '",assert(loadstring([====['+source+']====]))}\n'+fixture.read_text())
                        subprocess.run([luau,replay],check=True)
        assert driver.returncode==0
    if luau:
        print('Packaged lift and roll requests matched Luau replay')


if __name__=='__main__':
    path=Path(sys.argv[1])
    basics(path)
    run_fleet(path,sys.argv[2:])
