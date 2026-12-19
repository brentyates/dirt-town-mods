"""D2C66119 paired hydrostat, station grouping and static-ground impulses."""
from math import degrees, isfinite
from struct import pack, unpack

from mac_controls import MACHINE, STACK, arm
from mac_dynamics import BODY, MOTION, RigidBody
from mac_support import check_support

STATIONS=0x60000
CONTACTS=0x64000
DRIVER, SETTINGS, TRIM=0x69000,0x6b000,0x6c000

BELTS=0x5c000
PARAMS=SETTINGS+0x80
GRIP=SETTINGS+0x7fc
SPEED=DRIVER+0x143c


class Tracks:
    def __init__(self,g,item):
        self.g=g
        self.drive,=item['hydrostatic_drive']
        self.shoe,=item['track_pair']
        self.power=item['engine'][0]['power']
        self.rows=BELTS,BELTS+0x78
        g.put(MACHINE+0xf30,'QQ',BELTS,BELTS+0xf0)
        g.put(BELTS,'240x')
        g.put(PARAMS,'224x')
        g.put(GRIP,'ff',self.shoe['longitudinal_friction'],self.shoe['lateral_friction'])
        for row in self.rows:
            g.put(row+0xc,'f',self.shoe['radius'])
            g.put(row+0x40,'B',1)
        d=self.drive
        g.put(DRIVER+0xf30,'Q',BELTS)
        g.put(DRIVER+0xc98,'IB',0,0)
        g.put(DRIVER+0x12e8,'Q',SETTINGS)
        g.put(DRIVER+0x6d0,'f',0)
        g.put(DRIVER+0x6ec,'968x')  # two histories of 120 floats plus their indices
        g.put(SETTINGS+0xfc,'ff',d['brake_rise_s'],d['stroke_s'])
        g.put(TRIM+0x30,'ff',0,0)
        g.put(PARAMS+0x68,'fff',d['rimpull'],self.power,d['top_speed'])
        g.put(PARAMS+0x88,'ff',d['turn_speed'],d['pivot_speed'])
        self.belts=(0,0)
        self.load=0

    def power_budget(self,watts):
        # Explicit sensitivity input. The mod caller supplies full rated
        # power to the guest by default, even while the pump is loaded.
        assert 0<=watts<self.power
        self.g.put(PARAMS+0x6c,'f',self.power-watts)

    def scalar(self,index,value):
        self.g.cpu.reg_write(arm.UC_ARM64_REG_S0+index,int.from_bytes(pack('<f',value),'little'))

    def controls(self,dt,share,request,brake):
        # Skip only the virtual lookup of the drive parameters. A fixed
        # range primes its own history on the first tick.
        g=self.g
        g.put(SETTINGS+0x940,'ifififif',-1,request[0],-1,request[1],-1,brake,-1,share)
        g.cpu.reg_write(arm.UC_ARM64_REG_X0,DRIVER)
        g.cpu.reg_write(arm.UC_ARM64_REG_X2,TRIM)
        g.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        self.scalar(0,dt)
        g.run(0x14cd60,0x244800,5000)
        g.cpu.reg_write(arm.UC_ARM64_REG_X0,PARAMS)
        g.run(0x244810,0x14d1a4,3000)
        assert g.cpu.reg_read(arm.UC_ARM64_REG_SP)==STACK
        left,right,applied=(g.number(arm.UC_ARM64_REG_S0+i) for i in (8,10,9))
        return (left,right),applied,g.number(arm.UC_ARM64_REG_S0)

    def demand(self,share,request,measured,brake=0,dt=None,pivot=False,scrub=0):
        # Use the previous solve's feedback. x3 is the measured carrier
        # speed at each track. No accessory power draw or engine derate.
        g=self.g
        g.put(SPEED,'ff',*measured)
        if dt is None:
            # Steady-state unit tests bypass the histories.
            for i,v in enumerate((*request,brake,share,0,1,1)):
                self.scalar(i,v)
            g.call(0x243fe0,BELTS,GRIP,PARAMS,SPEED,0)
        else:
            (left,right),applied,_=self.controls(dt,share,request,brake)
            if pivot:
                # Enter the installed drive at the same call boundary as
                # the loader, with the operator holding a full pivot.
                g.run(0x14d1a4,0x14d1d4)
                assert g.number(arm.UC_ARM64_REG_S6)==1 and applied==0
                assert g.cpu.reg_read(arm.UC_ARM64_REG_X3)==SPEED
                peak=max(map(abs,measured))
                if min(abs(left),abs(right))>.45 and left*right<0 and peak<.6:
                    extra=max(0,scrub-10)*min(1,max(0,(.30-peak)/.20))
                    self.scalar(6,1+.2*min(1,(.60-peak)/.45)+extra*.15/9)
                    if scrub:
                        assert 1<=scrub<=19 and g.cpu.reg_read(arm.UC_ARM64_REG_X1)==GRIP
                        # Temporary x1 pair, as in the Mac callback. Poison it
                        # after the call to catch later reads of the pointer.
                        g.put(GRIP+16,'ff',2.25,.75-.023*min(10,scrub)-.025*extra)
                        g.cpu.reg_write(arm.UC_ARM64_REG_X1,GRIP+16)
                g.run(0x14d1d4,0x14d1d8,2000)
                if scrub:
                    g.put(GRIP+16,'ff',float('nan'),float('nan'))
                    assert g.read(GRIP,'ff')==(2.25,.75)
            else:
                g.run(0x14d1a4,0x14d1d8,2000)
        self.load,=unpack('<f',pack('<I',g.cpu.reg_read(arm.UC_ARM64_REG_W0)))

    def feedback(self,dt):
        g=self.g
        g.cpu.reg_write(arm.UC_ARM64_REG_X20,MACHINE)
        self.scalar(9,dt)
        g.run(0x2a3844,0x2a3a28)
        self.belts=tuple(g.read(row+0x24,'f')[0] for row in self.rows)
        assert 0<=self.load<=1 and all(map(isfinite,self.belts))

    def apply(self,dt,across,active):
        # Apply every forward impulse before solving lateral contact.
        # Fixed ground has no second body or auxiliary relative motion.
        g=self.g
        g.put(MACHINE+0xd90,'2Q',0,0)
        g.put(MACHINE+0xe90,'4f',0,0,0,0)
        g.put(MACHINE+0x2f0,'Q',0x65800)
        for i in active:
            g.cpu.reg_write(arm.UC_ARM64_REG_X21,BODY)
            g.cpu.reg_write(arm.UC_ARM64_REG_X23,CONTACTS+0xa0*i)
            g.run(0x29f208,0x29f44c)
        for i in active:
            contact=CONTACTS+0xa0*i
            g.put(contact+0x30,'4f',*across,0)
            g.put(contact+0x50,'4f',0,0,0,0)
            g.put(contact+0x88,'BB',0,0)
            for reg,value in ((20,i),(22,BODY),(23,contact),(24,MACHINE)):
                g.cpu.reg_write(arm.UC_ARM64_REG_X0+reg,value)
            self.scalar(8,dt)
            g.run(0x29fa64,0x2a026c)
        v,w=g.read(MOTION,'3f'),g.read(MOTION+16,'3f')
        assert all(map(isfinite,(*v,*w)))
        return v,w

    def stations(self,dt,centre,forward,contacts,grip):
        # Jolt motion and rotation are current after the free velocity
        # prediction. The body lookup and its lock are outside this guest.
        g=self.g
        # The flat bed has one friction coefficient per side. Evaluate
        # the two limits for unit load and scale at each active station.
        limits=[g.contact_limits(1,m,0,row) for row,m in zip(self.rows,grip)]
        points=[(s,p,v,n,limits[s][0]*n) for s,p,v,n in contacts]
        assert 0<len(points)<=32
        g.put(BODY,'4d',*centre,0)
        g.put(MACHINE+0xf18,'QQ',STATIONS,STATIONS+0x1a0*len(points))
        g.put(MACHINE+0xdc0,'Q',CONTACTS)
        for row in self.rows:
            g.put(row+0x5c,'3f',0,0,0)
        for i,(side,point,speed,n,cap) in enumerate(points):
            contact=CONTACTS+0xa0*i
            station=STATIONS+0x1a0*i
            g.put(station,'I',0)
            g.put(station+0x98,'I',side)
            g.put(contact,'4d4f',*point,0,*forward,0)
            g.put(contact+0x60,'4f',speed,n,cap,limits[side][1]*n)
            g.put(contact+0x70,'f',0)
            g.put(contact+0x8a,'B',int(n>0))
        g.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        g.cpu.reg_write(arm.UC_ARM64_REG_X0,MACHINE)
        g.run(0x29e3e4,0x29e5bc,4000)
        count=g.cpu.reg_read(arm.UC_ARM64_REG_W22)
        assert count==len({s for s,_,_,n,_ in points if n>0})
        if count:
            g.put(STACK+0x10,'f',dt)
            g.cpu.reg_write(arm.UC_ARM64_REG_X8,BODY)
            g.run(0x29e794,0x29eba4)
            # Non-predictive branch after the optional warm-start setting.
            g.run(0x29ebc4,0x29f098,4000)
        impulses=[g.read(CONTACTS+0xa0*i+0x70,'f')[0] for i in range(len(points))]
        for impulse,(_,_,_,n,cap) in zip(impulses,points):
            assert abs(impulse)<=cap*dt+.01 and (n>0 or impulse==0)
        for side,row in enumerate(self.rows):
            js=sum(j for j,p in zip(impulses,points) if p[0]==side)
            assert abs(g.read(row+0x5c,'f')[0]-js)<.01
            g.put(row+0x60,'ff',sum(v*n for s,_,v,n,_ in points if s==side),
                  sum(n for s,_,_,n,_ in points if s==side))
        self.feedback(dt)
        return [j/dt for j in impulses]


