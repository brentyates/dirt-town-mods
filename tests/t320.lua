-- Closed-loop tests with ideal rate-limited hydraulics. No simulated soil.
local script=arg[1]
local write=print
local telemetry
print=function(msg)
    if msg:find("T320 travel=") then telemetry=msg end
end
math.clamp=function(x,a,b) return math.max(a,math.min(b,x)) end
local rates={boom=8,bank=6,cast=2.25,clear=1.65}
for i=1,4 do rates["feed"..i]=2.45 rates["rise"..i]=2.45 end
for _,hz in ipairs({30,60,120}) do
    local dt=1/hz
    local j,ask,key,freeze={},{},{dig=1,lift=0,bank=0,travel=0,steering=0},{}
    local soil,left,right,notices=nil,nil,nil,{}
    local seated,running,speed,load,brake=true,true,0,0,false
    for k in pairs(rates) do j[k]=0 end
    -- Synthetic chassis pitch and roll. Independent XYZ transforms for the
    -- gimbal, collision points and native grade feedback at the bar.
    local rad,sin,cos=math.rad,math.sin,math.cos
    local pitch,roll,height,station=0,0,0,0
    local grade,offset,gradient,enabled,broken=-1.1,0,0,false,false
    local function axes(moving)
        local p=rad(pitch)
        local r=rad(roll+(moving and j.bank or 0))
        local a=moving and rad(j.boom) or 0
        local function world(x,y,z)
            local u,v=y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)
            local h=x*sin(r)+u*cos(r)
            return {x=x*cos(r)-u*sin(r),y=h*cos(p)+v*sin(p),z=v*cos(p)-h*sin(p)}
        end
        return world(0,1,0),world(0,0,1),world(1,0,0)
    end
    local carrier={
        position=function() return {x=0,y=height,z=station} end,
        up=function()return (axes(false)) end,forward=function()return (select(2,axes(false))) end
    }
    local bar={
        up=function()return (axes(true)) end,forward=function()return (select(2,axes(true))) end
    }
    local function worldPoint(y,z)
        local u,f=axes(false)
        local a,b=axes(true)
        return height+1.68*u.y-3.55*f.y+y*a.y+z*b.y,station+1.68*u.z-3.55*f.z+y*a.z+z*b.z
    end
    local corners={}
    for _,s in ipairs({{1.68,-6.05,.32,2.56},{1.375,-8.5675,.105,.1175},
        {1.345,-6.03,.043,2.42},{2.075,-6.05,.055,2.50},
        {1.87233,-9.32139,.16,.024,14},{2.14729,-9.19317,.16,.024,36},
        {2.35420,-8.97129,.16,.024,58},{2.46292,-8.68805,.16,.024,80},
        {.906,-4.35,.017,.8},{.908945,-3.482541,.017,.068,-5},
        {.932373,-3.349674,.017,.068,-15},{.978518,-3.222893,.017,.068,-25},
        {2.535,-9.88,.18,.044,-13.75}}) do
        local t=rad(s[5] or 0)
        for _,h in ipairs({-s[3],s[3]}) do
            for _,d in ipairs({-s[4],s[4]}) do
                table.insert(corners,{s[1]-1.68+h*cos(t)-d*sin(t),s[2]+3.55+h*sin(t)+d*cos(t)})
            end
        end
    end
    local function native()
        assert(enabled)
        if broken then return 0/0 end
        local min,z=math.huge
        for _,c in ipairs(corners) do
            local y,s=worldPoint(c[1],c[2])
            if y<min then min,z=y,s end
        end
        return grade+gradient*z+offset-min
    end
    -- Sample the whole nose arc independently of the controller formula.
    local function floorError()
        local low,z=math.huge
        local u,f,l=axes(true)
        for i=0,180 do
            local y,s=worldPoint(-.595*cos(rad(i))-.117,-5.074-.595*sin(rad(i)))
            if y<low then low,z=y,s end
        end
        local design=grade+offset+gradient*z
        return low-design,l.y -- 1 m cutting lip
    end
    machine={
        body=function(n) return assert(({bar=bar,carrier=carrier})[n]) end,
        grade=function(n)
            assert(n=="drain")
            return {engaged=function()return enabled end,error=native,let_go=function()enabled=false end}
        end,
        ram=function(n)
            local k=n=="hoist" and "boom" or n=="roll" and "bank" or n:match("^(.-)_ram$")
            assert(rates[k],n)
            return {ask=function(_,v,p)
                assert(p==1 and ask[k]==nil and math.abs(v)<=1,k)
                ask[k]=v
            end}
        end,
        joint=function(k) return j[({["boom.lift"]="boom",["boom.bank"]="bank"})[k] or k] end,
        occupied=function() return seated end, running=function() return running end,
        forward_speed=function() return speed end, drive_load=function() return load end,
        track_speed=function()return left or key.travel*.125,right or key.travel*.125 end,cut_force=function()return 1200 end,
        braking=function() return brake end, lever=function(k)
            if soil then
                if k=="pf_live" then return 23 end
                local lip=worldPoint(-.410,-5.135)
                if k=="pf_tlip" then return lip end
                local i=tonumber(k:match("^pf_map(%d)"))
                if i then
                    local _,_,l=axes(true)
                    if i<=3 then return lip+(2-i)*.25*l.y-soil end
                    return 0
                end
            end
            return assert(key[k],k)
        end,
        release=function(k)key[k]=0 end, pressed=function(k)return key[k]==1 end,
        toast=function(msg) assert(msg:find("T320")) notices[msg]=(notices[msg] or 0)+1 end
    }
    dofile(script)
    local bottom,top,casts,prev,nose,head=0,0,0,0,0,0
    local function tick()
        ask={}
        step(dt)
        for k,r in pairs(rates) do
            local cmd=assert(ask[k],k)
            if not freeze[k] then j[k]=j[k]+cmd*r*dt end
        end
        assert(j.bank>=-6 and j.bank<=6)
        assert(j.boom>=-63 and j.boom<=7)
        assert(j.cast>=-1e-6 and j.cast<=3.851 and j.clear>=-1e-6 and j.clear<=.521)
        if j.cast>3.80 and prev<=3.80 then casts=casts+1 end
        if j.cast<prev-.01 and j.cast>.05 then assert(j.clear>.49) end
        prev=j.cast
        for i=1,4 do
            local u=j['feed'..i]+((i==1 or i==4) and .81 or 4.19)
            local h=j['rise'..i]+(i<=2 and -.595 or .595)
            local r=math.sqrt(h*h+(u-math.clamp(u,0,5))^2)
            assert(r<.61 and r>.56, r)
            if i==1 and u>2 and u<3 then
                if h<0 then assert(ask.feed1>=0) bottom=bottom+1
                else assert(ask.feed1<=0) top=top+1 end
            elseif u<-.52 then
                assert(ask['rise'..i]<=0)
                if ask['rise'..i]<-.5 then nose=nose+1 end
            elseif u>5.52 then
                assert(ask['rise'..i]>=0)
                if ask['rise'..i]>.5 then head=head+1 end
            end
        end
    end
    local function run(t)for i=1,math.floor(t*hz) do tick() end end
    local function depth()
        local a=math.rad(j.boom)
        return .595+.117*math.cos(a)-5.074*math.sin(a)-1.68
    end
    local function adjust(k,n)
        key[k]=1
        for i=1,n do tick() end
        key[k]=0
    end
    tick()
    assert(ask.feed1>0 and ask.feed3<0 and ask.boom==0)
    run(16)
    assert(bottom>hz*.75 and top>hz*.75 and casts>=3 and nose>hz and head>hz)
    assert(math.abs(depth()-1)<.01)
    brake=true
    adjust("lower",10)
    run(.4)
    assert(ask.boom>=0 and math.abs(depth()-1)<.015,'deepened the cut with brake held')
    brake=false
    run(10)
    assert(math.abs(depth()-3)<.01)
    dofile(script)
    run(.2)
    adjust("higher",12)
    run(9)
    assert(math.abs(depth()-.25)<.01)
    speed=-.06
    run(.8)
    assert(math.abs(ask.boom)<.01)
    key.travel,brake=1,true
    run(.8)
    assert(math.abs(ask.boom)<.01)
    brake=false
    run(.25)
    assert(math.abs(ask.boom)<.01)
    run(.35)
    assert(ask.boom>0 and key.dig==1)
    assert(telemetry:find("pedal=1.00 speed=-0.060 tracks=0.125,0.125",1,true))
    assert(telemetry:find("peakCut=1200",1,true))
    speed=.11
    run(2)
    assert(math.abs(depth()-.25)<.01)
    speed,load=0,.95
    run(1)
    assert(ask.boom>0)
    key.travel,load=0,0
    key.lift=1
    tick()
    assert(key.dig==0 and ask.boom==1 and ask.feed1==0)
    key.lift=0
    tick()
    assert(ask.boom==0)
    key.dig=1
    run(2)
    key.travel=-1
    run(5)
    assert(key.dig==0 and math.abs(j.boom)<.11)
    assert(telemetry:find("travel=manual pedal=-1.00",1,true))
    key.travel,key.dig=0,1
    run(4)
    key.dig=0
    run(4)
    assert(math.abs(j.boom)<.11)
    key.dig,speed=1,.9
    tick()
    assert(key.dig==0)
    speed,key.dig=0,1
    run(5)
    freeze.feed1,freeze.rise1=true,true
    run(3)
    assert(key.dig==0 and math.abs(j.boom)<.11)
    freeze={cast=true,clear=true}
    key.dig=1
    run(3)
    assert(key.dig==0)
    freeze={}
    for i=1,2 do
        key.dig=1
        running,seated=i==1,i==2
        tick()
        assert(key.dig==0)
        for _,v in pairs(ask) do assert(v==0) end
    end
    running,seated=true,true
    key.dig=1
    dofile(script)
    speed,key.travel=.11,1
    for _,angle in ipairs({4,-4,0}) do
        pitch,roll=angle,-angle
        run(10)
        local err,cross=floorError()
        assert(math.abs(err-.10)<.012 and math.abs(cross)<.005,err)
    end
    soil=-2.4 -- finishing pass over a previously opened bed
    enabled=true
    gradient=-.02
    height=.25
    roll=5
    pitch=-3
    run(10)
    assert(key.dig==0 and enabled)
    local err,cross=floorError()
    assert(math.abs(err)<.02 and math.abs(cross)<.005,err)
    speed,key.travel=.35,1
    local worst,bankError=0,0
    for i=1,80*hz do
        local t=i*dt
        station=station+dt*speed
        pitch=-3*cos(t*.4)
        roll=5*cos(t*.32)
        height=.25*cos(t*.4)
        tick()
        assert(enabled)
        if i%math.floor(hz/5)==0 then
            local e,c=floorError()
            worst=math.max(worst,math.abs(e))
            bankError=math.max(bankError,math.abs(c))
        end
    end
    write('T320 simulated 28 m at 2% fall, Hz, worst centre and cross errors (m)',hz,worst,bankError)
    assert(worst<.025 and bankError<.012)
    speed,key.travel,roll,pitch=0,0,0,0
    offset=-.20
    run(5)
    assert(math.abs(floorError())<.02)
    roll=10
    run(3)
    assert(j.bank< -5.95 and j.bank>=-6)
    roll=-10
    run(4)
    assert(j.bank>5.95 and j.bank<=6)
    -- Isolate the transverse effect from the along-ditch fall estimate.
    enabled=false
    tick()
    gradient,enabled=0,true
    for _,bank in ipairs({10,-10}) do
        roll=bank
        run(4)
        local centre,rise=floorError()
        assert(math.abs(rise)>.065 and math.abs(centre-.47*math.abs(rise))<.006)
    end
    key.bank=-1
    tick()
    assert(not enabled and ask.bank==-1 and ask.boom==0 and ask.feed1==0)
    key.bank,roll=0,0
    enabled=true
    run(4)
    key.lift=1
    tick()
    assert(not enabled and ask.boom==1 and ask.feed1==0)
    key.lift=0
    enabled=true
    run(4)
    broken=true
    tick()
    assert(not enabled and ask.boom>0 and ask.feed1==0)
    broken=false
    run(10)
    assert(math.abs(j.bank)<.11 and math.abs(j.boom)<.11)
    -- Disengaging the native hold stows even after a competing toggle.
    enabled=true
    run(4)
    key.dig=1
    tick()
    assert(key.dig==0 and enabled)
    enabled=false
    tick()
    assert(ask.boom>0 and ask.feed1==0)
    run(10)
    enabled=true
    roll=0/0
    tick()
    assert(not enabled and ask.bank==0 and ask.feed1==0)
    roll=0
    enabled=true
    pitch,height,gradient,offset=0,0,0,0
    grade=-2.5
    run(14)
    assert(math.abs(floorError())<.02)
    grade,soil=-9,-3.6
    speed,key.travel=.3,1
    run(22)
    assert(j.boom<=-62.95 and j.boom>=-63)
    speed,key.travel,load=0,1,.98
    run(1)
    assert(ask.boom>0)
    key.travel=-1
    tick()
    assert(not enabled and ask.boom>0 and ask.feed1==0)
    -- Same sticks throughout. Simulate a fresh bed survey at each restart.
    -- A stationary machine must never follow falling soil down into a hole.
    run(12)
    key.travel,load,speed=0,0,0
    grade=-1.02
    for _,level in ipairs({0,-.35,-.70}) do
        enabled,soil=true,level
        run(12)
        local wanted=math.min(-level+.35,-grade)
        assert(math.abs(depth()-wanted)<.01,depth())
        soil=-3
        run(2)
        assert(math.abs(depth()-wanted)<.01)
        enabled=false
        run(8)
    end
    -- Valley's deep target and unloaded, slipping belts. Test at rest,
    -- then replay the low-speed readings and change only travel to recover.
    grade,soil,enabled=-4.30,0,true
    notices={}
    run(14)
    assert(math.abs(depth()-.35)<.01)
    key.travel,speed,left,right,load=1,.005,.105,.113,.01
    brake=true
    run(1)
    brake,key.steering,left=false,1,-.105
    run(1)
    assert(math.abs(depth()-.35)<.01)
    key.steering,left=0,.105
    run(.6)
    assert(ask.boom>0 and depth()<.30 and depth()>.19 and enabled)
    local eased=depth()
    key.travel=0
    run(.75)
    assert(depth()<=eased+.01)
    -- Recovered at part pedal. Hold through belt spin, then settle
    -- back into the pass even below the old 55 mm/s speed threshold.
    key.travel,speed,left,right=.4,.04,.12,.12
    run(.45)
    assert(depth()<=eased+.01)
    left,right=.045,.043
    run(5)
    assert(math.abs(depth()-.35)<.015,'rescue stayed latched at part pedal')
    left,right=.105,.113
    key.travel,speed=1,.11
    run(2)
    assert(math.abs(depth()-.35)<.01)
    speed=-.16
    tick()
    assert(enabled and ask.boom>=0)
    speed=.11
    run(.5)
    assert(notices["T320   Deep grade, may need a lower bench"]==1)
    -- During a stationary plunge, a sudden nose drop must not request
    -- further lowering to compensate for the rising tail.
    key.travel,speed,pitch=0,0,-3
    tick()
    assert(ask.boom>0 and enabled)
    pitch=-8
    speed,key.travel=.005,1
    run(2)
    assert(j.boom> -15 and enabled,j.boom)
    speed=-.15
    run(.3)
    assert(not enabled and ask.feed1==0)
    speed,pitch,key.travel,load=0,0,0,0
    run(10)
    -- Repeated relief steps must clear the incoming bed, not the tracks.
    grade,enabled,soil=-4.3,true,0
    run(12)
    soil=-.6
    run(5)
    assert(math.abs(depth()-.35)<.01)
    speed,key.travel=.125,1
    run(8)
    assert(depth()>.75)
    speed,left,right,load=.005,.105,.113,.01
    run(3)
    key.travel,speed=0,0
    run(3)
    assert(depth()>.50 and depth()<.61,depth())
    speed,key.travel=.125,1
    run(6)
    assert(depth()>.89,depth())
    enabled,speed,key.travel=false,0,0
    run(10)
    -- No plugin. Explicit depth steps still cannot go below the sticks.
    enabled,soil=true,nil
    run(10)
    assert(math.abs(depth()-.35)<.01)
    adjust("lower",2)
    run(5)
    assert(math.abs(depth()-.85)<.01)
    grade=-.60
    run(3)
    assert(math.abs(depth()-.60)<.01)
    enabled=false
    run(8)
    -- Lose a linked survey mid-cut, then regain it. Bank saturation
    -- shortens the bite and emits one warning per pass.
    grade,enabled,soil=-4.30,true,0
    run(1)
    soil=nil
    run(.75)
    assert(ask.boom>=0)
    soil,roll=0,10
    run(12)
    assert(depth()<.25 and j.bank< -5.95)
    roll=0
    run(4)
    roll=10
    run(4)
    assert(notices["T320   Bank limit, level the tracks"]==1)
    write('T320 progressive passes, Valley stall, relief depth, rollback and bank checks passed',hz,eased)
    write('T320 cutter circuits, sweep, depth, restart, takeover, relief and blocked tools passed',hz)
end
