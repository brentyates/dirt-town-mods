-- The hitch and manual outlet are native and work without this assist.
-- Request one tick of flow only for an identified, coupled B16.
local setting,filtered=6,0
local spreading,closing,moving=false,false,false
local function cancel()
    spreading,closing,moving=false,false,false
    filtered=0
end
local function channel(key)
    local ok,x=pcall(machine.lever,key)
    if ok and type(x)=="number" and x==x then return x end
end
local function display()
    machine.toast(string.format("B16   Spread %s   %d/20",spreading and "ON" or "OFF",setting))
end

function step(dt)
    if not (dt>0 and dt<=.12 and machine.occupied() and machine.running() and machine.towing()) then
        cancel()
        setting=6
        return
    end
    local toggle=machine.pressed("spread")
    local more,less=machine.pressed("more"),machine.pressed("less")
    if not (toggle or more or less or spreading or closing) then return end
    local angle=channel("pf_b16g")
    if not angle or angle < -2 or angle > 20 then
        if toggle or spreading then machine.toast("Spread needs a B16 and Mac fleet plugin") end
        cancel()
        return
    end
    local hand=channel("pf_hand")
    if not hand or math.abs(hand)>.001 or machine.pressed("connect") then
        cancel()
        return
    end
    if more~=less then
        setting=math.clamp(setting+(more and 1 or -1),1,20)
        display()
    end
    local v,speed=machine.forward_speed(),math.abs(machine.speed())
    if toggle then
        if spreading then spreading,closing=false,true
        elseif speed>4 then machine.toast("B16   Slow to 14 km/h") return
        else spreading,closing=true,false end
        display()
    end
    if not spreading and not closing then return end
    filtered=filtered+(math.max(0,v)-filtered)*math.min(1,dt/.20)
    moving=spreading and v>(moving and .10 or .22) and speed<=4 and machine.lever("travel")>=-.03
    -- First ~2 degrees take up the overlap between floor and gate.
    local target=moving and math.clamp(2.4+.48*setting+1.85*(filtered-1),2.6,17.8) or 0
    local err=target-angle
    if target==0 and angle<.08 then closing=false return end
    if math.abs(err)<.09 then return end
    local code=math.floor(20+20*math.clamp(err/1.2,-1,1)+.5)
    if channel(string.format("pf_ga%02d",code))~=code then cancel() end
end
