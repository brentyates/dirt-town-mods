"""Exercise the installed Mac compute kernels without a window or game process."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
# Only use the validated layouts. Never fetch or redistribute game libraries.
SHADERS={
    'flow_out':'1649f201dd266c1339ef157a753445fe0537a9a18c1d903d67fafc3ca77a360b',
    'flow_apply':'007848115ae0e0cd5c2d1885cdacf61e6403860a45ee90613666485befbcb617',
    'g_build':'fd5b18d02e40e186fc13076805bdcbf0255950811de5180660a819cdd6d7cd23',
    'g_solve':'283b409d6430078f999262b9544ed790d70b21bbe5a19098d3abc7bc49ffff96',
    'g_velocity':'9e9e73491f4f9bda81a426c22de1c4a8297d10cefe81efe65afdeab742397b35',
    'g_predict':'f718103bbfb0e54ad23ed300d206e9375691ee767d863c678460cc1ec9e87e55',
    'g_scatter':'696761495a10b3895b531f816b7794b234c06fbcf697f942b5b19beba60dc353',
}


def scenarios(fleet):
    d9,=fleet['sc_d9'][0]['track_pair']
    args=[str(d9['width'])]
    for label,name in [('D9','sc_d9'),('G14','sc_g14'),('PS14','sc_prairie'),
                       ('PB600','sc_pb600'),('T320','sc_t320'),('Raised','sc_d9')]:
        if name not in fleet:
            continue
        item=fleet[name][0]
        edge=item['grade_hold'][0]['edge']
        body=next(b for b in item['body'] if b['name']==edge['body'])
        face=body['cut']['face']
        dims=[face[k] for k in ('width','height','thickness')]
        assert all(0<v<6 for v in dims) and dims[0]==edge['width']
        args.extend([label,*map(str,dims),'.25' if label=='Raised' else '.01'])
    return args


def evaluate(output,labels):
    soil=[[],[],[]]
    passes={key:[] for key in labels}
    slides=[]
    for line in output.splitlines():
        kind,*fields=line.split()
        if kind=='slide':
            values=list(map(float,fields))
            assert len(values)==8 and all(map(math.isfinite,values))
            slides.append(values)
            continue
        name,tick,*raw=fields
        values=list(map(float,raw))
        assert all(map(math.isfinite,values))
        if kind=='soil':
            store=soil[int(name)]
            assert len(values)==256
        else:
            assert kind=='pass' and len(values)==3+196*3
            store=passes[name]
        assert int(tick)==len(store)
        store.append(values)
    assert len(slides)==30
    for shoe,mu,v,compression,vx,spin,normal,tangent in slides:
        if compression<0 or not mu:
            assert abs(vx-(0 if shoe else v))<.001 and abs(spin)<.001
        else:
            assert 0<vx/v<1 and abs(spin)>0
        if shoe:
            assert abs(tangent+vx)<.001 and abs(tangent)<=mu*normal+.002
    for scene,frames in enumerate(soil):
        assert len(frames)==25
        start=frames[0]
        for depths in frames:
            assert abs(sum(start)-sum(depths))*.25**2<1e-5
        if scene:
            assert max(frames[-1])<max(start) and any(a>b for a,b in zip(frames[-1],start))
        else:
            assert all(row==start for row in frames)
    print('Metal soil passed 72 flow steps and 30 sliding and contact cases')
    for name,frames in passes.items():
        assert len(frames)==55
        start=frames[0][5::3]
        delta=[z-z0 for z,z0 in zip(frames[-1][5::3],start)]
        moved=sum(v>.1 for v in delta)
        peak=max(-frame[2] for frame in frames)
        assert all(abs(row[2])<1e-5 for row in frames[:7])
        if name=='Raised':
            # Gravity can settle the bed vertically during the projections.
            for row in frames:
                assert abs(row[2])<1e-5 and row[3::3]==frames[0][3::3] and row[5::3]==start
                assert max(abs(y-.05) for y in row[4::3])<.0001
        else:
            assert delta[24]>.5 and peak>0 and 0<moved<196,(name,delta[24],peak)
            assert abs(delta[0])<.01 and abs(delta[-1])<.01
        print(name,'plate',frames[0][0],'m, grains advanced over 10 cm',moved,'of 196')
    return dict(soil=soil,passes=passes,slides=slides)


def settle(exe,directory,env,heights):
    assert len(heights)==256
    output=subprocess.check_output([exe,directory,'--settle'],input=' '.join(map(str,heights)),
                                   text=True,env=env,timeout=30)
    frames=[list(map(float,line.split()[3:])) for line in output.splitlines()]
    assert len(frames)==25 and all(len(row)==256 for row in frames)
    assert max(abs(a-b) for a,b in zip(frames[0],heights))<1e-6
    assert all(min(row)>=0 and abs(sum(row)-sum(heights))*.25**2<1e-5 for row in frames)
    return frames[-1]


def drain(exe,directory,env,profile):
    # Bin the swept rake envelope into a two-metre trough. Stockpile
    # the removed volume separately, then let the banks slump between
    # passes. This does not model rake transport or lateral discharge.
    bed=[1.5]*256
    spoil=0
    for depth in (.35,.7,1.05):
        floor=1.5-depth
        cut=0
        for j in range(8):
            for i in range(6,10):
                k=(4+j)*16+i
                target=floor+profile[j]
                cut+=max(0,bed[k]-target)*.25**2
                bed[k]=min(target,bed[k])
        spoil+=cut
        before=bed
        bed=settle(exe,directory,env,bed)
        assert cut>0 and abs(sum(bed)*.25**2+spoil-24)<.00005
        refill=sum(bed[j*16+i]-before[j*16+i] for j in range(4,12) for i in range(6,10))*.25**2
        assert refill>0
        print('T320 depth, removed and returned to channel (m, L, L)',depth,round(cut*1000),round(refill*1000))


def sieve(exe,directory,env,item):
    hopper=next(b for b in item['body'] if b['name']=='box')
    parts=hopper['shape']
    selected=[s for s in parts if s.get('grains') or hopper.get('grains')]
    solid=[dict(at=[0,.17,4],box=[1.5,.03,1.25])]
    cases=[]
    for radius in (.05,.112):
        for shapes in (solid,parts,selected):
            cases.append(f'{radius} {len(shapes)}')
            for s in shapes:
                angle=math.radians(s.get('rot_deg',[0])[0])
                cases.append(' '.join(map(str,[*s['at'],*s['box'],angle])))
    output=subprocess.check_output([exe,directory,'--sieve'],input='\n'.join(cases),
                                   text=True,env=env,timeout=30)
    runs=[list(map(int,line.split())) for line in output.splitlines()]
    assert len(runs)==6 and all(n==66 for _,n in runs)
    for i,diameter in enumerate((10,22.4)):
        blocked,slats,passed=[m for m,_ in runs[3*i:3*i+3]]
        print('R30 loose soil',diameter,'cm, through solid, full slats and selected surfaces of 66',
              blocked,slats,passed)
        assert blocked==0 and passed==66
        if i==0: assert slats>0
        else: assert slats==0


def belly(exe,directory,env,item):
    hopper,sector=[next(b for b in item['body'] if b['name']==n) for n in ('bin','sector')]
    centre=sector['origin'][2]
    gate,=[s for s in sector['shape'] if s.get('grains')]
    assert hopper['grains']
    cases=[]
    for radius,deg in ((r,d) for r in (.05,.10) for d in (0,6,10,14.46)):
        a=math.radians(-deg)
        _,pin,_=sector['origin']
        x,y,z=gate['at']
        z-=centre
        moved=[x,pin+(y-pin)*math.cos(a)-z*math.sin(a),centre+z*math.cos(a)+(y-pin)*math.sin(a)]
        cases.append(f"{radius} {len(hopper['shape'])+1}")
        for sh in [*hopper['shape'],dict(gate,at=moved,rot_deg=[-deg,0,0])]:
            x,y,z=sh['at']
            pitch,yaw,roll=sh.get('rot_deg',[0,0,0])
            assert yaw==roll==0
            cases.append(' '.join(map(str,[x,y,z-centre+4,*sh['box'],math.radians(pitch)])))
    result=subprocess.check_output([exe,directory,'--belly'],input='\n'.join(cases),
                                   text=True,env=env,timeout=100)
    runs=[list(map(int,row.split())) for row in result.splitlines()]
    assert len(runs)==8 and all(n==66 for _,n in runs)
    for i,size in enumerate((10,20)):
        closed,low,high,opened=[v for v,_ in runs[4*i:4*i+4]]
        print('B16',size,'cm grains through at 0, 6, 10 and 14.46 degrees',closed,low,high,opened)
        assert closed==0 and low<high<=opened and opened>=55
        assert low>0 if i==0 else low==0


def buckets(exe,directory,env,item):
    cases=[]
    for name,ram,columns in [('scoop','tilt',18),('hoe','dig',5)]:
        body,=[b for b in item['body'] if b['name']==name]
        _,y,z=body['origin']
        rate,=[r['rate_deg'] for r in item['ram'] if r['name']==ram]
        assert body['grains'] and body['shape'][0]['mouth']
        cases.append(f"{y} {z} {rate} {len(body['shape'])} {columns}")
        for part in body['shape']:
            pitch,yaw,roll=part.get('rot_deg',[0,0,0])
            assert yaw==roll==0
            cases.append(' '.join(map(str,[*part['at'],*part['box'],math.radians(pitch)])))
    output=subprocess.check_output([exe,directory,'--buckets'],input='\n'.join(cases),
                                   text=True,env=env,timeout=90)
    for label,line in zip(('loader','hoe'),output.splitlines(),strict=True):
        total,held,dumped=map(int,line.split())
        print('B410',label,total,'grains, retained at 9 degrees',held,'below after tipping',dumped)
        assert held>=.95*total and dumped>=.95*total


def run_metal(path,fleet,curves,g,profile,trailer=None,backhoe=None):
    directory=path.parent/'shaders'
    for name,digest in SHADERS.items():
        if hashlib.sha256((directory/(name+'.metallib')).read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Unrecognised {name} library. Recheck layout before testing.')
    args=scenarios(fleet)
    env=dict(os.environ,MTL_DEBUG_LAYER='1',MTL_SHADER_VALIDATION='1',
             MTL_SHADER_VALIDATION_REPORT_TO_STDERR='1',MTL_SHADER_VALIDATION_ABORT_ON_FAULT='1')
    with tempfile.TemporaryDirectory() as temp:
        exe=Path(temp)/'soil'
        subprocess.run(['clang++','-std=c++17','-fobjc-arc','-Wall','-Wextra','-Werror',
                        '-framework','Metal','-framework','Foundation',HERE/'mac_soil.mm','-o',exe],check=True)
        output=subprocess.check_output([exe,directory,*args],text=True,env=env,timeout=120)
        if 'sc_r30' in fleet:
            sieve(exe,directory,env,fleet['sc_r30'][0])
        if trailer:
            belly(exe,directory,env,trailer)
        if backhoe:
            buckets(exe,directory,env,backhoe)
        drain(exe,directory,env,profile)
        from mac_push import run_push
        run_push(g,*fleet['sc_d9'],exe,directory,env)
    results=evaluate(output,args[1::5])
    results.update(wheels=curves,shoe=float(args[0]))
    build=HERE.parent/'build'
    build.mkdir(exist_ok=True)
    report=(HERE/'soil_report.html').read_text().replace('/*DATA*/',json.dumps(results,separators=(',',':')))
    (build/'soil-report.html').write_text(report)
    print('Offscreen test replay written to build/soil-report.html')
