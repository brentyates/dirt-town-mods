-- Run the packaged controller against a moving bowl with rate-limited hydraulics.
-- Supply the native Mac body frame, including the offset between origin and knife.
local write=print
local s,dt,asks,events
math.clamp=function(v,a,b)return math.max(a,math.min(b,v))end
print=function(msg) events[#events+1]=msg end
local body={
  position=function()return {y=s.y-.48*s.up}end,
  up=function()return {y=s.up}end,
  height=function()
    if s.fault=='missing' then error('missing terrain') end
    if s.fault=='nil' then return nil end
    if s.fault=='nan' then return 0/0 end
    if s.fault=='fallback' then return (s.y-.48*s.up) end
    return (s.y-.48*s.up)-s.ground
  end,
  velocity=function()return {x=0,z=s.speed}end,
  forward=function()return {x=0,z=1}end
}
local grade={
  locked=function()return false end,
  engaged=function()return s.on end,
  let_go=function()s.on=false end,
  error=function()return s.target-s.y end
}
machine={
  toast=function(msg)events[#events+1]=msg end,
  body=function(n)assert(n=='bowl' or n=='tractor')return body end,
  occupied=function()return s.seat end,running=function()return s.running end,
  forward_speed=function()return s.speed end,
  pump_load=function()return s.pump end,
  braking=function()return s.brake end,
  lever=function(n)return s[n] or 0 end,
  joint=function(n)
    if n=='trunnion' then
      if s.noAngle then error('missing joint') end
      return s.angle
    end
    assert(n=='gate' or n=='push' or n=='haul' or n=='drop')return s[n]
  end,
  cut_force=function()return s.cut end,
  grade=function(n)assert(n=='road')return grade end,
  ram=function(n)
    assert(n=='height' or n=='open' or n=='unload' or n=='plunge' or n=='convey')
    return {ask=function(_,v,r)
      assert(asks[n]==nil and math.abs(v)<=1 and r==1)
      asks[n]=v
    end}
  end
}

local function start(hz)
  s={y=7,target=7,ground=7,up=.96,seat=true,running=true,on=true,brake=false,
     gate=0,push=0,haul=0,drop=0,cut=0,speed=0,travel=0,angle=6.5}
  dt,events=1/hz,{}
  dofile(arg[1])
end

local function tick(queue,delay)
  asks={}
  step(dt)
  if s.on then assert(asks.height,'lost grade hold') end
  if s.on and asks.unload and asks.unload>0 then
    assert(s.gate>=30 and s.push<2.46 and s.speed>0 and not s.brake)
    assert(s.y-s.ground>=-.08 and math.abs(s.cut)<143500)
  end
  if queue then
    queue[#queue+1]=asks.height
    asks.height=#queue>delay and table.remove(queue,1) or 0
  end
  s.y=s.y-(asks.height or 0)*.32*dt
  s.angle=s.angle+(asks.height or 0)*6*dt
  assert(not (asks.plunge and asks.convey))
  s.haul=math.clamp(s.haul+(asks.convey or 0)*1.65*dt,0,1.15)
  s.drop=math.clamp(s.drop+(asks.plunge or 0)*1.25*dt,0,.65)
  if asks.open and not s.jammed then s.gate=math.clamp(s.gate+asks.open*18*dt,0,37) end
  if asks.unload and not s.stuckRam then s.push=math.clamp(s.push+asks.unload*.39*dt,0,2.5) end
end

local function run(seconds,quiet)
  for i=1,math.ceil(seconds/dt)do
    tick()
    if quiet then assert(not asks.open and not asks.unload,'unexpected material motion')end
  end
end
local function moving()
  s.travel,s.speed=1,.9
end
-- Build a load through actual cutting before testing spread behaviour.
local function loaded(hz)
  start(hz);moving();s.gate=37;s.speed=4;s.ground=7.10;s.cut=37000
  run(6);assert(s.push==0)
  moving();s.cut=0;s.ground=7;run(.25)
end
local function hollow(hz)
  loaded(hz);s.ground=s.target-.10
  run(.45);assert(asks.unload and asks.unload>0)
end

-- Flower Hill. Protect short interruptions but recover a loaded plate
-- that was stranded at 2.066 m for the entire out-of-range stretch.
for _,hz in ipairs({30,60,120}) do
  hollow(hz);s.push=2.066;s.speed=8.38;s.ground=s.target-3.019
  run(.5,true);assert(s.push==2.066)
  run(.4);assert(asks.unload==-1 and s.push<2.066)
  s.ground=s.target-7.384;run(6);assert(s.push<=.015 and s.on)
  s.ground=s.target-.20;run(.35);assert(asks.unload>0,'partial load forgotten')
  hollow(hz);s.push=1;s.fault='missing';run(1);assert(asks.unload==-1)
  for _,pause in ipairs({'brake','travel','speed','seat','running'}) do
    hollow(hz);s.push=1;s.ground=3
    if pause=='brake' then s.brake=true
    elseif pause=='speed' or pause=='travel' then s[pause]=-1
    else s[pause]=false end
    run(2,true)
  end

  start(hz);moving();s.target=12.514;run(3)
  assert(math.abs(s.angle+1.86)<.001 and math.abs(asks.height)<.001 and s.on)
  local warnings=0
  for _,msg in ipairs(events) do if msg:find('out of reach') then warnings=warnings+1 end end
  assert(warnings==1 and s.push==0)
  s.target=7;run(4);assert(math.abs(s.y-7)<.004)
  start(hz);moving();s.target=4;run(3)
  assert(math.abs(s.y-6.92)<.001,'dug into a buried target')
  s.speed=0;s.cut=55000;run(1.2);assert(s.y>7,'failed to rescue a buried knife')
  start(hz);moving();s.angle=13.04;s.target=6.8;tick();assert(asks.height==0)

  -- Modest resistance alone must not trigger early relief.
  for _,initial in ipairs({.65,2.56}) do
    start(hz);moving();s.speed=initial;s.cut=27000;run(.25)
    s.speed=.65;s.cut=70000;run(.12)
    assert((asks.height<0)==(initial>1),'missed or spurious momentum relief')
  end
  loaded(hz);s.speed=8;run(3);assert(s.gate>=30 and s.push==0)
  s.ground=6.90;run(.5);assert(s.push>.12)
  run(1.5);assert(s.push>.70 and s.push<=.78)
  write('PS14 long pause, reach, early relief and fast hollow',hz,'Hz, stroke (m)',s.push)
end

-- A high ridge is deeper than one loaded pass can take. Same simplified
-- dry mass, pull and force per cut depth as cut_load.lua, with a measured
-- ground surface and an initial edge 30 cm above the selected grade.
for _,hz in ipairs({30,60,120}) do
  for _,delay in ipairs({0,hz/10}) do
    local queue={}
    start(hz);moving();s.speed=1.6;s.y=7.30;s.ground=7.30;s.gate=37
    local travel,stopped,swept,deepest=0,0,0,0
    for i=1,8*hz do
      local depth=math.max(0,s.ground-s.y)
      s.cut=1.2*205000*depth/.10
      local available=math.min(205000,284000/math.max(.01,s.speed))
      s.speed=math.clamp(s.speed+dt*(available-s.cut-.08*205000)/30800,0,1.6)
      travel=travel+dt*s.speed
      swept=swept+dt*s.speed*depth*3
      if s.speed<.05 then stopped=stopped+dt end
      deepest=math.max(deepest,depth)
      tick(queue,delay)
      assert(s.on and s.push==0)
    end
    write('PS14 deep ridge Hz, delay, travel, stalled, swept, depth',hz,delay/hz,travel,stopped,swept,deepest)
    assert(travel>9 and stopped<.1 and swept>2 and deepest<.12)
    -- On leaving the ridge the temporary cut limit must disappear.
    s.ground=7;s.speed=1.2;s.cut=0;run(4)
    assert(math.abs(s.y-7)<.004 and s.on)
  end
end

-- At 3 m/s the plate cannot reach a partial load in a single 5.4 m
-- hollow. Each intervening ridge must reverse the plate to make room,
-- then the next hollow should resume the push without waiting for home.
for _,hz in ipairs({30,60,120}) do
  loaded(hz);s.speed=3
  local peak=0
  for i=1,4 do
    s.ground=6.86;s.cut=0;run(1.8)
    peak=math.max(peak,s.push)
    s.ground=7.08;s.cut=48000;run(.6)
    assert(asks.unload==-1 and s.push<peak)
  end
  write('PS14 four short hollows Hz, peak stroke (m)',hz,peak)
  assert(peak>1.65 and peak<2.46)
  run(7);assert(s.push<=.015)
end

-- The chassis stays on the approach for the first two seconds of a climb.
-- Compare the same grade controller with and without trunnion feedback.
local function climb(hz,noAngle)
  start(hz);moving();s.speed=2.5;s.noAngle=noAngle
  local worst=0
  for i=1,2*hz do
    s.target=7+.0805*s.speed*i*dt
    s.ground=s.target
    worst=math.max(worst,s.target-s.y)
    tick()
  end
  run(2)
  assert(math.abs(s.y-s.target)<=.0031 and s.on and s.push==0)
  return worst
end

for _,hz in ipairs({30,60,120}) do
  local normal,assisted=climb(hz,true),climb(hz,false)
  assert(assisted<.020 and assisted<normal*.4)
  write('PS14 8.05% ramp',hz,'Hz, peak lag (m) without / with lead',normal,assisted)
  -- No extra lift if the chassis already follows the target.
  start(hz);moving()
  for i=1,hz do
    s.y=7+.08*i*dt;s.target=s.y;s.ground=s.y
    tick();assert(asks.height==0)
  end

  loaded(hz)
  s.pump,s.speed,s.cut,s.ground,s.gate=1,.02,210000,7.1,12
  run(.55)
  assert(asks.height<0 and not asks.open and not asks.unload)
  s.pump,s.speed,s.cut=.4,1,0
  run(.2)
  assert(asks.open==1)
  -- Keep AUTO on for three stalls and recoveries, including pinned starts.
  loaded(hz);s.ground=6.88
  for _,v in ipairs({0,.08,.42}) do
    s.speed=v;s.cut=210000
    run(.8);assert(s.push<=.015 or asks.unload==-1)
    assert(s.y>7.035 and s.on,'stuck knife failed to lift')
    s.speed=1.2;s.cut=0
    for i=1,.6*hz do tick();assert((asks.unload or 0)<=0) end
    assert(s.y>7.03,'dropped back into the cut too soon')
    run(2);assert(asks.unload>0 and math.abs(s.y-7)<.004 and s.on)
  end

  -- Contact and grade lag can coexist with a low reading. Cover deep
  -- hollows, both signs of error and speeds either side of the old limits.
  for _,case in ipairs({
    {.257,.237,1.17,12609},{.239,.249,2.31,1437},{.804,.778,1.18,19095},
    {.75,.75,.05,32302},{.195,-.17,3.73,0},{.919,.868,2.86,13802},
    {.092,.09,1.6,7545},{.1,0,.01,0},{.1,0,5.6,0},{.1,0,8,0},{.1,0,11.1,0}
  }) do
    local gap,err,v,cut=table.unpack(case)
    loaded(hz)
    s.ground=s.target-gap;s.y=s.target-err;s.speed=v;s.cut=cut
    run(.6)
    assert(s.push>0 and asks.unload==1,'take up space behind load')
    s.push=1.55
    tick()
    assert(asks.unload>0 and math.abs(asks.unload-math.min(1,gap*v/(1.25*.39)))<1e-6)
  end
  hollow(hz);run(.8);s.cut=180000;run(.19,true)
  run(.12);assert(asks.unload<0,'sustained resistance should make room for a cut')
  hollow(hz);run(.8)
  s.cut=0;s.ground=7.05;run(.19,true)
  run(.12);assert(asks.unload<0,'confirmed high ground should retract')
  hollow(hz);s.y=s.ground-.20;run(.20,true)
  run(.4);assert(asks.unload>0,'resume when the edge clears the dirt')

  -- Valley downhill start. Fully forward, then short cuts between dips.
  -- Neither a hollow nor a brief contact should send an empty plate out.
  start(hz);moving();s.speed=5;s.gate=37;s.push=2.5
  for i=1,8*hz do
    local x=i*dt
    s.ground=7-.3*math.cos(x*4)
    s.cut=x<6 and 4500 or 0
    tick()
    assert(i>6.3*hz or asks.unload==-1)
    assert((asks.unload or 0)<=0)
  end
  assert(s.push<=.015)
  s.ground=6.75;run(10,true)
  -- No load from an isolated scrape, an obstruction without travel,
  -- a shut apron, or simply driving over an uncut ridge.
  s.ground=7.03;s.cut=20000;run(.4)
  s.speed=0;run(3)
  s.speed=4;s.gate=0;s.jammed=true;run(5)
  s.gate=37;s.jammed=false;s.cut=0;run(6)
  s.ground=6.8;run(4,true)
  -- A modest cut still needs to reach the mouth. Hold the ram jammed first
  -- to distinguish measured stroke from a timer or commanded travel.
  start(hz);moving();s.gate=37
  -- The Valley dip had only 0.19 m3 on the old counter. A 3 cm cut
  -- across 2.1 m sweeps 0.189 m3 at full width.
  s.ground=7.03;s.speed=2;s.cut=20000;run(1.05)
  -- Stroke noise during a stop must not subtract any material.
  s.speed=0;s.cut=0
  for i=1,10*hz do s.push=i%2==0 and .007 or .014;tick() end
  s.speed=2;s.ground=6.8;s.stuckRam=true;run(4)
  assert(asks.unload>0)
  s.stuckRam=false
  local peakStroke=0
  for i=1,15*hz do tick();peakStroke=math.max(peakStroke,s.push) end
  assert(peakStroke>=2.46 and peakStroke<2.48 and s.push<=.015 and s.on)
  run(3,true)
  write('PS14 downhill return, empty pass and full stroke',hz,'Hz, peak stroke (m)',peakStroke)

  -- Start at rest, respect the brake, then keep retracting across a
  -- moving start. Complete another cut/fill cycle without resetting AUTO.
  start(hz)
  s.push=2.5;s.ground=7.1;s.brake=true
  run(.4,true);s.brake=false;run(.8)
  assert(s.push<2.21 and asks.unload==-1 and s.gate==0)
  moving();s.cut=37000
  run(13)
  assert(s.gate>=36 and s.push<=.015)
  local back=s.push
  s.ground=7;s.cut=0
  run(.5,true)
  s.ground=6.9;s.up=.99
  run(2)
  local spread=s.push-back
  assert(spread>.60 and spread<.72)
  s.ground=6.95;run(.2)
  assert(asks.unload>0,'feed should continue through a shallow tail')
  s.ground=6.98;run(.2,true)
  s.ground=6.95;run(.2,true);assert(s.push>=spread)
  s.ground=7.07;run(2.5)
  assert(s.push<=.015 and s.on)
  s.ground=7;run(3.6)
  assert(s.gate<=1,'close on a long finished patch')
  s.ground=6.90;run(1)
  assert(s.gate>0 and s.gate<30 and not asks.unload)
  run(2)
  assert(asks.unload>0 and s.on)
  write('PS14 cut / fill / cut / haul / fill',hz,'Hz, first fill stroke (m)',spread)

  -- Starting empty in a hollow must never trigger a dump.
  start(hz);moving();s.speed=4.5;s.ground=6.88
  run(22);assert(s.push==0 and s.gate>=36)
  -- A full load must run out and return home even on a long low patch.
  s.ground=7.1;s.cut=50000;run(10)
  s.cut=0;s.ground=6.88;run(6.5)
  assert(s.push>2.3)
  run(8);assert(s.push<=.015 and not asks.unload)
  for i=1,30 do
    s.ground=i%2==0 and 7.04 or 6.92
    run(.07,true)
  end
  -- A jump must immediately stop feed, then require fresh stable readings.
  hollow(hz);s.ground=6.68;run(.1,true);run(.3);assert(asks.unload>0)
  -- Relief stays available after filling and inhibits feed until it decays.
  s.ground=7.15;s.cut=210000;s.speed=.08;run(.95)
  assert(s.y>7.045)
  s.speed=.8;s.cut=0;s.ground=6.89;run(.6,true)
  run(4);assert(asks.unload>0 and math.abs(s.y-7)<.004)

  -- A continuous 120 m profile at working speed. The first ridge starts
  -- with the apron closed. The second must recover the whole feed stroke.
  start(hz);moving();s.speed=4
  local peak,changes,last=0,0,0
  for i=1,30*hz do
    local x=i*dt*s.speed
    s.ground=7+.12*math.sin(math.pi*x/40)
    s.cut=s.ground>7.01 and 80000 or 0
    tick()
    if asks.unload then
      local sign=asks.unload>0 and 1 or -1
      if sign~=last then changes=changes+1;last=sign end
      assert(sign==1 and x>40 and x<80 or sign==-1 and x>72)
    end
    peak=math.max(peak,s.push)
    assert(s.on)
  end
  assert(changes==2 and peak>.5 and s.push<=.015)
  write('PS14 simulated 120 m, 4 m/s',hz,'Hz, peak stroke (m)',peak)
end

-- A delayed or stalled apron must physically open before feeding.
loaded(60);s.gate=0;s.jammed=true;s.ground=6.85
run(5);assert(s.push==0 and asks.open==1)
s.jammed=false;run(2);assert(s.push>0)
-- Neutral immediately stops feed, even if the ejector has more stroke.
s.ground=7;run(.2,true)
local pauses={
  brake=function()s.stop=1 end, brakeFlag=function()s.brake=true end,
  halted=function()s.speed=0 end,
  reverse=function()s.speed=-.5 end,reverseInput=function()s.travel=-.9 end,
  emptySeat=function()s.seat=false end,engine=function()s.running=false end,
  force=function()s.cut=nil end, speed=function()s.speed=0/0 end,
  gate=function()s.gate=-4 end, stroke=function()s.push=2.8 end,
  attitude=function()s.up=.6 end, drop=function()s.ground=4.3 end,
  sensor=function()s.fault='missing' end, invalid=function()s.fault='nan' end,
  absent=function()s.fault='nil' end,zeroTerrain=function()s.fault='fallback' end
}
for name,f in pairs(pauses)do
  hollow(60)
  local before=s
  s={};for k,v in pairs(before)do s[k]=v end
  f();run(.4,true)
  assert(s.on,name)
  s=before;run(.1,true);run(.3);assert(asks.unload>0,name)
end
for _,key in ipairs({'lift','pusher','door'}) do
  for _,sign in ipairs({-1,1})do
    hollow(60);s[key]=sign;tick()
    if key=='pusher' then assert(asks.unload==sign);asks.unload=nil end
    assert(not s.on and not next(asks),'yield manual '..key)
    s[key]=0;run(.5,true)
    s.on=true;run(1);assert(s.push<=.015 and not asks.unload)
  end
end
hollow(60);s.on=false;run(.5,true);assert(not next(asks))
machine.forward_speed=nil
hollow(60);s.cut=10;run(.4);assert(asks.unload>0)
s.speed=-1;run(.4,true);s.speed=7;run(.8);assert(asks.unload>0)

-- Quantify the known effect of longitudinal sample displacement on slopes.
local worst=0
for _,hz in ipairs({30,60,120})do
  for _,slope in ipairs({-.08,.08})do
    for _,behind in ipairs({0,.5,1})do
      loaded(hz);s.speed=.8;s.gate=36
      for i=1,hz*5 do
        local x=i*dt*s.speed
        s.target=7+slope*x
        s.ground=7+slope*math.max(0,x-behind)
        tick()
      end
      if behind<=.5 or slope<0 then assert(s.push==0,'unexpected feed on finished grade')end
      worst=math.max(worst,s.push)
    end
  end
end
write('PS14 finished +/-8% grades, worst stroke with up to 1 m simulated offset (m)',worst)
write('PS14 interruptions, hydraulic delays, speed, manual takeover and automatic resume passed')

-- Follow a loose circular clod in a vertical slice of the bowl. Resolve
-- overlap along the normal of the raked plate, with gravity and a floor.
-- A displacement check only. No soil cohesion or hydraulic back-pressure.
local function transport(hz,enabled)
  start(hz);moving();s.gate=37;s.cut=37000;s.ground=7.10
  s.on=enabled
  local c,t=math.cos(math.rad(9)),math.sin(math.rad(9))
  local radius=.10
  local y,z,vy=.65+radius,-.37,0
  local reach,peak,carrying,homed=0,y,false,false
  for i=1,3*hz do
    local h,d=s.haul,s.drop
    tick()
    if asks.convey then
      if asks.convey>0 then
        assert(s.drop>=.638)
        carrying=true
      else
        assert(s.drop<=.012)
        if s.haul<=.012 then homed=true end
      end
    end
    if homed then break end
    reach=math.max(reach,s.haul)
    for j=1,8 do
      local u=h+(s.haul-h)*j/8
      local v=d+(s.drop-d)*j/8
      vy=vy-9.81*dt/8
      y=y+vy*dt/8
      local dy,dz=y-(1.49+.10*u-v),z-(-.156-.994987437*u)
      local a,b=c*dy+t*dz,c*dz-t*dy
      local ny,nz=a-math.clamp(a,-.155,.155),b-math.clamp(b,-.032,.032)
      local length=math.sqrt(ny*ny+nz*nz)
      if length<radius then
        assert(length>0)
        local scale=radius/length-1
        y,z=y+(c*ny-t*nz)*scale,z+(t*ny+c*nz)*scale
      end
      if y<=.65+radius then y,vy=.65+radius,0 end
      peak=math.max(peak,y)
    end
  end
  if enabled then assert(carrying and reach>=1.138 and homed) end
  return -.37-z,peak-.65-radius
end
for _,hz in ipairs({30,60,120}) do
  local idle=transport(hz,false)
  local distance,rise=transport(hz,true)
  write('PS14 elevator proxy',hz,'Hz, net aft travel (m)',distance,'rise (m)',rise)
  assert(idle==0 and distance>1.00)
end

for _,hz in ipairs({30,60,120}) do
  local function midStroke()
    start(hz);moving();s.cut=37000;s.ground=7.10;s.gate=37
    run(1.10)
    assert(s.haul>.50 and s.drop>=.638)
  end
  for _,stop in ipairs({'brake','reverse','hollow','manual','sensor'}) do
    midStroke()
    if stop=='brake' then s.brake=true
    elseif stop=='reverse' then s.travel=-1
    elseif stop=='hollow' then s.ground=6.8;s.cut=0
    elseif stop=='manual' then s.pusher=1
    else s.fault='missing' end
    tick()
    assert(asks.plunge<0 and not asks.convey)
    run(2)
    assert(s.drop<=.012 and s.haul<=.012)
    if stop=='manual' then assert(not s.on and s.push>.7) end
    if stop=='hollow' then assert(s.on and s.push>.5) end
  end
  -- A long cut against an immovable flight must not authorize dumping.
  start(hz);moving();s.gate=37;s.ground=7.1;s.cut=37000
  for i=1,6*hz do tick();s.haul=0 end
  s.ground,s.cut=6.8,0
  for i=1,4*hz do tick();assert((asks.unload or 0)<=0) end
  -- Hold the carriage against a hard obstruction. Neither automatic nor
  -- manual dumping may reach the flight. After two attempts stop driving
  -- into the obstruction until the operator toggles hold.
  for _,manual in ipairs({true,false}) do
    midStroke()
    s.ground=6.8;s.cut=0
    if manual then s.pusher=1 end
    local tries,driving=0,false
    for i=1,hz*6 do
      local before=s.haul
      tick()
      s.haul=before
      if asks.convey and not driving then tries=tries+1 end
      driving=asks.convey~=nil
    end
    assert(tries==2 and not driving and s.push>=1.25 and s.push<1.27)
    assert(not asks.unload and s.on~=manual)
    s.pusher=0;s.on=manual
    run(1.5)
    assert(s.haul<=.012 and s.drop<=.012)
  end
  start(hz);s.on=false;s.push=1.6;s.haul=0/0;s.pusher=1
  tick();assert(not asks.unload)
  s.pusher=-1;tick();assert(asks.unload==-1)
  write('PS14 elevator interruption, jam cutoff and ejector interlock passed',hz,'Hz')
end
