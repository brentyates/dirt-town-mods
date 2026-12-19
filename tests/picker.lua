math.clamp=function(v,a,b)return math.min(b,math.max(a,v))end
math.atan2=math.atan2 or math.atan
local write=print
local s,dt,ask,toasts,released
local rates={hoist=13,tip=26,shoulder=62,elbow=95}
local pins={hoist='lift_pin',tip='curl_pin',shoulder='shoulder',elbow='elbow'}
local limits={lift_pin={-6,52},curl_pin={-100,28},shoulder={-60,95},elbow={-80,78}}
local function origin()
    local a,b=math.rad(s.lift_pin),math.rad(s.lift_pin+s.curl_pin)
    return {x=0,y=2.05+3.97*math.sin(a)-1.43*math.cos(a)+1.73*math.sin(b)-.48*math.cos(b),
        z=-1.35+3.97*math.cos(a)+1.43*math.sin(a)+1.73*math.cos(b)+.48*math.sin(b)}
end
local function rake()
    local p=.2260044270568563+math.rad(s.shoulder)
    local q=p-1.6859147505655399-.2260044270568563+math.rad(s.elbow)
    return 3.02+1.65*math.cos(p)+1.55*math.cos(q),1.62+1.65*math.sin(p)+1.55*math.sin(q)
end
print=function(text)
    s.cycles=assert(tonumber(text:match('cycles=(%d+)')))
    s.relief=assert(tonumber(text:match('relief=([%d.]+)')))
end
local box={position=function()
        if s.nopose then error('missing pose') end
        return origin()
    end,
    forward=function()
        local b=math.rad(s.lift_pin+s.curl_pin)
        return {x=0,y=math.sin(b),z=math.cos(b)}
    end,
    height=function()if s.noheight then error('unavailable') end return origin().y-s.soil end,
    contacts=function()
        if s.nocontacts then error('unavailable') end
        return s.rows
    end}
