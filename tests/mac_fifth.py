"""Exercise retail Jolt PointConstraint and its manager on two isolated bodies."""
import math
from pathlib import Path
import struct
import sys
from unicorn import UC_HOOK_CODE
from mac_controls import Retail, BASE, RETURN, arm

SET, JOINT, MANAGER, ROW, SLOT = 0x70000,0x70100,0x70300,0x70400,0x70500
A,B = 0x71000,0x72000

class Fifth(Retail):
    allocator,vtable=0x137bb08,0x1320878
    mutex=(0x111b36c,0x111b378)
    create,add,remove=0xf5d494,0xf36c58,0xf36f88
    setup,velocity,position=0xf5dbb4,0xf5de34,0xf5dfd0
    extra_ranges=Retail.extra_ranges+(
        (0xf5d494,0xf5d77c),(0xf5dbb4,0xf5e170),(0xf34c74,0xf3522c),
        (0xf35e00,0xf362d0),(0xf36c58,0xf37094),
        (0x11cb000,0x11cd000),(0x11cf000,0x11d0000),
        (0x137bb08,0x137bb10),(0x1320878,0x1320918))
    def __init__(self,path):
        super().__init__(path)
        self.freed=0
        # Only the host allocator, destructor and mutex are stubbed.
        for off in (*self.mutex,RETURN+16,RETURN+20):
            self.cpu.hook_add(UC_HOOK_CODE,self.stub,begin=BASE+off,end=BASE+off)
        self.put(BASE+self.allocator,'Q',BASE+RETURN+16)
        self.put(BASE+self.vtable+8,'Q',BASE+RETURN+20)
        self.put(MANAGER,'3Q',1,4,ROW)
        self.put(ROW,'Q',123456)
        self.put(SLOT,'Q',JOINT)
    def stub(self,cpu,pc,size,data):
        if pc==BASE+RETURN+16:
            assert cpu.reg_read(arm.UC_ARM64_REG_X0)==320
            cpu.reg_write(arm.UC_ARM64_REG_X0,JOINT)
        elif pc==BASE+RETURN+20:
            assert cpu.reg_read(arm.UC_ARM64_REG_X0)==JOINT
            self.freed+=1
        cpu.reg_write(arm.UC_ARM64_REG_PC,cpu.reg_read(arm.UC_ARM64_REG_LR))
    def body(self,b,p,q,mass,inertia,velocity):
        self.put(b,'4d4f',*p,0,*q)
        self.put(b+0x58,'Q',b+256)
        self.put(b+0x88,'B',2)
        self.put(b+256,'8f',*velocity,0,0,0,0,0)
        self.put(b+288,'8f',*(1/i for i in inertia),0,0,0,0,1)
        self.put(b+256+0x58,'f',1/mass)
        self.put(b+256+0x7a,'B',63)
    def anchor(self,b,r):
        x,y,z,w=self.read(b+32,'4f')
        u,v,t=r
        a,b1,c=2*(y*t-z*v),2*(z*u-x*t),2*(x*v-y*u)
        p,q,s=self.read(b,'3d')
        return p+u+w*a+y*c-z*b1,q+v+w*b1+z*a-x*c,s+t+w*c+x*b1-y*a
    def trial(self,angle,depth,pitch=0,mass=3620):
        ra,rb=(0,-.04,0),(0,.25,5.58)
        yaw=math.radians(angle)
        self.body(A,(0,.04,0),(0,0,0,1),660,(76,138,113),(2,-1,5))
        # Yaw about the world vertical, pitch about the trailer axle.
        h,k=math.radians(pitch)/2,yaw/2
        c,s=math.cos(h),math.sin(h)
        u,v=math.cos(k),math.sin(k)
        self.body(B,(0,0,0),(s*u,c*v,-s*v,c*u),mass,
                  tuple(j*mass/3620 for j in (24376,25607,2188)),(0,0,0))
        x,y,z=self.anchor(B,rb)
        self.put(B,'3d',-x,.25-depth-y,-z)
        self.put(SET+12,'4I',1,0,48,10)
        self.put(SET+64,'8d',*ra,0,*rb,0)
        self.call(self.create,SET,A,B)
        assert self.read(JOINT,'Q')[0]==BASE+self.vtable
        assert self.read(JOINT+20,'3B')==(48,10,1)
        assert self.read(JOINT+32,'QQ')==(A,B)
        self.call(self.add,MANAGER,SLOT,1)
        assert self.read(JOINT+8,'2I')==(1,1)
        assert self.read(ROW,'2Q')==(123456,JOINT)
        self.call(self.setup,JOINT)
        self.call(self.velocity,JOINT)
        va,vb=(self.read(b+256,'3f') for b in (A,B))
        assert math.dist(vb,(0,0,0))>.01
        for u,v,initial in zip(va,vb,(2,-1,5)):
            assert abs(u*660+v*mass-initial*660)<.01
        for _ in range(10):
            self.cpu.reg_write(arm.UC_ARM64_REG_S1,int.from_bytes(struct.pack('<f',.2),'little'))
            self.call(self.position,JOINT)
        error=math.dist(self.anchor(A,ra),self.anchor(B,rb))
        assert error<.035,(angle,depth,error)
        freed=self.freed
        self.call(self.remove,MANAGER,SLOT,1)
        assert self.freed==freed+1 and self.read(MANAGER,'Q')==(1,)
        assert self.read(ROW,'Q')==(123456,)
        return error

def check(game):
    errors=[game.trial(a,d,p,m) for a in (0,28.2,34.8,47.1,67.6,53.8,-70)
            for d in (.25,.205,.094,.038,-.022,-.033) for p in (-7,0,7) for m in (3620,24000)]
    print(f'Retail point joint passed {len(errors)} cases, largest residual {max(errors)*1000:.1f} mm')

if __name__=='__main__':
    check(Fifth(Path(sys.argv[1])))
