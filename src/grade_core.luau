-- Shared by PS14 and G14. Each machine maps positive effort to a rising edge.
-- This state belongs to this vehicle only and lasts for one AUTO engagement.
local previousError, persistence = nil, 0
local function forgetGrade()
    previousError, persistence = nil, 0
end

local function usable(v)
    return type(v) == "number" and v == v and math.abs(v) < 10000
end

local function readGrade(hold, locked)
    local e = hold:error()
    local cross = 0
    if locked then cross = hold:cross_error() end
    return e, cross
end

-- Height is target minus actual at the centre. Native cross error has
-- the opposite convention: actual minus target rise over the full width.
-- Each result is positive when that end needs to lift.
local function gradeEnds(height, cross)
    return height - .5*cross, height + .5*cross
end

-- Track motion of the design line relative to the supports. Callers
-- subtract the implement's own travel before filtering. A new stick,
-- a jump in the survey or a missed tick discards the old trend.
local function gradeVelocity(previous,change,dt,limit,lag)
    if not usable(dt) or dt<=0 or dt>.12 or not usable(change) or math.abs(change)>=limit*dt then
        return 0
    end
    return previous+dt/(lag+dt)*(change/dt-previous)
end

local function gradeDemand(hold, locked, dt, gain)
    local ok, e, cross = pcall(readGrade, hold, locked)
    if not ok or not usable(e) or not usable(cross) then
        forgetGrade()
        hold:let_go()
        return nil
    end
    if math.abs(e) <= .003 then
        forgetGrade()
        return 0, e, cross
    end

    -- Ease in a small correction for sustained lag. Back off when closing
    -- on the target. Never accumulate a position demand against a travel stop.
    if previousError and e*previousError > 0 and usable(dt) and dt > 0 and dt <= .12
        and math.abs(e-previousError) < .04 and math.abs(e)*gain < 1 then
        local closing = (math.abs(previousError)-math.abs(e))/dt
        persistence = math.clamp(persistence + dt*(closing > .008 and -8 or 4), 0, 1)
    else
        persistence = 0
    end
    previousError = e
    local effort = gain * e
    local extra = math.clamp(effort * .5, -.10, .10)
    return math.clamp(effort + persistence*extra, -1, 1), e, cross
end

-- Each height belongs to the reported body position. A pivot's authored
-- location is not a terrain probe. Keep a short trail when backing up a
-- pass so a retraced line has measured soil in front of the tool.
local trail, slot, time = {}, 0, 0
local previousX, previousZ, base, gradient, traction, filteredSpeed
local surface,trend
local function resetRoad()
    if slot~=0 then trail,slot={},0 end
    previousX,previousZ,base,gradient,traction,filteredSpeed=nil,nil,nil,nil,0,nil
    surface,trend=nil,nil
    time=0
end
resetRoad()

-- Preserve the reverse survey through the stop before a forward pass.
local function brakeRoad(dt)
    base,gradient,surface,trend,traction,filteredSpeed=nil,nil,nil,nil,0,nil
    time=time+dt
end

-- Optional local fleet plugin. The selector is a stock Dirt Town control.
-- Missing extension names raise on a stock launch. Probe at most once a
-- second in that case and keep the normal travel and terrain paths intact.
local retry,linked,foot,lastRange=0,false,nil,nil
local function fleetInput(dt,grader)
    linked,foot=false,nil
    if not usable(dt) or dt<=0 or dt>.12 then return end
    retry=math.max(0,retry-dt)
    if retry>0 or not machine.occupied() or not machine.running() then return end
    if machine.is_copy and machine.is_copy() then return end
    local available,live=pcall(machine.lever,"pf_live")
    if not available then retry=1 return end
    linked=live==23
    if machine.lever("pf_seat")~=23 then return end
    local share=machine.lever("speed")
    local raw=machine.lever("pf_foot")
    if not usable(share) or not usable(raw) or math.abs(raw)>1 then return end
    foot=raw
    local range=math.abs(share-.10)<.005 and 1 or math.abs(share-.20)<.005 and 2
        or math.abs(share-1)<.005 and 3 or nil
    if not range then return end
    if lastRange~=range and type(machine.toast)=="function" then
        pcall(machine.toast,range==1 and "1   Crawl   4 km/h" or range==2 and "2   Work   8 km/h" or "3   Travel")
    end
    lastRange=range
    if range==3 or raw<=0 or machine.braking()~=false then return end
    local v=machine.forward_speed()
    if not usable(v) or v<0 then return end
    -- Keep full pull below the approach band. Never create throttle,
    -- engage a brake, latch cruise or reduce the reversing input.
    local target=range*4/3.6
    local cap=math.clamp((target-v)/.32,0,1)
    if cap<raw then machine.lever(string.format("pf_go%02d",math.floor(cap*20+.5))) end
    if grader then
        -- A full steering key builds over roughly 0.15 s. Only send
        -- this after the speed cap so older plugins retain the limiter.
        local increment=math.clamp(math.floor(480*dt+.5),1,50)
        machine.lever(string.format("pf_sw%02d",increment))
    end
