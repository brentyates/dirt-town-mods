-- Closed-loop tests with ideal rate-limited hydraulics. No simulated soil.
local script=arg[1]
local write=print
print=function() end
math.clamp=function(x,a,b) return math.max(a,math.min(b,x)) end
local rates={boom=8,cast=2.25,clear=1.65}
for i=1,4 do rates["feed"..i]=2.45 rates["rise"..i]=2.45 end
for _,hz in ipairs({30,60,120}) do
    local dt=1/hz
    local j,ask,key,freeze={},{},{dig=1,lift=0,travel=0},{}
    local seated,running,speed,load=true,true,0,0
    for k in pairs(rates) do j[k]=0 end
    machine={
        ram=function(n)
            local k=n=="hoist" and "boom" or n:match("^(.-)_ram$")
            assert(rates[k],n)
            return {ask=function(_,v,p)
                assert(p==1 and ask[k]==nil and math.abs(v)<=1,k)
                ask[k]=v
            end}
        end,
        joint=function(k) return j[k] end,
        occupied=function() return seated end, running=function() return running end,
        forward_speed=function() return speed end, drive_load=function() return load end,
        braking=function() return false end, lever=function(k)return assert(key[k]) end,
        release=function(k)key[k]=0 end, pressed=function(k)return key[k]==1 end,
        toast=function(msg) assert(msg:find("T320")) end
    }
    dofile(script)
    local bottom,top,casts,prev=0,0,0,0
    local function tick()
        ask={}
        step(dt)
        for k,r in pairs(rates) do
            local cmd=assert(ask[k],k)
            if not freeze[k] then j[k]=j[k]+cmd*r*dt end
        end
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
    assert(bottom>hz*.75 and top>hz*.75 and casts>=3)
    assert(math.abs(depth()-1)<.01)
    adjust("lower",10)
    run(10)
    assert(math.abs(depth()-3)<.01)
    dofile(script)
    run(.2)
    adjust("higher",12)
    run(9)
    assert(math.abs(depth()-.25)<.01)
    key.travel,load=1,.95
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
    write('T320 cutter circuits, sweep, depth, restart, takeover, relief and blocked tools passed',hz)
end
