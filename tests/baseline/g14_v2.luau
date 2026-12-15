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
local function valid(n)
    return type(n) == "number" and n == n and abs(n) < 10000
end

-- Differential kinematics at the cutting edge. A cylinder request specifies
-- an end speed, including the effects of shift and circle angle on leverage.
local function mix(h,b,c,p,x,centre,difference)
    local sh,ch,sb,cb,sc,cc = sin(h),cos(h),sin(b),cos(b),sin(c),cos(c)
    local y = -.692 - .208*cos(p) - .323*sin(p)
    local z = -.518 + .323*cos(p) - .208*sin(p)
    local u = cc*x + sc*z
    local a = -sh*(sb*u+cb*y) - ch*(-2.48+cc*z-sc*x)
    local d = ch*(cb*u-sb*y)
    local f = 2.135*(ch*sc-sh*sb*cc)
    local g = 2.135*ch*cb*cc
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
        local xx=cb*u-sb*y
        local yy=sb*u+cb*y
        local zz=sh*yy+ch*z
        return cs*xx+ss*zz,1.04+ch*yy-sh*z,3.08+cs*zz-ss*xx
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

function step(dt)
    local h,b,c,p=rad(machine.joint("elevation")),rad(machine.joint("incline")),rad(machine.joint("turn")),rad(machine.joint("rake"))
    local s,x = rad(machine.joint("swing")),machine.joint("slide")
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
    if ends then
        v,w=mix(h,b,c,p,x,.115*(l+r),.115*(l-r))
    elseif grade:engaged() then
        local e=grade:error()
        local de=grade:locked() and grade:cross_error() or 0
        if valid(e) and valid(de) then
            -- Positive height error raises the edge. Positive cross error
            -- requests right end high, the opposite of our +Z bank.
            local up = abs(e)>.003 and .25*clip(11*e) or 0
            local diff = abs(de)>.002 and -.22*clip(10*de) or 0
            if grade:locked() then
                v,w=mix(h,b,c,p,x,up,diff)
            else
                v=up/.25
            end
        else grade:let_go() end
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
