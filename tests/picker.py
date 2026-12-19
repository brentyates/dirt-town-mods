from math import radians, degrees, sin, cos, dist, hypot, atan2
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
import tomllib

folder=Path(sys.argv[1])
item=tomllib.loads((folder/'r30.toml').read_text())
rig=tomllib.loads((folder/item['model']['rig']).read_text())
raw=(folder/item['model']['file']).read_bytes()
_,_,n,groups,nv,ni=unpack_from('<4s5I',raw)
parts={}
for i in range(n):
    name,parent,*xyzq=unpack_from('<32si7f',raw,24+i*64)
    parts[name.rstrip(b'\0').decode()]=(parent,xyzq[:3])
    assert abs(sum(x*x for x in xyzq[3:])-1)<.0001
first=24+64*n
v0=first+20*groups
i0=v0+28*nv
# Measure the actual local Z extent of the telescoping parts in the ZIP.
names=list(parts)
lengths={}
rear=[]
visible=set()
for i in range(groups):
    part,slot,start,size,base=unpack_from('<5I',raw,first+i*20)
    assert part<n and slot in (5,10) and start+size<=ni and size%3==0
    indices=unpack_from(f'<{size}I',raw,i0+start*4)
    assert base+max(indices)<nv
    key=names[part]
    if key in ('arm','rake'):
        visible.update((key,*unpack_from('<3f',raw,v0+(base+j)*28)) for j in set(indices))
    if key=='carrier':
        rear.extend(p for j in set(indices)
                    if (p:=unpack_from('<3f',raw,v0+(base+j)*28))[2]<-2.56)
    if key.endswith(('_case','_rod')):
        end=max(unpack_from('<f',raw,v0+(base+j)*28+8)[0] for j in set(indices))
        lengths[key]=max(lengths.get(key,0),end)

bodies={b['name']:b for b in item['body']}
joints={j['name']:j for j in item['joint']}
rams={r['joint']:r for r in item['ram']}
assert list(bodies)==['carrier','boom','box','arm','rake']
assert [(j['parent'],j['child']) for j in item['joint']]==[
    ('carrier','boom'),('boom','box'),('box','arm'),('arm','rake')]
assert set(rams)==set(joints) and all(j['axis']==[-1,0,0] for j in joints.values())
assert all(j['min_deg']<0<j['max_deg'] for j in joints.values())
for b,f in zip(item['body'],item['model']['frames'],strict=True):
    assert b['name']==f['body'] and f['at']==b.get('origin',[0,0,0])
    assert dist(parts[b['part']][1],f['at'])<1e-5
for j in joints.values():
    if j['name']!='curl_pin':
        assert j['at']==bodies[j['child']]['origin']
mass=sum(b['mass'] for b in item['body'])
assert mass==30300
base=bodies['carrier']
assert base['mass']==25000 and base['center_of_mass']==[0,1.12,-.798]
# Combined inertia box, using the parallel-axis theorem for the fixed casting.
for measured,old,weight,offset in zip(base['inertia_box'],[1.25,.95,2.15],[1.1,.34,.20],[0,0,1.78]):
    assert abs(measured**2-(.90*old**2+.10*weight**2+3*.90*.10*offset**2))<.00002
tails=[lamp for lamp in item['lamp'] if lamp.get('kind')=='tail']
assert len(tails)==2
for lamp in tails:
    x,y,z=lamp['at']
    assert any(abs(u-x)<.09 and abs(v-y)<.06 and 0<w-z<.01 for u,v,w in rear)
    assert any(abs(u-x/abs(x)*1.10)<.01 and v<.99 for u,v,w in rear)
assert all(abs(x)<1.12 and y>.87 and z>-2.66 for x,y,z in rear)

