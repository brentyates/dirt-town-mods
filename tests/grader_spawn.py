"""Check G14 geometry and bindings in the unloaded pose, without a physics engine."""
from itertools import combinations
from math import dist, pi
from pathlib import Path
import struct
import sys
import tomllib


def bounds(shape):
    x, y, z = shape['at']
    if 'box' in shape:
        return [(c-r, c+r) for c, r in zip(shape['at'], shape['box'])]
    # Enclose the curved moldboard, including its half thickness in both axes.
    ys, zs = zip(*shape['profile'])
    w, t = shape['width']/2, shape['thickness']/2
    return [(x-w, x+w), (y+min(ys)-t, y+max(ys)+t), (z+min(zs)-t, z+max(zs)+t)]


def check(folder):
    d = tomllib.loads((folder/'g14.toml').read_text())
    bodies = {b['name']: b for b in d['body']}
    assert sum(b['mass'] for b in bodies.values()) == 15479
    drive, = d['road_drive']
    assert drive['four_wheel_drive'] and drive['axles']==['front','lead','trailing']
    assert drive['engine_torque']==905 and drive['max_speed']==11.4
    assert drive['brake_torque']==14800 and d['wheels']['friction']==.95
    assert drive['gear_ratios'][4:]==[1.78,1.32,1.01,.8]
    assert drive['reverse_ratios'][3:]==[-2.38,-1.81,-1.29]
    for ratios, previous in [(drive['gear_ratios'],6.85),(drive['reverse_ratios'],6.70)]:
        ratios = list(map(abs, ratios))
        assert all(1 < a/b < 1.7 for a,b in zip(ratios,ratios[1:]))
        k = drive['differential_ratio']/d['wheels']['radius']
        speed = d['engine'][0]['rated_rpm'] * 2*pi*.06 / (k*ratios[0])
        assert 4.0 < speed < 4.3
        # Wheel force from gearing before tyre slip and losses, not drawbar pull.
        torque = drive['engine_torque']
        assert 1.15 < ratios[0]/previous < 1.20
        print(f'G14 drive at rated RPM {speed:.2f} km/h, ideal first gear force at peak torque '
              f'{torque*k*previous/1000:.1f} -> {torque*k*ratios[0]/1000:.1f} kN')
    assert len(d['axle']) == 3
    assert all(a['y'] == d['wheels']['radius'] for a in d['axle'])
    assert [a['name'] for a in d['axle'] if 'oscillate' in a] == ['front']
    assert d['bogie'][0]['axles'] == ['lead', 'trailing']
    assert bodies['board']['cut']['face']['at'][1] == .14
    boxes = [(b['name'], bounds(shape)) for b in d['body'] for shape in b['shape']]
    for label, box in boxes:
        assert box[1][0] > 0, f'{label} starts in the ground'
    overlaps = set()
    for (a, u), (b, v) in combinations(boxes, 2):
        if a != b and all(max(i, k) < min(j, l) for (i, j), (k, l) in zip(u, v)):
            overlaps.add((a, b))
    assert not overlaps, f'Overlapping G14 bodies at rest: {sorted(overlaps)}'

    joints = {j['name']: j for j in d['joint']}
    assert joints['waist']['kind'] == 'hinge' and joints['waist']['axis'] == [0, 1, 0]
    assert 'roll_spring' not in d
    ball = joints['ball']
    assert (ball['kind'], ball['parent'], ball['child']) == ('gimbal', 'spine', 'drawbar')
    assert ball['at'] == bodies['drawbar']['origin'] == [0, 1.04, 3.08]
    assert [(a['name'], a['axis']) for a in ball['axes']] == [
        ('swing', [0, 1, 0]), ('incline', [0, 0, 1]), ('elevation', [1, 0, 0])]
    for j in [*d['joint'], *ball['axes']]:
        assert j.get('start_deg', 0) == j.get('start', 0) == 0
    rams = {r['name']: r for r in d['ram']}
    assert rams['frame']['ask'] == 'bend.value'
    assert {name: r['joint'] for name, r in rams.items()} == {
        'frame': 'waist', 'reach': 'ball.swing', 'raise': 'ball.elevation',
        'roll': 'ball.incline', 'rotate': 'turn', 'tilt': 'rake',
        'offset': 'slide', 'linkbar': 'index'}

    # After merging pivot parts, check both pin parents by name, not just index range.
    model = d['model']
    raw = (folder/model['file']).read_bytes()
    parts = []
    parents = {}
    for i in range(struct.unpack_from('<I', raw, 8)[0]):
        name, parent, *pos = struct.unpack_from('<32si3f', raw, 24+i*64)
        name = name.rstrip(b'\0').decode()
        if parent >= 0:
            parents[name] = parts[parent]
        parts.append(name)
        if name in bodies:
            frame = model['frames'][i]
            assert frame['body'] == name and dist(pos, frame['at']) < 1e-5
    rig = tomllib.loads((folder/model['rig']).read_text())
    pins = {'lift_l': ('saddle', 'drawbar'), 'lift_r': ('saddle', 'drawbar'),
            'reach': ('spine', 'drawbar'), 'tip': ('circle', 'yoke'),
            'steer_l': ('spine', 'power'), 'steer_r': ('spine', 'power')}
    for cylinder in rig['pinned_ram']:
        a, b = pins.pop(cylinder['barrel'].removesuffix('_barrel'))
        assert parents[cylinder['barrel']] == model['frames'][cylinder['frame']]['body'] == a
        assert parents[cylinder['rod']] == b
    assert not pins
    print('G14 neutral pose, wheel plane, joint bindings and cylinder pins passed')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
