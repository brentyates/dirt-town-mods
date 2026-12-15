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
local rise, slow, traceTime = 0, 0, 0
local announced = false
local function endLoading(why)
    if phase ~= "load" then return end
    phase = "manual"
    rise, slow, traceTime, announced = 0, 0, 0, false
    forgetGrade()
    loadLog("off " .. why)
    if why ~= "grade released" then notice("PS14   Grade only") end
end

local function traceLoad(drive, cut, v, travel)
    local sample = string.format("drive=%.3f cut=%.1f speed=%.2f travel=%.2f rise_mm=%.1f",
        drive, cut, v, travel, rise * 1000)
    if machine.pump_load and machine.rpm then
        sample = sample .. string.format(" pump=%.3f rpm=%.0f", machine.pump_load(), machine.rpm())
    end
    loadLog(sample)
end

local function updateLoading(dt)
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
    if travel < -.05 or v < -.08 then return "reverse" end
    if phase == "off" then
        if v < .12 or travel <= .05 then return "start rolling forward" end
        phase = "load"
        notice("PS14   Load assist ready")
        loadLog("ready")
    end

    -- Trial threshold assumes cut force and the configured 205 kN rimpull
    -- share units. Drive load excludes pump demand. No direct slip estimate.
    if travel >= .70 and drive > .90 and math.abs(cut) > .70 * 205000 and v >= 0 and v < .70 then
        slow = math.min(.20, slow + dt)
        if slow >= .20 then
            rise = math.min(.060, rise + .060 * dt)
            if not announced then
                notice("PS14   Easing cut")
                loadLog("easing cut")
                announced = true
                traceTime = 0
            end
        end
    else
        slow = 0
        rise = math.max(0, rise - .025 * dt)
    end

    -- Sparse readings for first-pass calibration, even if relief never fires.
    traceTime = traceTime - dt
    if traceTime <= 0 then
        traceTime = 1
        pcall(traceLoad, drive, cut, v, travel)
    end
end

-- Adapt just the error read by the shared controller. Its deadband, response
-- and release rules stay identical, with one lift request per step.
local loadingGrade = {
    error = function()
        local e = grade:error()
        if usable(e) then return e + rise end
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
        local ok, why = pcall(updateLoading, dt)
        if not ok or why then endLoading(tostring(why)) end
    end
    local effort, err = gradeDemand(rise > 0 and loadingGrade or grade, false, dt, 10)
    if effort == nil then return end
    -- Trunnion rotation is positive knife-down.
    lift:ask(-effort, 1)
    return err
end
