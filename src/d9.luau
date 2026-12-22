-- D9. The push frame lifts around -X. Positive roll lifts the left end.
-- The native transmission handles the ranges. The optional Mac plugin can
-- reduce one track's demand during straight travel. It never applies a brake.
local hold=terrainHold("grade")
local hoist,roll=machine.ram("hoist"),machine.ram("roll")
local slew,rake=machine.ram("rotate"),machine.ram("rake")
local level=machine.axis("ball.level")
local liftRate,bankRate,angleRate,pitchRate=11,8.5,11,10
local abs,max,min,clamp=math.abs,math.max,math.min,math.clamp
local slow,relief,recovery,anchor,peak,clearTime=0,0,0,nil,0,0
local protected,releaseTime=false,0
local reentry=0
local pivotTime,pivotPin,pivotExit,unloading,slipTime=0,nil,0,false,0
local function clearPivot()
    pivotTime,pivotPin,pivotExit,unloading,slipTime=0,nil,0,false,0
end
local lastLift,lastGoal,lead=nil,nil,0
local padWait,padPin=0,nil
local tiltReach=4.376*math.sin(math.rad(12.4))
local function resetPush(coast)
    reentry=0
    -- Keep only a descent rate limit on pedal release. Don't keep
    -- asking for a raised blade or re-arm the timer each coast tick.
    if not coast then releaseTime=0
    elseif protected then releaseTime=1.30 end
    slow,relief,recovery,anchor,peak,clearTime=0,0,0,nil,0,0
    protected=false
end
local function reset()
    clearPivot()
    lastLift,lastGoal,lead=nil,nil,0
    padWait,padPin=0,nil
    forgetGrade()
    resetRoad()
    resetPush()
end

-- A single press squares the push blade to the tractor. Leave height
-- alone and keep native crossfall in charge when tilt lock is active.
local square,squareTilt=0,false
local function centre(angle,rate)
    if abs(angle)<.08 then return 0 end
    -- Slow before neutral to absorb the last stroke in the valve delay.
    return clamp(-angle/(rate*.28),-1,1)
end
local function hydraulics(lift,tilt,dt,mode)
    local manualLift,manualTilt=machine.lever("lift"),machine.lever("bank")
    local h,t=lift or manualLift,tilt or manualTilt
    local y,p=machine.lever("angle"),machine.lever("pitch")
    if mode=="sensor" or max(abs(manualLift),abs(manualTilt),abs(y),abs(p))>.06 then
        square=0
    elseif machine.pressed("square") then
        square=square>0 and 0 or 4
        squareTilt=tilt==nil
    end
    local centring=square>0
    if centring and h>0 and pumpBusy() then
        -- Reserve the pump for lifting. Squaring can resume after relief.
        centring=false
    end
    if centring then
        -- Once crossfall takes over, releasing it must leave tilt alone.
        if tilt then squareTilt=false end
        local yaw,bank,pitch=machine.joint("ball.slew"),machine.joint("ball.tilt"),machine.joint("ball.rake")
        if usable(yaw) and usable(bank) and usable(pitch) then
            y,p=centre(yaw,angleRate),centre(pitch,pitchRate)
            if squareTilt then t=centre(bank,bankRate) end
            square=max(0,square-dt)
            if y==0 and p==0 and (not squareTilt or t==0) then square=0 end
        else
            square,centring=0,false
        end
    end
    -- Limit simultaneous work at relief pressure. Lift and bank share
    -- the pump proportionally. Under contention reserve up to a quarter
    -- for yaw and rake so they still move while climbing and side casting.
    local primary=math.rad(liftRate*1320000*abs(h)+bankRate*610000*abs(t))
    local secondary=math.rad(angleRate*1280000*abs(y)+pitchRate*900000*abs(p))
    local budget=326000
    local room=budget-min(budget*.25,secondary)
    local scale=primary>room and room/primary or 1
    local spare=budget-primary*scale
    local share=secondary>spare and spare/secondary or 1
    if mode=="float" then hoist:float()
    elseif lift then hoist:ask(h*scale,1)
    elseif scale<1 then hoist:ask(h*scale) end
    if tilt or (centring and squareTilt) then roll:ask(t*scale,1)
    elseif scale<1 then roll:ask(t*scale) end
    if centring or share<1 then
        if centring then
            slew:ask(y*share,1)
            rake:ask(p*share,1)
        else
            slew:ask(y*share)
            rake:ask(p*share)
        end
    end
    -- Read the final stroke after all valve decisions, including float.
    -- The +X set axis cancels the -X arm rotation before the rake ram.
    level:set(hoist:command())
    return share,scale
