local grade = machine.grade("road")
local lift = machine.ram("height")

local function number(v)
    return type(v) == "number" and v == v and math.abs(v) < 1000000
end

local function notice(s)
    if type(machine.toast) == "function" then pcall(machine.toast, s) end
end

-- The native target and sticks stay read-only. Relief uses the actual
-- knife error, never the temporary offset used to lift out of a stall.
local rise, slow, anchor, recovery = 0, 0, nil, 0
local rollback, announced = 0, false

local function resetRelief()
    if rise > 0 then forgetGrade() end
    rise, slow, anchor, recovery, rollback = 0, 0, nil, 0, 0
end

local function relieve(dt, err, travel, v, force)
    -- A pinned knife can unload the drive and rock the chassis through zero.
    rollback = v < -.08 and rollback + dt or 0
    if v <= -.20 or rollback >= .15 or (v < -.08 and travel < .70) then
        resetRelief()
        return
    end
    if travel >= .70 and force > 143500 and v < .70 then
        slow = slow + dt
        if slow >= .20 then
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
                announced = true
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
end

-- Both paths share gradeDemand. Only this machine has an inverted trunnion.
local rawError
local easedGrade = {
    error = function() return rawError + rise end,
    let_go = function() grade:let_go() end
}
