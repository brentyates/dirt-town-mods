"""One discrete Jolt body in the D2C66119 guest. No broad phase or job system."""
from math import isfinite, sin, cos
from struct import pack
from mac_controls import arm, STACK

SYSTEM, STEP, JOB = 0x5d000, 0x5d500, 0x5d600
IDS, TABLE, BODY, MOTION = 0x5ec00, 0x5ec10, 0x5ed00, 0x5ee00


class RigidBody:
    def __init__(self,g,mass,inertia,dt,gravity=(0,-9.81,0),limits=(100,50),damping=(0,0)):
        self.g=g
        self.dt=dt
        g.put(SYSTEM+0x20,'Q',TABLE)
        g.put(SYSTEM+0xe0,'Q',IDS)
        g.put(SYSTEM+0x4b0,'4f',*gravity,0)
        g.put(STEP+0x20,'f',dt)
        g.put(JOB+0x30,'I',1)
        g.put(IDS,'I',0)
        g.put(TABLE,'Q',BODY)
        g.put(BODY+0x58,'Q',MOTION)
        g.put(BODY+0x88,'BB',2,0)
        g.put(MOTION+0x20,'4f',*(1/i for i in inertia),0)
        g.put(MOTION+0x30,'4f',0,0,0,1)
        g.put(MOTION+0x58,'6f',1/mass,*damping,*limits,1)
        g.put(MOTION+0x78,'BBB',0,0,63)

    def forces(self,rotation,speed,spin,force,torque):
        g=self.g
        g.put(BODY+0x20,'4f',*rotation)
        g.put(MOTION,'8f',*speed,0,*spin,0)
        g.put(MOTION+0x40,'6f',*force,*torque)
        g.put(JOB+0x134,'I',0)
        g.call(0xf75540,SYSTEM,STEP,JOB)
        v=g.read(MOTION,'3f')
        w=g.read(MOTION+16,'3f')
        assert all(map(isfinite,(*v,*w)))
        return v,w

    def impulse(self,pos,point,direction,magnitude):
        # The same retail point-impulse path used by loaded track rows.
        # No change to station lists or the track speed histories.
        g=self.g
        scratch=0x77000
        g.put(BODY,'4d',*pos,0)
        g.put(scratch,'4d4f',*point,0,*direction,0)
        g.put(scratch+0x70,'f',magnitude)
        g.cpu.reg_write(arm.UC_ARM64_REG_X21,BODY)
        g.cpu.reg_write(arm.UC_ARM64_REG_X23,scratch)
        g.run(0x29f208,0x29f44c)
        return g.read(MOTION,'3f'),g.read(MOTION+16,'3f')

    def integrate(self,pos):
        # Supply a single job slice after the dispatcher. Stop before
        # shape bounds, notifications and continuous collision scheduling.
        g=self.g
        g.put(BODY,'4d',*pos,0)
        g.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        for i,x in [(0,SYSTEM),(2,JOB),(8,0),(10,1),(23,IDS)]:
            g.cpu.reg_write(arm.UC_ARM64_REG_X0+i,x)
        g.cpu.reg_write(arm.UC_ARM64_REG_Q16,int.from_bytes(pack('<f',self.dt),'little'))
        g.run(0xf76d58,0xf7718c)
        p=g.read(BODY,'3d')
        q=g.read(BODY+0x20,'4f')
        assert all(map(isfinite,p)) and abs(sum(x*x for x in q)-1)<.00001
        return p,q


def check_dynamics(g):
    zero=(0,0,0)
    identity=(0,0,0,1)
    def close(a,b,tol=2e-5):
        assert len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<tol,(a,b)
    body=RigidBody(g,10,(2,3,4),.1)
    for q,expected in [(identity,(1,1,1)),((0,0,2**-.5,2**-.5),(2/3,1.5,1))]:
        v,w=body.forces(q,(0,1,0),zero,(100,0,-50),(20,30,40))
        close(v,(1,.019,-.5))
        close(w,expected)
        p,turn=body.integrate((4,10,2))
        close(p,(4.1,10.0019,1.95))
        assert turn!=q
    body=RigidBody(g,10,(2,3,4),.1,gravity=zero,limits=(3,2))
    v,w=body.forces(identity,(6,8,0),(0,0,-8),zero,zero)
    close(v,(1.8,2.4,0))
    close(w,(0,0,-2))
    for hz in (30,60,120):
        body=RigidBody(g,10,(2,3,4),1/hz)
        p=v=zero
        q=identity
        w=(0,0,1)
        for _ in range(hz):
            v,w=body.forces(q,v,w,zero,zero)
            p,q=body.integrate(p)
        close(v,(0,-9.81,0))
        close(p,(0,-9.81*(hz+1)/(2*hz),0))
        close(q,(0,0,sin(.5),cos(.5)),.0001)
    print('D9 retail body gravity, inertia, speed limits and rotation passed at 30/60/120 Hz')