end

local function valve(cmd,pos,lo,hi,rate,dt)
    local span=rate*max(.10,dt)
    return clamp(cmd,min(0,(lo-pos)/span),max(0,(hi-pos)/span))
end

-- Read the operator's axes before any differential correction. This path
-- works even when the terrain profile is unavailable on a steep climb.
local probe=0
local function driver(dt,s)
    probe=max(0,probe-dt)
    if probe>0 or (machine.is_copy and machine.is_copy()) then return end
    local ok,version=pcall(machine.lever,"pf_d9on")
    if not ok then probe=1 return end
    if version~=4 then return end
    local travel,steer,applied=machine.lever("pf_d9th"),machine.lever("pf_d9st"),machine.lever("pf_d9tc")
    if usable(travel) and abs(travel)<=1 and usable(steer) and abs(steer)<=1 and
        usable(applied) and abs(applied)<=55 then
        s.pedal,s.steer,s.trim=travel,steer,applied
    end
end

local function horizontal(body)
    local f,p=body:forward(),body:position()
    local n=math.sqrt(f.x*f.x+f.z*f.z)
    if n>=.5 then return {x=p.x,z=p.z,fx=f.x/n,fz=f.z/n} end
end

-- Average horizontal motion over the sample, positive to the left.
local function motion(last,pose,seconds)
    if not last or not pose or seconds<=0 or seconds>=1.2 then return end
    local dx,dz=pose.x-last.x,pose.z-last.z
    local dot=last.fx*pose.fx+last.fz*pose.fz
    if dot>0 and dx*dx+dz*dz<(12*seconds)^2 then
        local norm=math.sqrt(2+2*dot)
        local side=(dx*(last.fz+pose.fz)-dz*(last.fx+pose.fx))/(norm*seconds)
        local yaw=math.deg(math.asin(clamp(last.fz*pose.fx-last.fx*pose.fz,-1,1)))/seconds
        return side,yaw
    end
end

-- Belt feedback can read zero at the force limit. Use actual heading to
-- judge progress.
local turnPose,turnWindow=nil,0
local function turnRate(dt,s)
    local pose=s and s.skip=="pivot" and horizontal(machine.body("tractor"))
    if not pose then turnPose=nil return end
    pose.steer=s.steer
    if not turnPose or turnPose.steer*s.steer<=0 then
        turnPose,turnWindow=pose,0
        return
    end
    turnWindow=turnWindow+dt
    if turnWindow>=.099 then
        local _,yaw=motion(turnPose,pose,turnWindow)
        if yaw then pose.yaw=s.steer>0 and -yaw or yaw end
        turnPose,turnWindow=pose,0
    end
    s.yaw=turnPose.yaw
end

-- Track assistance runs with the blade in manual or AUTO. A turn can
-- leave unequal belt speeds for a while after the arrows are released.
local side,direction,dwell,trim,settle=0,0,0,0,0
local function clearTracks(delay)
    side,direction,dwell,trim,settle=0,0,0,0,delay
