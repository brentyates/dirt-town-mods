-- Prairie Line G14. The front ball is the common pivot for swing, lift and roll.
-- x left, y up, z ahead. The tilt pivot and blade rails rotate with the circle.
local lift = machine.ram("raise")
local roll = machine.ram("roll")
local saddle = machine.ram("linkbar")
local swing = machine.ram("reach")
local circle = machine.ram("rotate")
local tip = machine.ram("tilt")
local slide = machine.ram("offset")
local grade = terrainHold("finish")
local rad, sin, cos, abs = math.rad, math.sin, math.cos, math.abs
local function clip(v) return math.clamp(v,-1,1) end
local function lever(name)
    local v = machine.lever(name)
    return abs(v) > 0.06 and v or 0
end
-- Differential kinematics at the cutting edge. A cylinder request specifies
-- an end speed, including the effects of shift and circle angle on leverage.
local function geometry(h,b,c,p,x)
    local sh,ch,sb,cb,sc,cc = sin(h),cos(h),sin(b),cos(b),sin(c),cos(c)
    local y = -.692 - .208*cos(p) - .323*sin(p)
    local z = -.518 + .323*cos(p) - .208*sin(p)
    local u = cc*x + sc*z
    -- R_y(swing) R_z(bank) R_x(lift). Differentiate centre height
    -- and half the height difference with respect to lift and bank.
    local back = -2.48+cc*z-sc*x
    local a = -cb*(sh*y+ch*back)
    local d = cb*u-sb*(ch*y-sh*back)
    local f = 2.135*cb*ch*sc
    local g = 2.135*(cb*cc-sb*sh*sc)
    local height=1.04+sb*u+cb*(ch*y-sh*back)
    local halfRise=2.135*(sb*cc+cb*sh*sc)
    return a,d,f,g,height,halfRise
end

local function mix(h,b,c,p,x,centre,difference,automatic)
    local a,d,f,g=geometry(h,b,c,p,x)
    local det = a*g - f*d
    if det < .55 then return 0,0 end
    local v = (centre*g-difference*d) / (det*rad(5))
    local w = (difference*a-centre*f) / (det*rad(10))
    local k = math.max(1,abs(v),abs(w))
    v,w=v/k,w/k
    if automatic then
        -- At a lift stop there is no remaining end-to-end motion from
        -- elevation to cancel. Recompute roll with the available lift.
        local available=math.clamp(v,math.min(0,(rad(-7.5)-h)/rad(.5)),
                                     math.max(0,(rad(7.6)-h)/rad(.5)))
        if available~=v and g>.1 then
            v=available
            w=clip((difference/k-f*v*rad(5))/(g*rad(10)))
        end
    end
    return v,w
end

-- Positive margin violation for the prospective pose. Compare with the
-- current value so a request that backs out of a stop is still accepted.
local function risk(h,b,c,p,x,s)
    local sh,ch,sb,cb,sc,cc,ss,cs=sin(h),cos(h),sin(b),cos(b),sin(c),cos(c),sin(s),cos(s)
    local function point(u,y,z)
        local yy,zz=ch*y-sh*z,sh*y+ch*z
        local xx=cb*u-sb*yy
        return cs*xx+ss*zz,1.04+sb*u+cb*yy,3.08+cs*zz-ss*xx
    end
    -- Restrict steep banking to an outboard circle with the high end extended.
    local side = b >= 0 and 1 or -1
    local score = math.max(0, abs(b)-rad(20)-math.max(0,-s*side)*4.1,
        abs(b)-rad(24)-math.max(0,side*x)*.96,
        abs(b)+abs(c)-rad(87))
    for k=-1,1,2 do
        local X,Y,Z = point(k*.837,.068,-2.456)
        local dx,dy,dz = X-(cb*k*.95-sb*.218), Y-(2.282+sb*k*.95+cb*.218), Z-.68
        local length=math.sqrt(dx*dx+dy*dy+dz*dz)
        score=math.max(score,.922-length,length-1.897)
    end
    local rx,ry,rz=point(-.706,.048,-2.28)
    local length=math.sqrt((rx-.78)^2+(ry-2.29)^2+(rz-.84)^2)
    score=math.max(score,1.19-length,length-2.62)
    -- Sample both rails of the blade against conservative envelopes for
    -- front tyres, articulating tandems, access steps, cab and upper beam.
    local cp,sp=cos(p),sin(p)
    for row=0,1 do
        local dy,dz=-.208+.665*row,.323-.04*row
        local y,z=-.692+cp*dy-sp*dz,-.518+sp*dy+cp*dz
        for j=-6,6 do
            local u=x+j*(2.135/6)
            local X,Y,Z=point(cc*u+sc*z,y,-2.48+cc*z-sc*u)
            X=abs(X)
            score=math.max(score, math.min(1.70-X, Z-2.70, 1.55-Y),
                math.min(1.78-X,-1.78-Z,1.55-Y),
                math.min(1.31-X,-1.18-Z,Y-.39),
                math.min(1.07-X,-.65-Z,Y-1.13),
                math.min(.39-X,Y-1.78))
        end
    end
    return score
