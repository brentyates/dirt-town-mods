"""D2C66119 track spring coefficients and capped normal force."""
from math import isclose, pi
from struct import pack

from mac_controls import arm, BASE, MACHINE

# Private scratch separate from the track contact and Jolt objects.
CARRIER, SP, CONFIG, PATCH = 0x66800,0x67000,0x68000,0x68400


class Suspension:
    def __init__(self,g,mass,count,dt):
        self.g=g
        self.dt=dt
        self.count=count
        assert 0<count<=32 and mass>0 and dt>0
        # Track pair defaults in the retail mod parser at 0x177fe8.
        self.minimum,self.maximum,freq,damping=g.read(BASE+0x11cc9a0,'4f')
        assert self.minimum==self.maximum==0 and freq>0 and damping>0
        g.put(CONFIG+0x14,'4f',self.minimum,self.maximum,freq,damping)
        g.put(CONFIG+0x180,'2f',0,0)
        g.put(PATCH+0x30,'2B',0,0)
        g.put(PATCH+0x80,'2f',self.minimum,self.maximum)
        g.put(MACHINE+0xf18,'Q',PATCH)
        g.put(MACHINE+0x278,'Q',CONFIG+0x200)
        g.put(MACHINE+0x290,'Q',CONFIG+0x204)
        g.cpu.reg_write(arm.UC_ARM64_REG_SP,SP)
        self.regs({9:16*count,27:count,28:MACHINE})
        self.scalar(0,mass)
        g.run(0x28e544,0x28e5d8)
        self.regs({0:CONFIG,20:0})
        g.run(0x28e8f8,0x28e950)
        self.regs({19:MACHINE,21:PATCH,24:CONFIG,25:0,26:SP+0x370,28:SP+0x26c})
        g.put(SP+0x408,'I',0)
        g.run(0x29358c,0x29364c)
        dc,dk,c,k=g.read(SP+0x388,'4f')
        self.k,self.c=k+dk,c+dc
        assert min(k,c,dk,dc)>0
        g.put(SP+0x39c,'2f',0,0)
        g.put(SP+0x3dc,'f',dt)
        g.put(SP+0x240,'Q',SP+0x268)
        g.put(SP+0x268,'f',0)
        g.put(SP+0x190,'f',1)

    def geometry(self,shoe):
        g=self.g
        count=shoe['stations']
        assert 0<count<=16 and 2*count==self.count
        g.cpu.reg_write(arm.UC_ARM64_REG_SP,SP)
        # Preallocate both vectors. Skip the allocation and growth paths.
        left,right=0x66000,0x66100
        g.put(SP+0x140,'Q',CARRIER)
        g.put(CARRIER+0x12e8,'Q',CONFIG)
        g.put(CONFIG+0x7f0,'ffI',shoe['x'],shoe['spacing'],count)
        g.put(CONFIG+0x8c,'f',shoe['axle_y'])
        g.put(SP+0x1d0,'3Q',left,left,left+16*count)
        g.put(SP+0x180,'3Q',right,right,right+16*count)
        self.regs({8:count,19:CONFIG})
        self.scalar(11,-.5)
        g.run(0x141820,0x1419e4)
        for base,vec in [(left,SP+0x1d0),(right,SP+0x180)]:
            assert g.read(vec,'3Q')==(base,base+16*count,base+16*count)
        # The parser passes station spacing as the flat_length default.
        g.put(CONFIG+0x164,'f',shoe.get('flat_length',shoe['spacing']))
        self.regs({23:SP+0x1d0,25:CONFIG})
        self.scalar(0,shoe['radius'])
        g.run(0x28e344,0x28e404)
        length,=g.read(SP+0x170,'f')
        stations=[]
        for base in (left,right):
            for i in range(count):
                x,y,z=g.read(base+16*i,'3f')
                stations.append((x,y-shoe['radius'],z))
        assert length>0
        return stations,length

    def scalar(self,i,v):
        self.g.cpu.reg_write(arm.UC_ARM64_REG_S0+i,int.from_bytes(pack('<f',v),'little'))

    def regs(self,regs):
        for i,v in regs.items():
            self.g.cpu.reg_write(arm.UC_ARM64_REG_X0+i,v)

    def force(self,old,new,limit):
        # No unsprung mass, auxiliary ground motion or second dynamic body.
        g=self.g
        g.cpu.reg_write(arm.UC_ARM64_REG_SP,SP)
        self.regs({22:0,26:SP+0x370,28:SP+0x26c})
        g.put(SP+0x3a8,'f',old)
        self.scalar(20,new)
        self.scalar(16,(new-old)/self.dt)
        g.run(0x294094,0x294120)
        self.scalar(0,limit)
        g.run(0x294258,0x2942c4)
        return g.number(arm.UC_ARM64_REG_S9)


def check_support(g,item,hz):
    shoe,=item['track_pair']
    n=shoe['stations']
    mass=item['body'][0]['mass']
    spring=Suspension(g,mass,2*n,1/hz)
    points,length=spring.geometry(shoe)
    assert isclose(length,(n-1)*shoe['spacing']+shoe.get('flat_length',shoe['spacing']),abs_tol=1e-6)
    for i,point in enumerate(points):
        expected=(shoe['x'] if i<n else -shoe['x'],shoe['axle_y']-shoe['radius'],
                  (i%n-(n-1)/2)*shoe['spacing'])
        assert max(abs(a-b) for a,b in zip(point,expected))<1e-6
    # Independent static, compressing, unloading and bearing-limited cases.
    m=mass/(2*n)
    omega=2*pi*3
    steady=.001*21*m*omega**2
    dynamic=steady+.001*hz*6*2*.8*m*omega
    assert isclose(spring.force(-.001,-.001,1e8),steady,rel_tol=1e-5)
    assert isclose(spring.force(0,-.001,1e8),dynamic,rel_tol=1e-5)
    assert spring.force(-.004,-.001,1e8)==0
    assert spring.force(0,-.001,1000)==1000
