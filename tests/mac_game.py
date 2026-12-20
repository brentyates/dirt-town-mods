"""Run bounded calculations from the user's local Apple Silicon build.

No game startup, process attachment, profile access or game assets.
The instruction ranges and fixture layout apply only to build D2C66119.
"""
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_PROT_READ, UC_PROT_EXEC, UC_PROT_WRITE
from unicorn.arm64_const import (UC_CPU_ARM64_MAX, UC_ARM64_REG_X0, UC_ARM64_REG_X20, UC_ARM64_REG_X22,
    UC_ARM64_REG_SP, UC_ARM64_REG_PC, UC_ARM64_REG_LR, UC_ARM64_REG_S0, UC_ARM64_REG_S1,
    UC_ARM64_REG_S7)

BUILD = 'd0f3514eacdf82b1f18f396dafa2279f676096b360fa759e8c6e7d7367d93a00'
BASE = 0x100000000
SITE, CELLS, LAYERS = 0x20000, 0x30000, 0x40000
MACHINE, CONFIG, STACK = 0x50000, 0x52000, 0x54000


class GameMath:
    build=BUILD
    core_ranges=((0x88e278,0x88e3e8),(0x5ff198,0x5ff3ac),
                 (0x1d8520,0x1d88b4),(0x1d95d8,0x1d9634))
    extra_ranges=()

    def __init__(self, path):
        image=path.read_bytes()
        if hashlib.sha256(image).hexdigest()!=self.build:
            raise ValueError('Unknown Dirt Town executable. Revalidate the routines before testing.')
        cpu=self.cpu=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
        cpu.ctl_set_cpu_model(UC_CPU_ARM64_MAX)  # Includes the SIMD EOR3 used by linked blade axes.
        # Map only the terrain query and its cell reader, blade minimum
        # and the lift portion of the stock dozer grade controller.
        pages=set()
        for start,end in (*self.core_ranges,*self.extra_ranges):
            for page in range(start & ~4095,end,4096):
                if page not in pages:
                    cpu.mem_map(BASE+page,4096,UC_PROT_READ|UC_PROT_EXEC)
                    pages.add(page)
            cpu.mem_write(BASE+start,image[start:end])
        cpu.mem_map(SITE,0x40000,UC_PROT_READ|UC_PROT_WRITE)
        # One 32x32 tile, quarter-metre cells and an optional layer.
        self.put(SITE+0x2a28,'4i',0,0,32,32)
        self.put(SITE+0x37a4,'3i',32,32,1)
        for offset in (0x37b4,0x59fc):
            self.put(SITE+offset,'f',.25)
        for offset,addr in [(0x3820,CELLS),(0x3908,CELLS+4096),(0x3940,LAYERS),
                            (0x3f28,CELLS+8192),(0x3f40,CELLS+8196)]:
            self.put(SITE+offset,'Q',addr)
        self.put(CELLS,'1024f',*(10+.02*(i//32)+.01*(i%32) for i in range(1024)))

    def put(self,address,fmt,*values):
        self.cpu.mem_write(address,struct.pack('<'+fmt,*values))

    def run(self,start,end,limit=1000):
        self.cpu.emu_start(BASE+start,BASE+end,timeout=100000,count=limit)
        pc=self.cpu.reg_read(UC_ARM64_REG_PC)
        if pc!=BASE+end:
            raise RuntimeError(f'Calculation {start:x} stopped at {pc:x}, expected {BASE+end:x}')

    def ground(self,x,z):
        self.cpu.reg_write(UC_ARM64_REG_X0,SITE)
        self.cpu.reg_write(UC_ARM64_REG_LR,BASE+0x88e3e8)
        for reg,value in [(UC_ARM64_REG_S0,x),(UC_ARM64_REG_S1,z)]:
            self.cpu.reg_write(reg,int.from_bytes(struct.pack('<f',value),'little'))
        self.run(0x88e278,0x88e3e8)
        return self.number(UC_ARM64_REG_S0)

    def number(self,reg):
        return struct.unpack('<f',self.cpu.reg_read(reg).to_bytes(4,'little'))[0]

    def lift(self,target,offset,edge,gain):
        # Synthetic upright blade with one box extending 25 cm below its origin.
        shape=MACHINE+0x1800
        self.put(MACHINE+0x13d0,'QQ',shape,shape+64)
        self.put(shape+0x10,'4f',0,0,0,1)
        self.put(shape+0x20,'3f',2,.25,.05)
        self.put(MACHINE+0x1460,'4d',0,edge+.25,0,0)
        self.put(MACHINE+0x1480,'4f',0,0,0,1)
        self.put(MACHINE+0x5b4,'B',1)
        self.put(MACHINE+0xca4,'B',2)
        self.put(MACHINE+0x5b8,'f',target)
        self.put(MACHINE+0x5d0,'f',offset)
        self.put(CONFIG+0x478,'f',gain)
        self.cpu.reg_write(UC_ARM64_REG_X20,MACHINE)
        self.cpu.reg_write(UC_ARM64_REG_X22,CONFIG)
        self.cpu.reg_write(UC_ARM64_REG_SP,STACK)
        self.run(0x1d95d8,0x1d9634)
        lowest,=struct.unpack('<d',self.cpu.mem_read(STACK+0x28,8))
        assert abs(lowest-edge)<1e-6, (lowest,edge)
        return self.number(UC_ARM64_REG_S7)


def main(path):
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    game=GameMath(path)
    for i,j in [(0,0),(7,6),(31,31),(16,16)]:
        for dx in (0,.125,.249):
            y=game.ground(i*.25+dx,j*.25+.125)
            assert abs(y-(10+.01*i+.02*j))<1e-5, y
    assert game.ground(-1,10)==game.ground(0,7.875)
    game.put(CELLS+4096,'QQ',CELLS+9000,CELLS+9004)
    game.put(LAYERS+32*(16*32+16),'5f',11,0,0,0,.125)
    assert game.ground(4,4)==11.125
    print('Dirt Town ARM64 terrain query passed, including cell boundaries, map limits and extra soil')
    with tempfile.TemporaryDirectory() as temp:
        driver=Path(temp)/'ground'
        subprocess.run(['c++','-std=c++17',Path(__file__).with_name('game_ground.cpp'),
                        '-o',driver],check=True)
        with subprocess.Popen([driver],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as test:
            count=0
            for query in test.stdout:
                x,z=map(float,query.split())
                print(game.ground(x,z),file=test.stdin,flush=True)
                count+=1
            assert test.wait()==0 and count==84
    print('84 retail terrain queries through the four fleet smoothing profiles passed')
    for gain in (3,6,10):
        for offset in (-.02,0,.02):
            for d in (-.3,-.05,0,.05,.3):
                actual=game.lift(10,offset,10-d,gain)
                assert abs(actual-max(-1,min(1,(offset+d)*gain)))<.00002,actual
    print('Dirt Town ARM64 dozer blade minimum and 45 grade lift cases passed')


if __name__=='__main__':
    main(Path(sys.argv[1]))
