"""D2C66119 post-constraint hydraulic telemetry with supplied motor impulses."""
from math import radians,isclose
from struct import pack,unpack
from mac_controls import arm,STACK,CONTEXT,MACHINE,CONFIG

SPEC,ROWS,ASKS,LOADS,JOINTS=0x70000,0x71000,0x71400,0x71500,0x72000


class HydraulicLoad:
    def __init__(self,g,item):
        self.g=g
        self.axes={}
        self.rams=item['ram']
        assert 0<len(self.rams)<=16
        for joint in item['joint']:
            self.axes[joint['name']]=joint
            for axis in joint.get('axes',[]):
                self.axes[joint['name']+'.'+axis['name']]=axis
        self.stops={}
        for i,ram in enumerate(self.rams):
            key=ram['joint']
            axis=self.axes[key]
            linear='min' in axis
            lo,hi=(axis['min'],axis['max']) if linear else tuple(radians(axis[s]) for s in ('min_deg','max_deg'))
            self.stops[ram['name']]=(lo,hi)
            spec,row=SPEC+208*i,ROWS+48*i
            constraint=JOINTS+1024*i
            # Supply the already signed axial impulse at the single-axis
            # input common to hinge and slider. No joint solver here.
            g.put(row,'QQ',0 if linear else constraint,constraint if linear else 0)
            g.put(spec+0x50,'ff',lo,hi)
            g.put(spec+0x64,'f',ram['relief'])
            g.put(spec+0xc8,'B',1)

    def read(self,dt,drive,inputs):
        g=self.g
        count=len(self.rams)
        for i,ram in enumerate(self.rams):
            name=ram['name']
            lo,hi=self.stops[name]
            request,impulse,q=inputs.get(name,(0,0,(lo+hi)*.5))
            g.put(ROWS+48*i+16,'f',q)
            g.put(JOINTS+1024*i+0x33c,'f',impulse)
            g.put(ASKS+4*i,'f',request)
        # Enter after allocation. Keep the existing tool config intact.
        old=g.read(CONFIG+0x30,'Q')[0]
        g.put(CONFIG+0x30,'Q',SPEC)
        g.put(MACHINE+0x1438,'f',drive)
        g.put(MACHINE+0x1d10,'Q',LOADS)
        g.put(MACHINE+0x1d28,'Q',ASKS)
        g.cpu.reg_write(arm.UC_ARM64_REG_SP,STACK)
        for k,x in [(8,ROWS+48*count),(10,count),(12,ROWS),(19,MACHINE),(20,0x1d10),(21,0x1d28)]:
            g.cpu.reg_write(arm.UC_ARM64_REG_X0+k,x)
        g.cpu.reg_write(arm.UC_ARM64_REG_S8,int.from_bytes(pack('<f',dt),'little'))
        try:
            g.run(0x14ec44,0x14edfc,3000)
        finally:
            g.put(CONFIG+0x30,'Q',old)
        results=[]
        for entry in (0x1624e0,0x1624f0):
            g.call(entry,CONTEXT)
            results.append(unpack('<d',g.cpu.reg_read(arm.UC_ARM64_REG_D0).to_bytes(8,'little'))[0])
        return (*results,g.read(MACHINE+0x1cf8,'f')[0],g.read(LOADS,str(count)+'f'))


def check_load(g,item):
    hyd=HydraulicLoad(g,item)
    for hz in (30,60,120):
        dt=1/hz
        for i,ram in enumerate(hyd.rams):
            key=ram['name']
            lo,hi=hyd.stops[key]
            mid=(lo+hi)/2
            for ask,fraction,pos,expect in [(.7,.4,mid,.28),(-.6,-1.2,mid,.6),(.8,-1,mid,0),
                                             (.8,0,hi,.8),(-.7,0,lo,.7),(0,.9,mid,0)]:
                pump,drive,total,loads=hyd.read(dt,.35,{key:(ask,fraction*ram['relief']*dt,pos)})
                assert isclose(pump,expect,abs_tol=1e-5),(key,ask,pump,expect)
                assert isclose(drive,.35,abs_tol=1e-6) and total==max(pump,drive)
                assert isclose(loads[i],1 if pos!=mid else min(abs(fraction),1),abs_tol=1e-5)
        all_high={k:(.8,0,hi) for k,(_,hi) in hyd.stops.items()}
        assert hyd.read(dt,1.2,all_high)[:3]==(1.,1.,1.)
    return len(hyd.rams)*18+3
