-- PB600. The forward carrier swings up about -X. Roll raises the left
-- end about +Z. Grade hold reads the centre section, independent of wings.
local hold=machine.grade("grade")
local lift,roll=machine.ram("hoist"),machine.ram("roll")
local level=machine.axis("ball.level")
local left,right=machine.ram("cup_l"),machine.ram("cup_r")
local drag=machine.ram("lift_rear")
local grooming,backing=false,false
local floorHeight,ceiling,slow,recovery=nil,nil,0,0
local abs,clamp=math.abs,math.clamp
local minPin,maxPin=-16.25,24.25
local function armHeight(pin)
    return 1.379*math.sin(math.rad(pin))
end
local minHeight=armHeight(minPin)

local function resetPush()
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
        local bog=type(force)=="number" and abs(force)>32000 and abs(force)<1000000 and v<.43
        slow=bog and slow+dt or 0
        if slow>=.18 then
            -- Keep the original cap through intermittent contact.
            ceiling=ceiling or height+.20
            floorHeight=math.min(ceiling,(floorHeight or height)+.21*dt)
            recovery=.32
        elseif floorHeight and (v>=.15 or recovery==0) then
            -- Unloading the blade at a standstill is not forward progress.
            recovery=math.max(0,recovery-dt)
            if recovery==0 then floorHeight=floorHeight-.14*dt end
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
        local bank=abs(cross)>.006 and clamp(-6*cross,-1,1) or 0
        roll:ask(limit(bank,machine.joint("ball.tilt"),-7.5,7.5,8,dt),1)
    end
    lift:ask(limit(request,pin,minPin,maxPin,14,dt),1)
end

local function rear(dt,travel)
    if machine.pressed("groom") then
        grooming=not grooming
        if type(machine.toast)=="function" then
            pcall(machine.toast,grooming and "PB600   Finisher float" or "PB600   Finisher manual")
        end
    end
    if abs(machine.lever("rear"))>.06 then grooming=false end
    if not grooming then backing=false return end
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
    end
end

function step(dt)
    if not usable(dt) or dt<=0 or dt>.12 or not machine.running() or not machine.occupied() then
        grooming,backing=false,false
        resetBlade()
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
