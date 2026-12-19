"""Build-specific retail seat, lever and grade fixtures. All pointers are guest offsets."""
from math import pow, asin, atan2, cos, hypot, radians, sin
from struct import calcsize, pack, unpack

from unicorn import UC_HOOK_CODE, UC_PROT_READ, UC_PROT_WRITE, UC_PROT_EXEC
from unicorn import arm64_const as arm
from mac_game import GameMath, BASE, MACHINE, CONFIG, STACK

CONTEXT, RESULT, NAME = 0x55000, 0x55100, 0x55200
CONTROLS, INPUT, CHANNELS, SELECT, FILTER = 0x56000, 0x57500, 0x57600, 0x57700, 0x57800
POSE, BODY, FACE, BOXES = 0x58000, 0x58200, 0x58400, 0x58600
JOINT, PIN, PARENT, CHILD = 0x59000, 0x59100, 0x59300, 0x59400
GIMBAL, GROUP = 0x59600, 0x59800
WORLD, PHYSICS, SYSTEM = 0x5a000, 0x5a100, 0x5a200
ACCESS, TABLE, BODIES, CHASSIS, MOTION = 0x5a400, 0x5a500, 0x5a600, 0x5a700, 0x5a800
RETURN=0x2000000


class Retail(GameMath):
    extra_ranges=(
        (0x14bac8,0x14be50),  # seat, range selector and tracks
        (0x14cd60,0x14d1d8),  # stroke histories, brake rise and transmission call
        (0x2447c4,0x244800), (0x244810,0x2449d8),  # range history except config lookup
        (0x162f70,0x1630dc),  # named lever
        (0x16322c,0x163484),  # mod grade state and errors
        (0x149b80,0x149f50),  # mod lower edge
        (0x162374,0x162454), (0x163484,0x163550),  # input value and toggle id
        (0x14ec44,0x14edfc),  # pump and combined load
        (0x1624a8,0x1625ec),  # engine, brake and speed
        (0x320220,0x320250), (0xecc018,0xecc0e8),  # physics body velocity
        (0x29add4,0x29aea8), (0x29b14c,0x29b3b4), (0x29b5b0,0x29b5bc),  # wheel limits, velocity and inverse mass
        (0x243fe0,0x24433c),  # hydrostatic drive request and power sharing
        (0x141820,0x14188c), (0x141918,0x141948),  # track pair station placement
        (0x28e344,0x28e404),  # effective ground length of one belt
        (0x11cc9a0,0x11cc9b0), (0x11cbe80,0x11cbe90), (0x11ccca0,0x11cccb0),
        (0x28e544,0x28e5d8), (0x28e8f8,0x28e950),  # track spring and damper setup
        (0x29358c,0x29364c), (0x294094,0x294120), (0x294258,0x2942c4),  # loaded stop
        (0x29e3e4,0x29e5bc),  # collect active station contacts by track
        (0x29e794,0x29eba4), (0x11cbad0,0x11cbae0),  # inverse inertia and track Jacobians
        (0x29ebc4,0x29ec0c), (0x29ed1c,0x29ed60),  # one or two bounded impulses
        (0x29ef04,0x29f098),  # scatter impulse back to each active station
        (0x2a3844,0x2a3a28),  # belt speed and load feedback
        (0x29f208,0x29f44c),  # apply longitudinal impulse to Jolt body
        (0x29fa64,0x29fe00), (0x29fffc,0x2a026c),  # lateral slip on static ground
        (0x5fe504,0x5fe63c), (0x5f1a14,0x5f1b58),  # layer and column queries
        (0xb1c460,0xb1ca58), (0x11e14a0,0x11e14c0), (0x11d6520,0x11d6528),  # exposed ground
        (0xb1afdc,0xb1b5f8),  # cell cut and bearing resistance
        (0xb2d498,0xb2d4d0),  # longitudinal footprint travel for compaction
        (0xb11040,0xb1118c), (0xb112d0,0xb11310),  # dry, non-vibratory packing
        (0xb114ac,0xb11570), (0xb11734,0xb11898),  # quantization and layer shrink
        (0x1332470,0x1332474),  # simulation timestep
        (0xf75540,0xf75968),  # Jolt ApplyGravity, one dynamic body
        (0xf76d58,0xf770a0), (0xf7715c,0xf7718c),  # IntegrateVelocity, discrete motion
        (0x11cf0b0,0x11cf0c0), (0x11cc730,0x11cc740),  # DOF masks
        (0x29b5bc,0x29b650), (0x29cc68,0x29d138),  # wheel solve and brake branches
        (0x28310c,0x283128), (0x28334c,0x2833f8),  # road drive wheel inertia
        (0x162be0,0x162d20), (0x149600,0x1498a8),  # ram command, rate and limiter
        (0x1487c4,0x148bd8),  # physical position reader
        (0xf5532c,0xf55548), (0xf68674,0xf687a8),  # hinge and slider
        (0x22f37c,0x22f6e0), (0x28b8bc,0x28b948), (0xf6274c,0xf62860),  # gimbal
        (0x11cbcd0,0x11cbce0), (0x11cbe90,0x11cbea0),  # quaternion sign masks
    )

    def __init__(self,path):
        super().__init__(path)
        # Model selected imported library functions in the guest. Do not
        # resolve arbitrary host symbols or call through guest pointers.
        cpu=self.cpu
        cpu.mem_map(0x60000,0xd000,UC_PROT_READ|UC_PROT_WRITE)  # stations, contacts and drive histories
        cpu.mem_map(0x70000,0x8000,UC_PROT_READ|UC_PROT_WRITE)  # private hydraulic test rows
        cpu.mem_map(BASE+RETURN,4096,UC_PROT_READ|UC_PROT_EXEC)
        cpu.mem_map(BASE+0x111b000,4096,UC_PROT_READ|UC_PROT_EXEC)
        for offset in (0x111bbac,0x111b7b0,0x111bcc0,0x111b78c,0x111bf78):
            cpu.hook_add(UC_HOOK_CODE,self.library,begin=BASE+offset,end=BASE+offset)
        cpu.mem_map(BASE+0x1329000,4096,UC_PROT_READ)
        self.put(BASE+0x1329dc8,'Q',CONTEXT+32)
        self.put(CONTEXT+32,'Q',0x58aa129432)
        self.put(CONTEXT+8,'Q',MACHINE)
        self.put(CONTEXT+0x18,'Q',INPUT)
        self.put(MACHINE+0x12e8,'Q',CONFIG)
        self.put(MACHINE+0x13a8,'Q',CHANNELS)
        self.put(MACHINE+0x12f8,'Q',POSE)
        self.put(CONFIG+0x18,'Q',BODY)
        self.put(CONFIG+0x4b0,'B',1)
        self.put(CONFIG+0x3f0,'i',-1)
        self.put(MACHINE+0x1310,'Q',JOINT)
        self.put(JOINT+0x28,'i',-1)
        self.put(PIN+0x20,'QQ',PARENT,CHILD)
        self.put(PIN+0x90,'4f',0,0,0,1)
        self.put(PARENT+0x20,'4f',0,0,0,1)
        self.put(CONFIG+0x48,'Q',GROUP)
        self.put(MACHINE+0x1328,'Q',GIMBAL)
        self.put(GIMBAL+0x90,'Q',PIN)
        self.put(PIN+0x60,'4f',0,0,0,1)
        # One moving physics body in a single-threaded test world.
        # The shared lock callback returns a null token (no unlock needed).
        cpu.hook_add(UC_HOOK_CODE,self.library,begin=BASE+RETURN+4,end=BASE+RETURN+4)
        # One guest thread with the neighbourhood cache disabled.
        cpu.mem_map(BASE+0x133d000,4096,UC_PROT_READ)
        self.put(BASE+0x133d808,'Q',BASE+RETURN+8)
        cpu.hook_add(UC_HOOK_CODE,self.library,begin=BASE+RETURN+8,end=BASE+RETURN+8)
        self.put(CONTEXT+0x10,'Q',WORLD)
        self.put(WORLD+0x28,'Q',PHYSICS)
        self.put(PHYSICS+0x38,'Q',SYSTEM)
        self.put(SYSTEM+0x1a0,'Q',ACCESS)
        self.put(ACCESS,'QQ',TABLE,BODIES)
        self.put(TABLE+0x10,'Q',BASE+RETURN+4)
        self.put(BODIES,'QQQQ',1,0,BODIES+24,CHASSIS)
        self.put(CHASSIS+0x58,'Q',MOTION)

    def library(self,cpu,pc,size,data):
        if pc==BASE+RETURN+4:
            cpu.reg_write(arm.UC_ARM64_REG_X0,0)
        elif pc==BASE+RETURN+8:
            cpu.reg_write(arm.UC_ARM64_REG_X0,0x5f800)
        elif pc==BASE+0x111bcc0:
            n=cpu.reg_read(arm.UC_ARM64_REG_X2)
            assert 0<n<=22
            a,b=(cpu.mem_read(cpu.reg_read(r),n) for r in (arm.UC_ARM64_REG_X0,arm.UC_ARM64_REG_X1))
            cpu.reg_write(arm.UC_ARM64_REG_X0,int(a!=b))
        else:
            x=self.number(arm.UC_ARM64_REG_S0)
            if pc==BASE+0x111b78c:
                value=asin(x)
            else:
                fn={BASE+0x111bbac:hypot,BASE+0x111b7b0:atan2,BASE+0x111bf78:pow}[pc]
                value=fn(x,self.number(arm.UC_ARM64_REG_S1))
            cpu.reg_write(arm.UC_ARM64_REG_S0,int.from_bytes(pack('<f',value),'little'))
        cpu.reg_write(arm.UC_ARM64_REG_PC,cpu.reg_read(arm.UC_ARM64_REG_LR))

    def call(self,start,*args):
        for i,value in enumerate(args):
            self.cpu.reg_write(arm.UC_ARM64_REG_X0+i,value)
        self.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        self.cpu.reg_write(arm.UC_ARM64_REG_LR,BASE+RETURN)
        self.run(start,RETURN,6000)
        assert self.cpu.reg_read(arm.UC_ARM64_REG_SP)==STACK

    def read(self,addr,fmt):
        return unpack('<'+fmt,self.cpu.mem_read(addr,calcsize('<'+fmt)))

    def name(self,addr,key):
        raw=key.encode()
        assert 0<len(raw)<=22
        self.put(addr,'23sB',raw,len(raw))

    def seat(self,item):
        # Synthetic compact non-selector rows in manifest order. Range
        # selectors have their own two channels (value and nearest index).
        axes=[c for c in item['control'] if c['kind']!='select']
        self.keys=[c['name'] for c in axes]
        n=len(axes)
        assert n<=32 and self.keys[:2]==['travel','steering']
        self.put(CONFIG+0x7c0,'QQ',CONTROLS,CONTROLS+n*0xa0)
        for i,c in enumerate(axes):
            ptr=CONTROLS+i*0xa0
            self.name(ptr,c['name'])
            self.put(ptr+0x30,'BB',c['kind']=='hold',c['kind']=='press')
            self.put(ptr+0x98,'iB',i,c['kind']=='toggle')
        speed,=[c for c in item['control'] if c['kind']=='select']
        self.ranges=speed['positions']
        self.put(SELECT,'3f',*self.ranges)
        self.put(CONFIG+0x110,'QQ',SELECT,SELECT+12)
        self.name(CONFIG+0x888,speed['name'])
        self.put(CONFIG+0x8a0,'i',n)
        self.put(CONFIG+0x8a8,'B',1)
        self.tracked='track_pair' in item
        self.put(CONFIG+0x8b0,'QQ',FILTER,FILTER+(48 if self.tracked else 0))
        if self.tracked:
            f,=item['filter']
            assert (f['throttle'],f['steer'])==('travel.value','steering.value')
            self.put(FILTER+0x18,'i',0)
            self.put(FILTER+0x20,'i',1)
            self.put(FILTER+0x28,'i',n+2)

    def drive(self,speed,inputs,lock=.1,dead=.08,powered=True):
        self.put(MACHINE+0xca4,'B',2 if powered else 0)
        self.put(MACHINE+0xab4,'f',speed)
        self.put(MACHINE+0x13c0,'ff',lock,dead)
        self.put(INPUT+0x50,'32f',*([inputs.get(k,0) for k in self.keys]+[0]*(32-len(self.keys))))
        self.put(CHANNELS,'36f',*([float('nan')]*36))
        self.call(0x14bac8,MACHINE,INPUT)
        return self.read(CHANNELS+4*len(self.keys),'ffff' if self.tracked else 'ff')

    def lever(self,key):
        self.name(NAME,key)
        self.call(0x162f70,CONTEXT,NAME,len(key),RESULT,RESULT+8)
        if not self.cpu.reg_read(arm.UC_ARM64_REG_W0):
            return None
        return self.read(RESULT,'dB')

    def toggle_index(self,key):
        self.name(NAME,key)
        self.call(0x163484,CONTEXT,NAME,len(key))
        return unpack('<i',pack('<I',self.cpu.reg_read(arm.UC_ARM64_REG_W0)))[0]

    def input_value(self,index):
        self.call(0x162374,CONTEXT,index)
        return self.number(arm.UC_ARM64_REG_S0)

    def motion(self,forward,velocity,belts,brake=0,moving=True,body_id=0):
        self.put(POSE,'i',body_id)
        self.put(POSE+0x40,'4f',*forward,0)
        self.put(CHASSIS+0x88,'B',moving)
        self.put(MOTION,'4f',*velocity,0)
        self.put(MACHINE+0x143c,'ff',*belts)
        self.put(MACHINE+0xa0,'B',self.tracked)
        self.put(MACHINE+0x6d0,'fB',brake,brake>0)
        self.call(0x162560,CONTEXT)
        speed=unpack('<d',self.cpu.reg_read(arm.UC_ARM64_REG_D0).to_bytes(8,'little'))[0]
        self.call(0x1625cc,CONTEXT,RESULT,RESULT+8)
        self.call(0x162524,CONTEXT)
        braking=self.cpu.reg_read(arm.UC_ARM64_REG_W0)
        self.call(0x1624a8,CONTEXT)
        return speed,*self.read(RESULT,'dd'),braking,self.cpu.reg_read(arm.UC_ARM64_REG_W0)

    def set_axes(self,axes):
        for i,axis in enumerate(axes):
            direction=axis['axis']
            j=next(j for j,d in enumerate(direction) if d)
            self.put(GIMBAL+32*i,'IB3xff',j,direction[j]<0,0 if axis.get('set') else -1,
                     0 if axis.get('set') else 1)
        self.put(GIMBAL+0x80,'i',len(axes))
        self.put(PIN+0x50,'4f',0,0,0,1)

    def gimbal(self,axes,quaternion,level=0):
        self.set_axes(axes)
        self.put(CHILD+0x20,'4f',*quaternion)
        self.put(RESULT,'4f',level,0,0,0)
        self.call(0x22f37c,GIMBAL,RESULT)
        return self.read(RESULT,'f'*len(axes))

    def valve(self,axis,rate,command,measured,ask,dt,scale=1,powered=True,group=None):
        linear='min' in axis
        unit=1 if linear else radians(1)
        suffix='' if linear else '_deg'
        direction=axis['axis']
        self.put(PIN+0x50,'4f',*direction,0)
        if group:
            self.set_axes(group)
            self.put(JOINT+0x28,'ii',0,group.index(axis))
        else:
            self.put(JOINT+0x28,'i',-1)
        self.put(JOINT,'QQ',0 if linear else PIN,PIN if linear else 0)
        angle=0 if linear else measured*unit/2
        self.put(CHILD+0x20,'4f',*(v*sin(angle) for v in direction),cos(angle))
        self.put(CHILD,'3d',*(v*measured if linear else 0 for v in direction))
        self.put(JOINT+0x10,'f',command*unit)
        self.put(CONFIG+0x30,'Q',FACE)
        self.put(FACE+0x18,'B',linear)
        self.put(FACE+0x50,'ff',axis['min'+suffix]*unit,axis['max'+suffix]*unit)
        self.put(FACE+0x60,'f',rate*unit)
        self.put(FACE+0x84,'B',1)
        self.put(MACHINE+0xca4,'B',2 if powered else 0)
        self.put(CONTEXT+0x20,'f',dt)
        for i,v in enumerate((ask,scale)):
            self.cpu.reg_write(arm.UC_ARM64_REG_S0+i,int.from_bytes(pack('<f',v),'little'))
        self.call(0x162c74,CONTEXT,0,1,0,RESULT,RESULT+8)
        return self.read(RESULT,'dd')

    def tool(self,item):
        spec,=item['grade_hold']
        edge=spec['edge']
        part=next(b for b in item['body'] if b['name']==edge['body'])
        self.width=edge['width']
        self.origin=part['origin']
        self.put(CONFIG+0xae0,'B',1)
        self.put(CONFIG+0xab4,'B',spec['tilt_lock'])
        self.put(CONFIG+0xaa0,'4f',*edge['across'],0)
        self.put(CONFIG+0xab0,'f',self.width)
        self.put(CONFIG+0x30,'QQ',FACE,FACE+0xd0)
        self.put(FACE+0x20,'i',0)
        self.put(FACE+0x30,'3f',*part['cut']['face']['at'])
        # Profiles are represented by their declared cutting face. The
        # offline fixture has no native tessellation pass for curved plates.
        self.boxes=[s for s in part['shape'] if 'box' in s and s.get('ground',True)]
        self.put(BODY+0x40,'QQ',BOXES,BOXES+len(self.boxes)*0x50)
        for i,s in enumerate(self.boxes):
            at=BOXES+i*0x50
            self.put(at,'3f',*s['at'])
            self.put(at+0x10,'3f',*s['box'])
            angle,y,z=s.get('rot_deg',[0,0,0])
            assert y==z==0
            self.put(at+0x30,'4f',sin(radians(angle)/2),0,0,cos(radians(angle)/2))

    def grade(self,axes,lip,target,offset,gx,gz,locked=True,held=True,powered=True):
        for i,v in enumerate(axes):
            self.put(POSE+0x20+16*i,'4f',*v,0)
        self.put(POSE+0x60,'4d',*(p-sum(o*v[k] for o,v in zip(self.origin,axes))
                                  for k,p in enumerate(lip)),0)
        self.put(MACHINE+0x5b4,'B',held)
        self.put(MACHINE+0xca4,'B',2 if powered else 0)
        self.put(MACHINE+0x5b8,'f',target)
        self.put(MACHINE+0x5c4,'B',locked)
        self.put(MACHINE+0x5c8,'fff',gx,gz,offset)
        self.cpu.reg_write(arm.UC_ARM64_REG_X8,RESULT)
        self.call(0x16322c,CONTEXT)
        on,bank=self.read(RESULT,'BB')
        return on,bank,*self.read(RESULT+8,'dd')

    def contact_limits(self,normal,mu,friction,track=0):
        # Enter after the material lookup. Nonzero x24 selects the belt.
        row=0x5b000
        def scalar(index,v):
            self.cpu.reg_write(arm.UC_ARM64_REG_S0+index,int.from_bytes(pack('<f',v),'little'))
        self.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        for i,v in [(20,MACHINE),(23,0),(24,track),(25,0)]:
            self.cpu.reg_write(arm.UC_ARM64_REG_X0+i,v)
        self.put(MACHINE+0x438,'Q',row)
        self.put(MACHINE+0x140,'Q',row+4)
        self.put(MACHINE+0x480,'Q',row+8)
        self.put(MACHINE+0x128,'Q',row+12)
        self.put(row,'4f',0,normal,0,0)
        self.put(STACK+0xf0,'Q',row+32)
        self.put(row+32+0x48,'ff',friction,1)
        self.put(STACK+0x90,'4f',0,1,0,0)
        self.cpu.reg_write(arm.UC_ARM64_REG_Q5,0)
        scalar(0,mu)
        self.run(0x29add4,0x29aea8)
        return self.read(row+8,'f')[0],self.number(arm.UC_ARM64_REG_S11)

    def road_inertia(self,item,ratio):
        # Fixed gear and a unit hub ratio. Start after gear selection.
        # This path belongs to road_drive only.
        drive,=item['road_drive']
        wheel=item['wheels']
        n=2*len(drive['axles'])
        stations,radii,params,drive_cfg=0x60000,0x66000,0x66100,0x66300
        assert 0<n<=32
        self.put(MACHINE+0xf18,'QQ',stations,stations+0x1a0*n)
        self.put(MACHINE+0x158,'Q',radii)
        self.put(params+0x10,'f',wheel['mass'])
        self.put(drive_cfg+8,'f',drive['brake_torque'])
        self.put(drive_cfg+0x10,'B3xI',drive['four_wheel_drive'],n//2)
        self.put(drive_cfg+0x34,'f',drive['engine_inertia'])
        for i in range(n):
            self.put(radii+4*i,'f',wheel['radius'])
            self.put(stations+0x1a0*i+0xa4,'f',1)
        for reg,value in [(0,params),(22,MACHINE),(23,drive_cfg)]:
            self.cpu.reg_write(arm.UC_ARM64_REG_X0+reg,value)
        self.run(0x28310c,0x283128)
        for i,v in [(0,drive['differential_ratio']),(2,abs(ratio))]:
            self.cpu.reg_write(arm.UC_ARM64_REG_S0+i,int.from_bytes(pack('<f',v),'little'))
        self.run(0x28334c,0x2833f8)
        return [self.read(stations+0x1a0*i+0x88,'f')[0] for i in range(n)]

    def wheel(self,wheel,normal,mu,speed,spin,torque,brake,dt,carrier,point,inertia):
        from mac_dynamics import BODY as rigid
        row=0x5b000
        def scalar(index,v):
            self.cpu.reg_write(arm.UC_ARM64_REG_S0+index,int.from_bytes(pack('<f',v),'little'))
        cap,_=self.contact_limits(normal,mu,wheel['friction'])
        # Supply a flat forward tangent and the contact-relative velocity.
        # Use the axle owner's Jolt inverse mass and rotational response
        # at this tyre contact.
        radius=wheel['radius']
        self.put(STACK+0x20,'4f',0,0,speed,0)
        self.put(STACK+0xc0,'4f',0,0,1,0)
        self.put(STACK+0x270,'ffff',0,torque,radius,dt)
        scalar(10,inertia)
        self.put(rigid,'4d',*carrier,0)
        self.cpu.reg_write(arm.UC_ARM64_REG_X11,rigid)
        self.cpu.reg_write(arm.UC_ARM64_REG_W9,0)
        for i,value in [(1,pack('<4f',0,1,0,0)),(30,pack('<2d',*point[:2])),(31,pack('<2d',point[2],0))]:
            self.cpu.reg_write(arm.UC_ARM64_REG_Q0+i,int.from_bytes(value,'little'))
        self.run(0x29b14c,0x29b5bc)
        inverse,=self.read(STACK+0x20c,'f')
        self.put(STACK+0xe0,'Q',row+16)
        self.put(row+16,'f',spin)
        scalar(9,brake)
        self.run(0x29b5bc,0x29b650)
        force,=self.read(STACK+0x16c,'f')
        return cap,force,self.number(arm.UC_ARM64_REG_S0),inverse
