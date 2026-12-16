-- Prairie Breaker M800. Control the physical shaft and boom on the host.
-- The world resolves tree contact, root failure and log fracture.
local shaft = machine.axis("shaft.drive")
local lift = machine.ram("hoist")
local head = machine.body("head")
local drum = machine.body("drum")
local carrier = machine.body("carrier")
local phase, speed, clearance = nil, 0, .045
local previous, rpm, spinTime = nil, 0, 0
local bog, recovery, floorAngle, trace = 0, 0, nil, 0
local clamp, abs = math.clamp, math.abs
local function valid(n)
    return type(n)=="number" and n==n and abs(n)<1000000
end

local function wrap(a)
    return (a+180)%360-180
end

-- shaft.flex is relative to the reads hinge, not the commanded shaft
-- phase. Measure around local X using the drum's up vector in head space.
local function dot(a,b)
    return a.x*b.x+a.y*b.y+a.z*b.z
end
local function rotorAngle()
    local u=drum:up()
    local y,z=dot(u,head:up()),dot(u,head:forward())
    if valid(y) and valid(z) and y*y+z*z>.90 then
        return math.deg(math.atan2(z,y))
    end
end

local function driveDrum(dt,on,actual)
    if previous then
        local measured=wrap(actual-previous)/(6*dt)
        rpm=rpm+(measured-rpm)*math.min(1,dt/.15)
    end
    previous=actual
    spinTime=on and spinTime+dt or 0
    -- Back off to a 40 rpm restart request if the rotor is pinned.
    local aim=on and math.min(960,24/dt,math.max(0,rpm)*6+240) or 0
    speed=clamp(speed+clamp(aim-speed,-1900*dt,880*dt),0,24/dt)
    -- Keep positive torque on a stalled rotor without winding up a full
    -- revolution of error. Reacquire the actual phase on load and stop.
    if not phase or speed==0 then phase=actual end
    phase=wrap(actual+clamp(wrap(phase-actual)+speed*dt,0,24))
    shaft:set(phase,speed)
    return speed/6
end

-- A body height is only useful at the head. Some builds return the
-- machine datum instead. Reject that sample and the missing terrain
-- fallback. Use the nominal pin geometry on level tracks in that case.
local function measure()
    local p, base = head:position(), carrier:position()
    local h = head:height()
    if not valid(h) or not valid(p.y) or h==p.y or h<-.25 or h>2.5 then return end
    local dx,dy,dz = p.x-base.x,p.y-base.y,p.z-base.z
    if dx*dx+dy*dy+dz*dz<4 then return end
    return h-.45
end

local function resetCut()
    bog,recovery,floorAngle,trace=0,0,nil,0
end

function step(dt)
    if not valid(dt) or dt<=0 or dt>.12 then
        resetCut()
        previous,rpm,speed,spinTime=nil,0,0,0
        shaft:set(phase or 0,0)
        phase=nil
        lift:ask(0,1)
        return
    end
    local manual = machine.lever("lift")
    local on = machine.lever("mulch")>.5
    local available = machine.occupied() and machine.running()
    local angle, actual = machine.joint("boom"), rotorAngle()
    if not valid(angle) or not valid(actual) or not valid(manual) then
        available=false
        manual,actual=0,phase or 0
    end
    if on and (not available or abs(manual)>.06) then
        machine.release("mulch")
        on=false
    end
    if available then
        local up, down = machine.pressed("higher"), machine.pressed("lower")
        if up~=down then
            clearance=clamp(clearance+(up and .025 or -.025),.02,.32)
            machine.toast(string.format("M800   Clearance %.1f cm",100*clearance))
        end
    end

    local requested=driveDrum(dt,on,actual)
    if not on then
        resetCut()
        lift:ask(available and manual or 0,1)
        return
    end

    local ok,gap=pcall(measure)
    if not ok or not valid(gap) then gap=nil end
    local rad=math.rad(angle)
    local nominal=1.20-.56*math.cos(rad)+1.84*math.sin(rad)-.45
    local error=clearance-(gap or nominal)
    local request=abs(error)>.012 and clamp(7*error,-.57,1) or 0
    local v=machine.forward_speed()
    local pulling=valid(v) and v>-.12 and v<.20 and machine.lever("travel")>.65
        and not machine.braking()
    local drive=machine.drive_load()
    local loaded=(spinTime>1.2 and rpm<speed/12) or (valid(drive) and drive>.84)
    bog=pulling and loaded and bog+dt or 0
    if bog>.35 then
        floorAngle=math.min(18,math.max(floorAngle or angle,angle)+10*dt)
        recovery=.5
    elseif floorAngle then
        recovery=math.max(0,recovery-dt)
        if recovery==0 then floorAngle=floorAngle-5*dt end
        if floorAngle<=angle-2 then floorAngle=nil end
    end
    if floorAngle then request=math.max(request,clamp((floorAngle-angle)*.75,-1,1)) end
    if (angle>=29.9 and request>0) or (angle<=-7.4 and request<0) then request=0 end
    -- A missing sample is common on Mac. Carry the head at the selected
    -- pin height instead of floating it into the lower stop.
    lift:ask(request,1)
    trace=trace-dt
    if trace<=0 then
        trace=1
        print(string.format("M800 requested_rpm=%.1f measured_rpm=%.1f kmh=%.2f boom=%.2f gap=%s lift=%.2f relief=%s",
            requested,rpm,valid(v) and v*3.6 or 0,angle,gap and string.format("%.3f",gap) or "nominal",
            request,tostring(floorAngle~=nil)))
    end
end
