"""Closed-loop D9 bench. Units are metres, radians, seconds and newtons."""
from math import sin, cos, radians, isfinite, copysign, asin, atan2
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile

from mac_fleet import HERE, actuator, orientation, road
from mac_game import CELLS
from mac_tracks import Tracks
from mac_dynamics import RigidBody, check_dynamics
from mac_packing import Material, check_material, check_packing

DT=1/60
CELL=.25
VOLUME=CELL**3
RADIUS=.112
DENSITY=1650
ZERO=(0,0,0)


def plus(a,b,k=1):
    return tuple(x+y*k for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    x,y,z=a
    u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u


def rotate(axes,v):
    return tuple(dot(row,v) for row in zip(*axes))


def ground(cells,x,z):
    if z<0:
        return 0
    assert 0<=x<8 and z<8,(x,z)
    return cells[int(x*4)+32*int(z*4)]


class Lane:
    # Subdivide along travel to avoid repeatedly shaving the whole cell
    # when the edge only advanced a few millimetres. Include a level run-in.
    def __init__(self,face,metal,soil,packing,preload):
        self.width=face['width']
        self.height=face['height']
        self.thickness=face['thickness']
        self.metal=metal
        print(RADIUS,DENSITY*VOLUME,self.width,self.height,self.thickness,file=metal.stdin)
        self.cells=[min(.15,max(0,(i//32-5)*.035)) for i in range(1024)]
        self.initial=self.cells.copy()
        self.slices=[[v]*25 for v in self.cells]
        self.soil=soil
        self.packing=packing
        self.previous={}
        state=0
        if preload:
            # Condition the rise under a known pressure. Start at the
            # same final profile as the loose pass to isolate density.
            for _ in range(120):
                state,_=soil.step(state,160000,.5,.36,DT)
        self.packed=[state if h>0 else 0 for h in self.cells]
        for k,h in enumerate(self.cells):
            soil.column(k,h,self.packed[k])
        self.rut=[0.]*1024
        self.cut=0
        self.pending=0
        self.grains=[]
        self.birth=[]
        self.reaction=ZERO
        self.force=0

    def compact(self,contacts,shoe,pos,forward):
        if not self.packing:
            return
        # Rigid approach before Z=0. Project the 16 shoe patches onto the
        # grid, ignoring the small heading change in this straight test.
        loads={}
        width,length=shoe['width'],shoe['spacing']
        for index,(_,r,_,n) in enumerate(contacts):
            current=plus(pos,r)
            previous=self.previous.get(index,current)
            self.previous[index]=current
            x,_,z=current
            a,b=x-width/2,z-length/2
            if n<=0 or b+length<=0:
                continue
            travel=self.soil.exposure(previous,current,forward,length)
            for j in range(max(0,int(b/CELL)),int((b+length)/CELL)+1):
                dz=min((j+1)*CELL,b+length)-max(j*CELL,b)
                for i in range(int(a/CELL),int((a+width)/CELL)+1):
                    dx=min((i+1)*CELL,a+width)-max(i*CELL,a)
                    k=32*j+i
                    f=n*dx*dz/(width*length)
                    load,weighted=loads.get(k,(0,0))
                    loads[k]=load+f,weighted+f*travel
        for k,(f,weighted) in loads.items():
            if f<=0:
                continue
            state,loss=self.soil.step(self.packed[k],f/CELL**2,.5+self.cells[k],
                                      shoe['compact_depth'],weighted/f)
            self.packed[k]=state
            self.rut[k]+=loss
            self.cells[k]-=loss
            self.slices[k]=[v-loss for v in self.slices[k]]
            self.soil.column(k,self.cells[k],state)

    def sweep(self,old,edge,axes):
        # One narrow strip per transverse cell centre. Work from the
        # untouched material ahead, only converting swept volume to grains.
        x,y,z=edge
        left,up,forward=axes
        self.force=0
        touched=set()
        added=[]
        for i in range(32):
            cx=(i+.5)*CELL
            a=(cx-x)/left[0]
            width=min(CELL,max(0,(self.width/2-abs(a))*left[0]+CELL/2))
            if not width:
                continue
            h=y+a*left[1]
            front=z+a*left[2]
            start=old[0][2]+(cx-old[0][0])*old[1][2]/old[1][0]
            assert 0<front<7 and 0<start<7
            def index(j):
                return i+32*(j//25)
            # The unswept cross-section is also present when stalled.
            k=index(int(front*100))
            bite=max(0,self.slices[k][int(front*100)%25]-h)
            if bite:
                self.force+=width*bite*self.soil.resistance(k,h)
            for j in range(int(start*100),int(front*100)):
                k=index(j)
                column=self.slices[k]
                dh=max(0,column[j%25]-h)*width/CELL
                if not dh:
                    continue
                column[j%25]-=dh
                self.cells[k]=sum(column)/25
                touched.add(k)
                self.cut+=dh*CELL*.01
                self.pending+=dh*CELL*.01
                if self.pending>=VOLUME:
                    self.pending-=VOLUME
                    # Allocate the newly detached parcel in the first free
                    # space above the bed so birth does not inject overlap.
                    cz=front+RADIUS+.012
                    cy=max(h,ground(self.cells,cx,cz))+RADIUS
                    for px,py,pz in sorted(self.grains+added,key=lambda p:p[1]):
                        rise=(2*RADIUS)**2-(px-cx)**2-(pz-cz)**2
                        if rise>0 and abs(py-cy)<rise**.5:
                            cy=py+rise**.5
                    added.append((cx,cy,cz))
                    self.birth.append(cz)
        # All strips see the same pre-cut neighbourhood during this tick.
        for k in touched:
            self.soil.column(k,self.cells[k],self.packed[k])
        centre=plus(plus(edge,up,self.height/2),forward,-self.thickness/2)
        velocity=tuple((p-q)/DT for p,q in zip(edge,old[0]))
        print(len(added),*centre,*velocity,*left,*up,*forward,*self.cells,
              *(v for grain in added for v in grain),file=self.metal.stdin,flush=True)
        data=list(map(float,self.metal.stdout.readline().split()))
        assert len(data)==3+3*len(self.birth) and all(map(isfinite,data))
        self.reaction=tuple(x/DT for x in data[:3])
        self.grains=list(zip(data[3::3],data[4::3],data[5::3]))
        loss=(sum(self.initial)-sum(self.cells)-sum(self.rut))*CELL**2
        assert abs(loss-self.cut)<1e-8 and abs(loss-self.pending-len(self.grains)*VOLUME)<1e-8

    def deposit(self,edge):
        # Freeze the last particle locations for a volume balance, including
        # the fraction of a parcel left at the lip. No post-pass settling.
        final=self.cells.copy()
        spilled=0
        for x,y,z in self.grains:
            if not (0<=x<8 and 0<=z<8):
                spilled+=VOLUME
                continue
            final[int(x*4)+32*int(z*4)]+=VOLUME/CELL**2
        final[int(edge[0]*4)+32*int(edge[2]*4)]+=self.pending/CELL**2
        assert abs((sum(final)+sum(self.rut)-sum(self.initial))*CELL**2+spilled)<1e-8
        return final


class Tractor:
    # Compound-body approximation with a moving implement. Inertia boxes
    # are half extents. Use the neutral diagonal tensor and parallel axes.
    def __init__(self,g,item):
        bodies=item['body']
        self.mass=sum(b['mass'] for b in bodies)
        self.com=tuple(sum(b['mass']*b['center_of_mass'][i] for b in bodies)/self.mass for i in range(3))
        self.inertia=tuple(sum(b['mass']*(b['inertia_box'][j]**2/3+
            (b['center_of_mass'][j]-self.com[j])**2) for b in bodies for j in range(3) if j!=i)
            for i in range(3))
        self.body=RigidBody(g,self.mass,self.inertia,DT)
        self.rotation=(0,0,0,1)
        self.pos=plus((4,0,-3.2),self.com)
        self.speed=self.spin=self.angle=ZERO
        self.shoe,=item['track_pair']
        self.pivot,self.ball=(j['at'] for j in item['joint'])
        self.face=next(b['cut']['face'] for b in bodies if b['name']=='blade')
        self.stations=[(sign*self.shoe['x'],self.shoe['axle_y']-self.shoe['radius'],
            (i-(self.shoe['stations']-1)/2)*self.shoe['spacing'])
            for sign in (1,-1) for i in range(self.shoe['stations'])]

    def pose(self,pins):
        x,y,z,w=self.rotation
        self.axes=((1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y)),
                   (2*(x*y-w*z),1-2*(x*x+z*z),2*(y*z+w*x)),
                   (2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)))
        left,up,front=self.axes
        self.angle=(-asin(front[1]),atan2(front[0],front[2]),atan2(left[1],up[1]))
        assert max(map(abs,self.angle))<.2 and max(map(abs,self.speed))<4,(self.angle,self.speed)
        self.origin=plus(self.pos,rotate(self.axes,self.com),-1)
        pin,tilt=map(radians,pins)
        arm=rotate(orientation(pin,0,0),plus(self.ball,self.pivot,-1))
        ball=plus(self.origin,rotate(self.axes,plus(self.pivot,arm)))
        axes=tuple(rotate(self.axes,v) for v in orientation(0,tilt,0))
        return plus(ball,rotate(axes,plus(self.face['at'],self.ball,-1))),axes

    def advance(self,lane,edge,tracks,share,demand,mu):
        # Aggregate station reactions for the game pair solver.
        # Vertical compliance and lateral scrub are
        # fixture parameters, independent of the engine's drawbar limit.

        forward=(sin(self.angle[1]),0,cos(self.angle[1]))
        across=(forward[2],0,-forward[0])
        normal=[0.,0.]
        moment=ZERO
        weight=self.mass*9.81
        force=ZERO  # Gravity is included in the retail motion step.
        contacts=[]
        def apply(at,f):
            nonlocal force,moment
            force=plus(force,f)
            moment=plus(moment,cross(at,f))
        for i,station in enumerate(self.stations):
            side=i//self.shoe['stations']
            r=rotate(self.axes,plus(station,self.com,-1))
            x,y,z=plus(self.pos,r)
            v=plus(self.speed,cross(self.spin,r))
            compression=.035+ground(lane.cells,x,z)-y
            n=max(0,weight/len(self.stations)*(compression/.035-.060*v[1]/.035)) if compression>0 else 0
            if z>=0 and n>0:
                k=int(x/CELL)+32*int(z/CELL)
                pressure=lane.soil.resistance(k,y,cut=False,depth=max(0,compression-.035))
                n=min(n,pressure*self.shoe['spacing']*self.shoe['width'])
            normal[side]+=n
            apply(r,(0,n,0))
            contacts.append((side,r,v,n))
        lane.compact(contacts,self.shoe,self.pos,self.axes[2])
        # Unilateral cutting resistance cannot pull a stopped machine
        # backwards. Limit the reaction to momentum plus available thrust.
        velocity=dot(self.speed,forward)
        capacity=sum(min(tracks.drive['rimpull']/2,n*m*self.shoe['longitudinal_friction'])
                     for n,m in zip(normal,mu))
        rolling=min(self.shoe['rolling_resistance']*sum(normal),abs(velocity)*self.mass/DT)
        rolling=copysign(rolling,velocity)
        available=max(0,self.mass*velocity/DT+capacity-rolling+dot(lane.reaction,forward))
        resistance=min(lane.force,available)
        apply(plus(edge,self.pos,-1),plus(lane.reaction,forward,-resistance))
        apply((0,-self.com[1],0),plus(ZERO,forward,-rolling))
        offsets=[rotate(self.axes,(s*self.shoe['x'],-self.com[1],0)) for s in (1,-1)]
        arms=[cross(r,forward) for r in offsets]
        def angular(t):
            return rotate(self.axes,[dot(a,t)/i for a,i in zip(self.axes,self.inertia)])
        # Predict unconstrained velocities. Both calls start at the same
        # state so gravity and external forces enter the final step once.
        free,omega=self.body.forces(self.rotation,self.speed,self.spin,force,moment)
        residual=[dot(free,forward)+dot(omega,r) for r in arms]
        matrix=[1/self.mass+dot(a,angular(b)) for a in arms for b in arms]
        thrust=tracks.step(DT,share,demand,normal,mu,residual,matrix,
                           measured=[velocity+dot(self.spin,r) for r in arms])
        for r,t in zip(offsets,thrust):
            apply(r,plus(ZERO,forward,t))
        for side,r,v,n in contacts:
            limit=tracks.lateral[side]*n/max(1,normal[side])
            scrub=max(-limit,min(limit,-dot(v,across)*n/.28))
            apply(r,plus(ZERO,across,scrub))
        self.speed,self.spin=self.body.forces(self.rotation,self.speed,self.spin,force,moment)
        self.pos,self.rotation=self.body.integrate(self.pos)
        return thrust,resistance


def push(g,item,script,metal,grip=.55,strength=370000,raised=False,freeze=False,feedback=True,
         packing=True,preload=False,bearing=1000000):
    g.seat(item)
    g.tool(item)
    tracks=Tracks(g,item)
    vehicle=Tractor(g,item)
    road(g,0,0)
    lane=Lane(vehicle.face,metal,Material(g,strength,bearing),packing,preload)
    g.put(CELLS,'4096f',*([0.]*512+lane.cells+[.15]*2560))
    pins=[0.,0.]
    command=pins.copy()
    rams=[actuator(item,key) for key in ('hoist','roll')]
    edge,axes=vehicle.pose(pins)
    frames=[]
    trace=[]
    trim=0
    cut=0
    for tick in range(300):
        # Feed current bed into retail height queries, including the flat approach.
        g.put(CELLS+512*4,'1024f',*lane.cells)
        # Straight throttle. Mirror trimTracks' one-tick seat adjustment.
        angle=(.08+.84*abs(trim)*.025)*1.570796327 if trim else 0
        share,_,l,r=g.drive(g.ranges[0],dict(travel=cos(angle),steering=-copysign(sin(angle),trim)))
        readings=g.motion(vehicle.axes[2],vehicle.speed,tracks.belts)
        speed,bl,br,braking,state=readings
        target=.38 if raised else 0
        grade=g.grade(axes,edge,target,0,0,0)
        body=plus(edge,rotate(axes,g.origin),-1)
        samples=[]
        for dz in (0,1,-1):
            for side in (1,0,-1):
                x,y,z=plus(edge,axes[0],side*g.width/2)
                h=g.ground(x,z)
                samples.append(g.ground(x+dz*axes[2][0],z+dz*axes[2][2])-h if dz else y-h)
        origin=vehicle.origin
        row=[DT,1,share,speed,0,*grade,*pins,*body,*axes[1],body[1]-ground(lane.cells,body[0],body[2]),
             command[0],0,0,0,*samples,bl,br,braking,state,cut,tracks.load,trim,*axes[2],*origin,
             *vehicle.axes[1],*vehicle.axes[2],origin[1]-ground(lane.cells,origin[0],origin[2])]
        print(*row,file=script.stdin,flush=True)
        asks=list(map(float,script.stdout.readline().split()))
        assert len(asks)==3 and abs(asks[2])<=11,(tick,asks)
        trace.append(row+asks)
        trim=asks[2]
        for i,(axis,rate,group) in enumerate(rams):
            cmd=0 if freeze and tick>=60 else asks[i]
            command[i],_=g.valve(axis,rate,command[i],pins[i],cmd,DT,group=group)
            pins[i]+=.7*(command[i]-pins[i])
        old=edge,axes[0]
        ramp=min(1,(tick+1)*DT/tracks.drive['stroke_s'])
        if not feedback:
            lane.reaction=ZERO
        thrust,resistance=vehicle.advance(lane,edge,tracks,share,(ramp*l,ramp*r),(grip,grip))
        edge,axes=vehicle.pose(pins)
        lane.sweep(old,edge,axes)
        # The cut channel is an impulse proxy, not a calibrated game reading.
        cut=max(0,resistance-(lane.reaction[2] if feedback else 0))*DT
        frames.append(dict(edge=edge,pos=vehicle.origin,angle=vehicle.angle,v=dot(vehicle.axes[2],vehicle.speed),
               belts=tracks.belts,pull=thrust,load=tracks.load,lift=asks[0],force=resistance,soil=-lane.reaction[2],
               rut=max(lane.rut),volume=lane.cut,grains=lane.grains,bed=lane.cells[16::32]))
    advanced=sum(z-b>.25 for (_,_,z),b in zip(lane.grains,lane.birth))
    final=lane.deposit(edge)
    assert all(a['volume']<=b['volume'] for a,b in zip(frames,frames[1:]))
    print('D9 %.2f m travel, %.3f m³ cut, %d of %d parcels advanced >25 cm, %d slow ticks' %
          (vehicle.origin[2]+3.2,lane.cut,advanced,len(lane.grains),sum(f['v']<.15 for f in frames[60:])))
    return dict(frames=frames,initial=lane.initial[16::32],final=final,advanced=advanced),trace


def run_push(g,item,source,exe,directory,env):
    check_dynamics(g)
    check_packing(g)
    check_material(g)
    fixture=HERE/'retail_pass.lua'
    pipes=dict(text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    results={}
    with tempfile.TemporaryDirectory() as temp:
        step=Path(temp)/'d9.lua'
        step.write_text(source)
        for name,options in [('Normal',{}),('Raised',dict(raised=True)),('Loose',dict(grip=.15)),
                             ('Hard',dict(strength=1200000)),('Fixed',dict(grip=.15,freeze=True)),
                             ('Detached',dict(feedback=False)),('Rigid',dict(packing=False)),
                             ('Preloaded',dict(preload=True)),('Soft',dict(grip=.15,bearing=380000))]:
            print(name,flush=True)
            with subprocess.Popen([os.environ.get('LUA','lua'),fixture,'sc_d9',step,'push'],**pipes) as script, \
                 subprocess.Popen([exe,directory,'--push'],env=env,**pipes) as metal:
                results[name],trace=push(g,item,script,metal,**options)
            assert script.returncode==metal.returncode==0
            luau=os.environ.get('LUAU') or shutil.which('luau')
            if luau:
                data=',\n'.join('{'+','.join(map(str,row))+'}' for row in trace)
                replay=Path(temp)/'push.luau'
                replay.write_text('local replay={'+data+'}\nlocal arg={"sc_d9",assert(loadstring([====['+
                                  source+']====])),"push"}\n'+fixture.read_text())
                subprocess.run([luau,replay],check=True)
    for key,run in results.items():
        frames=run['frames']
        print(key,'end speed, peak pitch (rad), max rut (mm), mean resistance (kN)',
              *(round(v,4) for v in [frames[-1]['v'],max(abs(f['angle'][0]) for f in frames),
                frames[-1]['rut']*1000,sum(f['force'] for f in frames)/len(frames)/1000]))
    # Preserve the original 3.5 s regression window before checking the extended pass.
    normal,raised,loose,hard,fixed=(results[k]['frames'][:210] for k in ('Normal','Raised','Loose','Hard','Fixed'))
    # Identical drive and cutting pressure, with only loose-grain feedback
    # removed. Prove the reaction reaches the tracks, not just the report.
    detached=results['Detached']['frames'][:210]
    assert normal[:50]==detached[:50]
    def pull(frames):
        return sum(sum(f['pull']) for f in frames[120:])/len(frames[120:])
    assert pull(normal)>pull(detached)+10000 and normal[-1]['pos'][2]<detached[-1]['pos'][2]
    print('D9 late mean pull with/without grain feedback (kN)',round(pull(normal)/1000,1),round(pull(detached)/1000,1))
    assert all(f['volume']==0 and not f['grains'] and f['soil']==0 for f in raised)
    assert all(f['bed']==results['Raised']['initial'] for f in raised)
    assert normal[-1]['volume']>1 and results['Normal']['advanced']>50
    assert sum(f['soil']>1000 for f in normal)>60
    assert min(f['v'] for f in normal[90:])>.75 and normal[-1]['pos'][2]<raised[-1]['pos'][2]
    assert any(min(f['belts'])-f['v']>.6 and f['lift']>0 for f in loose[60:])
    assert min(f['v'] for f in loose[60:])<.2 and loose[-1]['v']>.65
    assert abs(fixed[-1]['v'])<.05 and loose[-1]['pos'][2]>fixed[-1]['pos'][2]+.6
    assert max(f['force'] for f in hard)>500000 and hard[-1]['volume']>.25
    assert sum(f['v']<.15 for f in hard[60:])<35 and min(f['edge'][1] for f in hard[60:])>-.05
    packed=results['Normal']['frames']
    rigid=results['Rigid']['frames']
    assert rigid[:50]==packed[:50] and packed[-1]['rut']>0
    assert rigid[-1]['rut']==0 and packed[-1]['rut']>.001
    assert packed[-1]['pos']!=rigid[-1]['pos'] and abs(packed[-1]['volume']-rigid[-1]['volume'])>1e-4
    assert results['Raised']['frames'][-1]['volume']==0
    preloaded=results['Preloaded']['frames']
    assert sum(f['force'] for f in preloaded[:210])>sum(f['force'] for f in normal)*1.01
    soft=results['Soft']['frames']
    assert max(abs(f['angle'][0]) for f in soft)>2*max(abs(f['angle'][0]) for f in loose)
    assert all(a['rut']<=b['rut'] for a,b in zip(packed,packed[1:]))
    print('D9 deepest track settlement (mm)',round(packed[-1]['rut']*1000,2))
    build=HERE.parent/'build'
    build.mkdir(exist_ok=True)
    report=(HERE/'push_report.html').read_text().replace('/*DATA*/',json.dumps(results,separators=(',',':')))
    (build/'d9-push.html').write_text(report)
    print('D9 replay written to build/d9-push.html')
