"""Bounded CF5E3BC2 plugin fixtures. No game process or player profile."""
from pathlib import Path
import math
import struct
import sys
import tomllib
from unicorn import UC_HOOK_CODE
from mac_controls import BASE, Retail, arm
from mac_game import SITE, CELLS, MACHINE, STACK

class Current(Retail):
    build='6dc96d1959803fa654f6718f1752d2c1365b40f09ce1ab11c95c2fece80777ff'
    core_ranges=()
    extra_ranges=(
        (0xb840cc,0xb84274),(0xb843c0,0xb84408),
        (0x626f44,0x627320),(0xb81438,0xb81454),
        (0xb82e6c,0xb82e80),(0xb82efc,0xb82f48),
        (0x3f4408,0x3f4684),(0x1796d8,0x1796f4),(0x171b98,0x171ba8),
        (0x1786c0,0x1788b4),(0x17b6f8,0x17b738),(0x1346000,0x1347000),
        (0x8bc700,0x8bc870),(0x6340b0,0x6342b8),
        (0x15c660,0x15c9dc),(0x17c008,0x17c1e0),
        (0x27f610,0x27f964), # paired hydrostatic motor demand
        (0x2cc788,0x2cc8d0),(0x13702e8,0x13702f0),
        (0x2dbd4c,0x2dc180),
        (0x1151000,0x1152000))
    def __init__(self,path):
        super().__init__(path)
        self.put(BASE+0x13702e8,'Q',0x75000)
        self.put(0x75000,'Q',0x98abc)
        def compare(cpu,pc,size,data):
            a,b,n=(cpu.reg_read(arm.UC_ARM64_REG_X0+i) for i in range(3))
            assert 0<n<=32
            cpu.reg_write(arm.UC_ARM64_REG_X0,int(cpu.mem_read(a,n)!=cpu.mem_read(b,n)))
            cpu.reg_write(arm.UC_ARM64_REG_PC,cpu.reg_read(arm.UC_ARM64_REG_LR))
        pc=BASE+0x11519a8
        self.cpu.hook_add(UC_HOOK_CODE,compare,begin=pc,end=pc)
        def arcsine(cpu,pc,size,data):
            value=math.asin(self.number(arm.UC_ARM64_REG_S0))
            cpu.reg_write(arm.UC_ARM64_REG_S0,int.from_bytes(struct.pack('<f',value),'little'))
            cpu.reg_write(arm.UC_ARM64_REG_PC,cpu.reg_read(arm.UC_ARM64_REG_LR))
        pc=BASE+0x1151474
        self.cpu.hook_add(UC_HOOK_CODE,arcsine,begin=pc,end=pc)

    def wheels(self):
        # Execute the wheel diagnostics up to their argument stores, excluding
        # tag formatting and file I/O. Verify neighbouring wheels stay distinct.
        body=0x60000
        self.cpu.mem_write(body,bytes(0x1000))
        self.put(body+0x448,'QQ',0x62000,6)
        self.put(0x62000,'6B',1,1,0,1,0,1)
        for k,offset in enumerate((0x188,0x170,0x2d8,0x320,0x2f0)):
            base=0x63000+k*128
            self.put(body+offset,'QQ',base,6)
            self.put(base,'6f',*(k+i/8 for i in range(6)))
        self.cpu.reg_write(arm.UC_ARM64_REG_X19,body)
        self.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        for wheel in range(7):
            self.cpu.reg_write(arm.UC_ARM64_REG_X20,wheel)
            self.run(0xb840cc,0xb84274)
            self.run(0xb843c0,0xb84408)
            assert self.read(STACK,'2Q')==(wheel,int(wheel in (0,1,3,5)))
            assert self.read(STACK+48,'5d')==tuple(k+wheel/8 if wheel<6 else 0 for k in range(5))
        print('Retail wheel contact, sink, depth and three slip fields passed')

    def water(self):
        # The open-cell diagnostic passes map and row-major cell to this
        # read-only routine and prints the result as metres of water.
        grid=SITE+0x3708
        texels,depths,ground=0x60000,0x64000,0x65000
        self.cpu.mem_write(grid,bytes(0x900))
        self.put(grid+0x8c,'3i',32,32,1)
        self.put(grid+0x110,'Q',ground)
        self.put(grid+0x1b0,'Q',depths)
        self.put(grid+0x7e8,'Q',texels)
        self.put(ground,'1024f',*([8.0]*1024))
        self.put(depths,'1024f',*([.125]*1024))
        def depth(cell):
            self.call(0x626f44,grid,cell)
            return self.number(arm.UC_ARM64_REG_S0)
        for scale in (1,2,4,8,16,32):
            self.put(grid+0x800,'I',scale)
            for top in (7.5,8,8.5,12):
                self.cpu.mem_write(texels,struct.pack('<ffII',top,1,0,0)*1024)
                for i in (0,1,31,32,128,511,993,1023):
                    assert abs(depth(i)-max(0,top-8))<1e-5,(scale,top,i,depth(i))
            for flags in ((0,0),(1,1)):
                self.cpu.mem_write(texels,struct.pack('<ffII',11,*flags,0)*1024)
                assert depth(511)==.125
        # Pending cell edits override the coarse water surface.
        self.put(grid+0x1c8,'4Q',0x66000,8,0,1)
        self.cpu.mem_write(0x66000,bytes(256))
        self.put(0x66000+3*8,'Q',0x66080)
        self.put(0x66080,'Q',0x660a0)
        self.put(0x660a0,'QQIf',0,19,19,1.75)
        assert depth(19)==1.75 and depth(20)==.125
        print('Retail water depth passed 6 resolutions, boundaries, interpolation, fallback and override')

    def stowed(self):
        self.put(SITE+0x14760,'2Q',CELLS,2)
        self.put(CELLS+8,'Q',MACHINE)
        self.cpu.reg_write(arm.UC_ARM64_REG_X24,1)
        for stowed in (0,1,0):
            self.put(MACHINE+0xa1,'B',stowed)
            self.cpu.reg_write(arm.UC_ARM64_REG_X26,SITE+0x14760)
            self.run(0xb81438,0xb81454)
            assert self.cpu.reg_read(arm.UC_ARM64_REG_X26)==stowed
        print('Retail roster stow flag passed')

    def hauler(self):
        # Execute just the retail diagnostic argument construction. Stop
        # before formatting or file output. Exercise the null tailgate path.
        self.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        self.cpu.reg_write(arm.UC_ARM64_REG_X20,MACHINE)
        self.put(MACHINE+0x11e0,'Q',0)
        for tip,gate,kg in [(0,0,0),(.05,.25,8200),(.75,.4,124),(-.01,.1,1)]:
            self.put(MACHINE+0x13f4,'f',tip)
            self.put(MACHINE+0x1204,'f',gate)
            self.put(MACHINE+0x140c,'f',kg)
            self.run(0xb82e6c,0xb82f48,40)
            assert self.cpu.reg_read(arm.UC_ARM64_REG_X1)==BASE+0x12d156a
            t,g,m=self.read(STACK,'3d')
            assert abs(t-math.degrees(tip))<.0001 and abs(g-math.degrees(gate))<.0001 and m==kg
        print('Retail hauler tip, gate and payload diagnostic fields passed')

    def terrain(self):
        self.cpu.mem_write(SITE,bytes(0x10000))
        self.put(SITE+0x2a10,'4i',0,0,32,32)
        self.put(SITE+0x3794,'3i',32,32,1)
        for offset in (0x37a4,0x5a4c):
            self.put(SITE+offset,'f',.25)
        for offset,addr in [(0x3818,CELLS),(0x3938,CELLS+4096),
                            (0x3f58,CELLS+8192),(0x3f70,CELLS+8196)]:
            self.put(SITE+offset,'Q',addr)
        for i in range(32):
            for j in range(32):
                for reg,v in ((arm.UC_ARM64_REG_S0,i),(arm.UC_ARM64_REG_S1,j)):
                    self.cpu.reg_write(reg,int.from_bytes(struct.pack('<f',v*.25+.125),'little'))
                self.call(0x8bc700,SITE)
                assert abs(self.number(arm.UC_ARM64_REG_S0)-(10+.02*j+.01*i))<1e-5
        print('Retail ground sampler passed 1024 cell centres')

    def controls(self):
        spec,axes,channels,seat,context,key,result=range(0x60000,0x67000,0x1000)
        self.put(context+8,'Q',MACHINE)
        self.put(MACHINE+0x1d70,'Q',spec)
        self.put(MACHINE+0x1e50,'Q',channels)
        self.put(MACHINE+0xcd4,'B',2)
        self.put(spec+0xc90,'3Q',axes,4,4)
        self.put(spec+0xe18,'B',1)
        for i,name in enumerate([b'travel',b'steering',b'brake',b'mulch']):
            row=axes+i*0xe0
            self.put(row,'23sB',name,len(name))
            self.put(row+0xb0,'iB',i,int(i==3))
            self.put(row+0x30,'B',int(i==2))
        for i in range(-10,11):
            self.put(seat+0x50,'4f',i/10,-i/10,.75,float(i>0))
            self.call(0x15c660,MACHINE,seat)
            for j,name in enumerate([b'travel',b'steering',b'brake',b'mulch']):
                self.put(key,'16s',name)
                self.call(0x17c008,context,key,len(name),result,result+8)
                value,=self.read(result,'d')
                expected=[i/10,-i/10,.75,float(i>0)][j]
                assert math.isclose(value,expected,abs_tol=1e-6),(i,name,value,expected)
        print('Retail seat mixer and named lever passed 84 axis, brake and toggle cases')
        # Confirm the live selector's two outputs and automatic restoration
        # after a one-frame reverse share override. No change to the seat.
        self.put(spec+0xdb0,'B',1)
        self.put(spec+0xda8,'i',4)
        self.put(spec+0x128,'3Q',key,3,3)
        src=Path(__file__).resolve().parents[1]/'src'
        for model,low,work in [('d9',.72,.94),('t320',.64,.88),('pb600',.435,.65),
                               ('m800',.74,.96),('r30',.72,.94)]:
            item=tomllib.loads((src/('sc_'+model)/(model+'.toml')).read_text())
            positions=item['control'][3]['positions']
            self.put(key,'3f',*positions)
            for index,value in enumerate(positions):
                self.put(MACHINE+0xae4,'f',value)
                for demand in (-1,-1,0,1):
                    self.put(seat+0x50,'3f',demand,.2,0)
                    self.call(0x15c660,MACHINE,seat)
                    share,position=self.read(channels+16,'2f')
                    assert abs(share-value)<1e-6 and position==index
                    if demand<0:
                        self.put(channels+16,'f',(low,work,1)[index])
                        assert self.read(MACHINE+0xae4,'f')==(share,)
                        assert self.read(channels+20,'f')==(position,)
                    self.motor_targets(model,item,demand,self.read(channels+16,'f')[0])
        print('Retail seat mixer restored 15 track selections, 60 paired targets and 18 D9 turns passed')

    def motor_targets(self,model,item,demand,share):
        # Steady state at full available power. The fixture supplies the
        # settled range and pedal, bypassing stroke history and soil forces.
        belts,grip,params,speed=0x68000,0x68200,0x68300,0x68400
        drive,=item['hydrostatic_drive']
        track,=item['track_pair']
        self.put(belts,'240x')
        self.put(params,'224x')
        self.put(speed,'ff',0,0)
        self.put(grip,'ff',track['longitudinal_friction'],track['lateral_friction'])
        self.put(params+0x6c,'fff',drive['rimpull'],item['engine'][0]['power'],drive['top_speed'])
        self.put(params+0x8c,'ff',drive['turn_speed'],drive['pivot_speed'])
        def pair(left,right,brake,limit):
            for i,v in enumerate((left,right,brake,share,0,1,1)):
                self.cpu.reg_write(arm.UC_ARM64_REG_S0+i,int.from_bytes(struct.pack('<f',v),'little'))
            self.call(0x27f610,belts,grip,params,speed,0)
            for offset,pedal in ((0x44,left),(0xbc,right)):
                expected=pedal*min(share,limit)*drive['top_speed']*(1-brake)
                assert abs(self.read(belts+offset,'f')[0]-expected)<1e-5
        for brake in (0,1):
            pair(demand,demand,brake,1)
        if model=='d9' and demand==1:
            # The cap must leave first intact, including counter-rotation.
            for sign in (-1,1):
                pair(sign,-sign,0,.57)
                pair(sign,0,0,.43)
                pair(0,sign,0,.43)

    def wood(self):
        queue,row,storage=0x73000,0x73100,0x73200
        self.put(queue,'3Q',storage,0,1)
        self.put(row,'I28x3d8xf',177,10,12,14,300)
        self.call(0x2cc788,queue,row)
        assert self.read(queue,'3Q')==(storage,1,1)
        assert self.read(storage,'I28x3d8xf')==(177,10,12,14,300)
        print('Retail wood queue append passed with preallocated storage')

    def axle_roll(self,root):
        rig=tomllib.loads((root/'c600.toml').read_text())
        axle=rig['axle'][0]
        give=axle['oscillate']
        carrier,arrays,wheels,pose,pivot,angle,spring=0x60000,0x61000,0x61200,0x61800,0x61900,0x61a00,0x61b00
        load=6400*9.81
        self.put(carrier,'4096x')
        self.put(wheels,'832x')
        for offset,k in ((0x128,0),(0x140,1),(0x158,2),(0x2a8,3),(0x2c0,4),(0x3e8,5)):
            self.put(carrier+offset,'Q',arrays+k*32)
        self.put(arrays,'64f',*[0]*64)
        self.put(arrays+96,'2f',2e6,2e6)
        self.put(carrier+0xf80,'Q',wheels)
        self.put(pivot,'4d',0,0,0,0)
        count=0
        for tuned in (False,True):
            row=(give['roll_spring'],give['roll_spring_from_deg'],give['roll_spring_to_deg']) if tuned else (0,8,15)
            for degrees in (0,1,2,3,4,5):
                lean=math.radians(degrees)
                self.put(spring,'3f',*row)
                self.put(pose,'12f',math.cos(lean),math.sin(lean),0,0,-math.sin(lean),math.cos(lean),0,0,0,0,1,0)
                ramp=min(1,max(0,(degrees-row[1])/(row[2]-row[1])))
                resist=row[0]*lean*ramp
                for demand in (-.95,-.7,-.4,-.2,-.1,0,.1,.2,.4,.7,.95):
                    self.put(arrays,'2f',load/2*(1-demand),load/2*(1+demand))
                    for i,side in enumerate((-1,1)):
                        self.put(wheels+i*0x1a0+0xe0,'4f',0,1,0,0)
                        self.put(wheels+i*0x1a0+0x120,'4d',side*axle['track']/2,0,0,0)
                    self.put(angle,'f',-lean)
                    for i,value in enumerate((axle['track'],load,give['roll_max_deg'],give['roll_rate'],
                                              give['roll_friction'],1/60)):
                        self.cpu.reg_write(arm.UC_ARM64_REG_S0+i,int.from_bytes(struct.pack('<f',value),'little'))
                    self.call(0x2dbd4c,carrier,0,pose,pivot,angle,spring)
                    after,=self.read(angle,'f')
                    left=demand+resist
                    expected=0 if abs(left)<=give['roll_friction'] else math.copysign(1,left)
                    assert (after>-lean+1e-7)-(after<-lean-1e-7)==expected,(tuned,degrees,demand,after,left)
                    count+=1
        print('Retail axle roll routine passed',count,'free and leaf-sprung cases')

    def hitch(self,root):
        """Execute the installed trailer selector and its own eye/pose accessors."""
        rig=tomllib.loads((root/'c600.toml').read_text())
        trailer=tomllib.loads((root/'b16.toml').read_text())
        row=trailer['tow_eye']
        spec,pose,roster,truck,bed=0x60000,0x61000,0x62000,0x63000,0x66000
        pin,output,context=roster+64,roster+128,roster+192
        interface=bed+0x1a60
        # Rebase only the virtual slots used in this call. The bodies and
        # poses are private guest fixtures. No in-process game pointers.
        for table,slots in ((0x1346168,{0x2f8:0x1796d8}),
                            (0x13460b8,{0x10:0x1786c0,0x20:0x171b98,0x30:0x1786d8,0x68:0x178894})):
            for slot,method in slots.items():
                addr=BASE+table+slot
                assert self.read(addr,'I')[0]==method
                self.put(addr,'Q',BASE+method)
        self.put(roster,'3Q',roster+32,1,1)
        self.put(roster+32,'Q',bed)
        self.put(bed,'Q',BASE+0x1346168)
        self.put(interface,'Q',BASE+0x13460b8)
        self.put(interface+0x28,'Q',bed)
        self.put(bed+0x1a90,'B',1)
        self.put(bed+0x1048,'B',1)
        self.put(bed+0x1d70,'Q',spec)
        self.put(bed+0x1d80,'3Q',pose,4,4)
        self.put(spec+0x810,'4f2f',*row['eye'],0,row['reach'],row['reach_y'])
        self.put(pose+0x20,'12f',1,0,0,0,0,1,0,0,0,0,1,0)
        self.put(pose+0x60,'3d',0,0,0)
        self.put(context+8,'Q',truck)
        tx,ty,tz=rig['hitch'][0]['at']
        separation=row['eye'][2]-tz
        assert tx==row['eye'][0] and ty==row['eye'][1]
        count=accepted=0
        for yaw in (0,20,50,65,90):
            a=math.radians(yaw)
            direction=struct.unpack('<QQ',struct.pack('<4f',math.sin(a),0,math.cos(a),0))
            for x in (-.75,-.45,0,.45,.75):
                for z in (-.75,-.4,0,.4,.75):
                    for y in (-.5,-.3,0,.3,.5):
                        self.put(pin,'3d',tx+x,ty+y,separation+tz+z)
                        self.cpu.reg_write(arm.UC_ARM64_REG_X8,output)
                        self.call(0x3f4408,roster,pin,*direction,0)
                        code,candidate=self.read(output,'I4xQ')
                        good=math.hypot(x,z)<=row['reach'] and yaw<=60 and abs(y)<=row['reach_y']
                        assert (code==1)==good,(x,z,y,yaw,code)
                        if good: assert candidate==interface
                        accepted+=good
                        count+=1
        # Replay a diagonal approach near the last guide sample, then
        # straddle the radial and vertical cutoffs independently.
        for x,z,y,yaw,expected in [(-.11,-.402,.154,-51.3,1),
                                   (.81,0,0,0,1),(.83,0,0,0,0),
                                   (0,.81,.43,0,1),(0,.81,.45,0,4),
                                   (0,.81,-.45,0,3)]:
            a=math.radians(yaw)
            direction=struct.unpack('<QQ',struct.pack('<4f',math.sin(a),0,math.cos(a),0))
            self.put(pin,'3d',tx+x,ty+y,separation+tz+z)
            self.cpu.reg_write(arm.UC_ARM64_REG_X8,output)
            self.call(0x3f4408,roster,pin,*direction,0)
            assert self.read(output,'I')[0]==expected,(x,z,y,yaw,expected,self.read(output,'I'))
        self.put(pin,'3d',tx,ty,separation+tz)
        for coupled in (False,True,False):
            self.put(truck+0x1158,'Q',interface if coupled else 0)
            self.put(bed+0x1050,'Q',truck if coupled else 0)
            for vehicle,fn in ((truck,0x17b6f8),(bed,0x17b70c)):
                self.put(context+8,'Q',vehicle)
                self.call(fn,context)
                assert self.cpu.reg_read(arm.UC_ARM64_REG_X0)==int(coupled)
            self.cpu.reg_write(arm.UC_ARM64_REG_X8,output)
            self.call(0x3f4408,roster,pin,0,0x3f800000,0)
            assert self.read(output,'I')[0]==int(not coupled)
        print(f'Retail native tow selection passed {count} approaches ({accepted} accepted), occupancy and release')

if __name__=='__main__':
    game=Current(Path(sys.argv[1]))
    game.controls()
    game.wood()
    game.terrain()
    root=Path(__file__).resolve().parents[1]/'src/sc_iron'
    game.axle_roll(root)
    game.hitch(root)
    game.hauler()
    game.stowed()
    game.water()
    game.wheels()