box=bodies['box']
assert 'cut' in box and 'friction' not in box and 'solver' not in box and 'grains' not in box
tines=sorted((s for s in box['shape'] if s['at'][2]>4.7 and s['box'][0]<.04),key=lambda s:s['at'][0])
bars=sorted((s for s in box['shape'] if 3.5<s['at'][2]<3.65 and s['box'][1]<.06),key=lambda s:s['at'][0])
assert len(tines)==len(bars)==12
for tine,bar in zip(tines,bars):
    assert tine['at'][0]==bar['at'][0] and bar['box'][0]==.0475
    assert not tine.get('grains') and not bar.get('grains')
walls=[s for s in box['shape'] if s not in bars+tines]
assert len(walls)==6 and all(s.get('grains') for s in walls)
gaps=[b['at'][0]-a['at'][0]-a['box'][0]-b['box'][0] for a,b in zip(tines,tines[1:])]
assert max(gaps)<.20 and min(gaps)>.15
track,=item['track_pair']
half=track['x']+track['width']/2
assert max(abs(s['at'][0])+s['box'][0] for s in box['shape'])>half+.10

def turn(p,pin,angle):
    a=radians(angle)
    z,y=p[0]-pin[0],p[1]-pin[1]
    return pin[0]+z*cos(a)-y*sin(a),pin[1]+z*sin(a)+y*cos(a)

lift=(joints['lift_pin']['at'][2],joints['lift_pin']['at'][1])
curl=(joints['curl_pin']['at'][2],joints['curl_pin']['at'][1])

def place(p,body,a,b):
    if body=='carrier': return p
    return turn(turn(p,curl,b) if body=='box' else p,lift,a)

def rect(shape,body='carrier',a=0,b=0):
    _,y,z=shape['at']
    _,h,d=shape['box']
    t=radians(shape.get('rot_deg',[0])[0])
    out=[]
    for u,v in ((-1,-1),(-1,1),(1,1),(1,-1)):
        out.append(place((z+v*d*cos(t)+u*h*sin(t),y-v*d*sin(t)+u*h*cos(t)),body,a,b))
    return out

def gap(a,b):
    best=-1e9
    for poly in (a,b):
        for i in range(4):
            dz,dy=poly[i][0]-poly[i-1][0],poly[i][1]-poly[i-1][1]
            l=hypot(dz,dy)
            m,k=-dy/l,dz/l
            p=[z*m+y*k for z,y in a]
            q=[z*m+y*k for z,y in b]
            best=max(best,min(q)-max(p),min(p)-max(q))
    return best

carrier=bodies['carrier']['shape']
clear=1e9
for a in range(-6,53):
    for body in ('boom','box'):
        poses=[0] if body=='boom' else [k-a for k in range(-45,17,5) if -100<=k-a<=28]
        for b in poses:
            for shape in bodies[body]['shape']:
                moving=rect(shape,body,a,b)
                for fixed in carrier:
                    side=abs(shape['at'][0]-fixed['at'][0])-shape['box'][0]-fixed['box'][0]
                    clear=min(clear,max(side,gap(moving,rect(fixed))))
assert clear>.01,clear

origin=(box['origin'][2],box['origin'][1])
a=joints['lift_pin']['max_deg']
tip=(5.25,.06)
dumped=place(tip,'box',a,joints['curl_pin']['min_deg'])
assert place(origin,'box',a,-a)[1]>3.75 and dumped[1]>1.9
assert a+joints['curl_pin']['min_deg']<=-45
depth=[place(tip,'box',k,-k-4)[1] for k in (-6,0)]
assert depth[0]<-.35 and depth[1]<.05

def centre(a,load=3000,point=(3.6,.75),old=False):
    # Fixed payload in a level hopper, neutral rake. No soil deformation.
    total=[v*load for v in place(point,'box',a,-a)]
    for name,b in bodies.items():
        c=b.get('center_of_mass',b.get('origin',[0,0,0]))
        p=(c[2],c[1])
        if name=='boom': p=place(p,'boom',a,0)
        if name in ('box','arm','rake'): p=place(p,'box',a,-a)
        for i in range(2): total[i]+=p[i]*b['mass']
    ballast=2500 if old else 0
    return [(m-ballast*x)/(mass+load-ballast) for m,x in zip(total,(-2.40,1.12))]
