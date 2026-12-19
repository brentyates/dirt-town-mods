local hoist,gate=machine.ram("hoist"),machine.ram("gate")
local trace,setting,filtered,held=0,6,0,0
local spreading,closing,moving=false,false,false
local stroke,timeout,previous=0,0,0

local function valve(ram,hand,pos,limit,rate,dt)
    local lead=math.max(dt,.09)*rate
    ram:ask(math.clamp(hand,math.clamp(-pos/lead,-1,0),math.clamp((limit-pos)/lead,0,1)),1)
end

local function show()
    machine.toast(string.format("B16   Spread %s   %d/20",spreading and "ON" or "OFF",setting))
end

function step(dt)
    if not (dt>0 and dt<=.12 and machine.occupied() and machine.running()) then
        if spreading then closing=true end
        spreading,moving,held,filtered=false,false,0,0
        stroke,previous=0,0
        hoist:ask(0,1)
        gate:ask(0,1)
        return
    end
    local h,g=machine.joint("fifth"),machine.joint("outlet")
    local lift,door=machine.lever("lift"),machine.lever("door")
    local speed,v=math.abs(machine.speed()),machine.forward_speed()
    -- A deliberate tap requests one stroke. Small stick deflections still
    -- feather the saddle. Never queue a request made while driving.
    local toggle=machine.pressed("spread")
    local command=lift>.65 and 1 or (lift<-.65 and -1 or 0)
    if speed>.25 or math.abs(door)>.03 or toggle then
        stroke=0
    elseif command~=0 and command~=previous then
        stroke,timeout=command,7
        if spreading then spreading=false show() end
        closing=g>.004
    elseif stroke*lift<-.15 then
        stroke=0
    end
    previous=command
    if stroke~=0 then
        timeout=timeout-dt
        if timeout<=0 then
            machine.toast("C600   Fifth wheel stalled - check clearance")
            stroke=0
        elseif g<=.005 and ((stroke<0 and h<.0005) or (stroke>0 and h>.6795)) then
            machine.toast(stroke>0 and "C600   Raised - check feet and pull gently"
                or "C600   Lowered - ready to back under")
            stroke=0
        end
    end
    if stroke~=0 or command~=0 or math.abs(lift)<=.15 then lift=stroke end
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
        elseif h<.63 then
            machine.toast("B16   Raise fifth wheel first")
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
        if spreading and (h<.63 or lift<-.03) then
            spreading,closing=false,true
            show()
        end
        if spreading then
            -- Stop and reverse close the gate. Take up only free stroke at
            -- rest. These are ram positions, not guaranteed road depths.
            moving=v>(moving and .10 or .22) and speed<=4 and machine.lever("travel")>=-.03
            local target=.42
            if moving then
                target=math.clamp(.90+.04*setting+.14*(filtered-1),.87,1.81)
            end
            door=math.clamp((target-g)/.075,-1,1)
        elseif closing then
            if g<.005 then closing=false else door=-1 end
        end
    end
    if not spreading then moving=false end
    if speed>.25 or g>.005 or door>0 or spreading then lift=0 end
    if h<.63 or speed>4 then door=math.min(door,0) end
    valve(hoist,lift,h,.68,.38,dt)
    valve(gate,door,g,1.86,.58,dt)
    trace=trace-dt
    if trace<=0 then
        trace=1
        print(string.format("C600 v=%.2f saddle=%.3f gate=%.3f lift=%.2f door=%.2f spread=%d forward=%.2f",
            speed,h,g,lift,door,spreading and setting or 0,v))
    end
end
