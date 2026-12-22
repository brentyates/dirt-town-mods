-- Visual feedback only. The cab VM stops ticking when the camera leaves.
local drive=machine.part("drive_stick")
local blade=machine.part("blade_stick")
local pedal=machine.part("foot_brake")
local pointer=machine.part("tach")
local forward,steer,lift,bank,brake,rpm=0,0,0,0,0,0
local function animate(value,target,k)
    return value+(math.clamp(target,-1,1)-value)*k
end

-- All four pivots have the tractor's local axes. A horizontal shaft turns
-- the pedal. The dial faces the driver and sweeps clockwise from lower left.
local vec=vector and vector.create
local across=vec and vec(1,0,0)
local normal=vec and vec(0,0,1)
function cab(dt,fresh)
    local k=fresh and 1 or 1-math.exp(-16*dt)
    local hands=machine.hands()
    local travel,turn,h,t,b=0,0,0,0,0
    if hands then
        local left,right=hands:travel()
        travel,turn=(left+right)*.5,(left-right)*.5
        h,t,b=hands:lever("lift"),hands:lever("bank"),hands:brake()
    else
        local left,right=machine.track_speed()
        travel=(left+right)/6.444444
        turn=(left-right)/6.444444
    end
    forward,steer=animate(forward,travel,k),animate(steer,turn,k)
    lift,bank=animate(lift,h,k),animate(bank,t,k)
    brake=animate(brake,b,k)
    rpm=animate(rpm,machine.rpm()/2000,fresh and 1 or 1-math.exp(-7*dt))
    if vec then
        -- A single rotation about the resultant horizontal axis prevents
        -- diagonal stick inputs from replacing the first rotation.
        local d=math.sqrt(forward*forward+steer*steer)
        local a=math.sqrt(lift*lift+bank*bank)
        drive:spin(14*d,d>.0001 and vec(forward,0,steer) or across)
        blade:spin(14*a,a>.0001 and vec(-lift,0,-bank) or across)
        pedal:spin(16*brake,across)
        pointer:spin(240*rpm-120,normal)
    else
        drive:turn(14*forward,14*steer)
        blade:turn(-14*lift,-14*bank)
        pedal:turn(16*brake)
        pointer:turn(240*rpm-120)
    end
end
