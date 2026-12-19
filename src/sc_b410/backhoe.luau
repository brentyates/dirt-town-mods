-- B410. Joint angles and angular valve rates are in degrees.
local abs,clamp=math.abs,math.clamp
local function circuit(name,joint,lo,hi,rate)
    return {valve=machine.ram(name),joint=joint,lo=lo,hi=hi,rate=rate}
end
local lift=circuit("raise","loader_pin",-9,73,18)
local tilt=circuit("tilt","scoop_pin",-121,39,39)
local swing=circuit("swing","tower.swing",-82,82,38)
local boom=circuit("boom_up","tower.boom_up",-120,3,24)
local stick=circuit("reach","elbow",0,129,38)
local bucket=circuit("dig","wrist",-108,49,59)
local left=circuit("port","left_pin",0,124,35)
local right=circuit("starboard","right_pin",0,124,35)
local valves={lift,tilt,swing,boom,stick,bucket,left,right}
local attitude,folding,elapsed,trace=nil,false,0,0

local function valid(n)
    return type(n)=="number" and n==n and abs(n)<10000
end

local function ask(c,request,dt)
    local lead=c.rate*math.max(.075,dt)
    c.valve:ask(clamp(request,clamp((c.lo-c.pos)/lead,-1,0),clamp((c.hi-c.pos)/lead,0,1)),1)
end

local function seek(c,target)
    local e=target-c.pos
    return abs(e)>.24 and clamp(e/(c.rate*.18),-1,1) or 0
end

local function neutral()
    attitude,folding=nil,false
    for _,c in ipairs(valves) do c.valve:ask(0,1) end
end

function step(dt)
    if not (valid(dt) and dt>0 and dt<=.12 and machine.occupied() and machine.running()) then
        neutral()
        return
    end
    for _,c in ipairs(valves) do
        c.pos=machine.joint(c.joint)
        if not valid(c.pos) then neutral() return end
    end
    local speed=machine.speed()
    local up,roll=machine.lever("lift"),machine.lever("curl")
    local turn,rise=machine.lever("slew"),machine.lever("boom")
    local reach,dig=-machine.lever("dipper"),machine.lever("bucket")
    local feet=-machine.lever("legs")
    if not (valid(up) and valid(roll) and valid(speed) and valid(turn) and valid(rise)
            and valid(reach) and valid(dig) and valid(feet)) then neutral() return end
    -- Parallel lift holds the last chosen floor angle relative to the tractor.
    local pose=lift.pos+tilt.pos
    if abs(roll)>.04 then
        attitude=nil
    else
        attitude=attitude or pose
        -- Follow attainable angles at a stop. Never bank a future dump command.
        attitude=clamp(attitude,lift.pos+tilt.lo,lift.pos+tilt.hi)
        roll=seek(tilt,attitude-lift.pos)
    end
    ask(lift,up,dt)
    ask(tilt,roll,dt)

    -- Each leg has its own ram and relief. Permit retraction at any speed.
    if abs(speed)>.35 then feet=math.min(0,feet) end
    ask(left,feet,dt)
    ask(right,feet,dt)

    local hand=math.max(abs(turn),abs(rise),abs(reach),abs(dig))>.04
    if machine.pressed("stow") then
        if folding then
            folding=false
            machine.toast("B410   Fold cancelled")
        elseif abs(speed)>.35 then
            machine.toast("B410   Stop before folding")
        elseif not hand then
            folding,elapsed=true,0
            machine.toast("B410   Folding rear arm")
        end
    end
    if folding and (hand or abs(speed)>.35) then folding=false end
    if folding then
        elapsed=elapsed+dt
        -- Raise clear before drawing in or swinging across the tyres.
        -- The elbow follows measured boom position even if the boom stalls.
        local b=boom.pos
        rise=seek(boom,0)
        reach=seek(stick,clamp(-b+math.max(0,-b-30)*.18,0,129))
        dig=seek(bucket,clamp(-b*.55,0,35))
        turn=(b>-14 and stick.pos<25) and seek(swing,0) or 0
        if math.max(abs(b),abs(stick.pos),abs(bucket.pos),abs(swing.pos))<.55 then
            machine.toast("B410   Rear arm folded")
            folding=false
        elseif elapsed>12 then
            machine.toast("B410   Fold stopped - check clearance")
            folding=false
            rise,turn,reach,dig=0,0,0,0
        end
    end

    -- Keep the wrist outside the rear frame on a deep pull. The boom waits
    -- for real elbow travel if the stick stalls while it is unfolding.
    local margin=boom.pos+stick.pos+23
    if rise<0 and margin<7 and reach>=0 then
        reach=math.max(reach,-rise*boom.rate/stick.rate)
    end
    local inward=math.min(0,rise)*boom.rate+math.min(0,reach)*stick.rate
    if inward<0 then
        local share=clamp(margin/(-inward*math.max(.12,dt)),0,1)
        if rise<0 then rise=rise*share end
        if reach<0 then reach=reach*share end
    end
    ask(swing,turn,dt)
    ask(boom,rise,dt)
    ask(stick,reach,dt)
    ask(bucket,dig,dt)
    trace=trace-dt
    if trace<=0 then
        trace=1.5
        print(string.format("B410 loader=%.1f floor=%.1f swing=%.1f boom=%.1f stick=%.1f hoe=%.1f legs=%.1f,%.1f fold=%s",
            lift.pos,pose,swing.pos,boom.pos,stick.pos,bucket.pos,left.pos,right.pos,tostring(folding)))
    end
end