def check_transients(g,item,hz):
    tracks=Tracks(g,item)
    width=round(tracks.drive['stroke_s']*hz)
    assert 1<width<=120
    # Cross the ring boundary, shift, reverse one side, release and
    # reapply the brake. Range alone is primed at the first selection.
    low,mid,high=g.ranges
    history=[(0,0,low)]*width
    expected=0
    for i in range(126+width):
        left,right,share=(1,-.5,low) if i<115 else (-1,.25,mid) if i<125 else (0,1,high)
        brake=float(i<40 or 118<=i<124)
        request,applied,selected=tracks.controls(1/hz,share,(left,right),brake)
        history.append((left,right,share))
        history.pop(0)
        expected=min(brake,expected+1/(hz*tracks.drive['brake_rise_s']))
        for value,channel in zip((*request,selected),zip(*history)):
            assert abs(value-sum(channel)/width)<2e-6,(hz,i,value,channel)
        assert abs(applied-expected)<1e-6
    # Compare a settled first-range demand via the actual caller and the
    # direct entry used in the steady-state tests, including compliance.
    def state(t):
        return [g.read(row+0x48,'3f') for row in t.rows]
    tracks=Tracks(g,item)
    for _ in range(width):
        tracks.demand(low,(1,1),(0,0),dt=1/hz)
    filtered=state(tracks)
    tracks=Tracks(g,item)
    tracks.demand(low,(1,1),(0,0))
    for a,b in zip(filtered,state(tracks)):
        assert all(abs(x-y)<max(.01,abs(y)*2e-6) for x,y in zip(a,b))


