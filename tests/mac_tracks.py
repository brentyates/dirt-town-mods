"""D2C66119 paired hydrostat. The fixture supplies the two contact Jacobians."""
from math import isfinite
from struct import pack, unpack

from mac_controls import MACHINE, STACK, arm

BELTS=0x5c000
PARAMS=0x5c100
GRIP=0x5c200
SPEED=0x5c210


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
        g.put(PARAMS+0x68,'fff',d['rimpull'],self.power,d['top_speed'])
        g.put(PARAMS+0x88,'ff',d['turn_speed'],d['pivot_speed'])
        self.belts=(0,0)
        self.load=0

    def scalar(self,index,value):
        self.g.cpu.reg_write(arm.UC_ARM64_REG_S0+index,int.from_bytes(pack('<f',value),'little'))

    def step(self,dt,share,request,normal,mu,velocity,matrix,brake=0,measured=None):
        # Use the previous solve's feedback. x3 is the measured carrier
        # speed at each track. No accessory power draw or engine derate.
        g=self.g
        measured=velocity if measured is None else measured
        g.put(SPEED,'ff',*measured)
        for i,v in enumerate((*request,brake,1,0,share,1)):
            self.scalar(i,v)
        g.call(0x243fe0,BELTS,GRIP,PARAMS,SPEED,0)
        self.load,=unpack('<f',pack('<I',g.cpu.reg_read(arm.UC_ARM64_REG_W0)))
        compliance,delta,lower,upper=[],[],[],[]
        self.lateral=[]
        for row,n,grip,v in zip(self.rows,normal,mu,velocity):
            cap,side=g.contact_limits(n,grip,0,row)
            self.lateral.append(side)
            target,pull,limit,stiffness=g.read(row+0x44,'4f')
            assert stiffness>0 and 0<=limit<=pull and cap>=0
            compliance.append(0 if g.read(row+0x41,'B')[0] else 1/(dt*stiffness))
            delta.append(target-v)
            lower.append(-dt*min(cap,limit if target<0 else pull))
            upper.append(dt*min(cap,limit if target>0 else pull))
        # Effective inverse mass (including rotation), hydrostat softness,
        # velocity residual and impulse bounds at the two-track branch.
        g.put(STACK+0x40,'12f',*matrix,*compliance,*delta,*lower,*upper)
        g.run(0x29ed1c,0x29ef8c)
        impulses=g.read(STACK+0x88,'ff')
        for row,j,v,n,lo,hi in zip(self.rows,impulses,measured,normal,lower,upper):
            assert lo-.01<=j<=hi+.01
            g.put(row+0x5c,'fff',j,v*n,n)
        g.cpu.reg_write(arm.UC_ARM64_REG_X20,MACHINE)
        self.scalar(9,dt)
        g.run(0x2a3844,0x2a3a28)
        self.belts=tuple(g.read(row+0x24,'f')[0] for row in self.rows)
        assert 0<=self.load<=1 and all(map(isfinite,self.belts))
        return tuple(j/dt for j in impulses)


def track_tests(g,item):
    g.seat(item)
    count=0
    for hz in (30,60,120):
        for share in g.ranges:
            def trial(travel,turn,grip=(.8,.8),v=0,brake=0):
                tracks=Tracks(g,item)
                _,_,l,r=g.drive(share,dict(travel=travel,steering=turn,brake=brake))
                mass=sum(b['mass'] for b in item['body'])
                normal=(mass*9.81/2,)*2
                matrix=(2/mass,0,0,2/mass)
                forces=tracks.step(1/hz,share,(l,r),normal,grip,(v,v),matrix,brake)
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
