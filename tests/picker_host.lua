math.clamp=math.clamp or function(v,a,b) return math.max(a,math.min(v,b)) end
math.atan2=math.atan2 or math.atan
local s,ask={},{}
local out=io.stdout
local held={}
print=function(t) io.stderr:write(t,'\n') end
local function vec(t) return {x=t[1],y=t[2],z=t[3]} end
local bodies={box={position=function()return vec(s.p)end,forward=function()return vec(s.f)end,
  height=function()return s.h end,contacts=function()
    if s.nocontacts then error('unavailable') end
    return s.rows end},
  carrier={position=function()return vec(s.c)end}}
machine={
  ram=function(n)return{ask=function(_,v,k)assert(v==v and math.abs(v)<=1.000001 and k==1,n)assert(ask[n]==nil,n)ask[n]=v end}end,
  body=function(n)return assert(bodies[n],n)end,
  lever=function(n)return s.lever[n] or 0 end,pressed=function(n)return s.press==n end,
  release=function(n)held[n]=true;s.lever[n]=0 end,joint=function(n)return assert(s.joint[n],n)end,
  occupied=function()return s.seat~=0 end,running=function()return s.engine~=0 end,
  braking=function()return false end,forward_speed=function()return s.v end,
  toast=function(t)io.stderr:write('TOAST ',t,'\n')end}
dofile(arg[1])
for line in io.lines() do
  local n={}
  for v in line:gmatch('%S+') do n[#n+1]=tonumber(v) or v end
  local i=0
  local function pop() i=i+1 return n[i] end
  local dt=pop()
  s={v=pop(),h=pop(),seat=pop(),engine=pop(),nocontacts=pop()~=0}
  s.p={pop(),pop(),pop()} s.f={pop(),pop(),pop()} s.c={pop(),pop(),pop()}
  s.joint={lift_pin=pop(),curl_pin=pop(),shoulder=pop(),elbow=pop()}
  s.lever={travel=pop(),steering=0,pick=pop(),lift=pop(),curl=pop(),rake=pop()}
  local key=pop() s.press=key~='-' and key or nil
  s.rows={}
  for k=1,pop() do s.rows[k]={body='box',against='rock',at={x=pop(),y=pop(),z=pop()},force=1000} end
  ask={} held={}
  step(dt)
  out:write(string.format('%.6f %.6f %.6f %.6f %d\n',ask.hoist,ask.tip,ask.shoulder,ask.elbow,held.pick and 1 or 0))
  out:flush()
end
