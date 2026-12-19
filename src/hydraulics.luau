-- Read optional channels independently. Unavailable readings must never
-- block a manual command or substitute for a measured zero.
local function hydraulicReading(fn,joint)
    if type(fn)~="function" then return end
    local ok,n
    if joint then ok,n=pcall(fn,joint) else ok,n=pcall(fn) end
    if ok and type(n)=="number" and math.abs(n)<1e6 then return n end
end

local function pumpBusy()
    local load=hydraulicReading(machine.pump_load)
    return load and load>=.95 and load<=1.01
end

-- Only format at the vehicle's normal trace interval. Rates and requests
-- are raw game values, which may differ in sign from normalized edge lift.
local function hydraulicTrace(joint)
    local function sample(fn,name)
        local n=hydraulicReading(fn,name)
        return n and string.format("%.3f",n) or "?"
    end
    return " pump="..sample(machine.pump_load).." drive="..sample(machine.drive_load)
        .." ask="..sample(machine.joint_ask,joint).." rate="..sample(machine.joint_speed,joint)
end
