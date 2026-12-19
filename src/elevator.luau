-- A single full-width flight follows a closed path on two hydraulic slides.
-- Joint feedback advances each phase. Only the loaded stroke travels aft
-- through the incoming material in machine coordinates (-Z, rising in Y).
local pickup = false
local carried,carrying=false,false
local phase, timer, start, cooldown, stalls = "park", 0, nil, 0, 0
local haul, drop, wasEngaged
local function phaseTo(nextPhase)
    if phase == nextPhase then return end
    phase, timer, start = nextPhase, 0, nil
    carrying=false
end

local function flightPosition()
    local h,d = machine.joint("haul"),machine.joint("drop")
    if not usable(h) or not usable(d) or h<-.03 or d<-.03 or h>1.18 or d>.68 then
        return nil,nil
    end
    return h,d
end

-- The extended plate reaches Z=-.252. A parked flight reaches -.212.
-- Allow early take-up while parking, then require clearance. Reverse is
-- always available, including after a failed slide reading.
local function plateDemand(demand,stroke)
    if demand>0 then
        if not haul or not usable(stroke) then return false end
        if stroke>=1.25 and (haul>.012 or drop>.012) then return false end
    end
    machine.ram("unload"):ask(demand,1)
    return true
end

local function flightStep(dt)
    if not haul or not usable(dt) or dt<=0 or dt>.12 then
        phaseTo("park")
        return
    end
    cooldown=math.max(0,cooldown-dt)
    local engaged=grade:engaged()
    if engaged~=wasEngaged then
        stalls,cooldown,wasEngaged=0,0,engaged
        phaseTo("park")
    end
    if cooldown>0 or stalls>=2 then return end
    if not pickup and (phase=="lower" or phase=="carry") then phaseTo("park") end
    if phase=="park" then
        if drop>.012 then phaseTo("lift")
        elseif haul>.012 then phaseTo("return")
        elseif pickup then phaseTo("lower")
        else return end
    end
    if phase=="lower" and drop>=.638 then phaseTo("carry") end
    if phase=="carry" and haul>=1.138 then
        carried=carried or carrying
        stalls=0
        phaseTo("lift")
    end
    if phase=="lift" and drop<=.012 then phaseTo("return") end
    if phase=="return" and haul<=.012 then
        phaseTo("park")
        return
    end

    local vertical=phase=="lower" or phase=="lift"
    local axis=vertical and "plunge" or "convey"
    local pos=vertical and drop or haul
    local rate=vertical and 1.25 or 1.65
    local target=phase=="lower" and .65 or phase=="carry" and 1.15 or 0
    local direction=target>0 and 1 or -1
    start=start or pos
    timer=timer+dt
    if timer>=.40 then
        if (pos-start)*direction<.02 then
            stalls=stalls+1
            phaseTo("park")
            cooldown=.65
            if stalls==2 then notice("PS14   Elevator stalled, cycle grade hold") end
            return
        end
        timer,start=0,pos
    end
    local demand=math.clamp((target-pos)/(rate*math.max(dt,.07)),-1,1)
    machine.ram(axis):ask(demand,1)
end
