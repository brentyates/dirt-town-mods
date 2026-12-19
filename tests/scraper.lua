-- Model assumption from working mod conventions: positive error means raise.
-- Rigid wheel supports, no hose delay, shared pump demand or soil physics.
local active,manual,e,demand,legacy
local grade = {
    locked=function()return false end,
    engaged=function()return active end,
    let_go=function()active=false end,
    error=function()return e end
}
machine={occupied=function() return false end,
  grade=function(n)assert(n=="road")return grade end,
  lever=function(n)
    if n=="lift" then return manual end
    if n=="bank" then return 0 end
    assert(legacy and n:match("^tier_"))
    return 0
  end,
  ram=function(n)
    assert(n=="height")
    return {ask=function(_,v,rate)
      assert(demand==nil and math.abs(v)<=1 and (legacy or rate==1))
      demand=v
    end}
  end
}
math.clamp=function(n,l,h)return math.min(h,math.max(l,n))end
local function tick(on,delta,input,dt)
  active,e,manual,demand=on,delta,input or 0,nil
  step(dt or 1/60)
  return demand
end
local function height(q)
  local t=math.rad(q)
  local a=(math.atan2 or math.atan)(.14*math.cos(t)-2.374*math.sin(t)-.14,2.374*math.cos(t)+.14*math.sin(t)+5.626)
  return .985-.505*math.cos(a+t)-4.37*math.sin(a+t)
end
local function advance(q,target,dt)
  local cmd=tick(true,target-height(q),0,dt)
  assert(active)
  return math.clamp(q+cmd*6*dt,-1.86,13.04)
end
-- Drive at 1 m/s for 3 s on flat supports under a sloping design line.
-- Stop and allow 3 seconds for residual error to settle.
local function ramp(slope)
  local q=6.5
  local start=height(q)
  local peak=0
  for i=1,360 do
    local target=start+slope*math.min(i/60,3)
    q=advance(q,target,1/60)
    peak=math.max(peak,math.abs(height(q)-target))
  end
  local residual=math.abs(height(q)-(start+3*slope))
  print(string.format("v%d slope %+d%% peak %.4f m settled %.4f m",legacy and 6 or 20,slope*100,peak,residual))
  if legacy then assert(residual>.2) else assert(peak<.035 and residual<=.00301)end
end
local slopes={-.09,-.03,.03,.09}
if arg[2] then
  legacy=true
  dofile(arg[2])
  for _,slope in ipairs(slopes)do ramp(slope)end
end
legacy=false
dofile(arg[1])
assert(tick(false,.1)==nil)
for _,s in ipairs({1,-1})do
  assert(tick(true,.1,s*.11)==nil and not active)
  assert(tick(active,.05)==nil)
  assert(tick(true,s*.003)==0)
  assert(tick(true,s*.05)==-s*.5)
  assert(tick(true,s*.5)==-s)
end
assert(tick(true,nil)==nil and not active)
for _,v in ipairs({0/0,math.huge,-math.huge,"x"})do assert(tick(true,v)==nil and not active)end
print('Manual override, inactive, deadband, direction, rate limit, invalid error passed')
local count,worst=0,0
for _,hz in ipairs({30,60,120}) do
  for _,initial in ipairs({-1.86,0,13.04}) do
    for _,target in ipairs({-.18,0,.2,.54})do
      local q=initial
      for i=1,hz*6 do
        local nextQ=advance(q,target,1/hz)
        assert(math.abs(height(nextQ)-target)<=math.abs(height(q)-target)+1e-10)
        q=nextQ
      end
      worst=math.max(worst,math.abs(height(q)-target))
      count=count+1
    end
  end
end
assert(worst<=.00301)
print(count,'stationary cases passed. Worst residual in metres',worst)
for _,slope in ipairs(slopes)do ramp(slope)end
for _,s in ipairs({-1,1})do
  local q=0
  for i=1,360 do q=advance(q,s,1/60) end
  assert(q==(s==1 and -1.86 or 13.04))
  for i=1,360 do q=advance(q,0,1/60)end
  assert(math.abs(height(q))<=.00301)
end
print('Both travel limits and recovery passed')
