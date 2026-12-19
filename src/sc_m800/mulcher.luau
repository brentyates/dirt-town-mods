-- Prairie Breaker M800. Control the physical shaft and boom on the host.
-- The world resolves tree contact, root failure and log fracture.
local motor = machine.ram("coupling")
local lift = machine.ram("hoist")
local head = machine.body("head")
local drum = machine.body("drum")
local carrier = machine.body("carrier")
local clearance = .045
local direction, previous, rpm, blocked, startAngle = 1, nil, 0, 0, nil
local bog, recovery, floorAngle, trace = 0, 0, nil, 0
local pressing, stopped, entry, retry = 0, 0, nil, 0
local bankStall,terrainHold=0,0
local treeSteps, woodSteps, peakForce, firstHit = 0, 0, 0, true
local clamp, abs = math.clamp, math.abs
local function valid(n)
    return type(n)=="number" and n==n and abs(n)<1000000
end

-- The shaft has one powered axis. Each stroke crosses nearly three
-- teeth on every ring. Leave room for deceleration before the stops.
local function driveDrum(dt,angle)
    local rate=0
    if previous then
        rate=(angle-previous)/dt
        rpm=rpm+(rate/6-rpm)*math.min(1,dt/.09)
        blocked=blocked+dt
    end
    previous=angle
    -- Check net progress over a window, ignoring impacts that shake
    -- the drum back and forth without advancing through the wood.
    startAngle=startAngle or angle
    local jam=blocked>=.30 and (angle-startAngle)*direction<45*blocked
    local old=direction
    -- A jam near the start of a stroke may ask to back into a stop.
    if angle>=132 then direction=-1
    elseif angle<=-132 then direction=1
    elseif jam then direction=-direction end
    local reversed=direction~=old
    -- A pinned shaft can show a high instantaneous rate as it shakes.
    -- Require net travel beyond the +/-2 degree vibration test as well.
    local advancing=not reversed and direction>0 and rate>90 and angle-startAngle>4
    if reversed or blocked>=.30 then blocked,startAngle=0,angle end
    motor:ask(direction,1)
    return jam,reversed,advancing
end

-- One tooth can hit wood while another bears on the ground. Count each
-- kind once per step. Never infer a hit from material, proximity or a jam.
local function drumContact()
    local rows=drum:contacts()
    if type(rows)~="table" then return end
    local tree,wood,peak=false,false,0
    for _,hit in ipairs(rows) do
        if type(hit)=="table" and hit.body=="drum" and not hit.machine
            and (hit.against=="tree" or hit.against=="wood") then
            if hit.against=="tree" then tree=true else wood=true end
            local f=hit.force
            if type(f)=="table" and valid(f.x) and valid(f.y) and valid(f.z) then
                f=math.sqrt(f.x*f.x+f.y*f.y+f.z*f.z)
            end
            if valid(f) and f>peak then peak=f end
        end
    end
    return tree,wood,peak
end

-- Sample only on a slow, loaded approach. Record which non-cutting
-- body takes the reaction even when the tooth contact list is empty.
local function strongest(body)
    local kind,peak="none",0
    for _,hit in ipairs(body:contacts()) do
        local f=hit.force
        if type(f)=="table" then f=math.sqrt(f.x*f.x+f.y*f.y+f.z*f.z) end
        if valid(f) and f>peak then kind,peak=hit.against or "unknown",f end
    end
    return string.format("%s:%.0f",kind,peak)
end

local function reportWedge(roll)
    print(string.format("M800 contact roll=%.3f head=%s carrier=%s drum=%s",
        roll,strongest(head),strongest(carrier),strongest(drum)))
end

-- A body height is only useful at the head. Some builds return the
-- machine datum instead. Reject that sample and the missing terrain
-- fallback. Use the nominal pin geometry on level tracks in that case.
local function measure()
    local live,version=pcall(machine.lever,"pf_m800")
    if live and version==13 then
        local teeth,skids,ahead=machine.lever("pf_mtip"),machine.lever("pf_mski"),machine.lever("pf_mfwd")
        if valid(teeth) and valid(skids) and valid(ahead) then
            return teeth,skids,ahead,hydraulicReading(machine.lever,"pf_mrol")
        end
    end
    local p, base = head:position(), carrier:position()
    local h = head:height()
    if not valid(h) or not valid(p.y) or h==p.y or h<-.25 or h>2.5 then return end
    local dx,dy,dz = p.x-base.x,p.y-base.y,p.z-base.z
    if dx*dx+dy*dy+dz*dz<4 then return end
    return h-.45
