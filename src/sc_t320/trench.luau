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
    {-.774,-.8,.017,.8,0}, {-.771055,.067459,.017,.068,math.rad(-5)},
    {-.747627,.200326,.017,.068,math.rad(-15)}, {-.701482,.327107,.017,.068,math.rad(-25)},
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
    local p=carrier:position()
    if not p or not valid(p.x) or not valid(p.y) or not valid(p.z) then return end
    if graded then
        local native=readGrade(hold,false)
        if not valid(native) or abs(native)>12 then return end
        local x=p.x+1.68*cu.x-3.55*cf.x+sy*u.x+sz*f.x
        local z=p.z+1.68*cu.z-3.55*cf.z+sy*u.z+sz*f.z
        local hx,hz=(a*f.x-b*u.x)/span,(a*f.z-b*u.z)/span
        local slope=slopeAt(x,p.y+pivot+low+native,z,hx,hz,index)
        local shift=((tz-sz)*a-(ty-sy)*b)/span
        local design=native+low
        err=math.max(design-low+bankDrop,design+slope*shift-tooth)
    end
    return err,lean,pivot+bottom,cf.y,p.y,ty*b-tz*a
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
    -- Down around the tail, up the uncut face on the underside,
    -- around the head into the cross pan, then back on top.
    phase=(phase+chainSpeed*dt*clamp((.20-lag)/.10,0,1))%circuit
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

-- The native edge owns the final grade throughout. Limit the cut from
-- incoming soil, never from the moving bottom directly under a scoop.
local function incoming(lean,height)
    if machine.is_copy and machine.is_copy() then return end
    if machine.lever("pf_live")~=23 then return end
    local lip=machine.lever("pf_tlip")
    if not valid(lip) or abs(lip-height)>7 then return end
    local function station(i)
        local gap=machine.lever("pf_map"..i)
        local delta=machine.lever("pf_map"..(i+3))
        if not valid(gap) or not valid(delta) or abs(gap)>7 or abs(delta)>4 then return end
        return lip+(2-i)*.25*lean-gap+delta
    end
    local l,c,r=station(1),station(2),station(3)
    if l and c and r and abs(c-height)<6 then
        return clamp(c,math.min(l,r),math.max(l,r))
    end
end

local pass
local function beginPass()
    pass={cap=.35,rollback=0,retry=0,step=0,moving=0}
    bog=0
end

local function passError(dt,graded,lean,height,floor,err,v,forward)
    pass.retry=math.max(0,pass.retry-dt)
    local ok,soil
    if pass.retry==0 then
        ok,soil=pcall(incoming,lean,height)
        if not ok or not soil then pass.retry,soil=.5,nil end
    end
    if ok and soil then
        -- Hold a world elevation while stationary even if the chain digs
        -- away the sample. A recut starts with a fresh surface reading.
        local advance=forward and v>.025 and bog==0 and v*dt or 0
        pass.bed=soil
        local old=pass.surface or soil
        pass.surface=clamp(soil,old-.45*advance,old+.55*dt)
    end
    if not pass.surface and graded then
        local up,down=machine.pressed("higher"),machine.pressed("lower")
        if up~=down then
            pass.cap=clamp(pass.cap+(up and -.25 or .25),.1,3.5)
            machine.toast(string.format("T320   Pass limit %.2f m below tracks",pass.cap))
        end
    end
    local target=err
    if pass.surface then
        -- Ease the bite if the yoke cannot level the cutter.
        local bite=.35-clamp((abs(lean)-.015)*2,0,.20)
        target=math.max(err,pass.surface-bite-height-floor)
        if not soil then target=math.max(0,target) end
    elseif graded then
        target=math.max(err,-pass.cap-floor)
    end
    return target,soil
end

