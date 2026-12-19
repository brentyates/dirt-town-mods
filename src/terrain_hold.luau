-- Adapter for the optional Mac sampler. Both sources feed the same
-- grade_core controller. No synthetic sticks, throttle or hydraulic calls.
local function terrainHold(name)
    local native=machine.grade(name)
    local mode={smoothing=false}
    local waiting=false
    local height,bank
    local function message(text)
        if type(machine.toast)=="function" then pcall(machine.toast,text) end
    end
    local function stop(text)
        local changed=mode.smoothing or waiting
        mode.smoothing,waiting=false,false
        height,bank=nil,nil
        if text then message(text) end
        return changed
    end
    function mode:engaged()
        return self.smoothing or native:engaged()
    end
    function mode:locked()
        return self.smoothing or native:locked()
    end
    function mode:error()
        if self.smoothing then return height end
        return native:error()
    end
    function mode:cross_error()
        if self.smoothing then return bank end
        return native:cross_error()
    end
    function mode:let_go()
        if self.smoothing or waiting then stop("Smooth off")
        else native:let_go() end
    end
    local function sample()
        local status=machine.lever("pf_smon")
        if status==30 then
            return status,machine.lever("pf_smel"),machine.lever("pf_smbk")
        end
        return status
    end
    -- Return true when changing reference, to clear the old pass history.
    function mode:update(dt,override)
        local press=machine.pressed and machine.pressed("smooth")
        local active=waiting or self.smoothing
        if not active and not press then return false end
        if not usable(dt) or dt<=0 or dt>.12 or not machine.running() or not machine.occupied()
            or (machine.is_copy and machine.is_copy()) then return stop() end
        if active and (press or native:engaged()) then return stop("Smooth off") end
        local speed,travel=machine.forward_speed(),machine.lever("travel")
        if override or not usable(speed) or not usable(travel) or speed<-.20 or travel<-.05
            or math.abs(machine.lever("lift"))>.06 or math.abs(machine.lever("bank"))>.06 then
            return stop("Smooth off")
        end
        local ok,status,h,b=pcall(sample)
        if not ok or (status~=29 and status~=30) then
            return stop("Smooth unavailable - check Mac fleet plugin")
        end
        if press then
            if native:engaged() then native:let_go() end
            waiting=true
            return true
        end
        -- The first request schedules a site sample. A gap after that
        -- releases immediately, even if the next site tick would recover.
        if status~=30 or not usable(h) or not usable(b) or math.abs(h)>=1.5 or math.abs(b)>=2 then
            return stop("Smooth off - check terrain and blade height")
        end
        if waiting then message("Smooth on - follow terrain") end
        height,bank=h,b
        self.smoothing,waiting=true,false
        return false
    end
    return mode
end