end
local function traction(dt,s)
    if not s or not s.trim or not s.l or s.brake or s.steer~=0 or
        abs(s.pedal)<.6 or s.load<.65 or s.load>1.01 then
        clearTracks(s and s.steer~=0 and .30 or settle)
        return
    end
    local sign=s.pedal>0 and 1 or -1
    local l,r,v=s.l*sign,s.r*sign,s.v*sign
    local fast,slowBelt=max(l,r),min(l,r)
    if direction*sign<0 or v<-.12 or slowBelt<-.15 or fast>4.5 then
        clearTracks(.2)
        return
    end
    settle=max(0,settle-dt)
    if settle>0 then return end
    direction=sign
    -- Reject shared spin. AUTO's blade relief handles a loaded two-track bog.
    if slowBelt-v>max(.24,.34*slowBelt) then clearTracks(0) return end
    local lead=fast-max(v,slowBelt)
    local slipping=fast>.42 and lead>max(.25,.32*fast)
    local which=l>r and 1 or -1
    if side~=which then side,dwell,trim=which,0,0 end
    if slipping then
        dwell=min(.2,dwell+dt)
        if dwell>=.18 then
            local target=clamp((lead-.18)/fast,.10,.55)
            trim=clamp(target,trim-.8*dt,trim+1.6*dt)
        end
    else
        dwell=0
        trim=max(0,trim-1.5*dt)
    end
    local steps=math.floor(trim*20+.5)
    if steps>0 then
        local key=string.format(side==1 and "pf_dl%02d" or "pf_dr%02d",steps)
        if machine.lever(key)~=steps then clearTracks(0) end
    end
end

-- A slipping belt is a speed measurement, independent of cut_force.
-- Use the slower belt to reject a pivot or a single unloaded track.
local function observe(dt)
    local s={v=machine.forward_speed(),pedal=machine.lever("travel"),
        steer=machine.lever("steering"),load=machine.drive_load(),
        brake=machine.braking() or machine.lever("brake")>.05,preview=0}
    pcall(driver,dt,s)
    local read,cut=pcall(machine.cut_force)
    if read and type(cut)=="number" and usable(cut/1000) then s.cut=abs(cut) end
    local ok,l,r=pcall(machine.track_speed)
    if ok and usable(l) and usable(r) then s.l,s.r=l,r end
    if not usable(s.v) or not usable(s.pedal) or not usable(s.steer)
        or not usable(s.load) then return end
    if s.brake then s.skip="brake"
    elseif abs(s.pedal)<.06 and abs(s.steer)>.45 then s.skip="pivot"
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

