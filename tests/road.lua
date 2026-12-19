-- Run both shipped controllers with measured world positions and independent
-- height/contact inputs. No engine physics or real wheel-slip signal here.
local model,file=arg[1],arg[2]
local scraper=model=="PS14"
local name=scraper and "bowl" or "board"
local scout=scraper and "bridge" or "drawbar"
local half=scraper and 1.5 or 2.135
local up=scraper and .48 or .14
local front=scraper and 0 or .405
local write=print
print=function() end
math.clamp=function(n,a,b) return math.min(b,math.max(n,a)) end
local s,cmd,dt
local function vec(x,y,z) return {x=x,y=y,z=z} end
local function body(part)
    assert(part==name or part==scout)
    local ahead=part==scout
    return {
        position=function()
            if ahead then return vec(s.side,11,s.z+s.range) end
            return vec(0,10-up+s.slope*s.z,s.z-front)
        end,
        up=function() return vec(0,1,0) end,
        forward=function() return vec(0,0,1) end,
        height=function(self)
            local y=self:position().y
            if ahead and s.fault then return y end
            return y-(10+self:position().z*s.slope+(ahead and s.nextHeight or s.depth))
        end,
        contacts=function()
            if s.failHits then error('no contact data') end
            if not s.hit then return {} end
            return {{body=name,against=s.material,at=vec(s.hit*half*.87,10,s.z+s.offset),force=s.rowForce or 23000}}
        end
    }
end
local grade={
    error=function() return s.err or 0 end,cross_error=function() return 0 end,
    locked=function() return s.locked end,engaged=function() return s.on end,
    let_go=function() s.on=false end
}
machine={
    body=body,grade=function() return grade end,
    forward_speed=function() return s.speed end,cut_force=function() return s.force end,
    drive_load=function() return s.drive end,lever=function(n)
        if n=="speed" then return s.rangeShare end
        if n:sub(1,3)=="pf_" then
            if nativeLever then return nativeLever(n) end
            if not s.grid then error("no loader") end
            if n=="pf_live" or n=="pf_seat" then return 23 end
            if n=="pf_foot" then return s.travel end
            local i=n:match("^pf_map([1-9])$")
            if i then return s.grid[tonumber(i)] end
            local steer=n:match("^pf_sw(%d%d)$")
            if steer then cmd.steerStep=tonumber(steer) return cmd.steerStep end
            local cap=n:match("^pf_go(%d%d)$")
            assert(cap and tonumber(cap)<=20)
            cmd.cap=tonumber(cap)/20
            return tonumber(cap)
        end
        return s[n] or 0
    end,
    running=function() return true end,occupied=function() return true end,
    braking=function() return s.stopping end,
    joint=function(n) return s[n] or 0 end,
    ram=function(n) return {ask=function(_,v)
        assert(not cmd[n] and math.abs(v)<=1)
        cmd[n]=v
    end} end
}
local function start()
    s={on=true,locked=true,drive=.5,force=0,speed=1.2,travel=1,z=0,slope=0,range=.72,
       side=0,gate=36,push=0,depth=0,nextHeight=0,offset=0,material='ground',stopping=false}
    dofile(file)
end
local function run(t)
    for i=1,math.max(1,math.floor(t/dt+.5)) do
        cmd={}
        if nativeAdvance then
            cmd.pedal,cmd.turn=nativeAdvance(s.mode or 0,s.travel,s.steer or 0,s.stopping and 1 or 0)
        end
        s.z=s.z+dt*s.speed
        step(dt)
        if scraper then
            s.haul=math.clamp((s.haul or 0)+(cmd.convey or 0)*1.65*dt,0,1.15)
            s.drop=math.clamp((s.drop or 0)+(cmd.plunge or 0)*1.25*dt,0,.65)
        end
    end
    if scraper then return -(cmd.height or 0) end
    return cmd.raise