end

local function resetCut()
    bankStall,terrainHold=0,0
    bog,recovery,floorAngle,trace=0,0,nil,0
    direction,previous,rpm,blocked,startAngle=1,nil,0,0,nil
    pressing,stopped,entry,retry=0,0,nil,0
    treeSteps,woodSteps,peakForce,firstHit=0,0,0,true
    motor:ask(0,1)
end

function step(dt)
    if not valid(dt) or dt<=0 or dt>.12 then
        resetCut()
        lift:ask(0,1)
        return
    end
    local manual = machine.lever("lift")
    local on = machine.lever("mulch")>.5
    local available = machine.occupied() and machine.running()
    local angle, actual = machine.joint("boom"), machine.joint("shaft.flex")
    local sensors=valid(angle) and valid(actual) and valid(manual)
    if on and (not sensors or not available or abs(manual)>.06) then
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

    if not on then
        resetCut()
        lift:ask(available and valid(manual) and manual or 0,1)
        return
    end

    local jam,reversed,advancing=driveDrum(dt,actual)
    if reversed then pressing=0 end
    local ok,gap,skids,ahead,bank=pcall(measure)
    if not ok or not valid(gap) then gap,skids,ahead=nil,nil,nil end
    local roll=skids and valid(bank) and abs(bank)<=1 and abs(bank) or 0
    local rad=math.rad(angle)
    local nominal=1.20-.56*math.cos(rad)+1.84*math.sin(rad)-.45
    local v=machine.forward_speed()
    local travel,steer=machine.lever("travel"),abs(machine.lever("steering"))
    -- Keep the driver's intent for stall detection while the native
    -- feed control temporarily trims the travel lever on a log.
    local pedal=skids and travel>0 and hydraulicReading(machine.lever,"pf_mped")
    local effort=valid(pedal) and pedal<=1 and math.max(pedal,travel) or travel
    local pulling=valid(v) and v>-.25 and v<.20 and effort>.65
        and not machine.braking()
    local backing=valid(v) and abs(v)<.08 and travel<-.65 and not machine.braking()
    local read,tree,wood,force=pcall(drumContact)
    local availableRows=read and tree~=nil
    if not availableRows then tree,wood,force=false,false,0 end
    if tree then treeSteps=treeSteps+1 end
    if wood then woodSteps=woodSteps+1 end
    peakForce=math.max(peakForce,force)
    local timber=tree or wood
    local straight=pulling and steer<.2
    local working=gap or nominal
    if skids then
        -- Keep both soles just clear. Anticipate an uphill step while
        -- feeding, but never chase a drop with the nose of the machine.
        working=math.min(gap,skids+.025)
        if travel>.12 and not machine.braking() and not timber then
            working=math.min(working,math.max(working-.30,ahead+.07))
        end
    end
    local pivot=steer>.18 and abs(travel)<.15 and not machine.braking()
    local rough=clamp((roll-.09)/.21,0,1)
    local target=pivot and math.max(.21+.10*rough,clearance) or clearance
    -- When one track is riding high, retain boom travel to climb the
    -- next shoulder. Let the drum settle onto a confirmed log.
    local crossing=rough>0 and not timber and (travel>.1 or pivot)
    if crossing then target=math.max(target,.045+.055*rough) end
    local error=target-working
    if skids then
        local reserve=crossing and .15*rough or 0
        error=math.max(error,clearance-.045+reserve-nominal)
    end
    local request=abs(error)>.012 and clamp(11*error,-.57,1) or 0
    -- If the native scan drops out for a few ticks on a slope, do not
    -- immediately dive toward the flat-ground setting.
    terrainHold=skids and .25 or math.max(0,terrainHold-dt)
    if terrainHold>0 and not skids then request=math.max(0,request) end
    local drive=machine.drive_load()
    local blockedTravel=straight and timber and v<.07 and force>=1000
    local slipping=false
    if blockedTravel then
        local belts,l,r=pcall(machine.track_speed)
        local slower=belts and valid(l) and valid(r) and math.min(l,r) or 0
        slipping=slower>.06 and v<.5*slower
        request=math.max(0,request)
    end
    -- Individual teeth briefly clear a trunk. Decay the evidence between
    -- hits, but never start a lift without fresh contact on this tick.
    if blockedTravel then stopped=math.min(.45,stopped+dt)
    elseif straight and v<.07 then stopped=math.max(0,stopped-dt)
    else stopped=0 end
    local near=timber or working<clearance+.12 or (crossing and angle<0)
    bog=straight and near and valid(drive) and drive>.84 and bog+dt or 0
    -- At low speed the hydrostatic drive can reach full pull without
    -- demanding full power. Allow a steering correction while climbing.
    -- Lift in two steps, bounded from the original bite, then ease back in.
    bankStall=(pulling or (backing and skids~=nil)) and steer<.55 and not timber and (near or bankStall>.4)
        and v<.08 and bankStall+dt or 0
    retry=math.max(0,retry-dt)
    if jam then
        -- Actual shaft failure remains independent of carrier relief.
        -- Never command a drop into the jam if the bank has already
        -- forced the head above the normal 24 degree relief ceiling.
        floorAngle=math.max(angle,math.min(24,math.max(floorAngle or angle,angle+6)))
        recovery=.45
    elseif bankStall>.4 or bog>.35 or (blockedTravel and stopped>=(slipping and .18 or .40)) then
        -- Anchor the limit to the initial bite. Repeated timber samples
        -- must not ratchet a rotating head up to the transport stop.
        entry=entry or angle
        local rise=bankStall>1.05 and 10 or ((bankStall>.4 or bog>.35) and 5 or 3)
        floorAngle=math.max(floorAngle or entry,math.min(24,entry+rise))
        recovery,retry=.32,.75
    elseif floorAngle then
        recovery=math.max(0,recovery-dt)
        if recovery==0 then floorAngle=floorAngle-5*dt end
        if floorAngle<=angle-2 then floorAngle=nil end
    end
    if not floorAngle and retry==0 then entry=nil end
    local press=false
    if not blockedTravel and retry==0 and not floorAngle and advancing and pressing<.18
        and valid(v) and v>=-.05 and machine.lever("travel")>=0 and abs(machine.lever("steering"))<.2
        and request==0 and clearance<=.046
        and working>.025 and not machine.braking() and timber then
        pressing=pressing+dt
        request=-.12
        press=true
    end
    if floorAngle then
        request=math.max(request,clamp((floorAngle-angle)*.75,-.32,1))
        if recovery>0 then request=math.max(0,request) end
    end
    if (angle>=29.9 and request>0) or (angle<=-7.4 and request<0) then request=0 end
    -- A missing sample is common on Mac. Carry the head at the selected
    -- pin height instead of floating it into the lower stop.
    lift:ask(request,1)
    trace=trace-dt
    if trace<=0 or reversed or (press and pressing==dt) or (firstHit and timber) then
        if pulling or backing or pivot then pcall(reportWedge,roll) end
        trace=1
        if timber then firstHit=false end
        print(string.format("M800 shaft=%.1f direction=%d measured_rpm=%.1f kmh=%.2f boom=%.2f gap=%s%s lift=%.2f jam=%s relief=%s press=%s sensor=%s tree_steps=%d wood_steps=%d peak_force=%.0f blocked=%.2f slip=%s",
            actual,direction,rpm,valid(v) and v*3.6 or 0,angle,gap and string.format("%.3f",gap) or "nominal",
            skids and string.format(" skid=%.3f ahead=%.3f",skids,ahead) or "",
            request,tostring(jam),tostring(floorAngle~=nil),tostring(press),
            availableRows and "rows" or "unavailable",treeSteps,woodSteps,peakForce,stopped,tostring(slipping))
            ..hydraulicTrace("boom"))
        treeSteps,woodSteps,peakForce=0,0,0
    end
end