-- A deep design line is a destination over several passes. The median
-- soil height rejects an isolated pile at one tip. Allow less bite when
-- travel slows under load. Never add this allowance to stall relief.
local function shallowPass(grid,err,s)
    if not grid or err>=0 or s.v<0 then return end
    local strain=clamp((s.load-.60)/.35,0,1)*clamp((1.4-s.v)/1.1,0,1)
    local bite=.14-.06*strain
    -- Once the remaining cut fits in one bite, finish on native grade.
    local remaining=-grid.gap-bite
    if remaining<=0 then return end
    local clearance=grid.gap-err
    -- Lower gain on rough cuts to avoid overshoot with valve lag.
    local gain=6-2*clamp(remaining/.10,0,1)
    -- No positive lift from a pile during a stall. Let confirmed
    -- relief take over. Limit upward correction on a moving cut.
    local floor=clamp(-gain*(clearance+bite),-1,s.v<.31 and 0 or .25)
    if floor>clamp(6*err,-1,1) then
        s.bite=bite
        s.passFloor=floor
    end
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
    local contact=road and (road.left>0 or road.right>0)
    local buried=grid and grid.clearance<-.02
    -- Sliding downhill with a buried edge can still be a forward push.
    -- Require positive drive evidence and never intervene on a reverse input.
    if s.skip=="reverse" and s.pedal>=.65 and abs(s.steer)<=.45 and
        s.load>=.86 and s.l and min(s.l,s.r)>=0 and max(s.l,s.r)>.12
        and (buried or contact) then
        s.skip,s.stall=nil,true
    end
    if s.skip then resetPush(s.skip=="coast") end
    if releaseTime>0 then
        -- Hold for 0.30 s, then allow another 10% down every 0.10 s.
        s.downLimit=max(0,1-releaseTime)
        releaseTime=max(0,releaseTime-dt)
    end
    if s.skip then
        -- The surface is still moving under the knife on pedal release.
        -- Keep the bite limit without retaining drive or stall relief.
        if s.skip=="coast" then shallowPass(grid,err,s) end
        return 0
    end
    -- Release the stored bite after cresting. Ignore momentary gaps.
    clearTime=anchor and grid and grid.clearance>.12 and not contact and clearTime+dt or 0
    if clearTime>=.15 then resetPush() end
    -- Flower Hill: 773 at a near stall, 1764 while progressing normally.
    -- Use the closest corner, since a side cut can leave the centre clear.
    -- Without a profile require stronger evidence from the implement.
    local near=grid and grid.clearance<=.045
    local cutting=contact or buried or (near and force>=150) or (not grid and force>=500)
    local heavy=s.load>=.86
    local biting=a<14 and (cutting or (near and s.spin))
    -- At a crawl the hydrostat can unload even with the blade buried.
    -- Require both belts, straight travel and independent soil evidence.
    local belt=s.l and min(s.l,s.r)
    local creep=abs(s.steer)<.05 and v>=0 and v<.12 and belt and belt>.065
        and belt<5 and v<.5*belt and (buried or contact) and force>=500
    if creep then s.stall=true end
    local loaded=biting and (creep or heavy or (s.load>.58 and (s.spin or force>=500)))
    peak=max(v,peak-.55*dt)
    local fading=v<.90 and peak-v>.18
    local losing=loaded and (s.spin or v<.31 or fading)
    slow=losing and min(.5,slow+dt) or max(0,slow-2*dt)
    if losing and slow>=.16 then
        reentry=1.5
        -- The design can be far below the present cut. Pause descent at
        -- the bite height, but never store that gap as extra lift. When
        -- the tractor pitches down the old reference must come down too.
        if not anchor then
            -- A deep, confirmed cut can pin the arm at the lower stop
            -- with grade over a metre away. Unload from the current bite.
            anchor=clamp(-err-relief,0,(buried or contact) and 2.5 or .65)
        end
        anchor=min(anchor,max(0,-err))
        relief=min(.20,relief+(s.spin and .245 or .185)*dt)
        recovery=.18
    else
        recovery=max(0,recovery-dt)
        reentry=max(0,reentry-dt)
        if anchor then
            anchor=min(anchor,max(0,-err))
            if recovery==0 then anchor=max(0,anchor-.40*dt) end
        end
        if recovery==0 then
            relief=max(0,relief-.16*dt)
            if relief==0 and anchor==0 then anchor=nil end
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
    -- Block descent on the first loaded stall sample. Only lifting
    -- requires a sustained loss of progress. Keep the guard through gaps
    -- in contact once relief has been confirmed.
    s.guard=(s.stall and loaded) or (anchor~=nil and (losing or s.stall or recovery>0))
    -- Once rolling again, feather the blade back into the same bank.
    -- A loaded drive has little room for another bite. A clear edge,
    -- manual input or a change of direction releases the limit.
    if reentry>0 and grid and grid.clearance<.045 and not s.skip then
        local room=clamp((.90-s.load)/.50,0,1)
        s.downLimit=min(s.downLimit or 1,.10*room+max(0,1-reentry*2))
        if heavy and v>.31 and err<0 and grid.clearance<-.035 then
            s.recoverLift=min(.45,(-grid.clearance-.035)*7,reentry)
        end
    end
    -- Catch a collapsing push while the blade still has forward travel.
    -- A slow start alone is not enough. Require a measured loss of
    -- speed, a loaded drive and a buried edge at the same time.
    if losing and heavy and buried and v>.12 and peak>.65 and abs(s.steer)<.2 then
        local drop=peak-v
        if drop>.16 then
            s.recoverLift=max(s.recoverLift or 0,min(.45,(drop-.16)*1.5,(-grid.clearance-.02)*6))
        end
    end
    shallowPass(grid,err,s)
    protected=s.guard or anchor~=nil or s.passFloor~=nil
    return max((anchor or 0)+relief,s.preview)
