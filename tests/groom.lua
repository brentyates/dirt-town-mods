-- Packaged PB600, one sensor tick per integration step. Rigid track bed.
math.clamp=function(v,a,b) return math.max(a,math.min(v,b)) end
local s,asks
local function lever(k) return s[k] or 0 end
local function ask(n,v)
  assert(asks[n]==nil and (v=='float' or math.abs(v)<=1),n)
  asks[n]=v
end
local function edge()
  return .314+(3.3163-1.9373)*math.sin(math.rad(s.pin))
end
local grade={
  engaged=function()return s.auto end,locked=function()return s.locked end,
  let_go=function()s.auto=false end,
  error=function()return s.target-edge()end,
  cross_error=function()if not s.fault then return 3.192*math.sin(math.rad(s.roll))-s.cross end end
}
machine={
  axis=function(n)
    assert(n=='ball.level')
    return {set=function(_,angle)
      assert(asks.level==nil and angle==s.pin+(asks.hoist or s.lift or 0)*14*s.dt)
      asks.level=angle
    end}
  end,
  grade=function(n)assert(n=='grade')return grade end,
  ram=function(n)return {
    command=function()assert(n=='hoist')return s.pin+(asks.hoist or s.lift or 0)*14*s.dt end,
    ask=function(_,v,r)assert(r==1)ask(n,v)end,
    float=function()assert(n=='lift_rear')ask(n,'float')end
  }end,
  joint=function(n)return ({lift_pin=s.pin,['ball.tilt']=s.roll,['stinger.raise']=s.angle,['stinger.swing']=s.swingPin or 0})[n]end,
  occupied=function()return s.seat end,running=function()return s.engine end,
  pump_load=function()return s.pump end,
  track_speed=function()return s.belt,s.belt end,
  body=function(name)
    return {up=function()return {x=0,y=1,z=0} end,forward=function()return {x=0,y=0,z=1}end,
      contacts=function()return name=='left' and s.hits or {} end}
  end,
  lever=lever,forward_speed=function()return s.v end,cut_force=function()return s.force end,
  braking=function()return s.braking end,pressed=function(n)if n=='smooth' then return false end assert(n=='groom')return s.press end
}
for _,hz in ipairs({30,60,120}) do
  local dt=1/hz
  s={seat=true,engine=true,auto=true,locked=true,target=0,cross=0,pin=0,roll=5,
     angle=0,travel=1,force=0,v=1.11,dt=dt}
  dofile(arg[1])
  local function run(t)
    for i=1,math.ceil((t or dt)/dt)do
      asks={}
      step(dt)
      assert(asks.level)
      s.press=false
      s.pin=s.pin+(asks.hoist or 0)*14*dt
      s.roll=s.roll+(asks.roll or 0)*8*dt
      if type(asks.lift_rear)=='number' then s.angle=s.angle+asks.lift_rear*13*dt end
      if asks.slew_rear and not s.jam then s.swingPin=(s.swingPin or 0)+asks.slew_rear*9*dt end
      assert(s.angle>=-4.0001 and s.angle<=75.0001)
      assert(s.pin>=-16.2501 and s.pin<=24.2501 and math.abs(s.roll)<=7.5001)
    end
  end
  -- A noisy cut can drop out for 33 ms every tenth of a second.
  s.roll,s.v,s.belt=0,.04,.16
  local before=edge()
  for i=1,hz do
    s.force=(i-1)%(hz/10)>=hz/15 and 0 or 35000
    run()
    assert(edge()>=before-1e-5,'blade descended between impacts')
  end
  assert(edge()>before+.035,'intermittent bog never released blade')
  s.travel,s.force,s.belt,s.pin=0,0,nil,0
  run()
  s.travel,s.roll,s.force,s.v=1,0,32000,.04
  run()
  assert(asks.hoist==0)
  run(.25)
  assert(asks.hoist>0)
  s.travel=0;run()
  s.hits={{body='left',against='ground',force={x=0,y=0,z=-35000}}}
  s.travel=1;run(.4)
  assert(asks.hoist<=0)
  s.belt=.15
  run(.25)
  assert(asks.hoist>0)
  s.v,s.force,s.belt,s.roll,s.hits=1.11,0,nil,5,nil
  run(3)
  assert(s.auto and math.abs(edge())<=.0031 and math.abs(grade.cross_error())<=.0061)
  s.cross=-.22;s.target=.22;run(3)
  assert(math.abs(edge()-.22)<=.0031 and math.abs(grade.cross_error())<=.0061)
  s.force=59000;s.v=.07;run(.9)
  assert(edge()>.295 and s.auto)
  s.force=0;s.v=1.4;run(5)
  assert(math.abs(edge()-.22)<=.0031)
  -- Stationary mechanism with a changing target. Hold the raised blade
  -- through loss of contact, then relax only after forward progress.
  s.roll,s.cross,s.v,s.force=0,0,.01,77385
  s.target=edge()-.316
  for i=1,math.floor(1.5*hz) do asks={};step(dt) end
  assert(asks.hoist>0)
  s.target=edge()-.538
  local pinned=edge()
  run(2)
  assert(math.abs(edge()-pinned-.20)<.003 and s.auto)
  s.force=0;run(1)
  assert(asks.hoist>=0 and edge()>=pinned+.197)
  s.v=1;run(.25);assert(asks.hoist>=0)
  run(.25);assert(asks.hoist<0)
  s.target=.1;run(4);assert(math.abs(edge()-.1)<.0031)
  for _,cancel in ipairs({'braking','reverse','manual'}) do
    s.v,s.force,s.target=.01,77385,0
    run(.5);assert(asks.hoist>0)
    if cancel=='braking' then s.braking=true
    elseif cancel=='reverse' then s.travel=-1
    else s.lift=-1 end
    run()
    if cancel=='manual' then assert(not s.auto and not asks.hoist)
    else assert(asks.hoist<0) end
    s.braking,s.travel,s.lift,s.auto,s.v,s.force=false,1,0,true,1,0
    run(2)
  end
  s.target=-4;run(5);assert(s.pin < -16.24)
  s.target=4;run(5);assert(s.pin > 24.24)
  s.lift=1;run();assert(not s.auto and not asks.hoist)
  s.lift=0;s.auto=true;s.bank=1;run();assert(not s.auto and not asks.roll)
  s.bank=0;s.auto=true;s.fault=true;run();assert(not s.auto and not asks.hoist)
  s.wings=1;run();assert(asks.cup_l==1 and asks.cup_r==1)
  s.wings=0;s.left_wing=-1;run();assert(asks.cup_l==-1 and asks.cup_r==0)
  s.press=true;run();assert(asks.lift_rear=='float')
  s.steering,s.pump=1,.98;run();assert(not asks.slew_rear)
  s.pump=.1;run();assert(asks.slew_rear>0)
  s.swingPin,s.steering=3,0;run();assert(asks.slew_rear<0)
  s.swing=1;run();assert(not asks.slew_rear)
  s.swing=0;run();assert(not asks.slew_rear)
  -- A stalled swing cannot let the lift pull across the rear deck.
  s.swingPin=12;s.jam=true;s.travel=-1;run(3)
  assert(s.angle>14.95 and s.angle<=15 and asks.slew_rear<0)
  s.jam=false;run(1.6)
  assert(math.abs(s.swingPin)<1 and s.angle>15)
  run(5);assert(s.angle>74.95 and s.angle<=75)
  s.travel=0;s.v=0;run();assert(asks.lift_rear==0)
  s.travel=1;run(2);assert(s.angle>48 and asks.lift_rear<0)
  s.travel=-1;run(.6);assert(s.angle>55 and asks.lift_rear>0)
  s.travel=1;run(5);assert(asks.lift_rear=='float' and s.angle<=8)
  -- Manual takeover, holding, clearance lockout, and full descent.
  s.swingPin=-11;s.rear=1;run(7);assert(s.angle>74.95 and math.abs(s.swingPin)<.1)
  s.swing=1;s.rear=0;run(.4);assert(not asks.lift_rear and math.abs(asks.slew_rear)<.01)
  s.swing=0;s.rear=-1;run(7);assert(s.angle< -3.99)
  s.rear=0;s.press=true;run();assert(asks.lift_rear=='float')
  s.rear=1;run();s.rear=0;run();assert(not asks.lift_rear)
  s.press=true;run();s.seat=false;run();asks.level=nil;assert(not next(asks))
  s.seat=true;run();assert(not asks.lift_rear)
  s.engine=false;run();asks.level=nil;assert(not next(asks))
  print('PB600 lift, grade, crossfall, bog relief, wings, rear float and reversal passed',hz,'Hz')
end
