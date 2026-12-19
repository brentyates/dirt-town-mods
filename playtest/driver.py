"""Closed-loop driver. Metres, radians and right-positive steering at the seat."""
import math

TRACKED={'sc_d9','sc_breaker800','sc_t320','sc_pb600','sc_r30'}
VEHICLES=TRACKED | {'sc_line14','sc_ps14','sc_c600'}
BRAKE={'travel':0.,'steering':0.,'brake':1.}


class Halt(Exception):
    pass


def angle(a):
    return math.atan2(math.sin(a),math.cos(a))


def limit(x,lo,hi):
    return min(max(x,lo),hi)


def number(v,low,high):
    if type(v) not in (float,int) or not low<=v<=high:
        raise Halt(f'Expected number in [{low}, {high}], got {v!r}')
    return float(v)


def plan(route,keys,tracked):
    if not isinstance(route,list) or not 1<=len(route)<=512:
        raise Halt('Expected 1 to 512 route segments')
    for part in route:
        if not isinstance(part,dict) or set(part)-{'go','to','turn','hold','axes','speed','timeout','reverse','recover','until','retreat'}:
            raise Halt(f'Unknown route instruction {part!r}')
        if len({'go','to','turn','hold'}.intersection(part))!=1:
            raise Halt('Choose one movement per segment')
        if 'turn' in part:
            if not tracked: raise Halt('Pivot requires tracks')
            number(part['turn'],-180,180)
        if 'to' in part:
            if not isinstance(part['to'],list) or len(part['to'])!=2: raise Halt('Expected [x,z]')
            for v in part['to']: number(v,-100000,100000)
        if 'go' in part: number(part['go'],-100,100)
        if 'hold' in part: number(part['hold'],.05,60)
        number(part.get('speed',.65),.05,2.5)
        number(part.get('timeout',120),.1,300)
        if type(part.get('reverse',False))!=bool or type(part.get('recover',False))!=bool:
            raise Halt('Expected boolean flags')
        if 'reverse' in part and 'to' not in part: raise Halt('Use a negative distance for reverse')
        if 'until' in part:
            target=part['until']
            if ('hold' not in part or not isinstance(target,list) or len(target)!=4 or
                not isinstance(target[0],str) or target[1] not in ('clearance','pitch','bank') or
                target[2] not in ('>=','<=')): raise Halt('Invalid implement target')
            number(target[3],-90,90)
        axes=part.get('axes',{})
        if not isinstance(axes,dict): raise Halt('Expected named axes')
        if 'retreat' in part and (part['retreat'] is not True or not -1.5<=part.get('go',0)<0 or
                part.get('speed',.65)>.4 or axes or part.get('recover')):
            raise Halt('Retreat requires a short slow reverse with tools off')
        for key,v in axes.items():
            if key not in keys[3:]: raise Halt(f'Unavailable implement {key}')
            number(v,-1,1)


def clear(frame,direction,retreat=False):
    # Near is in machine coordinates with +x left and +z forward.
    for slot,x,z in frame['near']:
        if (direction==0 and math.hypot(x,z)<8) or (direction and abs(x)<4.25 and -1<direction*z<10):
            raise Halt(f'Machine {slot} within stopping corridor')
    grid=frame['ground']
    if len(grid)!=18 or not all(math.isfinite(v) for v in grid): raise Halt('Invalid ground readings')
    if frame.get('outside',0) & (0x1ff if direction<0 else 0x7fc0):
        raise Halt('Map boundary')
    here=grid[6:9]
    nextrow=grid[9:12] if direction>0 else grid[3:6]
    limit=1.6
    stepLimit=1.9
    if retreat:
        # After braking, the outer sample may be on the bank beyond
        # the track. Only back down toward a level, unobstructed lane.
        body=frame.get('bodies',{}).get('carrier',[])
        if not (frame['vehicle'] in ('sc_breaker800','sc_r30') and direction==-1 and len(body)==8 and
                abs(body[6])<.25 and 0<body[4]<.46 and max(nextrow)-min(nextrow)<.6 and
                nextrow[1]<here[1]):
            raise Halt('No safe downhill retreat')
        if frame['vehicle']=='sc_r30':
            # A steady climb can rise over 1.9 m in the 5 m rear lookback.
            # Only accept it when both tracks face uphill and the sampled
            # grade agrees with the actual pitch of the loaded chassis.
            slope=body[4]/math.sqrt(1-body[4]**2)
            if abs(body[6])>=.16 or max(here)-min(here)>.85 or not all(
                    0<h-b<2.45 and abs(h-b-5*slope)<1.05 for h,b in zip(here,nextrow)):
                raise Halt('Uneven picker retreat')
            stepLimit=2.45
        else:
            limit=2.0
    if abs(here[0]-here[2])>limit or (direction and
        (abs(nextrow[0]-nextrow[2])>1.6 or max(abs(a-b) for a,b in zip(here,nextrow))>stepLimit)):
        raise Halt('Unsafe bank or sudden change in ground')


