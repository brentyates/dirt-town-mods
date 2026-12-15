# Dirt Town machine scripting on Mac

Steam build `27366926`, arm64, 15 December 2026. Applies to the packaged PS14 v14 and G14 v3. Both mods appeared at the station. The [Flower Hill drive](engineering.md#flower-hill-drive-on-mac) covered the PS14. The G14 still needs a drive.

## Evidence and limits

I matched the native Luau registration entries to their argument checks, returned values, callback restrictions and selected simulation calculations in the installed executable. I compared those results with the vehicle TOMLs and the step scripts assembled by `build.py`. The tables below cover the machine functions and handle methods I found. A name alone establishes availability in this build. Specific calculations described below come from inspecting the corresponding functions. Recheck after a game update.

The install contains a compiled game and packed data. No original engine source was available. The repository contains no extracted game files. The [community loader documentation](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/LUAU.md) describes additional optional tables. Neither vehicle depends on that loader. I found no native machine call for arbitrary terrain coordinates, editing survey stakes, measuring bowl volume or reading individual wheel slip.

## What the two vehicles can measure

**Terrain.** For a body position (x, y, z), `body:height()` computes **y minus the terrain query at (x, z)**. The lookup uses the same position fields as `body:position()`. The centre of mass is returned separately by `body:com()`. If the terrain provider is absent, the fallback subtracts zero and returns y. A finite reading alone cannot prove that terrain is available. `body:ground()` returns a string or nil. It cannot replace the numeric measurement.

The scraper sets the bowl origin and the cut face reference to [0, 0.48, 0]. The grader sets both on the board to [0, 0.14, 0.405]. Both span local +X. The grade calculation can use a low corner of the tool geometry. Pitch, roll and material under a different point on the tool can separate that reference from the body's sample. A live pass must check the effective separation, the game's terrain interpolation and the effect of displaced dirt. There is no evidence of a fixed one-metre offset.

**Grade.** The height error is target height plus selected offset minus the edge height. A positive error calls for lift. The PS14 trunnion uses a negative valve request to lift. The G14 uses a positive one. Both use the same error controller and release AUTO on manual lift. The G14 also releases on manual bank, individual end input or float. Its cross error depends on the road gradient projected along the horizontal direction of the rotated blade. A longitudinal climb therefore matters with an angled blade. Confirm the sign and scaling with a live trace before tuning the roll gain.

**Load.** In the local simulation path, pump and drive loads are each clamped to 0–1. Overall load is their maximum. A pump at 95% and drive at 30% therefore give the same overall reading as the reverse. Use the separate channels. The cut force is a machine-level scalar and can include a pinned tool. Its units, sign, idle noise and timing still need calibration. The PS14 auto-eject currently pauses when the absolute reading exceeds 0.01. Check that threshold in the game with an empty bowl. The [v14 loading trial](PS14-loading.md) uses forward input, speed and absolute cut force. A buried knife can unload the drive. Its thresholds are provisional.

## Native API inventory

Use `machine.name(...)` for a function and `handle:method(...)` for a handle. Resolve names against each vehicle's TOML. The game runs `step(dt)` where the physics are simulated, `render(dt)` on clients displaying the machine and `cab(dt, fresh)` for the cab occupant's view. Both packages currently use only step. Keep physics decisions in step.

| Machine functions | Result or constraint | Fleet use |
| --- | --- | --- |
| `lever(name)`, `pressed(name)`, `release(name)` | Step input, press event and release of a toggle latch. A press needs its own reader. | Both use lever names. G14 releases the float toggle. |
| `stick(name)` | Looks up a **control** and returns a one-based assignment and a number, or nil for an unassigned control. | The name has no connection to survey stakes. Meaning of the second value needs a controller test. |
| `grade(name)` | Returns the hold handle. One hold per machine. | PS14 uses `road` and G14 uses `finish`. |
| `body(name)`, `ram(name)`, `axis(name)` | Named handles. A settable axis must be explicitly configured. | Both resolve rams. PS14 also reads the bowl and can use the tractor for velocity fallback. |
| `joint(name)`, `joint_speed(name)`, `joint_range(name)` | Position, speed, pair of limits. Hinge positions convert to degrees. Slider positions stay linear. | PS14 reads gate and push. G14 reads its linkage including the saddle. Check speed units before extrapolating. |
| `joint_load(name)`, `joint_ask(name)` | Numeric readings for a joint. | Compare requests, motion and resistance before diagnosing a stalled linkage. |
| `engine()`, `running()`, `rpm()`, `stalled()` | Engine state (off, cranking, running), Boolean, number and step-only Boolean respectively. | PS14 checks running and can log rpm while loading. Measure rpm against the 2050 and 2100 rpm ratings. Confirm what triggers stalled. |
| `load()`, `pump_load()`, `drive_load()`, `cut_force()` | Scalar readings as described above. | Separate hydraulic demand from cutting and driving. G14 finishing should preserve the selected target. |
| `speed()`, `forward_speed()`, `top_speed()`, `track_speed()` | First body's velocity magnitude, signed projection onto its forward axis, configured speed information and a pair of tracked speeds. Track query requires tracks. | Both machines are wheeled. PS14 uses forward speed to meter fill and cancel on reverse. Check top speed on each drive type. |
| `throttle()`, `braking()`, `brake_share()` | Number, Boolean and step-only number. | Compare actual braking with the PS14 stop lever and G14 brake lever. |
| `occupied()`, `is_copy()`, `time()`, `wet()`, `stream_held()` | Seat occupancy, copy flag, time value, wetness value and streaming flag. | PS14 requires an occupied seat for spreading. Time base and wetness scale need observation. |
| `contacts()`, `impacts()` | Step contact results and impact records. | Candidate for comparing bail contact with unrelated impacts. No proven positive latch signal. |
| `towing()`, `chain_pull([index])`, `chains()` | Towing flag, numeric pull with optional one-based recovery index, chain records with point, pull and direction. | Observe a tow chain independently of the PS14 mechanical bail. |
| `toast(text)`, `print(text)` | Step toast is one line. Global print is rate limited. | PS14 logs calibration and transitions. Keep future logging sparse. |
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

## First live checks

1. Use a disposable solo site and freshly ordered machines. Verify both items load, check the actual remapped controls, then confirm manual lift releases AUTO in both directions. Older saves may restore changed joints at rest. A previous build's successful spawn says nothing about v14 or v3.
2. Follow the [empty PS14 test](PS14-auto-eject.md) on finished ground. Expect `PS14-fill ready clearance`. Check a finished climb and descent before trying a hollow. Watch for movement with no deficit, loss of readings, or continuous cutting force. Leave the apron closed when testing plain hold.
3. Set the G14 blade square then turn it both ways on a plane with a known climb and crossfall. Compare the two end heights after settling. Test float, manual takeover and a second hydraulic demand.
4. To calibrate v14, collect separate traces for idle, a stationary hydraulic stroke, a climb with the tool clear, light cutting, a heavy cut and braking. Record drive and pump loads, rpm, forward speed, throttle, cut force and grade error together. The v14 loading trace records drive, cut, speed, travel input requested rise and edge height above target, plus pump load and rpm when available. Actual throttle would need extra instrumentation. Keep raw logs local.
