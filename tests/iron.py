"""Native fifth wheel, running gear, crest clearance and gate geometry."""
from math import cos, hypot, radians, sin, tan
from pathlib import Path
import struct
import sys
import tomllib


def root_points(mesh):
    # DIGM groups carry the base vertex for their local index buffer.
    np,ng,nv,ni=struct.unpack_from('<4I',mesh,8)
    groups=24+64*np
    verts=groups+20*ng
    indices=verts+28*nv
    for i in range(ng):
        part,_,start,size,base=struct.unpack_from('<5I',mesh,groups+20*i)
        if part==0:
            for n in set(struct.unpack_from(f'<{size}I',mesh,indices+4*start)):
                yield struct.unpack_from('<3f',mesh,verts+28*(base+n))


def triangles(mesh,parts=(0,)):
    np,ng,nv,ni=struct.unpack_from('<4I',mesh,8)
    groups=24+64*np
    verts=groups+20*ng
    indices=verts+28*nv
    for i in range(ng):
        part,material,start,size,base=struct.unpack_from('<5I',mesh,groups+20*i)
        if part not in parts: continue
        ids=struct.unpack_from(f'<{size}I',mesh,indices+4*start)
        color=tuple(mesh[verts+28*(base+ids[0])+24:][:3])
        pts=[struct.unpack_from('<3f',mesh,verts+28*(base+n)) for n in ids]
        for j in range(0,size,3): yield material,color,pts[j:j+3]


