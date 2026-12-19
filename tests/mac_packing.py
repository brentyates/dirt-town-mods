"""Pressure, packing state and layer shrink for a dry, single-layer guest cell."""
from struct import pack
from mac_game import SITE, STACK, BASE
from mac_controls import arm

MATERIAL=0x5f000


class Packing:
    def __init__(self,g,pressure=200000,shrink=.15,depth=.20,cap=.85,rate=.15):
        self.g=g
        # Scalar fixture inputs. No level, material archive or player state.
        g.put(SITE+0x72c,'f',0)
        g.put(SITE+0x78c,'2f',1,1)
        g.put(SITE+0x2fdc,'3f',1,.5,rate)
        g.put(MATERIAL+0x30,'B',0)
        g.put(MATERIAL+0x38,'B',0)
        g.put(MATERIAL+0xe4,'B',0)
        g.put(MATERIAL+0xf0,'f',shrink)
        g.put(MATERIAL+0x110,'4f',depth,pressure,cap,cap)

    def exposure(self,old,new,forward,length):
        # Project distance travelled along the contact axis. The fixture
        # supplies the contact positions and the effective patch length.
        assert length>0
        g=self.g
        g.put(STACK+0x1c0,'8d',old[2],0,*old[:2],new[2],0,*new[:2])
        g.put(STACK+0x150,'4f',*forward,0)
        g.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        g.cpu.reg_write(arm.UC_ARM64_REG_S15,int.from_bytes(pack('<f',length),'little'))
        g.run(0xb2d498,0xb2d4d0)
        return g.number(arm.UC_ARM64_REG_S2)

    def step(self,state,pressure,thickness,depth,exposure=0):
        # Start after the layer picker. Stop before aggregate site counters
        # or the tile write. The capped and unloaded paths skip the store.
        g=self.g
        assert 0<=state<=65535 and min(pressure,thickness,depth,exposure)>=0
        g.put(STACK+0x10,'f',depth)
        g.put(STACK+0x38,'II4f',state,0,thickness,0,0,0)
        cpu=g.cpu
        cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        for i,x in [(0,0),(8,SITE),(21,MATERIAL),(24,SITE)]:
            cpu.reg_write(arm.UC_ARM64_REG_X0+i,x)
        for i,x in [(0,pressure),(1,exposure),(2,0),(13,0)]:
            cpu.reg_write(arm.UC_ARM64_REG_S0+i,int.from_bytes(pack('<f',x),'little'))
        before,=g.read(STACK+0x40,'f')
        cpu.ctl_exits_enabled(True)
        try:
            cpu.ctl_set_exits([BASE+0xb11570,BASE+0xb115a4])
            cpu.emu_start(BASE+0xb11040,0,timeout=100000,count=500)
        finally:
            cpu.ctl_exits_enabled(False)
        pc=cpu.reg_read(arm.UC_ARM64_REG_PC)
        if pc==BASE+0xb115a4:
            return state,0.
        assert pc==BASE+0xb11570,hex(pc)
        new,=g.read(STACK+0x38,'H')
        height,=g.read(STACK+0x40,'f')
        assert state<=new<=65535 and 0<=height<=before
        return new,before-height


def check_packing(g):
    soil=Packing(g)
    for travel in (-.01,0,.01):
        ratio=soil.exposure((1,0,0),(2,0,travel),(0,0,1),.5)
        assert abs(ratio-abs(travel)/.5)<1e-6
    for state in (0,12000,60000):
        assert soil.step(state,0,.5,.18,1)==(state,0)
    assert soil.step(60000,300000,.5,.18,1)==(60000,0)
    low=soil.step(0,50000,.5,.18,1)
    high=soil.step(0,200000,.5,.18,1)
    assert low[0]==round(65535*.25*.15) and high[0]==round(65535*.85*.15)
    assert high==soil.step(0,300000,.5,.18,1)
    for state,loss in (low,high):
        assert abs(loss-.20*.15*state/65535)<1e-7
    assert soil.step(0,200000,.5,.09,1)==high
    assert abs(soil.step(0,200000,.5,.36,1)[1]/high[1]-1.8)<.0001
    assert soil.step(0,200000,.01,.18,1)[1]<high[1]
    state=0
    for _ in range(80):
        state,loss=soil.step(state,50000,.5,.18,1)
    assert abs(state/65535-.25)<.0001 and loss==0
    print('D9 dry packing pressure, cap, depth and repeated contact passed')


# The 32x32 working area follows 16 rows of level approach in road().
# Height queries use the compact float grid, resistance reads full columns.
COLUMNS=0x38000
OFFSET=512


class Material(Packing):
    def __init__(self,g,strength,bearing):
        super().__init__(g)
        g.put(SITE+0x2f78,'QQ',MATERIAL,MATERIAL+0x160)
        g.put(SITE+0x2b48,'f',.15)
        # Synthetic dry material. Preserve the earlier loose pressure on a
        # flat bed. Fully packed cut pressure is twice the loose pressure.
        g.put(MATERIAL+0x40,'f',0)
        g.put(MATERIAL+0xb8,'11f',bearing,.5,.9,.2,250000,2*strength,.4,1.2,.5,2,.7)
        g.put(MATERIAL+0xec,'f',0)
        g.put(SITE+0x37f0,'Q',COLUMNS-32*OFFSET)
        g.put(SITE+0x3e18,'Q',0x5f600)
        g.put(SITE+0x24588,'Q',0x48000)
        g.put(0x48000,'4096f',*([-1.]*4096))
        g.put(COLUMNS-64*32,'512I',*([0]*512))
        g.put(COLUMNS+1024*32,'512I',*([0]*512))

    def column(self,k,height,state):
        assert 0<=k<1024 and height>=-.5
        self.g.put(COLUMNS+32*k,'ffII4f',-.5,0,state,0,.5+height,0,0,0)

    def resistance(self,k,y,cut=True,depth=0,neighbours=True):
        g=self.g
        assert 0<=k<1024
        for i,x in enumerate((y,0,depth)):
            g.cpu.reg_write(arm.UC_ARM64_REG_S0+i,int.from_bytes(pack('<f',x),'little'))
        g.call(0xb1afdc,SITE,COLUMNS+32*k,OFFSET+k,0,int(cut),int(not neighbours))
        pressure=g.number(arm.UC_ARM64_REG_S0)
        assert 0<=pressure<1e8
        return pressure


def check_material(g):
    from mac_fleet import road
    road(g,0,0)
    m=Material(g,370000,380000)
    for k in range(1024):
        m.column(k,0,0)
    for state in (0,32768,65535):
        m.column(100,0,state)
        pressure=370000*(1+(state/65535)**2)
        assert abs(m.resistance(100,-.1)-pressure)<.1
        bearing=m.resistance(100,-.1,False,.1)
        assert abs(bearing-380000*(.75+.2*max(0,state/65535-.5)*2)*(.4+.6*(state/65535)**1.2))<.1
        m.column(100,.1,state)
        assert abs(m.resistance(100,-.1)-pressure*.6)<.1
        assert abs(m.resistance(100,-.1,False,.1)-bearing*.6)<.1
        assert abs(m.resistance(100,-.1,neighbours=False)-pressure)<.1
    print('D9 guest cut, bearing, packing and exposed ridge response passed')
