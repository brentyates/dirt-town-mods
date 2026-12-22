-- Exercise both visual scripts with an occupied cab and a remote copy.
math.clamp=function(v,lo,hi) return math.min(hi,math.max(lo,v)) end
if not vector then
    vector={create=function(x,y,z) return {x=x,y=y,z=z} end}
end
local pose,axes={},{}
local load,held,drive,cut=0,false,0,0
local input={lift=1,bank=1}
local hands={travel=function() return 0,1 end,lever=function(_,key) return assert(input[key]) end,brake=function() return 1 end}
machine={
    part=function(name)
        return {spin=function(_,angle,axis) pose[name],axes[name]=angle,axis end}
    end,
    hands=function() return hands end,track_speed=function() return 0,0 end,
    rpm=function() return 1750 end,
    stream_held=function() return held end,
    drive_load=function() return drive end,cut_force=function() return cut end,
    voice=function(name)
        assert(name=="sound")
        return {load=function(_,value) assert(value>=0 and value<=1) load=value end}
    end
}
dofile(arg[1])
dofile(arg[2])
cab(.01,true)
assert(pose.foot_brake==16 and pose.tach==90)
assert(axes.drive_stick.x>0 and axes.drive_stick.z<0)
assert(axes.blade_stick.x<0 and axes.blade_stick.z<0)
hands=nil
cab(.01,false)
assert(pose.foot_brake>0 and pose.foot_brake<16)
cab(.01,true)
assert(pose.foot_brake==0 and pose.blade_stick==0 and pose.drive_stick==0)
render(.01)
assert(load==0)
drive=.25
render(1)
local light=load
cut=400000
render(.3)
assert(light>.24 and light<.251 and load>light+.4)
drive,cut=1,900000
render(1)
assert(load>.99)
drive,cut,held=0,0,true
render(.5)
assert(load>.99)
held=false
render(.1)
assert(load>.6 and load<.8)
render(2)
assert(load<.003)
print("D9 cab pivots, camera reset and audio load response passed")
