local hoist,tip=machine.ram("hoist"),machine.ram("tip")
local shoulder,elbow=machine.ram("shoulder"),machine.ram("elbow")
local box,carrier=machine.body("box"),machine.body("carrier")
local clamp,abs=math.clamp,math.abs
local sin,cos,rad,deg=math.sin,math.cos,math.rad,math.deg

local PIN_Z,PIN_Y=3.02,1.62
local ARM,REACH=1.65,1.55
local ARM_REST,REACH_REST=.2260044270568563,-1.6859147505655399
local PATH={{5.10,1.80},{5.25,.24},{4.55,.38},{3.50,.50},{3.65,1.85}}
local LOOP=#PATH
local CAGE=2.1

local depth=.20
local bite,selected=0,false
local picking,ready=false,false
local u,over=0,0
local cycling,tries,still,lastU=false,0,0,0
local seen,moved,slow=false,0,0
local sweep=0
local attitude,stalled,warned=nil,0,false
local parked=true
local relief,trace=0,0
local picked,jammed,full=0,0,false
local closing=0

local function valid(n)
    return type(n)=="number" and n==n and abs(n)<1000000
end

local function say(text)
    if type(machine.toast)=="function" then pcall(machine.toast,text) end
end

local function tipAt(a,b)
    local p=ARM_REST+rad(a)
    local q=p+REACH_REST-ARM_REST+rad(b)
    return PIN_Z+ARM*cos(p)+REACH*cos(q),PIN_Y+ARM*sin(p)+REACH*sin(q)
end

local function anglesFor(z,y)
    z,y=z-PIN_Z,y-PIN_Y
    local d=clamp(math.sqrt(z*z+y*y),.35,ARM+REACH-.02)
    local bend=-math.acos(clamp((d*d-ARM*ARM-REACH*REACH)/(2*ARM*REACH),-1,1))
    local p=math.atan2(y,z)-math.atan2(REACH*sin(bend),ARM+REACH*cos(bend))
    return deg(p-ARM_REST),deg(bend-(REACH_REST-ARM_REST))
end

local function along(s)
    s=s%LOOP
    local i=math.floor(s)
    local a,b,k=PATH[i+1],PATH[(i+1)%LOOP+1],s-i
    local z,y=a[1]+k*(b[1]-a[1]),a[2]+k*(b[2]-a[2])
    local dz,dy=b[1]-a[1],b[2]-a[2]
    if s>=1 and s<3 then
        y=y+over
    elseif s>=3 and s<4 then
        -- Climb out from the actual bypass height. Removing the offset at
        -- the rear corner used to send the teeth back down into the load.
        y,dy=y+(1-k)*over,dy-over
    end
    return z,y,math.max(.1,math.sqrt(dz*dz+dy*dy))
end

local function drive(ram,request,angle,lo,hi,rate,dt)
    local span=rate*math.max(.06,dt)
    ram:ask(clamp(request,math.max(-1,math.min(0,(lo-angle)/span)),math.min(1,math.max(0,(hi-angle)/span))),1)
end

local function advance(dt,speed,z,y)
    local _,_,length=along(u)
    local ahead=u+speed*dt/length
    local tz,ty=along(ahead)
    local dz,dy=tz-z,ty-y
    if dz*dz+dy*dy<.11 then u=ahead end
end

local function rockContact()
    local rows=box:contacts()
    if type(rows)~="table" then return end
    local p,f=box:position(),box:forward()
    local rock,inside=false,false
    for _,hit in ipairs(rows) do
        if type(hit)=="table" and not hit.machine and hit.against~="ground" and hit.against~="soil"
            and hit.against~="tree" and hit.against~="wood" then
            local at=hit.at
            if type(at)=="table" or type(at)=="vector" or type(at)=="userdata" then
                local l=(at.x-p.x)*f.x+(at.y-p.y)*f.y+(at.z-p.z)*f.z
                if valid(l) and l>-.05 then
                    rock=true
                    if l<.45 then inside=true end
                end
            end
        end
    end
    return rock,inside
end