class Driver:
    def __init__(self,route,start):
        self.tracked=start['vehicle'] in TRACKED
        plan(route,start['controls'],self.tracked)
        self.route=route
        self.index=-1
        self.last=start
        self.velocity=0.
        self.spent=0.
        self.reason='starting'
        self.begin(start)

    def begin(self,f):
        self.index+=1
        self.age=self.rest=self.stall=self.recovery=self.power=0.
        self.retried=False
        self.pivotError=None
        self.pivotAge=0.
        if self.index==len(self.route):
            self.reason='finished'
            return
        self.part=p=self.route[self.index]
        self.reason=next(k for k in ('go','to','turn','hold') if k in p)
        x,_,z=f['position']
        self.start=(x,z)
        self.dir=-1 if p.get('go',1)<0 or p.get('reverse') else 1
        self.yaw=f['yaw']-math.radians(p.get('turn',0))
        self.goal=p.get('to',(x+math.sin(self.yaw)*p.get('go',0),z+math.cos(self.yaw)*p.get('go',0)))
        self.length=math.dist(self.start,self.goal)
        if self.length>100: raise Halt('Waypoint more than 100 m away')
        self.best=self.length
        self.settling=False

    def next(self,f):
        if self.index==len(self.route): return None
        current=f['position']
        dt=(f['sample_ms']-self.last['sample_ms'])/1000
        if dt<=0: return self.command if hasattr(self,'command') else BRAKE
        if dt>.24: raise Halt('Stale position')
        x,_,z=current
        dx,dz=x-self.last['position'][0],z-self.last['position'][2]
        if math.hypot(dx,dz)>.3+dt*5: raise Halt('Position discontinuity')
        yaw=f['yaw']
        self.velocity+=( (dx*math.sin(yaw)+dz*math.cos(yaw))/dt-self.velocity)*min(dt*9,1)
        self.age+=dt
        self.spent+=dt
        self.last=f
        if self.age>self.part.get('timeout',120) or self.spent>3600: raise Halt('Route deadline')
        self.command=self.control(f,dt,x,z,yaw)
        return self.command

    def pivot(self,error,dt,effort):
        if self.pivotError is None or abs(error)<self.pivotError-.025:
            self.pivotError=abs(error)
            self.pivotAge=0.
        self.pivotAge+=dt
        if self.pivotAge>3: raise Halt('No turning progress')
        # A gentle finishing turn can stick against the uphill track.
        # Increase effort only while yaw is stalled, preserving the timeout.
        if self.last['vehicle'] in ('sc_breaker800','sc_r30') and self.pivotAge>.45:
            effort=min(.75,effort+.45*(self.pivotAge-.45))
        return math.copysign(effort,error)

    def control(self,f,dt,x,z,yaw):
        p=self.part
        tools=p.get('axes',{})
        # Keep a deliberately continuous cutter running as we stop between
        # consecutive cutting segments. Never carry lift, travel or press
        # inputs across a boundary, recovery, abort or the end of a route.
        stopAxes=BRAKE
        cutting=f['vehicle']=='sc_breaker800' and tools.get('mulch')==1
        if cutting and self.index+1<len(self.route):
            following=self.route[self.index+1].get('axes',{})
            if following.get('mulch')==1 and not following.get('lift') and not tools.get('lift'):
                stopAxes={**BRAKE,'mulch':1}
        if self.settling:
            self.rest=self.rest+dt if abs(self.velocity)<.08 else 0
            if self.rest>.35:
                self.begin(f)
                return stopAxes
            return stopAxes
        if 'hold' in p:
            if 'until' in p:
                name,measure,op,target=p['until']
                pose=f['bodies'].get(name)
                if not pose or len(pose)!=8: raise Halt('Missing body pose for '+name)
                if measure=='clearance': value=pose[7]
                else:
                    component=pose[4 if measure=='pitch' else 6]
                    value=math.degrees(math.asin(limit(component,-1,1)))
                if (value>=target if op=='>=' else value<=target):
                    self.begin(f)
                    return stopAxes
                if self.age>=p['hold']: raise Halt('Implement target timed out for '+name)
            if self.age>=p['hold']:
                self.begin(f)
                return stopAxes
            return {**BRAKE,**tools}
        if 'turn' in p:
            clear(f,0)
            error=angle(yaw-self.yaw)
            if abs(error)<.045:
                self.settling=True
                return stopAxes
            return {**tools,'steering':self.pivot(error,dt,limit(abs(error)*1.2,.29,.75))}
        d=self.dir
        if self.recovery>0:
            self.recovery-=dt
            if self.recovery<.45: return BRAKE
            clear(f,-d)
            return {'travel':-.42*d}
        retreat=p.get('retreat',False)
        clear(f,d,retreat)
        gx,gz=self.goal
        remaining=math.hypot(gx-x,gz-z)
        self.best=min(self.best,remaining)
        speed_now=abs(self.velocity)
        stop=.24+min(.45,speed_now*.37)
        # Flower Hill D9 in low rolled only 5 cm after braking at 0.54 m/s.
        # Keep the wider approach for fast runs and unmeasured drivetrains.
        precision=f['vehicle']=='sc_d9' and 0<f.get('range',1)<.34 and p.get('speed',.65)<=.7
        # M800 at range 2 rolled 3–8 cm at 0.48–0.69 m/s in both directions.
        if f['vehicle']=='sc_breaker800' and f.get('range')==.75 and p.get('speed',.65)<=.7:
            precision=True
        if precision and speed_now<.8:
            stop=.075+.14*speed_now
        if remaining<stop:
            self.settling=True
            return stopAxes
        if remaining>self.best+1.5: raise Halt('Diverging from route')
        # Aim along the line between the original start and the waypoint.
        ux,uz=(gx-self.start[0])/self.length,(gz-self.start[1])/self.length
        along=(gx-x)*ux+(gz-z)*uz
        if along<-.25: raise Halt('Overshot waypoint')
        lateral=ux*(z-self.start[1])-uz*(x-self.start[0])
        # A straight cut ends at the requested distance. With small
        # sideslip, chasing the original point can pivot a working drum
        # across the cut. Keep absolute waypoint steering unchanged.
        straightCut=cutting and 'go' in p
        if straightCut and abs(lateral)>1.0: raise Halt('Cut left the lane')
        # Within the old tolerance, stop instead of pivoting to chase a
        # few centimetres of lateral drift at the end of a straight pass.
        if (straightCut or (precision and remaining<.24)) and along<stop:
            self.settling=True
            return stopAxes
        lead=max(0,along-2.5-abs(self.velocity))
        bearing=math.atan2((gx-lead*ux-x)*d,(gz-lead*uz-z)*d)
        if straightCut:
            # Keep at least 2 m of steering lookahead even when the end
            # of a cut is closer than the side drift accumulated on a bank.
            bearing=self.yaw+math.atan2(lateral,max(2.,along-lead))
        error=angle(yaw-bearing)
        if straightCut and abs(error)>.65: raise Halt('Cut lost heading')
        if retreat:
            if abs(angle(yaw-self.yaw))>.18 or abs(lateral)>.25:
                raise Halt('Retreat drift')
            error=0
        if abs(error)>.65 and self.tracked:
            clear(f,0)
            return {'steering':self.pivot(error,dt,.57)}
        self.pivotError=None
        if abs(error)>1.2: raise Halt('Waypoint outside steering arc')
        speed=min(p.get('speed',.65),.3+.42*remaining)
        if self.velocity*d>speed+.32: return {**BRAKE,**tools}
        if self.velocity*d<-.45: raise Halt('Rolling the wrong way')
        self.power=limit(self.power+dt*limit((speed-self.velocity*d)*1.6,-1,1),.12,.94)
        self.stall=self.stall+dt if self.power>.68 and self.velocity*d<.07 else 0
        if self.stall>2.5:
            if not p.get('recover') or self.retried: raise Halt('No forward progress')
            self.recovery=1.8
            self.retried=True
            self.stall=self.power=0
            return BRAKE
        if self.tracked:
            steer=0 if abs(error)<.018 else math.copysign(self.power*limit(.14+abs(error)*.96,.14,.75),error)
            # Give the M800's straight-ahead relief a chance before the
            # stall timeout. A small heading correction held it off on a bank.
            if cutting and d>0 and self.stall>.25 and abs(error)<.20:
                steer=limit(steer,-.18,.18)
        else:
            steer=limit(1.5*error*d,-.8,.8)
        return {**tools,'travel':d*self.power,'steering':steer}