end

-- Under load, limit how far the drawbar can lower while in AUTO.
-- Work from actual ball elevation so even a buried target can be freed.
local contact, bog, pinned, coast = 0, 0, 0, 0
local startLift, minimumLift
local tipLeft,tipRight,approach=0,0,0
local roadInfo
local function resetCut()
    contact, bog, pinned, coast = 0, 0, 0, 0
    startLift, minimumLift = nil, nil
    tipLeft,tipRight,approach,roadInfo=0,0,0,nil
end

local function cutLimit(dt,h,err,locked)
    if not usable(dt) or dt<=0 or dt>.12 or not machine.occupied()
        or not machine.running() then
        resetCut()
        resetRoad()
        return nil
    end
    local pedal,brake=travelInput(),machine.lever("brake")
    local speed,force=machine.forward_speed(),machine.cut_force()
    if not usable(pedal) or not usable(brake) or not usable(speed)
        or type(force)~="number" or force~=force or abs(force)>1000000 then
        resetCut()
        resetRoad()
        return nil
    end
    if brake>.05 or machine.braking()~=false then
        brakeRoad(dt)
        resetCut()
        return nil
    end
    local reading=scanRoad(grade,dt,"board","drawbar",2.135,.14,.405,err,speed,pedal,abs(force))
    if pedal<-.05 or speed<-.15 then resetCut() return end
    roadInfo=reading
    local pulling=pedal>=.70
    -- Bias only the loaded end while approaching a ridge or catching a
    -- corner. A sustained stall still lifts the entire drawbar.
    local working=pulling and speed>.10 and abs(force)>=15000
    local left,right=0,0
    if working and locked and reading and speed<2.5 then
        if reading.left>2*reading.right then left=.032 end
        if reading.right>2*reading.left then right=.032 end
    end
    local grid=reading and reading.grid
    if grid and locked and pulling and speed>.10 then
        -- Ease a leading tip before impact. A ridge that continues
        -- behind the edge needs a lighter bite only when under load.
        local function ease(current,front,prior)
            local ahead=front and speed>=.85 and math.clamp((-front-.10)*.22,0,.032) or 0
            local trailing=working and grid.rear and grid.rear<-.06 and .014 or 0
            return math.max(prior,ahead,working and math.clamp(-current-.07,0,.032) or 0,trailing)
        end
        left=ease(grid.left,grid.frontL,left)
        right=ease(grid.right,grid.frontR,right)
    end
    tipLeft=tipLeft+math.clamp(left-tipLeft,-.07*dt,.13*dt)
    tipRight=tipRight+math.clamp(right-tipRight,-.07*dt,.13*dt)
    local target=0
    if pulling and speed>.10 and reading and reading.ahead and reading.distance<=speed*.85 then
        target=math.clamp((-reading.ahead-.10)*.25,0,.032)
    end
    approach=approach+math.clamp(target-approach,-.07*dt,.13*dt)
    local touching=workingEdge(reading,abs(force))
    contact = pulling and touching and .30 or math.max(0,contact-dt)
    bog = pulling and touching and speed<.75 and abs(force)>=75000 and bog+dt or 0
    -- Wheelspin can unload the blade. Once pinned, wait for movement.
    pinned = pulling and speed<.20 and (contact>0 or pinned>=.45) and pinned+dt or 0
    local stuck=pinned>=.45
    if stuck or bog>=.18 or (touching and reading and reading.strain) then
        if not startLift or (stuck and pinned-dt<.45) then
            if type(print)=="function" then
                print(string.format("G14-auto %s speed=%.2f cut=%.0f lift=%.2f",
                    stuck and "pinned" or "easing",speed,force,math.deg(h)))
            end
        end
        if not startLift then
            startLift,minimumLift=h,h
            forgetGrade()
        end
        local limit=math.min(rad(7.6),startLift+rad(stuck and 6.5 or 1.2))
        if minimumLift<limit then
            minimumLift=math.min(limit,minimumLift+rad(stuck and 5 or 2.5)*dt)
        end
        coast=.35
    elseif minimumLift then
        coast=math.max(0,coast-dt)
        if coast==0 then
            -- Ease the blade back in over the next few metres.
            minimumLift=minimumLift-rad(math.clamp(speed*1.6,1,3))*dt
            if minimumLift<=startLift then resetCut() end
        end
    end
    if minimumLift then return clip((minimumLift-h)*12/rad(5)) end
