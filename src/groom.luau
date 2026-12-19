-- PB600. The forward carrier swings up about -X. Roll raises the left
-- end about +Z. Grade hold reads the centre section, independent of wings.
local hold=terrainHold("grade")
local lift,roll=machine.ram("hoist"),machine.ram("roll")
local level=machine.axis("ball.level")
local left,right=machine.ram("cup_l"),machine.ram("cup_r")
local drag=machine.ram("lift_rear")
local grooming,backing=false,false
local floorHeight,ceiling,slow,recovery=nil,nil,0,0
local lastGoal,trend=nil,0
local abs,clamp=math.abs,math.clamp
local minPin,maxPin=-16.25,24.25
local function armHeight(pin)
    return 1.379*math.sin(math.rad(pin))
end
local minHeight=armHeight(minPin)

local function resetPush()
    lastGoal,trend=nil,0
    floorHeight,ceiling,slow,recovery=nil,nil,0,0
end

local function resetBlade()
    forgetGrade()
    resetPush()
end

local function limit(value,angle,lo,hi,rate,dt)
    if not usable(angle) then return 0 end
    local stepSize=rate*math.max(.08,dt)
    return clamp(value,math.min(0,(lo-angle)/stepSize),math.max(0,(hi-angle)/stepSize))
end

-- Only sample the three contact lists when a straight push has slowed.
-- Force may be a scalar or a world vector. Ignore lateral rubbing.
local function wingLoad(name,up,forward)
    local peak=0
    for _,hit in ipairs(machine.body(name):contacts()) do
        if hit.body==name and hit.against=="ground" and not hit.machine then
            local f=groundLoad(hit.force,up,forward)
            if f>peak and f<1000000 then peak=f end
        end
    end
    return peak
end

local function sections(v)
    local carrier=machine.body("carrier")
    local u,f=carrier:up(),carrier:forward()
    local middle=wingLoad("blade",u,f)
    local l,r=wingLoad("left",u,f),wingLoad("right",u,f)
    local single=middle<5000 and math.min(l,r)<5000 and math.max(l,r)>=5000
    local ok,a,b=pcall(machine.track_speed)
    local belt=ok and usable(a) and usable(b) and math.min(a,b) or 0
    local slipping=belt>.07 and v<.5*belt and abs(machine.lever("steering"))<.2
    return single,slipping and middle+l+r>=16000
end

