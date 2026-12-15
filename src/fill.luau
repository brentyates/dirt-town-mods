-- Automatic centre-line fill after calibration. No direct terrain, stick or save changes.
-- A fresh AUTO engagement can qualify one pass. Never persist a calibration.
local sensor, ram, startY, startH, startError, baseline, mode
local elapsed, stable, lowTime, previousGap, feed = 0, 0, 0, 0, 0
local feeding, native, fillTime, startUp = false, false, 0, nil

local function report(s)
    if type(print) == "function" then print("PS14-fill " .. s) end
end

local function stopFeed()
    if feeding then report("feed stopped") end
    feeding, feed, lowTime = false, 0, 0
end

local function disable(why)
    if phase == "check" or phase == "ready" then notice("PS14   Manual eject") end
    phase = "manual"
    stopFeed()
    if why then report(why) end
end

-- Try the game's own body-local measurement. No loader is required by this script.
local function sample()
    local y = sensor:position().y
    local h = sensor:height()
    if not number(y) or not number(h) then return nil end
    -- The Mac handle reports the model frame. The PS14 knife centre is
    -- [0, .48, 0] in that frame. Rotate this vector with the bowl.
    if native then
        local up = sensor:up().y
        if not number(up) or up < .70 or up > 1.001 or h == y then return nil end
        return y + .48 * up, h + .48 * up, up
    end
    return y, h
end

local function speed()
    if type(machine.forward_speed) == "function" then
        return machine.forward_speed()
    end
    local b = machine.body("tractor")
    local v, f = b:velocity(), b:forward()
    return (v.x*f.x + v.z*f.z) / math.max(0.1, math.sqrt(f.x*f.x + f.z*f.z))
end

local function spread(dt, err)
    if not number(dt) or dt <= 0 or dt > 0.12 then return disable("time step") end
    if not machine.occupied() then return disable("seat empty") end
    if type(machine.running) == "function" and not machine.running() then return disable("engine stopped") end
    local hand, door = machine.lever("pusher"), machine.lever("door")
    if not number(hand) or not number(door) or math.abs(hand) > 0.05 or door < -0.05 then
        return disable("manual override")
    end
    local gate, stroke = machine.joint("gate"), machine.joint("push")
    if not number(gate) or gate < 30 or gate > 39 then return disable("open apron before AUTO") end
    if not number(stroke) or stroke < -0.03 or stroke >= 2.46 then return disable("check ejector stroke") end
    local v = speed()
    if not number(v) then return disable("no speed") end
    if phase == "off" then
        if v >= .12 and stroke <= .12 then
            -- Rolling AUTO is a loading pass. Never arm the ejector on this pass.
            local why = updateLoading(dt, err)
            if why then disable(why) end
            return
        end
        if math.abs(v) > 0.06 or err > -0.15 or stroke > 0.12 then
            return disable("start stopped, edge 20 cm high, ejector back")
        end
        phase = "check"
        sensor, ram = machine.body("bowl"), machine.ram("unload")
        native = type(sensor.up) == "function"
        startY, startH, startUp = sample()
        if not startY then return disable("no numeric body height") end
        startError, elapsed, stable = err, 0, 0
        report("start y=" .. tostring(startY) .. " h=" .. tostring(startH) .. " err=" .. tostring(err))
        return
    end
    local y,h,up = sample()
    if not y then return disable("lost height") end
    if phase == "check" then
        elapsed = elapsed + dt
        if math.abs(v) > .25 or elapsed > 6 then
            return disable(string.format("settle failed v=%.3f err=%.3f", v, err))
        end
        if math.abs(v) > .06 or math.abs(err) > .025 then stable = 0 return end
        stable = stable + dt
        if stable < 0.30 then return end
        local dy, dh = y-startY, h-startH
        report("settled y=" .. tostring(y) .. " h=" .. tostring(h) .. " err=" .. tostring(err))
        if native then
            -- Validate clearance against the measured drop, allowing modest
            -- changes in the sample footprint as the bowl rotates. Use the
            -- actual signed gap so an existing hollow is visible at rest.
            if dy > -.09 or math.abs(dh-dy) > .10 or math.abs(dy+err-startError) > .12
                or math.abs(h+err) > .45 or math.abs(up-startUp) > .16 then
                return disable("unreliable edge or terrain motion")
            end
            mode, baseline = "clearance", 0
        elseif dy > -.12 or math.abs(dy + err - startError) > .025 then
            return disable("bowl position did not track the edge")
        elseif math.abs(dh) <= .018 and math.abs(y + err - h) <= .035 then
            mode, baseline = "elevation", y + err - h
        elseif math.abs(dh - dy) <= .025 and math.abs(h + err) <= .035 then
            mode, baseline = "clearance", h + err
        else
            return disable("height convention or reference patch uncertain")
        end
        phase, previousGap, fillTime = "ready", native and h + err or 0, 0
        report("ready " .. mode)
        notice("PS14   Auto eject ready")
        return
    end
    if v < -0.08 or machine.lever("travel") < -0.05 then return disable("reverse") end
    if v > 1.6 or math.abs(err) > 0.09 then return disable("speed or grade outside fill range") end
    local gap = (mode == "elevation" and (y-h) or h) + err - baseline
    if math.abs(gap) > 0.45 or math.abs(gap-previousGap) > 0.15 then return disable("height jump") end
    previousGap = gap
    -- A flat zero sentinel is not evidence that the ground fell away.
    if mode == "elevation" and h == 0 and startH == 0 then stopFeed() return end
    local force = machine.cut_force()
    if not number(force) then return disable("no cutting force") end
    if native and v >= .12 then
        fillTime = fillTime - dt
        if fillTime <= 0 then
            report(string.format("gap=%.3f err=%.3f v=%.2f cut=%.1f stroke=%.3f", gap, err, v, force, stroke))
            fillTime = .5
        end
    end
    if v < 0.12 or machine.lever("stop") > 0.05 or math.abs(err) > 0.03 or math.abs(force) > 0.01
        or gap < 0.035 or (not feeding and gap < 0.07) then
        stopFeed()
        return
    end
    lowTime = lowTime + dt
    if lowTime < 0.14 then return end
    -- Approximate volume per second = width * missing depth * travel speed.
    -- Conservative metering through the real 0.39 m/s ram. No direct soil edits.
    local demand = math.clamp(0.75 * 3.0 * gap * v / (3.0 * 1.25 * 0.39), 0, 0.35)
    feed = math.min(demand, feed + 0.8 * dt)
    ram:ask(feed, 1)
    if not feeding then report("feeding gap=" .. tostring(gap)) end
    feeding = true
end

function step(dt)
    -- Run the common grade loop even if an optional sensor fails.
    local err = holdEdge(dt)
    if err == nil then
        if phase ~= "off" then
            endLoading("grade released")
            phase = "off"
            stopFeed()
        end
        return
    end
    if phase == "manual" or phase == "load" then return end
    local ok, why = pcall(spread, dt, err)
    if not ok then disable("manual only: " .. tostring(why)) end
end
