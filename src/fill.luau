-- One AUTO engagement can cross any number of ridges and hollows.
local active, previousGap = false, nil
local highTime, lowTime, levelTime, feed = 0, 0, 0, 0
local traceTime = 0
local interrupted, outside, warned = 0, 0, false
local currentGap, fastHaul
-- The game exposes no retained volume. Confirm a moving cut, then
-- keep that evidence until a complete push or manual takeover.
local swept, cuttingTime, returning, idleTime = 0, 0, true, 0
local minimumCut = .18
local heavyCut = 143500
local function hasLoad()
    return swept >= minimumCut and cuttingTime >= .45
end

local function pauseMaterial()
    idleTime, interrupted = 0, 0
    highTime, lowTime, levelTime, feed, previousGap = 0, 0, 0, 0, nil
end

local function resetPass()
    pauseMaterial()
    resetRelief()
    resetClimb()
    forgetGrade()
    resetSurvey()
    resetRoad()
    swept, cuttingTime, returning = 0, 0, true
    active, announced, traceTime = false, false, 0
    outside, warned, fastHaul = 0, false, false
end

local function gapAtKnife(err)
    local bowl = machine.body("bowl")
    local y, h, up = bowl:position().y, bowl:height(), bowl:up().y
    -- Mac height is clearance at the model origin. Without terrain it
    -- returns y. The knife centre is 48 cm up the bowl's local Y axis.
    if not number(y) or not number(h) or h == y or not number(up) or up < .70 or up > 1.001 then
        return nil
    end
    return h + .48 * up - terrainShift + err
end

local function speed()
    if type(machine.forward_speed) == "function" then return machine.forward_speed() end
    local b = machine.body("tractor")
    local v, f = b:velocity(), b:forward()
    return (v.x*f.x + v.z*f.z) / math.max(.1, math.sqrt(f.x*f.x + f.z*f.z))
end

local function handleMaterial(dt, err, gap, v, force, gate, stroke, roadInfo)
    if stroke >= 2.46 then swept, cuttingTime = 0, 0 end
    returning = stroke > .015 and (returning or not hasLoad())
    -- A brief jump must not reverse a loaded push. On a prolonged
    -- interruption make room for the next cut without declaring it empty.
    local distant = gap and math.abs(gap)>2.5
    local jump = gap and previousGap and math.abs(gap-previousGap)>.15
    if v<=0 or not gap or distant or jump then
        highTime, lowTime, levelTime, feed, idleTime = 0,0,0,0,0
        previousGap = jump and not distant and gap or nil
        interrupted = v>=0 and interrupted+dt or 0
        if stroke>.015 and interrupted>=.75 then returning=true end
        if returning and v>=0 then
            machine.ram("unload"):ask(-1, 1)
            return "retract"
        end
        return distant and "far" or "paused"
    end
    previousGap, interrupted = gap, 0
    local high = gap <= -.045
    local low = gap >= (feed > 0 and .035 or .07)
    local clearance = gap - err
    local grid=roadInfo and roadInfo.grid
    local buried=grid and grid.clearance<-.08 or clearance<-.08
    local cutting = force >= 1000 and clearance < .025 and gap < .035
    highTime = high and highTime + dt or 0
    lowTime = low and lowTime + dt or 0
    levelTime = (math.abs(gap) < .035 and force < 1000) and levelTime + dt or 0

    -- Contact can be intermittent, and the terrain query can see a
    -- freshly shaved surface. Bound the force-based allowance to 5 cm.
    if cutting and gate >= 20 and stroke <= .015 and v > .05 then
        local depth = math.clamp(math.max(-clearance, math.min(.05, force/800000)), 0, .12)
        cuttingTime = cuttingTime + dt
        swept = math.min(minimumCut, swept + 3*depth*v*dt)
    end
    local ready = hasLoad()
    -- The apron can prepare early, but a prediction never starts ejection.
    local upcoming=roadInfo and roadInfo.ahead and math.abs(roadInfo.ahead)>.075
    local shoulder=roadInfo and (roadInfo.left>0 or roadInfo.right>0)
    local confirmed=roadInfo and not roadInfo.inferred and roadInfo.ahead and roadInfo.ahead>.07
        and roadInfo.distance<=v*.85 and not shoulder
    -- Keep confirmation within about 32 cm at speed when the front
    -- row also sees a hollow. No preview alone can move the plate.
    local fast=math.clamp((v-2.3)/3,0,1)
    fastHaul=v>=3 or (fastHaul and v>2.6)
    local delay=confirmed and math.clamp(.32/v,.04,.065) or (.12-.035*fast)
    -- The apron is slow. Leave it open across short neutral patches.
    -- At travel speed, keep enough opening for a quick return to filling.
    if not ready or cutting or upcoming or highTime >= .12 or lowTime >= delay then
        if gate < 36 then machine.ram("open"):ask(1, 1) end
    elseif levelTime >= 1.25 then
        if fastHaul then
            if gate<31 then machine.ram("open"):ask(1,1)
            elseif gate>33 then machine.ram("open"):ask(-1,1) end
        elseif gate>1 then machine.ram("open"):ask(-1,1) end
    end

    local lastFeed = feed
    feed = 0
    local blocked = rise > 0 or force >= heavyCut or buried or (shoulder and force>=15000)
    if returning then
        if not ready or lowTime < delay or blocked or gate < 30 then
            machine.ram("unload"):ask(-1, 1)
            return "retract"
        end
        returning=false
    end
    idleTime = ((not low or blocked) and stroke > .015) and idleTime + dt or 0
    if idleTime >= ((high or blocked or cutting) and .25 or 1.25) then
        returning = true
        machine.ram("unload"):ask(-1, 1)
        return "retract"
    end
    if not ready then return "collect" end
    if lowTime >= delay then
        if gate < 30 then return "opening" end
        if rise > 0 then return "relief" end
        if force >= heavyCut then return "heavy-cut" end
        if shoulder and force>=15000 then return "edge-cut" end
        if buried then return "buried" end
        -- Partial loads can sit in the last metre near the mouth.
        -- Take up the space behind them, then meter the remaining stroke
        -- by forward speed and deficit, within the stock ram flow.
        local takeup = stroke < 1.50
        local deficit=gap
        if roadInfo and roadInfo.ahead and roadInfo.distance<=v*.85 then
            -- Blend toward the next measured deficit without pre-feeding a hole.
            deficit=math.clamp(.7*gap+.3*roadInfo.ahead,.5*gap,1.25*gap)
        end
        if grid and grid.rear then
            -- The trailing row sees the result of earlier delivery. Taper
            -- above grade and ease up toward full flow if a deficit remains.
            deficit=deficit*math.clamp(1+grid.rear*1.5,.65,1.15)
        end
        if shoulder then deficit=deficit*.60 end
        local demand = takeup and 1 or math.min(1, deficit*v/(1.25*.39))
        feed = math.min(demand, lastFeed + (6+6*fast)*dt)
        machine.ram("unload"):ask(feed, 1)
        return takeup and "takeup" or "fill"
    end
    return "hold"
