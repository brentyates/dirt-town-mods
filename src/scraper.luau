local grade = machine.grade("road")
local lift = machine.ram("height")

local function number(v)
    return type(v) == "number" and v == v and math.abs(v) < 1000000
end

local function notice(s)
    if type(machine.toast) == "function" then pcall(machine.toast, s) end
end

-- Mac grade hold samples the lowest point on the bowl. These are the
-- lower corners in the centre plane of each box relative to the knife.
-- Higher boxes cannot win with the bowl upright.
local corners = {
    {0, 0, -.45}, {0, .020, -2.950},
    {1.476, .075, -2.943}, {-1.476, .075, -2.943},
    {1.476, .075, -.051}, {-1.476, .075, -.051}
}
local sample, baseX, baseY, baseZ, slope
local lastX, lastY, lastZ
local terrainShift, switchFrames = 0, 0
local function resetSurvey()
    terrainShift, switchFrames = 0, 0
    sample, baseX, slope, lastX = nil, nil, nil, nil
end

local function vectorOK(v)
    return number(v.x) and number(v.y) and number(v.z)
end

local function knifeError(native, lockedCross)
    local bowl = machine.body("bowl")
    local p, u, f = bowl:position(), bowl:up(), bowl:forward()
    if not vectorOK(p) or not vectorOK(u) or not vectorOK(f) or u.y < .70 or u.y > 1.001 then
        return nil
    end
    local rx, ry, rz = u.y*f.z-u.z*f.y, u.z*f.x-u.x*f.z, u.x*f.y-u.y*f.x
    local span = math.sqrt(rx*rx + rz*rz)
    if span < .65 or span > 1.001 then return nil end
    local index, dx, dy, dz = 0, 0, 0, 0
    for i, c in ipairs(corners) do
        local y = c[1]*ry + c[2]*u.y + c[3]*f.y
        if y < dy then
            index, dy = i, y
            dx = c[1]*rx + c[2]*u.x + c[3]*f.x
            dz = c[1]*rz + c[2]*u.z + c[3]*f.z
        end
    end
    local x, y, z = p.x+.48*u.x, p.y+.48*u.y, p.z+.48*u.z
    local sx, sy, sz = x+dx, y+dy+native, z+dz
    rx, rz = rx/span, rz/span
    -- Native cross error is the difference in end heights over 3 m.
    local cross = lockedCross
    if not cross then
        local ok, value = pcall(grade.cross_error, grade)
        cross = ok and usable(value) and value or 3*ry
    end
    local bank = math.clamp(ry - cross/3, -.6, .6)
    local across = bank / math.sqrt(1-bank*bank)

    -- Measure the change in surveyed elevation, not chassis pitch or
    -- terrain. A change of contact can move the sample nearly 3 m in a
    -- single frame. Allow up to three physics updates for the held
    -- target to catch up before using it as a fresh baseline.
    if lastX and (math.abs(x-lastX) + math.abs(z-lastZ) > 2) then resetSurvey() end
    if sample ~= index then
        sample, baseX = index, nil
        switchFrames = slope and 3 or 0
    elseif baseX then
        local mx, mz = sx-baseX, sz-baseZ
        local run = rx*mz-rz*mx
        local rise = sy-baseY - across*(rx*mx+rz*mz)
        if math.abs(rise) > .5*math.abs(run)+.035 then
            baseX = nil -- offset change or discontinuity
        elseif math.abs(run) >= .55 then
            local measured = math.clamp(rise/run, -.5, .5)
            slope = slope and slope + .65*(measured-slope) or measured
            baseX = nil
        end
    end
    if not baseX and switchFrames == 0 then baseX, baseY, baseZ = sx, sy, sz end
    if not slope then return native, lockedCross or 0 end
    local gx, gz = across*rx-slope*rz, across*rz+slope*rx
    -- Approximate the small horizontal shift of the terrain query on
    -- a finished grade. The actual soil slope is unavailable.
    terrainShift = .48*(gx*u.x+gz*u.z)
    local target = sy - gx*dx - gz*dz
    if switchFrames > 0 then
        local predicted = lastY + gx*(x-lastX) + gz*(z-lastZ)
        if math.abs(target-predicted) > .06 then target = predicted end
        switchFrames = switchFrames - 1
    end
    lastX, lastY, lastZ = x, target, z
    return lastY-y, cross
