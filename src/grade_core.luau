-- Shared by PS14 and G14. Each machine maps positive effort to a rising edge.
-- This state belongs to this vehicle only and lasts for one AUTO engagement.
local previousError, persistence = nil, 0
local function forgetGrade()
    previousError, persistence = nil, 0
end

local function usable(v)
    return type(v) == "number" and v == v and math.abs(v) < 10000
end

local function readGrade(hold, locked)
    local e = hold:error()
    local cross = 0
    if locked then cross = hold:cross_error() end
    return e, cross
end

-- Height is target minus actual at the centre. Native cross error has
-- the opposite convention: actual minus target rise over the full width.
-- Each result is positive when that end needs to lift.
local function gradeEnds(height, cross)
    return height - .5*cross, height + .5*cross
end

local function gradeDemand(hold, locked, dt, gain)
    local ok, e, cross = pcall(readGrade, hold, locked)
    if not ok or not usable(e) or not usable(cross) then
        forgetGrade()
        hold:let_go()
        return nil
    end
    if math.abs(e) <= .003 then
        forgetGrade()
        return 0, e, cross
    end

    -- Ease in a small correction for sustained lag. Back off when closing
    -- on the target. Never accumulate a position demand against a travel stop.
    if previousError and e*previousError > 0 and usable(dt) and dt > 0 and dt <= .12
        and math.abs(e-previousError) < .04 and math.abs(e)*gain < 1 then
        local closing = (math.abs(previousError)-math.abs(e))/dt
        persistence = math.clamp(persistence + dt*(closing > .008 and -8 or 4), 0, 1)
    else
        persistence = 0
    end
    previousError = e
    local effort = gain * e
    local extra = math.clamp(effort * .5, -.10, .10)
    return math.clamp(effort + persistence*extra, -1, 1), e, cross
end
