"""Static T320 assembly checks on the packaged item and mesh, in metres."""
from math import radians, sin, cos, dist, hypot, pi, asin, atan
from pathlib import Path
from struct import unpack_from
import sys
import tomllib

folder = Path(sys.argv[1])
item = tomllib.loads((folder/'t320.toml').read_text())
rig = tomllib.loads((folder/item['model']['rig']).read_text())
raw = (folder/item['model']['file']).read_bytes()
_, _, n, groups, nv, ni = unpack_from('<4s5I', raw)
parts = {}
carrier_points = set()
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
    if part==0:
        for k in set(unpack_from(f'<{size}I',raw,i0+start*4)):
            carrier_points.add(unpack_from('<3f',raw,v0+(base+k)*28))
    assert base+max(unpack_from(f'<{size}I',raw,i0+start*4))<nv
bodies={b['name']:b for b in item['body']}
carrier,bar=item['body'][:2]
boom=item['joint'][0]
assert boom['axis']==[1,0,0] and boom['child']=='bar'
assert len(item['joint'])==len(item['ram'])==len(bodies)-1==11
for b,f in zip(item['body'],item['model']['frames'],strict=True):
    assert b['name']==f['body'] and dist(parts[b['part']][1],f['at'])<.0001
    assert f['at']==b.get('origin',[0,0,0])
assert {j['name'] for j in item['joint']}=={r['joint'] for r in item['ram']}
peak=sum(r['relief']*(r['rate'] if 'rate' in r else radians(r['rate_deg'])) for r in item['ram'])
assert peak<=item['engine'][0]['power']
track,=item['track_pair']
drive,=item['hydrostatic_drive']
control={c['name']:c for c in item['control']}
assert control['speed']==dict(name='speed',kind='select',positions=[.05,.14,1.],start=1)
assert drive['range']=={'share':'speed.value'} and drive['top_speed']==2.5
assert control['dig']['key']=='/' and control['dig']['kind']=='toggle'
assert len(rig['track'])==96 and len(rig['wheel'])==22
assert all(e['node'] in parts for e in rig['track']+rig['wheel'])
assert bar['cut']['face']['width']==2 and bar['cut']['face']['at']==bar['origin']
assert track['x']-track['width']/2>1.09
assert len(rig['pinned_ram'])==2

# The carrier collision boxes omit the outer portion of the running tracks.
# Check the pan and ladder against the full shoe width, including the idler arcs.
floor,wall,end=carrier['shape'][-3:]
top=track['axle_y']+track['radius']
assert floor['at'][1]-floor['box'][1] >= top+.05
outer=track['x']+track['width']/2
ladder=[abs(x) for x,y,z in carrier_points if 0<y<top and -1.2<z<-.3 and abs(x)>1.76]
assert ladder and min(ladder)>outer+.04
for shape in (floor,wall,end):
    corner=tuple(a+b for a,b in zip(shape['at'],shape['box']))
    assert min(dist(p,corner) for p in carrier_points)<1e-5
paddle=bodies['sweep']['shape'][0]
assert .02<paddle['at'][1]-paddle['box'][1]-floor['at'][1]-floor['box'][1]<.03
assert abs(paddle['at'][2]-floor['at'][2])+paddle['box'][2]<floor['box'][2]
for j in item['joint'][-2:]:
    child=bodies[j['child']]
    assert child['origin']==j['at']==child['shape'][0]['at']==child['center_of_mass']

# Standard X-axis rotation around the trailing pivot.
_,py,pz=boom['at']
def rotate(pt,t):
    x,y,z=pt
    y,z=y-py,z-pz
    return x,py+y*cos(t)-z*sin(t),pz+z*cos(t)+y*sin(t)

def gap(a,b,t=0):
    x,y,z=rotate(a['at'],t)
    u,v,w=b['at']
    i,j,k=a['box']
    l,m,n=b['box']
    t+=radians(a.get('rot_deg',[0])[0])
    c,s=cos(t),sin(t)
    dy,dz=y-v,z-w
    return max(abs(x-u)-i-l,abs(dy)-abs(c)*j-abs(s)*k-m,
               abs(dz)-abs(s)*j-abs(c)*k-n,
               abs(c*dy+s*dz)-j-abs(c)*m-abs(s)*n,
               abs(-s*dy+c*dz)-k-abs(s)*m-abs(c)*n)

# Full cross-slide envelope includes the raised return.
fixed=carrier['shape'][:]
for name,dy in [('shuttle',0),('sweep',.26)]:
    box=bodies[name]['shape'][0]
    x,y,z=box['at']
    w,h,d=box['box']
    fixed.append(dict(at=[x+1.925,y+dy,z],box=[w+1.925,h+dy,d]))
    assert min(gap(fixed[-1],b) for b in carrier['shape'])>.01
assert gap(*fixed[-2:])>.02

joints={j['name']:j for j in item['joint']}
path=[]
for i in range(1,5):
    f=bodies[f'flight{i}']
    assert 'cut' in f and f['grains'] and f['shape'][0]['box']==[.985,.117,.074]
    assert f['origin']==f['shape'][0]['at']
    for k in range(480):
        a=pi*(k%240)/240
        if k<240:
            z,y=-8.55-.595*sin(a),1.68+.595*cos(a)
        else:
            z,y=-3.55+.595*sin(a),1.68-.595*cos(a)
        for name,offset in [(f'feed{i}',z-f['origin'][2]),(f'rise{i}',y-f['origin'][1])]:
            j=joints[name]
            assert j['min']<=offset<=j['max']
        if i==1:
            path.append(dict(at=[0,y,z],box=f['shape'][0]['box']))
# Include straight runs and the gap at the static lip around the tail.
for k in range(51):
    for y in (1.085,2.275):
        path.append(dict(at=[0,y,-8.55+k*.1],box=path[0]['box']))
lip=min(gap(b,a) for b in bar['shape'] for a in path)
assert lip>.012,lip
clearance=100
for deg in range(boom['min_deg'],boom['max_deg']+1):
    a=radians(deg)
    for ram in rig['pinned_ram']:
        p,base=parts[ram['barrel']]
        q,pin=parts[ram['rod']]
        assert (p,q)==(0,1)
        far=rotate([u+v for u,v in zip(pin,bar['origin'])],a)
        assert 2.25<dist(base,far)<3.98
    # Beyond 1.6 m down the bar no part reaches the carrier at these angles.
    for tool in bar['shape']+[p for p in path if p['at'][2]>-5.15]:
        clearance=min(clearance,min(gap(tool,other,a) for other in fixed))
assert clearance>.01,clearance
shoe=bar['shape'][-1]
for i in range(1,13):
    depth=i*.25
    t=atan(.117/5.074)-asin((1.68+depth-.595)/hypot(5.074,.117))
    lowest=min(rotate(p['at'],t)[1] for p in path)-.117*cos(t)+.074*sin(t)
    assert abs(lowest+depth)<.001
    tilt=t+radians(shoe['rot_deg'][0])
    shoe_y=rotate(shoe['at'],t)[1]-shoe['box'][1]*abs(cos(tilt))-shoe['box'][2]*abs(sin(tilt))
    assert shoe_y>lowest,(depth,shoe_y)
print('T320 nominal depths and 71 boom poses passed, clearances in mm',round(lip*1000),round(clearance*1000))