end

-- The rear carrier turns about -Z relative to the pan. With both rear
-- tyres planted, positive stroke raises the +X (left) end of the knife.
-- Use measured end error, not the axle angle, to follow a banked road.
local function crossValve(cross, dt)
    local angle = machine.joint("rear_mount")
    if not usable(angle) or math.abs(angle)>10 then return nil end
    if not usable(dt) or dt<=0 or dt>.12 or math.abs(cross)<=.005 then return 0,angle end
    local span = 5*math.max(.10,dt)
    local demand = math.clamp(-8*cross,-1,1)
    return math.clamp(demand, math.min(0,(-9-angle)/span), math.max(0,(9-angle)/span)),angle
end

-- The native target and sticks stay read-only. Relief uses the actual
-- knife error, never the temporary offset used to lift out of a stall.
local rise, slow, anchor, recovery = 0, 0, nil, 0
local rollback, announced = 0, false
local pinned, contact = 0, 0
local descentHold = 0
local recentSpeed, fading, losing = 0, 0, false
-- Start easing before a stall. Keep the ejector's independent cut
-- interlock unchanged so a lighter bite doesn't also change spreading.
local easeForce, pinnedDelay = 112750, .35
local biteLift, approach = 0, 0

local function resetRelief()
    pinned, contact, descentHold = 0, 0, 0
    recentSpeed, fading, losing = 0, 0, false
    biteLift, approach = 0, 0
    if rise > 0 then forgetGrade() end
    rise, slow, anchor, recovery, rollback = 0, 0, nil, 0, 0
end

local function relieve(dt, err, travel, v, force, gap, previousGap, roadInfo)
    biteLift = 0
    -- A pinned knife can unload the drive and rock the chassis through zero.
    rollback = v < -.08 and rollback + dt or 0
    if v <= -.20 or rollback >= .15 or (v < -.08 and travel < .70) then
        resetRelief()
        rollback=.15  -- stay released until the machine stops rolling back
        return
    end
    local driving = travel >= .70
    -- A measured rise in the travel path can ease entry into a ridge.
    -- Never lower the knife to chase a forecast or change the survey.
    local target=0
    if roadInfo and driving and v>.10 and gap and roadInfo.ahead
        and roadInfo.distance<=v*.85 and roadInfo.ahead<-.12 and gap>roadInfo.ahead+.06 then
        target=math.clamp((-roadInfo.ahead-.12)*.30,0,.045)
    end
    approach=approach+math.clamp(target-approach,-.09*dt,.18*dt)
    -- When the selected grade is buried under a ridge, take a moving
    -- cut before resorting to stall relief. Let the knife take more
    -- in soft material and ease out as load rises or travel slows.
    if driving and v>=0 and gap and gap>=-2.5 and gap<-.10 and err<0
        and force>=15000 and gap-err<-.015
        and previousGap and math.abs(gap-previousGap)<=.15 then
        local bite=.045+.04*math.clamp(v-.4,0,1.5)
            +.10*math.clamp(1-force/160000,0,1)
        biteLift=math.max(0,math.min(-gap-bite,-err+.035))
    end
    -- A spinning wheel can lose contact and briefly unload the knife.
    -- Require a sustained loss of progress for the larger rescue lift.
    local clear = not workingEdge(roadInfo,force,gap and gap-err) or
        (gap and gap>=.07 and gap-err>.025 and rise==0 and not (roadInfo and roadInfo.grid))
    contact = driving and not clear and .25 or math.max(0, contact-dt)
    -- Once pinned, unloading the knife alone is not recovery. Wait for
    -- ground speed or release of forward power, within the lift limit.
    pinned = driving and v < .25 and (contact > 0 or pinned >= pinnedDelay) and pinned+dt or 0
    slow = driving and force > easeForce and v < 1.10 and slow+dt or 0
    -- A loaded knife can stop travel before the drive load climbs.
    -- Track a decaying speed peak only under sustained forward demand.
    recentSpeed = driving and math.max(v, recentSpeed-dt) or 0
    local collapsing = driving and not clear and (not gap or gap<.07 or gap<err-.025)
        and v>=0 and v<1.65
        and recentSpeed-v>=.35 and force>=20000
    fading = collapsing and fading+dt or 0
    losing = fading>=.08
    local stuck = pinned >= pinnedDelay
    -- Let the chassis settle after it breaks free. A change in target
    -- height can exceed the stored lift even with the knife still pinned.
    descentHold = driving and (stuck and .35 or pinned>0 and .06 or math.max(0,descentHold-dt)) or 0
    if slow >= .12 or stuck or losing or (roadInfo and roadInfo.strain and not clear) then
        if not anchor then
            anchor = math.clamp(-err, 0, .55)
            rise = math.max(rise, anchor)
        end
        local limit = anchor + (stuck and .52 or .060)
        if rise < limit then rise = math.min(limit, rise + (stuck and .27 or .14)*dt) end
        recovery = .35
        if not announced then
            notice("PS14   Easing cut")
            announced = true
        end
    else
        recovery = math.max(0, recovery - dt)
        if recovery == 0 then
            -- A renewed cut during recovery belongs to the same lift.
            -- Re-anchoring on the raised knife stacks successive offsets.
            rise = math.max(0, rise - (rise > .060 and .10 or .055)*dt)
            if rise == 0 then anchor = nil end
        end
    end