local function lipHeight()
    local p,base=box:position(),carrier:position()
    local ok,h=pcall(function() return box:height() end)
    if ok and valid(h) and valid(p.y) and h~=p.y and h>-1 and h<5 then
        local dx,dy,dz=p.x-base.x,p.y-base.y,p.z-base.z
        if dx*dx+dy*dy+dz*dz>=4 then return h end
    end
end

local function armHeight(lift,curl)
    local a,b=rad(lift),rad(lift+curl)
    return 2.05+3.97*sin(a)-1.43*cos(a)+1.73*sin(b)-.48*cos(b)
end

local function resetCycle()
    cycling,tries,still,over,lastU=false,0,0,0,0
    seen,moved,slow,sweep=false,0,0,0
end

local function startCycle()
    cycling,still,over,sweep,lastU=true,0,0,0,0
    u=0
end

local function rakeCycle(dt,v,z,y,contact,inside)
    if not cycling then
        u=0
        sweep=sweep+math.max(0,v)*dt
        if contact then
            seen=true
            moved=moved+math.max(0,v)*dt
            slow=v<.25 and slow+dt or 0
        elseif seen then
            moved=moved+math.max(0,v)*dt
        end
        local blind=contact==nil and sweep>=1.2
        local trail=seen and not contact and moved>=.35
        local dz,dy=z-PATH[1][1],y-PATH[1][2]
        if dz*dz+dy*dy<.04 and (blind or trail or (contact and (inside or moved>=.55 or slow>=.25))) then
            startCycle()
        end
        return
    end
    local before=u
    advance(dt,(u>=1 and u<3) and 1.15 or 2.2,z,y)
    still=u-lastU>.04 and 0 or still+dt
    if still==0 or u<before then lastU=u end
    if u<1 and still>.35 then
        tries=tries+1
        if tries<=2 and y>.75 then
            cycling,u,still,lastU=false,0,0,0
            moved,slow,seen=.25,0,true
            return
        end
        u=1
        over=clamp(y-PATH[2][2],0,1.1)
        still,lastU=0,1
    elseif u>=1 and u<3 and still>.55 then
        over=over+.18
        still,lastU=0,u
        if over>1.25 then over,u,lastU=1.25,3,3 end
    elseif u>=3 and still>.9 then
        u=math.min(LOOP,u+.25)
        still,lastU=0,u
    end
    if u>=4 then over=0 end
    if u>=LOOP-.001 then
        picked=picked+1
        jammed=inside and jammed+1 or 0
        if jammed>=3 and not full then
            say("R30   Hopper is full, go dump it")
            full=true
        end
        resetCycle()
        u,lastU=0,0
    end
end