end

-- The level blade translates with the ball, 3.90 m forward and 0.19 m up.
-- Cancel the arm's own vertical travel when measuring how fast the
-- grade is moving relative to the tractor. Ignore offsets and impacts.
local function followPitch(a,err,dt,s)
    local rad=math.rad(a)
    local goal=err+3.90*math.sin(rad)+.19*math.cos(rad)
    if lastGoal and s and s.v>.12 and not s.skip and not anchor
        and abs(a-lastLift)<(liftRate+1)*dt and abs(goal-lastGoal)<.5*dt then
        lead=lead+dt/(.04+dt)*((goal-lastGoal)/dt-lead)
    else
        lead=0
    end
    lastLift,lastGoal=a,goal
    if err*lead<=0 or abs(err)<.004 then return 0 end
    local vertical=math.rad(liftRate)*(3.90*math.cos(rad)-.19*math.sin(rad))
    return clamp(lead/vertical,-.28,.42)
end

-- Approach only on entry, while all three edge samples are clear. A
-- momentary loss of cut force over a hollow must never re-power float.
local wasFloating=false
local approach=0
local function floatEntry(dt,s)
    if not wasFloating then approach=2.5 end
    if approach>0 and s and s.cut and s.cut<150 and linked
        and machine.joint("lift_pin")>-10.3 then
        local left,centre,right=machine.lever("pf_map1"),machine.lever("pf_map2"),machine.lever("pf_map3")
        if usable(left) and usable(centre) and usable(right) then
            local gap=min(left,centre,right)
            if gap>.075 and gap<3 then
                approach=approach-dt
                -- Leave the last few centimetres to the weight of the blade.
                return -clamp((gap-.055)*3,.08,.66)
            end
        end
    end
    approach=0
end
-- Turning in place is a change of heading. A rolling or sliding tractor
-- can cross the previous stationary speed threshold with no travel input.
-- Hold both blade ends and unload a sustained, resisted cut from its entry
-- height. Never chase a moving grade or accumulate lift over repeated stalls.
local function pivotBlade(dt,s,a,locked)
    pivotExit=.65
    local cut=s.cut or 0
    local buried=s.grid and s.grid.clearance<-.02
    local loaded=s.load>=.86 and (cut>=5000 or (buried and cut>=500))
    local held=s.l and abs(s.v)<.65 and (not s.yaw or s.yaw<6)
    local pinned=held and (s.l-s.r)*s.steer<.30
    local slipping=held and not pinned and s.yaw and (loaded or unloading)
    slipTime=slipping and min(.5,slipTime+dt) or 0
    local stuck=pinned or slipTime>=.5
    local resisted=stuck and loaded
    pivotTime=resisted and min(.3,pivotTime+dt) or 0
    pivotPin=pivotPin or a
    local rise=3.90*(math.sin(math.rad(a))-math.sin(math.rad(pivotPin)))
    local lift=0
    local clearance=s.grid and s.grid.clearance
    if not stuck or (clearance and clearance>=.08) then
        unloading=false
    elseif pivotTime>=.18 then
        unloading=true
    end
    if unloading and clearance then
        -- Keep lifting through a momentary force drop. Limit total travel
        -- from entry in case a terrain sample sticks or a bank is too high.
        lift=clamp(4*min(.09-clearance,.60-rise),0,.40)
    elseif pivotTime>=.18 and not clearance then
        lift=clamp(4*(.18-rise),0,.40)
    end
    s.guard=true
    s.pivotRise=rise
    return valve(lift,a,-11.3,16,liftRate,dt),locked and 0 or nil
