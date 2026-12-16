-- One AUTO engagement can cross any number of ridges and hollows.
local active, previousGap = false, nil
local highTime, lowTime, levelTime, feed = 0, 0, 0, 0
local traceTime = 0
-- The game exposes no retained volume. Confirm a moving cut, then
-- keep that evidence until a complete push or manual takeover.
local swept, cuttingTime, returning, idleTime = 0, 0, true, 0
local minimumCut = .18
local heavyCut = 143500
local function hasLoad()
    return swept >= minimumCut and cuttingTime >= .45
end

local function pauseMaterial()
    idleTime = 0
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
    -- Always home an empty plate. A loaded partial return can be
    -- interrupted only by a confirmed, clear hollow while moving.
    if v <= 0 or not gap or math.abs(gap) > 2.5
        or (previousGap and math.abs(gap - previousGap) > .15) then
        pauseMaterial()
        if returning and v >= 0 then
            machine.ram("unload"):ask(-1, 1)
            return "retract"
        end
        return "paused"
    end
    previousGap = gap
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
    local delay=confirmed and .065 or .12
    -- The apron is slow. Leave it open across short neutral patches.
    -- A long level stretch closes it for hauling. No lever requests on pause.
    if not ready or cutting or upcoming or highTime >= .12 or lowTime >= delay then
        if gate < 36 then machine.ram("open"):ask(1, 1) end
    elseif levelTime >= 1.25 and gate > 1 then
        machine.ram("open"):ask(-1, 1)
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
        feed = math.min(demand, lastFeed + 6 * dt)
        machine.ram("unload"):ask(feed, 1)
        return takeup and "takeup" or "fill"
    end
    return "hold"
end

local function work(dt, err)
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
    relieve(dt, err, travel, v, force, gap, previousGap, roadInfo)
    followClimb(dt, err, v)
    local action = handleMaterial(dt, err, gap, v, force, gate, stroke, roadInfo)

    traceTime = traceTime - dt
    if traceTime <= 0 and (v > 0 or travel >= .70 or returning) and type(print) == "function" then
        traceTime = 1
        print(string.format("PS14-auto gap=%s v=%.2f cut=%.0f rise=%.3f err=%.3f gate=%.1f stroke=%.3f feed=%.2f lead=%.3f native=%.3f slope=%s loaded=%s action=%s biteLift=%.3f ahead=%s strain=%s grid=%s",
            gap and string.format("%.3f", gap) or "?", v, cut, rise, err, gate, stroke, feed, lead, nativeError, slope and string.format("%.3f", slope) or "?",
            tostring(hasLoad()), action, biteLift, roadInfo and roadInfo.ahead and string.format("%.3f",roadInfo.ahead) or "?",
            tostring(roadInfo and roadInfo.strain or false),roadInfo and roadInfo.grid and "9" or "off"))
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
    local valid, status = pcall(work, dt, err)
    if valid and status == "manual" then
        resetPass()
        grade:let_go()
        return
    end
    if not valid or not status then resetRoad() end
    if not valid or not status or status=="pause" then
        pauseMaterial()
        resetRelief()
        resetClimb()
    end
    rawError = err
    local effort = gradeDemand(easedGrade, false, dt, 10)
    if effort then lift:ask(-effort, 1) end
end