function step(dt)
    if not valid(dt) or dt<=0 or dt>.12 then
        hoist:ask(0,1) tip:ask(0,1) shoulder:ask(0,1) elbow:ask(0,1)
        return
    end
    local on=machine.lever("pick")>.5
    local lift,curl=machine.joint("lift_pin"),machine.joint("curl_pin")
    local a,b=machine.joint("shoulder"),machine.joint("elbow")
    local live=machine.occupied() and machine.running()
    local handLift,handCurl,handRake=machine.lever("lift"),machine.lever("curl"),machine.lever("rake")
    if not (valid(lift) and valid(curl) and valid(a) and valid(b)) or not live then
        if on then machine.release("pick") end
        picking,ready=false,false
        parked,attitude,closing=true,nil,0
        resetCycle()
        hoist:ask(0,1) tip:ask(0,1) shoulder:ask(0,1) elbow:ask(0,1)
        return
    end
    if on and (abs(handLift)>.06 or abs(handCurl)>.06) then
        machine.release("pick")
        on=false
    end
    local down,up=machine.pressed("deeper"),machine.pressed("shallower")
    if down~=up then
        bite,selected=0,true
        depth=clamp(depth+(down and .05 or -.05),.05,.35)
        say(string.format("R30   Comb depth %d cm",math.floor(100*depth+.5)))
    end
    local z,y=tipAt(a,b)
    local pose=lift+curl
    if not attitude then attitude=pose end
    local v=machine.forward_speed()
    if not valid(v) then v=0 end
    local travel=machine.lever("travel")

    if on and not picking then
        bite=0
        resetCycle()
        parked=false
        u,relief,stalled,warned,ready,picked=0,0,0,false,false,0
        jammed,full,closing=0,false,0
    elseif picking and not on then
        resetCycle()
        attitude=math.max(pose,18)
        -- A pull already behind the lip retains the load. Do not reopen
        -- the rake and make another circuit while the operator lifts.
        if u>=CAGE and u<4 and y<.70 then
            u,closing=math.min(u,3),0
        else
            closing=4
        end
    end
    picking=on

    if picking then
        local ok,contact,inside=pcall(rockContact)
        if not ok then contact,inside=nil,false end
        local read,height=pcall(lipHeight)
        if not read or not valid(height) then height=armHeight(lift,curl) end
        local pushing=travel>.65 and not machine.braking()
        if pushing and ready and v<.12 then stalled=stalled+dt
        elseif v>.25 or not pushing then stalled,warned=0,false end
        if stalled>1.1 then relief=math.min(.45,relief+.22*dt)
        else relief=math.max(0,relief-.16*dt) end
        if stalled>4.5 and not warned then
            say(full and "R30   Hopper is full, go dump it" or contact and "R30   Rock is too big, go around it" or "R30   Comb is stuck, back up or go shallower")
            warned=true
        end
        -- A half-buried stone can surf the tips without crossing the lip.
        -- Only deepen on a moving pass, and never override a depth key.
        if not selected and ready and contact and not inside and relief==0
            and v>.16 and travel>0 and not machine.braking() and abs(handRake)<.06 then
            bite=math.min(.15,bite+.24*dt)
        else
            bite=math.max(0,bite-.35*dt)
        end
        local nose=math.max(0,depth+bite-relief)
        local droop=-deg(math.asin(clamp((nose-.09)/.90,-.15,.35)))
        local error=.03+relief-height
        ready=ready or abs(error)<.08
        drive(hoist,abs(error)>.012 and 3.2*error or 0,lift,-6,52,13,dt)
        drive(tip,.16*(droop-pose),curl,-100,28,26,dt)
        if abs(handRake)>.06 then
            resetCycle()
            advance(dt,1.7*handRake,z,y)
            u=u%LOOP
        elseif ready then
            rakeCycle(dt,v,z,y,contact,inside)
        else
            u=0
        end
        trace=trace-dt
        if trace<=0 then
            trace=1.5
            print(string.format("R30 v=%.2f height=%.3f depth=%.2f u=%.2f over=%.2f rock=%s inside=%s relief=%.2f cycles=%d",
                v,height,nose,u,over,tostring(contact),tostring(inside),relief,picked)..hydraulicTrace("lift_pin"))
        end
    else
        drive(hoist,handLift,lift,-6,52,13,dt)
        if abs(handCurl)>.06 then
            attitude=pose
            drive(tip,handCurl,curl,-100,28,26,dt)
        else
            drive(tip,abs(attitude-pose)>.25 and .14*(attitude-pose) or 0,curl,-100,28,26,dt)
        end
        if abs(handRake)>.06 then
            if parked then u=CAGE end
            parked=false
            over=0
            advance(dt,1.7*handRake,z,y)
            u=u%LOOP
            closing=0
        elseif handCurl<-.06 then
            u,closing,parked=0,0,false
        elseif closing>0 then
            closing=closing-dt
            if u<CAGE or u>CAGE+.15 then
                advance(dt,1.6,z,y)
                if u>=LOOP then u=u-LOOP end
            else
                closing=0
            end
        end
    end
    if parked then
        shoulder:ask(0,1)
        elbow:ask(0,1)
        return
    end
    local tz,ty=along(u)
    local ta,tb=anglesFor(tz,ty)
    drive(shoulder,(ta-a)*8/62,a,-60,95,62,dt)
    drive(elbow,(tb-b)*8/95,b,-80,78,95,dt)
end
