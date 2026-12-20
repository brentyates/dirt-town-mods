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
    lever=function(name)
        if name=="pf_hreg" then
            if state.noPlugin then error("Unknown control") end
            if state.inRange then return state.fifth>.60 and 33 or 32 end
            return state.near and 31 or 30
        end
        if name=="pf_link" then return state.link or 0 end
        if name=="pf_lock" then
            assert(state.fifth>.60 and state.inRange and not state.link)
            state.link=state.towOnly and 1 or 2
            return 1
        end
        if name=="pf_free" then
            assert(state.link and state.outlet<.005 and math.abs(state.speed)<.18)
            state.link=nil
            return 0
        end
        if name=="pf_park" then state.park=true return 0 end
        if name=="pf_hraw" then return state.travel end
        if name=="pf_harm" then state.armed=true return 0 end
        if name=="pf_slow" then state.slow=true return 0 end
        if name=="pf_halt" then state.brake=true return 0 end
        return assert(state[name])
    end,
    body=function(name)
        assert(name=="saddle")
        return {contacts=function()return state.contacts or {} end}
    end,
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
            state.armed,state.brake=false,false
            ask={}
            step(1/hz)
            state.press=nil
            state.fifth=state.fifth+ask.hoist*.38/hz
            state.outlet=state.outlet+ask.gate*.58/hz
            assert(state.fifth>=0 and state.fifth<=.920001)
            assert(state.outlet>=0 and state.outlet<=1.860001)
        end
    end
    local function tap(name)
        state.press=name
        drive(0,0,2)
    end
    tap('spread')
    assert(not state.message)
    tap('more')
    assert(not state.message)
    drive(0,1,1)
    assert(state.outlet==0)
    for _,key in ipairs({'seat','power'}) do
        state[key]=false
        drive(1,0,1)
        assert(state.fifth==0)
        state[key]=true
    end
    -- Raising a bare saddle must never enable any auxiliary function.
    state.fifth=.92
    tap('spread')
    tap('more')
    drive(0,1,1)
    assert(state.outlet==0 and not state.message)
    state.fifth=0
    state.speed=-1
    state.near=true
    state.travel=-1
    drive(1,0,.1)
    drive(0,0,1)
    assert(state.armed and state.slow and state.fifth==0)
    state.inRange=true
    drive(0,0,.2)
    assert(state.brake and state.fifth==0)
    state.speed=0
    drive(0,0,2)
    assert(state.link==2 and state.park)
    state.travel=1
    state.inRange=false
    drive(0,0,1)
    assert(state.link==2 and state.fifth>.915 and state.message:find("Locked"))
    state.travel=0
    drive(0,0,.1)
    assert(not state.brake)
    state.speed=4.2
    drive(-1,1,1)
    assert(state.fifth>.915 and state.outlet==0)
    state.speed=2
    drive(0,1,5)
    assert(state.outlet>1.859)
    state.speed=0
    drive(-1,0,1)
    assert(state.fifth>.915 and state.outlet<1.30)
    -- Moving cancels the queued lower even after retraction.
    state.speed=-5
    drive(0,-1,5)
    assert(state.outlet<.001)
    state.speed=0
    tap('spread')
    assert(state.message:find("ON") and math.abs(state.outlet-.36)<.001)
    state.speed=1
    drive(0,0,3)
    assert(math.abs(state.outlet-1.08)<.001)
    tap('more')
    assert(math.abs(state.outlet-1.12)<.001)
    tap('less')
    assert(math.abs(state.outlet-1.08)<.001)
    state.speed=2
    drive(0,0,2)
    assert(math.abs(state.outlet-1.22)<.001)
    state.travel=-1
    drive(0,0,2)
    assert(math.abs(state.outlet-.36)<.001)
    state.travel=0
    state.speed=-1
    drive(0,0,2)
    assert(math.abs(state.outlet-.36)<.001)
    state.speed=1
    drive(0,0,3)
    assert(math.abs(state.outlet-1.08)<.001)
    state.speed=0
    drive(0,0,2)
    assert(math.abs(state.outlet-.36)<.001)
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
    assert(state.link==2) -- stayed hitched with no geometric signal
    state.link=nil
    -- Receiver lost mid-dump. Retraction takes priority over a held key.
    state.inRange=false
    drive(0,1,3)
    tap('spread')
    assert(state.outlet<.005 and state.message:find("released"))
    drive(-1,0,.1)
    drive(0,0,3)
    assert(state.fifth<.005)
    drive(1,0,.1)
    state.seat=false
    drive(0,0,1)
    state.seat=true
    drive(0,0,3)
    assert(state.fifth<.05)
    state.inRange=true
    drive(1,0,.1)
    drive(0,0,3)
    drive(0,1,5)
    drive(-1,0,.1)
    drive(0,0,6)
    assert(state.outlet<.005)
    assert(state.fifth<.005)
    state.inRange=false
    drive(1,0,.1)
    drive(0,0,.3)
    drive(-1,0,.1)
    state.inRange=true
    drive(0,0,3)
    assert(state.fifth<.005 and not state.armed)
    state.near=false
    state.inRange=false
    drive(1,0,4)
    assert(state.fifth>.91)
    drive(0,1,1)
    tap('spread')
    assert(state.outlet<.005)
    state.inRange=true
    state.towOnly=true
    drive(1,0,.1)
    drive(0,1,3)
    assert(state.link==1 and state.outlet<.005)
    tap("spread")
    assert(state.outlet<.005)
    drive(-1,0,.1)
    drive(0,0,3)
    assert(not state.link and state.fifth<.005)
    state.noPlugin=true
    state.fifth=.92
    state.contacts={{body="saddle",machine="other_trailer",other_body="chassis"}}
    drive(0,1,1)
    assert(state.outlet<.005)
    state.contacts[1].machine="delivered_sc_b16"
    drive(0,1,1)
    assert(state.outlet>.42)
end
write('C600 saddle and gate sequence passed at 30, 60 and 120 Hz')