end
if not nativeAdvance then
    for _,hz in ipairs({30,60,120}) do
        dt=1/hz
        -- One embedded outer corner can be the only loaded part of
        -- the tool. Ignore sideways rubbing and non-soil impacts.
        for _,side in ipairs({-1,1}) do
            start()
            s.hit,s.err,s.speed,s.drive=side,-.127,.04,.98
            s.rowForce=vec(24000,0,0)
            assert(run(.6)<0,'lateral scrape lifted the tool')
            s.rowForce=vec(0,4000,-4000)
            s.material='wood'
            assert(run(.6)<0,'wood triggered soil relief')
            s.material='ground'
            assert(run(dt)>=0,'drove into a loaded corner')
            assert(run(.6)>0,'failed to lift on vector contact')
        end
        -- Quantised wheel motion alternates flat and falling readings.
        start()
        s.drive,s.force=.97,24000
        for i=1,hz do
            s.speed=1.2+(i%2)*.01
            assert(run(dt)<=.01,'speed jitter triggered relief')
        end
        for i=1,math.floor(.24*hz) do
            if i%2==1 then s.speed=s.speed-2*dt end
            run(dt)
        end
        assert((scraper and -cmd.height or cmd.raise)>.01,'missed stepped deceleration')
        for _,force in ipairs({6000,43320}) do
            for _,grid in ipairs({false,true}) do
                start()
                s.err,s.speed,s.force,s.drive=-.127,.04,force,1
                if grid then s.grid={-.02,0,0,0,0,0,0,0,0} end
                assert(run(dt)>=0,'dug deeper on first loaded tick')
                assert(run(.55)>0,'no confirmed rescue')
            end
        end
        start()
        s.err,s.speed,s.force,s.drive=-.127,.04,43320,1
        s.grid={.12,.12,.12,0,0,0,0,0,0}
        assert(run(.6)<0,'clear edge held aloft')
        s.grid=nil
        s.force=1200
        assert(run(dt)<0,'light touch prevented cut')
    end
end
if nativeAdvance then
    for _,hz in ipairs({30,60,120}) do
        dt=1/hz
        start()
        s.rangeShare=.1
        s.speed=1.4
        run(.1)
        assert(cmd.pedal==0,'native limiter missed range 1')
        s.steer=1
        run(dt)
        if scraper then assert(cmd.turn==1)
        else assert(cmd.turn>.28 and cmd.turn<.5) end
        run(.20)
        assert(cmd.turn==1)
        s.steer=0
        run(dt)
        assert(cmd.turn==0)
        s.rangeShare=.2
        run(.1)
        assert(cmd.pedal==1,'range 2 lost pull')
        s.speed=2.5
        run(.1)
        assert(cmd.pedal==0,'native limiter missed range 2')
        s.travel=-1
        run(dt)
        assert(cmd.pedal==-1,'native limiter suppressed reverse')
        s.rangeShare,s.travel=1,1
        run(.5)
        assert(cmd.pedal==1)
        if scraper then
            s.mode,s.force=1,65000
            run(1.2)
            s.mode,s.force=2,0
            run(.3)
            assert(cmd.unload and cmd.unload>0,'native profile missed hollow')
        else
            s.mode=3
            assert(run(.3)>0 and cmd.roll>0,'native profile missed left')
            s.mode=0
            run(.6)
            s.mode=4
            assert(run(.3)>0 and cmd.roll<0,'native profile missed right')
        end
        write(model,'native to packaged controller link passed',hz,'Hz')
    end
    return