end

local function travelInput()
    if foot~=nil then return foot end
    return machine.lever("travel")
end

local function median(a,b,c)
    return math.max(math.min(a,b),math.min(math.max(a,b),c))
end

-- The plugin returns current clearance and the soil deltas one metre
-- forward and back at each of the three stations. Positive = needs fill.
local function profile(hold,err)
    if not linked then return end
    local cross=hold:cross_error()
    if not usable(cross) or math.abs(cross)>3 then return end
    local samples={}
    for i=1,9 do
        local value=machine.lever("pf_map"..i)
        if not usable(value) or math.abs(value)>3 then return end
        samples[i]=value
    end
    local l,r=gradeEnds(err,cross)
    local left,middle,right=l+samples[1],err+samples[2],r+samples[3]
    local band=median(left,middle,right)
    local result={gap=band,clearance=math.min(samples[1],samples[2],samples[3]),
        left=left,right=right}
    if gradient then
        result.frontL=left+gradient-samples[4]
        result.frontR=right+gradient-samples[6]
        result.front=median(result.frontL,middle+gradient-samples[5],result.frontR)
        result.rear=median(left-gradient-samples[7],middle-gradient-samples[8],right-gradient-samples[9])
    end
    return result
end

local function soil(body,p)
    local h=body:height()
    if usable(h) and h~=p.y and math.abs(h)<5 then return p.y-h end
end

-- Positive gap means the design is above the soil. Fit the design along
-- travel separately from the terrain, rejecting turns and offset changes.
local function preview(tool,scout,x,y,z,heading,v)
    local fx,fz=heading.x,heading.z
    local span=math.sqrt(fx*fx+fz*fz)
    if not usable(span) or span<.65 or span>1.01 or not usable(y) then return end
    fx,fz=fx/span,fz/span
    local p=tool:position()
    if previousX and (x-previousX)^2+(z-previousZ)^2>4 then resetRoad() end
    previousX,previousZ=x,z
    if v<-.05 then
        surface,trend=nil,nil
        base,gradient=nil,nil
        local last=trail[slot]
        local ground=soil(tool,p)
        if ground and (not last or time-last.t>=24 or (last.x-p.x)^2+(last.z-p.z)^2>=.01) then
            slot=slot%160+1
            trail[slot]={x=p.x,z=p.z,y=ground,t=time}
        end
        return
    end
    if v<=.05 then surface,trend=nil,nil return end
    if base then
        local dx,dz=x-base.x,z-base.z
        local run=dx*fx+dz*fz
        if math.abs(dx*fz-dz*fx)>.12 or run<-.05 or math.abs(y-base.y)>.5*math.abs(run)+.03 then
            base,gradient,surface,trend=nil,nil,nil,nil
        elseif run>=.42 then
            gradient=math.clamp((y-base.y)/run,-.5,.5)
            base=nil
        end
    end
    if not base then base={x=x,y=y,z=z} end
    if not gradient then return end
    local range=math.clamp(v*.65,.45,2.8)
    local best,forecast,distance
    local function consider(q,ground)
        if not ground then return end
        local dx,dz=q.x-x,q.z-z
        local ahead=dx*fx+dz*fz
        local side=math.abs(dx*fz-dz*fx)
        if ahead<.20 or ahead>3.2 or side>.28 then return end
        local gap=y+gradient*ahead-ground
        local score=math.abs(ahead-range)+side
        if usable(gap) and math.abs(gap)<1.5 and (not best or score<best) then
            best,forecast,distance=score,gap,ahead
        end
    end
    local q=scout:position()
    consider(q,soil(scout,q))
    for _,sample in ipairs(trail) do
        if time-sample.t<24 then consider(sample,sample.y) end
    end
    -- On a first pass there may be no forward reading. Extrapolate a
    -- growing departure from the survey over a short distance. A step,
    -- an isolated reading or a nearly level surface gives no forecast.
    local ground=soil(tool,p)
    if ground then
        local along=(p.x-x)*fx+(p.z-z)*fz
        local gap=y+gradient*along-ground
        if surface then
            local dx,dz=p.x-surface.x,p.z-surface.z
            local run=dx*fx+dz*fz
            local change=gap-surface.gap
            if run<-.02 or math.abs(dx*fz-dz*fx)>.08 or math.abs(change)>.15 then
                surface,trend=nil,nil
            elseif run>=.20 then
                trend=math.clamp(change/run,-.35,.35)
                surface=nil
            end
        end
        if not surface then surface={x=p.x,z=p.z,gap=gap} end
        if not forecast and trend and math.abs(gap)>.045 and gap*trend>0
            and math.abs(trend)>.05 and math.abs(gap)<1 then
            local reach=math.min(v*.35,.55)
            return gap+math.clamp(trend*reach,-.09,.09),reach,true
        end
    else
        surface,trend=nil,nil
    end
    return forecast,distance,false
