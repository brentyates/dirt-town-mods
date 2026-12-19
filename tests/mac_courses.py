"""Repeatable retail controller courses. No game startup and no edits to packages."""
import argparse
from dataclasses import dataclass
from itertools import product
import json
from math import sin,cos,radians,exp,hypot,sqrt,isfinite
import os
import re
from pathlib import Path
import subprocess
import tempfile
from mac_fleet import HERE,ROOT,ARMS,fleet,Retail,actuator,orientation,drive_pass,road
from mac_game import CELLS
from mac_push import plus,rotate


@dataclass(frozen=True)
class Course:
    title: str
    hz: int
    speed: float
    lag: float
    slope: float
    side: float
    length: float
    phase: float
    smooth: bool=False

    def motion(self,z):
        a=self.phase
        return (.027*sin(z*1.55+a)+.009*sin(z*3.7-a),
                .014*sin(z*.93-a)+.005*sin(z*2.4+a))


COURSES=[
    Course('climb',30,1.5,0,.095,.032,9,0),
    Course('descent',30,1.8,.105,-.09,-.025,10,.9),
    Course('shoulder',60,1.62,.13,.065,-.038,12,2.1),
    Course('smooth',60,1.75,0,-.055,.015,12,3.3,True),
    Course('ripple',120,1.97,0,.105,.017,11,4.4),
]


