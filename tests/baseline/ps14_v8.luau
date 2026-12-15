-- One target supplied by Dirt Town. Manual lift always has priority.
local grade = machine.grade("road")
local lift = machine.ram("height")

function step(dt)
    if not grade:engaged() then
        return
    end

    if math.abs(machine.lever("lift")) > 0.10 then
        grade:let_go()
        return
    end

    -- A positive height error requests a raise. The PS14's positive
    -- trunnion angle tips the knife down, so invert the valve demand.
    local errorM = grade:error()
    if type(errorM) ~= "number" or errorM ~= errorM or math.abs(errorM) == math.huge then
        grade:let_go()
        return
    end
    if math.abs(errorM) <= 0.003 then
        lift:ask(0, 1)
        return
    end
    -- Proportional correction at the normal rated ram speed.
    lift:ask(math.clamp(-10 * errorM, -1, 1), 1)
end