end

-- Contact rows may expose a magnitude or a vector. A sideways rub
-- on a wing should not count as vertical support or cutting resistance.
local function groundLoad(force,u,f)
    local kind=type(force)
    if kind=="table" or kind=="userdata" or kind=="vector" then
        local x,y,z=force.x,force.y,force.z
        if type(x)~="number" or type(y)~="number" or type(z)~="number" then return 0 end
        local support=x*u.x+y*u.y+z*u.z
        local drag=x*f.x+y*f.y+z*f.z
        force=math.sqrt(support*support+drag*drag)
    end
    return type(force)=="number" and force>0 and force<1e8 and force or 0
end

-- Only a loaded ground contact near the physical lip identifies a side.
-- Project onto local +X (left). Ignore impacts on the floor, frame or wood.
local function edgeHits(tool,name,x,y,z,u,f,half)
    local ax,ay,az=u.y*f.z-u.z*f.y,u.z*f.x-u.x*f.z,u.x*f.y-u.y*f.x
    local left,right=0,0
    for _,hit in ipairs(tool:contacts()) do
        if hit.body==name and hit.against=="ground" and not hit.machine and hit.at then
            local dx,dy,dz=hit.at.x-x,hit.at.y-y,hit.at.z-z
            local across=dx*ax+dy*ay+dz*az
            if math.abs(across)<=half+.08 and math.abs(dx*f.x+dy*f.y+dz*f.z)<.23
                and math.abs(dx*u.x+dy*u.y+dz*u.z)<.20 then
                local load=groundLoad(hit.force,u,f)
                if across>half*.45 then left=math.max(left,load)
                elseif across< -half*.45 then right=math.max(right,load) end
            end
        end
    end
    return left,right
end

-- Falling ground speed under high drive demand with the tool loaded
-- indicates lost progress. This does not measure individual tyre slip.
local function road(hold,dt,name,scoutName,half,up,forward,err,v,pedal,force)
    if not usable(dt) or dt<=0 or dt>.12 or not usable(v) then resetRoad() return end
    time=time+dt
    local tool=machine.body(name)
    local p,u,f=tool:position(),tool:up(),tool:forward()
    local x,y,z=p.x+up*u.x+forward*f.x,p.y+up*u.y+forward*f.y,p.z+up*u.z+forward*f.z
    local ok,l,r=pcall(edgeHits,tool,name,x,y,z,u,f,half)
    if not ok then l,r=0,0 end
    local sensor=machine.body(scoutName)
    local ahead,distance,inferred=preview(tool,sensor,x,y+err,z,sensor:forward(),v)
    local valid,grid=pcall(profile,hold,err)
    if not valid then grid=nil end
    if grid and grid.front and v>.05 then
        ahead,distance,inferred=grid.front,1,false
    end
    local read,drive=pcall(machine.drive_load)
    -- Keep a short speed history only during a loaded push. Repeated
    -- readings between wheel updates should not erase a falling trend.
    local loaded=pedal>=.70 and v>=0 and v<1.65 and force>=15000 and read
        and usable(drive) and drive>=.86 and drive<=1.01
    filteredSpeed=loaded and (v+((filteredSpeed or v)-v)*.07/(.07+dt)) or nil
    if loaded and (filteredSpeed-v>.022 or v<.45) then
        traction=math.min(.25,traction+dt)
    else
        traction=math.max(0,traction-2*dt)
    end
    return {grid=grid,ahead=ahead,distance=distance,inferred=inferred,left=l,right=r,speed=v,pedal=pedal,
        strain=traction>=.10 and pedal>=.70 and v>=0 and force>=15000}
end

-- Inhibit descent immediately. Each machine still times its own rescue.
-- A loaded outside tip takes precedence over an otherwise clear edge.
local function workingEdge(reading,force,clearance)
    if reading then
        if math.max(reading.left,reading.right)>=5000 then return true end
        if reading.grid then clearance=reading.grid.clearance end
    end
    return force>=5000 and (not clearance or clearance<=.045)
end

local function scanRoad(...)
    local ok,reading=pcall(road,...)
    if ok then return reading end
    resetRoad()
end
