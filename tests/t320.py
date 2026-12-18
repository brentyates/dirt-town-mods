"""Static T320 assembly checks on the packaged item and mesh, in metres."""
from math import radians, sin, cos, dist, hypot, pi, asin, atan, sqrt
import re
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
part_names = []
mesh_half_width = {}
carrier_points = set()
for i in range(n):
    name, parent, *xyzq = unpack_from('<32si7f', raw, 24+i*64)
    part_names.append(name.rstrip(b'\0').decode())
    parts[part_names[-1]] = (parent, xyzq[:3])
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
    name=part_names[part]
    if name.startswith('flight') or name=='bar':
        for k in set(unpack_from(f'<{size}I',raw,i0+start*4)):
            x,y,z=unpack_from('<3f',raw,v0+(base+k)*28)
            # Exclude the wider pivot, cylinder eyes and arch supports.
            if name!='bar' or z+parts[name][1][2]<-7.2:
                mesh_half_width[name]=max(mesh_half_width.get(name,0),abs(x))
    assert base+max(unpack_from(f'<{size}I',raw,i0+start*4))<nv
bodies={b['name']:b for b in item['body']}
carrier,bar=item['body'][:2]
boom=item['joint'][0]
assert boom['kind']=='gimbal' and boom['parent']=='carrier' and boom['child']=='bar'
roll,lift=boom['axes']
assert roll==dict(name='bank',axis=[0,0,1],min_deg=-6,max_deg=6)
assert lift==dict(name='lift',axis=[1,0,0],min_deg=-63,max_deg=7)
assert len(item['joint'])==len(bodies)-1==11
assert len(item['ram'])==12
for b,f in zip(item['body'],item['model']['frames'],strict=True):
    assert b['name']==f['body'] and dist(parts[b['part']][1],f['at'])<.0001
    assert f['at']==b.get('origin',[0,0,0])
axes={j['name'] for j in item['joint'][1:]} | {'boom.bank','boom.lift'}
assert axes=={r['joint'] for r in item['ram']}
rams={r['name']:r for r in item['ram']}
for key,axis,rate in [('roll','bank',6),('hoist','lift',8)]:
    assert rams[key]['joint']=='boom.'+axis and rams[key]['rate_deg']==rate
peak=sum(r['relief']*(r['rate'] if 'rate' in r else radians(r['rate_deg'])) for r in item['ram'])
assert peak<=item['engine'][0]['power']
track,=item['track_pair']
drive,=item['hydrostatic_drive']
assert (track['keyed'],track['longitudinal_friction'],track['lateral_friction'])==(1,2.25,.95)
assert drive['stroke_s']==.54 and drive['rimpull']==385000
control={c['name']:c for c in item['control']}
assert control['speed']==dict(name='speed',kind='select',positions=[.05,.14,1.],start=1)
assert drive['range']=={'share':'speed.value'} and drive['top_speed']==2.5
assert control['dig']['key']=='M' and control['dig']['kind']=='toggle'
assert control['travel']['key']=='Up / Down' and control['travel']['ends']==['reverse','forward']
assert item['filter'][0]['throttle']=='travel.value'
assert (drive['left'],drive['right'])==('mixer.left','mixer.right')
assert control['bank']['key']=='A / D'
assert not {c.get('key') for c in item['control']} & {'/',',','.'}
hold,=item['grade_hold']
assert hold['name']=='drain' and hold['body']=='carrier' and hold['edge']['body']=='bar'
assert hold['step']==.02 and hold['offset_max']==3 and not hold['tilt_lock']
assert len(rig['track'])==96 and len(rig['wheel'])==22
assert all(e['node'] in parts for e in rig['track']+rig['wheel'])
width=bar['cut']['face']['width']
assert width==hold['edge']['width']==1 and bar['cut']['face']['at']==bar['origin']
inside=track['x']-track['width']/2
assert inside-width/2>=.5999
assert max(abs(b['at'][0])+b['box'][0] for b in bar['shape'])==width/2
assert bar['shape'][1]['box'][0]==width/2
assert bar['shape'][-1]['box'][0]==.46
assert .50<=mesh_half_width['bar']<.52
assert len(rig['pinned_ram'])==2

