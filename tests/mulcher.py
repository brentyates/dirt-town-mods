"""Static M800 assembly checks on the packaged item and mesh, in metres."""
from math import radians, sin, cos, dist, hypot
from pathlib import Path
from struct import unpack_from
import sys
import tomllib

folder = Path(sys.argv[1])
item = tomllib.loads((folder/'m800.toml').read_text())
rig = tomllib.loads((folder/item['model']['rig']).read_text())
raw = (folder/item['model']['file']).read_bytes()
_, _, n, groups, nv, ni = unpack_from('<4s5I', raw)
parts = {}
for i in range(n):
    name, parent, *xyzq = unpack_from('<32si7f', raw, 24+i*64)
    parts[name.rstrip(b'\0').decode()] = (parent, xyzq[:3])
    assert abs(sum(x*x for x in xyzq[3:])-1) < .0001
first = 24+64*n
v0 = first+20*groups
i0 = v0+28*nv
for i in range(groups):
    part, slot, start, size, base = unpack_from('<5I',raw,first+i*20)
    assert part<n and slot in (5,10) and start+size<=ni and size%3==0
    assert base+max(unpack_from(f'<{size}I',raw,i0+start*4))<nv
carrier, head, drum = item['body']
assert sum(b['mass'] for b in item['body'])==26000
assert head['mass']+drum['mass']==5250
boom, shaft = item['joint']
assert boom['axis']==[-1,0,0] and boom['child']==shaft['parent']=='head'
assert shaft['at']==head['origin']==drum['origin']==drum['center_of_mass']
assert shaft['axes'][0]['reads']==boom['name'] and shaft['axes'][0]['rod']=='set'
assert shaft['axes'][1]['name']=='flex' and item['ram'][1]['joint']=='shaft.flex'
for b,frame in zip(item['body'],item['model']['frames'],strict=True):
    assert frame['body']==b['name'] and dist(frame['at'],parts[b['part']][1])<1e-5
    assert 'cut' not in b

# Sweep the collision envelope. Rotation about X leaves the widths invariant.
_, pin_y, pin_z = boom['at']
def rotate(pt,t):
    x,y,z=pt
    y,z=y-pin_y,z-pin_z
    return x, pin_y+y*cos(t)+z*sin(t), pin_z+z*cos(t)-y*sin(t)

def separated(a,b,t):
    x,y,z=rotate(a['at'],t)
    u,v,w=b['at']
    i,j,k=a['box']
    l,m,n=b['box']
    t-=radians(a.get('rot_deg',[0])[0])
    c,s=cos(t),sin(t)
    dy,dz=y-v,z-w
    return max(abs(x-u)-i-l,abs(dy)-abs(c)*j-abs(s)*k-m,
               abs(dz)-abs(s)*j-abs(c)*k-n,
               abs(c*dy-s*dz)-j-abs(c)*m-abs(s)*n,
               abs(s*dy+c*dz)-k-abs(s)*m-abs(c)*n)

def shaft_gap(box):
    x,y,z=[a-b for a,b in zip(shaft['at'],box['at'])]
    u,v,w=box['box']
    a=-radians(box.get('rot_deg',[0])[0])
    dy=max(0,abs(cos(a)*y-sin(a)*z)-v)
    dz=max(0,abs(sin(a)*y+cos(a)*z)-w)
    return max(abs(x)-u-1.15,hypot(dy,dz)-.45)

for box in drum['shape']:
    assert box['at']==shaft['at'] and box['box'][0]==1.15
    assert .448<hypot(*box['box'][1:])<.450
radial = min(map(shaft_gap,head['shape']))
assert radial>.015, radial
clearance=100
for step in range(151):
    t=radians(boom['min_deg']+(boom['max_deg']-boom['min_deg'])*step/150)
    for body in (head,drum):
        for box in body['shape']:
            for other in carrier['shape']:
                clearance=min(clearance,separated(box,other,t))
    assert rotate(shaft['at'],t)[2]-.45>2.06
    for ram in rig['pinned_ram']:
        pa,base=parts[ram['barrel']]
        pb,pin=parts[ram['rod']]
        assert (pa,pb)==(0,1)
        far=rotate([p+q for p,q in zip(head['origin'],pin)],t)
        assert .94<dist(base,far)<1.55
assert clearance>.01,clearance
assert len(rig['pinned_ram'])==2
print('M800 151 lift poses, carrier and drum clearances (m)',round(clearance,3),round(radial,3))

track,=item['track_pair']
drive,=item['hydrostatic_drive']
assert drive['tracks']==track['name'] and drive['range']=={'share':'speed.value'}
assert item['engine'][0]['power']==470000 and drive['rimpull']==212000
selector,=[c for c in item['control'] if c['kind']=='select']
assert set(selector)=={'name','kind','positions','start'}
assert selector['start']==1
assert [round(3.6*drive['top_speed']*k,1) for k in selector['positions']]==[2.7,5.6,7.5]
assert len({c['key'] for c in item['control'] if 'key' in c})==7
steer,=[c for c in item['control'] if c['name']=='steering']
assert (steer['key'],steer['ends'],steer['pad'])==('Right / Left',['left','right'],'LS x')
assert item['filter'][0]['steer']=='steering.value'
assert (drive['left'],drive['right'])==('mixer.left','mixer.right')
path=rig['path']['points']
length=sum(dist(a,b) for a,b in zip(path,path[1:]+path[:1]))
nodes=[row['node'] for row in rig['track']+rig['wheel']]
assert len(set(nodes))==len(nodes)
for side in (-1,1):
    phases=sorted(shoe['phase_m'] for shoe in rig['track'] if shoe['side']==side)
    assert len(phases)==44 and all(abs(p-(i+.5)*length/44)<.00001 for i,p in enumerate(phases))
    assert len([w for w in rig['wheel'] if w['side']==side])==9
    for row in rig['track']+rig['wheel']:
        if row['side']==side: assert parts[row['node']][1][0]==track['x']*side
print('M800 88 shoes, 18 rollers, two pinned rams and three speed ranges passed')
