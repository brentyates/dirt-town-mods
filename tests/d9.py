"""Inspect D9 packed geometry and run the links through their travel."""
from math import dist, hypot, isclose, radians, sin, cos, tan
from pathlib import Path
from struct import iter_unpack, unpack_from
import sys
import tomllib

root=Path(sys.argv[1])
item=tomllib.loads((root/'d9.toml').read_text())
rig=tomllib.loads((root/item['model']['rig']).read_text())
mesh=(root/item['model']['file']).read_bytes()
_,_,n,g,nv,ni=unpack_from('<4s5I',mesh)
assert n==128 and g<=2048 and ni//3>=38000
parts={}
for i in range(n):
    key,parent,*pose=unpack_from('<32si7f',mesh,24+64*i)
    assert isclose(hypot(*pose[3:]),1,abs_tol=.0001)
    parts[key.rstrip(b'\0').decode()]=(parent,pose[:3],i)
v=24+64*n+20*g
idx=v+28*nv
drawn=0
extents={}
knife=[]
shoe_nodes={parts[row['node']][2] for row in rig['track']}
shoe_faces={}
for i in range(g):
    node,slot,start,size,base=unpack_from('<5I',mesh,24+64*n+20*i)
    assert node<n and slot in (5,10) and start==drawn and size%3==0
    assert base+max(unpack_from(f'<{size}I',mesh,idx+start*4))<nv
    # Hydraulic parts use local +Z along the bore.
    low,high=extents.get(node,(100,-100))
    for j in set(unpack_from(f'<{size}I',mesh,idx+start*4)):
        z,=unpack_from('<f',mesh,v+(base+j)*28+8)
        if node==parts['blade'][2]:
            x,y,z=unpack_from('<3f',mesh,v+(base+j)*28)
            assert y>=-.0001
            if abs(y)<.0001:
                knife.append((x,z))
        if node in shoe_nodes:
            x,y=unpack_from('<2f',mesh,v+(base+j)*28)
            shoe_faces.setdefault(node,[]).append((abs(x),y))
        low,high=min(low,z),max(high,z)
    extents[node]=low,high
    drawn+=size
assert drawn==ni
assert sum(1 for r,g,b,a in iter_unpack('<24x4B',memoryview(mesh)[v:idx])
           if r==210 and 169<=g<=170 and b==3 and a==255)>.055*nv, 'fleet yellow missing'
for x,y,z,a,b,c in iter_unpack('<6f4x',memoryview(mesh)[v:idx]):
    assert hypot(x,y,z)<20 and abs(hypot(a,b,c)-1)<.001
assert (root/'sc_d9.jpg').read_bytes().startswith(b'\xff\xd8')
bodies=item['body']
for body,frame in zip(bodies,item['model']['frames'],strict=True):
    name=body['name']
    assert name==frame['body'] and dist(frame['at'],parts[name][1])<.0001
    assert dist(frame['at'],body.get('origin',[0,0,0]))<.0001

assert sum(b['mass'] for b in bodies)==50684
height=sum(b['mass']*b['center_of_mass'][1] for b in bodies)/50684
assert 1.05<height<1.06
belly,rear,front,left,right=bodies[0]['shape'][:5]
floor=belly['at'][1]-belly['box'][1]
assert isclose(floor,.459)
for side,ramp,minimum in [(-1,rear,.80),(1,front,.87)]:
    angle=radians(ramp['rot_deg'][0])
    _,cy,cz=ramp['at']
    _,dy,dz=ramp['box']
    def bottom(z):
        return cy-dy*cos(angle)-z*sin(angle),cz-dy*sin(angle)+z*cos(angle)
    inner,seam=bottom(-side*dz)
    outer,end=bottom(side*dz)
    assert abs(inner-floor)<.001 and abs(seam-belly['at'][2]-side*belly['box'][2])<.001
    assert outer>minimum and (end-seam)*side>.55
track,=item['track_pair']
for truck in (left,right):
    assert abs(truck['at'][0])==track['x'] and truck['box'][0]<track['width']/2
    assert isclose(truck['at'][1]-truck['box'][1],.260)
assert track['radius']==track['axle_y'] and track['width']==.710
outer=track['x']+track['width']/2
for frame in bodies[1]['shape'][:2]:
    assert abs(frame['at'][0])-frame['box'][0]-outer>.025