end

-- Estimate how fast the target is climbing relative to the scraper's
-- supports. Remove the knife's own movement from the change in error.
-- The PS14 linkage moves the edge about 0.32 m per 6 degrees of trunnion.
local lastAngle, lastError, climb, lead = nil, nil, 0, 0
local function resetClimb()
    lastAngle, lastError, climb, lead = nil, nil, 0, 0
end

local function followClimb(dt, err, v, angle)
    if v <= 0 or rise > 0 then resetClimb() return end
    if not angle then resetClimb() return end
    if lastAngle then
        local change = err - lastError - (angle - lastAngle) * (.32 / 6)
        -- Reject stick changes, large jolts and implausible joint motion.
        if math.abs(change) > .60 * dt or math.abs(angle-lastAngle) > 8 * dt then
            climb = 0
        else
            climb = climb + dt / (.12 + dt) * (change / dt - climb)
        end
    end
    lastAngle, lastError = angle, err
    -- Only anticipate a sustained rise. Never drive the lip deeper or
    -- change the surveyed target used for material handling.
    lead = err >= -.003 and math.clamp((climb - .01) * .23, 0, .055) or 0
end

-- Both paths share gradeDemand. Only this machine has an inverted trunnion.
local rawError, endLift, nativeError
local easedGrade = {
    error = function() return rawError + math.max(endLift, rise, biteLift, approach) + lead end,
    let_go = function() grade:let_go() end
}

-- Stop requesting flow into a hard stop. A deeply buried road can
-- still be approached in shallow cuts, even without a usable drive load.
local function limitTrunnion(effort, angle, err, gap, dt)
    if gap and err < -.85 and effort < 0 then
        local clearance = gap-err
        local extra = math.max(0, rise-(anchor or 0))
        -- Apply the rescue lift above the shallow cut on a buried road.
        local target = -clearance-.08
        effort = math.max(effort, math.clamp(10*(target+extra),-1,1))
    end
    if descentHold>0 then effort=math.max(0,effort) end
    if angle then
        -- At most one remaining step of travel, in either direction.
        local span = 6*math.max(.06,dt)
        return math.clamp(effort, math.min(0,(angle-13.04)/span),
                                 math.max(0,(angle+1.86)/span))
    end
    return effort
end
