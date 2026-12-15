-- One AUTO engagement can cross any number of ridges and hollows.
local active, previousGap = false, nil
local highTime, lowTime, levelTime, feed = 0, 0, 0, 0
local traceTime = 0

local function pauseMaterial()
    highTime, lowTime, levelTime, feed, previousGap = 0, 0, 0, 0, nil
end

local function resetPass()
    pauseMaterial()
    resetRelief()
    resetClimb()
    forgetGrade()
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
    -- All forward speeds qualify. Reject a lost reference or a sudden
    -- jump, then allow the new patch to qualify without another keypress.
    if v <= 0 or not gap or math.abs(gap) > 2.5
        or (previousGap and math.abs(gap - previousGap) > .15) then
        pauseMaterial()
        return "paused"
    end
    previousGap = gap
    -- Contact can persist over a hollow. Only sustained high ground
    -- reverses the ejector. Force alone must never command retraction.
    local high = gap <= -.045
    local low = gap >= (feed > 0 and .035 or .07)
    highTime = high and highTime + dt or 0
    lowTime = low and lowTime + dt or 0
    levelTime = (math.abs(gap) < .035 and force < 1000) and levelTime + dt or 0

    -- The apron is slow. Leave it open across short neutral patches.
    -- A long level stretch closes it for hauling. No lever requests on pause.
    if highTime >= .12 or lowTime >= .12 then
        if gate < 36 then machine.ram("open"):ask(1, 1) end
    elseif levelTime >= 1.25 and gate > 1 then
        machine.ram("open"):ask(-1, 1)
    end

    -- The gap is target minus terrain. Subtract the native error to get
    -- knife clearance. A knife below target can still be clear of the dirt.
    local clearance, lastFeed = gap - err, feed
    feed = 0
    if lowTime >= .12 then
        if gate < 30 then return "opening" end
        if stroke >= 2.46 then return "extended" end
        if rise > 0 then return "relief" end
        if force >= heavyCut then return "heavy-cut" end
        if clearance < -.08 then return "buried" end
        -- Width cancels in the volume ratio. Use up to the standard
        -- 0.39 m/s ram speed, even when a faster pass needs more flow.
        local demand = math.min(1, gap * v / (1.25 * .39))
        feed = math.min(demand, lastFeed + 2.5 * dt)
        machine.ram("unload"):ask(feed, 1)
        return "fill"
    end
    if highTime >= .25 and stroke > .015 then
        machine.ram("unload"):ask(-1, 1)
        return "retract"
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
    if traceTime <= 0 and (v > 0 or travel >= .70) and type(print) == "function" then
        traceTime = 1
        print(string.format("PS14-auto gap=%s v=%.2f cut=%.0f rise=%.3f err=%.3f gate=%.1f stroke=%.3f feed=%.2f lead=%.3f action=%s",
            gap and string.format("%.3f", gap) or "?", v, cut, rise, err, gate, stroke, feed, lead, action))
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
