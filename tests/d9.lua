-- Packaged controller with hydraulic delays, belt speeds and optional native sampler.
local write,events,pose,trace=print,{},nil,nil
print=function(line)
    if line:find("D9 motion") then trace=line
    elseif line:find("D9 blade") then pose=line else events[#events+1]=line end
end
math.clamp=function(x,a,b) return math.max(a,math.min(x,b)) end
local s,cmd,dt
local hold={
    engaged=function()return s.held end,locked=function()return s.lock end,
    error=function()return s.err end,cross_error=function()return s.cross end,
    let_go=function()s.held=false end
}
local body={
    position=function()return {x=s.x or 0,y=9.84-s.err,z=s.z} end,
    up=function()return {x=0,y=math.cos(math.rad(s.lean or 0)),z=0}end,
    forward=function()
        local a=math.rad(s.pitch or 0)
        return {x=math.sin(s.heading or 0)*math.cos(a),y=math.sin(a),z=math.cos(s.heading or 0)*math.cos(a)}
    end,
    height=function()return -.16 end,contacts=function()return {}end
}
machine={
    axis=function(n)
        assert(n=='ball.level')
        return {set=function(_,angle)
            assert(not s.level and s.command==angle,'level must follow the final stroke')
            s.level=angle
        end}
    end,
    release=function(n) assert(n=='float');s.float=0 end,
    grade=function(n)assert(n=='grade') return hold end,
    body=function(n)assert(n=='tractor' or n=='blade') return body end,
    ram=function(n)
        assert(n=='hoist' or n=='roll' or n=='rotate' or n=='rake')
        return {ask=function(_,v,r)
            assert(cmd[n]==nil and math.abs(v)<=1 and (not r or r==1))
            assert(n~='hoist' or not s.command)
            cmd[n]=v
        end, float=function()
            assert(n=='hoist' and not cmd.hoist and not s.command)
            cmd.hoist='floating'
        end, command=function()
            assert(n=='hoist' and not s.command)
            local stroke=cmd.hoist=='floating' and 0 or cmd.hoist or s.lift or 0
            s.command=s.lift_pin+stroke*11*dt
            return s.command
        end}
    end,
    running=function()return s.power end,occupied=function()return s.seat end,
    braking=function()return s.brake>0 end,
    forward_speed=function()return s.v end,drive_load=function()return s.load end,
    track_speed=function()if s.fail then error('missing') end return s.l,s.r end,
    cut_force=function()return s.cut end,
    pump_load=function()return s.pump end,
    joint=function(n)return assert(s[n],n) end,
    pressed=function(n)
        if n=='smooth' then return false end
        assert(n=='square')
        local down=s.square
        s.square=false
        return down
    end,
    lever=function(n)
        if n=='pitch' then return s.rakeInput or 0 end
        if n:sub(1,3)=='pf_' then
            assert(not n:find('pf_go'))
            assert(n:sub(1,5)~='pf_pb' and n~='pf_d9pv')
            if s.survey then
                if n=='pf_gdon' then return 31 end
                if n=='pf_gdel' then return s.survey[1] end
                if n=='pf_gdbk' then return s.survey[2] end
            end
            if nativeLever then return nativeLever(n) end
            if s.plugin then
                if n=='pf_d9on' then return 4 end
                if n=='pf_d9th' then return s.travel end
                if n=='pf_d9st' then return s.steering end
                if n=='pf_d9tc' then return 0 end
            end
            if not s.grid then error('no plugin') end
            if n=='pf_live' then return 23 end
            if n=='pf_seat' then return 0 end
            return s.grid[tonumber(n:sub(7))]
        end
        return s[n] or 0
    end
}
local function start(hz)
    events,pose,trace={},nil,nil
    dt=1/hz
    s={power=true,seat=true,held=true,lock=true,err=0,cross=0,lift_pin=0,['ball.tilt']=0,
       ['ball.slew']=0,['ball.rake']=0,travel=1,brake=0,v=1,l=1,r=1,load=.48,cut=0,z=0}
    dofile(arg[2])
end
local function tick()
    cmd={}
    s.level,s.command=nil,nil
    if nativeAdvance then
        s.p,s.q=nativeAdvance(s.mode or 0,s.travel,s.steering or 0,s.brake)
        s.tc=nativeLever('pf_d9tc')
        if s.tc==0 then assert(s.p==s.travel and s.q==(s.steering or 0)) end
    end
    s.z=s.z+dt*s.v
    step(dt)
    assert(s.level and s.level==s.command)
end
local function run(t)
    for i=1,math.floor(t/dt+.5) do tick() end
    return cmd.hoist
end
local function valley(hz)
    -- The loaded D9 v9 asked for 61% down on the first tick. Keep bank
    -- working while waiting for enough evidence to lift.
    start(hz)
    s.load,s.v,s.l,s.r,s.lift_pin,s.err,s.cross,s.cut=1,.04,.09,.15,-4.7,-.127,.101,43320
    s.grid={-.28,0,0,0,0,0,0,0,0}
    for i=1,math.floor(.15*hz) do
        tick()
        assert(cmd.hoist==0 and cmd.roll<0,'early stall drove the blade down or lost tilt')
    end
    assert(pose:find('guard=1') and run(.08)>0)
    -- A genuinely clear or unloaded blade must still seek grade.
    for _,case in ipairs({'clear','unloaded','stock'}) do
        start(hz)
        s.load,s.v,s.l,s.r,s.err,s.cut=1,.04,.09,.15,-.127,43320
        if case=='clear' then s.grid={.16,.16,.16,0,0,0,0,0,0}
        elseif case=='unloaded' then s.cut=0 end
        tick()
        if case=='stock' then assert(cmd.hoist==0)
        else assert(cmd.hoist<0) end
    end
    local function pinned(gap)
        start(hz)
        s.load,s.v,s.l,s.r,s.lift_pin,s.cut=1,.20,.23,.21,-4.1,29046
        s.grid={-.002,0,0,0,0,0,0,0,0}
        run(1.5)
        s.err=-gap
        tick()
        assert(cmd.hoist==0 and events[#events]:find('relief=0.200',1,true))
        s.travel=0
    end
    for _,gap in ipairs({.713,.328}) do
        pinned(gap)
        local previous=0
        for i=1,math.ceil(1.4*hz) do
            tick()
            if i<=.30*hz then assert(cmd.hoist==0,'dumped blade on pedal release') end
            assert(cmd.hoist<=previous and previous-cmd.hoist<=dt+1e-6,'coast ramp jumped')
            previous=cmd.hoist
        end
        assert(previous<-.2 and previous>-.4 and s.held,'coast bypassed the shallow cut')
        s.grid={.5,.5,.5,0,0,0,0,0,0}
        tick()
        assert(cmd.hoist==-1,'coast never returned to grade over clear ground')
    end
    pinned(.713)
    tick()
    s.travel,s.load,s.v,s.cut,s.grid=1,.2,1,0,nil
    tick()
    assert(cmd.hoist==0,'pedal tap bypassed descent ramp')
    s.err=.15
    tick()
    assert(cmd.hoist>0,'ramp suppressed needed lift')
    for _,case in ipairs({'lift','float','reverse','turn','brake'}) do
        pinned(.328)
        tick()
        if case=='lift' then s.lift=-1
        elseif case=='float' then s.float=1
        elseif case=='reverse' then s.travel=-1
        elseif case=='turn' then s.steering=1
        else s.brake=1 end
        tick()
        if case=='lift' then assert(not cmd.hoist and not s.held)
        elseif case=='float' then assert(cmd.hoist=='floating' and not s.held)
        elseif case=='turn' then assert(cmd.hoist==0 and cmd.roll==0 and s.held)
        else assert(cmd.hoist==-1 and s.held) end
    end
    write('D9 Valley immediate guard and both pedal releases passed',hz,'Hz')
end

local function sandPad(hz)
    -- Sampled pad targets, not a reconstruction of the soil between frames.
    for _,sign in ipairs({-1,1}) do
        start(hz)
        s.v,s.l,s.r,s.load=2.68,2.68,2.68,1
        s.grid={-.343,0,0,0,0,0,0,0,0}
        s['ball.tilt'],s.cross,s.err=10.22*sign,2.370*sign,-.179
        tick()
        assert(cmd.hoist==0 and cmd.roll==0 and s.held,'chased unreachable pad')
        s.travel,s.v,s.cut=0,3.12,6556
        s['ball.tilt'],s.cross,s.err=9.19*sign,3.817*sign,-.426
        assert(run(.25)==0 and cmd.roll==0,'lifted on a crossfall spike')
        s.v,s.cut=-.01,38452
        s['ball.tilt'],s.cross,s.err=11.71*sign,-.883*sign,-.885
        assert(run(1)==0 and cmd.roll==0,'reversed into the stops')
        s.cross,s.err=.12*sign,-.49
        assert(run(.5)==0 and cmd.roll==0 and s.held,'dug in place after recovery')
        s.travel,s.v,s.l,s.r=1,1,1,1
        tick()
        assert(cmd.roll*sign<0 and cmd.hoist<0,'failed to resume a reachable cut')
        s.cross=3.817*sign
        tick()
        s.lift=1
        tick()
        assert(not s.held and not cmd.hoist and not cmd.roll,'pad guard blocked manual takeover')
    end
    start(hz)
    s.v,s.l,s.r,s.load,s.cut=.04,.9,.9,1,38000
    s.cross,s.err=3.817,-.426
    assert(run(.12)==0 and run(.3)>0 and cmd.roll==0,'lost stall rescue on bad pad')
    s.lift_pin=3.2
    assert(run(1)==0,'rescue exceeded its allowance')
    s.v,s.l,s.r,s.load,s.cut,s.cross=1,1,1,.1,0,0
    assert(run(.1)==0 and run(.20)<0 and cmd.hoist>-.2,'abrupt restart after spike')
    assert(run(1)==-1,'did not resume on clear ground')
    write('D9 sand pad, mirrored crossfall and stationary cut passed',hz,'Hz')
end

local function shallowCuts(hz)
    -- A wide hillside, 100 ms of hydraulic lag, rigid carrier and
    -- synthetic soil surface. The design stays fixed during each pass.
    local function pass(v,soil)
        start(hz)
        s.load,s.cut,s.v,s.l,s.r=1,32000,v,v,v
        local depth,peak,q=0,0,{}
        for i=1,3*hz do
            local t=math.rad(s.lift_pin)
            depth=-3.90*math.sin(t)-.19*(math.cos(t)-1)
            s.err=depth-soil
            s.grid={-depth,-depth,-depth,0,0,0,0,0,0}
            tick()
            q[i]=cmd.hoist
            s.lift_pin=s.lift_pin+(q[i-math.floor(.10*hz)] or 0)*11*dt
            peak=math.max(peak,depth)
        end
        return depth,peak
    end
    for _,v in ipairs({.45,1.4}) do
        local depth,peak=pass(v,1.21)
        local target=.14-.06*(1.4-v)/1.1
        assert(math.abs(depth-target)<.004 and peak<target+.01,'excess hillside bite')
        write('D9 deep target speed, settled and peak bite (m)',v,depth,peak,hz,'Hz')
    end
    -- Assume the soil and the carrier settle by the previous cut depth.
    -- A nearly finished pass must not suddenly demand a deeper bite.
    local remaining=1.21
    for i=1,15 do
        local depth,peak=pass(.65,remaining)
        assert(peak<.11 and depth>0,'inconsistent bite before finish grade')
        remaining=remaining-depth
        if remaining<=.003 then break end
    end
    assert(math.abs(remaining)<.0031,'failed to finish successive passes')
    write('D9 repeated passes residual (m)',remaining,hz,'Hz')
    start(hz)
    s.v,s.load,s.l,s.r,s.cut,s.err=1,1,1,1,28000,-1.2
    s.grid={-.9,0,0,0,0,0,0,0,0}
    tick()
    assert(cmd.hoist<0 and cmd.hoist>-.6,'single tip distorted pass')
    s.grid[2]=-.3
    tick()
    assert(cmd.hoist>0 and cmd.hoist<=.25,'missed broad buried edge')
    s.grid[2]=0/0
    tick()
    assert(cmd.hoist==-1,'invalid grid left a false target')
    s.grid={-.8,0,0,0,0,0,0,0,0}
    s.err=-.10
    tick()
    assert(math.abs(cmd.hoist+.60)<.001,'interfered with finishing cut')
    s.err,s.lift_pin,s.pitch=-2.192,-11.3,31.6
    s.grid={-.267,.02,.01,0,0,0,0,0,0}
    tick()
    assert(cmd.hoist==0,'drove through lower stop')
    s.err,s.lift_pin,s.grid=.05,0,{.04,.04,.04,0,0,0,0,0,0}
    tick()
    assert(math.abs(cmd.hoist-.40)<.001,'stale pass after crest')
end

local function pivot(hz)
    -- Flower Hill manual left hold, mirrored for right steering. No
    -- automatic hoist/tilt command, even with a buried blade and full load.
    for _,sign in ipairs({-1,1}) do
        start(hz)
        s.held,s.plugin,s.mode,s.lift_pin=false,true,1,-8.9
        s.travel,s.steering,s.v,s.load,s.cut=0,sign,-.03,1,81041
        s.l,s.r,s.grid=-.03,-.03,{-.166,.02,.08,0,0,0,0,0,0}
        for i=1,math.floor(3.5*hz) do
            tick()
            assert(not cmd.hoist and not cmd.roll and not s.held and s.level==-8.9)
        end
        s.steering=-sign
        run(.3)
        assert(not cmd.hoist and not cmd.roll)
        s.travel=1
        tick()
        assert(not cmd.hoist)
    end
    for _,sign in ipairs({-1,1}) do
        start(hz)
        s.travel,s.steering,s.v,s.load,s.cut=0,sign,0,1,33827
        s.l,s.r,s.grid=.9*sign,-.9*sign,{-.12,.1,.1,0,0,0,0,0,0}
        assert(run(.4)==0,'lifted before belt slip was sustained')
        assert(run(.8)>0 and cmd.hoist<=.40,'spinning belts hid a blocked pivot')
        for i=1,hz do s.heading=-sign*math.rad(20)*i*dt tick() end
        assert(cmd.hoist==0,'kept lifting while turning')
        s.heading=0
        tick()
        for i=1,hz do s.heading=sign*math.rad(20)*i*dt tick() end
        assert(cmd.hoist>0,'counted rotation the wrong way as progress')
    end
    for _,v in ipairs({.50,-.36,-.121,-.119,0,.119,.121}) do
        for _,sign in ipairs({-1,1}) do
            start(hz)
            s.travel,s.steering,s.v,s.load=0,sign,v,1
            s.l,s.r,s.lift_pin,s.err,s.cross,s.cut=.76,.68,-7.1,-.35,-.023,21109
            if v<0 then s.l,s.r,s.lift_pin,s.err,s.cross,s.cut=-.39,-.31,-9.3,-.205,-.007,49055 end
            s.grid={-.062,.01,.02,0,0,0,0,0,0}
            assert(run(.15)==0 and cmd.roll==0,'pivot drove blade into ground')
            assert(run(.1)>0 and cmd.hoist<=.40,'loaded pivot never lifted')
            s.l,s.r=.42*sign,-.42*sign
            assert(run(.05)==0,'kept lifting after breakaway')
            s.l,s.r=0,0
            s.lift_pin=s.lift_pin+3
            s.grid[1],s.mode=-.091,1
            assert(run(.4)>0,'buried tip stopped unloading at old 18 cm limit')
            s.cut=0
            assert(run(.08)>0,'momentary load drop stranded a buried corner')
            s.grid,s.mode={.081,.3,.15,0,0,0,0,0,0},2
            assert(run(.12)==0,'kept lifting a clear blade')
            s.mode=0
            s.travel,s.steering,s.cut,s.grid,s.v,s.load=1,0,0,nil,1,.1
            tick()
            assert(cmd.hoist==0 and run(.8)<0,'lost smooth return to grade')
        end
    end
    for _,sign in ipairs({-1,1}) do
        start(hz)
        s.travel,s.steering,s.v,s.l,s.r,s.load,s.plugin=0,sign,0,0,0,1,true
        s.cut,s.mode,s.grid=33827,1,{.14,.1,-.091,0,0,0,0,0,0}
        assert(run(.6)>0)
        s.lift_pin=10
        assert(run(.1)==0,'stale grid allowed unlimited lift')
    end
    if not nativeAdvance then
        start(hz)
        s.travel,s.steering,s.v,s.l,s.r,s.load,s.cut=0,-1,0,0,0,1,33827
        assert(run(.4)>0)
        s.lift_pin=3
        assert(run(.4)==0,'lost stock 18 cm fallback')
    end
    for _,case in ipairs({'light','brake','float','manual','unlocked','pad','override','no belts'}) do
        start(hz)
        s.travel,s.steering,s.v,s.l,s.r,s.load,s.cut=0,1,0,0,0,1,20000
        if case=='light' then s.cut=0
        elseif case=='brake' then s.brake=1
        elseif case=='float' then s.float=1
        elseif case=='manual' then s.held=false
        elseif case=='unlocked' then s.lock=false
        elseif case=='pad' then s.cross=2
        elseif case=='override' then s.lift=-1
        else s.fail=true end
        local h=run(.4)
        if case=='manual' or case=='override' then assert(not h and not s.held)
        elseif case=='float' then assert(h=='floating')
        elseif case=='unlocked' then assert(h>0 and cmd.roll==nil)
        elseif case=='pad' then assert(h>0 and cmd.roll==0)
        else assert(h==0) end
    end
    start(hz)
    s.v,s.travel,s.steering=0,0,-1
    tick()
    assert(trace and trace:find('side_mps=?',1,true))
    for i=1,math.ceil(hz*.3) do
        s.x,s.heading=i*dt,math.rad(10)*i*dt
        tick()
    end
    assert(trace:find('side_mps=1.000',1,true) and trace:find('yaw_dps=10.00',1,true),trace)
    for _,sign in ipairs({-1,1}) do
        start(hz)
        s.survey,s.grid={-.65,.535*sign},{.08,.08,.08,0,0,0,0,0,0}
        s.v,s.l,s.r,s.load,s['ball.tilt']=1.6,1.6,1.6,.5,-10.26*sign
        s.err,s.cross=-.65,3
        assert(run(.5)<0,'surveyed grade froze with tilt near its stop')
        s.survey,s.err,s.cross=nil,-.65,.535*sign
        assert(run(.5)==0 and cmd.roll==0,'native pad jump was not held')
    end
    for _,case in ipairs({'seat','power'}) do
        start(hz)
        s.lift=1
        run(.1)
        s.lift,s[case]=0,false
        tick()
        assert(s.level==0 and not cmd.hoist)
    end
    write('D9 pivot, entry limit, takeover and motion logging passed',hz,'Hz')
end

for _,hz in ipairs({30,60,120})do
    pivot(hz)
    for _,side in ipairs({-1,1})do
        start(hz)
        s.cut,s.load,s.v=1090,.7,.93
        s.grid={-.08,-.08,-.08,0,0,0,0,0,0}
        s.grid[side==1 and 4 or 6]=.3
        s.mode=side==1 and 5 or 6
        assert(run(1)>.15,'missed ridge')
        s.mode,s.cut=0,0
        assert(run(.2)==0)
    end
    if not nativeAdvance then
        for _,case in ipairs({"both","pivot","single","clear","brake"}) do
            start(hz)
            s.err,s.lift_pin,s.v,s.load,s.l,s.r,s.cut=-.127,-4.7,.04,.01,.09,.15,43320
            s.grid={case=="clear" and .12 or -.28,.12,.12,0,0,0,0,0,0}
            if case=="pivot" then s.steering=1 end
            if case=="single" then s.l=.04 end
            if case=="brake" then s.brake=1 end
            tick()
            if case=="both" then
                assert(cmd.hoist>=0 and run(.35)>0)
            else assert(run(.35)<=0) end
        end
    end
    if nativeAdvance then
        start(hz)
        s.v,s.l,s.r,s.load=.24,.52,.24,.90
        run(.12)
        assert(s.tc==0)
        run(.55)
        assert(s.tc>0,'missed sustained moderate lead')
        s.steering=-.125
        tick()
        assert(s.tc==0 and s.q==-.125)
        for _,dir in ipairs({1,-1})do
            for _,side in ipairs({1,-1})do
                start(hz)
                s.held,s.travel,s.v,s.load=false,dir,0,1
                -- Flower Hill: one belt running at 1.78 against a stopped machine.
                s.l,s.r=dir*1.78,-.02*dir
                if side==-1 then s.l,s.r=s.r,s.l end
                run(.15)
                assert(s.tc==0)
                run(.55)
                assert(s.tc==side*55 and not cmd.hoist)
                assert(s.q*dir*side<0 and math.abs(s.p*s.p+s.q*s.q-1)<.00001)
                assert(events[#events]:find(side==1 and 'tc=L' or 'tc=R'))
                s.steering=1
                tick()
                assert(s.q==1 and s.tc==0 and s.p==dir)
                s.steering=0
                run(.35)
                assert(s.tc==0,'responded to residual turn')
                run(.55)
                assert(s.tc==side*55)
                s.brake=1
                tick()
                assert(s.tc==0)
                s.brake=0
                s.held=true
                run(.7)
                assert(s.tc==side*55 and s.held)
                s.v,s.l,s.r=dir,dir,dir
                run(.5)
                assert(s.tc==0)
            end
        end
        for _,case in ipairs({{l=1.8,r=.75},{l=1.7,r=-1},{l=1.8,r=0,fail=true},
            {l=1.8,r=0,load=.1},{l=1.8,r=0,travel=0},{l=1.8,r=0,steering=-1}}) do
            start(hz)
            s.v,s.load=0,1
            for k,v in pairs(case) do s[k]=v end
            run(1)
            assert(s.tc==0,'unexpected single-belt intervention')
        end
        -- Other side from the loaded v3 pass. Check that trimming the right
        -- track preserves the raw steering input seen by blade AUTO.
        start(hz)
        s.v,s.l,s.r,s.load,s.mode=.31,.31,1.06,1,1
        run(.65)
        assert(s.tc<0 and s.q>0 and s.held and events[#events]:find('mode=auto'))
        assert(events[#events]:find('steer=0.00',1,true))
        s.l,s.r=1.06,.31
        run(.12)
        assert(s.tc==0,'switched sides without confirming slip')
        run(.45)
        assert(s.tc>0)
        s.steering,s.travel=1,0
        tick()
        assert(s.tc==0 and s.p==0 and s.q==1,'pivot blocked')
        write('D9 native manual and AUTO single-track relief in both directions passed',hz,'Hz')
        write('D9 native nine-point link and tracked pedal pass-through passed',hz,'Hz')
    else
        sandPad(hz)
        valley(hz)
        shallowCuts(hz)
        -- Test full manual valve combinations in both directions. Use
        -- the direct binding where the script leaves a valve alone.
        local function checkPower()
            local h,t,y,p=cmd.hoist or s.lift,cmd.roll or s.bank,cmd.rotate or s.angle,cmd.rake or s.rakeInput
            local watts=math.rad(11*(1320000*math.abs(h)+1280000*math.abs(y))
                +10*900000*math.abs(p)+8.5*610000*math.abs(t))
            assert(watts<=326001)
            return h,t,y,p
        end
        for sign=-1,1,2 do
            start(hz)
            s.held=false
            for mask=0,15 do
                local function axis(n)return math.floor(mask/2^n)%2*sign end
                s.lift,s.bank,s.angle,s.rakeInput=axis(0),axis(1),axis(2),axis(3)
                tick()
                local h,t,y,p=checkPower()
                assert(h*sign>=0 and t*sign>=0 and p*sign>=0 and y*sign>=0)
                if mask==15 then assert(h==t and h*sign>.70 and y==p and y*sign>.20 and y*sign<.21)
                elseif mask==3 then assert(h==t and h*sign>.94)
                elseif mask==4 then assert(y==sign) end
            end
            s.held,s.lift,s.bank,s.err,s.cross=true,0,0,.5*sign,-.6*sign
            tick()
            local h,t,y,p=checkPower()
            assert(h==t and h*sign>.70 and y==p and y*sign>.20 and y*sign<.21 and s.held)
            assert(pose:find('D9 blade yaw=') and pose:find('flow='))
        end
        -- The plugin only authorizes a powered approach while *each* tip
        -- and the centre are clear. Once floating, a hollow cannot re-arm it.
        for _,reason in ipairs({"left","right","centre","cut","timeout","limit","bad","missing","manual"}) do
            start(hz)
            s.float,s.lift_pin=1,12
            s.grid={.62,.66,.52,0,0,0,0,0,0}
            tick()
            assert(not s.held and cmd.hoist==-.66 and s.level<12)
            s.grid[3]=.10
            tick()
            assert(cmd.hoist<0 and cmd.hoist>-.18)
            if reason=="cut" then s.cut=200
            elseif reason=="left" then s.grid[1]=.04
            elseif reason=="right" then s.grid[3]=-.01
            elseif reason=="centre" then s.grid[2]=.075
            elseif reason=="limit" then s.lift_pin=-10.4
            elseif reason=="bad" then s.grid[1]=0/0
            elseif reason=="missing" then s.grid=nil
            elseif reason=="manual" then s.lift=1
            else run(2.6) end
            tick()
            if reason=="manual" then
                assert(s.float==0 and not cmd.hoist)
            else
                assert(cmd.hoist=="floating",reason)
                s.grid,s.lift_pin,s.cut={1,1,1,0,0,0,0,0,0},9,0
                assert(run(.3)=="floating")
            end
        end
        -- Delayed lift and bank with a raked, angled knife. Height is
        -- measured at the moving lip, not at the push-frame gimbal.
        local worstRake=0
        for _,yaw in ipairs({-14,0,14}) do
            for _,pitch in ipairs({-9,0,9}) do
                for _,roll in ipairs({-12.4,12.4}) do
                    start(hz)
                    s['ball.slew'],s['ball.rake'],s['ball.tilt']=yaw,pitch,roll
                    local queue={}
                    for i=1,5*hz do
                        local a,b,c=math.rad(s.lift_pin),math.rad(s['ball.tilt']),math.rad(pitch)
                        local edge=3.90*math.sin(a)+.19*math.cos(a)+.73
                            +(-.76*math.cos(c)-.72*math.sin(c))*math.cos(b)
                        s.err,s.cross=.16-edge,4.376*math.sin(b)
                        tick()
                        assert(s.held and not cmd.rake and not cmd.rotate)
                        queue[i]=cmd
                        local old=queue[i-math.floor(.1*hz)]
                        if old then
                            s.lift_pin=s.lift_pin+old.hoist*11*dt
                            s['ball.tilt']=s['ball.tilt']+old.roll*8.5*dt
                        end
                        if i>4*hz then worstRake=math.max(worstRake,math.abs(s.err)+.5*math.abs(s.cross)) end
                    end
                end
            end
        end
        assert(worstRake<.004)
        write("D9 float transitions and angled knife, worst settled tip (m)",worstRake,hz,"Hz")
        -- Float takes over a locked grade. Manual lift and re-engagement
        -- of grade must both release the latched valve on the same tick.
        for sign=-1,1,2 do
            start(hz)
            s.float,s.lift_pin,s['ball.rake']=1,sign*8,sign*3
            tick()
            assert(not s.held and cmd.hoist=='floating' and not cmd.rake)
            assert(s.level==s.lift_pin and events[#events]:find('mode=float'))
            s.lift_pin,s.bank=sign*7,sign
            tick()
            assert(s.level==s.lift_pin and cmd.hoist=='floating' and not cmd.roll)
            s.lift=sign
            tick()
            assert(s.float==0 and not s.held and cmd.hoist*sign>.94 and cmd.hoist==cmd.roll)
            s.bank,s.lift,s.float=0,0,1
            tick()
            assert(cmd.hoist=='floating')
            s.held,s.err=true,sign*.10
            tick()
            assert(s.float==0 and s.held and cmd.hoist*sign>0)
        end
        start(hz)
        s.held,s.float=false,1
        tick()
        s.float=0
        tick()
        assert(not cmd.hoist and not s.held)
        -- Hold the one-sided Flower Hill near-stall readings constant.
        start(hz)
        s.v,s.l,s.r,s.err,s.cut,s.load=.14,.14,.14,-.029,773,1
        s.grid={.169,.181,.022,0,0,0,0,0,0}
        local first
        for i=1,hz do
            tick()
            if cmd.hoist>0 and not first then first=i/hz end
        end
        assert(first and first>=.16 and first<=.16+dt)
        assert(events[1]:find("stall=1") and events[1]:find("min=0.022"))
        assert(events[2]:find("relief=0.0[1-9]") and events[2]:find("spin=0"))
        write('D9 one-sided stall first lift (s)',first,hz,'Hz')
        start(hz)
        s.v,s.l,s.r,s.err,s.cut,s.load=1.30,1.30,1.30,-.156,1764,1
        s.grid={.169,.181,-.026,0,0,0,0,0,0}
        assert(run(1)<0 and events[1]:find('relief=0.000'))
        s.v,s.l,s.r=.72,.72,.72
        assert(run(.2)>0,'ignored loss of progress')
        -- Replay the steep uphill trace. The knife was at the lower
        -- stop with grade 1.22 m below it. Do not convert that whole
        -- distance into stored rise as the nose comes over the top.
        start(hz)
        s.lift_pin,s.v,s.l,s.r,s.err,s.load,s.cut=-11.3,.22,1.03,.22,-1.22,1,92
        s.grid={-.301,.1,.15,0,0,0,0,0,0}
        assert(run(.1)<=0)
        assert(run(.3)>.15,'buried blade stayed pinned at lower stop')
        assert(run(3)>.9)
        assert(events[#events]:find('relief=0.200',1,true))
        s.v,s.l,s.r,s.err,s.cut,s.lift_pin=1.05,1.05,1.05,-.32,0,2
        s.grid={.2,.2,.2,0,0,0,0,0,0}
        assert(run(.2)<0,'stale relief after crest')
        assert(run(1)==-1)
        -- The v8 drive lost another 222 mm to pitch while pinned with
        -- relief capped. The old controller commanded 13.2% down.
        start(hz)
        s.lift_pin,s.v,s.l,s.r,s.err,s.load,s.cut=-5.8,.01,.03,.70,-.316,1,77385
        s.grid={-.011,0,0,0,0,0,0,0,0}
        s.cross=-.007
        assert(run(1.5)>.9)
        s.err=-.538
        for i=1,hz do
            tick()
            assert(cmd.hoist==0 and cmd.roll>0,'lowered or lost bank while pinned')
        end
        assert(pose:find('guard=1') and events[#events]:find('relief=0.200',1,true))
        s.v,s.l,s.r,s.cut,s.load=1,1,1,0,.32
        assert(run(.5)<0 and s.held,'never resumed grade')
        write('D9 v8 pinned replay, float and level passed',hz,'Hz')
        for _,case in ipairs({{}, {travel=-1}, {steering=1}, {brake=1},
                {l=-.5},{l=0,r=0},{load=.5},{fail=true}}) do
            start(hz)
            s.v,s.l,s.r,s.err,s.load=-.22,.65,.1,-1.22,1
            s.grid={-.16,.08,.04,0,0,0,0,0,0}
            for key,value in pairs(case) do s[key]=value end
            local lift=run(.5)
            if next(case) then assert(lift<=0,'false rollback relief')
            else assert(lift>.2,'missed uphill rollback') end
        end
        -- Slow changes in chassis pitch impose a moving height target.
        -- Use the trunnion arc, including 100 ms hydraulic response time.
        start(hz)
        local delayed,moving={},0
        local function knife(a)
            local t=math.rad(a)
            return 3.90*math.sin(t)+.19*(math.cos(t)-1)
        end
        for i=1,16*hz do
            s.err=.19*math.sin(i*dt*1.1)-knife(s.lift_pin)
            tick()
            delayed[i]=cmd.hoist
            s.lift_pin=s.lift_pin+(delayed[i-math.floor(.10*hz)] or 0)*11*dt
            if i>2*hz then moving=math.max(moving,math.abs(s.err)) end
        end
        write('D9 moving grade, worst absolute error (m)',moving,hz,'Hz')
        assert(moving<.04)
        for _,load in ipairs({.4,.98}) do
            start(hz)
            s.grid={-.12,-.12,-.12,0,0,0,0,0,0}
            s.v,s.l,s.r,s.load,s.cut=1,1,1,load,1600
            run(.2)
            s.v=.60
            tick()
            if load>.9 then assert(cmd.hoist>.15,'late relief during a collapsing push')
            else assert(cmd.hoist<=.01,'unloaded slowdown raised the blade') end
        end
        start(hz)
        s.v,s.l,s.r,s.load=.56,1.2,1.16,.97
        s.grid={.02,.13,.18,0,0,0,0,0,0}
        assert(run(.3)>0 and events[1]:find('spin=1'),'spin depends on cut force')
        s.steering=.8
        assert(run(.1)==0,'turn did not cancel relief')
        start(hz)
        s.v,s.load,s.cut=.14,1,773
        s.grid={2.730,1.272,.141,0,0,0,0,0,0}
        assert(run(.6)==0 and events[1]:find('spin=1'),'lifted clear blade')
        s.held,s.lean,s.pitch,s.lift_pin=false,51.7,23.7,15.565
        assert(not run(2.2) and not cmd.roll)
        local log=events[#events]
        assert(#events==4 and #log<224 and log:find('mode=manual') and log:find('tracks=1.00,1.00'))
        assert(log:find('lean=51.7') and log:find('min=0.141') and not log:find('rip='))
        assert(log:find('lift=15.6') and log:find('cmd=?',1,true))
        assert(log:find('pitch=23.7',1,true))
        s['ball.rake']=-2
        tick()
        s['ball.rake']=0
        s.pitch=-30
        assert(not run(1.1) and events[#events]:find('pitch=-30.0',1,true))
        assert(pose:find('peak=rake:',1,true) and pose:find('rake=0.00',1,true))
        start(hz)
        s.v,s.load,s.cut,s.fail=.14,1,773,true
        assert(run(.4)>0 and events[1]:find("tracks=?",1,true),'stock fallback')
        s.lift=1
        tick()
        assert(not s.held and not cmd.hoist and events[#events]:find('mode=override'))
        start(hz)
        s.cut,s.v,s.load=150000,.6,.89
        s.l,s.r=1.25,1.25
        assert(run(.1)==0 and run(.35)>.2,'missed two-track slip')
        s.v,s.cut=1,0
        assert(run(.2)>0 and run(2)==0,'failed to recover')
        for _,case in ipairs({{travel=-1},{v=-.2},{steering=.6},{brake=1},
                {cut=0},{cut=0/0},{load=0/0},{v=0/0},{travel=0},{l=0,v=.7},{r=-1,v=.7}}) do
            start(hz)
            s.cut,s.v,s.load=147000,.16,.79
            for k,v in pairs(case) do s[k]=v end
            assert(run(.6)==0,'false relief')
        end
        start(hz)
        s.cut,s.v,s.load=205000,.15,.96
        s.grid={.15,.15,.15,0,0,0,0,0,0}
        assert(run(.6)==0,'clear blade lifted on force alone')
        s.grid[1]=-.1
        assert(run(.6)>0,'buried blade ignored')
        start(hz)
        s.v,s.load,s.cut,s.fail=0,.97,197000,true
        assert(run(.4)>.18,'stuck without belt sensor')
        s.brake=1
        assert(run(.1)==0)
        -- Grade 20 cm below a stalled edge. Keep the requested crossfall,
        -- cap rise, then settle to the original height. 100 ms valve lag.
        local worst=0
        for _,side in ipairs({-1,1})do
            start(hz)
            s.v,s.cut,s.load,s.err=.08,205000,.96,-.20
            local target=side*8
            local q,peak={},0
            for i=1,hz*13 do
                if i==hz*3 then s.v,s.cut=1,0 end
                s.cross=4.376*(math.sin(math.rad(s['ball.tilt']))-math.sin(math.rad(target)))
                tick()
                q[i]=cmd
                local delayed=q[i-math.floor(.1*hz)]
                if delayed then
                    s.lift_pin=s.lift_pin+11*delayed.hoist*dt
                    s.err=-.20-knife(s.lift_pin)
                    s['ball.tilt']=s['ball.tilt']+8.5*delayed.roll*dt
                end
                peak=math.max(peak,-s.err)
                if i>hz*12 then worst=math.max(worst,math.abs(s.err)+.5*math.abs(s.cross)) end
            end
            assert(peak>.25 and peak<.43 and worst<.01,peak)
            s['ball.tilt']=side*12.4
            s.cross=-side*.18
            tick()
            assert(cmd.roll==0 and cmd.hoist>0)
            s.cross=-s.cross
            tick()
            assert(cmd.roll*side<0)
        end
        for _,key in ipairs({'bank','lift'})do
            start(hz);s[key]=1;tick()
            assert(not s.held and not cmd.hoist and not cmd.roll)
        end
        start(hz);s.lock=false;s.bank=1;s.err=.1;tick()
        assert(s.held and not cmd.roll and cmd.hoist>0)
        start(hz);s.cross=0/0;tick();assert(not s.held and not cmd.hoist)
        start(hz);s.lift_pin=16;s.err=.1;tick();assert(cmd.hoist==0)
        start(hz);s.seat=false;tick();assert(not next(cmd))
        start(hz);s.power=false;tick();assert(not next(cmd))
        start(hz)
        s.square,s['ball.slew'],s.err,s.pump=true,12,.25,.98
        tick()
        assert(cmd.hoist>0 and not cmd.rotate)
        s.pump=.4
        tick()
        assert(cmd.rotate<0)
        -- The square command never changes blade height. Exercise the
        -- full joint travel with 100 ms delayed valves on both sides.
        for sign=-1,1,2 do
            start(hz)
            s.held,s.square=false,true
            s['ball.slew'],s['ball.tilt'],s['ball.rake']=14*sign,12.4*sign,-9*sign
            local q={}
            for i=1,hz*4 do
                tick()
                assert(not cmd.hoist)
                q[i]=cmd
                local c=q[i-math.floor(.10*hz)]
                if c then
                    s['ball.slew']=s['ball.slew']+(c.rotate or 0)*11*dt
                    s['ball.tilt']=s['ball.tilt']+(c.roll or 0)*8.5*dt
                    s['ball.rake']=s['ball.rake']+(c.rake or 0)*10*dt
                end
            end
            for _,joint in ipairs({'ball.slew','ball.tilt','ball.rake'}) do
                assert(math.abs(s[joint])<.12,s[joint])
            end
            assert(not next(cmd))
        end
        start(hz)
        s.square,s['ball.slew'],s['ball.tilt'],s.cross=true,11,7,-.15
        tick()
        assert(s.held and cmd.roll>0 and cmd.rotate<0)
        s.lock=false
        tick()
        assert(not cmd.roll and cmd.rotate<0,'tilt changed after unlocking')
        s.square=true
        tick()
        assert(not cmd.rotate and s.held)
        for _,key in ipairs({'angle','rakeInput','lift','bank'}) do
            start(hz)
            s.held,s.square,s['ball.slew']=false,true,10
            tick()
            assert(cmd.rotate<0)
            s[key]=1
            tick()
            assert(not next(cmd))
            s[key]=0
            tick()
            assert(not next(cmd))
        end
        write('D9 relief, manual takeover, blade square and delayed grade, worst settled corner error (m)',worst,hz,'Hz')
    end
end