end

local function work(dt, err, angle)
    if not number(dt) or dt <= 0 or dt > .12 or not machine.occupied() or not machine.running() then
        return false
    end
    local hand, door = machine.lever("pusher"), machine.lever("door")
    if not number(hand) or not number(door) then return false end
    if math.abs(hand) > .05 or math.abs(door) > .05 then return "manual" end
    local brake, travel = machine.lever("stop"), travelInput()
    if not number(brake) or not number(travel) or math.abs(travel) > 1 then return false end
    if brake > .05 or machine.braking() ~= false then
        brakeRoad(dt)
        return "pause"
    end
    local v, cut = speed(), machine.cut_force()
    local gate, stroke = machine.joint("gate"), machine.joint("push")
    if not number(v) or not number(cut) or not number(gate) or gate < -2 or gate > 39
        or not number(stroke) or stroke < -.03 or stroke > 2.53 then return false end

    local force = math.abs(cut)
    local roadInfo=scanRoad(grade,dt,"bowl","bridge",1.5,.48,0,err,v,travel,force)
    if travel < -.05 then return "pause" end
    if not active then
        active = true
        notice("PS14   Auto cut & fill")
    end
    local ok, gap = pcall(gapAtKnife, err)
    if not ok then gap = nil end
    if roadInfo and roadInfo.grid then gap=roadInfo.grid.gap end
    currentGap=gap
    local stop = angle and ((angle<=-1.80 and err>.15) or (angle>=12.98 and err<-.15))
    if stop or math.abs(err)>.85 or (gap and math.abs(gap)>2.5) then
        outside=outside+dt
        if outside>=.75 and not warned then
            notice("PS14   Grade out of reach, check target")
            warned=true
        end
    else
        outside=0
        if math.abs(err)<.10 and gap and math.abs(gap)<2 then warned=false end
    end
    relieve(dt, err, travel, v, force, gap, previousGap, roadInfo)
    followClimb(dt, err, v, angle)
    local action = handleMaterial(dt, err, gap, v, force, gate, stroke, roadInfo)

    traceTime = traceTime - dt
    if traceTime <= 0 and (v > 0 or travel >= .70 or returning) and type(print) == "function" then
        traceTime = 1
        local function fmt(value) return value and string.format("%.3f",value) or "?" end
        print(string.format("PS14-auto grid=%s action=%s loaded=%s v=%.2f gap=%s err=%.3f cut=%.0f rise=%.3f gate=%.1f stroke=%.3f feed=%.2f loss=%d strain=%d native=%.3f slope=%s ahead=%s",
            roadInfo and roadInfo.grid and "9" or "off", action,tostring(hasLoad()),v,fmt(gap),err,cut,rise,
            gate,stroke,feed,losing and 1 or 0,roadInfo and roadInfo.strain and 1 or 0,
            nativeError,fmt(slope),fmt(roadInfo and roadInfo.ahead)))
    end
    return true
end

function step(dt)
    pcall(fleetInput,dt)
    if not grade:engaged() then resetPass() return end
    local ok, err = pcall(readGrade, grade, false)
    if not ok or not usable(err) or math.abs(machine.lever("lift")) > .10 then
        resetPass()
        grade:let_go()
        return
    end
    nativeError = err
    local measured, centre, bankLift = pcall(knifeError, err)
    if measured and usable(centre) and usable(bankLift) then
        err, endLift = centre, math.min(.60, bankLift)
    else
        resetSurvey()
        endLift = 0
    end
    -- A failed optional sensor or a brake pauses work, leaving grade usable.
    currentGap=nil
    local read,angle=pcall(machine.joint,"trunnion")
    if not read or not number(angle) then angle=nil end
    local valid, status = pcall(work, dt, err, angle)
    if valid and status == "manual" then
        resetPass()
        grade:let_go()
        return
    end
    if not valid or not status then resetRoad() end
    if not valid or not status or status=="pause" then
        outside=0
        pauseMaterial()
        resetRelief()
        resetClimb()
    end
    rawError = err
    local effort = gradeDemand(easedGrade, false, dt, 10)
    if effort then
        if number(dt) and dt>0 and dt<=.12 then
            effort=limitTrunnion(effort,angle,err,currentGap,dt)
        end
        lift:ask(-effort, 1)
    end
end
