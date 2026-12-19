"""Test plans with synthetic poses. Optionally run the Mac socket/seat adapter."""
import contextlib
import math
import json
import sys
import shutil
from pathlib import Path
import subprocess
import tempfile
import time
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'playtest'))
import bridge
from controls import menu,parked,publish
from report import highlights
from driver import Driver,Halt,plan

# Two synthetic channels retain toggle and one-shot coverage on the fake seat.
controls=['travel','steering','brake','test_toggle','lift','curl','rake','test_press']
def frame(t=0,x=0,z=0,yaw=0,vehicle='sc_r30'):
    return dict(sample_ms=t,position=[x,0,z],yaw=yaw,controls=controls,ground=[0.]*18,near=[],vehicle=vehicle)

def rejected(fn):
    try: fn()
    except Halt: return
    raise AssertionError('Accepted an unsafe instruction')

def courses():
    assert not highlights([])
    route=json.loads((Path(__file__).resolve().parents[1]/'playtest/r30.json').read_text())
    plan(route,['travel','steering','brake','speed','lift','curl','rake'],True)
    rows=[dict(sample=frame(x=x),image=i) for i,x in enumerate([0,1,2,3,2,1,0])]
    assert 3 in highlights(rows) and 6 not in highlights(rows)
    assert highlights([dict(sample=frame(yaw=y),image=i)
                       for i,y in enumerate([0,.01,.5,.02])])==[0,2]
    title=dict(background=True,active=False,braking=False,vehicle='',tick=0)
    assert menu(title)
    for k,v in dict(background=False,active=True,braking=True,vehicle='sc_r30',tick=1).items():
        assert not menu(dict(title,**{k:v}))
    with tempfile.TemporaryDirectory() as root:
        path=Path(root)/'settings.machine.toml'
        original=b'fullscreen = true\r\nscale = 1\r\n'
        patch=original.replace(b'true',b'false')
        for data in [patch,original]:
            path.write_bytes(data)
            try:
                with bridge.windowed(path,root):
                    assert path.read_bytes()==patch
                    raise TimeoutError()
            except TimeoutError: pass
            assert path.read_bytes()==data
        def launch():
            with bridge.windowed(path,root): path.write_bytes(b'changed')
        rejected(launch)
        assert path.read_bytes()==b'changed'
        for data in [b'',patch+original,original*2]:
            path.write_bytes(data)
            rejected(launch)
            assert path.read_bytes()==data
    seat=dict(background=True,active=False,braking=False,vehicle='sc_r30',
              ready=True,epoch=2,tick=100,position=[1,2,3])
    later=dict(seat,tick=120)
    assert parked(seat,later)
    walker=dict(seat,vehicle='',tick=0,ready=False)
    assert parked(walker,dict(walker,epoch=26))
    assert not parked(walker,dict(walker,tick=3))
    for k,v in dict(background=False,active=True,braking=True,vehicle='',ready=False,
                    epoch=3,tick=101,position=[1,2,3.1]).items():
        assert not parked(seat,dict(later,**{k:v}))
    with tempfile.TemporaryDirectory() as root:
        command=Path(root)/'cmd.txt'
        with publish(command,b'first'):
            try:
                with publish(command,b'second'): raise AssertionError('overwrote a pending command')
            except FileExistsError: pass
            assert command.read_bytes()==b'first'
            command.unlink()
            command.write_bytes(b'other')
        assert command.read_bytes()==b'other'
    for item in ({'go':1,'axes':{'travel':.7}}, {'turn':181}, {'go':float('nan')},
                 {'go':0,'to':[0,0]}, {'hold':300},{'go':1,'axes':{'lift':-1.1}}):
        rejected(lambda: plan([item],controls,True))
    rejected(lambda: plan([{'turn':10}],controls,False))
    jam=Driver([{'turn':60}],frame())
    for i in range(1,30): assert jam.next(frame(i*100))['steering']>0
    slow=Driver([{'turn':8}],frame())
    for i in range(1,18): pivot_cmd=slow.next(frame(i*100))
    assert pivot_cmd['steering']==.75
    rejected(lambda: jam.next(frame(3100)))
    def cutter(t,z=0,yaw=0):
        return dict(frame(t,z=z,yaw=yaw,vehicle='sc_breaker800'),
                    range=.75,controls=['travel','steering','brake','mulch','lift'])
    on={'mulch':1}
    pivot=Driver([{'turn':9}],cutter(0))
    assert pivot.next(cutter(100))['steering']==.29
    for i in range(2,18): cmd=pivot.next(cutter(i*100))
    assert cmd['steering']==.75
    assert pivot.next(cutter(1800,yaw=-.05))['steering']==.29
    retreat=dict(go=-1.3,speed=.35,retreat=True)
    slope=dict(cutter(0),ground=[0]*6+[1.72,1.2,.1]+[1]*9,
               bodies={'carrier':[0,1,0,0,.37,.9,-.19,-.45]})
    def back(plan,pose):
        return Driver([plan],pose).next(dict(pose,sample_ms=50))
    cmd=back(retreat,slope)
    assert cmd['travel']<0 and cmd['steering']==0 and 'mulch' not in cmd
    for change in [dict(speed=.6),dict(go=.5),dict(go=-2),dict(axes=on),dict(recover=True)]:
        rejected(lambda: back(dict(retreat,**change),slope))
    for change in [dict(vehicle='sc_d9'),dict(bodies={}),dict(near=[[1,0,-3]]),dict(outside=1),
                   dict(ground=[0]*6+[2.1,1,.1]+[1]*9)]:
        rejected(lambda: back(retreat,dict(slope,**change)))
    rejected(lambda: back(dict(go=-1,speed=.35),slope))
    climb=dict(frame(),ground=[8]*3+[8.74,8.40,8.76,9.93,10.65,10.25]+[10]*9,
               bodies={'carrier':[19,10,157,-.05,.395,.92,.074,-.54]})
    assert back(retreat,climb)['travel']<0
    rejected(lambda: back(dict(go=-1,speed=.35),climb))
    rejected(lambda: back(retreat,dict(climb,vehicle='sc_breaker800')))
    rejected(lambda: back(retreat,dict(slope,vehicle='sc_r30')))
    rejected(lambda: back(retreat,dict(climb,bodies={'carrier':[0,0,0,0,.05,1,0,0]})))
    cut=Driver([dict(go=.7,axes=on)],cutter(0))
    for i in range(1,10):
        cmd=cut.next(dict(cutter(i*100),position=[.03*i,0,.05*i]))
        assert cmd['travel']>0 and abs(cmd['steering'])<.3 and cmd['mulch']==1
    assert cut.next(dict(cutter(1100),position=[.27,0,.56]))['brake']==1
    cut=Driver([dict(go=2,axes=on)],cutter(0))
    for i in range(1,21):
        cmd=cut.next(dict(cutter(i*100),position=[-.04*i,0,.065*i]))
        assert cmd['travel']>0 and cmd['steering']<0 and cmd['mulch']==1
    rejected(lambda: cut.next(dict(cutter(2100),position=[-1.01,0,1.36])))
    d=Driver([{'go':.4,'axes':on},{'hold':.3,'axes':on},{'hold':1}],cutter(0))
    for i in range(1,7):
        assert d.next(cutter(i*100,i*.05))['mulch']==1
    for i in range(7,17):
        cmd=d.next(cutter(i*100,.32))
        assert cmd['brake']==1 and cmd.get('mulch',0)==int(d.index<2)
    jam=Driver([{'go':3,'axes':on}],cutter(0))
    for i in range(1,18): turn=jam.next(cutter(i*100,0,.14))
    assert turn['travel']>.7 and 0<turn['steering']<.20
    assert jam.next(cutter(1800,0,.35))['steering']>.20
    def low(t,z,x=0):
        return dict(frame(t,x=x,z=z,vehicle='sc_d9'),range=.32759)
    for sign in (-1,1):
        d=Driver([{'go':sign*.4,'speed':.5}],low(0,0))
        for i in range(1,6):
            assert d.next(low(i*100,sign*i*.05))['travel']*sign>0
        assert d.next(low(600,sign*.30))['brake']==1
        d=Driver([{'go':sign*.2}],low(0,0))
        assert d.next(low(100,sign*.15,.12))['brake']==1
    for hz in (12,30,60):
        for vehicle in ('sc_r30','sc_line14'):
            route=[{'go':5,'speed':.75},{'go':-3},{'hold':.65,'axes':{'lift':1}}]
            if vehicle=='sc_r30': route.extend([{'turn':90},{'to':[-5,2]}])
            f=frame(vehicle=vehicle)
            d=Driver(route,f)
            x=z=yaw=raised=0
            for tick in range(1,60*hz):
                f=frame(round(tick*1000/hz),x,z,yaw,vehicle)
                command=d.next(f)
                if command is None: break
                speed=command.get('travel',0)
                yaw-=command.get('steering',0)*(1 if d.tracked else speed)/hz
                z+=speed*math.cos(yaw)/hz
                x+=speed*math.sin(yaw)/hz
                raised+=command.get('lift',0)/hz
            assert command is None and abs(z-2)<.5 and .48<raised<.8
            if d.tracked: assert abs(x+5)<.5 and abs(yaw+math.pi/2)<.15
    for obstacle in (dict(outside=1<<10),dict(near=[[7,1,8]]),dict(ground=[0]*9+[4]*9),dict(sample_ms=400)):
        d=Driver([{'go':6}],frame())
        rejected(lambda: d.next({**frame(40),**obstacle}))
    for metric,op,target in [('clearance','>=',2),('pitch','<=',-15),('bank','>=',10)]:
        d=Driver([dict(hold=3,axes={'lift':1},until=['box',metric,op,target])],frame())
        assert d.next(dict(frame(40),bodies={'box':[0,1,0,0,0,1,0,1]}))['lift']==1
        assert 'lift' not in d.next(dict(frame(80),bodies={'box':[0,3,0,0,-.5,.8,.2,3]}))
    d=Driver([dict(hold=.1,axes={'lift':1},until=['box','clearance','>=',2])],frame())
    rejected(lambda:d.next(dict(frame(120),bodies={'box':[0,1,0,0,0,1,0,1]})))
    d=Driver([{'go':5,'recover':True}],frame())
    commands=[]
    try:
        for i in range(1,250): commands.append(d.next(frame(50*i)))
    except Halt as exc: assert 'progress' in str(exc)
    else: raise AssertionError('Did not abort second stall')
    assert any(c.get('travel',0)<0 for c in commands)
    print('Playtest forward, reverse, pivot, waypoint, implement, gap, stall, terrain and obstacle checks passed')