# The carrier collision boxes omit the outer portion of the running tracks.
# Check the pan and ladder against the full shoe width, including the idler arcs.
apron,floor,wall,end=carrier['shape'][-4:]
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

# Apply the bar pitch around X then the outer yoke bank around Z.
_,py,pz=boom['at']
def rotate(pt,t,bank=0):
    x,y,z=pt
    y,z=y-py,z-pz
    h=y*cos(t)-z*sin(t)
    return x*cos(bank)-h*sin(bank),py+x*sin(bank)+h*cos(bank),pz+z*cos(t)+y*sin(t)

def gap(a,b,t=0,bank=0):
    x,y,z=rotate(a['at'],t,bank)
    u,v,w=b['at']
    i,j,k=a['box']
    l,m,n=b['box']
    t+=radians(a.get('rot_deg',[0])[0])
    c,s=cos(t),sin(t)
    cb,sb=cos(bank),sin(bank)
    dx,dy,dz=x-u,y-v,z-w
    # Face normals alone give a conservative separating-axis test.
    h=abs(c)*j+abs(s)*k
    if 'rot_deg' in b:
        # The receiving apron has its own inclined face.
        a=radians(b['rot_deg'][0])
        for_y,for_z=cos(a),sin(a)
        gaps=[]
        for ny,nz,half in ((for_y,for_z,m),(-for_z,for_y,n)):
            span=abs(sb*ny)*i+abs(cb*c*ny+s*nz)*j+abs(-cb*s*ny+c*nz)*k
            gaps.append(abs(dy*ny+dz*nz)-span-half)
        for nx,ny,nz,half in ((-sb*c,cb*c,s,j),(sb*s,-cb*s,c,k)):
            span=abs(nx)*l+abs(ny*for_y+nz*for_z)*m+abs(nz*for_y-ny*for_z)*n
            gaps.append(abs(dx*nx+dy*ny+dz*nz)-span-half)
        return max(abs(dx)-cb*i-abs(sb)*h-l,*gaps)
    flat=abs(sb)*l+cb*m
    vertical=cb*dy-sb*dx
    return max(abs(dx)-cb*i-abs(sb)*h-l, abs(dy)-abs(sb)*i-cb*h-m,
               abs(dz)-abs(s)*j-abs(c)*k-n,
               abs(cb*dx+sb*dy)-i-cb*l-abs(sb)*m,
               abs(c*vertical+s*dz)-j-abs(c)*flat-abs(s)*n,
               abs(-s*vertical+c*dz)-k-abs(s)*flat-abs(c)*n)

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
    assert 'cut' in f and f['grains'] and len(f['shape'])==4
    assert f['inertia_box']==[.47,.117,.074]
    # The back, lip and two cheeks fit the same swept envelope at every phase.
    for box in f['shape']:
        for x,h,o,limit in zip(box['at'],box['box'],f['origin'],f['inertia_box']):
            assert abs(x-o)+h<=limit+1e-6
    back,lip,left,right=f['shape']
    assert back['at'][2]<f['origin'][2]<lip['at'][2] and lip['at'][1]<f['origin'][1]
    assert left['at'][0]<-.4 and right['at'][0]>.4
    assert abs(mesh_half_width[f['part']]-f['shape'][0]['box'][0])<.001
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
            path.append(dict(at=[0,y,z],box=f['inertia_box']))
# Include straight runs and the gap at the static lip around the tail.
for k in range(51):
    for y in (1.085,2.275):
        path.append(dict(at=[0,y,-8.55+k*.1],box=path[0]['box']))
