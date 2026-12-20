-- The tractor owns the lift and auxiliary ram. Only the locked trailer
-- profile interprets auxiliary buttons. Lift position alone is never a hitch.
local hoist,gate=machine.ram("hoist"),machine.ram("gate")
local trace,stroke,timeout,previous=0,0,0,0
local armed,holdReverse,attached=false,false,false
local stable,armTime,manualTime=0,0,0

local function valve(ram,hand,pos,limit,rate,dt)
    local lead=math.max(dt,.09)*rate
    ram:ask(math.clamp(hand,math.clamp(-pos/lead,-1,0),math.clamp((limit-pos)/lead,0,1)),1)
end

-- B16 cross-gate profile. Keep these settings local to one attachment.
local setting,filtered,held=6,0,0
local spreading,closing,moving=false,false,false
local function resetGate()
    spreading,closing,moving=false,false,false
    setting,filtered,held=6,0,0
end

local function show()
    machine.toast(string.format("B16   Spread %s   %d/20",spreading and "ON" or "OFF",setting))
end

local function belly(dt,g,speed,v)
    local door=machine.lever("door")
    local toggle=machine.pressed("spread")
    filtered=filtered+(math.max(v,0)-filtered)*math.min(1,dt/.20)
    local more,less=machine.pressed("more"),machine.pressed("less")
    if more~=less then
        setting=math.clamp(setting+(more and 1 or -1),1,20)
        show()
    end
    if toggle then
        if spreading then
            spreading,closing=false,true
            show()
        elseif speed>4 then
            machine.toast("B16   Slow to 14 km/h")
        else
            spreading,closing=true,false
            show()
        end
    end
    if math.abs(door)>.03 then
        -- A short tap feathers the gate after the free stroke. A held
        -- command still reaches full travel. Closing always has full flow.
        if spreading then spreading=false show() end
        closing=false
        held=door>0 and g>.65 and held+dt or 0
        if held>0 and held<.42 then door=door*.24 end
    else
        door,held=0,0
        if spreading then
            -- Stop and reverse close the gate. Take up only free stroke at
            -- rest. These are ram positions, not guaranteed road depths.
            moving=v>(moving and .10 or .22) and speed<=4 and machine.lever("travel")>=-.03
            local target=.36
            if moving then
                target=math.clamp(.84+.04*setting+.14*(filtered-1),.81,1.81)
            end
            door=math.clamp((target-g)/.075,-1,1)
        elseif closing then
            if g<.005 then closing=false else door=-1 end
        end
    end
    if not spreading then moving=false end
    return speed>4 and math.min(door,0) or door
end

local function channel(name)
    local ok,value=pcall(machine.lever,name)
    if ok and type(value)=="number" and value==value then return value end
end

local function receiverContact()
    for _,hit in ipairs(machine.body("saddle"):contacts()) do
        if hit.body=="saddle" and hit.other_body=="chassis" and
           (hit.machine=="delivered_sc_b16" or hit.machine=="sc_b16") then return true end
    end
    return false
end

local function cancel()
    armed,holdReverse,stroke=false,false,0
end