def session(host):
    with tempfile.TemporaryDirectory(prefix='prairie-test-',dir='/tmp') as root:
        proc=subprocess.Popen([host,root])
        try:
            for _ in range(100):
                if Path(root,'pid').is_file(): break
                if proc.poll() is not None: raise AssertionError(proc.returncode)
                time.sleep(.025)
            with contextlib.closing(bridge.Link(root)) as link:
                bridge.current_site=lambda pid:'Fixture'
                args=SimpleNamespace(vehicle='sc_r30',site='Fixture',foreground=False)
                start=bridge.probe(link,args)
                assert start['controls']==controls and 'box' in start['bodies']
                link.send(bridge.AWAY)
                for _ in range(25):
                    f=link.send(bridge.DRIVE,{'travel':.6,'test_toggle':1,'test_press':1})
                    time.sleep(.015)
                assert f['position'][2]>100.15 and f['sent'][3]==1
                time.sleep(.32)
                link.epoch=None
                f=link.send()
                assert f['state']=='timeout' and not f['active'] and f['sent'][2]==1 and not f['sent'][0],f
                print('Mac test socket, native seat, telemetry, takeover timeout and brake passed')
                # Exercise the actual probe, route, final stop and report writer.
                bridge.BUILD=Path(root)
                args.action='run'
                args.images=False
                args.route=Path(root,'sample.json')
                args.route.write_text('[{"go":0.75,"axes":{"rake":-1}},{"hold":2,"axes":{"lift":1},"until":["box","clearance",">=",0.72]}]')
                bridge.run(link,args)
                out,=Path(root).glob('pass-*')
                frames=[json.loads(row) for row in (out/'trace.jsonl').read_text().splitlines()]
                assert any(row['sample']['sent'][4]==1 for row in frames)
                assert .72<=frames[-1]['sample']['bodies']['box'][7]<1
                assert frames[-1]['sample']['position'][2]-frames[0]['sample']['position'][2]>.3
                replay=(out/'replay.html').read_text()
                assert '/*SAMPLES*/' not in replay and 'sc_r30' in replay
                if shutil.which('node'):
                    subprocess.run(['node','--check'],input=replay.split('<script>')[1].split('</script>')[0],
                                   text=True,check=True)
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait(timeout=3)