end

-- Follow each end separately before converting to lift and bank. A
-- maximum lowering request at the centre must never bury the low end.
-- Add measured motion of the target relative to the frame. Including
-- actual blade height cancels the lift and bank caused by our own valves.
local lastLeft,lastRight,leadLeft,leadRight
local lastCentre,centreLead=nil,0
local function endRate(error,lead)
    if abs(error)<=.001 then return 0 end
    local rate=error*(error>0 and 6 or 4)
    if rate*lead>0 then rate=rate+lead end
    return math.clamp(rate,-.24,.32)
end

local function followEnds(h,b,c,p,x,err,cross,limit,dt)
    local left,right=gradeEnds(err,cross)
    local _,_,_,_,height,halfRise=geometry(h,b,c,p,x)
    local goalLeft,goalRight=height+halfRise+left,height-halfRise+right
    if lastLeft and usable(dt) and dt>0 and dt<=.12
        and abs(goalLeft-lastLeft)<.55*dt and abs(goalRight-lastRight)<.55*dt then
        -- Keep the longer filter for changes between terrain samples.
        local lag=grade.smoothing and .085 or .04
        leadLeft=gradeVelocity(leadLeft,goalLeft-lastLeft,dt,.55,lag)
        leadRight=gradeVelocity(leadRight,goalRight-lastRight,dt,.55,lag)
    else
        leadLeft,leadRight=0,0
    end
    lastLeft,lastRight=goalLeft,goalRight
    -- Keep soil relief out of the measured motion of the design line.
    local l=endRate(left+math.max(tipLeft,approach),leadLeft)
    local r=endRate(right+math.max(tipRight,approach),leadRight)
    -- Square up while descending from transport height. The high end
    -- can drop, but slow the low end until the crossfall catches up.
    local descent=math.min(0,-.24+2*abs(cross))
    if cross>0 then r=math.max(r,descent)
    elseif cross<0 then l=math.max(l,descent) end
    -- Stop the descent in tip space so the mix does not bank in
    -- anticipation of a hoist stroke that will never take place.
    if pinned>0 then l,r=math.max(l,0),math.max(r,0) end
    local centre,diff=(l+r)*.5,(l-r)*.5
    -- Both tips can hit the upward rate limit in a depression. Their
    -- clipped speeds then agree even though the blade is still tilted.
    -- Preserve the bank request through the upper lift stop.
    if left>0 and right>0 and (l>=.32 or r>=.32) then
        diff=math.clamp(-3*cross,-.26,.26)
        centre=math.max(centre,abs(diff))
    end
    if limit and limit*.25>centre then
        if limit>=0 then
            centre,diff=math.max(limit*.25,l,r),0
        else
            centre=limit*.25
        end
    end
    return mix(h,b,c,p,x,centre,diff,true)
end