assert track['x']-track['width']/2>belly['box'][0]
assert item['model']['inside']==['desk','drive_stick','blade_stick','foot_brake','tach']
assert all(parts[name][0]==parts['tractor'][2] for name in item['model']['inside'])
assert item['model']['lit']==['tach']
# Both grips and the dial should stay in view at the stock seat angle.
eye=item['seat'][0]['eye']
for name in ('drive_stick','blade_stick','tach'):
    x,_,z=parts[name][1]
    assert abs(x)+.035<(z-eye[2])*tan(radians(item['seat'][0]['fov_deg']/2))
assert set(item['scripts'])=={'step','cab','render'}
assert all((root/name).is_file() for name in item['scripts'].values())
assert shoe_faces.keys()==shoe_nodes
for vertices in shoe_faces.values():
    outside=max(x for x,y in vertices)
    plate=min(y for x,y in vertices if x>outside-.0005)
    tip=min(y for x,y in vertices)
    assert isclose(2*outside,track['width'],abs_tol=.0001)
    assert isclose(plate-tip,.084,abs_tol=.0001)
print('D9 neutral mass centre height and belly clearance (m)',round(height,4),floor)
assert item['engine'][0]['power']==328000
valves={r['name']:r for r in item['ram']}
def draw(name):
    r=valves[name]
    return radians(r['rate_deg'])*r['relief']
# The fixed counterweight frees hydraulic capacity for simultaneous
# grading and side casting without changing valve rates or engine power.
assert draw('hoist')+draw('roll') < 326000/.94 and max(map(draw,valves))<326000<item['engine'][0]['power']
assert [(r['rate_deg'],r['relief']) for r in item['ram']]==[
    (11,1320000),(11,1280000),(8.5,610000),(10,900000)]
assert [b['name'] for b in bodies]==['tractor','push','blade']
assert [b['name'] for b in bodies if 'cut' in b]==['blade']
assert bodies[2]['cut']['face']['width']==4.376 and item['grade_hold'][0]['tilt_lock']
assert len(rig['pinned_ram'])==6
lift,ball=item['joint']
level,yaw,roll,pitch=ball['axes']
assert level==dict(name='level',axis=[1,0,0],set=True,reads=lift['name'])
assert lift['axis']==[-1,0,0]
assert item['seat'][0]['float']==item['grade_hold'][0]['releases']=='float'
assert [(c['name'],c['key']) for c in item['control'] if c['kind']=='toggle']==[('float','N')]
face=bodies[2]['cut']['face']
assert face['at']==bodies[2]['origin']==bodies[2]['shape'][0]['at']==[0,.16,4.02]
assert item['grade_hold'][0]['edge']['width']==face['width']
assert all(-face['thickness']-.0001<=z<=.0001 for x,z in knife)
for station in (-2.188,-1.525,1.525,2.188):
    assert min(hypot(x-station,z) for x,z in knife)<.0001
# Static neutral-pose moments from a horizontal push at either corner.
# This bounds steady pull, and cannot predict a dynamic collision impulse.
pull=item['hydrostatic_drive'][0]['rimpull']
arm=face['width']/2
assert valves['rotate']['relief']>=.5*pull*arm
assert valves['rake']['relief']>=pull*abs(ball['at'][1]-face['at'][1])
weight=sum(b['mass']*9.81*(b['center_of_mass'][2]-lift['at'][2]) for b in bodies[1:3])
assert valves['hoist']['relief']>=weight+pull*abs(lift['at'][1]-face['at'][1])
float_load=(weight-valves['hoist']['float_relief'])/(face['at'][2]-lift['at'][2])
assert 10000<float_load<12000
print('D9 static yaw limit at corner (kN)',round(valves['rotate']['relief']/arm/1000))
def rotate(point,centre,angle,index=0):
    v=[x-y for x,y in zip(point,centre)]
    i,j=(index+1)%3,(index+2)%3
    a=radians(angle)
    v[i],v[j]=v[i]*cos(a)-v[j]*sin(a),v[j]*cos(a)+v[i]*sin(a)
    return [x+y for x,y in zip(v,centre)]

def sweep(axis):
    return [axis['min_deg']+(axis['max_deg']-axis['min_deg'])*i/10 for i in range(11)]

# Project gravity onto the track plane using the ballasted chassis and both front bodies.
# Assume full contact on a uniform slope with no external tool load. This
# estimates pitch stability only, not available grip or a climb rating.
half_run=(track['stations']-1)*track['spacing']/2
assert isclose(half_run,1.735,abs_tol=.001)
area=4*half_run*track['width']
print('D9 nominal area (m2), static ground pressure (kPa)',round(area,3),
      round(sum(b['mass'] for b in bodies)*9.81/area/1000,1))
