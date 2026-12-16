-- Feed the packaged step the lowest point from the real collision boxes.
-- The desired road and the vertical position of the knife are independent.
local output=print
print=function()end
math.clamp=function(x,a,b)return math.max(a,math.min(b,x))end
local boxes=dofile(arg[2])
local body,grade={},{}
local p,u,f,ground,err,cross,ask,held,cut,push,speed
function body:position()return p end
function body:up()return u end
function body:forward()return f end
function body:height()return p.y-ground end
function grade:error()return err end
function grade:cross_error()return cross end
function grade:engaged()return held end
function grade:let_go()held=false end
machine={
  grade=function()return grade end,body=function()return body end,
  occupied=function()return true end,running=function()return true end,
  braking=function()return false end,lever=function()return 0 end,
  forward_speed=function()return speed end,cut_force=function()return cut end,
  joint=function(n)if n=='gate' then return 37 elseif n=='push' then return 0 end end,
  ram=function(n)return {ask=function(_,v)
    if n=='height' then ask=v elseif n=='unload' then push=v end
  end}end
}
local function vec(x,y,z)return {x=x,y=y,z=z}end
local function pose(z,along,bank,pitch,roll,below,depth,offset)
  local c,s=math.cos(pitch),math.sin(pitch)
  local a,b=math.cos(roll),math.sin(roll)
  local r=vec(a,b*c,-b*s)
  u=vec(-b,a*c,-a*s)
  f=vec(0,s,c)
  local function target(x,z0)return 10+along*z0+bank*x+(offset or 0)end
  local y=10+along*z-below
  p=vec(-.48*u.x,y-.48*u.y,z-.48*u.z)
  ground=target(p.x,p.z)+depth
  local low=y
  err=target(0,z)-y
  for _,box in ipairs(boxes)do
    for _,j in ipairs({-1,1})do for _,k in ipairs({-1,1})do
      local X,Y,Z=box[1],box[2]+j*box[4],box[3]+k*box[5]
      local wy=y+X*r.y+Y*u.y+Z*f.y
      if wy<low then
        low=wy
        err=target(X*r.x+Y*u.x,z+X*r.z+Y*u.z+Z*f.z)-wy
      end
    end end
  end
  local g=(r.x*bank+r.z*along)/math.sqrt(r.x*r.x+r.z*r.z)
  cross=3*(g/math.sqrt(1+g*g)-r.y)
end
local function tick(dt)
  ask,push=nil,nil
  step(dt)
  assert(held and ask and not push,'lost grade or false feed on finished road')
end
for _,hz in ipairs({30,60,120})do
  local dt=1/hz
  for _,g in ipairs({-.0805,0,.0805,.1544,.2547})do
    dofile(arg[1])
    held,speed,cut=true,2,40000
    -- Collect on the approach, then follow already finished ground.
    for i=1,5*hz do
      if i>2*hz then cut=0 end
      pose(2*i*dt,g,0,.11,0,0,cut>0 and .10 or 0)
      tick(dt)
      if i>hz then assert(ask==0,'steady pitch must not change knife height')end
    end
    -- Force mouth/floor switches with three stale readings.
    for i=1,hz do
      local pitch=i==1 and .007 or (i>hz/2 and -.03 or .006)
      pose(10+2*i*dt,g,0,pitch,0,0,0)
      if i<=3 then err=err-2.5*g end
      tick(dt)
      assert(ask==0,'spurious lift or drop on reference switch')
    end
    speed=0
    pose(12,g,0,-.03,0,0,0,.10)
    tick(dt);assert(ask<-.99,'player offset ignored')
    held=false;step(dt);held=true
    pose(12,g,0,.10,0,0,0)
    tick(dt);assert(math.abs(ask+math.clamp(10*err,-1,1))<1e-6,'stale correction on re-engagement')
  end
  for _,roll in ipairs({-.22,.12,0})do
    dofile(arg[1])
    held,speed,cut=true,1.5,0
    local below=.41
    for i=1,5*hz do
      pose(1.5*i*dt,.2547,.03,.12,roll,below,0)
      tick(dt)
      below=below+ask*.32*dt
    end
    assert(math.abs(below+math.abs(cross)/2)<.0031,'low end off grade')
  end
  output('PS14 knife, bank, reference switches, offset, re-engagement passed',hz,'Hz')
end
