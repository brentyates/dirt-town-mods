math.clamp=function(v,a,b)return math.min(b,math.max(a,v))end
local state,ask
local write=print
print=function(v)assert(v:find('saddle='))end
machine={
    ram=function(name)
        return {ask=function(_,v,k)
            assert(ask[name]==nil and math.abs(v)<=1 and k==1)
            ask[name]=v
        end}
    end,
    lever=function(name)return assert(state[name])end,
    joint=function(name)return assert(state[name])end,
    occupied=function()return state.seat end,
    running=function()return state.power end,
    speed=function()return math.abs(state.speed) end,
    forward_speed=function()return state.speed end,
    pressed=function(name)return state.press==name end,
    toast=function(msg)state.message=msg end
}
for _,hz in ipairs({30,60,120}) do
    state={fifth=0,outlet=0,seat=true,power=true,speed=0,travel=0}
    dofile(arg[1])
    local function drive(lift,door,seconds)
        state.lift,state.door=lift,door
        for i=1,hz*seconds do
            ask={}
            step(1/hz)
            state.press=nil
            state.fifth=state.fifth+ask.hoist*.38/hz
            state.outlet=state.outlet+ask.gate*.58/hz
            assert(state.fifth>=0 and state.fifth<=.680001)
            assert(state.outlet>=0 and state.outlet<=1.860001)
        end
    end
    local function tap(name)
        state.press=name
        drive(0,0,2)
    end
    tap('spread')
    assert(state.message:find("Raise"))
    drive(0,1,1)
    assert(state.outlet==0)
    for _,key in ipairs({'seat','power'}) do
        state[key]=false
        drive(1,0,1)
        assert(state.fifth==0)
        state[key]=true
    end
    state.speed=-1
    drive(1,0,1)
    assert(state.fifth==0)
    state.speed=0
    drive(0,0,1)
    assert(state.fifth==0)
    drive(1,0,.1)
    drive(0,0,3)
    assert(state.fifth>.679)
    state.speed=4.2
    drive(-1,1,1)
    assert(state.fifth>.679 and state.outlet==0)
    state.speed=2
    drive(0,1,5)
    assert(state.outlet>1.859)
    state.speed=0
    drive(-1,0,1)
    assert(state.fifth>.679 and state.outlet<1.30)
    -- Moving cancels the queued lower even after retraction.
    state.speed=-5
    drive(0,-1,5)
    assert(state.outlet<.001)
    state.speed=0
    tap('spread')
    assert(state.message:find("ON") and math.abs(state.outlet-.42)<.001)
    state.speed=1
    drive(0,0,3)
    assert(math.abs(state.outlet-1.14)<.001)
    tap('more')
    assert(math.abs(state.outlet-1.18)<.001)
    tap('less')
    assert(math.abs(state.outlet-1.14)<.001)
    state.speed=2
    drive(0,0,2)
    assert(math.abs(state.outlet-1.28)<.001)
    state.travel=-1
    drive(0,0,2)
    assert(math.abs(state.outlet-.42)<.001)
    state.travel=0
    state.speed=-1
    drive(0,0,2)
    assert(math.abs(state.outlet-.42)<.001)
    state.speed=1
    drive(0,0,3)
    assert(math.abs(state.outlet-1.14)<.001)
    state.speed=0
    drive(0,0,2)
    assert(math.abs(state.outlet-.42)<.001)
    tap('spread')
    assert(state.outlet<.005 and state.message:find("OFF"))
    tap('spread')
    drive(0,1,1)
    assert(state.message:find("OFF") and state.outlet>.65)
    local start=state.outlet
    drive(0,0,1)
    assert(state.outlet==start)
    drive(0,1,.2)
    assert(state.outlet>start and state.outlet-start<.03)
    drive(0,-1,3)
    drive(-1,0,.1)
    drive(0,0,3)
    assert(state.fifth<.001)
    drive(1,0,.1)
    state.seat=false
    drive(0,0,1)
    state.seat=true
    drive(0,0,3)
    assert(state.fifth<.05)
    drive(1,0,3)
    drive(0,1,5)
    drive(-1,0,.1)
    drive(0,0,6)
    assert(state.outlet<.005)
    assert(state.fifth<.001)
end
write('C600 saddle and gate sequence passed at 30, 60 and 120 Hz')