assert track['compact_depth']==.36
assert (track['keyed'],track['longitudinal_friction'],track['lateral_friction'])==(1,2.25,.75)
assert track['rolling_resistance']==.045
ballast=bodies[0]['shape'][-1]
_,cy,cz=ballast['at']
w,h,d=ballast['box']
assert w<track['x'] and cy-h>.94 and cz-d>=-3.02
assert cz+d < -half_run-track['radius']
assert -3.21<extents[parts['tractor'][2]][0]<-3.1
assert item['recovery'][0]['at']==[0,1.26,-3.11]
for i,base in enumerate([0,1.04,.24]):
    com=(38032*base+5550*ballast['at'][i])/43582
    assert abs(com-bodies[0]['center_of_mass'][i])<.0005

def balance(hoist,edge):
    carrier,push=[b['center_of_mass'] for b in bodies[:2]]
    centres=[carrier,rotate(push,lift['at'],-hoist),mounted(edge,hoist)]
    return [sum(b['mass']*p[i] for b,p in zip(bodies,centres,strict=True))/50684
            for i in (1,2)]

def mounted(p,a):
    return rotate(rotate(p,ball['at'],a),lift['at'],-a)

def poses(name,pin):
    if name=='lift':
        for a in sweep(lift):
            yield rotate(pin,lift['at'],-a)
    elif name in ('brace','tilt'):
        for x in sweep(pitch):
            for z in sweep(roll):
                for y in sweep(yaw):
                    p=rotate(pin,ball['at'],x)
                    p=rotate(p,ball['at'],z,2)
                    yield rotate(p,ball['at'],y,1)
    else:
        raise AssertionError(name)

# Also check combined yaw, tilt and pitch at each lift position.
margins=[]
for edge in poses('tilt',bodies[2]['center_of_mass']):
    for angle in sweep(lift):
        y,z=balance(angle,edge)
        assert .50<(half_run+z)/(2*half_run)<.60
        margins.append((half_run+z-y*tan(radians(45)),half_run-z-y*tan(radians(40))))
uphill,downhill=map(min,zip(*margins))
print('D9 poses, minimum static margins (m), 45 deg up / 40 deg down',len(margins),uphill,downhill)
assert uphill>.70 and downhill>.45

def pin(name):
    parent,offset,_=parts[name]
    return [x+y for x,y in zip(item['model']['frames'][parent]['at'],offset)]

for pair in rig['pinned_ram']:
    assert pair['frame']==parts[pair['barrel']][0]!=parts[pair['rod']][0]
    a,b=pin(pair['barrel']),pin(pair['rod'])
    name=pair['barrel'].split('_')[0]
    if name=='lift':
        span=[dist(a,p) for p in poses(name,b)]
    else:
        # Measure in the moving frame. The levelling axis counter-rotates
        # the blade end of each cylinder as the whole frame lifts.
        span=[dist(a,rotate(p,ball['at'],angle)) for p in poses(name,b) for angle in sweep(lift)]
    back,barrel=extents[parts[pair['barrel']][2]]
    _,rod=extents[parts[pair['rod']][2]]
    assert min(span)>barrel and min(span)-rod>back
    assert max(span)<barrel+rod-.04, 'rod pulls out of cylinder'
    print('D9 pin range',pair['barrel'],round(min(span),3),round(max(span),3))

blade=bodies[2]['origin']
travel=[mounted(blade,a)[1] for a in sweep(lift)]
for a,h in zip(sweep(lift),travel):
    assert isclose(h,3.90*sin(radians(a))+.19*cos(radians(a))-.03,abs_tol=1e-6)
    for p in (ball['at'],bodies[2]['center_of_mass']):
        assert dist([u-v for u,v in zip(mounted(p,a),mounted(blade,a))],
                    [u-v for u,v in zip(p,blade)])<1e-6
# The mesh knife and the grade sampler share their origin. Compare the
# transformed ends against the analytic rise and centre through every pose.
count=0
for rake in sweep(pitch):
    for bank in sweep(roll):
        for slew in sweep(yaw):
            ends=[]
            for x in (-arm,arm):
                p=rotate([x,*blade[1:]],ball['at'],rake)
                p=rotate(p,ball['at'],bank,2)
                ends.append(rotate(p,ball['at'],slew,1))
            for a in sweep(lift):
                r,l=[mounted(p,a) for p in ends]
                assert isclose(dist(r,l),2*arm)
                assert isclose(l[1]-r[1],2*arm*sin(radians(bank)),abs_tol=1e-6)
                y=mounted(ball['at'],a)[1]-(.76*cos(radians(rake))+.72*sin(radians(rake)))*cos(radians(bank))
                assert isclose((r[1]+l[1])/2,y,abs_tol=1e-6)
                count+=1
