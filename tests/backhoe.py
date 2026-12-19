"""Packaged B410 pivot, daylight, stroke, reach and static balance checks."""
from itertools import combinations, product
from math import radians, sin, cos, dist, hypot, isclose
from pathlib import Path
import struct
import sys
import tomllib


def rotate(point,pivot,angle):
    """Rotate about positive X in Dirt Town's Y/Z plane."""
    y,z=point
    a,b=pivot
    c,s=cos(radians(angle)),sin(radians(angle))
    return a+(y-a)*c-(z-b)*s,b+(y-a)*s+(z-b)*c


def close(a,b):
    return dist(a,b)<.00001


def corners(shape):
    x,y,z=shape['at']
    a,b,c=map(radians,shape.get('rot_deg',[0,0,0]))
    assert not b and not (a and c)
    return [(x+i*cos(c)-j*sin(c),y+i*sin(c)+j*cos(a)*cos(c)-k*sin(a),z+j*sin(a)+k*cos(a))
            for i,j,k in product(*[(-w,w) for w in shape['box']])]


def separated(a,b):
    # Require a separating face normal at delivery, including tilted boxes.
    for shape in (a,b):
        for i in (1,2,4):
            axis=[x-y for x,y in zip(shape[i],shape[0])]
            p,q=([sum(x*y for x,y in zip(pt,axis)) for pt in s] for s in (a,b))
            if max(p)<min(q) or max(q)<min(p):
                return True
    return False


def check(folder):
    def read(name):
        return tomllib.loads((folder/name).read_text())
    manifest=read('mod.toml')
    entry,=manifest['item']
    assert entry['id']==manifest['id']=='sc_b410'
    spec=read(entry['file'])
    assert (folder/spec['scripts']['step']).is_file() and (folder/'sc_b410.jpg').is_file()
    bodies={b['name']:b for b in spec['body']}
    pins={name:b.get('origin',[0,0,0]) for name,b in bodies.items()}
    for first,second in combinations(bodies.values(),2):
        for a,b in product(first['shape'],second['shape']):
            assert separated(corners(a),corners(b)),(first['name'],second['name'])
    axes={}
    known={'tractor'}
    for joint in spec['joint']:
        assert joint['parent'] in known and joint['child'] not in known
        known.add(joint['child'])
        assert joint['at']==pins[joint['child']]
        for axis in joint.get('axes',[joint]):
            key=joint['name']+('.'+axis['name'] if axis is not joint else '')
            axes[key]=axis
            assert isclose(hypot(*axis['axis']),1)
    assert known==bodies.keys()
    assert len(spec['ram'])==len(axes)==8 and {r['joint'] for r in spec['ram']}==axes.keys()
    assert axes['tower.swing']['axis']==[0,-1,0] and axes['tower.boom_up']['axis']==[1,0,0]
    controls={c['name']:c['key'] for c in spec['control']}
    assert controls==dict(travel='Up / Down',steering='Left / Right',brake='Space',lift='W / S',
                          curl='A / D',slew='X / Z',dipper='Q / E',bucket='J / L',boom='I / K',
                          legs='U / H',stow='/')
    assert spec['road_drive'][0]['axles']==['front','rear'] and spec['road_drive'][0]['four_wheel_drive']
    assert all(a['y']==spec['wheels']['radius'] for a in spec['axle'])
    assert [k for k,b in bodies.items() if 'cut' in b]==['scoop','hoe']
    assert sum('face' in b.get('cut',{}) for b in bodies.values())==1

    # Mesh registration and parent-relative bind offsets.
    model=spec['model']
    assert {f['body']:f['at'] for f in model['frames']}==pins
    raw=(folder/model['file']).read_bytes()
    parts=[]
    for i in range(struct.unpack_from('<I',raw,8)[0]):
        label,parent,*local=struct.unpack_from('<32si3f',raw,24+64*i)
        name=label.rstrip(b'\0').decode()
        point=local if parent<0 else [a+b for a,b in zip(local,parts[parent][2])]
        if name in pins:assert parent==-1 and close(pins[name],point)
        parts.append((name,parent,point))
    bind={name:(parent,point) for name,parent,point in parts}
    rig=read(model['rig'])
    assert [name for name,_,_ in parts[:8]]==list(pins)
    for wheel,axle,s in zip(rig['road_wheel'],(a for a in spec['axle'] for _ in range(2)),[-1,1]*2,strict=True):
        assert close(bind[wheel['part']][1],[s*axle['track']/2,axle['y'],axle['z']])
    assert len(rig['pinned_ram'])==9
    for ram in rig['pinned_ram']:
        base,a=bind[ram['barrel']]
        end,b=bind[ram['rod']]
        assert base==ram['frame'] and end!=base and base>=0 and end>=0
        assert dist(a,b)>.5 and ram['up'] in ('x','z')
    for name in ('scoop','hoe'):
        body=bodies[name]
        floor,=[s for s in body['shape'] if s.get('mouth')]
        assert body['grains']
        if name=='hoe':
            face=body['cut']['face']
            _,y,z=floor['at']
            w,h,d=floor['box']
            assert close(face['at'],[0,y-h,z+d]) and face['width']==2*w
    # Both feet must support the frame on the same plane with a flat shoe.
    for side,name in ((1,'left'),(-1,'right')):
        shoe=bodies[name]['shape'][1]
        x,y=rotate(shoe['at'][:2],pins[name][:2],-120*side)
        assert abs(y-shoe['box'][1])<.012 and side*x>1.8
        assert shoe['rot_deg'][2]==120*side
    # Front bucket rolled back for carrying, then fully tipped at high lift.
    floor=bodies['scoop']['shape'][0]
    lip=(floor['at'][1]-floor['box'][1],floor['at'][2]+floor['box'][2])
    def front(lift,tilt):
        return rotate(rotate(lip,pins['scoop'][1:],-tilt),pins['loader'][1:],-lift)
    assert abs(front(-4.32,4.32)[0])<.015
    dump=front(73,-121)
    assert dump[0]>2.25 and front(-9,0)[0]<-.2

    def rear(b,d,c):
        edge=bodies['hoe']['cut']['face']['at'][1:]
        tip=rotate(edge,pins['hoe'][1:],-c)
        tip=rotate(tip,pins['stick'][1:],d)
        return rotate(tip,pins['boom'][1:],b)
    # Sample the controller's legal dig envelope. Angle limits exclude
    # folding the elbow through the rear axle at full boom drop.
    samples=[rear(b,d,c) for b,d,c in product(range(-120,4,3),range(0,130,3),range(-108,50,4))
             if b+d>=-23]
    depth=-min(p[0] for p in samples)
    reach=-min(z for y,z in samples if abs(y)<.05)+pins['boom'][2]
    assert 4<depth<4.35 and reach>5.4
    wheel=spec['wheels']['mass']
    mass=sum(b['mass'] for b in bodies.values())+4*wheel
    moment=sum(b['mass']*b.get('center_of_mass',b['shape'][0]['at'])[2] for b in bodies.values())
    front_z,rear_z=[a['z'] for a in spec['axle']]
    cg=(moment+2*wheel*(front_z+rear_z))/mass
    assert rear_z+.45<cg<front_z-.45
    assert (front_z-cg)*mass>2000*(lip[1]-front_z)
    print(f'B410 {mass} kg, unloaded CG z={cg:.2f} m, full dump lip {dump[0]:.2f} m, '
          f'kinematic depth {depth:.2f} m, ground reach from pivot {reach:.2f} m')


if __name__=='__main__':
    check(Path(sys.argv[1]))
