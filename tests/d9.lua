-- Packaged controller with hydraulic delays, belt speeds and optional native sampler.
local write,events,pose=print,{},nil
print=function(line)
    if line:find("D9 blade") then pose=line else events[#events+1]=line end
end
math.clamp=function(x,a,b) return math.max(a,math.min(x,b)) end
local s,cmd,dt
local hold={
    engaged=function()return s.held end,locked=function()return s.lock end,
    error=function()return s.err end,cross_error=function()return s.cross end,
    let_go=function()s.held=false end
}
local body={
    position=function()return {x=0,y=9.84-s.err,z=s.z} end,
    up=function()return {x=0,y=math.cos(math.rad(s.lean or 0)),z=0}end,
    forward=function()
        local a=math.rad(s.pitch or 0)
        return {x=0,y=math.sin(a),z=math.cos(a)}
    end,
    height=function()return -.16 end,contacts=function()return {}end
}
machine={
    grade=function(n)assert(n=='grade') return hold end,
    body=function(n)assert(n=='tractor' or n=='blade') return body end,
    ram=function(n)
        assert(n=='hoist' or n=='roll' or n=='rotate' or n=='rake')
        return {ask=function(_,v,r)
            assert(cmd[n]==nil and math.abs(v)<=1 and r==1)
            cmd[n]=v
        end}
    end,
    running=function()return s.power end,occupied=function()return s.seat end,
    braking=function()return s.brake>0 end,
    forward_speed=function()return s.v end,drive_load=function()return s.load end,
    track_speed=function()if s.fail then error('missing') end return s.l,s.r end,
    cut_force=function()return s.cut end,
    joint=function(n)return assert(s[n],n) end,
    pressed=function(n)
        assert(n=='square')
        local down=s.square
        s.square=false
        return down
    end,
    lever=function(n)
        if n=='pitch' then return s.rakeInput or 0 end
        if n:sub(1,3)=='pf_' then
            assert(not n:find('pf_go'))
            if nativeLever then return nativeLever(n) end
            if not s.grid then error('no plugin') end
            if n=='pf_live' then return 23 end
            if n=='pf_seat' then return 0 end
            return s.grid[tonumber(n:sub(7))]
        end
        return s[n] or 0
    end
}
local function start(hz)
    events,pose={},nil
    dt=1/hz
    s={power=true,seat=true,held=true,lock=true,err=0,cross=0,lift_pin=0,['ball.tilt']=0,
       ['ball.slew']=0,['ball.rake']=0,travel=1,brake=0,v=1,l=1,r=1,load=.48,cut=0,z=0}
    dofile(arg[2])
end
local function tick()
    cmd={}
    if nativeAdvance then
        s.p,s.q=nativeAdvance(s.mode or 0,s.travel,s.steering or 0,s.brake)
        s.tc=nativeLever('pf_d9tc')
        if s.tc==0 then assert(s.p==s.travel and s.q==(s.steering or 0)) end
    end
    s.z=s.z+dt*s.v
    step(dt)
end
local function run(t)
    for i=1,math.floor(t/dt+.5) do tick() end
    return cmd.hoist
end
for _,hz in ipairs({30,60,120})do
    for _,side in ipairs({-1,1})do
        start(hz)
        s.cut,s.load,s.v=1090,.7,.93
        s.grid={-.08,-.08,-.08,0,0,0,0,0,0}
        s.grid[side==1 and 4 or 6]=.3
        s.mode=side==1 and 5 or 6
        assert(run(1)>.15,'missed ridge')
        s.mode,s.cut=0,0
        assert(run(.2)==0)
    end
    if nativeAdvance then
        for _,dir in ipairs({1,-1})do
            for _,side in ipairs({1,-1})do
                start(hz)
                s.held,s.travel,s.v,s.load=false,dir,0,1
                -- Flower Hill: one belt running at 1.78 against a stopped machine.
                s.l,s.r=dir*1.78,-.02*dir
                if side==-1 then s.l,s.r=s.r,s.l end
                run(.15)
                assert(s.tc==0)
                run(.55)
                assert(s.tc==side*55 and not cmd.hoist)
                assert(s.q*dir*side<0 and math.abs(s.p*s.p+s.q*s.q-1)<.00001)
                assert(events[#events]:find(side==1 and 'tc=L' or 'tc=R'))
                s.steering=1
                tick()
                assert(s.q==1 and s.tc==0 and s.p==dir)
                s.steering=0
                run(.35)
                assert(s.tc==0,'responded to residual turn')
                run(.55)
                assert(s.tc==side*55)
                s.brake=1
                tick()
                assert(s.tc==0)
                s.brake=0
                s.held=true
                run(.7)
                assert(s.tc==side*55 and s.held)
                s.v,s.l,s.r=dir,dir,dir
                run(.5)
                assert(s.tc==0)
            end
        end
        for _,case in ipairs({{l=1.8,r=.75},{l=1.7,r=-1},{l=1.8,r=0,fail=true},
            {l=1.8,r=0,load=.1},{l=1.8,r=0,travel=0},{l=1.8,r=0,steering=-1}}) do
            start(hz)
            s.v,s.load=0,1
            for k,v in pairs(case) do s[k]=v end
            run(1)
            assert(s.tc==0,'unexpected single-belt intervention')
        end
        -- Other side from the loaded v3 pass. Check that trimming the right
        -- track preserves the raw steering input seen by blade AUTO.
        start(hz)
        s.v,s.l,s.r,s.load,s.mode=.31,.31,1.06,1,1
        run(.65)
        assert(s.tc<0 and s.q>0 and s.held and events[#events]:find('mode=auto'))
        assert(events[#events]:find('steer=0.00',1,true))
        s.l,s.r=1.06,.31
        run(.12)
        assert(s.tc==0,'switched sides without confirming slip')
        run(.45)
        assert(s.tc>0)
        s.steering,s.travel=1,0
        tick()
        assert(s.tc==0 and s.p==0 and s.q==1,'pivot blocked')
        write('D9 native manual and AUTO single-track relief in both directions passed',hz,'Hz')
        write('D9 native nine-point link and tracked pedal pass-through passed',hz,'Hz')
    else
        -- Test full manual valve combinations in both directions. Use
        -- the direct binding where the script leaves a valve alone.
        local function checkPower()
            local h,t,y,p=cmd.hoist or s.lift,cmd.roll or s.bank,cmd.rotate or s.angle,cmd.rake or s.rakeInput
            local watts=math.rad(7*(1240000*math.abs(h)+1200000*math.abs(y)+620000*math.abs(p))
                +6*560000*math.abs(t))
            assert(watts<=326001)
            return h,t,y,p
        end
        for sign=-1,1,2 do
            start(hz)
            s.held=false
            for mask=0,15 do
                local function axis(n)return math.floor(mask/2^n)%2*sign end
                s.lift,s.bank,s.angle,s.rakeInput=axis(0),axis(1),axis(2),axis(3)
                tick()
                local h,t,y,p=checkPower()
                assert(h*sign>=0 and t*sign>=0 and p*sign>=0 and y*sign>=0)
                if mask==15 then assert(h==sign and t==sign and y==p and y*sign>.5 and y*sign<.55)
                elseif mask==3 then assert(h==sign and t==sign)
                elseif mask==4 then assert(y==sign) end
            end
            s.held,s.lift,s.bank,s.err,s.cross=true,0,0,.5*sign,-.6*sign
            tick()
            local h,t,y,p=checkPower()
            assert(h==sign and t==sign and y==p and y*sign>.5 and y*sign<.55 and s.held)
            assert(pose:find('D9 blade yaw=') and pose:find('flow='))
        end
        -- Hold the one-sided Flower Hill near-stall readings constant.
        start(hz)
        s.v,s.l,s.r,s.err,s.cut,s.load=.14,.14,.14,-.029,773,1
        s.grid={.169,.181,.022,0,0,0,0,0,0}
        local first
        for i=1,hz do
            tick()
            if cmd.hoist>0 and not first then first=i/hz end
        end
        assert(first and first>=.16 and first<=.16+dt)
        assert(events[1]:find("stall=1") and events[1]:find("min=0.022"))
        assert(events[2]:find("relief=0.0[1-9]") and events[2]:find("spin=0"))
        write('D9 one-sided stall first lift (s)',first,hz,'Hz')
        start(hz)
        s.v,s.l,s.r,s.err,s.cut,s.load=1.30,1.30,1.30,-.156,1764,1
        s.grid={.169,.181,-.026,0,0,0,0,0,0}
        assert(run(1)<0 and events[1]:find('relief=0.000'))
        s.v,s.l,s.r=.72,.72,.72
        assert(run(.2)>0,'ignored loss of progress')
        -- Replay the steep uphill trace. The knife was at the lower
        -- stop with grade 1.22 m below it. Do not convert that whole
        -- distance into stored rise as the nose comes over the top.
        start(hz)
        s.lift_pin,s.v,s.l,s.r,s.err,s.load,s.cut=-9.6,.22,1.03,.22,-1.22,1,92
        s.grid={-.301,.1,.15,0,0,0,0,0,0}
        assert(run(.1)<=0)
        assert(run(.3)>.15,'buried blade stayed pinned at lower stop')
        assert(run(3)>.9)
        assert(events[#events]:find('relief=0.200',1,true))
        s.v,s.l,s.r,s.err,s.cut,s.lift_pin=1.05,1.05,1.05,-.32,0,2
        s.grid={.2,.2,.2,0,0,0,0,0,0}
        assert(run(.2)<0,'stale relief after crest')
        assert(run(1)==-1)
        for _,case in ipairs({{}, {travel=-1}, {steering=1}, {brake=1},
                {l=-.5},{l=0,r=0},{load=.5},{fail=true}}) do
            start(hz)
            s.v,s.l,s.r,s.err,s.load=-.22,.65,.1,-1.22,1
            s.grid={-.16,.08,.04,0,0,0,0,0,0}
            for key,value in pairs(case) do s[key]=value end
            local lift=run(.5)
            if next(case) then assert(lift<=0,'false rollback relief')
            else assert(lift>.2,'missed uphill rollback') end
        end
        -- Slow changes in chassis pitch impose a moving height target.
        -- Use the trunnion arc, including 100 ms hydraulic response time.
        start(hz)
        local delayed,moving={},0
        local function knife(a)
            local t=math.rad(a)
            return 4.62*math.sin(t)-.57*math.cos(t)+.57
        end
        for i=1,16*hz do
            s.err=.19*math.sin(i*dt*1.1)-knife(s.lift_pin)
            tick()
            delayed[i]=cmd.hoist
            s.lift_pin=s.lift_pin+(delayed[i-math.floor(.10*hz)] or 0)*7*dt
            if i>2*hz then moving=math.max(moving,math.abs(s.err)) end
        end
        write('D9 moving grade, worst absolute error (m)',moving,hz,'Hz')
        assert(moving<.04)
        start(hz)
        s.v,s.l,s.r,s.load=.56,1.2,1.16,.97
        s.grid={.02,.13,.18,0,0,0,0,0,0}
        assert(run(.3)>0 and events[1]:find('spin=1'),'spin depends on cut force')
        s.steering=.8
        assert(run(.1)==0,'turn did not cancel relief')
        start(hz)
        s.v,s.load,s.cut=.14,1,773
        s.grid={2.730,1.272,.141,0,0,0,0,0,0}
        assert(run(.6)==0 and events[1]:find('spin=1'),'lifted clear blade')
        s.held,s.lean,s.pitch,s.lift_pin=false,51.7,23.7,15.565
        assert(not run(2.2) and not cmd.roll)
        local log=events[#events]
        assert(#events==4 and #log<224 and log:find('mode=manual') and log:find('tracks=1.00,1.00'))
        assert(log:find('lean=51.7') and log:find('min=0.141') and not log:find('rip='))
        assert(log:find('lift=15.6') and log:find('cmd=?',1,true))
        assert(log:find('pitch=23.7',1,true))
        s['ball.rake']=-2
        tick()
        s['ball.rake']=0
        s.pitch=-30
        assert(not run(1.1) and events[#events]:find('pitch=-30.0',1,true))
        assert(pose:find('peak=rake:',1,true) and pose:find('rake=0.00',1,true))
        start(hz)
        s.v,s.load,s.cut,s.fail=.14,1,773,true
        assert(run(.4)>0 and events[1]:find("tracks=?",1,true),'stock fallback')
        s.lift=1
        tick()
        assert(not s.held and not cmd.hoist and events[#events]:find('mode=override'))
        start(hz)
        s.cut,s.v,s.load=150000,.6,.89
        s.l,s.r=1.25,1.25
        assert(run(.1)==0 and run(.35)>.2,'missed two-track slip')
        s.v,s.cut=1,0
        assert(run(.2)>0 and run(2)==0,'failed to recover')
        for _,case in ipairs({{travel=-1},{v=-.2},{steering=.6},{brake=1},
                {cut=0},{cut=0/0},{load=0/0},{v=0/0},{travel=0},{l=0,v=.7},{r=-1,v=.7}}) do
            start(hz)
            s.cut,s.v,s.load=147000,.16,.79
            for k,v in pairs(case) do s[k]=v end
            assert(run(.6)==0,'false relief')
        end
        start(hz)
        s.cut,s.v,s.load=205000,.15,.96
        s.grid={.15,.15,.15,0,0,0,0,0,0}
        assert(run(.6)==0,'clear blade lifted on force alone')
        s.grid[1]=-.1
        assert(run(.6)>0,'buried blade ignored')
        start(hz)
        s.v,s.load,s.cut,s.fail=0,.97,197000,true
        assert(run(.4)>.18,'stuck without belt sensor')
        s.brake=1
        assert(run(.1)==0)
        -- Grade 20 cm below a stalled edge. Keep the requested crossfall,
        -- cap rise, then settle to the original height. 100 ms valve lag.
        local worst=0
        for _,side in ipairs({-1,1})do
            start(hz)
            s.v,s.cut,s.load,s.err=.08,205000,.96,-.20
            local target=side*8
            local q,peak={},0
            for i=1,hz*13 do
                if i==hz*3 then s.v,s.cut=1,0 end
                s.cross=4.376*(math.sin(math.rad(s['ball.tilt']))-math.sin(math.rad(target)))
                tick()
                q[i]=cmd
                local delayed=q[i-math.floor(.1*hz)]
                if delayed then
                    s.err=s.err-.56*delayed.hoist*dt
                    s['ball.tilt']=s['ball.tilt']+6*delayed.roll*dt
                end
                peak=math.max(peak,-s.err)
                if i>hz*12 then worst=math.max(worst,math.abs(s.err)+.5*math.abs(s.cross)) end
            end
            assert(peak>.25 and peak<.43 and worst<.01,peak)
            s['ball.tilt']=side*12.4
            s.cross=-side*.18
            tick()
            assert(cmd.roll==0 and cmd.hoist>0)
            s.cross=-s.cross
            tick()
            assert(cmd.roll*side<0)
        end
        for _,key in ipairs({'bank','lift'})do
            start(hz);s[key]=1;tick()
            assert(not s.held and not cmd.hoist and not cmd.roll)
        end
        start(hz);s.lock=false;s.bank=1;s.err=.1;tick()
        assert(s.held and not cmd.roll and cmd.hoist>0)
        start(hz);s.cross=0/0;tick();assert(not s.held and not cmd.hoist)
        start(hz);s.lift_pin=15.6;s.err=.1;tick();assert(cmd.hoist==0)
        start(hz);s.seat=false;tick();assert(not next(cmd))
        start(hz);s.power=false;tick();assert(not next(cmd))
        -- The square command never changes blade height. Exercise the
        -- full joint travel with 100 ms delayed valves on both sides.
        for sign=-1,1,2 do
            start(hz)
            s.held,s.square=false,true
            s['ball.slew'],s['ball.tilt'],s['ball.rake']=14*sign,12.4*sign,-9*sign
            local q={}
            for i=1,hz*4 do
                tick()
                assert(not cmd.hoist)
                q[i]=cmd
                local c=q[i-math.floor(.10*hz)]
                if c then
                    s['ball.slew']=s['ball.slew']+(c.rotate or 0)*7*dt
                    s['ball.tilt']=s['ball.tilt']+(c.roll or 0)*6*dt
                    s['ball.rake']=s['ball.rake']+(c.rake or 0)*7*dt
                end
            end
            for _,joint in ipairs({'ball.slew','ball.tilt','ball.rake'}) do
                assert(math.abs(s[joint])<.12,s[joint])
            end
            assert(not next(cmd))
        end
        start(hz)
        s.square,s['ball.slew'],s['ball.tilt'],s.cross=true,11,7,-.15
        tick()
        assert(s.held and cmd.roll>0 and cmd.rotate<0)
        s.lock=false
        tick()
        assert(not cmd.roll and cmd.rotate<0,'tilt changed after unlocking')
        s.square=true
        tick()
        assert(not cmd.rotate and s.held)
        for _,key in ipairs({'angle','rakeInput','lift','bank'}) do
            start(hz)
            s.held,s.square,s['ball.slew']=false,true,10
            tick()
            assert(cmd.rotate<0)
            s[key]=1
            tick()
            assert(not next(cmd))
            s[key]=0
            tick()
            assert(not next(cmd))
        end
        write('D9 relief, manual takeover, blade square and delayed grade, worst settled corner error (m)',worst,hz,'Hz')
    end
end
