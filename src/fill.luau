-- One AUTO engagement can cross any number of ridges and hollows.
local active, previousGap = false, nil
local highTime, lowTime, levelTime, feed = 0, 0, 0, 0
local traceTime = 0
-- No bowl volume sensor. Track estimated material as equivalent metres of
-- ejector travel, using the same 1.25 m layer height as the spread demand.
local available, lastStroke, returning, idleTime = 0, nil, true, 0
local minimumLoad = .20  -- about 0.75 m3 at the 3 m mouth

local function pauseMaterial()
    idleTime = 0
    highTime, lowTime, levelTime, feed, previousGap = 0, 0, 0, 0, nil
end

local function resetPass()
    pauseMaterial()
    resetRelief()
    resetClimb()
    forgetGrade()
    available, lastStroke, returning = 0, nil, true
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
    return h + .48 * up + err
end

local function speed()
    if type(machine.forward_speed) == "function" then return machine.forward_speed() end
    local b = machine.body("tractor")
    local v, f = b:velocity(), b:forward()
    return (v.x*f.x + v.z*f.z) / math.max(.1, math.sqrt(f.x*f.x + f.z*f.z))
end

local function handleMaterial(dt, err, gap, v, force, gate, stroke)
    -- Spend only measured forward travel. Returning the ram creates
    -- space, never material. Each new engagement begins with a full return.
    if lastStroke and stroke > lastStroke then
        available = math.max(0, available - (stroke - lastStroke))
    end
    lastStroke = stroke
    if stroke >= 2.46 then available = 0 end
    local ready = available >= minimumLoad or (feed > 0 and available > .001)
    returning = stroke > .015 and (returning or not ready)
    -- Finish the return across bumps, hollows and a stationary start.
    -- It needs no ground estimate. Brake and reverse still take precedence.
    if returning and v >= 0 then machine.ram("unload"):ask(-1, 1) end
    if v <= 0 or not gap or math.abs(gap) > 2.5
        or (previousGap and math.abs(gap - previousGap) > .15) then
        pauseMaterial()
        if returning and v >= 0 then return "retract" end
        return "paused"
    end
    previousGap = gap
    local high = gap <= -.045
    local low = gap >= (feed > 0 and .035 or .07)
    local clearance = gap - err
    local cutting = force >= 1000 and clearance < 0 and gap < .035
    highTime = high and highTime + dt or 0
    lowTime = low and lowTime + dt or 0
    levelTime = (math.abs(gap) < .035 and force < 1000) and levelTime + dt or 0

    -- Integrate the strip swept by a working knife. Limit depth to the
    -- cut face height and wait for an open apron and a retracted plate.
    if cutting and gate >= 20 and stroke <= .015 then
        local depth = math.min(-clearance, .12)
        available = math.min(2.46, available + depth * v * dt / 1.25)
    end
    -- The apron is slow. Leave it open across short neutral patches.
    -- A long level stretch closes it for hauling. No lever requests on pause.
    if available < minimumLoad or cutting or highTime >= .12 or lowTime >= .12 then
        if gate < 36 then machine.ram("open"):ask(1, 1) end
    elseif levelTime >= 1.25 and gate > 1 then
        machine.ram("open"):ask(-1, 1)
    end

    local lastFeed = feed
    feed = 0
    if returning then return "retract" end
    -- Default to loading. After a short neutral patch finish retracting
    -- even if the next ridge is too short to get the ram all the way home.
    local blocked = rise > 0 or force >= heavyCut or clearance < -.08
    idleTime = ((not low or blocked) and stroke > .015) and idleTime + dt or 0
    if idleTime >= .25 then
        returning = true
        machine.ram("unload"):ask(-1, 1)
        return "retract"
    end
    if not ready then return "collect" end
    if lowTime >= .12 then
        if gate < 30 then return "opening" end
        if rise > 0 then return "relief" end
        if force >= heavyCut then return "heavy-cut" end
        if clearance < -.08 then return "buried" end
        -- Width cancels in the volume ratio. Use up to the standard
        -- 0.39 m/s ram speed, even when a faster pass needs more flow.
        local demand = math.min(1, gap * v / (1.25 * .39), available / (.39 * dt))
        feed = math.min(demand, lastFeed + 2.5 * dt)
        machine.ram("unload"):ask(feed, 1)
        return "fill"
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
    local brake, travel = machine.lever("stop"), machine.lever("travel")
    if not number(brake) or not number(travel) or math.abs(travel) > 1
        or brake > .05 or machine.braking() ~= false or travel < -.05 then return false end
    local v, cut = speed(), machine.cut_force()
    local gate, stroke = machine.joint("gate"), machine.joint("push")
    if not number(v) or not number(cut) or not number(gate) or gate < -2 or gate > 39
        or not number(stroke) or stroke < -.03 or stroke > 2.53 then return false end

    if not active then
        active = true
        notice("PS14   Auto cut & fill")
    end
    local force = math.abs(cut)
    relieve(dt, err, travel, v, force)
    followClimb(dt, err, v)
    local ok, gap = pcall(gapAtKnife, err)
    if not ok then gap = nil end
    local action = handleMaterial(dt, err, gap, v, force, gate, stroke)

    traceTime = traceTime - dt
    if traceTime <= 0 and (v > 0 or travel >= .70 or returning) and type(print) == "function" then
        traceTime = 1
        print(string.format("PS14-auto gap=%s v=%.2f cut=%.0f rise=%.3f err=%.3f gate=%.1f stroke=%.3f feed=%.2f lead=%.3f est_m3=%.2f action=%s",
            gap and string.format("%.3f", gap) or "?", v, cut, rise, err, gate, stroke, feed, lead, available * 3.75, action))
    end
    return true
end

function step(dt)
    if not grade:engaged() then resetPass() return end
    local ok, err = pcall(readGrade, grade, false)
    if not ok or not usable(err) or math.abs(machine.lever("lift")) > .10 then
        resetPass()
        grade:let_go()
        return
    end
    -- A failed optional sensor or a brake pauses work, leaving grade usable.
    local valid, status = pcall(work, dt, err)
    if valid and status == "manual" then
        resetPass()
        grade:let_go()
        return
    end
    if not valid or not status then
        pauseMaterial()
        resetRelief()
        resetClimb()
    end
    rawError = err
    local effort = gradeDemand(easedGrade, false, dt, 10)
    if effort then lift:ask(-effort, 1) end
end
