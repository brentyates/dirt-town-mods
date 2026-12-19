-- Exercise the packaged controller with independently movable and jammed pins.
math.clamp=function(v,a,b)return math.max(a,math.min(b,v))end
local write=print
print=function(v)assert(v:find('B410'))end
local rams={
    raise={'loader_pin',-9,73,18},tilt={'scoop_pin',-121,39,39},
    swing={'tower.swing',-82,82,38},boom_up={'tower.boom_up',-120,3,24},
    reach={'elbow',0,129,38},dig={'wrist',-108,49,59},
    port={'left_pin',0,124,35},starboard={'right_pin',0,124,35}
}
local powered,seated,button,speed=true,true,false,0
local pose,hand,asks,notice,jam
machine={
    running=function()return powered end,occupied=function()return seated end,
    pressed=function(name)assert(name=='stow')return button end,
    toast=function(msg)notice=msg end,
    speed=function()return speed end,
    ram=function(name)
        assert(rams[name])
        return {ask=function(_,share,pump)
            assert(asks[name]==nil and math.abs(share)<=1 and pump==1)
            asks[name]=share
        end}
    end,
    joint=function(name)return assert(pose[name])end,
    lever=function(name)return hand[name] or 0 end
}

for _,hz in ipairs({30,60,120}) do
    local dt=1/hz
    local function reset()
        pose={}
        for _,v in pairs(rams) do pose[v[1]]=0 end
        speed,notice,button,jam=0,'',false,nil
        dofile(arg[1])
    end
    local function run(seconds,inputs)
        hand=inputs or {}
        for _=1,math.floor(seconds*hz+.5) do
            asks={}
            step(dt)
            button=false
            for key,r in pairs(rams) do
                local v=assert(asks[key])
                if jam~=key then
                    local p=pose[r[1]]+v*dt*r[4]
                    assert(p>=r[2]-.001 and p<=r[3]+.001,key)
                    pose[r[1]]=p
                end
            end
        end
    end
    local function fold()
        button=true
        run(12.5)
        assert(notice:find('folded'),notice)
        for _,key in ipairs({'wrist','tower.swing','tower.boom_up','elbow'}) do
            assert(math.abs(pose[key])<.56,key)
        end
    end
    reset()
    run(.5,{curl=1})
    run(.35)
    local a=pose.scoop_pin
    run(5,{lift=1})
    assert(pose.loader_pin>72.9 and math.abs(pose.loader_pin+pose.scoop_pin-a)<.3)
    run(3,{curl=-1})
    assert(pose.scoop_pin<-120.9)
    run(1,{curl=1})
    assert(pose.scoop_pin>-83)
    reset()
    speed=-2
    run(1,{legs=-1})
    assert(pose.left_pin==0 and pose.right_pin==0)
    speed=0
    jam='port'
    run(1,{legs=-1})
    assert(pose.left_pin==0 and pose.right_pin>34)
    jam=nil
    run(4,{legs=-1})
    assert(pose.left_pin>123.9 and pose.right_pin>123.9)
    run(7,{boom=-1,slew=1,bucket=-1})
    assert(pose['tower.boom_up']<-119 and pose.elbow>96 and pose.wrist<-107.9)
    run(2,{dipper=-1,bucket=1})
    assert(pose.elbow>128 and pose.wrist>9)
    run(2,{dipper=1})
    assert(pose.elbow>96.9 and pose.elbow<97.1)
    fold()
    assert(pose.left_pin>123 and pose.right_pin>123)
    run(4,{legs=1})
    assert(pose.left_pin<.1 and pose.right_pin<.1)
    reset()
    jam='reach'
    run(3,{boom=-1})
    assert(pose['tower.boom_up']>=-23.001)
    jam=nil
    run(2,{boom=-1})
    button=true
    run(.25)
    run(.25,{boom=-1,slew=-1})
    assert(asks.boom_up<0 and asks.swing<0)
    jam='boom_up'
    button=true
    run(13)
    assert(notice:find('stopped') and asks.boom_up==0)
    jam=nil
    for _,failure in ipairs({'engine','seat','speed','joint'}) do
        reset()
        powered,seated=failure~='engine',failure~='seat'
        if failure=='speed' then speed=0/0 end
        if failure=='joint' then pose.wrist=0/0 jam='dig' end
        run(.1,{lift=1,boom=1,legs=-1,curl=1,slew=-1})
        for _,v in pairs(asks) do assert(v==0)end
    end
    powered,seated=true,true
    write('B410 parallel lift, dig, blocked stick, legs, fold and takeover passed',hz,'Hz')
end
