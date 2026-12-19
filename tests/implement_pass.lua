-- Companion to retail_pass.lua for a moving bar and reversing head.
local id,source=arg[1],arg[2]
local trench=id=="sc_t320"
local row,asks
local positions={}
local rates={cast=2.25,clear=1.65}
for i=1,4 do rates["feed"..i]=2.45 rates["rise"..i]=2.45 end
local function vec(i) return {x=row[i],y=row[i+1],z=row[i+2]} end
local function zero() return 0 end
local function yes() return true end
local function no() return false end
local function released() error("unexpected automatic release") end
local grade={engaged=yes,error=function()return row[7] end,let_go=released}
machine={
    occupied=yes,running=yes,braking=no,pressed=no,release=released,toast=zero,
    grade=function() return grade end,
    body=function(k)
        return {
            position=function()return vec(k=="carrier" and 8 or 17) end,
            up=function()return vec(k=="carrier" and 11 or 20) end,
            forward=function()return vec(k=="carrier" and 14 or 23) end,
            height=function()return row[26] end,
            contacts=function()
                if k=="drum" and row[27]>0 then
                    return {{body=k,against=row[27]==1 and "tree" or "wood",force=18000}}
                end
                return {}
            end
        }
    end,
    ram=function(k)
        return {ask=function(_,v)
            assert(asks[k]==nil and math.abs(v)<=1,k)
            asks[k]=v
        end}
    end,
    joint=function(k)
        if k=="boom.lift" or k=="boom" then return row[5] end
        if k=="boom.bank" or k=="shaft.flex" then return row[6] end
        assert(rates[k],k)
        return positions[k] or 0
    end,
    lever=function(k)
        if k=="travel" then return row[2] end
        if k=="mulch" then return row[28] end
        return 0
    end,
    drive_load=function()return row[29] end,cut_force=zero,
    forward_speed=function()return row[3] end,
    track_speed=function()return row[4],row[4] end
}
print=function()end
if not math.clamp then math.clamp=function(x,a,b)return math.min(b,math.max(a,x))end end
local function tick(values)
    row,asks=values,{}
    step(row[1])
    if trench then
        -- Auxiliary sliders have prescribed velocity. The native ram
        -- solver in the parent runs the two boom axes independently.
        for key,rate in pairs(rates) do
            positions[key]=(positions[key] or 0)+rate*row[1]*assert(asks[key.."_ram"])
        end
    end
    return assert(asks.hoist),assert(asks[trench and "roll" or "coupling"])
end
if replay then
    source()
    for i,r in ipairs(replay) do
        local a,b=tick(r)
        assert(math.abs(a-r[30])<1e-5 and math.abs(b-r[31])<1e-5,id.." replay "..i)
    end
else
    dofile(source)
    for line in io.lines() do
        local r={}
        for v in line:gmatch("%S+") do r[#r+1]=tonumber(v) end
        assert(#r==29)
        io.write(string.format("%.16g %.16g\n",tick(r)))
        io.flush()
    end
end
