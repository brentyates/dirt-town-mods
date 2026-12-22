-- Cut and drive both load the same engine. Blend the unused headroom
-- instead of clipping the sound to full load as soon as the blade bites.
local sound=machine.voice("sound")
local heard=0
function render(dt)
    if machine.stream_held() then return end
    local travel=math.clamp(machine.drive_load(),0,1)
    local cut=math.clamp(machine.cut_force()/480000,0,1)
    local target=travel+(1-travel)*cut*.72
    local time=target>heard and .09 or .32
    heard=heard+(target-heard)*(1-math.exp(-dt/time))
    sound:load(heard)
end
