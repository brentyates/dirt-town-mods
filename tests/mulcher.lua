-- Rate-limited boom and inertial shaft. A pinned shaft cannot follow
-- commands. Synthetic contacts only exercise the sensor.
math.clamp=function(v,a,b)return math.min(b,math.max(a,v))end
local write=print
local s,dt,drive,ask,events
local inertia=1890*(.374^2+.374^2)/3
local accel=math.deg(48000/inertia)
print=function(msg)
    s.trace=msg
    s.measured=assert(tonumber(msg:match('measured_rpm=([%d.-]+)')))
    if msg:find('jam=true') then s.jams=s.jams+1 end
end
local carrier={position=function()return {x=0,y=8,z=0}end}
local drum={contacts=function()
    s.reads=s.reads+1
    if s.missing then error('no contact list') end
    return s.rows
end}
local function centre()
    local a=math.rad(s.angle)
    return 1.2-.56*math.cos(a)+1.84*math.sin(a)
end
local head={
    position=function()return {x=0,y=8+centre(),z=s.badOrigin and 0 or 3.32}end,
    height=function()
        if s.failed then error('sensor unavailable') end
        if s.zero then return 8+centre() end
        return centre()-s.soil
    end
}
machine={
    body=function(n)return assert(({head=head,carrier=carrier,drum=drum})[n])end,
    ram=function(n)
        assert(n=='hoist' or n=='coupling')
        return {ask=function(_,v,k)
            assert(math.abs(v)<=1 and k==1)
            if n=='hoist' then assert(ask==nil);ask=v
            else assert(drive==nil);drive=v end
        end}
    end,
    lever=function(n)return s[n] or 0 end, release=function(n)s[n]=0 end,
    pressed=function(n)local v=s[n];s[n]=false;return v==true end,
    joint=function(n) if n=='boom' then return s.angle end;assert(n=='shaft.flex');return s.rotor end,
    occupied=function()return s.seat end, running=function()return s.running end,
    braking=function()return s.brake end, forward_speed=function()return s.v end,
    track_speed=function()return s.left,s.right end,
    drive_load=function()return s.load end,toast=function(m)events[#events+1]=m end
}
local function reset(hz)
    dt,events=1/hz,{}
    s={angle=0,rotor=0,v=1,travel=1,seat=true,running=true,load=.3,soil=0,
       velocity=0,reversals=0,jams=0,last=0,reads=0}
    dofile(arg[1])
end
local function run(t)
    for i=1,math.floor(t/dt+.5) do
        ask,drive=nil,nil
        step(dt)
        assert(ask~=nil and drive~=nil)
        s.angle=math.clamp(s.angle+ask*dt*15,-7.5,30)
        if drive*s.last<0 then s.reversals=s.reversals+1 end
        s.last=drive
        if s.pinned then
            s.velocity=0
            s.rotor=s.pinned+(s.shake and (-1)^i*2 or 0)
        else
            s.velocity=s.velocity+math.clamp(330*drive-s.velocity,-accel*dt,accel*dt)
            s.rotor=s.rotor+dt*s.velocity
            assert(math.abs(s.rotor)<170,'struck shaft stop')
        end
    end
end
for _,hz in ipairs({30,60,120}) do
    reset(hz)
    run(2);assert(drive==0 and s.angle==0 and s.reads==0)
    s.mulch=1
    run(4)
    assert(s.reversals>=4 and s.jams==0 and math.abs(centre()-.495)<.013)
    local worst=0
    for i=1,hz*6 do
        s.soil=.08*math.sin(i*dt*math.pi/3)
        run(dt)
        worst=math.max(worst,math.abs(centre()-s.soil-.495))
    end
    assert(worst<.04)
    local before=s.angle
    s.higher=true;run(2);assert(s.angle>before and #events==1)
    s.lower=true;run(2);assert(math.abs(centre()-.495)<.013 and #events==2)
    -- High track load on the brake or in reverse should not cause a lift.
    s.v=0;s.load=.97;s.brake=true;run(1)
    assert(math.abs(centre()-.495)<.013)
    s.brake=false;s.travel=-1;run(1);assert(math.abs(centre()-.495)<.013)
    s.travel=1;run(1);assert(centre()>.59)
    s.lift=-1;run(dt);assert(ask==-1 and s.mulch==0 and drive==0)
    s.lift=0;run(1);assert(drive==0 and ask==0)
    reset(hz)
    s.mulch=1
    run(3)
    local start=s.angle
    s.v,s.left,s.right=.005,.11,.12
    for i=1,hz do
        s.rows=(i-1)%(hz/10)>=hz/15 and {} or {{body="drum",against="wood",force=18000}}
        run(dt)
    end
    assert(s.angle>start+2 and s.angle<=start+3.2,'interrupted timber hits jammed the carrier')
    s.rows,s.v={},1
    run(3)
    assert(math.abs(s.angle-start)<.6)
    for _,kind in ipairs({"tree","wood"}) do
        reset(hz)
        s.mulch=1
        run(3)
        local entry=s.angle
        s.v,s.load,s.steering=.005,.01,1
        s.rows={{body="drum",against=kind,force=43320}}
        run(1)
        assert(s.angle<=entry+.1)
        s.steering=0
        if kind=="wood" then
            s.left,s.right=.11,.12
            s.rows[1].force={x=0,y=5000,z=-25000}
        end
        run(.3)
        assert(ask>=0 and (kind~="wood" or s.angle>entry))
        run(1.7)
        assert(s.angle>entry+2 and s.angle<entry+3.2)
        s.load=.95
        run(3)
        assert(s.angle<=entry+5.1 and s.jams==0)
        s.load,s.v,s.rows=.1,1,{}
        run(3)
        assert(math.abs(s.angle-entry)<.6)
    end
    reset(hz)
    s.mulch=1;run(3)
    local bank=s.angle
    s.v,s.load,s.travel,s.steering=0,.1,.94,.32
    run(.96);assert(s.angle>bank+3 and s.angle<bank+5.2)
    run(2);assert(s.angle>bank+9 and s.angle<bank+10.2)
    s.v=1;run(3);assert(math.abs(s.angle-bank)<.6)
    -- Replay a raised outside shoe, a bank ahead and a hole under the
    -- drum. All channels must be live. Override always releases the cutter.
    reset(hz)
    s.mulch,s.badOrigin,s.pf_m800=1,true,13
    s.pf_mtip,s.pf_mski,s.pf_mfwd=.045,-.11,.045
    run(dt);assert(ask==1 and s.trace:find("skid="))
    s.pf_mski,s.pf_mfwd=.034,-.2
    run(dt);assert(ask==1)
    s.pf_mfwd,s.pf_mrol,s.angle=.045,-.34,-5
    run(dt);assert(ask==1,'cross slope used the bottom of the stroke')
    s.pf_mrol=.34;run(dt);assert(ask==1)
    s.pf_mrol,s.angle=0,0
    s.travel=-1;run(dt);assert(ask==0)
    s.travel,s.steering=0,.29;run(dt);assert(ask==1)
    s.travel,s.steering=0,1;run(dt);assert(ask==1)
    s.pf_mtip,s.pf_mski,s.pf_mfwd=.62,.54,.65
    s.steering=0;run(2);assert(centre()>.43)
    s.angle,s.pf_mski=14,0/0
    run(.15);assert(ask==0 and s.angle==14)
    run(3);assert(math.abs(centre()-.495)<.013)
    s.lift=-1;run(dt);assert(ask==-1 and drive==0 and s.mulch==0)
    reset(hz)
    s.mulch,s.pf_m800,s.travel,s.v=1,13,-.94,0
    s.pf_mtip,s.pf_mski,s.pf_mfwd=.045,.04,.05
    run(.95);assert(s.angle>3 and s.angle<5.2)
    run(2);assert(s.angle>9 and s.angle<10.2)
    reset(hz)
    s.angle,s.mulch,s.pinned=30,1,0
    run(.38);assert(s.jams>0 and ask>=0 and s.angle>26)
    -- Flower Hill v2. Repeatedly pinned at rest, no forward input.
    -- Even vigorous vibration around a fixed angle should unload the head.
    for _,shake in ipairs({false,true}) do
        reset(hz)
        s.v,s.travel,s.angle,s.mulch,s.badOrigin=0,0,-4.2,1,true
        s.pinned=0;s.shake=shake
        s.rows={{body="drum",against="wood",force=40000}}
        for i=1,math.floor(.23*hz+.5) do
            run(dt);assert(ask==0 and drive==1 and s.jams==0)
        end
        run(.22);assert(ask>0 and drive==-1 and s.jams==1)
        assert(s.trace:find("jam=true relief=true press=false sensor=rows"))
        s.rows={}
        run(.55);assert(s.reversals>=2 and centre()>.64)
        s.pinned=nil
        local count=s.reversals
        run(6)
        assert(s.reversals>=count+5 and math.abs(centre()-.495)<.013)
    end
    reset(hz);s.mulch=1;s.pinned=0
    run(4);assert(s.angle<=24.1)
    s.lift=1;run(dt);assert(ask==1 and drive==0 and s.mulch==0)
    -- At working height the extra push is short and specific to timber.
    for _,touch in ipairs({'rock','soil','failed','tree','wood'}) do
        reset(hz)
        s.angle=-4.6;s.mulch=1;s.missing=touch=='failed'
        s.rows={{body='drum',against=touch,force=5000}}
        local timber=touch=='tree' or touch=='wood'
        local seconds=0
        for i=1,hz do
            run(dt)
            if ask<0 then
                assert(drive>0 and ask==-.12 and timber)
                seconds=seconds+dt
            end
            assert(centre()>.475)
        end
        assert(seconds<=.18+dt and (seconds>0)==timber)
        if s.missing then assert(s.trace:find('sensor=unavailable')) end
    end
    -- Reject ambiguous contacts and retain brief, simultaneous hits.
    reset(hz)
    s.angle,s.mulch,s.rows=-4.6,1,{}
    run(.10);assert(ask==0)
    s.rows={{body='head',against='tree'},{body='carrier',against='wood'},
        {body='drum',against='ground',material='wood',force=95000},
        {body='drum',against='wood',machine='other'},false,{}}
    run(.10);assert(ask==0)
    s.brake=true
    s.rows[#s.rows+1]={body='drum',against='wood',force=5400}
    s.rows[#s.rows+1]={body='drum',against='wood',force=6800}
    s.rows[#s.rows+1]={body='drum',against='tree',force=0/0}
    run(dt)
    assert(ask==0 and s.trace:find('press=false sensor=rows tree_steps=1 wood_steps=1 peak_force=6800'))
    s.brake=false
    s.travel=-1;run(dt);assert(ask==0,'pressed into wood on reverse selection')
    s.travel,s.steering=1,1;run(dt);assert(ask==0,'pressed into wood while turning')
    s.steering=0;run(dt);assert(ask==-.12)
    s.rows={};run(dt);assert(ask==0,'stale wood pressure')
    local reads=s.reads
    s.lift=1;run(dt);assert(s.reads==reads and ask==1 and drive==0)
    s.lift,s.mulch=0,1;run(dt)
    assert(s.trace:find('tree_steps=0 wood_steps=0 peak_force=0'))
    for _,fault in ipairs({'zero','failed','badOrigin'}) do
        reset(hz);s.mulch=1;s[fault]=true;run(2)
        assert(math.abs(centre()-.495)<.013)
        s.angle=-7.5;run(dt);assert(ask>0)
        s.higher=true;run(2);assert(math.abs(centre()-.520)<.013)
        s.lift=1;run(dt);assert(ask==1 and s.mulch==0)
    end
    -- Loaded at an arbitrary position near either travel limit.
    for _,a in ipairs({-166,48.3,166}) do
        reset(hz);s.angle=24.1;s.rotor=a;s.mulch=1;s.badOrigin=true
        run(5)
        assert(s.reversals>=4 and s.jams==0 and math.abs(centre()-.495)<.013)
    end
    reset(hz);s.mulch=1;s.rotor=0/0;s.lift=-1;drive,ask=nil,nil
    step(dt);assert(s.mulch==0 and drive==0 and ask==-1)
    for _,field in ipairs({'seat','running'}) do
        reset(hz);s.mulch=1;run(2)
        s[field]=false;run(1);assert(ask==0 and drive==0 and s.mulch==0)
        s[field]=true;run(1);assert(drive==0)
    end
    write('M800 shaft, terrain, load relief, release and fallback passed',hz,'Hz. Peak height error (m)',worst)
end
