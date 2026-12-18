-- D9. The push frame lifts around -X. Positive roll lifts the left end.
-- The native transmission handles the ranges. No scripted pedal or brake.
local hold=machine.grade("grade")
local hoist,roll,rack=machine.ram("hoist"),machine.ram("roll"),machine.ram("rip_pitch")
local abs,max,min,clamp=math.abs,math.max,math.min,math.clamp
local slow,relief,recovery,ceiling,peak=0,0,0,0,0
local function resetPush()
    slow,relief,recovery,ceiling,peak=0,0,0,0,0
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

-- A slipping belt is a speed measurement, independent of cut_force.
-- Use the slower belt to reject a pivot or a single unloaded track.
local function observe()
    local s={v=machine.forward_speed(),pedal=machine.lever("travel"),
        steer=machine.lever("steering"),load=machine.drive_load(),
        brake=machine.braking() or machine.lever("brake")>.05,preview=0}
    local read,cut=pcall(machine.cut_force)
    if read and type(cut)=="number" and usable(cut/1000) then s.cut=abs(cut) end
    local ok,l,r=pcall(machine.track_speed)
    if ok and usable(l) and usable(r) then s.l,s.r=l,r end
    if not usable(s.v) or not usable(s.pedal) or not usable(s.steer)
        or not usable(s.load) then return end
    if s.brake then s.skip="brake"
    elseif s.pedal<0 or s.v<-.12 then s.skip="reverse"
    elseif abs(s.steer)>.45 then s.skip="turn"
    elseif s.pedal<.6 then s.skip="coast" end
    if not s.skip then
        local belt=s.l and min(s.l,s.r)
        s.spin=belt and belt>.32 and belt<5 and belt-s.v>max(.24,.34*belt)
        s.stall=s.load>=.86 and s.v<.31
    end
    return s
end

local function push(dt,err,a,s)
    if s.brake then
        brakeRoad(dt)
        resetPush()
        return 0
    end
    local v,force=s.v,s.cut or 0
    local road=scanRoad(hold,dt,"blade","tractor",2.188,.16,4.02,err,v,s.pedal,force)
    local grid=road and road.grid
    s.grid=grid
    if s.skip then resetPush() return 0 end

    -- The rear teeth contribute to cut_force too. With the ripper down
    -- require evidence at the cutting edge itself.
    local contact=road and (road.left>0 or road.right>0)
    local buried=grid and grid.clearance<-.02
    if machine.joint("boom") < -10 and not (buried or contact) then
        s.skip="ripper"
        resetPush()
        return 0
    end
    -- Flower Hill: 773 at a near stall, 1764 while progressing normally.
    -- Use the closest corner, since a side cut can leave the centre clear.
    -- Without a profile require stronger evidence from the implement.
    local near=grid and grid.clearance<=.045
    local cutting=contact or buried or (near and force>=150) or (not grid and force>=500)
    local heavy=s.load>=.86
    local biting=a<14 and (cutting or (near and s.spin))
    local loaded=biting and (heavy or (s.load>.58 and (s.spin or force>=500)))
    peak=max(v,peak-.55*dt)
    local fading=v<.90 and peak-v>.18
    local losing=loaded and (s.spin or v<.31 or fading)
    slow=losing and min(.5,slow+dt) or max(0,slow-2*dt)
    if losing and slow>=.16 then
        -- Fix the ceiling once so a long jam cannot ratchet to full lift.
        if ceiling==0 then ceiling=clamp(-err,0,.65)+.42 end
        relief=min(ceiling,max(relief,-err)+(s.spin and .285 or .205)*dt)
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
    if grid and grid.front and grid.rear and loaded and v>.2 and v<2.1 then
        local ridge=max(grid.left-grid.frontL,grid.right-grid.frontR,grid.gap-grid.front)
        if grid.clearance<-.04 then
            s.preview=clamp((ridge-.05)*.25,0,.06)*clamp(1+grid.rear*4,.25,1)
        end
    end
    return max(relief,s.preview)
end

local function bladeStep(dt,s)
    if not hold:engaged() then reset() return "manual" end
    local locked=hold:locked()
    if abs(machine.lever("lift"))>.06 or (locked and abs(machine.lever("bank"))>.06) then
        hold:let_go()
        reset()
        return "override"
    end
    local a=machine.joint("lift_pin")
    local b=0
    if locked then b=machine.joint("ball.tilt") end
    local cmd,err,cross=gradeDemand(hold,locked,dt,6)
    if not cmd then reset() return "sensor" end
    if not usable(a) or (locked and not usable(b)) or abs(cross)>4.5 then
        hold:let_go()
        reset()
        return "sensor"
    end
    local ok,ease=false,0
    if s then ok,ease=pcall(push,dt,err,a,s) end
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
    cmd=valve(cmd,a,-9.65,15.6,7,dt)
    hoist:ask(cmd,1)
    return ok and (s.skip or "auto") or "sensor",cmd,err
end

-- Keep recording even if AUTO lets go. No grade query or hydraulic demand
-- is needed for manual diagnostics. Record a takeover immediately.
local elapsed,lastMode,lastLoss=1,nil,0
local function report(dt,s,mode,cmd,err)
    elapsed=elapsed+dt
    local loss=(s.spin and 1 or 0)+(s.stall and 2 or 0)+(relief>0 and 4 or 0)
    if mode~="override" and elapsed<1 and (elapsed<.25 or (mode==lastMode and loss==lastLoss)) then return end
    elapsed,lastMode,lastLoss=0,mode,loss
    local gap=s.grid and s.grid.clearance
    if not gap and linked then
        local l,m,r=machine.lever("pf_map1"),machine.lever("pf_map2"),machine.lever("pf_map3")
        if usable(l) and usable(m) and usable(r) and max(abs(l),abs(m),abs(r))<=3 then
            gap=min(l,m,r)
        end
    end
    local tractor=machine.body("tractor")
    local angle=math.acos(clamp(tractor:up().y,-1,1))*57.29578
    local pitch=math.asin(clamp(tractor:forward().y,-1,1))*57.29578
    print(string.format("D9 mode=%s grid=%d v=%.2f tracks=%s spin=%d stall=%d load=%.2f cut=%s min=%s lift=%.1f rip=%.1f lean=%.1f pitch=%.1f pedal=%.2f steer=%.2f relief=%.3f preview=%.3f err=%s cmd=%s",
        mode,s.grid and 9 or 0,s.v,s.l and string.format("%.2f,%.2f",s.l,s.r) or "?",
        s.spin and 1 or 0,s.stall and 1 or 0,s.load,s.cut and string.format("%.0f",s.cut) or "?",
        gap and string.format("%.3f",gap) or "?",machine.joint("lift_pin"),machine.joint("boom"),
        angle,pitch,s.pedal,s.steer,relief,s.preview,err and string.format("%.3f",err) or "?",
        cmd and string.format("%.2f",cmd) or "?"))
end

function step(dt)
    if not usable(dt) or dt<=0 or dt>.12 or not machine.running() or not machine.occupied() then
        reset()
        elapsed=1
        return
    end
    teeth(dt)
    pcall(fleetInput,dt)
    local ok,s=pcall(observe)
    if not ok then s=nil end
    local mode,cmd,err=bladeStep(dt,s)
    if s and type(print)=="function" then pcall(report,dt,s,mode,cmd,err) end
end