end
local function bladeStep(dt,s)
    -- N and grade are mutually exclusive. Either lift direction takes
    -- the blade back immediately. Leave pitch and side tilt independent.
    local floating=machine.lever("float")>.5
    if floating and (abs(machine.lever("lift"))>.06 or (wasFloating and hold:engaged())) then
        machine.release("float")
        floating=false
    end
    if floating then
        if hold:engaged() then hold:let_go() end
        reset()
        local ok,lower=pcall(floatEntry,dt,s)
        wasFloating=true
        if ok and lower then return "settle",lower end
        approach=0
        return "float"
    end
    wasFloating=false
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
    -- Cross error is actual minus requested end rise. Allow a modest
    -- residual at the stop for normal hillside work. A pad can ask for
    -- metres beyond that. Neither end is then a safe lift reference.
    local targetRise=4.376*math.sin(math.rad(b))-cross
    local measured=hold.surveyed or hold.smoothing
    if locked and not measured and abs(targetRise)>tiltReach+.20 then
        padWait=.20
    elseif locked then
        padWait=max(0,padWait-dt)
    else
        padWait=0
    end
    if padWait>0 and not padPin then
        padPin=a
        resetPush()
        if type(machine.toast)=="function" then pcall(machine.toast,"D9   Tilt out of reach - grade paused") end
    elseif padWait==0 and padPin then
        padPin=nil
        resetRoad()
        resetPush()
        releaseTime=1
    end
    local ok,ease=false,0
    if s then ok,ease=pcall(push,dt,padPin and 0 or err,a,s) end
    if not ok then resetPush() resetRoad() ease=0 end
    if s and s.skip=="pivot" then
        forgetGrade()
        lastLift,lastGoal,lead=nil,nil,0
        local lift,bank=pivotBlade(dt,s,a,locked)
        return "pivot",lift,err,bank,cross
    end
    pivotPin,pivotTime,unloading,slipTime=nil,0,false,0
    if pivotExit>0 then
        pivotExit=max(0,pivotExit-dt)
        if ok then s.downLimit=min(s.downLimit or 1,max(0,1-2*pivotExit)) end
    end
    if padPin then
        forgetGrade()
        lastLift,lastGoal,lead=nil,nil,0
        resetRoad()
        -- A confirmed bog can still unload from the entry position.
        -- Never convert the unreliable grade error into stored lift.
        local rise=3.90*(math.sin(math.rad(a))-math.sin(math.rad(padPin)))
        local rescue=ok and s.guard and relief>0 and clamp(6*(relief-rise),0,.45) or 0
        return "pad",valve(rescue,a,-11.3,16,liftRate,dt),err,0,cross
    end
    local bank
    local correction=followPitch(a,err,dt,s)
    if ease>0 then cmd=clamp((err+ease)*6,-1,1)
    else cmd=clamp(cmd+correction,-1,1) end
    -- The grade sensor is already on the moving knife, including rake.
    -- Recover a low edge promptly without accelerating the downward cut.
    if err>.003 then cmd=max(cmd,min(1,8*err)) end
    if locked then
        local left,right=gradeEnds(err,cross)
        -- Protect the low corner while rolling or at the tilt stop. Keep
        -- the same crossfall through relief by lifting the whole blade.
        local low=max(left,right)-.025
        cmd=max(cmd,clamp(low*(low>0 and 8 or 6),-1,1))
        local request=abs(cross)>.006 and clamp(-8.5*cross,-1,1) or 0
        bank=valve(request,b,-12.4,12.4,bankRate,dt)
    end
    if ok then
        local before=valve(cmd,a,-11.3,16,liftRate,dt)
        if s.passFloor then cmd=max(cmd,s.passFloor) end
        if s.recoverLift then cmd=max(cmd,s.recoverLift) end
        if s.downLimit then cmd=max(cmd,-s.downLimit) end
        local unrestricted=s.downLimit and max(before,-s.downLimit) or before
        s.limited=s.passFloor and valve(cmd,a,-11.3,16,liftRate,dt)>unrestricted+.001
        if s.guard then cmd=max(0,cmd) end
        -- Do not sink a stationary tractor by pushing either corner
        -- into the bed. Allow height corrections in free air and lift.
        if abs(s.v)<.12 and (s.brake or abs(s.pedal)<.06) and
            ((s.grid and s.grid.clearance<=.045) or (s.cut or 0)>=500) then
            cmd=max(0,cmd)
            if locked then bank=0 end
        end
    end
    cmd=valve(cmd,a,-11.3,16,liftRate,dt)
    return ok and (s.skip or "auto") or "sensor",cmd,err,bank,cross
