-- D9. The push frame lifts around -X. Positive roll lifts the left end.
-- The native transmission handles the ranges. No scripted pedal or brake.
local hold=machine.grade("grade")
local hoist,roll,rack=machine.ram("hoist"),machine.ram("roll"),machine.ram("rip_pitch")
local abs,max,min,clamp=math.abs,math.max,math.min,math.clamp
local slow,relief,recovery,ceiling,trace=0,0,0,0,0
local function resetPush()
    slow,relief,recovery,ceiling=0,0,0,0
end
local function reset()
    forgetGrade()
    resetRoad()
    resetPush()
end

local function valve(cmd,pos,lo,hi,rate,dt)
    local span=rate*max(.10,dt)
    return clamp(cmd,min(0,(lo-pos)/span),max(0,(hi-pos)/span))
end

-- Keep the shanks upright through the boom arc, including manual operation.
local function teeth(dt)
    local a,b=machine.joint("boom"),machine.joint("rack")
    if not usable(a) or not usable(b) then return end
    local speed=clamp(machine.lever("rip"),-1,1)
    local advance=valve(speed,a,-43,18,9,dt)*9
    local command=clamp((-advance-9*(a+b))/15,-1,1)
    rack:ask(valve(command,b,-20,45,15,dt),1)
end

-- Only compare speeds while driving fairly straight. Use the slower
-- belt to reject a pivot or a single free-spinning track on a shoulder.
local function slipping(v)
    local ok,l,r=pcall(machine.track_speed)
    if not ok or not usable(l) or not usable(r) then return false end
    local belt=min(l,r)
    return belt>.32 and belt<5 and belt-v>max(.26,.36*belt)
end

local function push(dt,err)
    local pedal=machine.lever("travel")
    local v,cut,load=machine.forward_speed(),machine.cut_force(),machine.drive_load()
    if not usable(v) or not usable(pedal) or not usable(load) or type(cut)~="number" or not usable(cut/1000) then
        resetPush()
        resetRoad()
        return 0
    end
    if machine.braking() or machine.lever("brake")>.05 then
        brakeRoad(dt)
        resetPush()
        return 0
    end
    local force=abs(cut)
    local road=scanRoad(hold,dt,"blade","tractor",2.188,.16,4.02,err,v,pedal,force)
    if pedal<.6 or v<-.12 or abs(machine.lever("steering"))>.45 then
        resetPush()
        return 0
    end
    local grid=road and road.grid
    -- Cut force covers both implements. With teeth down, require a buried
    -- blade sample or actual blade contact before acting on that load.
    if machine.joint("boom") < -10 and not ((grid and grid.clearance<-.02)
            or (road and (road.left>0 or road.right>0))) then
        resetPush()
        return 0
    end
    local spin=slipping(v)
    local loaded=force>=50000 and (load>.58 or force>=130000)
    local losing=loaded and (spin or v<.31 or (road and road.strain and v<.85))
    slow=losing and min(.5,slow+dt) or max(0,slow-2*dt)
    if losing and slow>=.16 then
        -- Reference the current blade when the target is buried. Store a
        -- fixed ceiling for this push so a jam cannot ratchet to full lift.
        if ceiling==0 then ceiling=clamp(-err,0,.65)+.42 end
        relief=min(ceiling,max(relief,-err)+(spin and .285 or .205)*dt)
        recovery=.35
    else
        recovery=max(0,recovery-dt)
        if recovery==0 then
            relief=max(0,relief-.095*dt)
            if relief==0 then ceiling=0 end
        end
    end

    -- A growing ridge ahead can soften an already loaded bite. The rear
    -- row limits this allowance if the previous metre is still high.
    local anticipation=0
    if grid and grid.front and grid.rear and loaded and v>.2 and v<2.1 then
        local ridge=max(grid.left-grid.frontL,grid.right-grid.frontR,grid.gap-grid.front)
        if grid.clearance<-.04 then
            anticipation=clamp((ridge-.05)*.25,0,.06)*clamp(1+grid.rear*4,.25,1)
        end
    end
    trace=trace-dt
    if trace<=0 and type(print)=="function" then
        trace=1
        print(string.format("D9 grid=%d v=%.2f spin=%d load=%.2f cut=%.0f relief=%.3f preview=%.3f err=%.3f",
            grid and 9 or 0,v,spin and 1 or 0,load,force,relief,anticipation,err))
    end
    return max(relief,anticipation)
end

function step(dt)
    if not usable(dt) or dt<=0 or dt>.12 or not machine.running() or not machine.occupied() then
        reset()
        return
    end
    teeth(dt)
    if not hold:engaged() then reset() return end
    local locked=hold:locked()
    if abs(machine.lever("lift"))>.06 or (locked and abs(machine.lever("bank"))>.06) then
        hold:let_go()
        reset()
        return
    end
    local a=machine.joint("lift_pin")
    local b=0
    if locked then b=machine.joint("ball.tilt") end
    local cmd,err,cross=gradeDemand(hold,locked,dt,6)
    if not cmd then reset() return end
    if not usable(a) or (locked and not usable(b)) or abs(cross)>4.5 then
        hold:let_go()
        reset()
        return
    end
    pcall(fleetInput,dt)
    local ok,ease=pcall(push,dt,err)
    if not ok then resetPush() resetRoad() ease=0 end
    if ease>0 then cmd=clamp((err+ease)*6,-1,1) end
    if locked then
        local left,right=gradeEnds(err,cross)
        -- Protect the low corner while rolling or at the tilt stop. Keep
        -- the same crossfall through relief by lifting the whole blade.
        cmd=max(cmd,clamp((max(left,right)-.025)*6,-1,1))
        local bank=abs(cross)>.006 and clamp(-5*cross,-1,1) or 0
        roll:ask(valve(bank,b,-12.4,12.4,6,dt),1)
    end
    hoist:ask(valve(cmd,a,-9.65,15.6,7,dt),1)
end
