# Dirt Town machine scripting on Mac

**Current plugins** target `CF5E3BC2-DA54-39D5-801C-3FD6C06C0FCB`. See [current loader and test coverage](engineering.md#mac-loader-and-plugins-for-cf5e3bc2). Earlier measurements and offsets below are specific to their original builds.

Steam build `27366926`, arm64, 15 December 2026. The [PS14 v17 Valley drive](engineering.md#valley-road-drive-with-ps14-v17) exposed a slope-dependent difference between the held height and the stick line at the knife. Both mods appeared at the station. The [Flower Hill drive](engineering.md#flower-hill-drive-on-mac) covered the PS14. The [G14 v7 and PS14 v19 session](engineering.md#g14-v8-and-ps14-v20-on-rough-ground) exposed limits on rough ground.

## Evidence and limits

I matched the native Luau registration entries to their argument checks, returned values, callback restrictions and selected simulation calculations in the installed executable. I compared those results with the vehicle TOMLs and the step scripts assembled by `build.py`. The tables below cover the machine functions and handle methods I found. A name alone establishes availability in this build. Specific calculations described below come from inspecting the corresponding functions. Recheck after a game update.

The install contains a compiled game and packed data. No original engine source was available. The repository contains no extracted game files. The [community loader documentation](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/LUAU.md) describes additional optional tables. Neither vehicle depends on that loader. I found no native machine call for arbitrary terrain coordinates, editing survey stakes, measuring bowl volume or reading individual wheel slip.

## What the two vehicles can measure

**Terrain.** For a body position (x, y, z), `body:height()` computes **y minus the terrain query at (x, z)**. The lookup uses the same position fields as `body:position()`. The centre of mass is returned separately by `body:com()`. If the terrain provider is absent, the fallback subtracts zero and returns y. A finite reading alone cannot prove that terrain is available. `body:ground()` returns a string or nil. It cannot replace the numeric measurement.

The scraper sets the bowl origin and the cut face reference to [0, 0.48, 0]. The grader sets both on the board to [0, 0.14, 0.405]. Both span local +X. The grade calculation can use a low corner of the tool geometry. Pitch, roll and material under a different point on the tool can separate that reference from the body's sample. A live pass must check the effective separation, the game's terrain interpolation and the effect of displaced dirt. There is no evidence of a fixed one-metre offset.

**Grade.** The height error is target height plus selected offset minus the edge height. A positive error calls for lift. The PS14 trunnion uses a negative valve request to lift. The G14 uses a positive one. Both share grade readings and end error calculations and release AUTO on manual lift. The G14 also releases on manual bank, individual end input or float. Its cross error depends on the road gradient projected along the horizontal direction of the rotated blade. A longitudinal climb therefore matters with an angled blade. The Mac calculation returns actual rise minus target rise across the full edge in metres. The two lift errors are centre minus half the cross error and centre plus half the cross error. Confirm the response on a live slope.

**Load.** In the local simulation path, pump and drive loads are each clamped to 0–1. Overall load is their maximum. A pump at 95% and drive at 30% therefore give the same overall reading as the reverse. Use the separate channels. The cut force is a machine-level scalar and can include a pinned tool. Its units, sign, idle noise and timing still need calibration. Valley readings showed cutting force over hollows. The [v21 controller](PS14-loading.md) pauses feed at an absolute reading of 143,500. It uses resistance, time and distance near the ground to infer a cut. No native sensor confirms discharge. Stall relief uses forward input, speed and absolute cut force. A buried knife can unload the drive. Its thresholds are provisional.

## M800 wood contact and fracture

Static observations from the installed arm64 executable on December 16, Steam build `27366926`, UUID `D2C66119-9835-3851-8EDE-4BCA9354C1C6`. The routine names below describe their observed roles. The addresses are relative to the image base for this build only. No private function was called during this investigation.

**Machine script.** The v3 `body:touching()` path selects a single surface, with branches for a terrain material or rock. I found no tree or wood classification on that path. `body:contacts()` filters by body and builds a list with up to 256 rows. The contact collector at `0xA698D8` emits `against = "tree"` for kinds 3 and 4 and `"wood"` for kind 1. The Luau binding at `0x2CDD00` includes fields such as `body`, `at`, `normal`, `force` and `against`. The optional `machine` and `other_body` strings describe machine contacts. No stable log identifier or fracture operation appears in this interface. A wood label alone cannot establish that a particular stem is eligible to split.

**Simulation sequence.** Standing trees have a separate felling and crown loss sequence. The log pass groups loads by physics body, resolves that body against the current wood records and checks eligibility. It compares force to the local bearing limit and accumulates damage over time. At low speed a pinch can contribute. The game projects the load point onto the stem axis and clamps it to the current piece. Its two outcomes are whole-piece removal for a short log and a cut extending up to 0.75 m either side of the hit for a longer one. The latter can produce new pieces and retire a record. The removal path can also enqueue native splinters. Their appearance and lifetime still need observation.

| Image offset | Observed role and inputs |
| --- | --- |
| `0xB84E18` | The site simulation calls the wood load pass, then clears the per-machine load lists. |
| `0xBEBBD4` | Wood load pass with the current site. Repeating it would process unrelated contacts too. |
| `0x93F570` | Determine the current stem limits from the wood record and species. |
| `0xBECDC4` | Split helper. The caller passes site and live record index in x0 and x1, then the clipped lower and upper stem coordinates in s0 and s1 as floats. |
| `0xBECC60` | Retire a whole piece by site and current index. The split helper also calls this after handling remnants. |

### Callback timing on this build

The [Apple Silicon loader](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-) lists the matching build. Its [public interface](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-/blob/main/include/macloader.h) exposes a controlled machine and a [site callback](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-/blob/main/src/site.c). It has no wood API. I previously assumed the callback ran after the whole simulation tick. Tracing the outer function at `0xB7F830` changes that conclusion. The observed order on the normal path is

1. At `0xB7F904` the simulation calls `0xA44264`. The loader runs callbacks as that function returns, early in the outer tick.
2. At `0xB84E18` the simulation processes wood loads. It then clears each machine's supplemental list. That list is separate from the two physics buffers below.
3. At `0xB85260` the simulation calls `0x37E55C` on the contact collector. It resets the ends of both physics buffers.
4. At `0xB853A4` the simulation advances physics. When a collector is present, `0x31ED60` calls `0x37E6BC` to merge the worker buffers. This prepares contacts for the next tick.

The callback is a candidate for observing the previous completed solve. It does not establish a safe point for a world change. Other code can still consume these contacts before the reset. A read-only observation must establish solve identity, loaded-site transitions, pauses and duplicate callbacks. Never fake freshness by assigning the current tick to an unverified sample.

### Target and cut

The following offsets describe local observations for the UUID above. No live memory adapter ships in the mod.

- Match the controlled M800 and the part named `drum`. The script body-name lookup at `0x161E78` indexes the definition list. The corresponding runtime body list begins at machine + `0x12F8`, stride `0xE0`, with a 32-bit physics ID first. Resolve the name instead of assuming the third body always wins.
- The wood pass reads ordered 128-byte loads at site + `0x5668`. Offsets 0 and 4 hold the source and target body IDs. The point is three doubles at `0x20`, normal Y is a float at `0x44` and impulse is a float at `0x50`. The 160-byte script contacts at site + `0x5710` carry a vector impulse at `0x50`. These can be present even when the bearing table is empty. Keep the record types separate. The prototype covers ordinary downward bearing, excluding the slower pinch branch.
- Match the full target ID to the body at `0x2C4` in a current wood record. The table begins at site + `0xFAC0`, stride `0x2E0`. The load pass skips a record with byte `0xE0` equal to one. This check alone cannot prove protection status or eligibility. Preserve native slot numbering and resolve exactly one eligible piece.
- The caller uses the piece bounds from `0x93F570` and the transform from `0x30EFE0`. Project the world hit onto the body's local Y axis relative to its origin. Clamp to the current bounds, then clip the two cut limits. The whole-piece threshold is read from site + `0xF9CC`. The tests use a synthetic threshold.
- The split helper checks each remaining end against 1 m before creating a remnant. It retires the cut piece internally. Never call both operations for one hit. A call can invalidate the table. The removal path calls `0xBED79C`, which can append through `0xBFA3D8` to the same list counted as splinters by the debug report at `0xB59CB0`. This establishes a debris path, with no evidence of collectible mulch.

### Offline prototype

[The C++ prototype](../native/m800_fracture.hpp) accepts a coherent sample and two typed functions. [Tests](../tests/m800_fracture.cpp) supply recorders that discard the slot array on each call. They cover a packed row, a rotated log, a stronger side contact, the short-piece branch, repeated contacts, index changes, duplicate bodies, ambiguous targets, protection, no drive, bad data and missing callbacks. The 90 degree/s motion gate and one call per continuous contact are prototype choices. It is excluded from the vehicle archive.

On this Mac, local analysis interpreted the arithmetic at `0xBEC310–0xBEC39C` and `0xBEC680–0xBEC6A8` with synthetic registers, stopping before the call. All 5,000 pairs of float32 limits matched the compiled prototype bit for bit. An additional 2,268 synthetic hits used 36 orientations and piece fractions from an older local dump, including 22 partial stems. Full lengths of 6, 12 and 24 m and the hit points were synthetic. The largest boundary deviation from the geometric reference was below 0.000001 m. These one-time comparisons supplement the portable tests. No player data is included.

### M800 drum observer and standing trees

The [fleet plugin](../native/m800_monitor.cpp) observes the M800 from the site callback. The same callback can supply an M800 cutting load. It checks the main executable’s arm64 UUID before registering the site callback. For the mulcher it uses the loader’s logging, controlled machine and site callback interfaces. It copies fields within the host process with a bounded read budget and discards the page cache after each callback. It reports changes and periodic samples to the local loader log. The vehicle build itself installs no loader or plugin.

[The reader](../native/m800_site.hpp) resolves the controlled machine named `delivered_sc_breaker800`. It looks up `drum`, `shaft.flex` and `mulch` by name each time. The lever path at `0x162F70` uses the definition at machine + `0x12E8`, control list at definition + `0x7C0`, channel at control + `0x98` and values at machine + `0x13A8`. The joint speed path at `0x1621F4` uses definition + `0x30` and cached rates at machine + `0x1CE0`. The motion flag requires engine state 2, toggle above 0.5 and absolute shaft speed over 90 degrees/s in either direction. Instantaneous speed alone could include recoil. Check the signed speed trace against the actual reversing strokes.

The load reader keeps positive impulses sourced by the drum. A side hit can matter to standing timber even when it contributes zero downward bearing to a log. A second timber target, a duplicate ID, bad data or an inconsistent tick prevents reporting a unique actionable hit. The tick comparison only checks for a change during the read. It cannot date the physics solve.

| State | Evidence from the Mac build | Interpretation |
| --- | --- | --- |
| Standing | Wood byte `0xE0` set, `0xE1` clear | Report the apparent torn-root fraction at `0xF4` and the hit. |
| Fallen with crown | Both bytes clear | Wait for crown loss and look up the body again. |
| Bare log | `0xE0` clear, `0xE1` set | Report the bearing component for comparison with the log pass. |

The debug formatter at `0xB56770` distinguishes the three states. The root pass around `0xBE7F40` compares gravity and remaining root resistance. The forced path near `0xBEA0B8` queues a tree and sets the torn fraction to one. The fall transition at `0xBEB31C` receives a site, a current index and a horizontal direction, normalizes the direction, changes the standing state and reports the event. The world hit position cannot substitute for that direction. Crown loss sets the log flag at `0xBED67C`. A standing hit must never be passed directly to the log splitter.

**Offline evidence.** [Synthetic snapshots](../tests/m800_site.cpp) exercise drum identification, engine and lever gating, a stopped shaft, frame contact, stale body generations, conflicting targets, slot selection and stage changes. One resolved log hit goes through the split calculation with a synthetic pose, permission and known solve. On Apple Silicon the test also runs the observer against a stub loader, rejects a mismatched UUID and checks callback registration, invalid reads, logging and switching. The tests cannot confirm the live layout, performance or callback timing.

**Fleet plugin with v12.** The site callback requires consecutive ticks on the same drum, one local owner, a running engine, an engaged cutter, a measured shaft speed above 90°/s and an unambiguous script contact with downed timber. It resolves the current body ID each time. Only the strongest measured impulse on that target contributes. At 60 Hz the force is capped at both the measured impulse times 60 and 48 kN m divided by 0.45 m, scaled down below 330°/s. This gives a maximum of 106.7 kN. The contact point and force go into one 96-byte, 32-byte-aligned supplemental entry in the controlled machine's empty load queue at `0xEC8`. The ABI is specific to this executable and Apple libc++. The original wood pass consumes the load and the game clears the queue. The plugin leaves existing contact records alone and never calls the splitter, removes a tree or forces a root failure. A log line confirms a load submission only. See the [live results and limitations](engineering.md#m800-v12). Use solo sites only. Ownership checks cannot prove a session is offline.

**M800 v14.** The clearance interface still reports 13 for compatibility. The updated library samples both edges of each skid at three stations and adds signed carrier roll as `pf_mrol` (vertical component of the lateral unit vector). The controller tolerates a missing roll channel. The v14 script and library are both needed for the full bank response.

For a single confirmed loose log, the wood callback groups up to eight script contact patches. Keep distinct hits at least 12 cm apart and within 75 cm of the strongest hit. Apply one load under the existing shaft torque limit. The bearing rows and script contacts can describe the same impact, so they never add together. With a valid scan, continuous site ticks, sole driver, matching seat and powered log strike of at least 20 N·s, limit straight travel input to 0.28 for the bite and up to eleven clear ticks. Pass reverse, steering, manual lift and braking through unchanged. Actual ground speed still depends on the grade and load. The script reads the original input through `pf_mped` while the limiter is active so a stalled bite can still trigger relief.

**M800 terrain in v13.** On the active mulcher, `pf_m800` returns 13 only with a valid same-tick scan. `pf_mtip`, `pf_mski` and `pf_mfwd` give minimum tooth, shoe and projected tooth clearances in metres. Samples use the head pose, avoiding rotating drum axes, and the chassis travel axis. Outside the site, on a missing pose or an invalid reading the scan is discarded. These channels are separate from the road profiles, grade requests and seat mixer. Install the current fleet library alongside M800 v13 for this feature.

### Terrain smoothing

The [smoothing adapter](../src/terrain_hold.luau) requests the next site step via `pf_smon`. Status 29 means waiting and 30 means ready. The same caller can read the height and bank errors with `pf_smel` and `pf_smbk`. Keep the native grade controls independent. Site changes, a nonconsecutive tick, missing data and leaving the seat invalidate the reference. A failed smoothing pass requires a fresh press. The PB600 only queries the ground during a requested pass.

For the supported build the terrain function clamps out-of-bounds coordinates to the perimeter. Read the four signed cell bounds at site + 0x2a28 and the cell size at +0x37b4 before accepting the 6 m smoothing strip. The [emulator check](../tests/mac_game.py) uses the local executable and synthetic cells. No game routines are shipped here.

### Terrain readings for the PS14 and G14

The [Mac loader interface](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-/blob/main/include/macloader.h) exposes `ml_ground(site,x,z)` to native plugins. The [fleet plugin](../native/m800_monitor.cpp) requests a [nine-point profile](../native/road_profile.hpp) each site step for the controlled PS14 or G14. It limits terrain logging to once per 30 ticks. It logs left, centre and right clearance and soil elevation changes 1 m ahead and behind along the horizontal chassis heading. Turning, skidding or articulation can move the actual path away from that heading.

On this build the transform copy at `0x1550BC–0x155148` stores the physics pose starting at body row + `0x80`. The origin at `0xC0` corresponds to the authored pivot. The cached script frame at `0x60` subtracts the rotated definition offset. The height binding at `0x16202C` queries the latter position. A body with its pivot 2 m ahead can therefore sample soil close to the implement. The two blade pivots match their cut face centres. The observer uses the physical centre and local X axis with half widths of 1.5 and 2.135 m. Validate these against an actual pose before relying on absolute clearance.

### Prairie Switch

This standalone [Mac loader plugin](../native/quick_switch.cpp) cycles available driver seats on the current site in roster order. On foot or seated, tap `[` for the previous vehicle or `]` for the next one. The plugin ignores modified keys, simultaneous bracket presses and Tab. You can enter the first machine from anywhere on foot. Your walker is the starting slot for both directions, even if you just stepped out of a different vehicle. Disable `prairie_switch` under **MAC MODS** to turn it off independently of the fleet plugin.

Build with Apple Clang. Set `DIRT_TOWN_MAC_SDK` to an external checkout of [loader v0.12.0](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-/tree/86a41f0af7a5f9aab62ff656ec6b18db2330e10c) with the local CF5E3BC2 patch including its matching ImGui headers. From the repo root, with the game closed, run

```sh
python3 verify.py
mkdir -p build
c++ -std=c++17 -arch arm64 -O2 -Wall -Wextra -Werror -fvisibility=hidden -dynamiclib -undefined dynamic_lookup \
    -I"$DIRT_TOWN_MAC_SDK/include" -I"$DIRT_TOWN_MAC_SDK/third_party/imgui" \
    native/quick_switch.cpp -o build/prairie_switch.dylib
codesign -s - --force build/prairie_switch.dylib
```

Install at `~/Library/Application Support/Dirt Town/macloader/mods/prairie_switch/prairie_switch.dylib`. Launch through **Dirt Town Mod Loader**. Check `macloader.log` for `Prairie switch ready` and the slot result on each keypress. The plugin checks the executable UUID, slide and three routine signatures before registering callbacks. The UI passes one direction to the next site step and expires the request after 150 ms or when the site or controlled machine changes. The game checks seat eligibility and handles entry. The plugin skips other owners and walkers as destinations. It never places machines or writes save files. Look for `from foot` on the entry log line to confirm a walking start.

**Camera cuts.** Check for `instant camera` in the startup message. After a successful local switch, the plugin asks the game's chase camera to skip the glide for that destination once. The next tap can be accepted immediately after entry. The 150 ms input limit and 350 ms camera limit discard stale events. Neither adds a wait. The log reports milliseconds from the bracket callback to seat entry and to the start of the camera cut. These figures exclude key scanning and display latency. A camera signature mismatch or an unavailable hook leaves the standard glide in place. Disabling the plugin cancels pending cuts. Normal camera settings and player bindings are unchanged.

### Fleet plugin on Apple Silicon

The [loader SDK](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-/blob/86a41f0af7a5f9aab62ff656ec6b18db2330e10c/include/macloader.h) provides the site callback, terrain lookup and checked callback registration. The extension targets only the CF5E3BC2 arm64 build. Compile the local plugin with Apple Clang from the checkout root.

```sh
mkdir -p build
c++ -std=c++17 -arch arm64 -O2 -Wall -Wextra -Werror -fvisibility=hidden -dynamiclib -undefined dynamic_lookup native/m800_monitor.cpp -o build/prairie_fleet.dylib
codesign --force --sign - build/prairie_fleet.dylib
codesign --verify --strict build/prairie_fleet.dylib
```

With the game closed, place the library at `~/Library/Application Support/Dirt Town/macloader/mods/prairie_fleet/prairie_fleet.dylib` and install the current vehicle packages in the regular vehicle mods folder. Start the signed **Dirt Town Mod Loader** app to activate it. Launch from Steam for the original controller path. None of these requires the plugin for basic driving or grade control. The loader and its example code are separate from this repository.

**Surveyed grade.** On build CF5E3BC2 the loader verifies the game image and the plugin checks the signature of the selected-group query at image offset `0x8e3aa0`. The site callback requests nine heights with no derivatives while the controlled machine holds a stick group. It passes no game addresses to Luau. `pf_gdon` returns 31 for a complete reading from the still-selected group. `pf_gdel` adds the current offset and subtracts edge centre height. `pf_gdbk` reports physical left rise minus fitted rise. Level and unoccupied machines use the game's grade reader. The independent soil readings on `pf_map1` through `pf_map9` still supply the implement controllers. Look for `grade9=1` at startup and `Grade9 tick=` while following sticks. The logged centre and rise describe the design before offset. Failed registration or an incomplete reading leaves the native reference in charge.

**Controller bridge.** The loader checks the entry signatures for the named lever reader and the input mixer. A failed reader registration leaves both features off. A failed mixer registration leaves terrain available. The private `pf_` names identify one callback's samples and driver input for the selected Prairie vehicle. Other queries use the game's reader. The script checks a version marker before reading the nine measurements. A failed or nonfinite reading causes the whole grid to be discarded. The fallback uses the [earlier local measurements](engineering.md#ps14-v22-and-g14-v9) and historical samples. Neither method changes stakes. The two logs report `grid=9` or `grid=off`.

**Terrain use.** Edge clearance plus target error gives the soil deficit at each station. The centre and end targets come from the held grade and its cross error. After fitting the local design gradient, the controller projects the target 1 m forward and back, then subtracts measured terrain changes. The PS14 uses the median current deficit, the worst clearance, the front row for anticipation and rear row for flow feedback. The G14 uses the outer measurements independently with tilt lock. Steering, a changing grade, an angled blade, slip and articulation can separate a sampled line from actual travel.

For T320 v7 the plugin recognizes `delivered_sc_t320`, `bar` and `carrier`. It passes the seat input through untouched. The centre of the profile is the physical lip, with outer samples 25 cm either side. `pf_tlip` supplies the world elevation of that lip. The script combines it with the bank, clearances and forward deltas to reconstruct three elevations 1 m toward the hood. The median limits the bite. A missing profile on engagement starts a conservative grade pass. Losing a previously valid profile holds off further descent until readings resume.

The vehicle trace keeps `err` relative to the final grade. `work` is the remaining error for this pass, `incoming` is the estimated incoming soil elevation or `?`, and `guard` identifies the lift trigger or recovery. Negative `upper` is expected on v7. The loader records lip coordinates, centreline terrain 1 m behind the lip and two ground elevations 3.25 m left of the chassis, before and after the discharge point. Compare the same locations on repeat passes. Natural slopes, loose grains, slumping and prior spoil affect these readings. They cannot establish the mass discharged.

For D9 the plugin resolves `delivered_sc_d9`, `tractor` and `blade`. The outer samples use 2.188 m either side of the blade centre. The tracked drive uses its own range selector and bypasses the plugin pedal limiter. A D9 controller trace with `grid=9` indicates a complete profile. With `grid=0` the script can still respond to track speed, forward speed and cutting resistance. The controller logs once per second while occupied and running, about four times per second during strong steering, and on transitions. Look for `mode=manual` or `mode=override` when grade hold releases. The raw pair in `tracks` and the chassis speed `v` help verify the direction and scale of reported belt speeds. `spin` flags both belts outrunning the machine and `stall` flags slow travel under high load. Neither alone guarantees a lift. `min` is the lowest of the three current clearances in metres when available, even during manual driving with no full grade profile. `lean` is total inclination from upright in degrees, including pitch. V3 adds `pitch` in degrees, positive with the nose up and negative with it down. Neither angle measures the ground slope by itself. `lift` is the push frame angle in degrees. V8 retires the ripper reading. `cmd` is the requested hoist valve position and `?` marks an unavailable value. [D9 verification](engineering.md#prairie-d9-v10) describes the pending field checks.

**Blade diagnostics since v7.** The accompanying `D9 blade` line gives yaw, tilt and rake angles in degrees. `hand` lists the angle, bank, pitch and lift inputs in that order. `peak` records the largest absolute joint rate since the previous reading, with its axis and signed degrees per second. A peak can include driver input or automatic adjustment. It does not identify the material struck. Since v9, `flow` gives the fraction of angle and pitch demand allowed by the pump budget and `primary` gives the fraction for lift and tilt. With `guard=1`, AUTO blocks descent during a loaded stall or its initial recovery. In v10 this starts on the first loaded stall sample. `bite` reports the shallow pass depth target in metres when limiting the grade command, otherwise zero. `down` is the maximum downward valve fraction allowed by the pedal release ramp, independent of the stall guard and physical stops. Look for `mode=float` when the hoist follows the surface. `anchor` is retained height above grade at the start of a bite. `relief` now counts only extra lift and `preview` is the ridge allowance.

**D9 track control since v4.** The D9 uses a separate handshake (`pf_d9on` returns 4). The controller reads the original travel and steering axes so a correction cannot masquerade as operator steering. The D9 requests one track reduction for the next consecutive tick. The plugin checks the active vehicle, seat layout, engine state, mixer inputs and steering thresholds. It accepts a request only during straight travel under pedal input. It checks the next input again and discards the request on a turn, brake, release, direction change, loader reset, vehicle switch or tick gap.

The track mixer uses joystick magnitude and angle. The plugin rotates a local input copy just enough to reduce the faster belt's demand, preserving the original magnitude for the other belt. It accounts for the current steering dead zone and reverses the correction when backing. The driver retains the original signals for grade control. No changes to the wheeled speed limiter or additional loader hooks are required.

In the controller log, `tc=L35` means the plugin applied a 35% reduction to the left track request. `tc=R20` indicates 20% on the right. These values describe mixer inputs. Actual torque depends on the transmission and terrain. `tc=0` means ready with no correction. `tc=off` indicates the bridge was unavailable. Single-belt control can operate with `grid=0` and `spin=0`.

**D9 v22 pivots.** The v19–v21 hydrostat callback and its `pf_d9pv`, `pf_d9br` and `pf_pb` requests are gone. The drawbar setting in the vehicle replaces them. The plugin no longer hooks the drive calculation.

The `D9 motion` line reports average horizontal sideways speed in m/s and change in chassis heading in degrees per second over `dt`. Both are positive to the left. The first sample and discontinuous poses can show `?`. The plugin supplies left and right normal support (`support_kN`) and signed longitudinal track force (`pull_kN`) from the preceding solve. These do not measure sideways contact force directly. `pivot_rise` is arm rise in metres since pivot entry. `D9 blade yaw` remains the blade angle.

## Speed ranges

**Tracked reverse on CF5E3BC2.** The [fleet return speeds](engineering.md#fleet-reverse) use the existing seat mixer hook. After the mixer writes the current share and position, the plugin adjusts the share for sustained reverse on the five tracked seats. The game rebuilds the pair before processing each new input. When porting the plugin, verify that refresh and the motor targets in `tests/mac_cf5e.py` before enabling this feature on another build. Earlier tests of seat input alone do not cover the output layout.

The M800 connects `speed.value` to the tracked transmission's `range.share`. The native number keys select nominal limits of 2.7, 5.6 and 7.5 km/h in v2. The player's v1 run confirmed that the tracked package loaded. Keep Speed was on. Actual travel speed by range was not logged in v1.

A native `select` control exposes a share of top speed and a position. The tracked `hydrostatic_drive` accepts a range signal. The PS14 `wheel_drive` and G14 `road_drive` accept throttle and brake signals but have no corresponding range input in this build. Their automatic gear ratios are static. The step API reads throttle and speed and cannot command a drive speed. The available filter mixes throttle and steering into left and right track commands. Connecting the selector directly to throttle would replace the operator’s signed travel input. PS14 v25 and G14 v10 use the game's three-position select and the optional plugin to limit forward pedal demand instead. Keep Speed is a separate game setting and its behaviour needs a field check.

The selector returns 0.10, 0.20 or 1.0. The first two positions target 4 and 8 km/h. Full pull remains available until the last 0.32 m/s below target. The controller tapers the next forward request in 5% steps. Range 3 sends no reduction. The plugin gives the mixer a local copy when reducing a positive pedal or shaping a full G14 steering input. It checks the machine identity, engine, travel slot and selector, and expires the request after one use or a tick gap. The original pedal is retained for tool relief. This does not shift gears, add power or apply downhill braking.

**G14 v12 steering.** In work ranges the controller sends a one-tick steering increment derived from elapsed time. After verifying the G14 seat, the plugin starts a full steering key at a fraction of full lock and ramps the request over about 0.15 s. It reads the current input on every step. Releasing the key, switching direction, braking, reversing, changing machine or skipping a tick cannot replay an earlier turn. Partial analogue inputs pass through. Tests cover the native mixer and the packaged Luau controller. The PS14 articulation ram remains under direct control.

**G14 v8 and PS14 v20 review.** The Mac loader rejects an engine governor on either wheeled drive. The selector supplies a positive fraction and a position. The track mixer produces two signed belt demands and has no ground-speed feedback. The script can observe braking and travel but cannot apply a brake or hold a transmission gear. A speed display or warning alone would still leave speed control to the driver.

| Vehicle | Configured speed | First three forward gears at rated RPM | Highest gear at rated RPM |
| --- | ---: | ---: | ---: |
| G14 v10 | 41.04 km/h | 4.15, 5.93, 8.63 km/h | 41.21 km/h |
| PS14 v23 | 39.96 km/h | 5.01, 6.97, 11.32 km/h | 40.07 km/h |

Calculated from wheel circumference times rated RPM times 0.06, divided by gear ratio and final drive ratio. These estimates assume no slip. They do not predict shift points or downhill speed. The G14 uses a road drive with a service brake and automatic ratios. The PS14 wheel drive has a separate engine brake setting that the road drive does not expose.

**Pending field check.** On a repeatable descent compare coast speed with Keep Speed on and off. Record forward speed, throttle, brake share, RPM and slope at the same locations with the blade raised. Compare with a level pass before changing ratios or resistance. For future selectable ranges, verify neutral, reverse, steering, brake priority, grade work and downhill overspeed on both vehicles.

## Native API inventory

Use `machine.name(...)` for a function and `handle:method(...)` for a handle. Resolve names against each vehicle's TOML. The game runs `step(dt)` where the physics are simulated, `render(dt)` on clients displaying the machine and `cab(dt, fresh)` for the cab occupant's view. Both packages currently use only step. Keep physics decisions in step.

| Machine functions | Result or constraint | Fleet use |
| --- | --- | --- |
| `lever(name)`, `pressed(name)`, `release(name)` | Step input, press event and release of a toggle latch. A press needs its own reader. | Both use lever names. G14 releases the float toggle. |
| `stick(name)` | Looks up a **control** and returns a one-based assignment and a number, or nil for an unassigned control. | The name has no connection to survey stakes. Meaning of the second value needs a controller test. |
| `grade(name)` | Returns the hold handle. One hold per machine. | PS14 uses `road` and G14 uses `finish`. |
| `body(name)`, `ram(name)`, `axis(name)` | Named handles. A settable axis must be explicitly configured. | Both resolve rams. PS14 also reads the bowl and can use the tractor for velocity fallback. |
| `joint(name)`, `joint_speed(name)`, `joint_range(name)` | Position, speed, pair of limits. Hinge positions convert to degrees. Slider positions stay linear. | PS14 reads gate, push, trunnion, rear_mount, haul and drop. G14 reads its linkage including the saddle. Check speed units before extrapolating. |
| `joint_load(name)`, `joint_ask(name)` | Numeric readings for a joint. | Compare requests, motion and resistance before diagnosing a stalled linkage. |
| `engine()`, `running()`, `rpm()`, `stalled()` | Engine state (off, cranking, running), Boolean, number and step-only Boolean respectively. | PS14 checks running while working. Measure rpm against the 2050 and 2100 rpm ratings. Confirm what triggers stalled. |
| `load()`, `pump_load()`, `drive_load()`, `cut_force()` | Scalar readings as described above. | Separate hydraulic demand from cutting and driving. G14 finishing should preserve the selected target. |
| `speed()`, `forward_speed()`, `top_speed()`, `track_speed()` | First body's velocity magnitude, signed projection onto its forward axis, configured speed information and a pair of tracked speeds. Track query requires tracks. | Both machines are wheeled. PS14 uses forward speed to meter fill and pause on reverse. Check top speed on each drive type. |
| `throttle()`, `braking()`, `brake_share()` | Number, Boolean and step-only number. | Compare actual braking with the PS14 stop lever and G14 brake lever. |
| `occupied()`, `is_copy()`, `time()`, `wet()`, `stream_held()` | Seat occupancy, copy flag, time value, wetness value and streaming flag. | PS14 requires an occupied seat for spreading. Time base and wetness scale need observation. |
| `contacts()`, `impacts()` | Step contact results and impact records. | Candidate for comparing bail contact with unrelated impacts. No proven positive latch signal. |
| `towing()`, `chain_pull([index])`, `chains()` | Towing flag, numeric pull with optional one-based recovery index, chain records with point, pull and direction. | Observe a tow chain independently of the PS14 mechanical bail. |
| `toast(text)`, `print(text)` | Step toast is one line. Global print is rate limited. | PS14 logs grade and material readings. Keep future logging sparse. |
| `part(name)`, `hands()`, `voice(name)` | Visual part, cab controls and sound handles. | Future cab animation and sound work. Keep it separate from grade logic. |

| Handle | Registered methods and constraints |
| --- | --- |
| Body | `position()`, `com()`, `up()`, `forward()`, `right()`, `velocity()` and `spin()` return vectors. `mass()` and `height()` return numbers. `ground()` returns a string or nil. `water([vector])` returns a number and a Boolean. `touching()`, `contacts()` and `asleep()` require step. Verify contact identities before using them. |
| Grade | `engaged()`, `locked()`, `error()`, `cross_error()` and `let_go()` are step operations. The first two are flags, the next two numeric. Letting go releases the hold. |
| Ram | `ask(share[, second])` takes a signed request in ±1 with an optional numeric argument limited to 0–4. Both scripts pass 1. `float()` requires a configured float position. `command()` reads two values and must follow requests in that step. `stroke()`, `rate()` and `range()` expose motion and limits. |
| Axis | `set(a, b)` takes two numbers in step for a settable axis. A ram-driven axis must use its ram. |
| Part | `turn(degrees[, second])` converts angular inputs to radians. Use render for exterior parts or cab for inside parts. Parts already posed by physics or the rig are excluded. |
| Hands | Obtain a fresh handle in cab. `lever(name)` and `brake()` return numbers. `travel()` and `range()` return pairs. Range requires a select control. |
| Voice | In render, `load(value)` drives an engine voice. `hit(value)`, `land(value)` and `wiggle(value)` drive configured impact sounds. Values clamp to 0–1. Wiggle requires a pinned bucket. |

## PS14 elevator investigation

Static checks on the same Apple Silicon UUID found a dedicated feeder configuration reader at image offset `0x216768`. It loads the belt loop reader at `0x226810` for the native feeder rig. That reader expects both `[loop.belt]` and `[loop.feeder]`, support and segment nodes, take-up and frame data. The feeder also has its own hopper, feed rate, buffer and on-belt volume accounting. None of these routines were called in a running game.

The custom item reader at `0x168aa4` and rig reader around `0x2e9284` expose no feeder loop or material transfer binding. A custom container has a hopper and tipping logic. Rig chains use tailgate lines. The Luau part rotation operation is visual. The Mac loader 0.11.0 `ml_belt` interface describes the player's tool belt. None provides a demonstrated way to move soil from a cutting lip into the bowl.

The [PS14 v25 elevator](engineering.md#ps14-v25) uses a grain-contact body with two driven sliders and position feedback. The ordinary machine script operates it without direct feeder calls or writes to the terrain. Check the PS14-auto trace for flight phase and measured haul and drop in metres. In v27, `guard=1` indicates that a pinned knife or its initial recovery is blocking downward commands. Compare the amount retained, cutting resistance, travel speed and discharge against an equivalent open-bowl pass. The offline contact test cannot verify grain transfer in Dirt Town.

## Pending live checks

1. Verify both items load and check the remapped controls. Confirm manual lift releases AUTO in both directions. Older saves may restore changed joints at rest.
2. Follow the [PS14 spreading test](PS14-auto-eject.md). Look for false feed on a finished slope, loss of readings or continuous cutting force. Check the physical gate angle at the first extension request.
3. Set the G14 blade square then turn it both ways on a plane with a known climb and crossfall. Compare the two end heights after settling. Test float, manual takeover and a second hydraulic demand.
4. Compare the v21 `PS14-auto` trace across a heavy cut, a hollow, braking and another cut. Compare requested feed with actual stroke and check uphill lead against the native edge error. Keep raw logs local.
