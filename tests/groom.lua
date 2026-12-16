-- Packaged PB600, one sensor tick per integration step. Rigid track bed.
math.clamp=function(v,a,b) return math.max(a,math.min(v,b)) end
local s,asks
local function lever(k) return s[k] or 0 end
local function ask(n,v)
  assert(asks[n]==nil and (v=='float' or math.abs(v)<=1),n)
  asks[n]=v
end
local function edge()
  local t=math.rad(s.pin)
  return .4753+(.314-.4753)*math.cos(t)+(3.8854-1.9373)*math.sin(t)
end
local grade={
  engaged=function()return s.auto end,locked=function()return s.locked end,
  let_go=function()s.auto=false end,
  error=function()return s.target-edge()end,
  cross_error=function()if not s.fault then return 3.192*math.sin(math.rad(s.roll))-s.cross end end
}
machine={
  grade=function(n)assert(n=='grade')return grade end,
  ram=function(n)return {
    ask=function(_,v,r)assert(r==1)ask(n,v)end,
    float=function()assert(n=='lift_rear')ask(n,'float')end
  }end,
  joint=function(n)return ({lift_pin=s.pin,['ball.tilt']=s.roll,['stinger.raise']=s.angle})[n]end,
  occupied=function()return s.seat end,running=function()return s.engine end,
  lever=lever,forward_speed=function()return s.v end,cut_force=function()return s.force end,
  braking=function()return s.braking end,pressed=function(n)assert(n=='groom')return s.press end
}
for _,hz in ipairs({30,60,120}) do
  local dt=1/hz
  s={seat=true,engine=true,auto=true,locked=true,target=0,cross=0,pin=0,roll=5,
     angle=0,travel=1,force=0,v=1.11}
  dofile(arg[1])
  local function run(t)
    for i=1,math.ceil((t or dt)/dt)do
      asks={}
      step(dt)
      s.press=false
      s.pin=s.pin+(asks.hoist or 0)*14*dt
      s.roll=s.roll+(asks.roll or 0)*8*dt
      if type(asks.lift_rear)=='number' then s.angle=s.angle+asks.lift_rear*13*dt end
      assert(s.pin>=-11.4001 and s.pin<=24.2501 and math.abs(s.roll)<=7.5001)
    end
  end
  run(3)
  assert(s.auto and math.abs(edge())<=.0031 and math.abs(grade.cross_error())<=.0061)
  s.cross=-.22;s.target=.22;run(3)
  assert(math.abs(edge()-.22)<=.0031 and math.abs(grade.cross_error())<=.0061)
  s.force=59000;s.v=.07;run(.9)
  assert(edge()>.295 and s.auto)
  s.force=0;s.v=1.4;run(5)
  assert(math.abs(edge()-.22)<=.0031)
  s.target=-4;run(5);assert(s.pin < -11.39)
  s.target=4;run(5);assert(s.pin > 24.24)
  s.lift=1;run();assert(not s.auto and not asks.hoist)
  s.lift=0;s.auto=true;s.bank=1;run();assert(not s.auto and not asks.roll)
  s.bank=0;s.auto=true;s.fault=true;run();assert(not s.auto and not asks.hoist)
  s.wings=1;run();assert(asks.cup_l==1 and asks.cup_r==1)
  s.wings=0;s.left_wing=-1;run();assert(asks.cup_l==-1 and asks.cup_r==0)
  s.press=true;run();assert(asks.lift_rear=='float')
  s.travel=-1;run(1.5);assert(s.angle>7.95 and s.angle<=8)
  s.travel=0;s.v=0;run();assert(asks.lift_rear==0)
  s.travel=1;run();assert(asks.lift_rear=='float')
  s.rear=1;run();s.rear=0;run();assert(not asks.lift_rear)
  s.press=true;run();s.seat=false;run();assert(not next(asks))
  s.seat=true;run();assert(not asks.lift_rear)
  s.engine=false;run();assert(not next(asks))
  print('PB600 lift, grade, crossfall, bog relief, wings, rear float and reversal passed',hz,'Hz')
end