function step(dt)
    if not (dt>0 and dt<=.12 and machine.occupied() and machine.running()) then
        cancel()
        resetGate()
        previous,stable,manualTime,attached=0,0,0,false
        hoist:ask(0,1)
        gate:ask(0,1)
        return
    end
    local h,g=machine.joint("fifth"),machine.joint("outlet")
    local speed,v=math.abs(machine.speed()),machine.forward_speed()
    local hand=machine.lever("lift")
    local command=hand>.65 and 1 or (hand<-.65 and -1 or 0)
    local tap=command~=0 and command~=previous
    previous=command
    local status=channel("pf_hreg")
    local native=status==30 or status==31 or status==32 or status==33
    local raw=native and channel("pf_hraw") or machine.lever("travel")
    -- The guide only chooses a receiver for pickup. During a tow the
    -- physical pin is authoritative even when the socket is out of view.
    local link=native and channel("pf_link") or nil
    local connected=link==1 or link==2 or link==3
    local locked=link==1 or link==2
    local seated=status==33
    if not native then
        local ok,contact=pcall(receiverContact)
        stable=ok and contact and h>.56 and stable+dt or 0
        if armed then cancel() end
    else stable=0 end
    local present=locked or stable>=.16
    if attached and not present then
        attached=false
        resetGate()
        machine.toast("C600   Trailer released - auxiliary off")
    end
    if tap and command<0 then
        if speed<=.18 then
            cancel()
            stroke,timeout=-1,10
            resetGate()
        elseif not connected then
            cancel()
            machine.toast("C600   Pickup cancelled - stop to lower")
        else machine.toast("C600   Stop to release") end
    elseif tap and command>0 and speed<=2.5 then
        cancel()
        if native and not connected then
            if link==0 then
                armed,armTime=true,45
                machine.toast("C600   Pickup armed - reverse slowly")
            else machine.toast("C600   Fifth wheel unavailable - check Mac fleet plugin") end
        elseif speed<=.18 then stroke,timeout=1,8 end
    end
    manualTime=armed and status==30 and command>0 and speed<.18 and manualTime+dt or 0
    if manualTime>=1 then
        armed,stroke,timeout=false,1,8
        machine.toast("C600   Manual lift")
    end
    if armed then
        armTime=armTime-dt
        if armTime<=0 or speed>3 or (stroke==0 and raw>.1) then
            cancel()
            machine.toast("C600   Pickup cancelled")
        elseif stroke==0 then
            channel("pf_harm")
            if status==31 and v<-.55 then channel("pf_slow") end
            if status==32 or seated or connected then
                channel("pf_halt")
                if speed<.18 then stroke,timeout=1,7 end
            elseif h>.005 and speed<.18 then
                stroke,timeout=-1,7
            end
        end
    end
    if holdReverse and raw>=-.03 then holdReverse=false end
    if holdReverse then channel("pf_halt") end
    if stroke~=0 then
        timeout=timeout-dt
        if timeout<=0 or (not armed and speed>.25) then
            cancel()
            machine.toast("C600   Lift interrupted - stop and retry")
        elseif stroke<0 then
            if armed then channel("pf_halt") end
            -- S closes the plunger first. Wait for confirmation before
            -- lowering. A moving truck never queues an unlock for later.
            if connected then
                if g<.005 and speed<.18 then channel("pf_free") end
            elseif g<.006 and h<=.005 then
                stroke=0
                machine.toast(armed and "C600   Reverse slowly" or "C600   Saddle down")
            end
        else
            if armed then
                channel("pf_park")
                channel("pf_halt")
                if not connected then
                    if seated and speed<.18 and g<.005 then
                        if channel("pf_lock")~=1 then
                            cancel()
                            machine.toast("C600   No lock - lower with S and retry")
                        end
                    elseif status~=32 and not seated then
                        cancel()
                        machine.toast("C600   Outside socket - lower with S")
                    end
                end
            end
            if stroke>0 and g<.006 and h>=.915 and (not armed or locked) then
                holdReverse=armed and raw<-.03
                armed,stroke=false,0
                if not present then machine.toast("C600   Saddle raised - no lock") end
            end
        end
    end
    if not attached and present and stroke==0 and not armed then
        attached=true
        machine.toast(not native and "B16   Contact only - no lock" or
            (link==2 and "B16   Locked - Q E gate / slash spread" or "C600   Trailer locked"))
    end
    local door=0
    if attached and stroke==0 and not armed and (link==2 or not native) then
        door=belly(dt,g,speed,v)
    elseif g>.004 then door=-1 end
    local lift=stroke
    if speed>.25 or g>.005 or door>0 or (stroke<0 and connected) then lift=0 end
    valve(hoist,lift,h,.92,.38,dt)
    valve(gate,door,g,1.86,.58,dt)
    trace=trace-dt
    if trace<=0 then
        trace=(armed or stroke~=0) and .25 or 1
        print(string.format("C600 v=%.2f saddle=%.3f gate=%.3f lift=%.2f door=%.2f spread=%d forward=%.2f sensor=%s joint=%s armed=%s attached=%s",
            speed,h,g,lift,door,spreading and setting or 0,v,tostring(status),tostring(link),tostring(armed),tostring(attached)))
    end
end