def retail(game,machines):
    # The hook supplies input to the normal scripted step. Exercise the
    # downstream seat and drive functions with the driver's real requests.
    from mac_controls import Retail
    from mac_tracks import Tracks
    import tomllib
    g=Retail(game)
    with game.open('rb') as f:
        f.seek(0x14acbc)
        assert f.read(16).hex()=='e923b96dfc6f01a9fa6702a9f85f03a9'
    for name,(item,_) in machines.items():
        manifest=tomllib.loads((Path(__file__).parents[1]/'src'/name/'mod.toml').read_text())
        vehicle=manifest['item'][0]['id']
        assert vehicle in bridge.VEHICLES
        g.seat(item)
        assert g.keys[:2]==['travel','steering'] and g.keys[2] in ('brake','stop')
        count=0
        for scenario in ([{'go':3,'axes':{'lift':.4}}],[{'go':-2}],[{'hold':1}],[{'turn':45}]):
            if 'turn' in scenario[0] and not g.tracked: continue
            start=frame(vehicle=vehicle)
            start['controls']=g.keys
            d=Driver(scenario,start)
            if g.tracked: tracks=Tracks(g,item)
            for step in range(1,16):
                command=d.next(dict(start,sample_ms=step*40))
                if 'brake' in command: command={**command,g.keys[2]:command['brake']}
                result=g.drive(g.ranges[0],command)
                for key in g.keys:
                    assert abs(g.lever(key)[0]-command.get(key,0))<.0001
                if g.tracked:
                    (left,right),brake,_=tracks.controls(1/60,g.ranges[0],result[-2:],command.get('brake',0))
                    assert max(abs(left),abs(right),abs(brake))<=1.001
                    if step==15:
                        if 'turn' in scenario[0]: assert left>0>right
                        if 'hold' in scenario[0]: assert brake>0
                        if 'go' in scenario[0]: assert left*scenario[0]['go']>0 and right*left>0
                count+=1
        print(vehicle,count,'playtest requests through the retail seat passed')


if __name__=='__main__':
    courses()
    if len(sys.argv)>1: session(sys.argv[1])
