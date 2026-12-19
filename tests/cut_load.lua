-- Run the shipped PS14 step with simulated readings. The game error always
-- points at the original grade. Only the controller can ease the cut.
local file,mass,power,pull=arg[1],tonumber(arg[2]),tonumber(arg[3]),tonumber(arg[4])
local function clamp(x,a,b) return math.max(a,math.min(b,x)) end
math.clamp=clamp
local out=print
local s,ask,unexpected,log,notices
local grade={locked=function()return false end,
  engaged=function()return s.held end, error=function()return s.err end,
             let_go=function()s.held=false end}
machine={
  grade=function(n)assert(n=='road')return grade end,
  lever=function(n)return s[n] end,
  ram=function(n)
    if n=='unload' and s.pusher~=0 then
      return {ask=function(_,v) assert(v==s.pusher) end}
    end
    if n~='height' then unexpected=n end
    return {ask=function(_,v,r)
      assert(ask==nil and math.abs(v)<=1 and r==1)
      ask=v
    end}
  end,
  joint=function(n)return s[n] end,
  forward_speed=function()return s.v end,
  occupied=function()return s.seat end,running=function()return s.running end,
  braking=function()return s.braking end,
  drive_load=function()return s.drive end,
  cut_force=function()if s.failed then error('missing force')end return s.force end,
  toast=function(msg)notices[#notices+1]=msg end
}
print=function(msg)log[#log+1]=msg end
local function reset()
  s={held=true,seat=true,running=true,err=0,travel=1,lift=0,bank=0,door=0,pusher=0,stop=0,
     gate=36,push=0,haul=0,drop=0,braking=false,v=.4,drive=1,force=pull}
  log,notices,unexpected={},{},nil
  dofile(file)
end
local function tick(dt)
  ask=nil
  step(dt)
  assert(not unexpected,'requested another ram during loading')
  return ask
end
local function run(hz,assist,traction)
  local dt=1/hz
  reset()
  s.v=1
  -- The control run sees the same resistance but no forward lever demand.
  -- Both cases use the same scripted traction and hold the original grade.
  if not assist then s.travel=0 end
  local y,distance,stall,peak,removed=0,0,0,0,0
  for i=1,10*hz do
    local t=i*dt
    local depth=math.max(0,.10-y)
    local hard=t>1 and t<=5
    local resistance=pull*(hard and 1.2 or .45)*depth/.10
    local drag=.08*pull
    -- Limit available drawbar pull independently of cut resistance.
    -- This is a stress test, not a model of tyre pressure or sinkage.
    local available=math.min(pull*traction,power/math.max(s.v,.01))
    s.drive=math.min(1,(resistance+drag)/available)
    s.force=resistance
    s.err=-y
    tick(dt)
    assert(s.held and ask)
    s.v=clamp(s.v+dt*(available-resistance-drag)/mass,0,1)
    distance=distance+s.v*dt
    removed=removed+s.v*dt*depth*3
    if s.v<.05 then stall=stall+dt end
    y=y-ask*.32*dt
    peak=math.max(peak,y)
    assert(y>=-1e-8 and y<=(traction==1 and .06001 or .15))
  end
  assert(math.abs(y)<=.0031,'failed to return to grade')
  assert(#notices==(assist and 2 or 1) and #log<=13)
  return {stall=stall,distance=distance,peak=peak,volume=removed}
end

for _,hz in ipairs({30,60,120})do
  local dt=1/hz
  local a,b=run(hz,false,1),run(hz,true,1)
  assert(a.peak==0 and a.stall>b.stall and b.distance>a.distance and b.peak>0)
  out(string.format('PS14 synthetic cut %d Hz: stopped %.2f -> %.2f s, travel %.2f -> %.2f m, peak relief %.1f mm, swept %.2f -> %.2f m3',
      hz,a.stall,b.stall,a.distance,b.distance,1000*b.peak,a.volume,b.volume))

  assert(b.stall<.01 and b.distance>9.5 and b.volume>2.05)
  local limited=run(hz,true,.75)
  assert(limited.stall<.60 and limited.distance>9 and limited.volume>1.8)
  out(string.format('PS14 at 75%% available pull %d Hz: stopped %.2f s, travel %.2f m, swept %.2f m3',
      hz,limited.stall,limited.distance,limited.volume))

  for k,v in pairs({force=112750,travel=.69,v=1.10}) do
    reset();s[k]=v
    for i=1,hz do assert(tick(dt)==0,k) end
  end
  -- Ease at a rolling speed and load that previously went untreated.
  -- Two short pulses separated by a gap must not combine.
  reset();s.force=125000;s.v=.95
  for i=1,math.floor(hz*.10) do assert(tick(dt)==0) end
  s.force=0;assert(tick(dt)==0)
  s.force=125000
  for i=1,math.floor(hz*.10) do assert(tick(dt)==0) end
  for i=1,math.ceil(hz*.09) do tick(dt) end
  assert(ask<0,'missed early relief on a moving cut')
  -- One light contact followed by unloaded travel should not arm rescue.
  reset();s.v=.22;s.force=20000;tick(dt);s.force=0
  for i=1,hz do assert(tick(dt)==0) end
  s.force=20000
  for i=1,math.floor(.32*hz) do assert(tick(dt)==0) end
  for i=1,math.ceil(.10*hz) do tick(dt) end
  assert(ask<0,'late low-speed rescue under light contact')
  -- Parked without throttle. Forward demand can recover a pinned start.
  reset();s.v=0;s.travel=0
  for i=1,hz do assert(tick(dt)==0) end
  s.travel=1
  for i=1,hz do tick(dt) end
  assert(ask<0)
  reset();tick(dt);s.v=0
  for i=1,3*hz do tick(dt) end
  assert(ask<0)
  s.err=-.52;assert(tick(dt)==0,'sustained stall relief must saturate at 520 mm')
  s.err=-.53;assert(tick(dt)==0,'must hold above eased grade while pinned')
  s.v,s.force=1,0
  for i=1,math.floor(.30*hz) do assert(tick(dt)==0,'lowered during recovery') end
  for i=1,math.ceil(.10*hz) do tick(dt) end
  assert(ask>0,'must lower after clearing the stall')
  s.err=0;s.travel=0
  for i=1,7*hz do tick(dt) end
  assert(ask==0)

  -- Valley. Full pedal and wheelspin, but intermittent resistance well
  -- below the fast heavy-cut trigger. Follow the physical valve rate.
  reset();s.v=0
  for i=1,hz do s.force=0;assert(tick(dt)==0) end
  local y=0
  for i=1,3*hz do
    s.force=({10000,45000,0,0,170000,0})[i%6+1]
    if i>hz then s.force=0 end
    s.v=i%2==0 and -.03 or .04
    s.err=-y
    tick(dt)
    y=y-ask*.32*dt
    if i<.35*hz then assert(y==0) end
  end
  assert(y>.46 and y<=.521,'failed to break out under pulsed load')
  s.force,s.v=0,1
  for i=1,8*hz do
    s.err=-y;tick(dt);y=y-ask*.32*dt
  end
  assert(math.abs(y)<=.0031,'failed to settle after wheelspin')

  -- Flower Hill. The edge is 253 mm above a buried target. Pump load
  -- reaches 100% and the chassis rocks across zero at full travel.
  reset();tick(dt)
  s.err=-.253
  for i=1,hz do
    s.v=i%2==0 and -.04 or .07
    s.drive=i%2==0 and .212 or .544
    s.force=i%2==0 and 215135 or 258076
    tick(dt)
    if i>=hz*.30 then assert(ask<0,'must lift above the pinned edge') end
  end
  s.v=1;s.force=0
  for i=1,10*hz do tick(dt) end
  assert(ask==1,'must return to native grade after recovery')

  -- A deeper pass pinned 445 mm above grade. Tolerate a brief rebound
  -- under forward power, but drop the assist if the machine rolls back.
  reset();tick(dt)
  s.err=-.445;s.drive=.01;s.force=253061;s.v=.03
  for i=1,hz do tick(dt) end
  s.v=-.14
  for i=1,math.floor(hz*.10) do assert(tick(dt)<0) end
  s.v=.03;assert(tick(dt)<0)
  s.v=-.14
  for i=1,math.ceil(hz*.16) do tick(dt) end
  assert(ask>0 and s.held)
  for i=1,hz do assert(tick(dt)>0,'rearmed while rolling back') end

  for _,pause in ipairs({
    function()s.force=0/0 end,function()s.v=nil end,function()s.failed=true end,
    function()s.running=false end,function()s.braking=true end,function()s.stop=1 end,
    function()s.v=-.2 end,function()s.travel=-1 end,function()s.seat=false end,
    function()s.gate=-10 end,function()s.push=3 end,function()return .2 end
  }) do
    reset()
    for i=1,hz do tick(dt) end
    assert(ask<0)
    local before=s
    s={};for k,v in pairs(before)do s[k]=v end
    assert(tick(pause() or dt)==0 and s.held,'grade must survive interruption')
    s=before;s.err=.03
    assert(tick(dt)<0,'ordinary grade lift still available')
    s.err=0
    for i=1,hz do tick(dt) end
    assert(ask<0,'load assist did not resume')
  end

  for _,release in ipairs({function()s.lift=1 end,function()s.held=false end,
    function()s.pusher=1 end,function()s.pusher=-1 end,
    function()s.door=1 end,function()s.door=-1 end,
    function()s.err=0/0 end}) do
    reset()
    for i=1,hz do tick(dt) end
    assert(ask<0)
    release()
    assert(tick(dt)==nil and not s.held)
    s.held,s.lift,s.err,s.door,s.pusher=true,0,0,0,0
    assert(tick(dt)==0,'stale offset on re-engagement')
    for i=1,hz do tick(dt) end
    assert(ask<0,'new pass should arm')
  end
end
out('PS14 loading thresholds, stops, fallback, manual takeover and re-engagement passed')
