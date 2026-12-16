-- Compare the released controller against its predecessor. Both machines
-- see the same grade error signal. The forward kinematics are independent.
math.clamp=function(v,l,h)return math.max(l,math.min(h,v))end
local ps=arg[1]=='PS14'
local sign=ps and -1 or 1
local held,locked,err,cross,hand,valve,q,failed
local hold={
    engaged=function()return held end,let_go=function()held=false end,
    error=function()if failed=='height' then error('missing reference') end return err end,
    locked=function()return locked end,
    cross_error=function()if failed=='cross' then error('cross unavailable') end return cross end
}
machine={
    grade=function()return hold end,
    ram=function(id)return {ask=function(_,v,rate)
        assert(math.abs(v)<=1 and rate==1)
        if id=='raise' or id=='height' then assert(valve==nil);valve=v end
    end}end,
    lever=function(id)if id=='lift' then return hand end return 0 end,
    joint=function(id)if id=='elevation' or id=='ball.elevation' then return q end return 0 end,
    occupied=function()return false end
}
local function height()
    local t=math.rad(q)
    if ps then
        local a=math.atan(.14*math.cos(t)-2.374*math.sin(t)-.14,2.374*math.cos(t)+.14*math.sin(t)+5.626)
        return .985-.505*math.cos(a+t)-4.37*math.sin(a+t)
    end
    return 1.04-.90*math.cos(t)+2.675*math.sin(t)
end
local function tick(dt)
    valve=nil
    step(dt)
    return (valve or 0)*sign
end
local function init()
    held,locked,err,cross,hand,q,failed=false,false,0,0,0,ps and 6.5 or 0,nil
    tick(1/60)
    held=true
end
local function run(hz,slope,delay)
    init()
    local h=height()
    local queued,peak,total,settled,rate={},0,0,0,0
    local count=math.floor(hz*delay+.5)
    local dt=1/hz
    for i=1,hz*8 do
        -- One uphill section, one downhill section and a return to level.
        local t=i*dt
        local demand=h+slope*math.max(0,math.min(t,4-t))
        err=demand-height()
        if t<=4 then
            total=total+math.abs(err)*dt
            peak=math.max(peak,math.abs(err))
        elseif t>7 then settled=math.max(settled,math.abs(err)) end
        queued[i]=tick(dt)
        assert(held)
        rate=queued[i-count] or 0
        q=q+sign*rate*(ps and 6 or 5)*dt
        assert(q>(ps and -1.86 or -7.5) and q<(ps and 13.04 or 7.6))
    end
    return total/4,peak,settled
end
local function suite(file)
    dofile(file)
    local samples={}
    local total,peak,settled=0,0,0
    for _,hz in ipairs({30,60,120})do
        for _,slope in ipairs({-.09,-.06,-.03,.03,.06,.09})do
            for _,delay in ipairs({0,.05,.1})do
                local avg,p,s=run(hz,slope,delay)
                samples[#samples+1]=avg
                total=total+avg;peak=math.max(peak,p);settled=math.max(settled,s)
            end
        end
    end
    print(string.format('%s %s %d runs. Mean moving error %.2f mm, peak %.2f mm, final-second worst %.2f mm',
        arg[1],file,#samples,1000*total/#samples,1000*peak,1000*settled))
    assert(settled<=.0031)
    return samples
end
local baseline=suite(arg[2])
local current=suite(arg[3])
for i,v in ipairs(current) do assert(v<baseline[i],i) end
local function neutral()
    assert(tick(1/60)==0 and not held)
end
for _,issue in ipairs({'height','nil','infinite','nan','bad'})do
    init()
    failed=issue
    err=({infinite=math.huge,nan=0/0,bad='oops'})[issue]
    neutral()
    if not ps then
        init();locked=true;err=.03
        failed=issue=='height' and 'cross' or issue
        cross=({infinite=math.huge,nan=0/0,bad='oops'})[issue]
        neutral()
    end
end
for _,direction in ipairs({-1,1})do
    init()
    err=.015*direction
    local initial=tick(1/60)
    for i=1,30 do tick(1/60) end
    assert(math.abs(tick(1/60))>math.abs(initial))
    err=-err
    assert(tick(1/60)==-initial)
    hand=.5
    tick(1/60);assert(not held)
    hand=0;held=true
    assert(tick(1/60)==-initial)
    err=0;assert(tick(1/60)==0)
end
print(arg[1],'all profiles improved, invalid readings, reversal, deadband and manual handoff passed')

-- Restrict actual motion downstream of the valve. The simulated pump gives
-- the lift no flow for 0.5 s, then limited flow, then full authority again.
local worstRecovery=0
for _,hz in ipairs({30,60,120}) do
    for _,direction in ipairs({-1,1}) do
        init()
        local start=height()
        local dt=1/hz
        for i=1,5*hz do
            local t=i*dt
            local target=start+direction*(t<=2 and .06 or -.04)
            local flow=t<=.5 and 0 or (t<=2.5 and .25 or 1)
            err=target-height()
            local demand=tick(dt)
            assert(held and math.abs(demand)<=1 and demand*err>=0)
            q=q+sign*demand*(ps and 6 or 5)*flow*dt
            if flow==0 then assert(height()==start) end
            if t==2 then assert(math.abs(height()-target)<.035) end
            if t>=4.5 then worstRecovery=math.max(worstRecovery,math.abs(height()-target)) end
        end
    end
end
assert(worstRecovery<=.0031)
print(arg[1], 'flow interruption, limited lift and reversal, worst recovered error (m)',worstRecovery)