-- A stalled hydrostat can read almost unloaded. Compare ground travel
-- with the slower belt so a pivot or a braked stop cannot trip relief.
local function protect(dt,angle,pitch,v,pedal,height,floor,reach)
    local left,right=machine.track_speed()
    local forward=pedal>.1 and not machine.braking() and abs(machine.lever("steering"))<.4
    local slow=forward and v<.055
    local belt=valid(left) and valid(right) and math.min(left,right) or 0
    local load=machine.drive_load()
    local slip=slow and belt>.035 and v<.42*belt
    local pinned=slip or (slow and (v<-.025 or (valid(load) and load>.8)))
    bog=clamp(bog+dt*(pinned and 1 or -2),0,.8)
    -- A forced plunge can jack the tail up before the driver moves.
    if not pass.pitch or v>.055 then pass.pitch=pitch end
    local tipping=angle< -5 and v<.055 and pitch<pass.pitch-.035
    pass.step=math.max(0,pass.step-dt)
    if ((pinned and bog>=.35) or tipping) and pass.step==0 and angle<0 then
        -- Bound each traction step by actual tooth clearance. A pitch
        -- emergency or a jam must still be able to raise the boom.
        local step=1.6
        if pass.surface and not tipping then
            -- Use the incoming sample on a falling bed. The pass
            -- target itself intentionally lags this change on descent.
            local room=math.min(pass.surface,pass.bed)+.07-height-floor
            step=clamp(math.deg(room/math.max(1,abs(reach))),0,step)
        end
        pass.guard=math.min(0,angle+step)
        pass.step=.5
        trace=0
    end
    -- A partial pedal can regain traction below the normal crawl speed.
    -- Require both belts to move with the tractor before easing back in.
    local crawling=v>.025 and not pinned and belt>0 and v>=.7*math.max(left,right)
    pass.moving=forward and not tipping and (v>.055 or crawling) and pass.moving+dt or 0
    if pass.moving>.18 and pass.guard then
        pass.guard=pass.guard-1.4*dt
        if pass.guard<angle-2 then pass.guard=nil end
    end
    pass.reason=tipping and "pitch" or slip and "slip" or pinned and "load" or pass.guard and "recover" or "clear"
    return forward,pinned or tipping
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
            beginPass()
            baseline,fall,limited=nil,nil,false
            elapsed,trace=0,0
            lastPitch,lastHeight,assist=nil,nil,0
        end
        x,y=machine.joint("cast"),machine.joint("clear")
        lag,upper=measure(dt)
        pass.rollback=v<-.12 and pass.rollback+dt or 0
        local unsafe=pedal<-.1 or v<-.30 or pass.rollback>=.25 or v>.65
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
            if graded then machine.toast("T320   Shallow passes to grade, drive hood first")
            else notice() end
        end
        elapsed=elapsed+dt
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
    local forward,guard=protect(dt,angle,pitch,v,pedal,height,floor,reach)
    local final=err
    local work,soil=passError(dt,graded,lean,height,floor,err,v,forward)
    err=work
    local correction=compensate(dt,pitch,(graded or pass.surface) and height or 0,reach)
    -- Never let a falling chassis-rate estimate override a low cutting edge.
    if err>.012 then correction=math.max(0,correction) end
    local rate=pass.surface and height+floor<pass.surface+.12 and .22 or .58
    local demand=clamp((abs(err)>.003 and 10*err or 0)+correction,-rate,1)
    if pass.guard then demand=math.max(demand,clamp((pass.guard-angle)*1.8,-.2,.65)) end
    -- Keep the chain clearing while the operator brakes. Never deepen
    -- the bite during a braked stop or the first hint of rollback.
    if elapsed<.4 or guard or bog>.05 or v<-.025 or machine.braking() or lag>.14 or stuck>.25 then
        demand=math.max(0,demand)
    end
    if jam>.3 or stuck>.5 then demand=angle<0 and 1 or 0 end
    local limit
    if abs(bank)>5.92 and bank*lean<0 and abs(lean)>.004 then limit="Bank limit, level the tracks"
    elseif angle< -62.92 and err<-.02 then limit="Depth limit, lower the working bench"
    elseif angle>6.92 and err>.02 then limit="Grade above boom reach"
    elseif graded and floor+final< -3.55 then limit="Deep grade, may need a lower bench"
    elseif pass.guard then limit="Easing cut to regain travel" end
    limited=limit~=nil
    if limit and elapsed>.7 and not pass[limit] then
        machine.toast("T320   "..limit)
        pass[limit]=true
    end
    lift:ask(bounded(demand,angle,-63,7,8,dt),1)
    bankRam:ask(bounded(roll,bank,-6,6,6,dt),1)
    trace=trace-dt
    if trace<=0 then
        trace=2
        print(string.format("T320 mode=%s floor=%.3f err=%.3f pitch=%.2f bank=%.2f cross=%.3f limit=%s boom=%.2f speed=%.2f phase=%.2f lag=%.3f upper=%s sweep=%s x=%.2f y=%.2f bog=%.2f lift=%.2f work=%.3f incoming=%s guard=%s",
            mode,floor,final,math.deg(math.asin(clamp(pitch,-1,1))),bank,cutWidth*lean,tostring(limited),angle,v,phase,lag,
            upper and string.format("%.2f",upper) or "?",sweep,x,y,bog,demand,err,
            soil and string.format("%.3f",soil) or "?",pass.reason)..hydraulicTrace("boom.lift"))
    end
end
