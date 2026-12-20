-- The tractor owns the lift and auxiliary ram. Only the seated trailer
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
    local seated=status==33
    if not native then
        local ok,contact=pcall(receiverContact)
        seated=ok and contact
        if armed then cancel() end
    end
    stable=seated and h>.56 and stable+dt or 0
    if (not seated or h<.56) and attached then
        attached=false
        resetGate()
        machine.toast("C600   Trailer released - auxiliary off")
    end
    if tap and command<0 then
        cancel()
        if speed<=.25 then
            stroke,timeout=-1,8
            resetGate()
        else machine.toast("C600   Assist off - stop to lower") end
    elseif tap and command>0 and speed<=2.5 then
        cancel()
        if native and not seated then
            armed,armTime=true,45
            machine.toast("C600   Pickup armed - reverse slowly / S cancels")
        elseif speed<=.25 then
            stroke,timeout=1,8
        end
    end
    -- An unrecognised fifth-wheel trailer can still be lifted manually.
    -- Its presence does not grant access to a particular trailer profile.
    manualTime=armed and status==30 and command>0 and speed<.18 and manualTime+dt or 0
    if manualTime>=1 then
        armed,stroke,timeout=false,1,8
        machine.toast("C600   Manual lift")
    end
    if armed then
        armTime=armTime-dt
        if armTime<=0 or speed>3 or raw>.1 then
            cancel()
            machine.toast("C600   Pickup cancelled")
        elseif stroke==0 then
            channel("pf_harm")
            if status==31 and v<-.55 then channel("pf_slow") end
            if status==32 or seated then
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
        if armed and stroke<0 then channel("pf_halt") end
        if armed and stroke>0 then
            channel("pf_halt")
            if status~=32 and not seated then
                cancel()
                machine.toast("C600   Pin moved outside socket - S to reset")
            end
        end
        if timeout<=0 or (not armed and speed>.25) then
            cancel()
            machine.toast("C600   Lift interrupted - stop and retry")
        elseif g<.006 and stroke<0 and h<=.005 then
            stroke=0
            machine.toast(armed and "C600   Reverse slowly" or "C600   Saddle down")
        elseif g<.006 and stroke>0 and h>=.915 then
            holdReverse=armed and raw<-.03
            armed,stroke=false,0
            if not seated then machine.toast("C600   Saddle up - no seated trailer detected") end
        end
    end
    if not attached and stable>=.16 and stroke==0 and not armed then
        attached=true
        machine.toast("B16   Pin seated - pull gently / Q E gate / slash spread")
    end
    -- No input from an empty or unknown receiver can command the outlet.
    -- Retract before release and immediately on losing the seated signal.
    local door=0
    if attached and stroke==0 and not armed then
        door=belly(dt,g,speed,v)
    elseif g>.004 then door=-1 end
    local lift=stroke
    if speed>.25 or g>.005 or door>0 then lift=0 end
    valve(hoist,lift,h,.92,.38,dt)
    valve(gate,door,g,1.86,.58,dt)
    trace=trace-dt
    if trace<=0 then
        trace=(armed or stroke~=0) and .25 or 1
        print(string.format("C600 v=%.2f saddle=%.3f gate=%.3f lift=%.2f door=%.2f spread=%d forward=%.2f sensor=%s armed=%s attached=%s",
            speed,h,g,lift,door,spreading and setting or 0,v,tostring(status),tostring(armed),tostring(attached)))
    end
end
