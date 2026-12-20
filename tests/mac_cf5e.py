"""Bounded CF5E3BC2 plugin fixtures. No game process or player profile."""
from pathlib import Path
import math
import struct
import sys
from unicorn import UC_HOOK_CODE
from mac_controls import BASE, RETURN, arm
from mac_fifth import Fifth, check
from mac_game import SITE, CELLS, MACHINE

class Current(Fifth):
    build='6dc96d1959803fa654f6718f1752d2c1365b40f09ce1ab11c95c2fece80777ff'
    core_ranges=()
    allocator,vtable=0x13c4048,0x1366d98
    mutex=(0x1151054,0x1151060)
    create,add,remove=0xf92350,0xf6bb14,0xf6be44
    setup,velocity,position=0xf92a70,0xf92cf0,0xf92e8c
    extra_ranges=(
        (create,0xf92638),(setup,0xf9302c),(0xf69b30,0xf6a0e8),
        (0xf6acbc,0xf6b18c),(add,0xf6bf50),(0x1202000,0x1205000),
        (allocator,allocator+8),(vtable,vtable+160),
        (0x8bc700,0x8bc870),(0x6340b0,0x6342b8),
        (0x15c660,0x15c9dc),(0x17c008,0x17c1e0),
        (0x2cc788,0x2cc8d0),(0x13702e8,0x13702f0),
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

    def wood(self):
        queue,row,storage=0x73000,0x73100,0x73200
        self.put(queue,'3Q',storage,0,1)
        self.put(row,'I28x3d8xf',177,10,12,14,300)
        self.call(0x2cc788,queue,row)
        assert self.read(queue,'3Q')==(storage,1,1)
        assert self.read(storage,'I28x3d8xf')==(177,10,12,14,300)
        print('Retail wood queue append passed with preallocated storage')

if __name__=='__main__':
    game=Current(Path(sys.argv[1]))
    game.controls()
    game.wood()
    game.terrain()
    check(game)
