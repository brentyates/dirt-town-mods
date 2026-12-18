"""Check the private PB600 archive without storing a copy of the mesh."""
from math import cos, dist, hypot, isclose, radians, sin
from pathlib import Path
from struct import iter_unpack, unpack_from
import sys
import tomllib

root=Path(sys.argv[1])
item=tomllib.loads((root/'pb600.toml').read_text())
rig=tomllib.loads((root/item['model']['rig']).read_text())
mesh=(root/item['model']['file']).read_bytes()
_,_,n,g,nv,ni=unpack_from('<4s5I',mesh)
assert 180<=n<=1024 and g<=2048 and ni//3>=523541
parts={}
for i in range(n):
    key,parent,*pose=unpack_from('<32si7f',mesh,24+64*i)
    assert isclose(hypot(*pose[3:]),1,abs_tol=.0001)
    parts[key.rstrip(b'\0').decode()]=(parent,pose[:3],i)
v=24+64*n+20*g
idx=v+28*nv
drawn=0
for i in range(g):
    node,slot,start,size,base=unpack_from('<5I',mesh,24+64*n+20*i)
    assert node<n and slot in (5,10) and start==drawn and size%3==0
    assert base+max(unpack_from(f'<{size}I',mesh,idx+start*4))<nv
    drawn+=size
assert drawn==ni
for x,y,z,a,b,c in iter_unpack('<6f4x',memoryview(mesh)[v:idx]):
    assert hypot(x,y,z)<20 and abs(hypot(a,b,c)-1)<.001
assert (root/'sc_pb600.jpg').read_bytes().startswith(b'\xff\xd8')
bodies=item['body']
for body,frame in zip(bodies,item['model']['frames'],strict=True):
    name=body['name']
    assert name==frame['body'] and dist(frame['at'],parts[name][1])<.0001
    assert dist(frame['at'],body.get('origin',[0,0,0]))<.0001
assert len(bodies)==8 and len(item['joint'])==7
seen={'carrier'}
axes=set()
for joint in item['joint']:
    assert joint['parent'] in seen and joint['child'] not in seen
    seen.add(joint['child'])
    if joint['kind']=='gimbal':
        axes.update(joint['name']+'.'+a['name'] for a in joint['axes'] if not a.get('set'))
    else:
        assert abs(hypot(*joint['axis'])-1)<.0001
        axes.add(joint['name'])
assert axes=={r['joint'] for r in item['ram']} and len(axes)==len(item['ram'])
assert sum(radians(r['rate_deg'])*r['relief'] for r in item['ram'])<item['engine'][0]['power']
assert len(rig['pinned_ram'])==13
for pair in rig['pinned_ram']:
    assert pair['frame']==parts[pair['barrel']][0]!=parts[pair['rod']][0]

lift,ball=item['joint'][:2]
assert lift['axis']==[-1,0,0] and (lift['min_deg'],lift['max_deg'])==(-16.25,24.25)
assert ball['axes'][0]==dict(name='level',set=True,reads=lift['name'],axis=[1,0,0])
assert lift['at'][1]==ball['at'][1] and isclose(ball['at'][2]-lift['at'][2],1.379)
def pin(name):
    parent,offset,_=parts[name]
    return [a+b for a,b in zip(item['model']['frames'][parent]['at'],offset)]

# Sweep the new lift travel with the centre blade square. The ball
# translates the level blade and the push frame turns with the arms.
heights=[]
for i in range(163):
    angle=radians(lift['min_deg']+i*.25)
    def moved(point,frame):
        x,y,z=point
        dy,dz=y-lift['at'][1],z-lift['at'][2]
        if frame==0: return point
        if frame==2: dy,dz=0,1.379
        return x,y+dy*(cos(angle)-1)+dz*sin(angle),z+dz*(cos(angle)-1)-dy*sin(angle)
    heights.append(moved(bodies[2]['origin'],2)[1])
    for box in bodies[1]['shape']:
        x,y,z=box['at']
        _,h,d=box['box']
        assert min(moved((x,y-h,z+end),1)[1] for end in (-d,d))>.04
    for pair in rig['pinned_ram']:
        a,b=pair['barrel'],pair['rod']
        if not a.startswith('blade_'): continue
        span=dist(moved(pin(a),parts[a][0]),moved(pin(b),parts[b][0]))
        # Generator builds barrel and rod at .62 and .68 of neutral.
        assert .68<span/dist(pin(a),pin(b))<1.30, (a,angle,span)
assert -.08<min(heights)<-.068 and max(heights)>.87
print('PB600 square blade travel (m)',min(heights),max(heights))
track,=item['track_pair']
assert abs(2*track['x']+track['width']-4.2)<.001
path=rig['path']['points']
length=sum(dist(a,b) for a,b in zip(path,path[1:]+path[:1]))
assert abs(length-7*1.3547)<.02
for s in (-1,1):
    shoes=[row for row in rig['track'] if row['side']==s]
    wheels=[row for row in rig['wheel'] if row['side']==s]
    assert len(shoes)==72 and len(wheels)==6
    for k,row in enumerate(shoes):
        assert abs(row['phase_m']-(k+.5)*length/72)<.0001
    for row in shoes+wheels:
        assert parts[row['node']][0]==-1 and parts[row['node']][1][0]*s>0
assert len({r['node'] for r in rig['track']+rig['wheel']})==156
keys=[key.strip() for c in item['control'] for key in c.get('key','').split('/') if key.strip()]
assert len(set(keys))==len(keys)
assert not {'1','2','3',',','.'}.intersection(keys)
drive,=item['hydrostatic_drive']
assert (track['keyed'],track['longitudinal_friction'],track['lateral_friction'])==(.60,1.90,.80)
assert (drive['stroke_s'],drive['pivot_speed'],drive['turn_speed'])==(.52,.70,.82)
assert drive['rimpull']==92000 and item['engine'][0]['power']==295000
assert drive['range']['share']=='speed.value'
selector,=(c for c in item['control'] if c['name']=='speed')
assert [round(drive['top_speed']*3.6*f) for f in selector['positions']]==[4,8,23]
assert 'float_relief' in next(r for r in item['ram'] if r['name']=='lift_rear')
print('PB600 model, tracks, hydraulic rig, bodies and ranges passed',ni//3,'triangles')
