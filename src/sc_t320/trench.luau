-- T320. Distances are metres along the bar in its neutral pose.
local R = .595
local turn = math.pi * R
local circuit = 10 + 2*turn
local flights = {}
for i,start in ipairs({.81,4.19,5+turn+.81,5+turn+4.19}) do
    local feed,rise = "feed"..i,"rise"..i
    flights[i] = {start=start, u=(i==1 or i==4) and .81 or 4.19,
        h=i<=2 and -R or R, feed=feed, rise=rise,
        along=machine.ram(feed.."_ram"), across=machine.ram(rise.."_ram")}
end
local lift,cast,clear = machine.ram("hoist"),machine.ram("cast_ram"),machine.ram("clear_ram")
local clamp,abs = math.clamp,math.abs
local depth,stowing,active = 1,false,false
local phase,sweep,elapsed,bog,jam,trace,stuck = nil,nil,0,0,0,0,0
local function valid(x)
    return type(x)=="number" and x==x and abs(x)<1000000
end

-- The lowest point is the outside corner of a moving tooth on the
-- tail arc. The reference plane is the underside of the tracks.
local function target(d)
    return math.deg(math.atan(.117/5.074)-math.asin((1.68+d-R)/math.sqrt(5.074^2+.117^2)))
end

local function path(s)
    s=s%circuit
    if s<5 then return s,-R end
    if s<5+turn then
        local a=(s-5)/R
        return 5+R*math.sin(a),-R*math.cos(a)
    end
    if s<10+turn then return 10+turn-s,R end
    local a=(s-10-turn)/R
    return -R*math.sin(a),R*math.cos(a)
end

-- Reconstruct the common phase on a reload, including mid-turn.
local function locate(u,h)
    local c=clamp(h/R,-1,1)
    if u<0 then return 10+turn+R*math.acos(c) end
    if u>5 then return 5+R*math.acos(-c) end
    return h<0 and u or 10+turn-u
end

local function stopTools()
    for _,f in ipairs(flights) do
        f.along:ask(0,1)
        f.across:ask(0,1)
    end
    cast:ask(0,1)
    clear:ask(0,1)
    elapsed,bog,jam,stuck,trace=0,0,0,0,0
end

local function measure()
    local lag=0
    for _,f in ipairs(flights) do
        local x,y=machine.joint(f.feed),machine.joint(f.rise)
        if not valid(x) or not valid(y) then return nil end
        f.x,f.y=f.u+x,f.h+y
        if not phase then phase=locate(f.x,f.y)-f.start end
        local u,h=path(phase+f.start)
        lag=math.max(lag,math.sqrt((u-f.x)^2+(h-f.y)^2))
    end
    return lag
end

-- All flights wait for the slowest one. Don't drive the other three
-- through a stalled tooth or advance a virtual chain through the soil.
local function drive(dt,lag)
    local response=math.max(dt,.045)
    phase=(phase+1.95*dt*clamp((.20-lag)/.10,0,1))%circuit
    for _,f in ipairs(flights) do
        local u,h=path(phase+f.start)
        f.along:ask(clamp((u-f.x)/(2.45*response),-1,1),1)
        f.across:ask(clamp((h-f.y)/(2.45*response),-1,1),1)
    end
end

-- Each loaded sweep travels left. Lift clear before returning right.
local function discharge(dt,x,y)
    if not sweep then sweep=y>.02 and "up" or "out" end
    if sweep=="out" and x>=3.83 then sweep="up"
    elseif sweep=="up" and y>=.50 then sweep="back"
    elseif sweep=="back" and x<=.02 then sweep="down"
    elseif sweep=="down" and y<=.02 then sweep="out" end
    local horizon=math.max(dt,.055)
    local out=sweep=="out" or sweep=="up"
    local high=sweep=="up" or sweep=="back"
    cast:ask(clamp(((out and 3.85 or 0)-x)/(2.25*horizon),-1,1),1)
    clear:ask(clamp(((high and .52 or 0)-y)/(1.65*horizon),-1,1),1)
    local progress=(sweep=="out" and x or sweep=="up" and y or sweep=="back" and -x or -y)
    return progress
end

local lastSweep,previous
local function notice()
    machine.toast(string.format("T320   %.2f m below tracks",depth))
end

function step(dt)
    local angle,manual=machine.joint("boom"),machine.lever("lift")
    local v=machine.forward_speed()
    local on=machine.lever("dig")>.5
    if not (machine.occupied() and machine.running() and valid(dt) and dt>0 and dt<=.12
        and valid(angle) and valid(manual) and valid(v)) then
        if on then machine.release("dig") end
        active,stowing,phase,sweep=false,false,nil,nil
        stopTools()
        lift:ask(0,1)
        return
    end
    local up,down=machine.pressed("higher"),machine.pressed("lower")
    if up~=down then
        depth=clamp(depth+(up and -.25 or .25),.25,3)
        notice()
    end
    if abs(manual)>.06 then
        if on then machine.release("dig") end
        active,stowing=false,false
        stopTools()
        lift:ask(manual,1)
        return
    end
    local x,y,lag
    if on then
        x,y=machine.joint("cast"),machine.joint("clear")
        lag=measure()
        local unsafe=machine.lever("travel")<-.1 or v<-.12 or v>.65
        if unsafe or not lag or not valid(x) or not valid(y) then
            machine.release("dig")
            machine.toast(unsafe and "T320   Stowing, use 1 or 2 forward" or "T320   Check tool feedback")
            on,stowing=false,true
        end
    end
    if on then
        if not active then notice() end
        elapsed=elapsed+dt
        local pushing=machine.lever("travel")>.65 and v<.055 and not machine.braking()
        local load=machine.drive_load()
        bog=pushing and valid(load) and load>.80 and bog+dt or 0
        jam=lag>=.18 and jam+dt or 0
        if jam>2 or stuck>2 then
            machine.release("dig")
            machine.toast("T320   Blocked, lifting clear")
            on,stowing=false,true
        end
    end
    if not on then
        stowing=stowing or active
        active=false
        stopTools()
        if abs(angle)<.1 then stowing=false end
        lift:ask(stowing and clamp(-angle*.6,-1,1) or 0,1)
        return
    end
    active,stowing=true,false
    drive(dt,lag)
    local progress=discharge(dt,x,y)
    if lastSweep~=sweep or not previous or progress>previous+.012 then
        previous,lastSweep,stuck=progress,sweep,0
    else
        stuck=stuck+dt
    end
    local error=target(depth)-angle
    local demand=abs(error)>.06 and clamp(error*.5,-.58,1) or 0
    if elapsed<.4 or lag>.14 or stuck>.25 then demand=math.max(0,demand) end
    if jam>.3 or bog>.45 or stuck>.5 then demand=angle<0 and 1 or 0 end
    lift:ask(demand,1)
    trace=trace-dt
    if trace<=0 then
        trace=2
        print(string.format("T320 depth=%.2f boom=%.2f speed=%.2f phase=%.2f lag=%.3f sweep=%s x=%.2f y=%.2f bog=%.2f lift=%.2f",
            depth,angle,v,phase,lag,sweep,x,y,bog,demand))
    end
end
