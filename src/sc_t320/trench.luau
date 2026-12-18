-- T320. Distances are metres along the bar in its neutral pose.
local R = .595
local rakeHalfWidth,cutWidth = .47,1.00
local chainSpeed = 2.20 -- leave correction headroom below the 2.45 m/s valve limit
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
local depth,stowing = 1,false
local phase,sweep,elapsed,bog,jam,trace,stuck = nil,nil,0,0,0,0,0
local function valid(x)
    return type(x)=="number" and x==x and abs(x)<1000000
end

-- Native hold already includes the player's offset. It belongs to the
-- fixed cutting body. Moving rakes can reach below that reference.
local hold=machine.grade("drain")
local bankRam=machine.ram("roll")
local carrier,bar=machine.body("carrier"),machine.body("bar")
local previousMode,baseline,fall,limited=nil,nil,nil,false

local function bounded(cmd,a,low,high,rate,dt)
    local span=rate*math.max(.08,dt)
    return clamp(cmd,math.max(-1,math.min(0,(low-a)/span)),
                     math.min(1,math.max(0,(high-a)/span)))
end

local function unit(v)
    return v and valid(v.x) and valid(v.y) and valid(v.z)
        and abs(v.x*v.x+v.y*v.y+v.z*v.z-1)<.015
end

-- (Up, forward, half height, half length, pitch) from the pivot.
-- Include the pickup hood and the shoe on a steep plunge.
local sections={
    {0,-2.5,.32,2.56,0}, {-.305,-5.0175,.105,.1175,0},
    {-.335,-2.48,.043,2.42,0}, {.395,-2.5,.055,2.5,0},
    {.19233,-5.77139,.16,.024,math.rad(14)}, {.46729,-5.64317,.16,.024,math.rad(36)},
    {.67420,-5.42129,.16,.024,math.rad(58)}, {.78292,-5.13805,.16,.024,math.rad(80)},
    {.855,-6.33,.18,.044,math.rad(-13.75)}
}
for _,s in ipairs(sections) do s.c,s.s=math.cos(s[5]),math.sin(s[5]) end

local function reference(a,b)
    local height,y,z,index=math.huge
    for i,s in ipairs(sections) do
        local h=(a*s.c+b*s.s>=0 and -1 or 1)*s[3]
        local d=(b*s.c-a*s.s>=0 and -1 or 1)*s[4]
        local u=s[1]+h*s.c-d*s.s
        local f=s[2]+h*s.s+d*s.c
        local v=u*a+f*b
        if v<height then height,y,z,index=v,u,f,i end
    end
    return height,y,z,index
end

-- Recover local longitudinal fall from successive design elevations.
-- Ignore turns, jumps, offset edits and switches of the supporting box.
-- This only corrects the short horizontal distance from bar to teeth.
local function slopeAt(x,y,z,hx,hz,index)
    if baseline then
        local dx,dz=x-baseline.x,z-baseline.z
        local run=dx*hx+dz*hz
        local rise=y-baseline.y
        if abs(dx*hz-dz*hx)>.14 or abs(run)>2 or baseline.index~=index
            or abs(rise)>.35*abs(run)+.012 then
            baseline,fall=nil,nil
        elseif abs(run)>=.55 then
            fall=clamp(rise/run,-.35,.35)
            baseline=nil
        end
    end
    if not baseline then baseline={x=x,y=y,z=z,index=index} end
    return fall or 0
end

local function survey(graded)
    local u,f=bar:up(),bar:forward()
    local cu,cf=carrier:up(),carrier:forward()
    if not unit(u) or not unit(f) or not unit(cu) or not unit(cf)
        or abs(u.x*f.x+u.y*f.y+u.z*f.z)>.015 or cu.y<.68 then return end
    local a,b=u.y,f.y
    -- Local +X points left. Vertical component of up cross forward
    -- measures actual cutter bank even when the carrier is pitching.
    local lean=u.z*f.x-u.x*f.z
    local span=math.sqrt(a*a+b*b)
    if span<.70 or abs(lean)>.60 then return end
    local pivot=1.68*cu.y-3.55*cf.y
    local low,sy,sz,index=reference(a,b)
    -- Continuous swept envelope, independent of the instantaneous phase
    -- of the four rakes. Use the low end while levelling on a side slope.
    local ty=-R*a/span-(a>=0 and .117 or -.117)
    local tz=-5-R*b/span-(b>=0 and .074 or -.074)
    local tooth=ty*a+tz*b-rakeHalfWidth*abs(lean)
    -- Protect the full cutting lip while the narrower rakes level out.
    local bankDrop=.5*cutWidth*abs(lean)
    local bottom=math.min(tooth,low-bankDrop)
    local err=-depth-pivot-bottom
    local heave=0
    if graded then
        local native=readGrade(hold,false)
        local p=carrier:position()
        if not valid(native) or abs(native)>12 or not p
            or not valid(p.x) or not valid(p.y) or not valid(p.z) then return end
        heave=p.y
        local x=p.x+1.68*cu.x-3.55*cf.x+sy*u.x+sz*f.x
        local z=p.z+1.68*cu.z-3.55*cf.z+sy*u.z+sz*f.z
        local hx,hz=(a*f.x-b*u.x)/span,(a*f.z-b*u.z)/span
        local slope=slopeAt(x,p.y+pivot+low+native,z,hx,hz,index)
        local shift=((tz-sz)*a-(ty-sy)*b)/span
        local design=native+low
        err=math.max(design-low+bankDrop,design+slope*shift-tooth)
    end
    return err,lean,pivot+bottom,cf.y,heave,ty*b-tz*a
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

