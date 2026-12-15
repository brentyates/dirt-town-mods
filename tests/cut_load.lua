-- Run the shipped PS14 step with simulated readings. The game error always
-- points at the original grade. Only the controller can ease the cut.
local file,mass,power,pull=arg[1],tonumber(arg[2]),tonumber(arg[3]),tonumber(arg[4])
local function clamp(x,a,b) return math.max(a,math.min(b,x)) end
math.clamp=clamp
local out=print
local s,ask,unexpected,log,notices
local grade={engaged=function()return s.held end, error=function()return s.err end,
             let_go=function()s.held=false end}
machine={
  grade=function(n)assert(n=='road')return grade end,
  lever=function(n)return s[n] end,
  ram=function(n)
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
  drive_load=function()if s.failed then error('missing load')end return s.drive end,
  cut_force=function()return s.force end,
  toast=function(msg)notices[#notices+1]=msg end
}
print=function(msg)log[#log+1]=msg end
local function reset()
  s={held=true,seat=true,running=true,err=0,travel=1,lift=0,door=0,pusher=0,stop=0,
     gate=36,push=0,braking=false,v=.4,drive=1,force=pull}
  log,notices,unexpected={},{},nil
  dofile(file)
end
local function tick(dt)
  ask=nil
  step(dt)
  assert(not unexpected,'requested another ram during loading')
  return ask
end
local function run(hz,assist)
  local dt=1/hz
  reset()
  s.v=1
  -- Start ordinary AUTO with the apron closed, then use the same gate and
  -- simulated material as the assisted pass for the entire hard section.
  if not assist then s.gate=0 end
  local y,distance,stall,peak,removed=0,0,0,0,0
  for i=1,10*hz do
    local t=i*dt
    local depth=math.max(0,.10-y)
    local hard=t>1 and t<=5
    local resistance=pull*(hard and 1.2 or .45)*depth/.10
    local drag=.08*pull
    local available=math.min(pull,power/math.max(s.v,.01))
    s.drive=math.min(1,(resistance+drag)/available)
    s.force=resistance
    s.err=-y
    tick(dt)
    s.gate=36
    assert(s.held and ask)
    s.v=clamp(s.v+dt*(available-resistance-drag)/mass,0,1)
    distance=distance+s.v*dt
    removed=removed+s.v*dt*depth*3
    if s.v<.05 then stall=stall+dt end
    y=y-ask*.32*dt
    peak=math.max(peak,y)
    assert(y>=-1e-8 and y<=.06001)
  end
  assert(math.abs(y)<=.0031,'failed to return to grade')
  assert(#notices==(assist and 2 or 0) and #log<=13)
  return {stall=stall,distance=distance,peak=peak,volume=removed}
end

for _,hz in ipairs({30,60,120})do
  local dt=1/hz
  local a,b=run(hz,false),run(hz,true)
  assert(a.peak==0 and a.stall>b.stall and b.distance>a.distance and b.peak>0)
  out(string.format('PS14 synthetic cut %d Hz: stopped %.2f -> %.2f s, travel %.2f -> %.2f m, peak relief %.1f mm, swept %.2f -> %.2f m3',
      hz,a.stall,b.stall,a.distance,b.distance,1000*b.peak,a.volume,b.volume))

  for k,v in pairs({drive=.9,force=0,travel=.69,v=.7,gate=20,push=.25}) do
    reset();s[k]=v
    for i=1,hz do assert(tick(dt)==0,k) end
  end
  reset()
  for i=1,math.floor(hz*.15) do assert(tick(dt)==0) end
  s.force=0;assert(tick(dt)==0);s.force=pull
  for i=1,math.floor(hz*.15) do assert(tick(dt)==0) end
  -- A stopped machine cannot arm loading, but can recover after slowing to a stop.
  reset();s.v=0
  for i=1,hz do assert(tick(dt)==0) end
  s.v=.4
  for i=1,hz do assert(tick(dt)==0) end
  reset();tick(dt);s.v=0
  for i=1,2*hz do tick(dt) end
  assert(ask<0)
  s.err=-.060;assert(tick(dt)==0,'offset must saturate at 60 mm')
  s.err=-.070;assert(tick(dt)>0,'must lower when above eased grade')
  s.err=0;s.travel=0
  for i=1,3*hz do tick(dt) end
  assert(ask==0)

  for _,cancel in ipairs({
    function()s.drive=nil end,function()s.force=0/0 end,function()s.v=nil end,
    function()s.drive=1.1 end,function()s.failed=true end,function()s.running=false end,
    function()s.braking=true end,function()s.stop=1 end,function()s.v=-.2 end,
    function()s.travel=-1 end,function()s.seat=false end,function()s.gate=20 end,
    function()s.door=-1 end,function()s.push=.15 end,function()s.pusher=1 end,
    function()s.pusher=-1 end,function()return .2 end
  }) do
    reset()
    for i=1,hz do tick(dt) end
    assert(ask<0)
    local before=s
    s={};for k,v in pairs(before)do s[k]=v end
    assert(tick(cancel() or dt)==0 and s.held,'grade must survive loss of assist')
    s=before;s.err=.03
    assert(tick(dt)<0,'ordinary grade lift still available')
    s.err=0
    for i=1,hz do assert(tick(dt)==0,'assist rearmed without fresh AUTO') end
  end

  for _,release in ipairs({function()s.lift=1 end,function()s.held=false end,
                           function()s.err=0/0 end}) do
    reset()
    for i=1,hz do tick(dt) end
    assert(ask<0)
    release()
    assert(tick(dt)==nil and not s.held)
    s.held,s.lift,s.err=true,0,0
    assert(tick(dt)==0,'stale offset on re-engagement')
    for i=1,hz do tick(dt) end
    assert(ask<0,'new pass should arm')
  end
end
out('PS14 loading thresholds, stops, fallback, manual takeover and re-engagement passed')
