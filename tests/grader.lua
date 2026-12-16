local j,cmd,keys,held,locked,e,delta,flt
local joints={raise={'elevation',5,-7.5,7.6},roll={'incline',10,-82,82},linkbar={'index',13,-82,82},reach={'swing',6,-17,17},rotate={'turn',15,-72,72},tilt={'rake',10,-15,33},offset={'slide',.255,-1.15,1.15}}
local function reset()
    j={}; for n,k in pairs(joints) do j[k[1]]=0 end
    keys={};held=false;locked=false;e=0;delta=0
end
math.clamp=function(v,a,b)return math.max(a,math.min(b,v))end
machine={
    ram=function(n)
        assert(joints[n])
        return {ask=function(_,v,s)assert(s==1 and math.abs(v)<=1 and cmd[n]==nil)cmd[n]=v end,
            float=function()assert(n=='raise')flt=true;cmd[n]=0 end}
    end,
    joint=function(n)
        assert(n~='elevation' and n~='incline' and n~='swing', 'unqualified ball axis')
        return assert(j[(n:gsub('^ball%.',''))])
    end,
    lever=function(n)return keys[n] or 0 end,release=function(n)keys[n]=0 end,
    grade=function(n)assert(n=='finish')return {engaged=function()return held end,locked=function()return locked end,
        error=function()return e end,cross_error=function()return delta end,let_go=function()held=false end}end
}
dofile(assert(arg[1]))
local function tick(dt,queue,delay)
    flt=false;cmd={};step(dt)
    if queue and delay>0 then
        queue[#queue+1]=cmd
        if #queue<=delay then return end
        cmd=table.remove(queue,1)
    end
    for n,k in pairs(joints) do
        local q=k[1]
        j[q]=math.clamp(j[q]+dt*k[2]*assert(cmd[n]),k[3],k[4])
    end
end
local function push(n,d,t)
    keys={[n]=d};for i=1,math.floor(60*t+.5) do tick(1/60)end;keys={}
end
-- Independent forward evaluation from the pivot coordinates in the item file.
local function turn(x,y,a)
    local q=math.rad(a);return x*math.cos(q)-y*math.sin(q),y*math.cos(q)+x*math.sin(q)
end
local function height(side)
    local x=side*2.135+j.slide
    local y,z=turn(.14-.348,-.115+.438,j.rake)
    z,x=turn(z-.438-.08,x,j.turn)
    y,z=turn(y+.348-1.04,z-2.48,j.elevation)
    x,y=turn(x,y,j.incline)
    return y+1.04
end
-- No operator, no grade selection. No valve may initiate movement at spawn.
for _,hz in ipairs({30,60,120}) do
    reset()
    for i=1,10*hz do
        tick(1/hz)
        assert(not flt and not held)
        for name in pairs(joints) do assert(cmd[name]==0, name) end
    end
end
print('G14 neutral controls held for 10 seconds at 30, 60 and 120 Hz')
local worst=0
-- A nonzero lift and bank expose mixing up the last two gimbal axes.
for _,angle in ipairs({-45,-25,0,25,45})do
 for _,bank in ipairs({-9,0,9})do
  for _,side in ipairs({1,-1})do
    reset();j.turn=angle;j.slide=.28;j.rake=7
    j.incline,j.index,j.elevation=bank,bank,-3
    local fixed,target=height(-side),height(side)
    push(side==1 and 'left_end' or 'right_end',1,.65)
    assert(height(side)-target>.13)
    worst=math.max(worst,math.abs(height(-side)-fixed))
  end
 end
end
print('Worst opposite end drift (m)',worst);assert(worst<.002)
for _,k in ipairs({'lift','angle','pitch','side','shift','bank'})do
    for _,sign in ipairs({1,-1})do
        reset();push(k,sign,10)
        print(k,sign,j.elevation,j.incline,j.turn,j.rake,j.slide,j.swing)
    end
end
for _,side in ipairs({1,-1})do
    reset();push('pitch',1,.7);push('shift',-side,13/6);push('side',side,1.14/.255)
    push('lift',1,1);push('angle',side,2/15);push('bank',side,5.5)
    print('bank',side,j.swing,j.elevation,j.turn,j.incline,j.slide,height(-side))
    assert(math.abs(j.index-55*side)<.2)
    push('bank',-side,5.5)
    assert(math.abs(j.incline)<1)
end
local n=0
for _,hz in ipairs({30,60,120})do
  for _,c in ipairs({-40,0,40})do
    for _,sl in ipairs({-.034,.034})do
      for _,targ in ipairs({-.04,.11,.27})do
        reset();j.turn=c;j.slide=.31;j.rake=4;held=true;locked=true
        for i=1,6*hz do
            e=targ-height(0)
            delta=height(1)-height(-1)-sl*4.27
            tick(1/hz)
        end
        assert(math.abs(e)<.0031 and math.abs(delta)<.0021)
        n=n+1
      end
    end
  end
end
print('grade runs',n)
-- A turned edge sees both the climb and the crossfall of the road. Project
-- the plane gradient along the actual horizontal direction of the blade.
-- Cross error spans the full width and uses actual minus target rise.
local projected,worstEnd=0,0
for _,hz in ipairs({30,60,120}) do
  for _,angle in ipairs({-40,0,40}) do
    for _,climb in ipairs({-.06,.06}) do
      for _,fall in ipairs({-.02,.02}) do
        reset();held=true;locked=true;j.turn=angle
        local function measure()
          local c,b=math.rad(j.turn),math.rad(j.incline)
          local dy,dz=turn(0,-math.sin(c),j.elevation)
          local dx=turn(math.cos(c),dy,j.incline)
          local slope=(fall*dx+climb*dz)/math.sqrt(dx*dx+dz*dz)
          local rise=slope/math.sqrt(1+slope*slope)
          e=.11-height(0)
          delta=height(1)-height(-1)-4.27*rise
        end
        for i=1,hz*5 do measure();tick(1/hz);assert(held) end
        measure()
        local endError=math.abs(e)+math.abs(delta)*.5
        worstEnd=math.max(worstEnd,endError)
        assert(endError<=.0052)
        projected=projected+1
      end
    end
  end
end
print('G14 projected slopes, cases and worst end error (m)',projected,worstEnd)
reset();held=true;keys.skim=1;tick(1/60);assert(flt and not held)
keys.lift=1;tick(1/60);assert(not flt and keys.skim==0 and j.elevation>0)
reset();held=true;push('left_end',1,.05);assert(not held)
reset();held=true;e=0/0;tick(1/60);assert(not held)
print('Float, manual release, invalid readings passed')
for _,d in ipairs({1,-1})do
  reset()
  push('shift',-d,2.78);push('side',d,4.54);push('lift',1,1.48);push('bank',d,9)
  assert(math.abs(j.incline-82*d)<.1);print('High bank test',d,j.swing,j.slide,j.incline,j.elevation,height(-d),height(d))
  push('bank',-d,math.abs(j.incline)/10)
  push('side',-d,math.abs(j.slide)/.255)
  push('shift',d,math.abs(j.swing)/6)
  assert(math.abs(j.incline)<.1 and math.abs(j.slide)<.01 and math.abs(j.swing)<.1)
end
-- Travelling along level, up and down profiles, no cross lock.
for _,slope in ipairs({-.06,.06})do
  for _,hz in ipairs({30,60,120})do
    reset();held=true;j.turn=28;j.slide=-.3
    local start=height(0)
    local peak=0
    for i=1,hz*6 do
        local target=start+math.min(3,i/hz)*slope
        e=target-height(0)
        peak=math.max(peak,math.abs(e))
        tick(1/hz)
    end
    assert(peak<.04 and math.abs(e)<.0031 and held)
  end
end
reset();push('angle',1,6);assert(j.turn>45 and j.turn<56)
push('angle',-1,1);assert(j.turn<35)
reset();push('bank',-1,4);assert(j.incline>=-20 and j.incline< -19)
push('bank',1,2);assert(math.abs(j.incline)<.7)
print('Travelling grade profiles and backing out of clearance stops OK')
local worstHeight,worstCross,cases,failures=0,0,0,0
for _,hz in ipairs({30,60,120}) do
 for _,direction in ipairs({-1,1}) do
  for _,target in ipairs({.04,.24}) do
   for _,slope in ipairs({0,-.02,.02}) do
    reset()
    keys.angle=direction
    for i=1,hz*6 do tick(1/hz) end
    assert(math.abs(j.turn)>45 and math.abs(j.turn)<51)
    held=true
    locked=slope~=0
    local function errors()
        e=target-height(0)
        delta=height(1)-height(-1)-slope*4.27
    end
    for i=1,hz*4 do
        errors()
        tick(1/hz)
        assert(held and math.abs(j.turn)<54)
    end
    errors()
    worstHeight=math.max(worstHeight,math.abs(e))
    if locked then worstCross=math.max(worstCross,math.abs(delta)) end
    if math.abs(e)>.0031 or (locked and math.abs(delta)>.0021) then
        failures=failures+1
    end
    if hz==60 and direction==1 and target==.04 and not locked then
        print('60 Hz, holding turn. Height error (m)',e,'circle (deg)',j.turn)
    end
    cases=cases+1
    keys.angle=-direction
    local start=math.abs(j.turn)
    for i=1,hz do errors();tick(1/hz) end
    assert(held and math.abs(j.turn)<start-10)
   end
  end
 end
end
print('Turning against clearance stop. Cases, failures, worst height and locked cross errors (m)', cases,failures,worstHeight,worstCross)
if arg[2]=='baseline' then return end
assert(failures==0)
-- Manual lift still works against the circle stop. Each end pair stays coupled.
for _,side in ipairs({-1,1}) do
 for _,action in ipairs({'lift','left_end','right_end'}) do
    reset();push('angle',side,6)
    keys.angle=side;keys[action]=1
    local stationary=action=='left_end' and -1 or 1
    local before=height(stationary)
    for i=1,30 do tick(1/60) end
    assert(math.abs(j.turn)<51)
    if action=='lift' then
        -- Raising the entire drawbar pivots about its nose ball. With the
        -- blade angled, the end farther aft travels farther vertically.
        assert(height(0)>before+.08 and math.min(height(-1),height(1))>before+.03)
    else
        assert(height(-stationary)>before+.10)
        assert(math.abs(height(stationary)-before)<.002)
    end
 end
end
print('Manual lift, both individual blade ends with conflicting turn passed')

-- A simulated wheel dip pitches and rolls the chassis under a level
-- survey. Keep the board in reach even at the bottom of the dip.
for _,delay in ipairs({0,.05,.1}) do
    local under,above,bankMiss=0,0,0
    for _,hz in ipairs({30,60,120}) do
        for _,angle in ipairs({-35,0,35}) do
            local dt=1/hz
            reset();tick(dt);held,locked=true,true;j.turn=angle
            local target=height(0)
            local queue={}
            for i=1,7*hz do
                local time=i*dt
                local dip=1-math.cos(math.min(time,4)*math.pi/2)
                local roll=.04*(1-math.cos(math.min(time,4)*math.pi/2))
                e=target-height(0)+.09*dip
                delta=height(1)-height(-1)+roll
                under=math.max(under,e+math.abs(delta)/2)
                above=math.max(above,-e+math.abs(delta)/2)
                bankMiss=math.max(bankMiss,math.abs(delta))
                tick(dt,queue,math.floor(delay*hz+.5))
                assert(held)
            end
            assert(math.abs(e)<.0031 and math.abs(delta)<.0021)
        end
    end
    print('G14 wheel dip, delay (s), worst below, above and cross (m)',delay,under,above,bankMiss)
    local tolerance=delay==0 and .008 or .022
    assert(under<tolerance and above<tolerance and bankMiss<.010)
end

-- A deep wheel drop puts both tips below the design line. Even when
-- neither end can reach it, the blade should still match its slope.
local stopError,notices=0,0
machine.toast=function(msg)
    assert(msg:find('grade above reach'))
    notices=notices+1
end
for _,hz in ipairs({30,60,120}) do
    local dt=1/hz
    for _,angle in ipairs({-35,6.44,35}) do
        for _,direction in ipairs({-1,1}) do
            reset();tick(dt);held,locked=true,true
            machine.occupied=function()return true end
            notices=0
            j.turn,j.elevation=angle,7.55
            local target=height(0)+.65
            local requested=height(1)-height(-1)+direction*.265
            for i=1,3*hz do
                e=target-height(0)
                delta=height(1)-height(-1)-requested
                tick(dt)
                assert(held and j.elevation>7.45)
            end
            assert(notices==1)
            stopError=math.max(stopError,math.abs(delta))
            machine.occupied=nil
            -- Coming back over the crest should restore normal control.
            for i=1,5*hz do
                e=.08-height(0)
                delta=height(1)-height(-1)
                tick(dt)
            end
            assert(held and math.abs(e)+math.abs(delta)/2<.003)
        end
    end
    -- A further roll request at the bank guard must not veto safe lift.
    reset();tick(dt);held,locked=true,true
    j.index,j.incline,j.turn,j.elevation=-19.62,-19.62,48.69,4.12
    e,delta=.083,.204
    tick(dt)
    print('G14 bank guard lift and roll',hz,cmd.raise,cmd.roll)
    assert(cmd.raise>0 and cmd.roll==0 and held)
end
print('G14 unreachable height, worst remaining cross error (m)',stopError)
assert(stopError<.0021)
machine.occupied,machine.toast=nil,nil

-- When the centre is high but one tip is already low, the first move
-- must lift that tip. Feed back both world heights at full blade width.
local worstDip,worstStop,worstSettle=0,0,0
for _,hz in ipairs({30,60,120}) do
    local dt=1/hz
    for _,turnAngle in ipairs({-40,0,40}) do
        for _,side in ipairs({1,-1}) do
            reset();tick(dt)
            held,locked=true,true
            j.turn=turnAngle
            j.incline=-side*7
            j.index=j.incline
            local target=height(0)-.16
            local low=height(side)
            assert(low<target-.02)
            for i=1,4*hz do
                e=target-height(0)
                delta=height(1)-height(-1)
                tick(dt)
                worstDip=math.max(worstDip,low-height(side))
                if i==1 then assert(height(side)>low,'AUTO drove the buried tip down') end
                assert(held)
            end
            worstSettle=math.max(worstSettle,math.abs(height(1)-target),math.abs(height(-1)-target))
            -- A deep grade request hits the lower stop. Lift motion no
            -- longer changes the bank once elevation is out of travel.
            for i=1,4*hz do
                e=-1.25
                delta=height(1)-height(-1)-side*.12
                tick(dt)
            end
            assert(j.elevation< -7.49 and held)
            worstStop=math.max(worstStop,math.abs(height(1)-height(-1)-side*.12))
            -- Leave the limit without toggling grade hold.
            for i=1,5*hz do
                e=.05-height(0)
                delta=height(1)-height(-1)
                tick(dt)
            end
            worstSettle=math.max(worstSettle,math.abs(height(1)-.05),math.abs(height(-1)-.05))
        end
    end
end
print('G14 low tip dip, stop cross error, settled tip error (m)',worstDip,worstStop,worstSettle)
assert(worstDip<.001 and worstStop<.003 and worstSettle<.003)


-- Drive the packaged step with simulated blade force and forward speed.
-- Measure actual edge travel through the ball, slide and circle above.
local speed,force,braking,occupied,running
machine.forward_speed=function()return speed end
machine.cut_force=function()return force end
machine.braking=function()return braking end
machine.occupied=function()return occupied end
machine.running=function()return running end
local function ready(dt,lock)
    reset();tick(dt)
    held,locked,keys.travel=true,lock,1
    speed,force,braking,occupied,running=0,90000,false,true,true
end

for _,hz in ipairs({30,60,120})do
    local dt=1/hz
    for _,lock in ipairs({true,false})do
        -- A caught corner at the circle stop. Brief wheel hop and a force
        -- dropout must not make the grader push the edge straight back down.
        ready(dt,lock)
        j.turn=48
        local low,high=height(-1),height(1)
        local target=height(0)-.18
        for i=1,hz*3 do
            speed=i%2==0 and -.04 or .06
            force=(i<=hz and i%4==0) and 17000 or 0
            e=target-height(0)
            tick(dt)
            assert(held and j.elevation<=7.6)
        end
        assert(height(-1)>low+.035 and height(1)>high+.06,'both ends must rise even above a buried target')
        if lock then
            assert(math.abs((height(-1)-low)-(height(1)-high))<.001,'uneven corner release')
        end
        local peak=height(0)
        speed=1.6
        for i=1,hz*6 do
            e=target-height(0)
            tick(dt)
            if i<=.3*hz then assert(height(0)>=peak-.004,'dropped relief too soon') end
        end
        assert(held and math.abs(height(0)-target)<.0031,'failed to return to grade')

        -- A hard patch at low but nonzero speed should take a shallow bite.
        ready(dt,lock)
        local base=height(0)
        speed=.5
        for i=1,hz*2 do e=base-height(0);tick(dt) end
        assert(height(0)-base>.045 and height(0)-base<.06)
        -- A second stall on this pass, followed by manual takeover.
        speed=0
        for i=1,hz do e=base-height(0);tick(dt) end
        assert(height(0)-base>.12)
        keys.lift=-1;tick(dt)
        assert(not held and cmd.raise==-1)
        keys.lift=0;held=true;e=0;tick(dt)
        assert(cmd.raise==0,'old lift persisted across manual takeover')
    end
    for _,interrupt in ipairs({
        function()keys.travel=0 end, function()keys.travel=-1 end,
        function()speed=-.5 end, function()keys.brake=1 end,
        function()braking=true end, function()occupied=false end,
        function()running=false end, function()force=0/0 end,
        function()speed=nil end, function()force=0 end,
        function()speed=1.1 end, function()held=false end
    })do
        ready(dt,false);interrupt()
        for i=1,hz*2 do tick(dt);assert(cmd.raise==0) end
    end
    ready(dt,true);keys.skim=1
    for i=1,hz do tick(dt);assert(flt and not held and cmd.raise==0)end
    ready(dt,false)
    for i=1,hz do tick(dt)end
    keys.brake=1;tick(dt);assert(cmd.raise==0 and held)
    print('G14 rescue, repeat stall, recovery, float and manual takeover passed',hz,'Hz')
end

-- Reproduce a short patch where cutting resistance stops progress. The same
-- simplified traction model runs with and without the relief trigger.
local function patch(hz,assist)
    local dt=1/hz
    ready(dt,true)
    local target=height(0)
    local minimum,stopped,position,peak=1,0,0,0
    speed=1
    for i=1,hz*12 do
        local resistance=math.max(0,(i<=hz*5 and .16 or .025)+target-height(0))*1000000
        force=assist and resistance or 0
        e=target-height(0)
        tick(dt)
        speed=math.clamp(speed+dt*(110000-resistance)/16763,0,1)
        if speed<.05 then stopped=stopped+dt end
        position=position+speed*dt
        minimum=math.min(minimum,height(0))
        peak=math.max(peak,height(0)-target)
    end
    assert(held and minimum>=target-.0031 and math.abs(height(0)-target)<.0031)
    return stopped,position,peak
end
for _,hz in ipairs({30,60,120})do
    local old,oldDist=patch(hz,false)
    local new,newDist,peak=patch(hz,true)
    assert(new<old and newDist>oldDist and peak>.04 and peak<.32)
    print(string.format('G14 cut simulation %d Hz, stopped %.2f -> %.2f s, moved %.2f -> %.2f m, peak relief %.3f m',
        hz,old,new,oldDist,newDist,peak))
end