end

-- Keep recording even if AUTO lets go. No grade query or hydraulic demand
-- is needed for manual diagnostics. Record a takeover immediately.
local elapsed,lastMode,lastLoss=1,nil,0
local previousPose
local function motionTrace(body,seconds,s)
    local pose=horizontal(body)
    local lateral,turn=motion(previousPose,pose,seconds)
    previousPose=pose
    local drift=lateral and string.format("%.3f",lateral) or "?"
    local yaw=turn and string.format("%.2f",turn) or "?"
    local function reading(key)
        if s.trim~=nil then
            local ok,v=pcall(machine.lever,key)
            if ok and usable(v) then return string.format("%.1f",v) end
        end
        return "?"
    end
    print(string.format("D9 motion dt=%.3f side_mps=%s yaw_dps=%s support_kN=%s,%s pull_kN=%s,%s pivot_rise=%.3f brake=%d",
        seconds,drift,yaw,reading("pf_d9nl"),reading("pf_d9nr"),reading("pf_d9fl"),
        reading("pf_d9fr"),s.pivotRise or 0,s.brake and 1 or 0))
end
local lastYaw,lastTilt,lastRake,lastPin
local fastest,axis=0,"-"
local function jointRate(name,angle,old,dt)
    if old and abs(angle-old)>abs(fastest)*dt then
        fastest,axis=(angle-old)/dt,name
    end