local function measure(dt)
    local lag=0
    local upper
    for _,f in ipairs(flights) do
        local x,y=machine.joint(f.feed),machine.joint(f.rise)
        if not valid(x) or not valid(y) then return nil end
        local last=f.x
        f.x,f.y=f.u+x,f.h+y
        if last and elapsed>0 and f.y>0 and f.x>.3 and f.x<4.7 then
            upper=(f.x-last)/dt
        end
        if not phase then phase=locate(f.x,f.y)-f.start end
        local u,h=path(phase+f.start)
        lag=math.max(lag,math.sqrt((u-f.x)^2+(h-f.y)^2))
    end
    return lag,upper
end

-- All flights wait for the slowest one. Don't drive the other three
-- through a stalled tooth or advance a virtual chain through the soil.
local function drive(dt,lag)
    local response=math.max(dt,.045)
    -- Decreasing phase digs aft underneath, lifts at the buried tip
    -- and pushes loose spoil forward over the deck toward the tray.
    phase=(phase-chainSpeed*dt*clamp((.20-lag)/.10,0,1))%circuit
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

-- Compensate for chassis motion without differentiating noisy grade
-- errors or reacting to valve lag. An offset edit is not a chassis bump.
local lastPitch,lastHeight,assist=nil,nil,0
local function compensate(dt,pitch,height,reach)
    local delta=0
    if lastPitch and dt>.0001 and reach>1 then
        local change=(pitch-lastPitch)*(3.55+reach)-(height-lastHeight)
        if abs(change)<.10 then
            delta=clamp(change/(dt*reach*math.rad(8)),-.44,.72)
        end
    end
    lastPitch,lastHeight=pitch,height
    assist=assist+math.min(1,dt/.09)*(delta-assist)
    return assist
end

local lastSweep,previous
local travelTrace,lastDirection,peakCut=0,0,0
-- Observe travel while stowed too. The signed pedal, belts and ground
-- speed distinguish a reverse request from downhill drift under power.
local function reportDrive(dt,pedal,v,mode)
    local direction=pedal>.1 and 1 or pedal<-.1 and -1 or 0
    if mode then
        local force=machine.cut_force()
        if valid(force) then peakCut=math.max(peakCut,abs(force)) end
    end
    travelTrace=travelTrace-dt
    if travelTrace<=0 or direction~=lastDirection then
        travelTrace,lastDirection=1,direction
        if mode or direction~=0 or abs(v)>.02 then
            local left,right=machine.track_speed()
            print(string.format("T320 travel=%s pedal=%.2f speed=%.3f tracks=%.3f,%.3f brake=%s load=%.2f peakCut=%.0f",
                mode or "manual",pedal,v,left,right,tostring(machine.braking()),machine.drive_load(),peakCut))
        end
        peakCut=0
    end
end
local function notice()
    machine.toast(string.format("T320   Free cut %.2f m below track centre",depth))
end

local function release()
    if hold:engaged() then hold:let_go() end
    if machine.lever("dig")>.5 then machine.release("dig") end
end

local function reset()
    previousMode,baseline,fall,limited=nil,nil,nil,false
    lastSweep,previous=nil,nil
    stopTools()
end

