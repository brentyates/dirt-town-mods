math.clamp=function(v,a,b)return math.min(b,math.max(a,v))end
local state,command
machine={
    lever=function(key)
        if key=="travel" then return state.speed<0 and -1 or 1 end
        if state.absent then error("no plugin") end
        if key=="pf_hand" then return state.hand end
        if key=="pf_b16g" then return state.b16 and state.angle or -100 end
        local level=tonumber(key:match("^pf_ga(%d%d)$"))
        assert(level and level>=0 and level<=40 and state.b16 and state.towed and state.hand==0)
        command=(level-20)*.05
        return level
    end,
    occupied=function()return state.seat end,
    running=function()return state.power end,
    towing=function()return state.towed end,
    speed=function()return math.abs(state.speed) end,
    forward_speed=function()return state.speed end,
    pressed=function(name)return state.press==name end,
    toast=function(msg)state.message=msg end
}
for _,hz in ipairs({30,60,120}) do
    state={seat=true,power=true,speed=1,angle=0,hand=0}
    dofile(arg[1])
    local function run(press,seconds)
        state.press=press
        for i=1,math.max(1,math.floor(hz*(seconds or 0))) do
            local flow=state.hand~=0 and state.hand or command or 0
            if state.towed and state.b16 then state.angle=math.clamp(state.angle+flow*10/hz,0,18) end
            command=nil
            step(1/hz)
            state.press=nil
        end
        return state.angle
    end
    run('spread')
    assert(not command)
    state.towed=true
    run('spread')
    assert(not command)
    state.b16=true
    state.absent=true
    run('spread')
    assert(not command)
    state.absent=false
    assert(math.abs(run('spread',2)-5.28)<.15)
    local low=run('less',1)
    assert(low<5 and run('more',1)>low+.28)
    state.speed=2
    assert(run(nil,1.6)>6.8)
    state.speed=0
    assert(run(nil,1.5)<.1)
    state.speed=-1
    assert(run(nil,1)<.1)
    state.speed=1
    assert(run(nil,2)>5)
    state.speed=5
    assert(run(nil,1)<.1)
    state.speed=1
    run(nil,1.5)
    state.hand=1
    assert(run(nil,2)==18 and not command)
    state.hand=0
    assert(run(nil,.8)==18 and not command)
    state.hand=-1
    assert(run(nil,2)==0)
    state.hand=0
    for _,flag in ipairs({'seat','power','towed','b16'}) do
        run('spread',1)
        state[flag]=false
        run(nil,.1)
        state[flag]=true
        run(nil,.2)
        assert(not command)
    end
    run('spread',1)
    run('connect')
    assert(not command)
    run('spread',1)
    assert(run('spread',2)<.1)
    print('Native hitch, manual priority, B16 metering and cancellation passed',hz)
end