def implement_pass(g,script,item,trench,course):
    """Grade a 2% drain or run a reversing head on rising and falling ground."""
    hz=course.hz
    dt=1/hz
    alpha=1-exp(-dt/course.lag) if course.lag else .7
    speed=.32 if trench else .75
    share=g.ranges[0]
    road(g,0,0)
    phase=course.phase
    cells=[10+.046*sin((j-15.5)*.25*2.5+phase)+.018*cos((j-15.5)*.25*4.1)
           for j in range(128) for _ in range(32)]
    g.put(CELLS,'4096f',*cells)
    if trench:
        g.tool(item)
    rams=[actuator(item,key) for key in ('hoist','roll' if trench else 'coupling')]
    # Start in the cut, near the first 35 cm bench or the selected 45 mm clearance.
    pins=[-15 if trench else -4.6,0.]
    commands=pins.copy()
    errors,trace=[],[]
    z=2
    for tick in range(8*hz):
        t=tick*dt
        impact=not trench and 3<=t<3.8
        v=.01 if impact else speed
        z+=v*dt
        ground=g.ground(4,z)
        heave,bank=course.motion(t)
        carrier=orientation(.008*sin(t*1.46+phase),bank,0)
        a,b=map(radians,pins)
        g.drive(share,{'travel':1,'mulch':1})
        pedal=g.lever('travel')[0]
        velocity,belt,_,_,_=g.motion(carrier[2],tuple(v*x for x in carrier[2]),(speed,speed))
        if trench:
            # The X pitch of the cutter follows the bank axis of the yoke.
            axes=tuple(rotate(carrier,x) for x in orientation(-a,b,0))
            base=(4,10+heave,z+8.685)
            pivot=plus(base,rotate(carrier,(0,1.68,-3.55)))
            lip=plus(pivot,rotate(axes,(0,-.410,-5.135)))
            goal=9.73-.02*(lip[2]-2)
            on,_,err,_=g.grade(axes,lip,goal,0,0,-.02)
            assert on
            # Score the independent swept rake arc at the low side.
            up,forward=axes[1][1],axes[2][1]
            floor=pivot[1]-.595*hypot(up,forward)-.117*up-5.074*forward-.47*abs(axes[0][1])
            error=(floor-max(goal,base[1]-.35),axes[0][1])
            mulch=0
        else:
            base=(4,10+heave,z-3.32)
            axes=carrier
            lip=(4,base[1]+1.20-.56*cos(a)+1.84*sin(a),z)
            err=0
            error=(lip[1]-ground-.495,0)
            mulch=g.lever('mulch')[0]
        contact=(1 if phase<1 else 2) if impact and tick%(hz//10)<hz//15 else 0
        row=[dt,pedal,velocity,belt,*pins,err,*base,*carrier[1],*carrier[2],*lip,*axes[1],*axes[2],
             lip[1]-ground,contact,mulch,.45]
        print(*row,file=script.stdin,flush=True)
        asks=list(map(float,script.stdout.readline().split()))
        assert len(asks)==2 and max(map(abs,asks))<=1
        trace.append(row+asks)
        for i,(axis,rate,group) in enumerate(rams):
            commands[i],velocity=g.valve(axis,rate,commands[i],pins[i],asks[i],dt,group=group)
            # The rotating motor follows velocity. Using the limited
            # position increment alone would falsely report a shaft jam.
            if not trench and i==1:
                pins[i]+=velocity*dt
            else:
                pins[i]+=alpha*(commands[i]-pins[i])
            assert axis['min_deg']-.001<=pins[i]<=axis['max_deg']+.001
        if t>=1 and (trench or not 3<=t<5):
            errors.append(error)
    if not trench:
        assert min(r[5] for r in trace)<-125 and max(r[5] for r in trace)>125
        assert max(r[4] for r in trace[3*hz:4*hz])>trace[3*hz][4]+1
    return trace,errors


def score(trace,errors,hz,drum):
    centre,bank=[1000*sqrt(sum(v*v for v in a)/len(errors)) for a in zip(*errors)]
    peak=1000*max(abs(h)+.5*abs(b) for h,b in errors)
    travel=sum(sum(abs(row[i]-prev[i]) for i in ([-2] if drum else [-2,-1]))
               for row,prev in zip(trace[1:],trace))*hz/len(trace)
    # All accuracy terms are mm. Charge one mm per unit of valve variation per second.
    total=centre+.5*bank+.2*peak+travel
    assert isfinite(total) and total>0
    return dict(centre=centre,bank=bank,peak=peak,variation=travel,score=total)


def trial(g,driver,temp,name,item,source,course,replay=False):
    g.seat(item)
    if name in ARMS:
        g.tool(item)
    step=temp/'controller.luau'
    step.write_text(source)
    fixture=HERE/('retail_pass.lua' if name in ARMS else 'implement_pass.lua')
    with subprocess.Popen([os.environ.get('LUA','lua'),fixture,name,step],text=True,
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as script:
        if name in ARMS:
            trace,errors=drive_pass(g,driver,script,item,name,ARMS[name],course.smooth,
                                    course.hz,course.speed,course.lag,course)
        else:
            trace,errors=implement_pass(g,script,item,name=='sc_t320',course)
    assert script.returncode==0
    if replay and os.getenv('LUAU'):
        data=',\n'.join('{'+','.join(map(str,row))+'}' for row in trace)
        path=temp/'match.luau'
        path.write_text('local replay={'+data+'}\nlocal arg={"'+name+
                        '",assert(loadstring([====['+source+']====]))}\n'+fixture.read_text())
        subprocess.run([os.environ['LUAU'],path],check=True)
    result=score(trace,errors,course.hz,name=='sc_m800')
    if name=='sc_t320':
        # The error window begins at t=1. Use measured rake height
        # residuals at the centres of eight successive 25 cm strips.
        result['residual']=[errors[int((i+.5)*.25/.32*course.hz)][0] for i in range(8)]
    return result


# Sweep explicit controller literals only in a private, temporary copy.
# The first entry in each list is the original 3935b80 value.
KNOBS={
    'sc_d9':(('clamp(-{}*cross,-1,1)',[5,4,6,7,8,9]),
             ('lead=lead+dt/({}+dt)',[.11,.04,.06,.08,.14,.18])),
    'sc_pb600':(('clamp(-{}*cross,-1,1)',[6,5,7,8,9,10]),
                ('gradeDemand(hold,locked,dt,{})',[9,7,8,10,11,12])),
    'sc_prairie':(('clamp(-{}*cross,-1,1)',[8,6,10,12,14,16]),
                  ('gradeDemand(easedGrade, false, dt, {})',[10,8,12,14,16,18])),
    'sc_g14':(('error*(error>0 and {} or',[6,4,5,7,8,9]),
              ('local lag=grade.smoothing and .085 or {}',[.085,.04,.06,.075,.11,.14])),
    'sc_t320':(('abs(err)>.003 and {}*err',[9,7,8,10,11,12]),
               ('dt/{})*(delta-assist)',[.09,.035,.05,.07,.12,.15])),
    'sc_m800':(('clamp({}*error,-.57,1)',[7,6,8,9,10,11]),
               ('abs(error)>{} and clamp',[.012,.006,.008,.01,.014,.016])),
}


def candidate(name,source,values):
    for (pattern,_),value in zip(KNOBS[name],values,strict=True):
        rule=re.escape(pattern).replace(r'\{\}',r'[0-9.]+')
        source,n=re.subn(rule,pattern.format(str(value).removeprefix("0") if 0<value<1 else value),source)
        assert n==1,(name,pattern,n)
    return source


def measure(g,driver,temp,name,item,source,courses,replay):
    return {c.title:trial(g,driver,temp,name,item,source,c,replay) for c in courses}


def sweep(g,driver,temp,name,item,source):
    records=[]
    for params in product(*(values for _,values in KNOBS[name])):
        step=candidate(name,source,params)
        runs=measure(g,driver,temp,name,item,step,COURSES[:2],False)
        records.append(dict(params=params,train=runs,total=sum(r['score'] for r in runs.values())))
    baseline=records[0]
    # Keep the measured, as-built configuration alongside the tuning winner.
    best=min(records,key=lambda r:r['total'])
    for row in records:
        row['packaged']=candidate(name,source,row['params'])==source
        if row is not baseline and row is not best and not row['packaged']:
            continue
        row['validation']=measure(g,driver,temp,name,item,candidate(name,source,row['params']),COURSES[2:],True)
        print(name,row['params'],round(row['total'],2),
              [round(t['score'],2) for t in row['validation'].values()],flush=True)
    return records


def run(g,machines,search=False):
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp)
        exe=temp/'profiles'
        subprocess.run(['c++','-std=c++17',HERE/'game_ground.cpp','-o',exe],check=True)
        with subprocess.Popen([exe,'--passes'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as driver:
            for name,(item,source) in machines.items():
                if name=='sc_r30': continue
                if search:
                    results[name]=sweep(g,driver,temp,name,item,source)
                else:
                    scores=measure(g,driver,temp,name,item,source,COURSES,True)
                    # Limits include headroom for rounding across interpreters.
                    limits={'sc_d9':(23,39),'sc_pb600':(28,50),'sc_g14':(19,30),
                            'sc_prairie':(37,59),'sc_m800':(30,58),'sc_t320':(6.6,8.2)}
                    mean,peak=limits[name]
                    assert sum(s['score'] for s in scores.values())/len(scores)<mean,(name,scores)
                    assert max(s['peak'] for s in scores.values())<peak,(name,scores)
                    results[name]=scores
                    print(name,'course scores',*[round(r['score'],2) for r in scores.values()],flush=True)
        assert driver.returncode==0
    directory=ROOT/'build'
    directory.mkdir(exist_ok=True)
    out=directory/('course-search.json' if search else 'courses.json')
    out.write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    return results


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game',type=Path)
    parser.add_argument('--search',action='store_true')
    args=parser.parse_args()
    run(Retail(args.game),fleet(),args.search)