function step(dt)
    local angle,bank=machine.joint("boom.lift"),machine.joint("boom.bank")
    local manual,tilt=machine.lever("lift"),machine.lever("bank")
    local v,pedal=machine.forward_speed(),machine.lever("travel")
    local graded=hold:engaged()
    local free=machine.lever("dig")>.5
    if not (machine.occupied() and machine.running() and valid(dt) and dt>0 and dt<=.12
        and valid(angle) and valid(bank) and valid(manual) and valid(tilt) and valid(v) and valid(pedal)) then
        release()
        stowing,phase,sweep=false,nil,nil
        reset()
        lift:ask(0,1)
        bankRam:ask(0,1)
        return
    end
    pcall(reportDrive,dt,pedal,v,graded and "grade" or free and "depth" or nil)
    if abs(manual)>.06 or abs(tilt)>.06 then
        release()
        reset()
        stowing=false
        lift:ask(bounded(manual,angle,-63,7,8,dt),1)
        bankRam:ask(bounded(tilt,bank,-6,6,6,dt),1)
        return
    end
    -- A grade always has priority. Losing it must never resume a hidden
    -- depth command, even if the other toggle was pressed while grading.
    if graded and free then machine.release("dig") free=false end
    if not graded then
        local up,down=machine.pressed("higher"),machine.pressed("lower")
        if up~=down then
            depth=clamp(depth+(up and -.25 or .25),.25,3)
            notice()
        end
    end
    local mode=graded and "grade" or free and "depth" or nil
    local x,y,lag,upper,err,lean,floor,pitch,height,reach
    if mode then
        if previousMode~=mode then
            baseline,fall,limited=nil,nil,false
            elapsed,trace=0,0
            lastPitch,lastHeight,assist=nil,nil,0
        end
        x,y=machine.joint("cast"),machine.joint("clear")
        lag,upper=measure(dt)
        local unsafe=pedal<-.1 or v<-.12 or v>.65
        local ok
        ok,err,lean,floor,pitch,height,reach=pcall(survey,graded)
        if unsafe or not lag or not valid(x) or not valid(y) or not ok
            or not valid(err) or not valid(lean) then
            release()
            if pedal<-.1 then machine.toast("T320   Reverse selected, stowing")
            elseif v<-.12 then machine.toast("T320   Rolling backward, stowing")
            elseif v>.65 then machine.toast("T320   Stowing, use 1 or 2 forward")
            else machine.toast("T320   Lost grade or tool feedback, stowing") end
            mode,stowing=nil,true
        end
    end
    if mode then
        if previousMode~=mode then
            if graded then machine.toast("T320   Following grade, cutter level across")
            else notice() end
        end
        elapsed=elapsed+dt
        local pushing=pedal>.65 and v<.055 and not machine.braking()
        local load=machine.drive_load()
        -- Rollback can unload the transmission even with forward held.
        bog=pushing and (v<-.025 or (valid(load) and load>.80)) and bog+dt or 0
        jam=lag>=.18 and jam+dt or 0
        if jam>2 or stuck>2 then
            release()
            machine.toast("T320   Blocked, lifting clear")
            mode,stowing=nil,true
        end
    end
    if not mode then
        stowing=stowing or previousMode~=nil
        reset()
        if abs(angle)<.1 and abs(bank)<.1 then stowing=false end
        lift:ask(stowing and clamp(-angle*.6,-1,1) or 0,1)
        bankRam:ask(stowing and clamp(-bank,-1,1) or 0,1)
        return
    end
    previousMode,stowing=mode,false
    drive(dt,lag)
    local progress=discharge(dt,x,y)
    if lastSweep~=sweep or not previous or progress>previous+.012 then
        previous,lastSweep,stuck=progress,sweep,0
    else
        stuck=stuck+dt
    end

    local roll=abs(lean)>.0015 and clamp(-55*lean,-1,1) or 0
    local correction=compensate(dt,pitch,height,reach)
    -- Never let a falling chassis-rate estimate override a low cutting edge.
    if err>.012 then correction=math.max(0,correction) end
    local demand=clamp((abs(err)>.003 and 9*err or 0)+correction,-.58,1)
    if elapsed<.4 or lag>.14 or stuck>.25 then demand=math.max(0,demand) end
    if jam>.3 or bog>.45 or stuck>.5 then demand=angle<0 and 1 or 0 end
    local atLimit=(abs(bank)>5.92 and bank*lean<0 and abs(lean)>.004)
        or (angle< -62.92 and err<-.02) or (angle>6.92 and err>.02)
    if atLimit and not limited then machine.toast("T320   Levelling or depth limit") end
    limited=atLimit
    lift:ask(bounded(demand,angle,-63,7,8,dt),1)
    bankRam:ask(bounded(roll,bank,-6,6,6,dt),1)
    trace=trace-dt
    if trace<=0 then
        trace=2
        print(string.format("T320 mode=%s floor=%.3f err=%.3f pitch=%.2f bank=%.2f cross=%.3f limit=%s boom=%.2f speed=%.2f phase=%.2f lag=%.3f upper=%s sweep=%s x=%.2f y=%.2f bog=%.2f lift=%.2f",
            mode,floor,err,math.deg(math.asin(clamp(pitch,-1,1))),bank,cutWidth*lean,tostring(limited),angle,v,phase,lag,
            upper and string.format("%.2f",upper) or "?",sweep,x,y,bog,demand))
    end
end
