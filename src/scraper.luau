local grade = machine.grade("road")
local lift = machine.ram("height")
-- One role per AUTO engagement. Only a fresh engagement can enter loading
-- or start fill calibration. "manual" keeps grade hold and manual ejection.
local phase = "off"

local function number(v)
    return type(v) == "number" and v == v and math.abs(v) < 1000000
end

local function notice(s)
    if type(machine.toast) == "function" then pcall(machine.toast, s) end
end

local function loadLog(s)
    if type(print) == "function" then pcall(print, "PS14-load " .. s) end
end

-- Temporary lift above the selected target, in metres. The native hold and
-- sticks are read-only. Keep the offset specific to this scraper's trunnion.
local rise, slow, traceTime, rollback = 0, 0, 0, 0
local announced, anchor, recovery = false, nil, 0
local function endLoading(why)
    if phase ~= "load" then return end
    phase = "manual"
    rise, slow, traceTime, announced, anchor, recovery = 0, 0, 0, false, nil, 0
    rollback = 0
    forgetGrade()
    loadLog("off " .. why)
    if why ~= "grade released" then notice("PS14   Grade only") end
end

local function traceLoad(drive, cut, v, travel, err)
    local sample = string.format("drive=%.3f cut=%.1f speed=%.2f travel=%.2f rise_mm=%.1f edge_above_mm=%.1f",
        drive, cut, v, travel, rise * 1000, -err * 1000)
    if machine.pump_load and machine.rpm then
        sample = sample .. string.format(" pump=%.3f rpm=%.0f", machine.pump_load(), machine.rpm())
    end
    loadLog(sample)
end

local function updateLoading(dt, err)
    if not number(dt) or dt <= 0 or dt > .12 then return "time step" end
    if not machine.occupied() or not machine.running() then return "seat or engine" end
    local brake, door, hand = machine.lever("stop"), machine.lever("door"), machine.lever("pusher")
    if not number(brake) or not number(door) or not number(hand) then return "controls" end
    if brake > .05 or machine.braking() ~= false then return "brake" end
    if door < -.05 or math.abs(hand) > .05 then return "manual apron or ejector" end
    local gate, stroke = machine.joint("gate"), machine.joint("push")
    if not number(gate) or gate < 30 or gate > 39 then return "apron" end
    if not number(stroke) or stroke < -.03 or stroke > .12 then return "ejector" end

    local travel, v = machine.lever("travel"), machine.forward_speed()
    local drive, cut = machine.drive_load(), machine.cut_force()
    if not number(travel) or not number(v) or not number(drive) or not number(cut)
        or drive < 0 or drive > 1 or math.abs(travel) > 1 then return "invalid reading" end
    rollback = v < -.08 and rollback + dt or 0
    if travel < -.05 or v <= -.20 or rollback >= .15 or (v < -.08 and travel < .70) then
        return "reverse"
    end
    if phase == "off" then
        if v < .12 or travel <= .05 then return "start rolling forward" end
        phase = "load"
        notice("PS14   Load assist ready")
        loadLog("ready")
    end

    -- A pinned edge can unload the drive while the pump works at full load.
    -- Allow suspension bounce around zero, but never fight a reverse command.
    if travel >= .70 and math.abs(cut) > 143500 and v < .70 then
        slow = slow + dt
        if slow >= .20 then
            -- Catch up to the actual edge once. Otherwise a deeply buried
            -- scraper can still be commanded DOWN throughout the whole stall.
            if not anchor then
                anchor = math.clamp(-err, 0, .55)
                rise = math.max(rise, anchor)
            end
            local limit = anchor + .060
            if slow > .80 and v < .20 then limit = anchor + .15 end
            if rise < limit then rise = math.min(limit, rise + .14 * dt) end
            recovery = .35
            if not announced then
                notice("PS14   Easing cut")
                loadLog("easing cut")
                announced = true
                traceTime = 0
            end
        end
    else
        slow = 0
        recovery = math.max(0, recovery - dt)
        if recovery == 0 then
            anchor = nil
            rise = math.max(0, rise - .055 * dt)
        end
    end

    -- Sparse readings for first-pass calibration, even if relief never fires.
    traceTime = traceTime - dt
    if traceTime <= 0 then
        traceTime = 1
        pcall(traceLoad, drive, cut, v, travel, err)
    end
end

-- Adapt just the error read by the shared controller. Its deadband, response
-- and release rules stay identical, with one lift request per step.
local rawError
local loadingGrade = {
    error = function()
        return rawError + rise
    end,
    let_go = function() grade:let_go() end
}

local function holdEdge(dt)
    if not grade:engaged() then
        forgetGrade()
        return
    end
    if math.abs(machine.lever("lift")) > .10 then
        forgetGrade()
        grade:let_go()
        return
    end
    if phase == "load" then
        local valid, e = pcall(readGrade, grade, false)
        if not valid or not usable(e) then
            forgetGrade()
            grade:let_go()
            return
        end
        rawError = e
        local ok, why = pcall(updateLoading, dt, e)
        if not ok or why then endLoading(tostring(why)) end
    end
    local effort, err = gradeDemand(phase == "load" and loadingGrade or grade, false, dt, 10)
    if effort == nil then return end
    -- Trunnion rotation is positive knife-down.
    lift:ask(-effort, 1)
    return err
end
