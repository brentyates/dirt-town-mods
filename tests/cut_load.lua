-- Offline PS14 experiment. Bias only the simulated error passed to the packaged
-- controller. No game API for setting grade or measuring wheel slip is assumed.
local file,mass,power,pull=arg[1],tonumber(arg[2]),tonumber(arg[3]),tonumber(arg[4])
local function clamp(x,a,b) return math.max(a,math.min(b,x)) end
math.clamp=clamp
local out=print
local held,err,ask,hand,speed
local grade={engaged=function()return held end, error=function()return err end,
             let_go=function()held=false end}
machine={
  grade=function(n)assert(n=='road')return grade end,
  lever=function(n)return ({lift=hand,travel=1,door=0,pusher=0})[n] end,
  ram=function(n)
    assert(n=='height','the loading pass must never request the ejector')
    return {ask=function(_,v,r)assert(not ask and math.abs(v)<=1 and r==1)ask=v end}
  end,
  joint=function(n)return assert(({gate=36,push=0})[n]) end,
  forward_speed=function()return speed end,
  occupied=function()return true end,running=function()return true end
}
-- Test a temporary reduction of bite when slowing in a sustained heavy cut.
-- These thresholds belong to the model. They are not calibrated game values.
local function relief()
  local slow,bias=0,0
  return function(dt,drive,force,v,braking,travel)
    if not held or math.abs(hand)>.1 or braking
        or not (drive and drive>=0 and drive<=1 and force and force>=0 and force<math.huge
                and v and v>=0 and v<math.huge and travel and travel>=.7 and travel<=1) then
      slow,bias=0,0
    elseif drive>.9 and force>.7*pull and v<.7 then
      slow=slow+dt
      if slow>=.2 then bias=math.min(.06,bias+.06*dt) end
    else
      slow=0
      bias=math.max(0,bias-.025*dt)
    end
    return bias
  end
end

local function run(hz,assist)
  local dt=1/hz
  local adjust=relief()
  held,speed,hand=true,1,0
  -- Engage while moving, which leaves automatic spreading disarmed.
  print=function(s)assert(not s:find('manual only:',1,true),s)end
  dofile(file)
  local y,distance,stall,peak,removed=0,0,0,0,0
  for i=1,10*hz do
    local t=i*dt
    -- Uniform 10 cm cut. A time window of higher resistance makes both
    -- cases face the same duration, even if one comes to a complete stop.
    local depth=math.max(0,.10-y)
    local hard=t>1 and t<=5
    local resistance=pull*(hard and 1.2 or .45)*depth/.10
    local drag=.08*pull
    local available=math.min(pull,power/math.max(speed,.01))
    local drive=math.min(1,(resistance+drag)/available)
    local bias=assist and adjust(dt,drive,resistance,speed,false,1) or 0
    err=bias-y
    ask=nil
    step(dt)
    assert(held and ask and math.abs(bias)<=.06)
    -- Simplified speed governor at 1 m/s, limited by longitudinal force.
    speed=clamp(speed+dt*(available-resistance-drag)/mass,0,1)
    distance=distance+speed*dt
    removed=removed+speed*dt*depth*3
    if speed<.05 then stall=stall+dt end
    y=y-ask*.32*dt
    peak=math.max(peak,y)
    assert(y>=-1e-8 and y<=.06001)
  end
  print=out
  assert(math.abs(y)<=.0031,'failed to return to grade')
  hand=1;ask=nil;step(dt);assert(not held and ask==nil)
  return {stall=stall,distance=distance,peak=peak,volume=removed}
end

for _,hz in ipairs({30,60,120})do
  local a,b=run(hz,false),run(hz,true)
  assert(a.stall>b.stall and b.distance>a.distance and b.peak>0)
  out(string.format('PS14 synthetic cut %d Hz: stopped %.2f -> %.2f s, travel %.2f -> %.2f m, peak relief %.1f mm, swept %.2f -> %.2f m3',
      hz,a.stall,b.stall,a.distance,b.distance,1000*b.peak,a.volume,b.volume))
  held,hand=true,0
  local adjust=relief()
  for i=1,hz do assert(adjust(1/hz,.2,pull,.4,false,1)==0) end -- low drive load
  for i=1,hz do assert(adjust(1/hz,1,0,.4,false,1)==0) end -- hill without cutting
  for i=1,hz do assert(adjust(1/hz,1,pull,1,false,1)==0) end -- still moving well
  for i=1,math.floor(hz*.15) do assert(adjust(1/hz,1,pull,.4,false,1)==0) end
  for _,stop in ipairs({
    function()hand=1 end,function()held=false end,
    function(s)s.drive=nil end,function(s)s.force=0/0 end,function(s)s.v=nil end,
    function(s)s.braking=true end,function(s)s.v=-.2 end,function(s)s.travel=0 end
  }) do
    held,hand=true,0
    local s={drive=1,force=pull,v=.4,braking=false,travel=1}
    local function sample()return adjust(1/hz,s.drive,s.force,s.v,s.braking,s.travel)end
    for i=1,hz do sample() end
    assert(sample()>0)
    stop(s)
    assert(sample()==0)
  end
end