end
local totals={low=0,high=0,bite=0,left=0,right=0}
local unreachable=0
local function report(dt,s,mode,cmd,err,cross,share,scale)
    -- A short deflection can be gone by the next periodic sample.
    local yaw,tilt,pitchPin,pin=machine.joint("ball.slew"),machine.joint("ball.tilt"),
        machine.joint("ball.rake"),machine.joint("lift_pin")
    if s.trim and s.trim~=0 then
        local key=s.trim>0 and "left" or "right"
        totals[key]=totals[key]+dt
    end
    if s.limited and not s.guard then totals.bite=totals.bite+dt end
    local stop=err and ((pin<=-11.25 and err<-.04 and "low") or (pin>=15.95 and err>.04 and "high"))
    if stop then totals[stop]=totals[stop]+dt end
    local prior=unreachable
    unreachable=stop and not s.skip and not s.guard and unreachable+dt or 0
    if prior<1 and unreachable>=1 and type(machine.toast)=="function" then
        pcall(machine.toast,"D9   Grade beyond blade reach")
    end
    if lastPin then
        jointRate("yaw",yaw,lastYaw,dt)
        jointRate("tilt",tilt,lastTilt,dt)
        jointRate("rake",pitchPin,lastRake,dt)
        jointRate("lift",pin,lastPin,dt)
    end
    lastYaw,lastTilt,lastRake,lastPin=yaw,tilt,pitchPin,pin
    elapsed=elapsed+dt
    local loss=(s.spin and 1 or 0)+(s.stall and 2 or 0)+(relief>0 and 4 or 0)
    if s.trim and s.trim~=0 then loss=loss+(s.trim>0 and 8 or 16) end
    if mode~="override" and elapsed<(abs(s.steer)>.45 and .25 or 1)
        and (elapsed<.25 or (mode==lastMode and loss==lastLoss)) then return end
    local seconds=elapsed
    elapsed,lastMode,lastLoss=0,mode,loss
    local gap=s.grid and s.grid.clearance
    if not gap and linked then
        local l,m,r=machine.lever("pf_map1"),machine.lever("pf_map2"),machine.lever("pf_map3")
        if usable(l) and usable(m) and usable(r) and max(abs(l),abs(m),abs(r))<=3 then
            gap=min(l,m,r)
        end
    end
    local tractor=machine.body("tractor")
    pcall(motionTrace,tractor,seconds,s)
    local angle=math.acos(clamp(tractor:up().y,-1,1))*57.29578
    local pitch=math.asin(clamp(tractor:forward().y,-1,1))*57.29578
    print(string.format("D9 blade yaw=%.2f tilt=%.2f rake=%.2f hand=%.2f,%.2f,%.2f,%.2f cross=%s anchor=%.3f flow=%.2f preview=%.3f peak=%s:%.1f guard=%d primary=%.2f bite=%.3f down=%.2f stop_s=%.2f,%.2f limited_s=%.2f trim_s=%.2f,%.2f",
        yaw,tilt,pitchPin,
        machine.lever("angle"),machine.lever("bank"),machine.lever("pitch"),machine.lever("lift"),
        cross and hold:locked() and string.format("%.3f",cross) or "?",anchor or 0,share,s.preview,axis,fastest,
        s.guard and 1 or 0,scale,s.bite or 0,s.downLimit or 1,
        totals.low,totals.high,totals.bite,totals.left,totals.right)..hydraulicTrace("lift_pin"))
    fastest,axis=0,"-"
    print(string.format("D9 mode=%s grid=%d v=%.2f tracks=%s tc=%s spin=%d stall=%d load=%.2f cut=%s min=%s lift=%.1f lean=%.1f pitch=%.1f pedal=%.2f steer=%.2f relief=%.3f err=%s cmd=%s",
        mode,s.grid and 9 or 0,s.v,s.l and string.format("%.2f,%.2f",s.l,s.r) or "?",
        s.trim and (s.trim==0 and "0" or string.format(s.trim>0 and "L%d" or "R%d",abs(s.trim))) or "off",
        s.spin and 1 or 0,s.stall and 1 or 0,s.load,s.cut and string.format("%.0f",s.cut) or "?",
        gap and string.format("%.3f",gap) or "?",pin,
        angle,pitch,s.pedal,s.steer,relief,err and string.format("%.3f",err) or "?",
        cmd and string.format("%.2f",cmd) or "?"))
end

function step(dt)
    if hold:update(dt,machine.lever("float")>.5) then reset() end
    if not usable(dt) or dt<=0 or dt>.12 or not machine.running() or not machine.occupied() then
        reset()
        clearTracks(0)
        lastPin,fastest,axis=nil,0,"-"
        previousPose,turnPose=nil,nil
        square=0
        wasFloating=false
        elapsed,unreachable=1,0
        level:set(hoist:command())
        return
    end
    pcall(fleetInput,dt)
    local ok,s=pcall(observe,dt)
    if not ok then s=nil end
    if not pcall(turnRate,dt,s) then turnPose=nil end
    if not pcall(traction,dt,s) then clearTracks(0) end
    local mode,cmd,err,bank,cross=bladeStep(dt,s)
    local share,scale=hydraulics(cmd,bank,dt,mode)
    if s and type(print)=="function" then pcall(report,dt,s,mode,cmd and cmd*scale,err,cross,share,scale) end
end