reach=track['spacing']*(track['stations']-1)/2
balance=max(centre(a)[0] for a in range(-6,53))
assert reach-balance>1.4,balance
def tip_angle(a,old):
    z,y=centre(a,6575.2,(4.75,1.15),old)
    return degrees(atan2(reach-z,y))
for a in range(-6,53):
    assert tip_angle(a,False)>tip_angle(a,True)+4
    assert abs(centre(a,0)[0])<.30
print('R30 static front limit, 6.575 t on raised lip, degrees v3/v4',
      round(tip_angle(52,True),2),round(tip_angle(52,False),2))

arm_at=(bodies['arm']['origin'][2],bodies['arm']['origin'][1])
hand_at=(bodies['rake']['origin'][2],bodies['rake']['origin'][1])
# Follow the actual controller with unloaded rams through an open, pull and
# full return. Include the rendered side hardware in the open-pose check.
def sweep_poses():
    step=folder/item['scripts']['step']
    if not step.exists(): step=folder.parent/'picker.luau'
    with subprocess.Popen([sys.argv[2] if len(sys.argv)>2 else 'lua',Path(__file__).with_name('picker_host.lua'),step],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as host:
        s=e=0.
        for lever in (-1,1,-1):
            for frame in range(120):
                host.stdin.write(f'{1/30} 0 0 {s} {e} 0 0 {lever}\n')
                host.stdin.flush()
                _,_,a,b=map(float,host.stdout.readline().split())
                s+=a*rams['shoulder']['rate_deg']/30
                e+=b*rams['elbow']['rate_deg']/30
                if frame%3==2: yield s,e,lever<0 and frame==119
        host.stdin.close()
        assert host.wait()==0

floor=max(s['at'][1]+s['box'][1] for s in bars+tines)
radius=1.15
open_gap=1e9
pass_gap=1e9
inside=1e9
mesh_gap=1e9
for s,e,opened in sweep_poses():
    if opened:
        for name,x,y,z in visible:
            _,y0,z0=bodies[name]['origin']
            pt=(z+z0,y+y0)
            if name=='rake': pt=turn(pt,hand_at,e)
            _,height=turn(pt,arm_at,s)
            mesh_gap=min(mesh_gap,hypot(x,height-floor-radius)-radius)
    assert joints['shoulder']['min_deg']<s<joints['shoulder']['max_deg']
    assert joints['elbow']['min_deg']<e<joints['elbow']['max_deg']
    for name in ('arm','rake'):
        for shape in bodies[name]['shape']:
            poly=rect(shape)
            if name=='rake': poly=[turn(q,hand_at,e) for q in poly]
            poly=[turn(q,arm_at,s) for q in poly]
            if opened:
                # Sweep a centred 2.3 m sphere over the bars. Projecting
                # each collider across Z includes both inboard arms.
                bottom=min(pt[1] for pt in poly)-floor
                lateral=max(0,abs(shape['at'][0])-shape['box'][0])
                pass_gap=min(pass_gap,hypot(lateral,max(0,bottom-radius))-radius)
                if name=='rake': open_gap=min(open_gap,bottom)
            for other in box['shape']:
                side=abs(shape['at'][0]-other['at'][0])-shape['box'][0]-other['box'][0]
                inside=min(inside,max(side,gap(poly,rect(other))))
assert inside>.03,inside
print(f'R30 open rake {open_gap:.3f} m above bars, 2.30 m sphere margin {pass_gap:.3f} m, mesh vertex margin {mesh_gap:.3f} m')
assert open_gap>2.35 and pass_gap>.03 and mesh_gap>0

frames=[f['body'] for f in item['model']['frames']]
stroke={}
for ram in rig['pinned_ram']:
    base,p=parts[ram['barrel']]
    head,q=parts[ram['rod']]
    assert frames[base]==frames[ram['frame']] and head==base+1
    p=[x+y for x,y in zip(p,item['model']['frames'][base]['at'])]
    q=[x+y for x,y in zip(q,item['model']['frames'][head]['at'])]
    assert abs(p[0]-q[0])<1e-5
    joint=item['joint'][base]
    pin=(joint['at'][2],joint['at'][1])
    spans=[dist((p[2],p[1]),turn((q[2],q[1]),pin,k)) for k in range(joint['min_deg'],joint['max_deg']+1)]
    assert max(spans)/min(spans)<1.85
    case,rod=lengths[ram['barrel']],lengths[ram['rod']]
    assert case+rod>max(spans)+.015 and max(case,rod)<min(spans)-.08
    if joint['name']=='curl_pin':
        # The cross tube used to pass through the tilt rods when dumping.
        brace,=[b for b in bodies['boom']['shape'] if b['box'][0]>1]
        z0,y0=brace['at'][2],brace['at'][1]
        for k in range(joint['min_deg'],joint['max_deg']+1):
            z,y=turn((q[2],q[1]),pin,k)
            t=max(0,min(1,(z0-p[2])/(z-p[2])))
            assert abs(y0-(p[1]+t*(y-p[1])))>brace['box'][1]+.075
    stroke[ram['barrel'][2:-5]]=(min(spans),max(spans))
assert len(rig['pinned_ram'])==4 and set(stroke)=={'hoist','tip'}

drive,=item['hydrostatic_drive']
engine,=item['engine']
speed,=(c for c in item['control'] if c['kind']=='select')
assert speed==dict(name='speed',kind='select',positions=[.34,.6,1.0],start=1)
assert drive['range']=={'share':'speed.value'} and engine['power']==280000
assert (drive['left'],drive['right'])==('mixer.left','mixer.right')
assert drive['rimpull']==530000 and 1.75<drive['rimpull']/(mass*9.81)<1.80
assert sum(radians(r['rate_deg'])*r['relief'] for r in item['ram'])<1.75*engine['power']
keys=[k.strip() for c in item['control'] for k in (c.get('key','').split(' / ') if c.get('key')!='/' else ['/']) if k.strip()]
assert len(keys)==len(set(keys)) and not set(keys)&{'1','2','3'}
controls={c['name']:c for c in item['control']}
assert set(controls)=={'travel','steering','brake','speed','lift','curl','rake'}
# First key drives the positive direction.
assert controls['lift']['key']=='W / S'
assert controls['curl']['key']=='A / D' and controls['curl']['ends']==['dump','roll back']
assert controls['rake']['key']=='Q / E' and controls['rake']['ends']==['open','sweep in']

path=rig['path']['points']
length=sum(dist(a,b) for a,b in zip(path,path[1:]+path[:1]))
# Dirt Town subtracts signed belt travel from the starting phase.
segments=list(zip(path,path[1:]+path[:1]))
bottom=min(y for z,y in path)
assert any(a[1]==b[1]==bottom and b[0]>a[0] for a,b in segments)
for shoe in rig['track']:
    phase=shoe['phase_m']
    for start,end in segments:
        span=dist(start,end)
        if phase<=span:
            z,y=(u+(v-u)*phase/span for u,v in zip(start,end))
            assert dist(parts[shoe['node']][1][1:],(y,z))<1e-5
            break
        phase-=span
    else:
        raise AssertionError(shoe)
nodes=[row['node'] for row in rig['track']+rig['wheel']]
assert len(set(nodes))==len(nodes)
for side in (-1,1):
    phases=sorted(shoe['phase_m'] for shoe in rig['track'] if shoe['side']==side)
    assert all(abs(p-(i+.5)*length/len(phases))<.00001 for i,p in enumerate(phases))
    for row in rig['track']+rig['wheel']:
        if row['side']==side: assert abs(parts[row['node']][1][0]-track['x']*side)<1e-5
print(f'R30 {len(tines)} comb tines at {max(gaps):.2f} m gaps, cab clearance {clear:.3f} m, '
      f'lip {place(origin,"box",a,-a)[1]:.2f} m, dumped tips {dumped[1]:.2f} m, '
      f'rake to hopper {inside:.3f} m, balance {reach-balance:.2f} m behind the toe with 3 t raised')
