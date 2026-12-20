"""Checks on the two packaged items. Geometry alone cannot prove a loaded tow."""
from math import cos, radians, sin, tan
from pathlib import Path
import sys
import tomllib


def check(root):
    def read(path):
        return tomllib.loads((root/path).read_text())
    items={v['id']:read(v['file']) for v in read('mod.toml')['item']}
    assert set(items)=={'sc_c600','sc_b16'}
    truck,bed=items['sc_c600'],items['sc_b16']
    for name,item in items.items():
        assert (root/(name+'.jpg')).is_file()
        assert len(item['seat'])==1 and len(item['axle'])==3
        assert {f['body']:f['at'] for f in item['model']['frames']}=={
            b['name']:b.get('origin',[0,0,0]) for b in item['body']}
        wheels=read(item['model']['rig'])['road_wheel']
        assert [w['wheel'] for w in wheels]==list(range(6))
        assert len({w['part'] for w in wheels})==6
    assert truck['road_drive'][0]['axles']==[a['name'] for a in truck['axle']]
    assert all(ax['z']<-2 for ax in bed['axle'])
    base,hopper,sector=bed['body']
    _,saddle,rod=truck['body']
    fifth,outlet=truck['joint']
    assert (fifth['max'],outlet['max'])==(.92,1.86)
    # Check vertical clearances in the level, unloaded nominal pose.
    pin=max(s['at'][1]+s['box'][1] for s in saddle['shape'])
    cheek,_,lip,_,stop,*guides=base['shape'][-7:]
    bottom=lambda s:s['at'][1]-s['box'][1]
    assert bottom(stop)<pin<bottom(lip)
    # At the stop even the narrow cap must leave room for the broader
    # collar to rise. Include relative yaw and lateral error at pickup.
    plate,collar,cap=saddle['shape']
    rear=base['shape'][-4]
    back_limit=stop['at'][2]+stop['box'][2]
    half_gap=cheek['at'][0]-cheek['box'][0]
    assert half_gap>=.419 and bottom(lip)-pin>.08 and pin-bottom(stop)>.11
    assert back_limit-rear['at'][2]-rear['box'][2]>.15
    for angle in range(-22,23):
        a=radians(angle)
        span=abs(sin(a))+cos(a)
        extent=span*collar['box'][0]
        assert .235+extent<half_gap
        for z in (back_limit+cap['box'][2]*span,5,5.15):
            assert rear['at'][2]+rear['box'][2]<z-extent
            assert z+extent<lip['at'][2]-lip['box'][2]
            for side in (-.235,0,.235):
                for guide in guides:
                    yaw=radians(guide['rot_deg'][1])
                    gap=abs((side-guide['at'][0])*cos(yaw)-(z-guide['at'][2])*sin(yaw))
                    assert gap>guide['box'][0]+extent
    # Trailer rests on the lowered bearing plate. Check remaining pin overlap.
    plate_top=plate['at'][1]+plate['box'][1]
    assert pin-plate_top+bottom(stop)-bottom(lip)>.24
    bearing=saddle['origin'][1]-.04
    assert bearing+fifth['max']-bottom(stop)>.57
    # At 7 degrees in any direction the rigid plate must clear the neck.
    radius=(plate['box'][0]**2+plate['box'][2]**2)**.5
    assert plate_top+radius*tan(radians(7))<bearing
    assert plate_top+fifth['max']-bottom(stop)>.51
    assert min(map(bottom,guides))>1.26
    assert pin+fifth['max']>bottom(lip)+.25
    # On pickup the follower rises with the neck from first bearing
    # contact onward. At full lift the trailer is no longer on its feet.
    rod_top=rod['shape'][0]['at'][1]+rod['shape'][0]['box'][1]
    for i in range(93):
        travel=i/100
        rise=max(0,bearing+travel-bottom(stop))
        assert bottom(sector['shape'][1])+rise-rod_top-travel>.45
    floor,_,end,_,side,*_=hopper['shape']
    gate,head=sector['shape']
    assert hopper['grains'] and gate['grains'] and not head.get('grains')
    angle=radians(-floor['rot_deg'][0])
    z=floor['at'][2]-cos(angle)*floor['box'][2]
    y=floor['at'][1]-sin(angle)*floor['box'][2]
    assert abs(y-gate['at'][1]-gate['box'][1])<.015
    assert gate['box'][2]>z+.08 and gate['box'][0]>=side['at'][0]
    # Relative rotation measured on Flower Hill. Positive travel about -X.
    swing=radians(14.46)
    assert sector['origin']==bed['joint'][1]['at']
    assert bed['joint'][1]['axes'][0]['axis']==[-1,0,0]
    radius=sector['origin'][1]-gate['at'][1]
    opening=z+radius*sin(swing)-gate['box'][2]*cos(swing)
    assert opening>.52
    half=end['at'][2]-end['box'][2]
    width=2*(side['at'][0]-side['box'][0])
    # Straight section plus trapezoid between inner floor faces, no heap.
    low=gate['at'][1]+gate['box'][1]
    high=end['at'][1]+end['box'][1]
    intercept=floor['at'][1]+floor['box'][1]/cos(angle)-floor['at'][2]*tan(angle)
    throat=(low-intercept)/tan(angle)
    volume=width*(2*half*(high-low)-(half-throat)**2*tan(angle))
    assert 22<volume<30
    print(f'B16 clear mouth {width:.2f} x {2*half:.2f} m, geometric volume {volume:.1f} m³, nominal gap {opening:.2f} m')


if __name__=='__main__':
    check(Path(sys.argv[1]))