end
for _,hz in ipairs({30,60,120}) do
    dt=1/hz
    -- Replay the v8 D9 gap change against both wheeled machines. run()
    -- reports lift as positive even on the inverted scraper trunnion.
    for _,delay in ipairs({.55,1.5}) do
        start()
        s.err,s.speed,s.force,s.drive=-.316,.01,77385,1
        assert(run(delay)>0,'no pinned lift')
        s.err=-.538
        for i=1,math.ceil(.3*hz) do
            assert(run(dt)>=0,'lowered into a changing target while pinned')
        end
        s.force,s.speed,s.drive=0,1.2,.3
        assert(run(8)<0,'failed to return to grade after recovery')
    end
    write(model,'early and late pinned grade changes passed',hz,'Hz')
    start()
    assert(run(1)==0)
    s.nextHeight=.25
    assert(run(.3)>.05,'no ridge anticipation')
    s.nextHeight=0
    assert(run(.7)==0,'failed to settle after ridge')
    for _,case in ipairs({{side=.7},{range=-.8},{range=0},{fault=true}}) do
        start()
        s.nextHeight=.4
        for k,v in pairs(case) do s[k]=v end
        assert(run(1)==0,'invalid preview lifted the edge')
    end
    for _,slope in ipairs({-.14,.14}) do
        start()
        s.slope=slope
        for i=1,2*hz do assert(run(dt)==0,'false lift on finished slope') end
    end
    -- First pass, without a separated point. Predict a growing departure,
    -- leave an already finished slope alone and reject stale reverse data.
    start()
    s.range=0
    run(.6)
    for i=1,math.floor(.42*hz) do
        s.depth=.24*i*dt
        run(dt)
    end
    assert((scraper and -cmd.height or cmd.raise)>.01,'missed developing ridge')
    start()
    s.range=0
    s.speed,s.travel=-1,-1
    s.depth=.3
    run(2)
    s.depth,s.speed,s.travel=0,0,0
    run(25)
    s.speed,s.travel=1,1
    assert(run(1)==0,'expired preview used')
    -- Back across a ridge, then return over its actual coordinates.
    start()
    s.z,s.speed,s.travel,s.range=3+front,-1,-1,0
    s.depth=.32
    run(1.4)
    s.depth=0
    run(1.6+front)
    s.stopping,s.speed=true,0
    assert(run(.3)==0)
    s.stopping=false
    s.speed,s.travel=1,1
    assert(run(.65)==0)
    assert(run(.75)>.04,'no preview on retraced pass')
    s.on=false
    run(dt)
    s.on=true
    assert(run(.75)==0,'stale trail after takeover')
    -- A loaded deceleration should relieve earlier than a steady cut.
    start()
    s.drive,s.force=.95,36000
    assert(run(.5)==0)
    for i=1,math.floor(.19*hz) do
        s.speed=s.speed-dt
        run(dt)
    end
    assert((scraper and -cmd.height or cmd.raise)>.01,'missed loss of progress')
    s.stopping=true
    assert(run(dt)==0,'brake must release relief')
    start()
    s.nextHeight=-.2
    run(2)
    assert(not cmd.unload,'empty load pushed')
    if scraper then
        for _,side in ipairs({1,-1}) do
            start()
            s.grid={.10,.10,.10,0,0,0,0,0,0}
            s.grid[side==1 and 1 or 3]=-.08
            s.hit,s.force=-side,40000
            run(.25)
            assert(not cmd.plunge,'wrong end started elevator')
            s.hit=side
            run(.25)
            assert(cmd.plunge==1 and not cmd.unload,'one-sided cut missed')
            run(1)
            s.hit,s.force=nil,0
            s.grid[1],s.grid[3]=.10,.10
            run(.4)
            assert(not cmd.unload,'partial cut counted at full width')
        end
        start()
        s.depth,s.force,s.nextHeight=.08,60000,0
        run(1.2)
        s.depth,s.force,s.gate=0,0,5
        run(1.5)
        assert(cmd.open==-1)
        s.nextHeight=-.10
        run(.25)
        assert(cmd.open==1 and not cmd.unload,'preview should only prepare apron')
        s.gate,s.depth=36,-.10
        run(.09)
        assert(cmd.unload and cmd.unload>0,'delayed confirmed hollow')
        s.hit,s.force=1,20000
        run(.1)
        assert((cmd.unload or 0)<=0,'shoulder cut must interrupt fill')
        s.material='tree'
        run(.1)
        assert(cmd.unload>0,'tree counted as ground')
        s.hit,s.force,s.push=nil,0,1.7
        s.nextHeight=-.02
        run(.2)
        local taper=cmd.unload
        s.nextHeight=-.20
        run(.2)
        assert(cmd.unload>taper,'feed did not track predicted depression')
    else
        for _,side in ipairs({-1,1}) do
            start()
            s.hit,s.force=side,25000
            assert(run(.4)>0 and cmd.roll*side>0,'incorrect end relief')
            s.hit=nil
            assert(run(.7)==0 and cmd.roll==0,'tip relief did not clear')
        end
        for _,case in ipairs({{locked=false},{material="wood"},{offset=-.8},{failHits=true}}) do
            start()
            s.hit,s.force=1,25000
            for k,v in pairs(case) do s[k]=v end
            assert(run(.45)==0 and cmd.roll==0,'false contact relief')
        end
    end
    s.lift=1
    run(dt)
    assert(not s.on,'manual takeover failed')
    -- Native extension, independent from the script body-height readings.
    start()
    s.grid={0,0,0,0,0,0,0,0,0}
    s.rangeShare=.10
    s.on=false
    s.speed=.2
    run(dt)
    assert(not cmd.cap,'lost pull at launch')
    assert((cmd.steerStep~=nil)==(not scraper))
    s.speed=1
    run(dt)
    assert(cmd.cap>.25 and cmd.cap<.45)
    s.speed=1.5
    run(dt)
    assert(cmd.cap==0,'range 1 missed')
    s.rangeShare=.20
    run(dt)
    assert(not cmd.cap,'range 2 too slow')
    s.speed=2.4
    run(dt)
    assert(cmd.cap==0,'range 2 missed')
    s.rangeShare=1
    run(dt)
    assert(not cmd.cap and not cmd.steerStep,'range 3 limited')
    s.rangeShare=.1
    s.travel=-1
    run(dt)
    assert(not cmd.cap,'reverse limited')
    s.travel=1
    s.stopping=true
    run(dt)
    assert(not cmd.cap,'brake interference')
    s.stopping=false
    s.on=true
    s.speed=1.6
    assert(run(.6)==0)
    if scraper then
        s.force=65000
        s.grid={-.08,-.08,-.08,0,0,0,0,0,0}
        run(1.5)
        s.force=0
        s.grid={0,.12,0,0,0,0,0,0,0}
        run(.5)
        assert(not cmd.unload,'ejected into one rut')
        s.grid={.11,.12,.11,0,0,0,0,0,0}
        run(.35)
        assert(cmd.unload and cmd.unload>0,'missed broad native hollow')
        s.push=1.8
        s.grid[7],s.grid[8],s.grid[9]=.25,.25,.25
        run(.4)
        local taper=cmd.unload
        s.grid[7],s.grid[8],s.grid[9]=0,0,0
        run(.4)
        assert(cmd.unload>taper,'overfill behind blade ignored')
        s.grid[1]=-.1
        run(.12)
        assert(not cmd.unload or cmd.unload<=0,'buried end fed')
    else
        for _,side in ipairs({1,-1}) do
            s.grid[side==1 and 4 or 6]=.30
            assert(run(.3)>0 and cmd.roll*side>0,'front grid corner missed')
            s.grid[4],s.grid[6]=0,0
            assert(run(.6)==0 and cmd.roll==0)
        end
    end
    start()
    s.grid={0,0,0,.32,.32,.32,0,0,0}
    assert(run(.8)>.01,'front grid ridge missed')
    s.grid[9]=0/0
    assert(run(.7)==0,'incomplete grid did not fall back')
    s.grid=nil
    assert(run(.6)==0 and not cmd.cap,'missing extension')
    write(model,'nine-point profile and 1/2/3 throttle checks passed',hz,'Hz')
    write(model,'terrain preview, edge contacts, relief and takeover passed',hz,'Hz')
end
-- Raise and lower on a moving design line with tilt lock disabled.
-- Keep crossfall manual. Delay the elevation valve by 100 ms.
if not nativeAdvance and not scraper then
    for _,hz in ipairs({30,60,120}) do
        dt=1/hz
        start()
        s.locked=false
        local angle,sum,count,queue=0,0,0,{}
        for i=1,10*hz do
            local h=math.rad(angle)
            local lift=.9*(1-math.cos(h))+2.675*math.sin(h)
            s["ball.elevation"]=angle
            s.err=.075*math.sin(i*dt*1.55)-lift
            queue[i]=run(dt)
            assert(s.on and cmd.roll==0)
            angle=angle+5*dt*(queue[i-math.floor(.10*hz)] or 0)
            if i>hz then sum,count=sum+s.err^2,count+1 end
        end
        local rms=math.sqrt(sum/count)
        write("G14 height only",hz,"Hz RMS m",rms)
        assert(rms<.02)
    end
end
