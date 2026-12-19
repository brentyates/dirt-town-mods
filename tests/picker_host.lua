math.clamp=math.clamp or function(v,a,b) return math.max(a,math.min(v,b)) end
math.atan2=math.atan2 or math.atan
local s,ask={},{}
local out=io.stdout
print=function(t) io.stderr:write(t,'\n') end
machine={
  ram=function(n)return{ask=function(_,v,k)assert(v==v and math.abs(v)<=1.000001 and k==1,n)assert(ask[n]==nil,n)ask[n]=v end}end,
  lever=function(n)return assert(s[n]) end,joint=function(n)return assert(s[n],n)end,
  occupied=function()return true end,running=function()return true end
}
-- Direct source checks omit the packaged instrumentation prelude.
function hydraulicTrace() return '' end
dofile(arg[1])
for line in io.lines() do
  local n={}
  for v in line:gmatch('%S+') do n[#n+1]=assert(tonumber(v)) end
  assert(#n==8)
  s={lift_pin=n[2],curl_pin=n[3],shoulder=n[4],elbow=n[5],lift=n[6],curl=n[7],rake=n[8]}
  ask={}
  step(n[1])
  out:write(string.format('%.6f %.6f %.6f %.6f\n',ask.hoist,ask.tip,ask.shoulder,ask.elbow))
  out:flush()
end