machine={
    body=function(n)return assert(({box=box,carrier={position=function()return{x=0,y=0,z=0}end}})[n])end,
    ram=function(n)
        assert(rates[n])
        return {ask=function(_,v,k)
            assert(v==v and math.abs(v)<=1.000001 and k==1 and ask[n]==nil)
            ask[n]=v
        end}
    end,
    lever=function(n)return s[n] or 0 end,
    release=function(n)released[n]=true;s[n]=0 end,
    pressed=function(n)local v=s[n];s[n]=nil;return v==true end,
    joint=function(n)if s.badjoint then return 0/0 end return assert(s[n])end,
    occupied=function()return s.seat end,running=function()return s.engine end,
    braking=function()return false end,forward_speed=function()return s.v end,
    toast=function(text)toasts[#toasts+1]=text end
}
local function reset(hz)
    dt,toasts,released=1/hz,{},{}
    s={lift_pin=0,curl_pin=0,shoulder=0,elbow=0,v=0,travel=0,seat=true,engine=true,soil=0,rows={},cycles=0,relief=0}
    dofile(arg[1])
end
local function tick()
    ask={}
    step(dt)
    for n,pin in pairs(pins) do
        assert(ask[n],n)
        local a,lo,hi=s[pin],limits[pin][1],limits[pin][2]
        if a>=hi-.001 then assert(ask[n]<=.002,n) end
        if a<=lo+.001 then assert(ask[n]>=-.002,n) end
        s[pin]=math.clamp(a+ask[n]*rates[n]*dt,lo,hi)
    end
end
local function run(t,watch)
    for _=1,math.floor(t/dt+.5) do tick() if watch then watch() end end
end
local function rock(ahead,against,owner)
    local p,f=origin(),box.forward()
    s.rows={{body='box',against=against or 'rock',machine=owner,force=9000,
        at={x=0,y=p.y+f.y*ahead,z=p.z+f.z*ahead}}}
end
local function said(text)
    local count=0
    for _,t in ipairs(toasts) do if t:find(text,1,true) then count=count+1 end end
    return count
end
local function still()
    for n in pairs(pins) do assert(math.abs(ask[n])<.001,n) end
end
local function auto()
    s.pick,s.travel=1,1
    run(3)
    s.v=.88
end

for _,hz in ipairs{30,60,120} do
    reset(hz)
    run(3)
    assert(math.abs(s.lift_pin)<.01 and math.abs(s.curl_pin)<.3)

    reset(hz)
    s.lift_pin=14
    auto()
    run(2)
    local height,pose=origin().y,s.lift_pin+s.curl_pin
    assert(math.abs(height-.03)<.025,height)
    assert(pose<-5 and pose>-9,pose)
    local z,y=rake()
    assert(math.abs(z-5.10)<.12 and math.abs(y-1.80)<.12)
    run(6)
    assert(s.cycles==0)
    for _,bad in ipairs{'ground','soil','tree','wood'} do rock(.7,bad) run(3) end
    rock(.7,'rock',4)
    run(3)
    rock(-.8)
    run(3)
    assert(s.cycles==0)
    local low,near=9,9
    rock(.3)
    run(1,function()local z,y=rake() low=math.min(low,y) near=math.min(near,z)end)
    s.rows={}
    run(7,function()local z,y=rake() low=math.min(low,y) near=math.min(near,z)end)
    assert(s.cycles==1,s.cycles)
    assert(low<.40 and near<3.65,low..' '..near)

    s.soil=.25
    run(3)
    assert(math.abs(origin().y-.28)<.03)
    s.soil=0

    for i=1,9 do s.deeper=true tick() tick() end
    assert(said('Comb depth 35 cm')>=1 and said('40 cm')==0)
    for i=1,12 do s.shallower=true tick() tick() end
    assert(said('Comb depth 5 cm')>=1 and said('depth 0 cm')==0)

    reset(hz)
    auto()
    run(3) -- Let the stationary start relief unwind at travel speed.
    rock(.78)
    run(1.6)
    assert(s.lift_pin+s.curl_pin < -13,'tips did not get under the rock')
    s.shallower=true
    run(2)
    assert(s.lift_pin+s.curl_pin > -6,'depth key did not override automatic bite')

    reset(hz)
    auto()
    rock(.7)
    s.v=0
    run(6)
    assert(said('too big')==1 and s.relief>.2)
    assert(origin().y>.2)
    s.v,s.rows=.88,{}
    run(6)
    assert(s.relief<.02 and origin().y<.06)

    reset(hz)
    auto()
    s.rows={}
    s.v=0
    run(6)
    assert(said('Comb is stuck')==1)

    reset(hz)
    auto()
    rock(.2)
    run(30)
    assert(s.cycles>=4 and said('Hopper is full')==1,s.cycles)

    reset(hz)
    auto()
    s.nocontacts=true
    run(16)
    assert(s.cycles>=2,s.cycles)

    reset(hz)
    s.noheight=true
    auto()
    run(6)
    assert(math.abs(origin().y-.03)<.025)

    for _,lever in ipairs{'lift','curl'} do
        reset(hz)
        auto()
        s[lever]=.5
        tick()
        assert(released.pick and s.pick==0)
        assert(ask[lever=='lift' and 'hoist' or 'tip']==.5)
    end

    reset(hz)
    auto()
    s.pick=0
    s.lift=1
    run(6,function()
        if s.lift_pin>6 and s.lift_pin<50 then
            assert(math.abs(s.lift_pin+s.curl_pin-14)<8,s.lift_pin+s.curl_pin)
        end
    end)
    assert(s.lift_pin>51.9 and origin().y>3.9)
    local z,y=rake()
    assert(y<1,y)
    s.lift,s.curl=0,-1
    run(6)
    assert(s.lift_pin+s.curl_pin<=-45)
    z,y=rake()
    assert(y>1.5,y)

    -- Stopping late in a pull must not open the rake for a second pass.
    for _,time in ipairs({1.8,2.1,2.3}) do
        reset(hz)
        auto()
        run(2)
        rock(.2)
        run(time)
        local z,y=rake()
        assert(z<4.35 and y<.65)
        s.rows,s.pick,s.lift={},0,1
        run(2,function()
            local reach,height=rake()
            assert(reach<4.4 and height<.75,'lost the load while lifting')
        end)
        s.lift,s.curl=0,-1
        tick()
        assert(ask.tip<0 and (ask.shoulder>0 or ask.elbow>0),'dump did not open rake')
        run(2)
        assert(select(2,rake())>1.5)
    end

    -- On seat changes keep the actual curl and rake rather than resuming
    -- an old closing timer or levelling a tipped load without input.
    reset(hz)
    auto()
    s.pick=0
    run(.2)
    s.seat=false
    tick()
    s.seat,s.lift_pin,s.curl_pin,s.shoulder,s.elbow=true,22,-38,19,-12
    run(1,still)
    s.pick,s.nopose=1,true
    run(5)
    assert(math.abs(origin().y-.03)<.025,'lost the arm-angle fallback')

    reset(hz)
    local before={rake()}
    s.rake=1
    run(1.5)
    local after={rake()}
    assert(math.abs(after[1]-before[1])+math.abs(after[2]-before[2])>.3)

    reset(hz)
    auto()
    s.seat=false
    tick()
    assert(released.pick)
    still()
    s.seat,s.engine,s.pick=true,false,1
    tick()
    still()
    s.engine,s.badjoint=true,true
    ask={}
    step(dt)
    still()
    for _,bad in ipairs{0,-1,.5,0/0,1/0} do
        ask={}
        step(bad)
        still()
    end
end
write('R30 comb depth, rock trigger, rake cycle, stall relief, full hopper, missing sensors, self-levelling lift, dump and takeover passed')
