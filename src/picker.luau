local hoist,tip=machine.ram("hoist"),machine.ram("tip")
local shoulder,elbow=machine.ram("shoulder"),machine.ram("elbow")
local clamp,abs=math.clamp,math.abs
local sin,cos,rad,deg=math.sin,math.cos,math.rad,math.deg

local PIN_Z,PIN_Y=3.02,1.62
local ARM,REACH=1.65,1.55
local ARM_REST,REACH_REST=.2260044270568563,-1.6859147505655399
local OPEN_Z,OPEN_Y=5.10,2.65
local attitude,trace=nil,0

local function valid(n)
    return type(n)=="number" and n==n and abs(n)<1000000
end

local function tipAt(a,b)
    local p=ARM_REST+rad(a)
    local q=REACH_REST+rad(a+b)
    return PIN_Z+ARM*cos(p)+REACH*cos(q),PIN_Y+ARM*sin(p)+REACH*sin(q)
end

local function anglesFor(z,y)
    z,y=z-PIN_Z,y-PIN_Y
    local d=clamp(math.sqrt(z*z+y*y),.35,ARM+REACH-.02)
    local bend=-math.acos(clamp((d*d-ARM*ARM-REACH*REACH)/(2*ARM*REACH),-1,1))
    local p=math.atan2(y,z)-math.atan2(REACH*sin(bend),ARM+REACH*cos(bend))
    return deg(p-ARM_REST),deg(bend-(REACH_REST-ARM_REST))
end

local function drive(ram,request,angle,lo,hi,rate,dt)
    local span=rate*math.max(.06,dt)
    ram:ask(clamp(request,math.max(-1,math.min(0,(lo-angle)/span)),math.min(1,math.max(0,(hi-angle)/span))),1)
end

local function pullHeight(z)
    return .38+clamp(4.55-z,-.70,1.05)*(z>4.55 and .20 or .115)
end

-- Work from measured angles, so a blocked stroke cannot wind up or skip
-- ahead. The two endpoints are stops. Releasing either key holds both pins.
local function sweep(hand,a,b,dt)
    if abs(hand)<=.06 then
        shoulder:ask(0,1)
        elbow:ask(0,1)
        return
    end
    local z,y=tipAt(a,b)
    local tz,ty
    if hand<0 then
        -- Lift clear before reaching forward, including mid-pull reversals.
        -- Keep the shoulder within its travel near the back of the hopper.
        ty=OPEN_Y
        tz=y>2.40 and OPEN_Z or math.max(z,3.50+.55*math.max(0,y-1.20))
    else
        -- Descend over the comb, then draw inward just above its slope.
        local floor=pullHeight(z)
        if y>floor+.12 then
            tz=z>5 and 5.25 or z
            ty=floor
        else
            tz=math.max(3.50,z-.22)
            ty=pullHeight(tz)
        end
    end
    local dz,dy=tz-z,ty-y
    local k=math.min(1,.22/math.max(.001,math.sqrt(dz*dz+dy*dy)))
    local ta,tb=anglesFor(z+k*dz,y+k*dy)
    local gain=8*abs(hand)
    drive(shoulder,(ta-a)*gain/62,a,-60,95,62,dt)
    drive(elbow,(tb-b)*gain/95,b,-80,78,95,dt)
end

function step(dt)
    local lift,curl=machine.joint("lift_pin"),machine.joint("curl_pin")
    local a,b=machine.joint("shoulder"),machine.joint("elbow")
    if not valid(dt) or dt<=0 or dt>.12 or not machine.occupied() or not machine.running()
        or not (valid(lift) and valid(curl) and valid(a) and valid(b)) then
        attitude=nil
        hoist:ask(0,1) tip:ask(0,1) shoulder:ask(0,1) elbow:ask(0,1)
        return
    end
    local handLift,handCurl,handRake=machine.lever("lift"),machine.lever("curl"),machine.lever("rake")
    local pose=lift+curl
    drive(hoist,handLift,lift,-6,52,13,dt)
    -- Preserve the operator's bucket angle as the arms move.
    if not attitude or abs(handCurl)>.06 then attitude=pose end
    local request=abs(handCurl)>.06 and handCurl or (abs(attitude-pose)>.25 and .14*(attitude-pose) or 0)
    drive(tip,request,curl,-100,28,26,dt)
    sweep(handRake,a,b,dt)
    trace=trace-dt
    if trace<=0 then
        trace=1.5
        local z,y=tipAt(a,b)
        print(string.format("R30 lift=%.1f tilt=%.1f rakeZ=%.2f rakeY=%.2f hand=%.2f,%.2f,%.2f",
            lift,pose,z,y,handLift,handCurl,handRake)..hydraulicTrace("lift_pin"))
    end
end
