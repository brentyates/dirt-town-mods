math.clamp=function(v,a,b)return math.min(b,math.max(a,v))end
math.atan2=math.atan2 or math.atan
local write=print
local s,dt,ask
local rates={hoist=13,tip=26,shoulder=62,elbow=95}
local pins={hoist='lift_pin',tip='curl_pin',shoulder='shoulder',elbow='elbow'}
local limits={lift_pin={-6,52},curl_pin={-100,28},shoulder={-60,95},elbow={-80,78}}
local function rake()
    local p=.2260044270568563+math.rad(s.shoulder)
    local q=-1.6859147505655399+math.rad(s.shoulder+s.elbow)
    return 3.02+1.65*math.cos(p)+1.55*math.cos(q),1.62+1.65*math.sin(p)+1.55*math.sin(q)
end
print=function(text)assert(text:find('rakeY='))end
machine={
    ram=function(n)
        assert(rates[n])
        return {ask=function(_,v,k)
            assert(v==v and math.abs(v)<=1.000001 and k==1 and ask[n]==nil)
            ask[n]=v
        end}
    end,
    lever=function(n)assert(n=='lift' or n=='curl' or n=='rake') return s[n] or 0 end,
    joint=function(n)if s.badjoint then return 0/0 end return assert(s[n])end,
    occupied=function()return s.seat end,running=function()return s.engine end
}
local function reset(hz)
    dt=1/hz
    s={lift_pin=0,curl_pin=0,shoulder=0,elbow=0,seat=true,engine=true}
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
        if not s.blocked then s[pin]=math.clamp(a+ask[n]*rates[n]*dt,lo,hi) end
    end
end
local function run(t,watch)
    for _=1,math.floor(t/dt+.5) do tick() if watch then watch() end end
end
local function held()
    assert(ask.shoulder==0 and ask.elbow==0)
end
local function still()
    for n in pairs(pins) do assert(math.abs(ask[n])<.001,n) end
end
local function open()
    s.rake=-1
    run(3.5)
    local z,y=rake()
    assert(math.abs(z-5.10)<.03 and math.abs(y-2.65)<.03,z..' '..y)
    s.rake=0
    run(.25,held)
end

for _,hz in ipairs{30,60,120} do
    reset(hz)
    run(2,still)
    open()
    -- Scoop, carry, dump, and lower without any sweep command.
    s.lift,s.curl=-1,-1
    run(.4,held)
    assert(s.lift_pin< -4 and s.curl_pin< -8)
    s.lift,s.curl=0,1
    run(1.2,held)
    local pitch=s.lift_pin+s.curl_pin
    assert(pitch>12)
    s.lift,s.curl=1,0
    run(5,function()
        held()
        assert(math.abs(s.lift_pin+s.curl_pin-pitch)<5)
        assert(select(2,rake())>2.60)
    end)
    assert(s.lift_pin>51.9)
    s.lift,s.curl=0,-1
    run(6,held)
    assert(s.lift_pin+s.curl_pin<=-45)
    s.lift,s.curl=-1,1
    run(6,held)
    assert(s.curl_pin>27.9 and s.lift_pin< -5.9)

    -- No wraparound when Q is held. E lifts out before it reaches forward.
    reset(hz)
    open()
    s.rake=1
    local low,reach=9,0
    run(7,function()
        local z,y=rake()
        assert(y>.20 and z>3.45,z..' '..y)
        low,reach=math.min(low,y),math.max(reach,z)
    end)
    local z,y=rake()
    assert(low<.40 and reach>5.20 and z<3.55 and y<.55,z..' '..y)
    s.rake=0
    run(2,held)
    s.rake=-1
    run(.65)
    z,y=rake()
    assert(z<3.85 and y>1.25,z..' '..y)
    open()

    -- Stop on a boulder, release, switch seats and reverse mid-stroke.
    for _,t in ipairs{.25,.8,1.4,1.9,2.25} do
        reset(hz)
        open()
        s.rake=1
        run(t)
        s.blocked=true
        run(.8)
        s.blocked,s.rake=false,0
        run(.5,held)
        s.seat=false
        run(.25,still)
        s.seat,s.lift_pin,s.curl_pin=true,22,-38
        run(1,still)
        open()
    end
    s.rake,s.lift,s.curl=1,1,-1
    tick()
    assert(ask.hoist==1 and ask.tip==-1 and (ask.shoulder~=0 or ask.elbow~=0))
    s.engine=false
    run(.25,still)
    s.engine,s.badjoint=true,true
    ask={}
    step(dt)
    still()
    s.badjoint=false
    for _,bad in ipairs{0,-1,.5,0/0,1/0} do
        ask={}
        step(bad)
        still()
    end
end
write('R30 manual lift, tilt, sweep, full opening, jam release, reversal, end stops and seat changes passed')