def check_contacts(g,item,hz):
    zero=(0,0,0)
    body=RigidBody(g,50000,(100000,125000,75000),1/hz,gravity=zero)
    turns=[]
    for active in (None,0,1):
        body.forces((0,0,0,1),(.1,0,0),zero,zero,zero)
        tracks=Tracks(g,item)
        tracks.demand(1,(1,1),(0,0))
        # Split a contact in a 1:3 load ratio. The opposite belt is airborne.
        pts=[(i,(1-2*i,0,0),0,n if i==active else 0)
             for i in (0,1) for n in (62500,187500)]
        forces=tracks.stations(1/hz,(0,1,0),(0,0,1),pts,(.6,.6))
        v,w=tracks.apply(1/hz,(1,0,0),[i for i,p in enumerate(pts) if p[3]])
        if active is None:
            assert not any(forces) and w==zero and v[2]==0 and abs(v[0]-.1)<1e-6
        else:
            a,b=forces[2*active:2*active+2]
            assert a>0 and abs(3*a-b)<.1
            assert abs(v[0])<.1 and abs(v[2]-(a+b)/(hz*50000))<1e-6
            turns.append(w[1])
    assert turns[0]<0<turns[1] and abs(sum(turns))<1e-6


def check_pivot_feedback(g,item):
    # Flower Hill, D9 v19. Isolate the belt speed update by supplying the
    # solved impulses and load-weighted speeds directly. This does not
    # predict which soil or implement contacts produced those impulses.
    for hz in (30,60,120):
        dt=1/hz
        for share in g.ranges:
            tracks=Tracks(g,item)
            _,_,left,right=g.drive(share,dict(travel=0,steering=-1))
            for _ in range(hz//2):
                tracks.demand(share,(left,right),(0,0),dt=dt,pivot=True)
            for ratio,speeds in ((.9799,(0,0)),(.9801,(0,0)),(1,(0,0)),(1,(.03,-.012))):
                for row,sign,normal,v in zip(tracks.rows,(-1,1),(267400,171700),speeds):
                    target,_,limit=g.read(row+0x44,'fff')
                    assert sign*target>1 and abs(limit-324000)<1
                    g.put(row+0x5c,'fff',sign*ratio*limit*dt,normal*v,normal)
                tracks.feedback(dt)
                if ratio<.98:
                    assert tracks.belts[0]<-.8 and tracks.belts[1]>.8
                else:
                    assert max(abs(a-b) for a,b in zip(tracks.belts,speeds))<1e-6
    print('D9 loaded belt speed at the 98% force threshold passed in all ranges at 30/60/120 Hz')


def check_pinned_feedback(g,item):
    """Reproduce the v21 Flower Hill feedback cycle at stationary contact."""
    dt=1/60
    for share in g.ranges:
        tracks=Tracks(g,item)
        request=g.drive(share,dict(travel=0,steering=-1))[-2:]
        for _ in range(60):
            tracks.demand(share,request,(0,0),dt=dt,pivot=True,scrub=19)

        def sample(measured):
            tracks.demand(share,request,measured,dt=dt,pivot=True,scrub=19)
            # Imposed support and available pull. Only the lighter track
            # can slip at full assist. No moving soil or blade simulation.
            for row,sign,normal,cap in zip(tracks.rows,(-1,1),(302100,152400),(400000,350700)):
                limit,=g.read(row+0x48,'f')
                g.put(row+0x5c,'fff',sign*min(cap,limit)*dt,0.,normal)
            tracks.feedback(dt)
            assert abs(tracks.belts[0])<.001
            return limit/1000,tracks.belts[1]

        # Keep the v21 baseline separate from a stationary carrier input.
        history=[sample(tracks.belts) for _ in range(10)]
        for high,low in zip(history[2::2],history[3::2]):
            assert abs(high[0]-364.5)<.1 and .46<high[1]<.48
            assert abs(low[0]-285.9)<.2 and abs(low[1])<.001
        for _ in range(6):
            assert abs(sample((0,0))[0]-364.5)<.1
    print('D9 v21 pinned feedback cycle reproduced in all ranges at 60 Hz')


def pivot_sweep(g,item,d9=False):
    """One second from rest, with lateral contact at every authored station."""
    zero=(0,0,0)
    dt=1/60
    mass=sum(b['mass'] for b in item['body'])
    shoe,=item['track_pair']
    n,x=shoe['stations'],shoe['x']
    low,_,high=g.ranges

    def turn(sign,share,end_weight,lateral=None,assist=False,loaded=0,ease=False,second=False):
        config=item if lateral is None else dict(item,track_pair=[dict(shoe,lateral_friction=lateral)])
        tracks=Tracks(g,config)
        _,_,left,right=g.drive(share,dict(travel=0,steering=sign))
        assert (left,right)==(sign,-sign)
        # Level, symmetric test bed in the carrier frame. Constrain pitch
        # and roll by placing the mass centre in the contact plane. Use a
        # common squared radius of gyration of 3 m² to isolate track settings.
        body=RigidBody(g,mass,(3*mass,)*3,dt,gravity=zero)
        unit=mass*9.81/(2*(n-2+2*end_weight))
        rows=[(side,(x*(1-2*side),0,(i-(n-1)/2)*shoe['spacing']),
               unit*(end_weight if i in (0,n-1) else 1))
              for side in (0,1) for i in range(n)]
        v=w=zero
        angle=0
        level=window=pinned=0
        slow=stalled=False
        for tick in range(120 if loaded else 60):
            # Stress case with 61/39 support and imposed yaw resistance.
            # No blade, slope, moving grains or free lateral drift.
            torque=max(-loaded,min(loaded,w[1]*3*mass/dt))
            free,omega=body.forces((0,0,0,1),v,w,zero,(0,-torque,0))
            speeds=(free[2]-x*omega[1],free[2]+x*omega[1])
            tracks.demand(share,(left,right),speeds,dt=dt,pivot=assist and tick>0,
                          scrub=round(10*level))
            # Supply the same ramp as the script for a held, loaded turn.
            # The packaged script and release gates run separately in d9.lua.
            if ease:
                window+=degrees(w[1])*dt
                if (tick+1)%6==0:
                    slow,stalled=abs(window)<.6,abs(window)<.25
                    window=0
                pinned=pinned+dt if second and (stalled or (level>1 and slow)) else 0
                if tick>=12:
                    target=1.9 if pinned>=.7 else int(slow)
                    level=max(level-dt*(4 if level>1 else 1.5),min(target,level+dt*3))
            if assist:
                assert g.read(PARAMS+0x68,'ff')==(540000,328000)
                limit=364501 if second else 324001
                assert all(g.read(row+0x48,'f')[0]<=limit for row in tracks.rows)
            points=[(side,p,speeds[side],load) for side,p,load in rows]
            if loaded:
                points=[(side,p,speed,load*(1.22 if side==(sign>0) else .78))
                        for side,p,speed,load in points]
            mu=1.2 if loaded else .85
            tracks.stations(dt,zero,(0,0,1),points,(mu,mu))
            v,w=tracks.apply(dt,(1,0,0),range(2*n))
            angle+=degrees(w[1])*dt
        return -sign*angle

    # A centre contact has no lever arm for sideways scrub. Keep both
    # directions in this test even when belt requests are exactly opposite.
    even=turn(-1,low,1)
    ends=turn(-1,low,10)
    mirror=turn(1,low,10)
    fast=turn(-1,high,10)
    reduced=turn(-1,low,10,.60)
    assert even>0 and min(ends,mirror)>-.01 and abs(ends-mirror)<.05
    if shoe['lateral_friction']>.60:
        assert reduced+.01>=ends
    if d9:
        check_pivot_feedback(g,item)
        check_pinned_feedback(g,item)
        for sign in (-1,1):
            before=turn(sign,low,10,assist=True,loaded=130000)
            after=turn(sign,low,10,assist=True,loaded=130000,ease=True)
            print('D9 resisted pivot over two seconds (degrees)',sign,round(before,2),round(after,2))
            assert after>before+2 and before>=0
            for drag in (330000,480000):
                v20=turn(sign,low,10,assist=True,loaded=drag,ease=True)
                v21=turn(sign,low,10,assist=True,loaded=drag,ease=True,second=True)
                print('D9 fixed resistance (N m), direction, v20/v21 degrees',drag,sign,round(v20,2),round(v21,2))
                assert v21>v20+.5
        assisted=turn(-1,low,10,assist=True)
        opposite=turn(1,low,10,assist=True)
        assert assisted>ends and abs(opposite-assisted)<.05
        print('D9 first second with end loading, unassisted and assisted (degrees)',
              round(ends,2),round(assisted,2))
    return tuple(round(a,2) for a in (even,ends,mirror,fast,reduced))


def track_tests(g,item):
    g.seat(item)
    count=0
    for hz in (30,60,120):
        check_support(g,item,hz)
        check_transients(g,item,hz)
        check_contacts(g,item,hz)
        for share in g.ranges:
            def trial(travel,turn,grip=(.8,.8),v=0,brake=0):
                tracks=Tracks(g,item)
                _,_,l,r=g.drive(share,dict(travel=travel,steering=turn,brake=brake))
                mass=sum(b['mass'] for b in item['body'])
                normal=(mass*9.81/2,)*2
                x=tracks.shoe['x']
                body=RigidBody(g,mass,(mass,mass*x*x,mass),1/hz,gravity=(0,0,0))
                body.forces((0,0,0,1),(0,0,v),(0,0,0),(0,0,0),(0,0,0))
                tracks.demand(share,(l,r),(v,v),brake)
                pts=[(i,(x*(1-2*i),0,0),v,n) for i,n in enumerate(normal)]
                forces=tuple(tracks.stations(1/hz,(0,0,0),(0,0,1),pts,grip))
                # This symmetric body has two independent contact rows.
                matrix=g.read(STACK+0x40,'4f')
                assert max(abs(a-b) for a,b in zip(matrix,(2/mass,0,0,2/mass)))<1e-8
                speed,spin=tracks.apply(1/hz,(1,0,0),[0,1])
                assert abs(speed[2]-v-sum(forces)/(hz*mass))<1e-5
                assert abs(spin[1]-(forces[1]-forces[0])/(hz*mass*x))<1e-5
                for n,mu,f in zip(normal,grip,forces):
                    assert abs(f)<=min(tracks.drive['rimpull']/2,
                                       n*mu*tracks.shoe['longitudinal_friction'])+.1
                return forces,tracks.belts

            speed=item['hydrostatic_drive'][0]['top_speed']*share
            forward,_=trial(1,0)
            reverse,_=trial(-1,0)
            assert min(forward)>0 and max(abs(x+y) for x,y in zip(forward,reverse))<.1
            for sign in (-1,1):
                free,belts=trial(sign,0,(0,0))
                assert free==(0,0) and max(abs(b-speed*sign) for b in belts)<1e-5
                pivot,_=trial(0,sign)
                assert pivot[0]*sign>0>pivot[1]*sign
                stopped,belts=trial(sign,0,v=sign*speed,brake=1)
                assert all(f*sign<0 for f in stopped) and max(map(abs,belts))<=speed+1e-5,(sign,stopped,belts,speed)
            left,_=trial(1,0,(0,.8))
            right,_=trial(1,0,(.8,0))
            assert left[0]==right[1]==0 and left[1]==right[0]>0
            count+=10
    return count
