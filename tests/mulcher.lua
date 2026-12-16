-- Test controller requests against a rate-limited boom and a simulated
-- shaft following its command. No contact, timber or soil solver here.
math.clamp=function(v,a,b)return math.min(b,math.max(a,v))end
math.atan2=math.atan2 or math.atan
local write=print
local s,dt,rpm,ask,events,turns
print=function(msg)
    s.measured=assert(tonumber(msg:match('measured_rpm=([%d.-]+)')))
end
local function up(degrees)
    local a=math.rad(degrees)
    return {x=0,y=math.cos(a),z=math.sin(a)}
end
local drum={up=function()return up(s.rotor-s.angle)end}
local carrier={position=function()return {x=0,y=8,z=0}end}
local function centre()
    local a=math.rad(s.angle)
    return 1.2-.56*math.cos(a)+1.84*math.sin(a)
end
local head={
    up=function()return up(-s.angle)end,
    forward=function()return up(90-s.angle)end,
    position=function()return {x=0,y=8+centre(),z=s.badOrigin and 0 or 3.32}end,
    height=function()
        if s.failed then error('sensor unavailable') end
        if s.zero then return 8+centre() end
        return centre()-s.soil
    end
}
machine={
    body=function(n)return assert(({head=head,carrier=carrier,drum=drum})[n])end,
    axis=function(n)
        assert(n=='shaft.drive')
        return {set=function(_,p,w)
            assert(p>=-180 and p<180 and w>=0 and w<=960)
            local lead=(p-s.rotor+180)%360-180
            assert(lead>=-1e-6 and lead<=24.00001)
            if not s.pinned then
                local advance=math.min(lead,w*dt)
                s.rotor=(s.rotor+advance+180)%360-180
                turns=turns+advance/360
            end
            rpm=w/6
        end}
    end,
    ram=function(n)
        assert(n=='hoist')
        return {ask=function(_,v,k) assert(not ask and math.abs(v)<=1 and k==1);ask=v end,
                float=function()assert(not ask);ask='float'end}
    end,
    lever=function(n)return s[n] or 0 end, release=function(n)s[n]=0 end,
    pressed=function(n)local v=s[n];s[n]=false;return v==true end,
    joint=function(n) if n=='boom' then return s.angle end;assert(n=='shaft.flex');return s.rotor-s.angle end,
    occupied=function()return s.seat end, running=function()return s.running end,
    braking=function()return s.brake end, forward_speed=function()return s.v end,
    drive_load=function()return s.load end,toast=function(m)events[#events+1]=m end
}
local function reset(hz)
    dt,rpm,turns,events=1/hz,0,0,{}
    s={angle=0,rotor=0,v=1,travel=1,seat=true,running=true,load=.3,soil=0}
    dofile(arg[1])
end
local function run(t)
    for i=1,math.floor(t/dt+.5) do
        ask=nil
        step(dt)
        assert(ask)
        if ask~='float' then s.angle=math.clamp(s.angle+ask*dt*15,-7.5,30) end
    end
end
for _,hz in ipairs({30,60,120}) do
    reset(hz)
    run(2);assert(rpm==0 and s.angle==0)
    s.mulch=1
    run(4)
    assert(rpm>=119.99 and turns>6 and math.abs(centre()-.495)<.013)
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
    -- Resistance with a brake, no power or reverse cannot trigger rescue.
    s.v=0;s.pinned=true;s.brake=true;run(1)
    local stopped=turns
    assert(math.abs(rpm-40)<1 and math.abs(centre()-.495)<.013)
    s.brake=false;s.travel=-1;run(1);assert(math.abs(centre()-.495)<.013)
    s.travel=1;run(1);assert(centre()>.59 and turns==stopped and math.abs(s.measured)<1 and rpm>0)
    s.pinned=false;s.v=1;run(5);assert(s.measured>=119.9 and turns>stopped+7 and rpm>=119.99 and math.abs(centre()-.495)<.013)
    s.v=0;s.load=.97;run(1);assert(centre()>.59)
    s.lift=-1;run(dt);assert(ask==-1 and s.mulch==0)
    s.lift=0;run(1);assert(rpm==0 and ask==0)
    for _,fault in ipairs({'zero','failed','badOrigin'}) do
        reset(hz);s.mulch=1;s[fault]=true;run(2)
        assert(math.abs(centre()-.495)<.013)
        s.angle=-7.5;run(dt);assert(ask>0)
        s.higher=true;run(2);assert(math.abs(centre()-.520)<.013)
        s.lift=1;run(dt);assert(ask==1 and s.mulch==0)
    end
    -- Flower Hill started raised. The old readback passed 30 degrees
    -- at a drum angle of about 48 degrees and never restarted.
    reset(hz);s.angle=24.1;s.rotor=48.3;s.mulch=1;s.badOrigin=true
    run(5)
    assert(turns>8 and s.measured>=119.9 and math.abs(centre()-.495)<.013)
    for _,field in ipairs({'seat','running'}) do
        reset(hz);s.mulch=1;run(2)
        s[field]=false;run(1);assert(ask==0 and rpm==0 and s.mulch==0)
        s[field]=true;run(1);assert(rpm==0)
    end
    write('M800 shaft, terrain, load relief, release and fallback passed',hz,'Hz. Peak height error (m)',worst)
end
