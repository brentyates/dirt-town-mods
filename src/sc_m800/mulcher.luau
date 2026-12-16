-- Prairie Breaker M800. Control the physical shaft and boom on the host.
-- The world resolves tree contact, root failure and log fracture.
local shaft = machine.axis("shaft.drive")
local lift = machine.ram("hoist")
local head = machine.body("head")
local carrier = machine.body("carrier")
local phase, speed, clearance = 0, 0, .045
local bog, recovery, floorAngle, trace = 0, 0, nil, 0
local riding = false
local clamp, abs = math.clamp, math.abs
local function valid(n)
    return type(n)=="number" and n==n and abs(n)<1000000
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
    riding=false
end

function step(dt)
    if not valid(dt) or dt<=0 or dt>.12 then
        resetCut()
        speed=0
        shaft:set(phase,0)
        lift:ask(0,1)
        return
    end
    local manual = machine.lever("lift")
    local on = machine.lever("mulch")>.5
    local available = machine.occupied() and machine.running()
    local angle, twist = machine.joint("boom"), machine.joint("shaft.flex")
    if not valid(angle) or not valid(twist) or not valid(manual) then
        available=false
        manual,twist=0,0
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

    -- Positive X rotation carries wood down the face and back underneath.
    -- Limit tip travel per tick, reduce demand under shaft deflection, and
    -- stop winding the coupling if the rotor is wedged against a trunk.
    local aim = on and math.min(960,24/dt)*clamp((29-abs(twist))/16,0,1) or 0
    speed=speed+clamp(aim-speed,-1900*dt,880*dt)
    speed=math.min(speed,24/dt,math.max(0,(30-abs(twist))/dt))
    phase=(phase+speed*dt+180)%360-180
    shaft:set(phase,speed)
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
    local loaded=abs(twist)>12 or (valid(drive) and drive>.84)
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
    -- With no reliable sample, lower from travel height under power
    -- before floating. A raised clearance setting or a jam takes over.
    riding=not gap and not floorAngle and clearance<=.046 and (riding or nominal<.09)
    if riding then lift:float() else lift:ask(request,1) end
    trace=trace-dt
    if trace<=0 then
        trace=1
        print(string.format("M800 requested_rpm=%.1f twist=%.1f boom=%.2f gap=%s lift=%.2f relief=%s",
            speed/6,twist,angle,gap and string.format("%.3f",gap) or (riding and "float" or "nominal"),
            riding and 0 or request,tostring(floorAngle~=nil)))
    end
end