local traceTime,aboveReach=0,0
function step(dt)
    pcall(fleetInput,dt,true)
    local h,b,c,p=rad(machine.joint("ball.elevation")),rad(machine.joint("ball.incline")),rad(machine.joint("turn")),rad(machine.joint("rake"))
    local s,x = rad(machine.joint("ball.swing")),machine.joint("slide")
    local v,w=lever("lift"),lever("bank")
    local l,r=lever("left_end"),lever("right_end")
    local a,t,q,m=lever("angle"),lever("pitch"),lever("shift"),lever("side")
    local ends = l ~= 0 or r ~= 0
    local hand = ends or v ~= 0 or w ~= 0
    local floating=machine.lever("skim") > .5
    if grade:update(dt,hand or floating or abs(b)>rad(20) or abs(c)>rad(60)) then
        resetCut()
        resetRoad()
        forgetGrade()
        lastLeft,lastRight=nil,nil
        traceTime,aboveReach=0,0
    end
    if floating and (hand or abs(b)>rad(14)) then
        machine.release("skim")
        floating=false
    end
    if grade:engaged() and (hand or floating or abs(b)>rad(20) or abs(c)>rad(60)) then
        grade:let_go()
    end
    if not grade:engaged() then
        forgetGrade()
        resetRoad()
        resetCut()
        traceTime=0
        aboveReach=0
    end
    local gradeError,crossError
    if ends then
        v,w=mix(h,b,c,p,x,.115*(l+r),.115*(l-r))
    elseif grade:engaged() then
        local locked=grade:locked()
        local effort, err, de=gradeDemand(grade,locked,dt,11)
        if effort~=nil then
            local ok,limit=pcall(cutLimit,dt,h,err,locked)
            if not ok then
                resetRoad()
                resetCut()
                limit=nil
            end
            gradeError=err
            if locked then
                crossError=de
                v,w=followEnds(h,b,c,p,x,err,de,limit,dt)
            else
                -- Height-only hold leaves bank in the operator's hands.
                -- Remove the drawbar's own motion before predicting pitch.
                if roadInfo and not limit and roadInfo.pedal>.1 and roadInfo.speed>.15 then
                    local arm,_,_,_,height=geometry(h,b,c,p,x)
                    local goal=height+err
                    centreLead=lastCentre and gradeVelocity(centreLead,goal-lastCentre,dt,.45,.10) or 0
                    lastCentre=goal
                    if arm>1 and abs(err)>.003 and err*centreLead>0 then
                        effort=clip(effort+math.clamp(centreLead/(arm*rad(5)),-.25,.40))
                    end
                else
                    lastCentre,centreLead=nil,0
                end
                if approach>0 then effort=math.max(effort,clip((err+approach)*11)) end
                v=limit and math.max(effort,limit) or effort
            end
            -- Keep the bank correction and run the resulting pair through
            -- the normal end-stop and chassis checks below.
            if pinned>0 then v=math.max(0,v) end
        else
            resetRoad()
            resetCut()
        end
    end
    if not crossError then lastLeft,lastRight=nil,nil end
    if not gradeError or crossError then lastCentre,centreLead=nil,0 end
    local ringError=math.deg(b)-machine.joint("index")
    if abs(ringError)>3 and w*ringError>0 then
        w=0
        if crossError then v=math.max(v,0) end
    end
    if v~=0 or w~=0 or a~=0 or t~=0 or m~=0 or q~=0 then
        local dtp=math.clamp(dt*2,.055,.13)
        local H,B=h+v*rad(5)*dtp,b+w*rad(10)*dtp
        local C,P=c+a*rad(15)*dtp,p+t*rad(10)*dtp
        local X,S=x+m*.255*dtp,s+q*rad(6)*dtp
        local proposed=risk(H,B,C,P,X,S)
        if proposed>0 then
            local limit=risk(h,b,c,p,x,s)+.00001
            if proposed>limit then
                -- Rebuild a safe move starting with the two edge speeds.
                -- Keep their lift/roll pair together. Each additional motion
                -- must clear the machine with all accepted motions included.
                if (v~=0 or w~=0) and risk(H,B,c,p,x,s)>limit then
                    -- At a bank guard, keep raising if lift alone is
                    -- clear and raises both tips. Keep manual ends paired.
                    local liftAlone=crossError and v>0 and risk(H,b,c,p,x,s)<=limit
                    if liftAlone then
                        local a,_,f=geometry(h,b,c,p,x)
                        liftAlone=a>abs(f)
                    end
                    if not liftAlone then v,H=0,h end
                    w,B=0,b
                end
                if q~=0 and risk(H,B,c,p,x,S)>limit then q,S=0,s end
                if m~=0 and risk(H,B,c,p,X,S)>limit then m,X=0,x end
                if t~=0 and risk(H,B,c,P,X,S)>limit then t,P=0,p end
                if a~=0 and risk(H,B,C,P,X,S)>limit then a=0 end
            end
        end
    end
    if gradeError and usable(dt) and machine.occupied and machine.occupied() then
        if gradeError>.10 and h>rad(7.45) then
            if aboveReach<.6 and aboveReach+dt>=.6 and type(machine.toast)=="function" then
                pcall(machine.toast,"G14   Full lift, grade above reach")
            end
            aboveReach=aboveReach+dt
        elseif h<rad(6.5) or gradeError<.03 then
            aboveReach=0
        end
        traceTime=traceTime-dt
        if traceTime<=0 and type(print)=="function" then
            traceTime=1
            print(string.format("G14-grade centre=%.3f cross=%s elevation=%.2f bank=%.2f turn=%.2f lift=%.2f roll=%.2f relief=%s ahead=%s tipL=%.3f tipR=%.3f strain=%s grid=%s",
                gradeError,crossError and string.format("%.3f",crossError) or "manual",
                math.deg(h),math.deg(b),math.deg(c),v,w,tostring(minimumLift~=nil),roadInfo and roadInfo.ahead and string.format("%.3f",roadInfo.ahead) or "?",
                tipLeft,tipRight,tostring(roadInfo and roadInfo.strain or false),roadInfo and roadInfo.grid and "9" or "off")..hydraulicTrace("ball.elevation"))
        end
    end
    if floating then lift:float() else lift:ask(v,1) end
    roll:ask(w,1)
    saddle:ask(clip((10*w+6*ringError)/13),1)
    swing:ask(q,1)
    circle:ask(a,1)
    tip:ask(t,1)
    slide:ask(m,1)
end