def hit(origin,ray,tri):
    a,b,c=tri
    e=[q-p for p,q in zip(a,b)]
    f=[q-p for p,q in zip(a,c)]
    cross=lambda u,v:(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    dot=lambda u,v:sum(x*y for x,y in zip(u,v))
    h=cross(ray,f)
    d=dot(e,h)
    if abs(d)<1e-9: return None
    s=[q-p for p,q in zip(a,origin)]
    u=dot(s,h)/d
    q=cross(s,e)
    v=dot(ray,q)/d
    if u<0 or v<0 or u+v>1: return None
    far=dot(f,q)/d
    return far if far>1e-4 else None


def rollover(truck):
    body=truck['body'][0]
    wheel=truck['wheels']
    front,*rear=truck['axle']
    give=front['oscillate']
    tail=sum(a['z'] for a in rear)/2
    wheels=2*wheel['mass']*3
    total=body['mass']+wheels
    _,y,z=body['center_of_mass']
    high=(body['mass']*y+wheels*wheel['radius'])/total
    mid=(body['mass']*z+2*wheel['mass']*sum(a['z'] for a in truck['axle']))/total
    share=(mid-tail)/(front['z']-tail)
    best=0
    for i in range(20*give['roll_max_deg']+1):
        lean=radians(i/20)
        a,b=give.get('roll_spring_from_deg',8),give.get('roll_spring_to_deg',15)
        held=min(1,lean*give.get('roll_spring',0)*min(1,max(0,(i/20-a)/(b-a))))
        side=((1-share+held*share)*front['track']/2-high*lean)/(high-share*give['pivot_y']*(1-held))
        best=max(best,side)
    return best


def check(root):
    def read(path):
        return tomllib.loads((root/path).read_text())
    items={v['id']:read(v['file']) for v in read('mod.toml')['item']}
    assert set(items)=={'sc_c600','sc_b16'}
    truck,bed=items['sc_c600'],items['sc_b16']
    points={}
    for name,item in items.items():
        assert (root/(name+'.jpg')).is_file()
        frames={f['body']:f['at'] for f in item['model']['frames']}
        assert frames=={b['name']:b.get('origin',[0,0,0]) for b in item['body']}
        mesh=(root/item['model']['file']).read_bytes()
        points[name]=list(root_points(mesh))
        parts={}
        for i in range(struct.unpack_from('<I',mesh,8)[0]):
            part,parent,*xyz=struct.unpack_from('<32si3f',mesh,24+i*64)
            assert parent==-1
            parts[part.rstrip(b'\0').decode()]=xyz
        rig=read(item['model']['rig'])['road_wheel']
        wheels=[(side*a['track']/2,a['y'],a['z']) for a in item['axle'] for side in (-1,1)]
        assert [r['wheel'] for r in rig]==list(range(len(wheels)))
        assert len(set(r['part'] for r in rig))==len(wheels)
        for row,pos in zip(rig,wheels):
            frames[row['part']]=pos
        for part,pos in frames.items():
            assert all(abs(x-y)<1e-5 for x,y in zip(parts[part],pos)),(name,part,parts[part],pos)
        assert set(parts)==set(frames)
    cabin=list(triangles((root/truck['model']['file']).read_bytes()))
    assert any(m==5 for m,_,_ in cabin)
    assert {(0x32,0x65,0x5c),(0xe9,0xd5,0xa3)}<={c for _,c,_ in cabin}
    eye=truck['seat'][0]['eye']
    solid=[t for m,_,t in cabin if m!=5]
    for yaw,pitch,reach in [(0,0,20),(-15,0,20),(-30,0,20),(0,-4,20),(57,-10,2),(-90,-5,2)]:
        a,b=radians(yaw),radians(pitch)
        ray=(sin(a)*cos(b),sin(b),cos(a)*cos(b))
        blocked=[d for t in solid if (d:=hit(eye,ray,t)) and d<reach]
        assert not blocked,(yaw,pitch,min(blocked))
    steer=truck['axle'][0]
    for side in (-1,1):
        for degrees in range(20,161,10):
            a=radians(degrees)
            start=(side*2,steer['y']+.68*sin(a),steer['z']+.68*cos(a))
            assert not any((d:=hit(start,(-side,0,0),t)) and d<1.2 for t in solid),(side,degrees)
    tip=rollover(truck)
    assert .85<tip<truck['wheels']['friction'],tip
    print(f'C600 steady rollover estimate {tip:.2f} g')
    assert truck['road_drive'][0]['axles']==[a['name'] for a in truck['axle']]
    assert len(truck['body'])==1 and len(truck['seat'])==1
    hitch,=truck['hitch']
    assert hitch['body']=='truck' and hitch['at']==[0,1.65,-2.10]
    assert [hitch[k] for k in ('couple','brake','outlet')]==['connect.value','brake.value','door.value']
    assert [(c['name'],c['key']) for c in truck['control'][3:5]]==[('connect','T'),('door','Q / E')]
    assert .5<=hitch['ask_reach']<=hitch['keep_reach']<=100
    eye=bed['tow_eye']
    assert eye['eye']==[0,1.65,8.49] and eye['like'] in hitch['takes']
    assert 0<eye['reach']<=2 and 0<eye['reach_y']<=2
    _,height,pivot=hitch['at']
    _,skid,pin=eye['eye']
    assert height==skid and eye['reach']==.82 and eye['reach_y']==.44
    assert truck['axle'][2]['z']<pivot<truck['axle'][1]['z']
    # Check the exported contact faces, open V, neck and retaining flange.
    cab=points['sc_c600']
    trailer=points['sc_b16']
    for sign in (-1,1):
        assert any(abs(x-sign*.528)<.001 and abs(y-height)<.001 and abs(z-pivot)<.001
                   for x,y,z in cab)
        assert any(abs(x-sign*.343)<.001 and abs(z-pivot+.94)<.001 for x,y,z in cab)
        assert any(abs(x-sign*.745)<.001 and abs(y-skid)<.001 and abs(z-pin)<.51
                   for x,y,z in trailer)
    for depth,radius in ((.039,.037),(.088,.0254),(.108,.0365)):
        assert any(abs(hypot(x,z-pin)-radius)<.0001 and abs(y-skid+depth)<.0001
                   for x,y,z in trailer)
    assert not any(abs(x)<.0254 and pivot-.9<z<=pivot and height-.09<y<=height for x,y,z in cab)
    assert not {'seat','engine','road_drive','wheel_drive','hitch'} & bed.keys()
    lead,rear=bed['axle']
    beam,=bed['bogie']
    assert beam['axles']==[lead['name'],rear['name']] and lead['z']==-rear['z']>0
    assert bed['wheels']['brake_torque']>0
    for axle in (lead,rear):
        assert axle['body']=='chassis' and axle['mount']=='tyre' and axle['y']==bed['wheels']['radius']
    base,hopper,sector,legs=bed['body']
    _,hinge,jack=bed['joint']
    assert jack['name']==eye['jack'] and jack['axis']==[0,-1,0] and jack['min']==0
    assert jack['kind']=='slider' and jack['child']==legs['name'] and jack['parent']==base['name']
    gate_ram,hand=bed['ram']
    assert hand['pump']=='hand' and hand['joint']==jack['name'] and hand['ask']=='stand.value'
    assert bed['panel'][0]['controls']==['stand'] and bed['control'][0]['name']=='stand'
    assert gate_ram['pump']=='outlets' and gate_ram['joint']==hinge['name'] and 'ask' not in gate_ram
    assert hinge['kind']=='hinge' and hinge['axis']==[-1,0,0] and hinge['at']==sector['origin']
    assert hinge['min_deg']==0 and hinge['max_deg']==18 and gate_ram['rate_deg']==10
    def corners(shape):
        y,z=shape['at'][1:]
        dy,dz=shape['box'][1:]
        a=radians(shape.get('rot_deg',[0])[0])
        for h in (-dy,dy):
            for l in (-dz,dz):
                yield y+h*cos(a)-l*sin(a),z+h*sin(a)+l*cos(a)
    # The two raised truck shapes must leave room for the skid at the
    # nominal pickup height and through moderate pitch at varying yaw.
    saddle,ramp=truck['body'][0]['shape'][-2:]
    assert ramp['rot_deg'][0]<0 and min(z for _,z in corners(ramp))<pivot-.9
    assert min(y for y,_ in corners(saddle))<=1.13+.001
    assert abs(max(y for y,_ in corners(saddle))-height+.1)<.001
    for shape in (saddle,ramp):
        for y,z in corners(shape):
            # Project the worst horizontal radius regardless of yaw.
            assert y+hypot(shape['box'][0],z-pivot)*tan(radians(8))<skid
    rub=base['shape'][-1]
    assert rub['at'][2]==pin and abs(rub['at'][1]-rub['box'][1]-skid)<1e-6
    # Even at full yaw the landing shoes must swing outside the rear bumper.
    bumper=truck['body'][0]['shape'][5]
    tail=hypot(bumper['box'][0],pivot-bumper['at'][2]+bumper['box'][2])
    assert all(pin-s['at'][2]-s['box'][2]>tail+.25 for s in legs['shape'])
    feet=min(y for s in legs['shape'] for y,z in corners(s))
    assert .84<=feet<jack['max']-.25
    # Static pitched road between axle line and fifth wheel. This does
    # not simulate tyre deflection, soft soil, inertia or load transfer.
    span=eye['eye'][2]
    clearance=99
    for body in bed['body']:
        for sh in body['shape']:
            for y,z in corners(sh):
                if 0<z<span: clearance=min(clearance,y)
                assert y-.12-min(z,span-z)*tan(radians(8))>0,(body['name'],y,z)
    assert clearance>.74
    floor,_,end,_,side,*_=hopper['shape']
    gate,=sector['shape']
    assert hopper['grains'] and gate['grains']
    angle=radians(-floor['rot_deg'][0])
    z=floor['at'][2]-cos(angle)*floor['box'][2]-gate['at'][2]
    y=floor['at'][1]-sin(angle)*floor['box'][2]
    assert abs(y-gate['at'][1]-gate['box'][1])<.015
    assert gate['box'][2]>z+.08 and gate['box'][0]>=side['at'][0]
    radius=sector['origin'][1]-gate['at'][1]
    def gap(deg):
        a=radians(deg)
        return z+radius*sin(a)-gate['box'][2]*cos(a)
    assert gap(0)<0<gap(5)<gap(14)<gap(18) and gap(18)>.7
    half=end['at'][2]-end['box'][2]-gate['at'][2]
    width=2*(side['at'][0]-side['box'][0])
    low=gate['at'][1]+gate['box'][1]
    high=end['at'][1]+end['box'][1]
    intercept=floor['at'][1]+floor['box'][1]/cos(angle)-(floor['at'][2]-gate['at'][2])*tan(angle)
    throat=(low-intercept)/tan(angle)
    volume=width*(2*half*(high-low)-(half-throat)**2*tan(angle))
    assert 21<volume<30
    print(f'B16 volume {volume:.1f} m³, clearance {clearance:.3f} m, feet {feet:.2f} m, full gate {gap(18):.2f} m')


if __name__=='__main__':
    check(Path(sys.argv[1]))
