"""Rebuild and test the ZIPs. Add --retail for isolated Apple Silicon calculations."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import tomllib
from zipfile import ZipFile

from build import ROOT, build
sys.path.insert(0,str(ROOT/'models'))
from separate import overlaps

TESTS = ROOT / 'tests'


def check_mesh(path):
    raw = path.read_bytes()
    assert len(raw)<=16*1024*1024, f'{path.name} exceeds Dirt Town’s 16 MiB mesh limit ({len(raw)} bytes)'
    magic, version, n, groups, vertices, indices = struct.unpack_from('<4s5I',raw)
    assert (magic,version)==(b'DIGM',2) and n>0 and indices%3==0
    assert len(raw)==24+n*64+groups*20+vertices*28+indices*4
    parts = {}
    for i in range(n):
        name, parent = struct.unpack_from('<32si',raw,24+i*64)
        name = name.rstrip(b'\0').decode()
        assert name and name not in parts and -1<=parent<i
        parts[name] = parent
    tables=24+n*64
    glazing=[]
    for i in range(groups):
        _,material,start,_,base=struct.unpack_from('<5I',raw,tables+i*20)
        if material==5:
            corner,=struct.unpack_from('<I',raw,tables+groups*20+vertices*28+start*4)
            glazing.append(max(raw[tables+groups*20+(base+corner)*28+24:][:3]))
    assert all(c>=96 for c in glazing), f'{path.name}: glass colours look linear rather than sRGB'
    clashes=overlaps(raw)[2]
    assert not clashes, f'{path.name}: {len(clashes)} overlapping faces would flicker, run models/separate.py'
    return parts


def check_reverse(item, model):
    if 'hydrostatic_drive' in item:
        assert [c['name'] for c in item['control'][:4]] == ['travel','steering','brake','speed']
        speed=item['control'][3]
        assert speed['kind']=='select' and len(speed['positions'])==3 and speed['positions'][-1]==1
        assert item['hydrostatic_drive'][0]['range']=={'share':'speed.value'}
        return
    drive,=item.get('road_drive') or item['wheel_drive']
    ratios=drive['reverse_ratios']
    assert all(r<0 for r in ratios) and all(1<a/b<1.7 for a,b in zip(ratios,ratios[1:]))
    scale=math.tau*.06*item['engine'][0]['rated_rpm']*item['wheels']['radius']/drive['differential_ratio']
    speeds=[round(-scale/r,1) for r in ratios]
    assert speeds=={
        'sc_c600':[8.9,13.0], 'sc_b410':[9.4,13.8,19.6],
        'sc_line14':[10.3,12.9,16.5,20.6,25.0,30.5], 'sc_ps14':[11.3,16.0],
    }[model], (model,speeds)
    assert speeds[-1]<3.6*drive.get('max_speed',drive.get('top_speed'))
    print(model,'nominal reverse km/h at rated RPM',speeds)


def check_mod(base):
    def read(file):
        return tomllib.loads((base/file).read_text())
    mod = read('mod.toml')
    assert mod['format']==2 and mod['id']==base.name
    for item in mod['item']:
        d = read(item['file'])
        if 'tow_eye' in d:
            assert not any(k in d for k in ('seat','engine','engine_voice','wheel_drive','road_drive'))
        else:
            check_reverse(d,item['id'])
            voice, = d['engine_voice']
            assert voice['engine']==d['engine'][0]['name']
            assert 0<voice['gain']<=.16 and 0<=voice['turbo']<=.1
            assert 0<=voice['fan']<=.05 and 1<=voice['mode_q']<=4
            assert 850<=voice['outlet_hz']<=1500
        parts = check_mesh(base/d['model']['file'])
        bodies = {b['name']: b for b in d['body']}
        assert all(parts[b['part']]==-1 for b in bodies.values())
        # Dirt Town requires a direction even for tail lamps.
        for index, lamp in enumerate(d.get('lamp', []), 1):
            label = f"{item['file']}: [[lamp]] {index}"
            assert lamp.get('part') in parts, f'{label} has an unknown part'
            for key in ('at', 'aim'):
                vector = lamp.get(key)
                assert (isinstance(vector, list) and len(vector) == 3 and
                        all(type(v) in (int, float) and math.isfinite(v) for v in vector)), \
                    f'{label} {key} must be a finite 3-vector'
            assert any(lamp['aim']), f'{label} aim must be nonzero'
        # Mac loader rules are stricter than the Lua stubs. A soil tool
        # gets native solver settings. A gimbal reads its ram axes in YZX.
        for body in bodies.values():
            if 'cut' in body or body.get('bears'):
                assert 'solver' not in body, f"{body['name']}: soil tool solver is fixed"
                for shape in body['shape']:
                    assert 'box' not in shape or min(shape['box'])>=.02, f"{body['name']}: cutting box {shape['box']} is thinner than 0.02 m"
            assert 0<len(body['shape'])<=64, f"{body['name']}: too many shapes"
        for axle in d.get('axle',[]):
            body = bodies[axle['body']]
            assert 'cut' not in body and not body.get('bears')
        for j in d.get('joint',[]):
            assert j['parent'] in bodies and j['child'] in bodies
            if j['kind']=='gimbal':
                order = []
                for axis in j['axes']:
                    if axis.get('set'):
                        assert not order, 'Set axes must precede ram axes'
                        continue
                    xyz = [abs(v) for v in axis['axis']]
                    assert sorted(xyz)==[0,0,1]
                    order.append((1,2,0).index(xyz.index(1)))
                assert order and order==sorted(set(order)), f"{j['name']}: expected ram axes in Y, Z, X order"
        if base.name in {'sc_iron','sc_b410'}:
            # Native road drive, no range selector. Dedicated tests below.
            continue
        if base.name in {'sc_m800','sc_r30'}:
            assert (base/d['scripts']['step']).is_file()
            assert not d.get('grade_hold') and not d.get('axle')
            continue
        assert d['control'][0]['name']=='travel' and d['control'][0]['kind']=='axis'
        selector, = (c for c in d['control'] if c['kind']=='select')
        positions={'sc_t320':[.05,.14,1.0], 'sc_pb600':[.174,.348,1.0], 'sc_d9':[.327586,.568966,1.0]}.get(base.name,[.10,.20,1.0])
        assert selector==dict(name='speed',kind='select',positions=positions,start=1)
        assert all(k.strip() not in {'1','2','3'} for c in d['control']
                   for k in c.get('key','').split('/'))
        if base.name!='sc_t320':
            smooth,=(c for c in d['control'] if c['name']=='smooth')
            assert smooth['kind']=='press' and smooth['key']=='Left Shift + /'
        assert len(d['grade_hold'])==1
        hold = d['grade_hold'][0]
        assert hold['body'] in bodies
        edge = hold['edge']
        tool = bodies[edge['body']]
        face = tool['cut']['face']
        # Both vehicles intentionally put the body sample at the face centre.
        assert tool['origin'] == face['at'], f"{base.name}: body sample moved off the cut face"
        assert edge['width'] == face['width'] and edge['across'] == [1, 0, 0]
        assert sum('face' in b.get('cut', {}) for b in bodies.values()) == 1
        rig = read(d['model']['rig'])
        if 'track_pair' not in d:
            for wheel in rig['road_wheel']:
                assert wheel['part'] in parts
        for cyl in rig.get('pinned_ram',[]):
            assert parts[cyl['barrel']]>=0 and parts[cyl['rod']]>=0
        assert (base/d['scripts']['step']).is_file()


def run_native_test(probe, *args):
    if sys.platform=='darwin':
        # Sign locally built test executables before running them on macOS.
        subprocess.run(['codesign','--force','--sign','-',probe],check=True)
        subprocess.run(['codesign','--verify','--strict',probe],check=True)
    subprocess.run([probe,*args],check=True)


def luau_test(executable, fixture, arguments):
    # Compile each packaged script as its own chunk, with native Luau math.
    # The CLI has no dofile. Supply the named fixture inputs explicitly.
    args=','.join(json.dumps(str(x),ensure_ascii=False) for x in arguments)
    runner=f'local arg={{{args}}}\nlocal files={{}}\n'
    for index,arg in enumerate(arguments,1):
        if not str(arg).endswith(('.luau','.lua')):
            continue
        script=Path(arg)
        body=script.read_text()
        assert ']====]' not in body
        runner+=f'files[arg[{index}]]=assert(loadstring([====[{body}]====],{json.dumps(script.name)}))\n'
    runner+='''local function dofile(file)
    local run=assert(files[file],file)
    return run()
end
-- The Lua fixtures install a clamp shim. Keep that in the fixture only.
local math=setmetatable({},{__index=math})
'''
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/fixture.name
        path.write_text(runner+fixture.read_text())
        subprocess.run([executable,path],check=True)
    print('Luau VM passed',fixture.name,*(Path(x).name for x in arguments if str(x).endswith('.luau')))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retail', action='store_true', help='also test the installed Mac build without launching it')
    if parser.parse_args().retail:
        support=Path.home()/'Library/Application Support'
        cache=Path.home()/'Library/Caches/PrairieFleetTests/bin'
        os.environ.setdefault('DIRT_TOWN_GAME',str(support/'Steam/steamapps/common/Dirt Town/Dirt Town'))
        for key,name in [('DIRT_TOWN_EMU_PYTHON','python'),('LUAU','luau')]:
            if (cache/name).is_file():
                os.environ.setdefault(key,str(cache/name))
        if not Path(os.environ['DIRT_TOWN_GAME']).is_file():
            raise SystemExit('Set DIRT_TOWN_GAME to the local Mac executable to run --retail.')
    if not __debug__:
        raise SystemExit('Run without Python -O so validation assertions are enabled.')
    lua = os.environ.get('LUA') or next((p for exe in ('lua5.4','lua5.3','texlua','lua')
                                        if (p:=shutil.which(exe))), None)
    if not lua:
        raise SystemExit('Install Lua 5.3 or 5.4, or set LUA to a compatible executable.')
    luau=os.environ.get('LUAU') or shutil.which('luau')
    if not luau:
        print('Skipping optional Luau VM checks (set LUAU to the upstream luau executable).')
    def test(file,*arguments):
        subprocess.run([lua, TESTS/file, *arguments],check=True)
        if luau:
            luau_test(luau,TESTS/file,arguments)
    vehicles = build()
    assert len(vehicles) in (8,9)
    seen = set()
    steps = {}
    for path in vehicles:
        with tempfile.TemporaryDirectory() as temp, ZipFile(path) as z:
            assert z.testzip() is None
            z.extractall(temp)
            folder, = (p.parent for p in Path(temp).rglob('mod.toml'))
            check_mod(folder)
            assert folder.name not in seen, f'Duplicate vehicle package for {folder.name}'
            seen.add(folder.name)
            if folder.name in {'sc_d9','sc_g14','sc_prairie','sc_pb600'}:
                if folder.name=='sc_d9':
                    step=folder/'d9.luau'
                else:
                    step,=folder.glob('*.luau')
                test('smooth.lua',folder.name,step)
            if folder.name=='sc_iron':
                subprocess.run([sys.executable,TESTS/'iron.py',folder],check=True)
                test('iron.lua',folder/'tractor.luau')
            elif folder.name=='sc_b410':
                subprocess.run([sys.executable,TESTS/'backhoe.py',folder],check=True)
                test('backhoe.lua',folder/'backhoe.luau')
            elif folder.name=='sc_m800':
                subprocess.run([sys.executable, TESTS/'mulcher.py', folder],check=True)
                test('mulcher.lua',folder/'mulcher.luau')
                cxx=shutil.which('c++')
                if cxx:
                    for name in ('m800_fracture','m800_site','quick_switch'):
                        probe=Path(temp)/name
                        subprocess.run([cxx,'-std=c++17','-Wall','-Wextra','-pedantic','-O2',
                                        TESTS/(name+'.cpp'),'-o',probe],check=True)
                        run_native_test(probe)
                    if sys.platform=='darwin' and os.uname().machine=='arm64':
                        subprocess.run([cxx,'-std=c++17','-O2','-Wall','-Wextra','-Werror',
                                        '-fvisibility=hidden','-dynamiclib','-undefined','dynamic_lookup',
                                        ROOT/'native/m800_monitor.cpp','-o',Path(temp)/'prairie_fleet.dylib'],
                                       check=True)
                else:
                    print('Skipped offline M800 native prototype tests (no c++ compiler).')
            elif folder.name=='sc_t320':
                subprocess.run([sys.executable, TESTS/'t320.py', folder],check=True)
                test('t320.lua',folder/'trench.luau')
            elif folder.name=='sc_r30':
                subprocess.run([sys.executable, TESTS/'picker.py', folder,lua],check=True)
                test('picker.lua',folder/'picker.luau')
                rapier,node=os.environ.get('RAPIER3D'),shutil.which('node')
                if rapier and node:
                    item=Path(temp)/'r30.json'
                    item.write_text(json.dumps(tomllib.loads((folder/'r30.toml').read_text())))
                    runs=[(soil,seed,subprocess.Popen([node,TESTS/'picker_sim.cjs',rapier,item,folder/'picker.luau',lua,
                           json.dumps(dict(seed=seed,soil=soil,speed=.34,seconds=110,max=1.6,rocks=8,lane=28))],
                           stdout=subprocess.PIPE,text=True)) for soil in ('drag','pop') for seed in (1,2,3,6)]
                    reached=delivered=0
                    for soil,seed,run in runs:
                        result=json.loads(run.communicate()[0].splitlines()[-1])
                        assert run.returncode==0 and result['left']==0 and result['tilt']<10, result
                        reached+=result['fitReached']
                        delivered+=result['fitUp']
                    assert reached>0 and delivered>=.65*reached,(delivered,reached)
                    print(f'R30 rock bed delivered {delivered} of {reached} rocks in {len(runs)} runs')
                    # Hold E to open, then let go and operate only the bucket.
                    raised=0
                    for seed in range(1,5):
                        case=dict(seed=seed,open=True,only=2.3,rocks=1,seconds=44,finish=10,
                                  speed=.34,width=.45,buried=.18,depth=.10)
                        result=json.loads(subprocess.check_output([node,TESTS/'picker_sim.cjs',rapier,item,
                            folder/'picker.luau',lua,json.dumps(case)],text=True))
                        assert result['rakeContact']==0 and result['left']==0 and result['tilt']<10,result
                        raised+=result['raised']
                    assert raised>=2,raised
                    print(f'R30 2.3 m boulders raised {raised} of 4, no sweeper contact')
                else:
                    print('Skipping optional R30 rock bed (set RAPIER3D to a local rapier3d-compat and install node).')
            elif folder.name=='sc_pb600':
                subprocess.run([sys.executable, TESTS/'pb600.py', folder],check=True)
                test('groom.lua',folder/'groom.luau')
                steps['PB600']=(folder/'groom.luau').read_bytes()
            elif folder.name=='sc_d9':
                subprocess.run([sys.executable, TESTS/'d9.py', folder],check=True)
                test('d9.lua','D9',folder/'d9.luau')
                test('d9_cab.lua',folder/'d9_cab.luau',folder/'d9_render.luau')
                steps['D9']=(folder/'d9.luau').read_bytes()
            elif folder.name=='sc_g14':
                subprocess.run([sys.executable, TESTS/'grader_spawn.py', folder],check=True)
                controller = folder/'grader.luau'
                test('both.lua','G14',TESTS/'baseline/g14_v2.luau',controller)
                test('grader.lua',controller)
                test('road.lua','G14',controller)
                steps['G14']=controller.read_bytes()
            else:
                subprocess.run([sys.executable, TESTS/'bail.py', folder],check=True)
                controller = folder/'grade.luau'
                test('both.lua','PS14',TESTS/'baseline/ps14_v8.luau',controller)
                test('scraper.lua',controller)
                test('fill.lua',controller)
                test('road.lua','PS14',controller)
                steps['PS14']=controller.read_bytes()
                ps = tomllib.loads((folder/'ps14.toml').read_text())
                drive, = ps['wheel_drive']
                assert drive['axles'] == [a['name'] for a in ps['axle']] == ['front','back']
                assert drive['gear_ratios'][1:] == [5.75,3.54,2.25,1.46,1.0]
                assert drive['top_speed'] == 11.1
                assert drive['rimpull'] == 205000 and ps['engine'][0]['power'] == 284000
                first = (math.tau * ps['wheels']['radius'] * ps['engine'][0]['rated_rpm'] * .06
                         / (drive['gear_ratios'][0] * drive['differential_ratio']))
                assert 5.0 <= first <= 5.02
                assert ps['wheels']['tyre_pressure'] == 285 and ps['wheels']['friction'] == 1.04
                bowl = next(b for b in ps['body'] if b['name']=='bowl')
                assert bowl['origin']==[0,.48,0] and bowl['cut']['face']['width']==3
                boxes = Path(temp)/'bowl.lua'
                rows = []
                for shape in bowl['shape']:
                    x,y,z = (a-o for a,o in zip(shape['at'],bowl['origin']))
                    _,h,d = shape['box']
                    rows.append(f'{{{x},{y},{z},{h},{d}}}')
                boxes.write_text('return {' + ','.join(rows) + '}')
                test('knife.lua', controller, boxes)
                test('cut_load.lua', controller, str(sum(b['mass'] for b in ps['body'])),
                     str(ps['engine'][0]['power']), str(ps['wheel_drive'][0]['rimpull']))
    assert seen-{'sc_pb600'} == {'sc_prairie', 'sc_g14', 'sc_m800', 'sc_d9', 'sc_t320', 'sc_r30', 'sc_iron', 'sc_b410'}
    if 'sc_pb600' not in seen:
        with tempfile.TemporaryDirectory() as temp:
            script=Path(temp)/'groom.luau'
            script.write_text('\n'.join((ROOT/'src'/name).read_text() for name in
                                        ('hydraulics.luau','grade_core.luau','terrain_hold.luau','groom.luau')))
            test('groom.lua',script)
            steps['PB600']=script.read_bytes()
            test('smooth.lua','sc_pb600',script)
    subprocess.run([sys.executable,TESTS/'playtest.py'],check=True)
    if shutil.which('c++'):
        with tempfile.TemporaryDirectory() as temp:
            gate=Path(temp)/'playtest-gate'
            subprocess.run(['c++','-std=c++17','-O2','-Wall','-Wextra','-Werror',TESTS/'playtest.cpp',
                            '-o',gate],check=True)
            run_native_test(gate)
            crew=Path(temp)/'crew'
            subprocess.run(['c++','-std=c++17','-O2','-Wall','-Wextra','-Werror',TESTS/'crew.cpp',
                            '-o',crew],check=True)
            run_native_test(crew)
            gate_test=Path(temp)/'b16'
            subprocess.run(['c++','-std=c++17','-O2','-Wall','-Wextra','-Werror',TESTS/'b16.cpp',
                            '-o',gate_test],check=True)
            run_native_test(gate_test)
    if sys.platform=='darwin' and os.uname().machine=='arm64' and shutil.which('c++'):
        sdk=os.environ.get('DIRT_TOWN_MAC_SDK')
        if sdk:
            with tempfile.TemporaryDirectory() as temp:
                flags=['c++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
                       '-I'+str(Path(sdk)/'include'),'-I'+str(Path(sdk)/'third_party/imgui')]
                probe=Path(temp)/'switch-check'
                subprocess.run([*flags,'-DPRAIRIE_SWITCH_SDK',TESTS/'quick_switch.cpp',
                                '-o',probe],check=True)
                run_native_test(probe)
                subprocess.run([*flags,'-fvisibility=hidden','-dynamiclib','-undefined','dynamic_lookup',
                                ROOT/'native/quick_switch.cpp','-o',Path(temp)/'prairie_switch.dylib'],check=True)
                subprocess.run(['sh',ROOT/'playtest/build.sh',temp],check=True)
                if os.environ.get('PRAIRIE_TEST_SOCKET')=='1':
                    host=Path(temp)/'playtest-host'
                    subprocess.run([*flags,'-fvisibility=hidden','-fobjc-arc','-Wl,-dead_strip',
                                    TESTS/'playtest_host.mm','-framework','AppKit','-o',host],check=True)
                    subprocess.run([sys.executable,TESTS/'playtest.py',host],check=True,timeout=20)
        else:
            print('Skipping optional Mac switch SDK checks (set DIRT_TOWN_MAC_SDK).')
        pkg=shutil.which('pkg-config')
        if pkg and subprocess.run([pkg,'--exists','lua']).returncode==0:
            flags=shlex.split(subprocess.check_output([pkg,'--cflags','--libs','lua'],text=True))
            with tempfile.TemporaryDirectory() as temp:
                base=Path(temp)
                for model,source in steps.items():
                    (base/model).write_bytes(source)
                probe=base/'fleet-link'
                subprocess.run(['c++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
                                '-DPRAIRIE_LUA',TESTS/'m800_site.cpp',*flags,'-o',probe],check=True)
                run_native_test(probe,base/'PS14',base/'G14',TESTS/'road.lua',base/'D9',TESTS/'d9.lua',
                                base/'PB600',TESTS/'smooth.lua')
        else:
            print('Skipping optional native bridge link test (requires pkg-config and Lua headers).')
    game=os.environ.get('DIRT_TOWN_GAME')
    if game:
        python=os.environ.get('DIRT_TOWN_EMU_PYTHON') or sys.executable
        if hashlib.sha256(Path(game).read_bytes()).hexdigest()=='6dc96d1959803fa654f6718f1752d2c1365b40f09ce1ab11c95c2fece80777ff':
            subprocess.run([python,'-u',TESTS/'mac_cf5e.py',game],check=True,timeout=90)
        else:
            subprocess.run([python,'-u',TESTS/'mac_fifth.py',game],check=True,timeout=60)
            subprocess.run([python,'-u',TESTS/'mac_fleet.py',game,*vehicles],check=True,
                           env=dict(os.environ,LUA=lua),timeout=600)
    else:
        print('Skipping optional retail ARM64 checks (set DIRT_TOWN_GAME).')
    print(f'All {len(vehicles)} vehicle archives passed offline checks.')


if __name__=='__main__':
    main()