local trace=0
local function blade(dt,travel)
    if not hold:engaged() then resetBlade() return end
    local locked=hold:locked()
    if abs(machine.lever("lift"))>.06 or (locked and abs(machine.lever("bank"))>.06) then
        hold:let_go()
        resetBlade()
        return
    end
    local request,err,cross=gradeDemand(hold,locked,dt,9)
    if not request then resetBlade() return end

    -- Hold a minimum arm height relative to the carrier. A buried or
    -- changing target must not consume the lift needed to break free.
    local pin=machine.joint("lift_pin")
    local v,force=machine.forward_speed(),machine.cut_force()
    local pulling=travel>.65 and not machine.braking() and usable(v) and v>-.15 and usable(pin)
    if not pulling then
        resetPush()
    else
        local height=armHeight(pin)
        local heavy=type(force)=="number" and abs(force)>=32000 and abs(force)<1000000
        local bog=false
        if v<.43 then
            local ok,single,slipping=pcall(sections,v)
            bog=(heavy and not (ok and single)) or (ok and slipping)
        end
        -- A chattering cutting edge can unload for a frame. Count only
        -- net loaded time and require fresh evidence before lifting.
        if bog then slow=math.min(.3,slow+dt)
        elseif v<.15 and abs(machine.lever("steering"))<.2 then slow=math.max(0,slow-dt)
        else slow=0 end
        if slow>0 then request=math.max(0,request) end
        if bog and slow>=.18 then
            -- Keep the original cap through intermittent contact.
            ceiling=ceiling or height+.20
            floorHeight=math.min(ceiling,(floorHeight or height)+.21*dt)
            recovery=.32
        elseif floorHeight and (v>=.15 or recovery==0) then
            -- Unloading the blade at a standstill is not forward progress.
            recovery=math.max(0,recovery-dt)
            if recovery==0 then floorHeight=floorHeight-.14*dt end
        end
        -- The short lift arm needs more lead than the dozer. Follow
        -- changes in carrier pitch only while freely moving on grade.
        if v>.15 and not bog and not floorHeight and not heavy then
            local goal=height+err
            trend=lastGoal and gradeVelocity(trend,goal-lastGoal,dt,.40,.025) or 0
            lastGoal=goal
            if abs(err)>.003 and abs(err)<.10 then
                local rate=1.379*math.cos(math.rad(pin))*math.rad(14)
                -- Ease off as the edge catches the target. Never let
                -- the predicted motion reverse the current correction.
                local change=clamp(.65*trend/rate,-.28,.42)
                local scale=1-.5*clamp(abs(trend)/.025,0,1)
                request=clamp(scale*request+change,err>0 and 0 or -1,err>0 and 1 or 0)
            end
        else
            lastGoal,trend=nil,0
        end
        if floorHeight then
            local lowerBound=floorHeight-height
            if recovery==0 and (lowerBound<=err or floorHeight<=minHeight) then
                resetPush()
            else
                if recovery>0 then lowerBound=math.max(0,lowerBound) end
                request=math.max(request,clamp(9*lowerBound,-1,1))
            end
        end
    end
    if locked then
        -- Avoid dropping the centre while the low end catches up.
        local l,r=gradeEnds(err,cross)
        request=math.max(request,clamp((math.max(l,r)-.04)*7,-1,1))
        local bank=abs(cross)>.006 and clamp(-10*cross,-1,1) or 0
        roll:ask(limit(bank,machine.joint("ball.tilt"),-7.5,7.5,8,dt),1)
    end
    local demand=limit(request,pin,minPin,maxPin,14,dt)
    lift:ask(demand,1)
    trace=trace-dt
    if trace<=0 and type(print)=="function" then
        trace=2
        print(string.format("PB600 v=%s lift=%.2f pin=%s bog=%.2f",tostring(v),demand,tostring(pin),slow)
            ..hydraulicTrace("lift_pin"))
    end
end

local swing=machine.ram("slew_rear")
local assist=false
local function rear(dt,travel)
    if machine.pressed("groom") then
        grooming=not grooming
        local a=machine.joint("stinger.swing")
        assist=grooming and usable(a) and abs(a)<.5
        if type(machine.toast)=="function" then
            pcall(machine.toast,grooming and "PB600   Finisher float" or "PB600   Finisher manual")
        end
    end
    if abs(machine.lever("rear"))>.06 then grooming=false end
    if not grooming then backing=false return end
    if abs(machine.lever("swing"))>.06 then assist=false end
    local v=machine.forward_speed()
    if not usable(v) then return end
    if travel<-.08 or v<-.12 then backing=true
    elseif travel>.08 and v>=-.03 then backing=false end
    if backing then
        local a=machine.joint("stinger.raise")
        if usable(a) then
            local raise=a<7.96 and clamp((8-a)*.3,0,1) or 0
            drag:ask(limit(raise,a,-4,22,13,dt),1)
        end
    else
        drag:float()
        if assist and travel>.1 and v>.15 and not machine.braking() and not pumpBusy() then
            local a=machine.joint("stinger.swing")
            local steer=machine.lever("steering")
            if usable(a) and usable(steer) then
                -- Positive steering turns right. A trailing tool yaws
                -- left relative to the chassis. Fade in over walking speed.
                local target=4*steer*clamp((v-.15)/.85,0,1)
                swing:ask(clamp((target-a)*.35,-.65,.65),1)
            end
        end
    end
end

function step(dt)
    if hold:update(dt) then resetBlade() end
    if not usable(dt) or dt<=0 or dt>.12 or not machine.running() or not machine.occupied() then
        grooming,backing=false,false
        resetBlade()
        level:set(lift:command())
        return
    end
    local pair=machine.lever("wings")
    left:ask(clamp(pair+machine.lever("left_wing"),-1,1),1)
    right:ask(clamp(pair+machine.lever("right_wing"),-1,1),1)
    local travel=machine.lever("travel")
    rear(dt,travel)
    blade(dt,travel)
    -- Oppose the arm rotation before applying manual slew, tilt and pitch.
    level:set(lift:command())
end
