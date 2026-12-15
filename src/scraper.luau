local grade = machine.grade("road")
local lift = machine.ram("height")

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
    local effort, err = gradeDemand(grade, false, dt, 10)
    if effort == nil then return end
    -- Trunnion rotation is positive knife-down.
    lift:ask(-effort, 1)
    return err
end