print('D9 edge geometry passed',count,'poses')
print('D9 blade heights',min(travel),max(travel))
assert -.62<min(travel)<-.60 and 1.22<max(travel)<1.24
path=rig['path']['points']
segments=[(a,b,dist(a,b)) for a,b in zip(path,path[1:]+path[:1])]
length=sum(span for _,_,span in segments)
assert abs(length/43-.24)<.002

# The native renderer subtracts signed belt travel from the starting phase.
def shoe_at(phase,travel):
    remaining=(phase-travel)%length
    for a,b,span in segments:
        if remaining<span:
            dz,dy=((q-p)/span for p,q in zip(a,b))
            return (a[0]+remaining*dz,a[1]+remaining*dy),(dz,dy)
        remaining-=span
    raise AssertionError('shoe outside loop')

for s in (-1,1):
    shoes=[row for row in rig['track'] if row['side']==s]
    wheels=[row for row in rig['wheel'] if row['side']==s]
    assert len(shoes)==43 and len(wheels)==11
    assert parts[wheels[2]['node']][1][1]>1.65
    phases=sorted(row['phase_m'] for row in shoes)
    for k,phase in enumerate(phases):
        assert abs(phase-(k+.5)*length/43)<.0001
    ground=upper=0
    for row in shoes:
        _,(_,y,z),index=parts[row['node']]
        phase=row['phase_m']
        point,tangent=shoe_at(phase,0)
        assert dist(point,(z,y))<.0001, 'shoe jumped from its mesh position'
        if abs(z)<.7:
            for step in (.04,-.04):
                (next_z,_),_=shoe_at(phase,step)
                if y<.2:
                    assert abs(next_z-z+step)<.0001, 'ground shoe must oppose travel'
                    ground+=1
                else:
                    assert (next_z-z)*step>0, 'return shoe must follow travel'
                    upper+=1
        # Local +Z follows the path. A flipped tangent puts the cleat inside.
        qx,qy,qz,qw=unpack_from('<4f',mesh,24+64*index+48)
        assert dist(tangent,(1-2*(qx*qx+qy*qy),2*(qy*qz-qx*qw)))<.0001
        assert dist(point,shoe_at(phase,length)[0])<.0001
    assert ground and upper
    for row in shoes+wheels:
        assert parts[row['node']][0]==-1 and abs(parts[row['node']][1][0]-s*1.125)<1e-6
assert len({r['node'] for r in rig['track']+rig['wheel']})==108
drive,=item['hydrostatic_drive']
assert drive['rimpull']==965000
assert 1.9<drive['rimpull']/(sum(b['mass'] for b in bodies)*9.81)<2
assert [c['name'] for c in item['control'][:3]]==['travel','steering','brake']
assert item['filter']==[dict(name='mixer',throttle='travel.value',steer='steering.value')]
assert (drive['left'],drive['right'],drive['brake'])==('mixer.left','mixer.right','brake.value')
governor=item['engine'][0]['governor']
assert governor['range']=='speed.position' and governor['demand']==drive['name']+'.push'
assert min(governor['range_rpm'])+governor['load_rpm']==item['engine'][0]['rated_rpm']
assert item['engine_voice'][0]['turbo']<=.08
assert (drive['stroke_s'],drive['pivot_speed'],drive['turn_speed'])==(.40,.57,.43)
assert drive['brake_rise_s']==.14
assert drive['range']['share']=='speed.value'
selector,=(c for c in item['control'] if c['kind']=='select')
assert [round(drive['top_speed']*3.6*f,1) for f in selector['positions']]==[3.8,6.6,11.6]
assert {c['name']:c.get('key') for c in item['control'] if c['kind']=='press'}=={'square':'Z','smooth':'Left Shift + /'}
assert all(c['name']!='rip' for c in item['control'])
keys=[k.strip() for c in item['control'] for k in c.get('key','').split('/') if k.strip()]
assert len(keys)==len(set(keys)) and not {'1','2','3',',','.'}.intersection(keys)
print('D9 packed model, chassis, tracks, ballast, blade and ranges passed',ni//3,'triangles')
