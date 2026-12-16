"""PS14 mechanical checks on the packaged TOML and DIGM. No game simulation."""
from math import cos, sin, radians, dist, atan2
from pathlib import Path
import struct
import tomllib
import sys


def rotated(p, origin, a):
    x, y, z = p
    _, cy, cz = origin
    return (x, cy + (y-cy)*cos(a) - (z-cz)*sin(a),
            cz + (y-cy)*sin(a) + (z-cz)*cos(a))


def separated(center, half, a, target, offset):
    # Separating axes for a rotated box against an axis-aligned box.
    x, y, z = center
    u, v, w = target['at']
    dx, dy, dz = x-u, y-v, z-w-offset
    i, j, k = half
    l, m, n = target['box']
    c, s = cos(a), sin(a)
    return max(abs(dx)-i-l, abs(dy)-m-abs(c)*j-abs(s)*k,
               abs(dz)-n-abs(s)*j-abs(c)*k,
               abs(c*dy+s*dz)-j-abs(c)*m-abs(s)*n,
               abs(c*dz-s*dy)-k-abs(s)*m-abs(c)*n)


def axle_pitch(t):
    # Wheel hubs on a level surface, following the same pivot geometry as the viewer.
    t = radians(t)
    a = atan2(.14*cos(t)-2.374*sin(t)-.14, 2.374*cos(t)+.14*sin(t)+5.626)
    return a, a+t


def check(folder):
    item = tomllib.loads((folder/'ps14.toml').read_text())
    bodies = {b['name']:b for b in item['body']}
    bail = bodies['bail']
    pin = next(j for j in item['joint'] if j['child']=='bail')
    axis = pin['at']
    assert axis==bail['origin'] and pin['parent']=='tractor' and pin['axis']==[1,0,0]
    assert pin['min_deg']==pin['start_deg']==0 and pin['max_deg']==61
    assert sum(b['mass'] for b in bodies.values())==30800
    hoist = next(r for r in item['ram'] if r['joint']==pin['name'])
    assert hoist['pump']=='hydraulics' and hoist['ask']=='bail_lift.value'
    control = next(c for c in item['control'] if c['name']=='bail_lift')
    assert control['key']=='J / K' and control['ends']==['raise bail','lower bail']
    assert {p['side'] for p in item['recovery']}=={'front','rear'}
    keys=[c['key'] for c in item['control'] if c['kind']!='select']
    assert len(set(keys))==len(keys)
    raw = (folder/item['model']['file']).read_bytes()
    count = struct.unpack_from('<I',raw,8)[0]
    nodes = [struct.unpack_from('<32si3f',raw,24+64*i) for i in range(count)]
    model = {n.rstrip(b'\0').decode():(i,parent,xyz) for i,(n,parent,*xyz) in enumerate(nodes)}
    for b in bodies.values():
        _,parent,position=model[b['part']]
        assert parent==-1 and dist(position,b.get('origin',[0,0,0]))<1e-5
    rig = tomllib.loads((folder/item['model']['rig']).read_text())
    cylinders = [c for c in rig['pinned_ram'] if c['barrel'].startswith('bail_')]
    assert len(cylinders)==2
    angles=[radians(i/10) for i in range(611)]
    for r in cylinders:
        _,fixed,cap=model[r['barrel']]
        _,moving,eye=model[r['rod']]
        assert fixed==model['tractor'][0] and moving==model['bail'][0]
        eye=[a+b for a,b in zip(axis,eye)]
        lengths=[dist(cap,rotated(eye,axis,a)) for a in angles]
        assert all(u>v for u,v in zip(lengths,lengths[1:]))
        assert min(lengths)>.399+.04 and max(lengths)<.399+.393-.05
    front=bodies['tractor']['shape']
    rear=bodies['rear_frame']['shape']
    bar,*arms=bail['shape']
    push=max(front,key=lambda b:b['at'][2]+b['box'][2])
    pad=min(rear,key=lambda b:b['at'][2]-b['box'][2])
    assert push['at'][1]-push['box'][1]>=1.01
    assert abs(push['at'][1]-pad['at'][1])<.03
    spacing=push['at'][2]+push['box'][2]-pad['at'][2]+pad['box'][2]
    assert abs(spacing-13.29)<1e-6
    tooth=rear[-1]
    assert all(b.get('ground',True) for b in [push,pad,tooth,bar])
    # A recessed stowed bar leaves the push face as the leading contact.
    assert max(b['at'][2]+b['box'][2] for b in bail['shape'])<6.70
    # Both unloaded at the push stop. Lower or raise without snagging.
    gap=10
    for a in angles:
        for b in bail['shape']:
            p=rotated(b['at'],axis,a)
            gap=min(gap,*(separated(p,b['box'],a,target,spacing) for target in rear))
        for target in front:
            assert separated(rotated(bar['at'],axis,a),bar['box'],a,target,0)>0
    assert gap>0, gap
    # Transform both machines to the lead rear axle frame. Clearance of
    # the pads sets the minimum spacing for each pair of bowl angles.
    def relative(shape, origin, a, nose, rear_angle, extra):
        p=rotated(rotated(shape['at'],origin,a),(0,.985,3.63),nose)
        p=rotated((p[0],p[1],p[2]-spacing-extra),(0,.985,-4.37),-rear_angle)
        def clearance(target):
            return separated(p,shape['box'],a+nose-rear_angle,target,0)
        return clearance

    def at_pads(nose,rear_angle):
        left,right=-.2,.2
        for _ in range(22):
            mid=(left+right)/2
            if relative(push,axis,0,nose,rear_angle,mid)(pad)<0:
                left=mid
            else:
                right=mid
        assert abs(relative(push,axis,0,nose,rear_angle,right)(pad))<1e-5
        return right

    for lead in (-1.86,0,5,9,13.04):
        rear_angle=axle_pitch(lead)[1]
        for follow in (-1.86,0):
            nose=axle_pitch(follow)[0]
            extra=at_pads(nose,rear_angle)
            for shape in bail['shape']:
                assert min(map(relative(shape,axis,0,nose,rear_angle,extra),rear))>0

    # Lower the trailing bail with both bowls clear, then lower its bowl
    # and take up slack. The first bar contact should be the upright.
    for lead in (-1.86,0):
        rear_angle=axle_pitch(lead)[1]
        for follow in (-1.86,0,5,9,13.04):
            nose=axle_pitch(follow)[0]
            start=at_pads(nose,rear_angle)
            if follow<=0:
                for angle in angles:
                    clear=relative(bar,axis,angle,nose,rear_angle,start)
                    assert min(map(clear,rear))>0
            for i in range(51):
                clear=relative(bar,axis,angles[-1],nose,rear_angle,start+i/100)
                contacts=[t for t in rear if clear(t)<=0]
                if contacts:
                    assert contacts==[tooth] and .17<i/100<.38
                    for shape in arms:
                        clearance=relative(shape,axis,angles[-1],nose,rear_angle,start+i/100)
                        assert min(map(clearance,rear))>0
                    break
            else:
                raise AssertionError('Bail misses the catch')
    print(f'Bail: 611 sweep poses, minimum separation on tested axes {1000*gap:.1f} mm. '
          'Ten push and ten pull configurations passed.')


if __name__=='__main__':
    check(Path(sys.argv[1]))
