-- The driver supplies real ARM64 readings, with prescribed chassis motion.
-- Run online in Lua and replay identical readings under the upstream Luau VM.
local id,run=arg[1],arg[2]
local pushing=arg[3]=="push"
local trim=0
local ps,g14=id=="sc_prairie",id=="sc_g14"
local lift=ps and "height" or g14 and "raise" or "hoist"
local roll=ps and "cross_level" or "roll"
local pin=ps and "trunnion" or g14 and "ball.elevation" or "lift_pin"
local bank=ps and "rear_mount" or g14 and "ball.incline" or "ball.tilt"
local output=print
print=function() end
if not math.clamp then math.clamp=function(v,a,b) return math.max(a,math.min(b,v)) end end
local values,asks
local grade={
    engaged=function()return values[6]==1 end,
    locked=function()return values[7]==1 end,
    error=function()return values[8]end,
    cross_error=function()return values[9]end,
    let_go=function()error("unexpected grade release")end,
}
local function vector(i)return {x=values[i],y=values[i+1],z=values[i+2]}end
local function lever(k)
    if pushing then
        if k=="pf_d9on" then return 4 end
        if k=="pf_d9th" then return values[2] end
        if k=="pf_d9tc" then return values[38]*5 end
        local side,n=k:match("^pf_d([lr])(%d%d)$")
        if n then
            trim=(side=="l" and 1 or -1)*tonumber(n)
            return tonumber(n)
        end
    end
    if k=="travel" then return values[2] end
    if k=="speed" then return values[3] end
    if k=="pf_smon" then return values[20] end
    if k=="pf_smel" then return values[21] end
    if k=="pf_smbk" then return values[22] end
    if k=="pf_live" then return 23 end
    local i=k:match("^pf_map(%d)$")
    if i then return values[22+tonumber(i)] end
    return 0
end
machine={
    occupied=function()return true end,running=function()return values[35]==2 end,
    braking=function()return values[34]==1 end,grade=function()return grade end,
    forward_speed=function()return values[4] end,track_speed=function()return values[32],values[33] end,
    drive_load=function()return pushing and values[37] or .4 end,pump_load=function()return pushing and values[52] or .15 end,
    cut_force=function()return pushing and values[36] or 0 end,
    lever=lever,pressed=function(k)return k=="smooth" and values[5]==1 end,
    joint=function(k)
        if k==pin then return values[10] end
        if k==bank or (g14 and k=="index") then return values[11] end
        if k=="gate" then return 37 end
        return 0
    end,
    body=function(k)
        local tractor=pushing and k=="tractor"
        return {
        position=function()return vector(tractor and 42 or 12) end,
        up=function()return vector(tractor and 45 or 15) end,
        forward=function()return pushing and vector(tractor and 48 or 39) or {x=0,y=0,z=1} end,
        height=function()return values[tractor and 51 or 18]end,
        contacts=function()return {} end,
    }end,
    ram=function(k)return {
        ask=function(_,v)assert(math.abs(v)<=1) asks[k]=v end,
        command=function()return values[19] end
    }end,
    axis=function()return {set=function()end}end,
    toast=function(t)assert(not t:find("Smooth off") and not t:find("unavailable"),t) end
}
local function tick(row)
    values,asks,trim=row,{},0
    step(row[1])
    if row[20]~=29 then assert(asks[lift]~=nil,id.." no lift command") end
    return asks[lift] or 0,asks[roll] or 0,trim
end
if replay then
    run()
    for i,row in ipairs(replay) do
        local v,w,t=tick(row)
        local j=pushing and 53 or 36
        assert(math.abs(v-row[j])<.00001 and math.abs(w-row[j+1])<.00001 and
            (not pushing or t==row[j+2]),id.." Luau mismatch "..i)
    end
else
    dofile(run)
    for line in io.lines() do
        local row={}
        for n in line:gmatch("%S+")do row[#row+1]=tonumber(n)end
        assert(#row==(pushing and 52 or 35))
        io.write(string.format(pushing and "%.16g %.16g %d\n" or "%.16g %.16g\n",tick(row)))
        io.flush()
    end
end