lip=min(gap(b,a) for b in bar['shape'] for a in path)
assert lip>.012,lip
deck=bar['shape'][3]
upper=bodies['flight3']['shape'][0]
deck_y=deck['at'][1]+deck['box'][1]
assert .02<upper['at'][1]-upper['box'][1]-deck_y<.03
assert deck['box'][0]>=upper['box'][0]-.01 and bar['grains']
assert deck['at'][2]-deck['box'][2]<=-8.55 and deck['at'][2]+deck['box'][2]>=pz
assert floor['grains'] and bodies['sweep']['grains']
script=(folder/'trench.luau').read_text()
speed=float(re.search(r'local chainSpeed = ([0-9.]+)',script)[1])
assert speed<min(rams[f'feed{i}_ram']['rate'] for i in range(1,5))
clearance=100
poses=0
margin=inside
# Rolling around Z preserves Z separation. Include the full drive arc
# and the nearby straight run at both roll stops and at intermediate banks.
tools=bar['shape']+[p for p in path if p['at'][2]>-5.15]
for deg in range(lift['min_deg'],lift['max_deg']+1):
    a=radians(deg)
    for bank in (-6,-3,0,3,6):
        poses+=1
        r=radians(bank)
        # Bound the full lateral sweep relative to the two inner track
        # edges, including the rear shoe at maximum bank and pitch.
        for tool in bar['shape']+path:
            x=rotate(tool['at'],a,r)[0]
            w,h,d=tool['box']
            angle=a+radians(tool.get('rot_deg',[0])[0])
            extent=abs(x)+w*cos(r)+abs(sin(r))*(h*abs(cos(angle))+d*abs(sin(angle)))
            margin=min(margin,inside-extent)
        for ram in rig['pinned_ram']:
            p,base=parts[ram['barrel']]
            q,pin=parts[ram['rod']]
            assert (p,q)==(0,1)
            far=rotate([u+v for u,v in zip(pin,bar['origin'])],a,r)
            assert 2.25<dist(base,far)<3.98
        for tool in tools:
            clearance=min(clearance,min(gap(tool,other,a,r) for other in fixed))
assert clearance>.04,clearance
assert margin>0,margin
print('T320 1 m cut, minimum lateral margin inside track lines (m)',round(margin,3))
shoe=bar['shape'][-1]
for i in range(1,13):
    depth=i*.25
    t=atan(.117/5.074)-asin((1.68+depth-.595)/hypot(5.074,.117))
    lowest=min(rotate(p['at'],t)[1] for p in path)-.117*cos(t)+.074*sin(t)
    assert abs(lowest+depth)<.001
    tilt=t+radians(shoe['rot_deg'][0])
    shoe_y=rotate(shoe['at'],t)[1]-shoe['box'][1]*abs(cos(tilt))-shoe['box'][2]*abs(sin(tilt))
    assert shoe_y>lowest,(depth,shoe_y)
    # Project a point at the inner face of the last guide tangent into
    # the pan. Speed loss, bank and impacts are separate from pitch.
    endplate=bar['shape'][-2]
    theta=-radians(endplate['rot_deg'][0])
    _,y,z=endplate['at']
    _,h,d=endplate['box']
    _,y,z=rotate([0,y+h*cos(theta)+d*sin(theta),z-h*sin(theta)+d*cos(theta)],t)
    angle=theta+atan(d/(.774-h))-t
    for speed_fraction in (1,.90):
        v=speed*speed_fraction
        flight=(floor['at'][2]-floor['box'][2]-z)/(v*cos(angle))
        above=y+v*sin(angle)*flight-4.905*flight**2-1.18
        assert above>0,(depth,speed_fraction,above)
        landing=z+v*cos(angle)*(v*sin(angle)+sqrt((v*sin(angle))**2+19.62*(y-1.18)))/9.81
        assert abs(landing-paddle['at'][2])<paddle['box'][2],(depth,landing)
print('T320 nominal depths and',poses,'boom poses passed, clearances in mm',round(lip*1000),round(clearance*1000))
