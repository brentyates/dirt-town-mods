-- PB600. The forward carrier swings up about -X. Roll raises the left
-- end about +Z. Grade hold reads the centre section, independent of wings.
local hold=machine.grade("grade")
local lift,roll=machine.ram("hoist"),machine.ram("roll")
local left,right=machine.ram("cup_l"),machine.ram("cup_r")
local drag=machine.ram("lift_rear")
local grooming,backing=false,false
local relief,slow,recovery=0,0,0
local abs,clamp=math.abs,math.clamp

local function resetBlade()
    forgetGrade()
    relief,slow,recovery=0,0,0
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

    -- Ease out of a loaded push, then settle for the next pass. Avoid
    -- raising the blade just because the operator chose a slow range.
    local v,force=machine.forward_speed(),machine.cut_force()
    local pulling=travel>.65 and not machine.braking() and usable(v) and v>-.15
    if not pulling then
        slow,relief,recovery=0,0,0
    else
        local bog=type(force)=="number" and abs(force)>32000 and abs(force)<1000000 and v<.43
        slow=bog and slow+dt or 0
        if slow>=.18 then
            relief=math.min(.20,relief+.21*dt)
            recovery=.32
        else
            recovery=math.max(0,recovery-dt)
            if recovery==0 then relief=math.max(0,relief-.075*dt) end
        end
    end
    if relief>0 then request=clamp(9*(err+relief),-1,1) end
    if locked then
        -- Avoid dropping the centre while the low end catches up.
        local l,r=gradeEnds(err,cross)
        request=math.max(request,clamp((math.max(l,r)-.04)*7,-1,1))
        local bank=abs(cross)>.006 and clamp(-6*cross,-1,1) or 0
        roll:ask(limit(bank,machine.joint("ball.tilt"),-7.5,7.5,8,dt),1)
    end
    lift:ask(limit(request,machine.joint("lift_pin"),-11.4,24.25,14,dt),1)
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
end
