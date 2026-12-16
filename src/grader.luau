-- Prairie Line G14. The front ball is the common pivot for swing, lift and roll.
-- x left, y up, z ahead. The tilt pivot and blade rails rotate with the circle.
local lift = machine.ram("raise")
local roll = machine.ram("roll")
local saddle = machine.ram("linkbar")
local swing = machine.ram("reach")
local circle = machine.ram("rotate")
local tip = machine.ram("tilt")
local slide = machine.ram("offset")
local grade = machine.grade("finish")
local rad, sin, cos, abs = math.rad, math.sin, math.cos, math.abs
local function clip(v) return math.clamp(v,-1,1) end
local function lever(name)
    local v = machine.lever(name)
    return abs(v) > 0.06 and v or 0
end
-- Differential kinematics at the cutting edge. A cylinder request specifies
-- an end speed, including the effects of shift and circle angle on leverage.
local function mix(h,b,c,p,x,centre,difference)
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
    local det = a*g - f*d
    if det < .55 then return 0,0 end
    local v = (centre*g-difference*d) / (det*rad(5))
    local w = (difference*a-centre*f) / (det*rad(10))
    local k = math.max(1,abs(v),abs(w))
    return v/k,w/k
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
local function resetCut()
    contact, bog, pinned, coast = 0, 0, 0, 0
    startLift, minimumLift = nil, nil
end

local function cutLimit(dt,h)
    if not usable(dt) or dt<=0 or dt>.12 or not machine.occupied()
        or not machine.running() or machine.braking()~=false then
        resetCut()
        return nil
    end
    local pedal,brake=machine.lever("travel"),machine.lever("brake")
    local speed,force=machine.forward_speed(),machine.cut_force()
    if not usable(pedal) or not usable(brake) or not usable(speed)
        or type(force)~="number" or force~=force or abs(force)>1000000
        or brake>.05 or pedal<-.05 or speed<-.15 then
        resetCut()
        return nil
    end
    local pulling=pedal>=.70
    contact = pulling and abs(force)>=5000 and .30 or math.max(0,contact-dt)
    bog = pulling and speed<.75 and abs(force)>=75000 and bog+dt or 0
    -- Wheelspin can unload the blade. Once pinned, wait for movement.
    pinned = pulling and speed<.20 and (contact>0 or pinned>=.45) and pinned+dt or 0
    local stuck=pinned>=.45
    if stuck or bog>=.18 then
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

function step(dt)
    local h,b,c,p=rad(machine.joint("ball.elevation")),rad(machine.joint("ball.incline")),rad(machine.joint("turn")),rad(machine.joint("rake"))
    local s,x = rad(machine.joint("ball.swing")),machine.joint("slide")
    local v,w=lever("lift"),lever("bank")
    local l,r=lever("left_end"),lever("right_end")
    local a,t,q,m=lever("angle"),lever("pitch"),lever("shift"),lever("side")
    local ends = l ~= 0 or r ~= 0
    local hand = ends or v ~= 0 or w ~= 0
    local floating=machine.lever("skim") > .5
    if floating and (hand or abs(b)>rad(14)) then
        machine.release("skim")
        floating=false
    end
    if grade:engaged() and (hand or floating or abs(b)>rad(20) or abs(c)>rad(60)) then
        grade:let_go()
    end
    if not grade:engaged() then
        forgetGrade()
        resetCut()
    end
    if ends then
        v,w=mix(h,b,c,p,x,.115*(l+r),.115*(l-r))
    elseif grade:engaged() then
        local locked=grade:locked()
        local effort, _, de=gradeDemand(grade,locked,dt,11)
        if effort~=nil then
            local ok,limit=pcall(cutLimit,dt,h)
            if not ok then
                resetCut()
                limit=nil
            end
            local easing=limit and limit>effort
            if easing then effort=limit end
            if locked then
                -- Lift both ends together during relief. With the circle
                -- turned, lift alone could leave the near corner stuck.
                local diff = not easing and abs(de)>.002 and -.22*clip(10*de) or 0
                v,w=mix(h,b,c,p,x,.25*effort,diff)
            else
                v=effort
            end
        else
            resetCut()
        end
    end
    local ringError=math.deg(b)-machine.joint("index")
    if abs(ringError)>3 and w*ringError>0 then w=0 end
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
                    v,w,H,B=0,0,h,b
                end
                if q~=0 and risk(H,B,c,p,x,S)>limit then q,S=0,s end
                if m~=0 and risk(H,B,c,p,X,S)>limit then m,X=0,x end
                if t~=0 and risk(H,B,c,P,X,S)>limit then t,P=0,p end
                if a~=0 and risk(H,B,C,P,X,S)>limit then a=0 end
            end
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
