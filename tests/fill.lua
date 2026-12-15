-- Stand-in APIs only. Drive the actual released step, never rewrite the controller in the tests.
local s, log, dt, feed, lift, on, motion
local write=print
print=function(msg)log[#log+1]=msg end
math.clamp=function(n,l,h)return math.min(h,math.max(l,n))end
local body={
  position=function()return {y=s.y}end,
  height=function()
    if s.mode=='elevation' then return s.ground
    elseif s.mode=='clearance' then return s.y-s.ground
    elseif s.mode=='missing' then error('no height')
    elseif s.mode=='bad' then return 0/0
    elseif s.mode=='nil' then return nil
    elseif s.mode=='zero' then return 0
    else return .5*(s.y-s.ground)end
  end,
  velocity=function()return {x=0,z=s.speed}end,
  forward=function()return {x=0,z=1}end
}
machine={
  body=function(n)assert(n=='bowl' or n=='tractor')return body end,
  occupied=function()return s.seat end,running=function()return s.running end,
  forward_speed=function()return s.speed end,
  lever=function(n)return s[n] or 0 end,
  joint=function(n)assert(n=='gate' or n=='push')return s[n]end,
  cut_force=function()return s.cut end,
  grade=function(n)assert(n=='road')return {
    engaged=function()return on end,
    let_go=function()on=false end,
    error=function()return s.target-s.y end}end,
  ram=function(n)assert(n=='height' or n=='unload')return {ask=function(_,v,r)
    assert(r==1)
    if n=='height' then lift=v else feed=v end
  end}end
}
local function tick()
    feed,lift=nil,nil
    step(dt)
    if feed then
      assert(feed>0 and feed<=.35)
      motion=motion+feed*.39*dt
      s.push=s.push+feed*.39*dt
    end
    if lift then s.y=s.y-lift*.32*dt end
    return feed
end
local function ticks(n,off)
    for i=1,math.ceil(n/dt) do tick()if off then assert(not feed,'unexpected feed')end end
end
local function start(mode,hz,alt)
    dt=1/hz
    local y=alt or 23
    s={y=y+.25,mode=mode,target=y,ground=y,speed=0,push=0,gate=36,cut=0,seat=true,running=true}
    log,motion,on={},0,true
    dofile(arg[1])
end
local function calibrate(mode,hz,alt)
    start(mode,hz,alt)
    ticks(3,true)
    assert(log[#log]=='PS14-fill ready '..mode,table.concat(log,'; '))
    assert(math.abs(s.target-s.y)<.0031)
end
local function beginFeed(mode,hz)
    calibrate(mode,hz)
    s.speed=.9
    s.ground=s.target-.1
    ticks(.45)
    assert(feed and motion>0)
end
for _,hz in ipairs({30,60,120})do
 for _,mode in ipairs({'elevation','clearance'})do
    calibrate(mode,hz,-4)
    s.speed=.8
    ticks(1,true)
    -- Rising design line on an already finished slope.
    for i=1,hz*3 do
      s.target=s.target+.045*dt;s.ground=s.target
      assert(tick()==nil)
    end
    s.ground=s.target-.10;ticks(.075,true)
    s.ground=s.target;ticks(.5,true)
    s.ground=s.target-.10;ticks(2)
    assert(motion>.06 and motion<.11)
    s.ground=s.target;ticks(.5,true)
    s.ground=s.target+.09;ticks(.5,true)
    write(mode,hz,'stroke m after 2 s hollow',motion)
 end
end
-- Native Mac height is clearance at the body position. Compare a co-located
-- sample with one deliberately placed farther back on the design surface.
local worstOffset=0
for _,hz in ipairs({30,60,120}) do
  for _,slope in ipairs({-.08,.08}) do
    for _,behind in ipairs({0,.5,1}) do
      calibrate('clearance',hz)
      s.speed=.8
      for i=1,hz*5 do
        local x=i*dt*s.speed
        s.target=23+slope*x
        s.ground=23+slope*math.max(0,x-behind)
        tick()
      end
      if behind<=.5 or slope<0 then assert(motion==0,'unexpected feed on finished grade') end
      -- Characterize a known sensitivity without requiring future false feeds.
      worstOffset=math.max(worstOffset,motion)
    end
  end
end
write('PS14 finished +/-8% grades, worst stroke with up to 1 m simulated offset (m)',worstOffset)

local oldPosition,oldHeight=body.position,body.height
-- Native Mac reports the rotated model frame, below the cutting edge.
-- Exercise both tilt compensation and a depression present at engagement.
for _,hz in ipairs({30,60,120}) do
    body.up=function() return {y=s.up} end
    body.position=function() return {y=s.y-.48*s.up} end
    body.height=function() return body.position().y-s.ground end
    start('clearance',hz)
    s.up=.96
    ticks(3,true)
    assert(log[#log]=='PS14-fill ready clearance',table.concat(log,'; '))
    s.speed=.8
    ticks(.5,true)
    s.up=.99;s.ground=s.target-.1
    ticks(.4)
    assert(feed and motion>0,'native hollow should feed')
    s.ground=s.target;ticks(.3,true)
    s.pusher=1;tick();s.pusher=0;s.ground=s.target-.1
    ticks(.5,true)
    start('clearance',hz)
    s.up=.99;s.ground=s.target-.12
    ticks(3,true)
    s.speed=.6;ticks(.6)
    assert(feed and motion>0,'do not zero away the initial hollow')
    s.ground=0;ticks(.5,true)
    s.ground=s.target-.12;ticks(.5,true)
end
body.up=nil
body.position,body.height=oldPosition,oldHeight
local stops={
    brake=function()s.stop=1 end, halted=function()s.speed=0 end,fast=function()s.speed=2 end,
    reverse=function()s.speed=-.5 end,reverseInput=function()s.travel=-.9 end,gate=function()s.gate=14 end,
    cut=function()s.cut=1000 end,travelLimit=function()s.push=2.48 end,
    close=function()s.door=-1 end,retract=function()s.pusher=-1 end,extend=function()s.pusher=1 end,
    lift=function()s.lift=.9 end,emptySeat=function()s.seat=false end,off=function()on=false end,
    sensor=function()s.mode='missing'end,invalid=function()s.mode='bad'end,engine=function()s.running=false end,
    lostGrade=function()s.target=s.target+.20 end,jump=function()s.ground=s.ground-.25 end,
    noForce=function()s.cut=nil end,noSpeed=function()s.speed=0/0 end,
}
local cases=0
for k,f in pairs(stops)do
  beginFeed('elevation',60)
  f()
  ticks(.3,true)
  cases=cases+1
end
for _,mode in ipairs({'missing','bad','nil','ambiguous','zero'})do
   start(mode,60)
   ticks(3,true)
   assert(math.abs(s.target-s.y)<.0031)
   s.speed=.8;s.ground=s.target-.1;ticks(.8,true)
end
start('elevation',60,0)
s.mode='zero';ticks(3,true);s.speed=.8
for i=1,240 do s.target=s.target+.0006;assert(tick()==nil) end
for _,field in ipairs({'gate','speed','push','y','ground'})do
   start('elevation',60)
   s[field]=({gate=0,speed=.4,push=.8,y=23.01,ground=22.9})[field]
   ticks(3,true)
   s.gate=36;s.speed=.8;s.push=0;s.ground=22.9;ticks(.7,true)
end
-- Exercise the same loaded script across fresh AUTO engagements. A fill
-- pass cannot start lifting to relieve a cut, even after filling is cancelled.
machine.drive_load=function()return 1 end
machine.braking=function()return false end
machine.pump_load=function()return .5 end
machine.rpm=function()return 1800 end
calibrate('clearance',60)
s.travel,s.speed,s.cut=1,.4,205000
ticks(1,true)
assert(lift==0 and on)
s.pusher=1;tick();s.pusher=0
ticks(1,true)
assert(lift==0 and on)
on=false;tick();on=true
ticks(1,true)
assert(s.y>s.target+.02 and on,'rolling re-engagement must ease the cut')
assert(table.concat(log,' '):find('pump=0.500 rpm=1800',1,true))
-- Manual eject cancels loading. Returning to AUTO from a stop can spread again.
s.pusher=1;tick();s.pusher=0
ticks(2,true)
assert(math.abs(s.y-s.target)<.0031)
on=false;tick();on=true
s.travel,s.speed,s.cut,s.y=0,0,0,s.target+.25
ticks(3,true)
assert(log[#log]=='PS14-fill ready clearance')
s.speed=.8;s.ground=s.target-.1;ticks(.45)
assert(feed and motion>0)
write('PS14 fill, manual ejection, loading and fill again passed in one session')

machine.forward_speed=nil
beginFeed('clearance',60)
s.pusher=-1;ticks(.3,true);s.pusher=0;ticks(.5,true)
write('Passed',cases,'in-pass stops, unavailable or invalid readings, moving or unsuitable starts, manual takeover and velocity fallback')
