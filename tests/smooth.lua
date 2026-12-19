-- Load the shipped steps, including the normal lift limiters and bank valves.
local id,file=arg[1],arg[2]
local ps=id=="sc_prairie"
local ram=ps and "height" or id=="sc_g14" and "raise" or "hoist"
local write=print
print=function() end
math.clamp=function(x,a,b) return math.min(b,math.max(x,a)) end
local s,asks
local native={
    engaged=function()return s.native end,locked=function()return true end,
    error=function()return -.055 end,cross_error=function()return 0 end,
    let_go=function()s.native=false end
}
machine={
    grade=function()return native end,occupied=function()return s.seat end,
    running=function()return true end,braking=function()return false end,
    forward_speed=function()return s.v or .9 end,drive_load=function()return .3 end,
    cut_force=function()return 0 end,pump_load=function()return 0 end,
    track_speed=function()return s.v or .9,s.v or .9 end,joint=function(n)return s[n] or 0 end,
    toast=function(t)s.toast=t end,
    pressed=function(key)return key=="smooth" and s.key end,
    lever=function(key)
        if nativeLever and key:sub(1,3)=="pf_" then return nativeLever(key) end
        if key=="pf_smon" then
            s.calls=s.calls+1
            if s.missing then error("no plugin") end
            return s.ready and 30 or 29
        end
        if key=="pf_live" then return 23 end
        if key=="pf_smel" then return s.h end
        if key=="pf_smbk" then return s.bankError end
        return s[key] or 0
    end,
    body=function()
        return {
            position=function()
                local up=ps and .48 or id=="sc_d9" and .16 or .14
                return {x=0,y=(s.y or 10)-up,z=s.z or 0}
            end,
            up=function()return {x=0,y=1,z=0} end,
            forward=function()return {x=0,y=0,z=1} end,
            height=function()return 0 end,contacts=function()return {} end
        }
    end,
    ram=function(key)return {
        ask=function(_,v)assert(math.abs(v)<=1) asks[key]=v end,
        command=function()return 0 end,float=function()asks[key]=0 end
    }end,
    axis=function()return {set=function()end}end
}
-- Single-axis closed loop. The carrier follows a prescribed incline with
-- independent heave. Only the sampled surface is visible to the controller.
-- Full-rate lift in degrees/s, pin limits and neutral arm geometry in metres.
local arm={
    sc_d9={"lift_pin",11,-11.3,16,3.9,.19},
    sc_pb600={"lift_pin",14,-16.25,24.25,1.379,0},
    sc_g14={"ball.elevation",5,-7.5,7.6,2.675,-.9},
    sc_prairie={"trunnion",-6,-1.86,13.04,-1.996,-.645}
}
local function drive(hz,tick,speed,lag)
    tick(true) -- release the previous run
    local joint,rate,lo,hi,span,offset=table.unpack(arm[id])
    local queue,delay={},math.floor(hz*lag+.5)
    local total,peak,n=0,0,0
    s.terrain,s.v,s[joint]=7,speed,0
    for i=0,math.floor(22*hz/speed) do
        local z=i*speed/hz
        local line=10+.10*z
        local angle=math.rad(s[joint])
        local heave=.035*math.sin(z*1.4)+.015*math.sin(z*3.2)
        s.z,s.y=z,line+heave+span*math.sin(angle)+offset*(math.cos(angle)-1)
        queue[i]=tick(i==0)
        if i>0 then assert(s.toast:find("Smooth on"),id.." dropped terrain") end
        s[joint]=math.clamp(s[joint]+(queue[i-delay] or 0)*rate/hz,lo,hi)
        total=total+(s.y-line)^2
        peak=math.max(peak,math.abs(s.y-line))
        n=n+1
    end
    local rms=math.sqrt(total/n)
    write(string.format("%s virtual edge at %d Hz %.2f m/s %.0f ms: RMS %.1f mm peak %.1f mm",
        id,hz,speed,lag*1000,1000*rms,1000*peak))
    assert(rms<.04 and peak<.10,"lost the rising road")
    if id=="sc_pb600" then
        assert(rms<(speed<1.1 and .0125 or .026) and peak<.069,"groomer fell behind the terrain")
    end
end

local function test(hz)
    s={travel=1,key=false,ready=false,seat=true,calls=0,h=.065,bankError=0}
    dofile(file)
    local function tick(press)
        s.key=press or false
        asks={}
        if nativeAdvance then nativeAdvance(s.terrain or 1,1,0,0,s.y or 10,s.z or 0) end
        step(1/hz)
        return (asks[ram] or 0)*(ps and -1 or 1)
    end
    local function start()
        s.ready=false
        assert(tick(true)==0)
        s.ready=true
        assert(tick()>0,id.." failed lift")
        assert(s.toast:find("Smooth on"))
    end
    assert(tick()==0 and s.calls==0)
    if nativeAdvance then
        start()
        assert(tick()>0)
        assert(tick(true)==0 and tick()==0)
        s.terrain=2
        assert(tick(true)==0)
        assert(tick()<0,id.." native inverted or missing")
        drive(hz,tick,1.03,.10)
        drive(hz,tick,1.78,.15)
        write(id,"Mac terrain through packaged hydraulics passed",hz,"Hz")
        return
    end
    s.missing=true
    assert(tick(true)==0 and s.toast:find("unavailable"))
    s.missing=false
    assert(tick()==0)
    start()
    s.bankError=.08
    tick()
    assert(math.abs(asks[ps and "cross_level" or "roll"] or 0)>0)
    s.bankError=0
    s.h=-.065
    for i=1,hz do tick() end
    assert(tick()<0,id.." failed lower")
    s.h=.06
    assert(tick(true)==0 and tick()==0)
    start()
    s.ready=false
    assert(tick()==0 and s.toast:find("off"))
    s.ready=true
    assert(tick()==0)
    start()
    s.bankError=0/0
    assert(tick()==0)
    s.bankError=0
    assert(tick()==0)
    for _,pair in ipairs({{"seat",false},{"lift",1},{"bank",1},{"travel",-1}}) do
        start()
        local k=pair[1]
        local prior=s[k]
        s[k]=pair[2]
        tick()
        s[k]=prior
        assert(tick()==0,k.." failed to release")
    end
    start()
    s.native=true
    tick()
    local count=s.calls
    tick()
    assert(s.native and count==s.calls,"native grade must take over")
    start()
    assert(not s.native)
end
for _,hz in ipairs({30,60,120}) do test(hz) end
if not nativeAdvance then
    write(id,"smooth grade, manual takeover, sample loss and native handoff passed at 30/60/120 Hz")
end
