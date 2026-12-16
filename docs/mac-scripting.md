# Dirt Town machine scripting on Mac

Steam build `27366926`, arm64, 15 December 2026. The [PS14 v17 Valley drive](engineering.md#valley-road-drive-with-ps14-v17) exposed a slope-dependent difference between the held height and the stick line at the knife. Both mods appeared at the station. The [Flower Hill drive](engineering.md#flower-hill-drive-on-mac) covered the PS14. The [G14 v7 and PS14 v19 session](engineering.md#g14-v8-and-ps14-v20-on-rough-ground) exposed limits on rough ground.

## Evidence and limits

I matched the native Luau registration entries to their argument checks, returned values, callback restrictions and selected simulation calculations in the installed executable. I compared those results with the vehicle TOMLs and the step scripts assembled by `build.py`. The tables below cover the machine functions and handle methods I found. A name alone establishes availability in this build. Specific calculations described below come from inspecting the corresponding functions. Recheck after a game update.

The install contains a compiled game and packed data. No original engine source was available. The repository contains no extracted game files. The [community loader documentation](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/LUAU.md) describes additional optional tables. Neither vehicle depends on that loader. I found no native machine call for arbitrary terrain coordinates, editing survey stakes, measuring bowl volume or reading individual wheel slip.

## What the two vehicles can measure

**Terrain.** For a body position (x, y, z), `body:height()` computes **y minus the terrain query at (x, z)**. The lookup uses the same position fields as `body:position()`. The centre of mass is returned separately by `body:com()`. If the terrain provider is absent, the fallback subtracts zero and returns y. A finite reading alone cannot prove that terrain is available. `body:ground()` returns a string or nil. It cannot replace the numeric measurement.

The scraper sets the bowl origin and the cut face reference to [0, 0.48, 0]. The grader sets both on the board to [0, 0.14, 0.405]. Both span local +X. The grade calculation can use a low corner of the tool geometry. Pitch, roll and material under a different point on the tool can separate that reference from the body's sample. A live pass must check the effective separation, the game's terrain interpolation and the effect of displaced dirt. There is no evidence of a fixed one-metre offset.

**Grade.** The height error is target height plus selected offset minus the edge height. A positive error calls for lift. The PS14 trunnion uses a negative valve request to lift. The G14 uses a positive one. Both share grade readings and end error calculations and release AUTO on manual lift. The G14 also releases on manual bank, individual end input or float. Its cross error depends on the road gradient projected along the horizontal direction of the rotated blade. A longitudinal climb therefore matters with an angled blade. The Mac calculation returns actual rise minus target rise across the full edge in metres. The two lift errors are centre minus half the cross error and centre plus half the cross error. Confirm the response on a live slope.

**Load.** In the local simulation path, pump and drive loads are each clamped to 0–1. Overall load is their maximum. A pump at 95% and drive at 30% therefore give the same overall reading as the reverse. Use the separate channels. The cut force is a machine-level scalar and can include a pinned tool. Its units, sign, idle noise and timing still need calibration. Valley readings showed cutting force over hollows. The [v21 controller](PS14-loading.md) pauses feed at an absolute reading of 143,500. It uses resistance, time and distance near the ground to infer a cut. No native sensor confirms discharge. Stall relief uses forward input, speed and absolute cut force. A buried knife can unload the drive. Its thresholds are provisional.

## Speed ranges

The M800 connects `speed.value` to the tracked transmission's `range.share`. The native number keys select nominal limits of 2.7, 5.6 and 7.5 km/h in v2. The player's v1 run confirmed that the tracked package loaded. Keep Speed was on. Actual travel speed by range was not logged in v1.

A native `select` control exposes a share of top speed and a position. The tracked `hydrostatic_drive` accepts a range signal. The PS14 `wheel_drive` and G14 `road_drive` accept throttle and brake signals but have no corresponding range input in this build. Their automatic gear ratios are static. The step API reads throttle and speed and cannot command a drive speed. The available filter mixes throttle and steering into left and right track commands. Connecting the selector directly to throttle would replace the operator’s signed travel input. Neither vehicle binds speed presets. Keep Speed is a separate game setting and its behaviour on these machines needs a field check.

**G14 v8 and PS14 v20 review.** The Mac loader rejects an engine governor on either wheeled drive. The selector supplies a positive fraction and a position. The track mixer produces two signed belt demands and has no ground-speed feedback. The script can observe braking and travel but cannot apply a brake or hold a transmission gear. A speed display or warning alone would still leave speed control to the driver.

| Vehicle | Configured speed | First three forward gears at rated RPM | Highest gear at rated RPM |
| --- | ---: | ---: | ---: |
| G14 v8 | 41.04 km/h | 4.15, 5.93, 8.63 km/h | 41.21 km/h |
| PS14 v21 | 39.96 km/h | 5.01, 6.97, 11.32 km/h | 40.07 km/h |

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
| `joint(name)`, `joint_speed(name)`, `joint_range(name)` | Position, speed, pair of limits. Hinge positions convert to degrees. Slider positions stay linear. | PS14 reads gate, push and trunnion. G14 reads its linkage including the saddle. Check speed units before extrapolating. |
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

## Pending live checks

1. Verify both items load and check the remapped controls. Confirm manual lift releases AUTO in both directions. Older saves may restore changed joints at rest.
2. Follow the [PS14 spreading test](PS14-auto-eject.md). Look for false feed on a finished slope, loss of readings or continuous cutting force. Check the physical gate angle at the first extension request.
3. Set the G14 blade square then turn it both ways on a plane with a known climb and crossfall. Compare the two end heights after settling. Test float, manual takeover and a second hydraulic demand.
4. Compare the v21 `PS14-auto` trace across a heavy cut, a hollow, braking and another cut. Compare requested feed with actual stroke and check uphill lead against the native edge error. Keep raw logs local.
