# Prairie fleet

Review every grading technique or defect for both the Prairie Cut PS14 and Prairie Line G14. Put shared grade-control logic in `src/grade_core.luau`. The build inserts the same source into each standalone vehicle. There is no shared runtime dependency. Both can operate independently.

## Review checklist

- Check the source of the grade reading, the actual cutting edge and the direction of each joint. Positive error requests a higher edge on both machines. The scraper valve is inverted. G14 cross-slope uses the local bank axis. A missing locked cross-slope must release hold.
- Respect manual takeover, engine limits, grade deadband and each machine's physical stops. Retest the transition from AUTO back to manual and re-engagement. Avoid editing sticks or saves. Keep stock bindings for grade selection and do not add layer presets.
- Test simultaneous demands. The grader can keep lifting safely at a circle stop. The scraper must keep matching grade with a stalled or unavailable ejector. Verify the control descriptions and input direction on both machines.
- Keep mechanisms specific to the hardware. The scraper has a trunnion, cross-level pivot, apron, elevator and ejector. The grader has the circle, blade slide, centershift and independent end controls. Carry over the measurement and validation methods whenever applicable.
- Check load limits, axle ownership, articulation clearance, model anchors and controller rates before releasing geometry changes. Do not increase power, capacity or flow merely to improve a test score.
- Compare previous and new ZIP contents and preserve vehicle IDs. Build one archive per vehicle on main. Run the manual controls, bail and auto-eject checks against the same PS14 ZIP. Use commits for rollback.
- Verify on an expendable site in the game when available. Check raised and lowered targets, grade changes on actual slopes, changing load, manual takeover, cab controls and saving/reloading. Report simulator-only results as such.

## Keyboard conventions for the fleet

Keep grade adjustments together by the arrow keys. Preserve the native comma and period offset controls and slash for grade hold. For finer steps, prefer Left Shift with comma and period if the game can distinguish them from the normal steps. Keep the normal adjustment direction. Check for simultaneous activation and conflicts with the active machine, camera and player controls before assigning anything. Leave 1, 2 and 3 available for speed ranges.

Apply these conventions to the G14, PS14 and future implements. Keep personal bindings local. No fine-step commands are implemented in the current vehicles. The [Mac drive and grade notes](mac-scripting.md#speed-ranges) cover the current speed-control limits.

## Build and verify

From the repository root run `python3 verify.py`. Python 3.11+ and a Lua interpreter are sufficient for routine tests. The script also checks DIGM headers, rig references, axle ownership and the grade edge. The original cloud workspace ran additional mesh and mod checks using external tools. These tools are excluded from this repository. The game remains the final check for compatibility.

The PS14 v8 and G14 v2 controller snapshots in tests/baseline are historical references. The v9 scraper used the v8 height controller. Keep the comparison stable as new controllers evolve.

## PistenBully 600 Select v1

The private [simulator conversion](../models/README.md#pistenbully-600-select) scales the rig to full size, reverses X and Z, and measures height from the track ground plane. It retains all 362,341 triangles from the 20 rigid assemblies. With running gear the mesh has 538,173 triangles, 367,715 vertices and 190 parts. Each side has 72 moving track bars, four road wheels, an idler and a sprocket. The rig includes 13 visual hydraulic links. The shared tracked geometry helpers also reproduce the M800 mesh and rig byte for byte.

The [600 Select technical data, pp. 14–15](https://www.pistenbully.com/_Resources/Persistent/8/6/4/a/864a623eb8a60c548e5668ad52f80c5910c1d612/Broschuere_600select_en.pdf#page=14) informed the 295 kW engine, 8,500 kg carrier and 23 km/h travel speed. The open blade follows the simulator's 5.54 m span. Attachment mass (2,037 kg total) and 92 kN tractive effort are modelling assumptions. Eight bodies and ten rams move the implements. Only the 3.192 m centre blade supplies the native grade reading. Each wing has a separate contact profile. The rear finisher is a passive drag with folding tips. Its visible shafts do not rotate. Snow, corduroy and soil compaction are outside this controller.

The PB600 uses the same grade demand and end calculations as the PS14 and G14. Manual lift or tilt under tilt lock releases grade hold. During a sustained forward push, load above 32 kN at less than 0.43 m/s for 0.18 seconds starts relief, capped at 20 cm. The rear float controller remembers reverse until forward input resumes. Native tracked ranges work independently of the optional wheeled plugin.

**First launch and mesh correction.** The Mac loader started Prairie Switch and the fleet plugin. The game loaded the three existing vehicles and refused the original 22,833,960-byte PB600 mesh. Dirt Town limits each uncompressed mesh to 16 MiB (16,777,216 bytes). The fleet verifier now checks this before installation. The corrected mesh is 16,770,120 bytes. Keep the separate index ranges for each primitive, even when track shoes and wheels share identical vertices. Only the additional procedural cylinder sleeves and pins use fewer sides. Expanding the index ranges and comparing the simulator triangles against the first build gave a byte-for-byte match on all 523,541 triangles, including their normals and colours.

**Offline checks.** All four archives passed verification. All six installed PB600 files matched the corrected archive. Checks included the rig, body frames, track phases and speed ranges. Controller tests cover grade, crossfall, overload relief, manual handoff, wing input and reversing at 30, 60 and 120 Hz. The current play session started before the correction. Check acceptance after Mods → Reload, frame rate, steering direction, blade wing contact and rear float on uneven dirt before treating the vehicle as playtested.

## PS14 v25

**Cross-levelling.** The existing rear mount now pivots about the longitudinal axis through the driven rear wheel centres. Existing body and joint indices, vehicle ID and powertrain are preserved. The opposed cylinders share one valve on the existing pump. Positive demand rotates the carrier about −Z relative to the bowl, lifting the left knife corner when the rear wheels are supported. Travel is ±9° at up to 5°/s, leaving a degree inside the nominal hitch articulation on an even cross-slope. The front and rear axles can see different slopes. Neither tyre contact nor the entire tilt range is guaranteed on uneven ground.

With native tilt lock, the PS14 uses the same signed end errors as G14. The scraper corrects bank at the rear carrier while its inverted trunnion protects the low corner. This lift stays out of the ejector deficit. Missing locked cross error releases AUTO on both machines. A bad rear angle or manual bank input also releases scraper AUTO. The PS14 trace includes cross error in metres, axle angle in degrees and signed valve request.
**Hydraulic elevator.** The [feeder investigation](mac-scripting.md#ps14-elevator-investigation) found no supported way to attach the native conveyor to a custom rig. V25 appends a carriage and a grain-contact flight, bringing empty mass to 31,260 kg. The [controller](../src/elevator.luau) alternates a 65 cm downstroke and a 1.15 m sweep with 11.5 cm of rise, then lifts before returning. The two slides share the existing pump and use up to 1.25 and 1.65 m/s respectively. Less than 2 cm of progress in 0.4 seconds triggers a pause and a parking attempt. Two stalls inhibit motion until grade engagement changes. Both manual and automatic plate extension require the slides within 12 mm of home after 1.25 m of take-up. A missing slide reading blocks extension. Retraction stays available.

The nine-point profile and actual knife contacts already support G14 tip relief. PS14 now checks for a high reading at the contacting end with at least 15 kN total cut force. This permits pickup while the centre is over a hollow. The estimate uses a 1 m strip when only a shoulder is high. The grader has no loading mechanism and needs no changes.

**Offline verification.** All four archives passed. The two cylinder pin distances span 0.839–1.194 m across 181 sampled positions per side. The [knife simulation](../tests/knife.lua) used both signs of 6° carrier lean, an 8% climb, 0 and ±3% crossfall and 100 ms delay on the roll valve. Worst final-second corner error was 6.69 mm or less at 30, 60 and 120 Hz. It also checked stop taper, reversal, low-corner protection beyond travel, lock release and manual override. The [shared tests](../tests/both.lua) now check invalid cross readings on both machines. The installed PS14 matched its six archived files.

[Mechanical checks](../tests/bail.py) project the two slides over their full travel against bowl geometry, 371 apron angles and the permitted ejector envelope. Minimum sampled separations were 40 mm, 19.4 mm and 19.0 mm respectively. The [controller fixture](../tests/fill.lua) checks recovery, interrupts and a jammed carriage during manual and automatic ejection. A 20 cm circular clod on a level floor moved 1.049–1.053 m aft in a single cycle at 30, 60 and 120 Hz, compared with zero when parked. The initial steeper slide only managed about 35 cm. This simplified contact model resolves penetration without soil resistance, pile dynamics or pump sharing. It cannot predict throughput, retained load or traction.

**Pending live checks.** Verify the game accepts the changed hinge and appended slides on an existing scraper. Watch for grain pickup, back-drag during the raised return, stalling and complete discharge with the plate fully forward. Confirm the left key raises the left corner, the two cylinders stroke in opposite directions and the rear wheels stay planted. Try Level and a banked grade in both directions. Watch for hunting under shared hydraulic load, loss of traction, axle clearance, spurious feed and low-corner gouging. The test assumes rigid wheel support and does not reproduce soil contact. The game stayed closed.

## PS14 v24

**16 December 2026, offline only.** The [v23 Flower Hill session](#ps14-v23-and-g14-v10) exposed a loaded plate stranded at 2.066 m. Repeated invalid readings cleared the normal return timer. The [material controller](../src/fill.luau) now times continuous interruption separately and starts retracting after 0.75 s while retaining evidence of a cut. Brakes, reversing, an empty seat or a stopped engine suspend material motion. A confirmed hollow can interrupt a partial return. The nine-point protocol stays at 23. Only the PS14 controller and manifest changed in the vehicle archives.

**Reach and traction.** The [scraper](../src/scraper.luau) tapers valve demand at both trunnion stops, warns once per sustained excursion and limits a deeply buried target to a shallow cut when ground data is available. With 70% forward input, a loss of at least 0.35 m/s relative to a peak decaying at 1 m/s², below 1.65 m/s with at least 20 kN resistance for 0.08 s, can start relief. A clear hollow suppresses that trigger. Force, pinned-start and drive strain relief stay active. G14 already guards its lift stops and monitors loss of progress. Its mechanics and the shared grade calculations are unchanged.

**Offline results.** At 30, 60 and 120 Hz the [bowl simulation](../tests/fill.lua) held through a brief interruption, returned from 2.066 m through gaps of 3.019–7.384 m and resumed on a 20 cm hollow. A 5.514 m target error gave one warning and stopped lift at the upper limit. A 2.56 to 0.65 m/s slowdown under 70 kN started relief within 0.12 s. Steady 0.65 m/s did not. On the same simulated loaded approach at 8 m/s after 3 s level, the plate travelled 0.733–0.744 m in a 16 m long, 10 cm deep dip versus 0.073–0.078 m in v23. The apron stayed above 30° and feed ramped up sooner. The ram still runs at up to 0.39 m/s and take-up can require 1.5 m. A fast pass may move the plate without delivering any dirt. Check actual retained load, spillage, false warnings, short dips and final surface height in game.

## Prairie Switch on Mac

**Offline only.** The [standalone plugin](mac-scripting.md#prairie-switch) uses the eligibility check and seat request from the installed arm64 game's vehicle cycle. It shares build identification with the fleet plugin. The [tests](../tests/quick_switch.cpp) cover both directions, wraparound, invalid seats, stale requests, player changes, menu focus and the on-foot exception. The external SDK check uses simulated callbacks and a synthetic roster. The installed loader exported all required symbols. Test with parked built-in and custom machines, verify camera and input handoff and check Steam overlay behaviour. The game and loader stayed closed.

## PS14 v23 and G14 v10

**16 December 2026.** The [optional Mac fleet plugin](mac-scripting.md#fleet-plugin-on-apple-silicon) connects the nine soil samples to both controllers and caps forward throttle in the first two positions of the native speed selector. The third position preserves normal travel. Use the loader app to activate these features. Vehicle IDs, models, joint order, drive ratings, reverse gears, hydraulic limits and manual controls are unchanged. One selector, one controller and the manifest changed per package. The locally installed M800 remains v4 with observation only in the plugin.

**Offline checks.** Run `python3 verify.py`. The [script tests](../tests/road.lua) cover missing and malformed profiles, individual ruts, full-width hollows, a buried end, trailing overfill, separate leading tip obstacles, throttle limits and manual takeover at 30, 60 and 120 Hz. On Apple Silicon with C++17 and Lua headers discoverable through `pkg-config lua`, the [linked test](../tests/fleet_link.hpp) also runs the packaged scripts against the compiled plugin callbacks, synthetic machine records, a stub loader and controlled soil heights at all three rates. These checks passed locally, including a separate run under AddressSanitizer and UndefinedBehaviorSanitizer. The installed files matched the build and the loader was verified as signed and notarized. The bundled example mods were left disabled.

**Mac launch, December 16.** The first launch accepted the vehicles but refused native features because a loader library preceded the executable in the image list. The plugin now searches for the executable with the matching arm64 UUID and loader slide. The regression fixture covers a library first, a wrong slide and a mismatched UUID. The second launch confirmed the executable followed a library, reported `terrain=1 ranges=1` and loaded PS14 v23, G14 v10 and M800 v4. No automated driving was performed.

**PS14 field observations, December 16.** The same loader and game session produced 565 nine-point profiles on Flower Hill and 342 on Valley. Of 313 AUTO reports, 274 explicitly identified nine-point data. The remaining lines ended before the value was complete. No complete report indicated fallback. The operator selected Work and then Travel on each site. The first 24 Flower Hill readings in Work had a median speed of 7.69 km/h and a peak of 7.96 km/h. This is consistent with the 8 km/h setting. The session did not establish a limit for Crawl.

**First Flower Hill pass.** The plate returned from 0.142 m to 0.015 m. It stayed back through the first hollows while the load estimate was empty. The controller then recognized a cut, requested relief and recorded a speed recovery from 0.62 to 2.00 m/s. Over a broader hollow the plate advanced to 2.466 m of 2.50 m, then retracted. Stroke confirms mechanical movement. The amount deposited and final road elevation remain unknown. The median absolute estimated centre error was 0.15 m across this pass, including approach, relief and filling.

**Remaining issue.** On the second Flower Hill engagement the game reported a stick target 5.514 m above the edge at selection. Later in Travel the plate stopped at 2.066 m for 31 consecutive reports with a load estimate and gaps of 3.019–7.384 m. The material path pauses beyond 2.5 m and leaves a loaded plate where it is. Feed resumed once the gap fell back into range. Across both sites 135 of 141 paused reports had a gap above 2.5 m. These are sampled states, not independent stalls or a measure of time. Investigate prolonged pauses separately from momentary bad readings, including whether to retract on persistent out-of-reach targets. Check the stick line and operating position before attributing large gaps to terrain error. Relief was observed, but the separate drive strain flag never appeared true. G14 driving, Crawl, downhill speed and final surface quality still need independent checks.

## PS14 v22 and G14 v9

**16 December 2026, offline only.** Same vehicle IDs, physical models, drivetrains, rams and bindings. Only the controllers and manifests changed in the ZIPs. Both remain standalone. The Mac observer is a separate research tool and is excluded from the packages.

**Shared terrain logic.** The [shared controller](../src/grade_core.luau) fits design elevation along the current path over at least 42 cm of motion. It checks the world position of a second body and stores up to 160 terrain samples while backing under AUTO, spaced at least 10 cm apart. Samples expire after 24 s and must fall 0.20–3.20 m ahead and within 28 cm laterally. Brief braking preserves the trail. Disengagement clears it. Without a measured preview, an increasing discrepancy over 20 cm of travel can contribute up to 9 cm of extrapolation. A forecast never changes the sticks. A sharp change in slope, disturbed soil, a turn or a path change can still invalidate a forecast.

**PS14.** A ridge can ease the next bite by up to 45 mm. The apron can open in anticipation. A measured hollow ahead can shorten the current hollow confirmation from 120 to 65 ms. The load, current gap, apron and obstruction checks still gate spreading at any forward speed. After take-up the ram meters a blend of current and expected deficit. Ground contact at a shoulder reduces that demand and stops it during significant cutting. Bowl contents remain estimated.

**G14.** With tilt lock on, an outer ground contact more than twice as strong as the opposite end during a moving cut can temporarily ease that tip up to 32 mm. An approaching ridge can ease both ends by up to 32 mm. Both adjustments sit outside the grade motion estimate. The existing mechanical guards and whole-tool rescue remain active.

**Progress under load.** Both machines can trigger earlier relief above 86% drive load with sustained deceleration or very low speed, forward demand and cutting resistance. This is a proxy for lost progress. There is no verified per-wheel slip input, governed 1/2/3 speed selection or downhill brake command.

**Verification.** The [packaged controller simulations](../tests/road.lua) at 30, 60 and 120 Hz covered first-pass trends, flat and sloping finished roads, reverse surveying with a brake pause, expired and misplaced readings, loaded deceleration, manual takeover, interrupted feed and independent tip response. The [observer tests](../tests/m800_site.cpp) exercised an angled edge on a synthetic plane and failed terrain reads. Both passed under the native test harness where applicable. No live engine measurements were taken.

**Next live checks.** Compare a first cut and a retraced cut on the same ridge, a loaded run over a hollow and a one-sided grader catch. Record the existing grade errors alongside the new ahead and strain fields. Check the ground contact labels, tip position, force scale, terrain timing and frame cost. The [native nine-point diagnostic](mac-scripting.md#terrain-readings-for-the-ps14-and-g14) has not run in the game.

## M800 v4 forestry mulcher

The original model follows the [Prinoth Raptor 800 and Grizzly M900m data sheet](https://www.prinoth-vegetationmanagement.com/04_vegetation-management/products/raptor/raptor%20800/Update2026/RAPTOR800_Datenblatt_EN_web.pdf). The carrier and head total 26 t, including the 5,250 kg head. The engine is rated at 470 kW. The hydrostatic drive has three ranges up to 7.5 km/h on 600 mm shoes. The 900 mm drum carries 52 visible teeth over a 2.3 m working width. The push frame, hood and curtain move together with the head.

**Flower Hill, v2.** The game logged a pine falling and root failure but no log break in this session. Relief stayed off in all 16 AUTO samples. Eleven samples requested 40 rpm with measured speed between −2.7 and 0 rpm. One brief reading of 82.2 rpm on engagement does not show sustained rotation. The set axis shared the X direction with a passive holding ram. The v2 simulator assumed that the shaft followed the set angle. That assumption failed in the game.

**V3 hydraulic drive.** The existing shaft now has one powered X axis on the engine pump. Its single saved angular state and body order are retained. A continuous turn is unproven in the Mac mod API. The controller instead sweeps between ±132 degrees with travel stops at ±170. Peak request is 330 degrees/s and the relief torque is 48 kN m. At that speed and torque the nominal demand is 276 kW of the 470 kW engine rating. The four full-width collision bars now cover only the core. Each of the 52 staggered teeth has its own contact box on the same rigid body. Native wood physics still determines all fractures. No script removes timber or creates wood chips.

**Downward contact.** At working height the hoist can request 12% downward valve travel for up to 0.18 s per down-going stroke while the rotor advances above 90 degrees/s. With a simulated wood contact, a pinned rotor shaking by ±2 degrees could exceed that speed and briefly request pressure. V4 also requires more than four degrees of net downward progress in the current motion window. This requires a recognized wood contact, estimated clearance above 25 mm, a low clearance setting, no braking and no relief. A missing or unfamiliar contact label skips this request. A valve request does not establish a particular force. Look for `press=true` in the trace. Offline tests used simulated timber, rock, soil and missing contact signals.

**Release.** Less than 45 degrees/s of net shaft progress during a 0.30 s window requests a reverse stroke and six degrees of head lift, including at zero throttle. The lift target is capped at 24 degrees. Sustained forward demand against a high drive load can also raise the head. Either manual lift direction, engine shutdown or leaving the seat stops the drive.

The head follows local ground clearance independently of the G14 and PS14 grade controller. It has no soil blade and never uses grade sticks. If the head reading is unavailable or appears to come from the carrier, the controller estimates clearance from boom angle on level tracks. It now holds that estimate at all settings. On uneven ground the true clearance can differ. Manual lift and leaving the seat disengage AUTO.

**Offline verification.** The packaged geometry checks covered 151 lift positions, at least 18 mm of drum guard clearance, two pinned cylinders, 88 track shoes and 18 rollers. Simulated controller tests at 30, 60 and 120 Hz covered an inertial shaft, stroke reversal, a locked shaft, vibration with no net motion, stationary lift, restart, manual release and fallback. The tests check the pump connection and all 52 contact boxes against their ring positions. Peak error on the synthetic terrain trace stayed below 24 mm. The simulation cannot validate the Mac terrain API, traction or wood contact.

**Mac loader check, December 16.** Dirt Town refused the original v1 at lamp 3. Both tail lamps lacked `aim`. They now point rearward like the G14 pair. The archive check reproduced the original error and now verifies each lamp's mesh part, position and nonzero direction across the fleet. The separate warning beacon does not use this field.

**Flower Hill, v1 after the lamp correction.** The item loaded and spawned. On the player's run the controller requested zero rpm in 30 of 31 samples. The apparent shaft deflection grew as the boom lowered. The two angles added to about 48 degrees for several seconds. Treating the flex angle as a jam cut the drive even with the head raised. Every sample used nominal height or float. The boom reached its lower stop in float. A pine fell and shed its crown, leaving a 1,097 kg log. A later log fracture does not establish rotary cutting. The original simulation supplied zero flex during free rotation and missed this failure.

**V2 changes and offline checks.** Measure drum rotation relative to the head by projecting the drum's up vector onto the head's up and forward directions. Unwrap successive angles to estimate rpm. Limit commanded lead to 24 degrees and maintain a 40 rpm restart demand against a stationary drum. The simulator now turns a separate drum relative to a moving head and can pin it. At 30, 60 and 120 Hz it completed repeated turns from a raised start near the observed stall, held bounded lead when pinned, restarted on release and recovered from the boom's lower stop with no ground sample. The simulator cannot prove the game follows the shaft command.

The track mixer takes positive steering for a right turn. The keyboard order is now `Right / Left` like the stock tracked controls on this Mac. The three range shares are 36%, 75% and 100%, up from 24%, 55% and 100%. Rated power, top speed, traction and lift rate are unchanged. See [wheeled drive limits](mac-scripting.md#speed-ranges).

**Flower Hill, v3, December 16.** The player reloaded the M800. The shaft reached +55 and −55 rpm. One recorded jam triggered a lift and reversal, followed by restored motion and a return to working height. All 18 samples showed nominal clearance and none showed a pressure pulse. A pine shed its crown, leaving a 1,715 kg log. After the last M800 sample the game reported pine log breaks at 84 and 68 kN. Neither message identifies the tool or the log. These events cannot establish that the drum cut that pine.

**V4 drum contacts.** The [Mac contact and fracture investigation](mac-scripting.md#m800-wood-contact-and-fracture) explains why the v3 surface query could miss timber. Each engaged step now checks the returned drum contacts, including simultaneous ground and wood. The first timber hit per engagement triggers a trace even if pressure is blocked. `tree_steps` and `wood_steps` count steps with each label since the previous trace. Several teeth on one piece count once per step. `peak_force` is the largest individual raw timber reading in that interval. The game's fracture calculation combines loads over time. `sensor` and `press` describe the current step. An unavailable query disables the extra push. Power, lift limits, jam response, bindings and geometry are unchanged.

**V4 offline and pending checks.** At 30, 60 and 120 Hz the packaged controller handled mixed contacts, a brief hit while braking, release on loss of contact, other machines, head-only contact, missing queries and manual takeover. Neither grading controller uses the M800 surface query. In-game testing is pending. Compare a frame-only nudge, drum contact on a standing tree, then a pass over an isolated fallen log. Check the two counters separately from `press` and the game's break messages. Check frame rate and sensor availability under load. No direct engine call is enabled.

**Mac fracture prototype, December 16.** [Callback timing and cut calculation](mac-scripting.md#callback-timing-on-this-build) were checked offline. The Apple Silicon test recorders received the expected split and whole-piece arguments. AddressSanitizer and UndefinedBehaviorSanitizer reported no errors in the standalone tests. The actual game has not received a call. The prototype is separate from the M800 v4 installation and has no effect on the G14 or PS14.

**Mac observer, December 16.** The [drum and standing-tree investigation](mac-scripting.md#m800-drum-observer-and-standing-trees) separates root failure, crown loss and bare-log bearing. The arm64 monitor compiled and passed standalone callback tests with simulated records under AddressSanitizer and UndefinedBehaviorSanitizer. No game launch, runtime installation, felling or fracture occurred. All three rebuilt packages matched the installed vehicle files. The [fleet review](mac-scripting.md#terrain-readings-for-the-ps14-and-g14) covers independent measurements at the knife and blade tips.

## PS14 v21 loading gear and earlier relief

**Observed on Mac.** The v20 AUTO trace included near-stops with high cutting resistance. One sample showed 0.17 m/s and 367,492 absolute cut force. There was no simultaneous wheel dump. Earlier v17 snapshots showed substantial tyre sinkage and intermittent loss of rear wheel contact. Those snapshots do not establish the cause of the v20 slowdowns.

**Drive.** The PS14 adds an 8.00 first ratio ahead of the five existing forward ratios. At rated RPM, 5.01 km/h is close to the 4.99 km/h where 284 kW divided by speed equals 205 kN. This calculation ignores losses and slip. Both axles remain powered. The engine, rimpull limit, reverse, final drive and road speed are unchanged. Try tyre pressure 285 instead of 320 and friction 1.04 instead of 1.00 for a modest change on loose ground. The G14 already has a lower first gear and uses a different road transmission and blade relief system. No shared grade change was needed.

**AUTO.** With at least 70% forward demand, start the small lift after 0.12 s above 112,750 force below 1.10 m/s. A pin below 0.25 m/s with recent contact qualifies after 0.35 s. One brief light contact expires before it can trigger rescue. Hold the original reference through recovery to avoid stacking repeated 6 cm allowances. The spread interlock stays at 143,500. Hydraulic rates and manual takeover are unchanged.

**Offline comparison.** The 10-second cut at 60 Hz used the same resistance and traction limits for both controllers. At full pull, v20 to v21 travel rose from 8.49 to 9.65 m and stopped time fell from 0.28 to 0 s. Estimated swept volume fell from 2.19 to 2.13 m³. At 75% available pull, travel rose from 8.18 to 9.27 m, stopped time fell from 1.10 to 0.43 s and estimated swept volume rose from 1.66 to 1.94 m³. The v21 simulations passed at 30, 60 and 120 Hz. These tests isolate controller behaviour. They do not simulate automatic shifts, tyre deformation, traction changes or actual bowl fill.

**In-game check pending.** Compare a full-pedal pass on firm ground and in sand, checking first-to-second shifts, any wheelspin and whether the blade returns to grade. Compare sinkage, slip, wheel loads and gear in a dump taken under forward power. Confirm that the lighter cut still leaves enough material to spread.

## G14 v8 and PS14 v20 on rough ground

**Field evidence from G14 v7 and PS14 v19.** The player still saw occasional grader misses and found the scraper underwhelming on rough ground. Of 613 occupied G14 readings, 41 had elevation at or above 7.45° and at least one end more than 5 cm below the requested line. In one stretch the centre was over 3 m below target at full lift. This measures distance to the reference, not soil removed. No simultaneous dump established why that line was so high. Of 676 PS14 readings, 112 were taking up space behind the load, 38 were metering feed and 112 were retracting. These roughly one-second samples cannot measure actual discharge.

**G14 v8.** With tilt lock on, clipping both end speeds to maximum lift erased the difference needed for bank. Preserve the slope correction when lift saturates. If a clearance guard rejects the combined movement, allow lift alone only if it clears the machine and raises both ends. A sustained miss of more than 10 cm near full lift gives an occupied operator a warning after 0.6 s. The upper stop remains 7.6°. At a simulated 65 cm unreachable height request, the settled end-to-end error fell from 26.5 cm to under 1 mm. The height remained unreachable. Check approach from higher ground, recovery on leaving the hollow and safe motion near the bank limit.

**PS14 v20.** The rigid bowl cannot tilt. On a high ridge, ease the cut before a stall using the estimated depth, speed and resistance. This requires at least 70% forward input, two consistent ground readings, at least 15,000 absolute force, more than 15 mm of estimated penetration and a target buried by over 10 cm. The temporary lift is bounded to 35 mm above the current knife for that update. Stall relief and low-end protection still take precedence when higher. A loaded plate returning from a partial push can resume on the next confirmed hollow. Feed ramps to full demand in about 0.17 s with the original 0.39 m/s ram. Empty starts and completed strokes still require full return. There is no corresponding material control on the grader.

**Offline checks.** At 60 Hz on an eight-second simulated 30 cm ridge with a 1.6 m/s speed cap, v19 travelled 6.37 m, stalled 3.05 s and swept an estimated 0.83 m³. V20 travelled 9.40 m, never stopped and swept 2.12 m³. The test uses a simplified resistance proportional to cut depth. At 30, 60 and 120 Hz with zero or 100 ms of lift delay, v20 travelled over 9 m in all six cases. At 3 m/s across four 5.4 m hollows separated by 1.8 m ridges, peak plate travel increased from 0.58–0.59 m to 1.88–1.90 m. Swept volume and plate travel are proxies. The simulation does not model soil retention, discharge or wheel slip.

**Still to check in game.** Repeat that rough pass with AUTO continuously engaged. Inspect the depth left on each ridge, whether the knife hunts as contact varies and whether the partial return leaves room for the next load. Compare visible fill with `PS14-auto` readings for `biteLift`, `rise`, `stroke` and `action`. The Mac terrain estimate remains unverified. One isolated short hollow may still end before the plate reaches the material. Neither new controller has been driven in game. Power, gears, hydraulic rates, capacity and controls are unchanged.

## G14 v7 and PS14 v19 grade tracking

**Field report on G14 v6.** The blade visibly dropped and missed the selected slope. The Mac log showed tilt lock on for all six engagements. On two passes the native target started 1.25 m and 0.78 m below the edge. Those distances measure the initial demand. There was no simultaneous blade dump to establish how far it cut below the target. Elevation approached the lower stop at −7.47°.

**Controller changes.** The Mac grade calculation reports target minus actual height at the centre and actual minus target rise across the full edge. Both machines now use the same conversion to end errors. With tilt locked, v6 could lower an already buried end while chasing a large centre error. G14 v7 limits each end separately, follows gradual changes relative to the frame and accounts for available lift when calculating bank at a stop. Tilt unlocked still follows the centre. The PS14 cannot bank. Its knife estimate now subtracts cross error per metre from measured roll to recover road slope. The previous v18 simulation used the opposite sign in both the controller and the test.

**Offline regressions.** With one end below grade, v6 lowered it another 9 mm. In v7 it rose without dipping further. At the bottom lift stop, end-to-end slope error fell from 62 mm to under 1 mm. In a simulated wheel dip at 30, 60 and 120 Hz with straight and angled blades and 100 ms of delay, worst depth below target fell from 47 mm to 20 mm. These tests simulate joint movement and delay. Soil forces and in-game hydraulic response still need a field check. PS14 passed the revised bank, uphill, loading and discharge simulations.

**Reverse.** The six G14 reverse gears now span 5.89 to 30.52 km/h at rated RPM, previously 4.15 to 25.56. First reverse trades about 30% of wheel torque for speed at equal engine torque. Forward gearing, drive axles, power and hydraulic rates are unchanged. The PS14 uses a different transmission and has no reported reverse issue.

**Next drive.** Check the selected line and offset, then repeat a tilted approach and a wheel dip with tilt lock on. Compare the blade to the line at both ends and take an F8 dump during any visible miss. The occupied grader prints `G14-grade` once per second in AUTO with centre and cross errors in metres, joint angles, valve requests and cut relief. Verify reverse under load and the PS14 knife on a side slope. Neither build has had a live test yet.

## G14 v6 traction and cut recovery

**Field report on v5.** The player reports frequent hang-ups in AUTO, manual cuts and travel. The Mac log confirms v5 ran. There was no matching dump with axle or blade loads, so the relative contributions of slip, bottoming out and blade resistance are unknown.

**Drive.** The Mac road drive powers the axles after the steer axle by default. Its `four_wheel_drive` flag enables the first axle too, including on this three-axle layout. V6 enables that flag and shortens the first four forward and first three reverse gears. First gear at rated RPM goes from 4.81 to 4.15 km/h forward and 4.92 to 4.15 km/h in reverse. At 905 N·m peak torque the ideal first-gear force before losses rises from 149 to 173 kN forward. Real pull depends on available traction. The last four forward ratios, road speed, power curve, grip, brakes, collision geometry and hydraulic limits are unchanged. The PS14 already drives both axles through its different wheel drive.

**AUTO only.** The G14 uses measured drawbar elevation as a temporary lower limit, leaving grade sticks and the shared grade controller unchanged. At 70% forward demand or more, 0.18 s below 0.75 m/s with absolute cutting force at least 75,000 starts up to 1.2° of relief. Below 0.20 m/s for 0.45 s with recent contact, the limit can rise by up to 6.5° from the initial elevation, capped by the normal 7.6° stop. Tilt lock uses the circle and bank geometry to lift both ends. Manual bank stays fixed when tilt lock is off. Brake, reverse input, unseating or missing readings cancel relief. It cannot free a chassis resting on a ridge with the blade already clear. Look for `G14-auto easing` and `G14-auto pinned` in the local log.

**Offline results.** Both archives passed `python3 verify.py`. A synthetic five-second hard cut with the same assumed 110 kN available pull in both cases reduced time below 0.05 m/s from 4.68–4.70 s to 0.87–0.92 s at 30, 60 and 120 Hz. The blade rose 10.6–11.0 cm and returned to grade. This isolates the new lift logic. It does not simulate tyres, engine shifting or soil particles. With the circle turned 48°, the two locked ends lifted within 1 mm of one another in the simulated pinned test. Tests also cover interrupted force, repeated stalls, ordinary grading, manual takeover and float.

**Live checks pending.** Compare a raised-blade crest crossing and reverse start with a manual cut, then repeat under AUTO with the circle square and angled. Check steering under power, gear hunting, sustained rollback, excessive lift and whether the blade returns smoothly. Capture a dump while stuck if the grader still hangs up. The scraper keeps its existing bowl-specific relief and the same v18 archive.

## G14 v5 Mac compatibility

**Evidence.** The Mac log recorded the v3 delivery on Valley and a back-on-its-wheels event 667 ticks later. There was no matching physics dump to identify the first impulse. Removing stacked pivots, extra roll compliance and overlapping shapes is a plausible fix. The game can filter contacts between linked bodies, so the overlaps alone do not prove the cause.

**Loader checks.** Diagnostics in the installed Mac executable (Steam build 27366926) specify Y, Z, X order for a gimbal’s ram axes and reserve solver settings on soil tools. The v4 grader declared Y, X, Z and set a solver override on the cutting board. The previous Lua stubs accepted both. V5 puts swing, bank and elevation in native order and lets the engine configure the cutting board. End speed mixing, clearance prediction and viewer transforms now use the same rotation order. The chassis and internal links keep their v4 solver settings. Both packages get the loader checks. PS14 v18 already passed and its package is unchanged.

**Offline only.** The new checks caught each v4 conflict independently. Both v5 and PS14 v18 passed `python3 verify.py`. At rest the nominal mass including wheels is 16,763 kg. On level ground with the rear support at the tandem midpoint, about 30% of the weight rests on the front axle. The blade starts 14 cm above the wheel plane. All seven scripted valves stayed neutral for ten seconds at 30, 60 and 120 Hz. Opposite-end drift during individual end control stayed below 0.13 mm, including combined lift and bank. The viewer and simulated edge heights agreed at neutral and both 82° banks. These checks cannot reproduce the game's contact solver or prove a stable spawn.

**Live test pending.** Try a new G14 on flat ground in a spare save. Leave it untouched for 15 seconds, then check idle, steering, frame articulation, lift, bank and grade hold. Preserve a backup before opening Valley with a saved v3 grader. The Mac loader has a fallback for changed mod joints that may restore them at rest.

## G14 v4 spawn stability

The v3 grader bounced and spun immediately after spawning on Mac. At rest, five pairs of boxes on separate bodies overlapped. Three involved the small bodies stacked at the drawbar ball. The other two were the saddle against the spine and the circle against the yoke. The circle also intersected the bounding box around the curved moldboard. The game may filter contacts between linked bodies. These findings alone cannot identify the cause of the instability.

- One three-axis gimbal connects the drawbar directly to the spine. Its axes still turn in swing, elevation, bank order. The two former pivot bodies contribute 255 kg to the drawbar. Total body mass stays at 15,479 kg, plus six 214 kg wheels. The controller reads the three qualified axis names.
- The front axle oscillates and the walking tandems pitch. The frame pin now turns only in yaw, removing the second roll mechanism and its stiff centring spring. The frame ram uses the existing pump and bend input with the same 20° stops, 11°/s rate and 312,000 N·m limit. Check simultaneous steering and blade inputs under load.
- Internal links have separate collision bounds and ground contact disabled. Both chassis sections and the working blade retain ground contact. The solver uses 40 velocity and 8 position steps. Tyre frequency changed from 4.7 to 3.5 Hz and damping from 0.66 to 1.0. Engine, gearing, grip and blade rates are unchanged.
- PS14 v18 has a single tractor-to-bridge roll joint and no stacked drawbar pivots or oscillating front axle. Its tractor and bridge boxes overlap slightly at the hitch, which also occurs on a machine that has driven successfully. Leave the scraper unchanged.

**Offline checks.** The neutral-pose test detects the six overlapping bounds in v3 and none in v4. It checks the wheel plane, ram bindings, mesh frames and pin parents. With no input, the seven scripted valves stayed neutral for ten seconds each at 30, 60 and 120 Hz. Both 82° bank poses and the grade tests passed. The offline viewer passed its pose and control checks. These checks do not simulate ground contact or the game's constraint solver.

**Mac check pending.** Back up the profile. In a separate test save, buy a new grader on level ground. Observe ten seconds before starting the engine, then idle, roll forward, steer, articulate and lift the blade. Check grade hold last. Record which step first causes movement if it recurs. The vehicle ID is unchanged, but v3 saved joint state may be incompatible. Check an older vehicle only on a backup copy.

## PS14 v18 knife reference and discharge

**Offline only, 15 December 2026.** The [v17 Valley drive](#valley-road-drive-with-ps14-v17) provided the evidence. Dirt Town stayed closed for v18. Vehicle IDs, rig, flow, capacity and power are unchanged. The G14 has a short board with independent bank control and no scraper pan or ejector. Its controller and the shared grade loop are unchanged. Both packages passed `python3 verify.py`. Check the G14 reference on a slope before attempting any correction there.

**Knife position.** The Mac calculation compares the knife with corners in the centre plane of the bowl boxes. Use the world height of the lowest sample plus native error to reconstruct its target. Estimate longitudinal slope over 0.55 m with the same reference, removing the cross-slope component. Translate that target to the knife centre. At a contact change, allow three updates for an inconsistent target to settle. The lower end of the knife gets a separate lift allowance. Exclude that lift and stall relief from the terrain deficit. The horizontal terrain correction assumes locally parallel ground and survey. The Mac terrain query still needs a live check.

**Valley reconstruction.** For 12 prior poses, reconstruct native error from recorded held height and transformed bowl geometry. Derive crossfall from the stick segment and simulate a 1.5 m approach to learn slope. With each attitude held constant, 10 centre targets were within 1.2 cm of the stick line. Two on the 15.44% climb missed by 38.6 and 38.8 cm. The rear floor and mouth were within 4 mm vertically and the held height agreed with the rear floor. Simulating a change from rear floor to mouth immediately before those readings brought both within 1 cm. The intervening frames were unavailable. These results test target arithmetic under assumed motion. They cannot establish cut depth, final surface height or the timing of the native reading in play.

**Regression tests.** At 30, 60 and 120 Hz, `tests/knife.lua` uses the shipped collision boxes on level ground, a descent and climbs up to 25.47%. It checks pitch, roll, three stale readings across a change of reference, a player offset, re-engagement and false feed on finished slopes. `tests/fill.lua` simulates a 3 cm cut over roughly 2.1 m, ten seconds of parked ram vibration and a four-second jam. The plate reached 2.462 m and returned home. The 120 m profile reached 2.24–2.25 m. `tests/cut_load.lua` checks pulsing force followed by wheelspin with zero force, lift above 46 cm and subsequent return to grade. These tests simulate hydraulic movement and contact signals. They do not simulate grains.

**Next live pass.** Keep AUTO on through a moving cut, a long hollow and the steep stick line. Compare the logged native and centre errors, slope and actual plate travel. Check for early lift on banks, missed short hollows, unexpected pushes after spillage and repeated stalls. Loading evidence is lost on disengagement. The first 1.5 m of plate travel can move a full load sooner than a partial one. Compare actual material at the lip before and after the push.

## PS14 v17 load before spreading

**Valley, v16.** The first downhill samples showed an open apron and a fully extended 2.500 m ejector. After 24 periodic samples the plate was still at 2.482 m. A later partial return reached 2.108 m before a hollow sent it forward again. The controller needed continuous high ground to retract and had no evidence of a load before extending.

**v17.** Each AUTO engagement starts with a complete return and an empty estimate. The [spreading guide](PS14-auto-eject.md) describes the estimated cut volume, 0.75 m³ threshold and debit from actual ram movement. The G14 has no loading mechanism. Both vehicles retain their standard drive controls because the [native range input](mac-scripting.md#speed-ranges) belongs to the tracked drive. Only the PS14 controller and manifest changed in the archives.

**Offline, 15 December 2026.** Both archives passed `python3 verify.py`. At 30, 60 and 120 Hz, the fully extended plate came home through alternating dips and short cuts. A 22-second empty run in a hollow produced no extension. A small simulated load advanced the plate 0.363–0.379 m after a four-second jam, then it returned on the same low ground. The 120 m cut and fill profile still produced 2.105–2.111 m of peak travel. Brake, reverse, repeated stall relief, uphill tracking and manual takeover passed.

### Valley road drive with PS14 v17

**Live on Mac, 15 December 2026.** Drove approximately 247 m along the existing stick line through the trees and up the hill. AUTO ran through the first rise, dip and steep climb with stops and manual interventions. The last stretch was a manual haul with the bowl raised. All 28 stick records matched between the first and last diagnostics. The selected offset stayed at zero. The drive changed the ground.

**Uphill reference.** Interpolate the stick elevations along the road segment at the XZ coordinates of the bowl body reference, which is the configured knife centre. Separately transform the bowl collision box corners into world coordinates and evaluate the same line at the lowest corner. These samples are from the 25.47% climb. All heights are in metres.

| Speed (m/s) | Grade at knife | Knife centre | Native held height | Grade at lowest bowl corner |
| ---: | ---: | ---: | ---: | ---: |
| 1.90 | 5.143 | 4.876 | 4.339 | 4.345 |
| 2.73 | 10.300 | 9.989 | 9.539 | 9.551 |
| 0.00 | 11.946 | 11.536 | 11.199 | 11.186 |
| 1.15 | 16.115 | 15.585 | 15.380 | 15.384 |

The held height tracked a point near the rear floor roughly 2.95 m behind the knife on these samples. The difference persisted when stationary. During substantial roll one sample put the centre 0.58 m above design and the low end about 0.02 m below. The reference can change with pitch and roll. A fixed lift offset would be unreliable. These are blade positions, not final surface elevations. The evidence concerns native grade hold. The terrain query is a separate measurement. Check the G14 board independently before changing shared control.

**Loading and discharge.** The plate returned from 2.50 m to about 0.013 m at the start. AUTO did extend briefly in a hollow, reaching 0.237 m in one sample, then retracted despite an estimated 0.244 m ground deficit. In a deeper dip the estimate was 0.19 m³ with about 1,299 particle centres in the bowl. Of those, 1,026 were within a metre of the mouth. A manual moving push to 2.278 m left 38 inside and 884 ahead of the lip. The count uses the bowl bounds described in the v13 section. It cannot establish the final volume placed or how evenly it spread.

Farther uphill the estimated load was only 0.35 m³ near a stop with about 11,700 particles inside. While parked, the reported stroke stayed around 0.010 m and the estimate fell to 0.23 m³. The controller subtracts every positive stroke change, including oscillations without a feed request. A short stroke also spends the estimate crossing empty space behind the load. Validate actual contact with the load before treating ram motion as discharge. The game exposes no verified retained volume sensor.

**Stall recovery.** At full pedal a pinned sample showed tread speed 3.37 m/s, ground speed near zero and a rear wheel without contact. Requested relief near 5 cm failed to free it. Manual lift restored progress. Future checks should cover sustained loss of progress with intermittent cutting force, changes of grade reference, a partially loaded bowl and a stationary vibrating ejector. No controller changes were made during this drive.

## PS14 v16 uphill tracking and spreading

**Valley observations with v15, 15 December 2026.** The stick line climbed 1.64 m over 20.37 m. Only three of 224 periodic AUTO readings showed positive feed. Of 39 readings with a 7–45 cm deficit, 20 had nonzero cutting force and 25 had more than 3.5 cm of grade error. Those groups overlap. Another 41 readings exceeded the 45 cm deficit limit. The roughly one-second samples can miss brief motion. They show why several feed conditions failed together. They do not establish a fore-aft measurement error or the volume delivered.

**Changes.** The PS14 uses the change in trunnion angle to separate knife movement from a rising grade relative to the chassis. The filtered rise rate adds up to 55 mm of lift demand. Stall relief takes priority and missing angle data disables the correction. The [ejector](PS14-auto-eject.md) uses estimated ground clearance independently of error against grade. It meters at all forward speeds and retracts only over sustained high ground. The G14 has different linkage and no ejector. Its archive and the common grade controller are unchanged. Only the PS14 manifest and controller changed in the package.

**Offline v16 checks.** Both packages passed `python3 verify.py`. At 30, 60 and 120 Hz the PS14 lifted and resumed grade and feed after three stalls per engagement. The 60 Hz synthetic cut spent 0.28 s below 0.05 m/s with relief and 3.50 s without it. On an 8.05% ramp at 2.5 m/s with the chassis held level for two seconds, peak edge lag dropped from 52.8 mm without trunnion feedback to 18.5–23.1 mm with feedback. Tests covered forward speeds from 0.01 to 11.1 m/s, contact over hollows, a buried knife and a jammed apron. On the same 120 m profile as v15, the ejector advanced 2.105–2.111 m and returned to within 15 mm of home.

**Open field checks.** Confirm real uphill tracking, delivery under load and recovery on soft ground. A simulated 1 m trailing sensor on a finished 8% climb produced up to 196 mm of false ram travel in five seconds. The simulated offsets of zero and 0.5 m produced none. The effective terrain sample position remains unverified. The game can limit ram speed under shared hydraulic demand. The tests measure stroke, not soil placement. No v16 drive was performed.

## PS14 v15 automatic cut and fill

**Offline at release, 15 December 2026.** The [operator guide](PS14-loading.md) replaces the separate stopped and rolling procedures. A single native grade engagement now manages the gate and pusher in both directions. The controller samples clearance against the original grade error before applying temporary stall relief to the inverted lift valve. It can requalify after braking, reversing or an unreliable sample. A manual implement lever releases the hold. The G14 shares grade response and manual takeover checks. Its blade has no bowl, apron or ejector. The shared core, G14 package, vehicle IDs and all physical ratings are unchanged.

At 30, 60 and 120 Hz the packaged controller crossed a simulated 120 m profile at 4 m/s with two 12 cm ridges and one 12 cm hollow. The ejector advanced once, reached 0.902–0.904 m and retracted to within 15 mm of home on the second ridge. A separate cycle began with a closed apron and fully extended ejector, cut, spread, cut again, closed on a level stretch and resumed spreading. The tests model ram travel, not soil volume or traction in sand. A jammed gate prevented extension. The 60 Hz heavy-cut model spent 0.28 seconds below 0.05 m/s with relief versus 3.50 seconds without it.

**Outstanding.** Verify native apron requests and retraction, loaded delivery rate, operation at the 5.5 m/s ceiling and steering on soft ground. The game exposes no verified bowl volume. An artificial 1 m trailing sample on an 8% climb still produced 144 mm of false ram travel in five seconds. No such separation has been established in-game. The measurement rejects an exact zero terrain height because it matches the missing-provider fallback.

**Earlier v14 river drive.** A roughly 29 m pass collected a mix of dirt, gravel and sand. The scraper reversed about 42 m with material aboard. One sharp dip left the edge nearly half a metre below the target. A steep riverbank required recovery. The far sand bank and an in-game G14 drive remain untested. These observations predate v15.

## Offline results for PS14 v12 and G14 v3

Mean absolute height error while the target was moving, averaged equally across 54 profiles for each machine.

| Vehicle | Previous | Updated |
|---|---:|---:|
| PS14 with auto-eject disarmed | 16.17 mm | 12.17 mm |
| G14 with circle centered and cross lock off | 18.97 mm | 14.51 mm |

Each profile moves the target for two seconds, reverses for two seconds and holds level for four. The test uses ±3, ±6 and ±9 cm/s at 30, 60 and 120 Hz with nominal delays of 0, 50 and 100 ms rounded to ticks. Each individual profile improved. Final-second absolute error was below 3 mm. Separate tests cover locked cross-slope, clearance, float, missing signals and automatic ejector operation.

This measures controller response to synthetic inputs on fixed supports. Vehicle pitch on uneven terrain, soil flow, tyre flex, shared hydraulics, game API behavior and save compatibility need verification in Dirt Town.

## Mac API investigation and offline experiments · 15 December 2026

The [native API inventory and first live checks](mac-scripting.md) cover Steam build 27366926. Run `python3 verify.py` to reproduce the simulations at 30, 60 and 120 Hz. The API investigation used v12 and G14 v3. The original v13 results below are historical. The suite now runs the packaged v17 controller. Vehicle physics parameters remain unchanged.

- **Hydraulic interruption.** Both vehicles had zero lift motion for 0.5 s, then 25% movement for 2 s. The target reversed before full movement returned. Worst absolute error in the last half-second was under 3 mm for both. This restricts motion after the valve request and does not model pump pressure.
- **G14 crossfall.** In 36 simulated combinations of a 2% crossfall, ±6% climb, blade angles of 0° and ±40°, two assumed cross-error scales and three tick rates, the largest final end error was 4.96 mm or less. Check the actual cross-error scaling in Dirt Town.
- **PS14 terrain sampling.** At 0.8 m/s across a finished ±8% grade, the ejector stayed still with a co-located clearance sample and with a 0.5 m trailing sample. A deliberately displaced 1 m sample on the climb produced up to 144.2 mm of ram travel in five seconds. A metre of separation on that slope creates an apparent 8 cm shortfall, enough to pass the 7 cm feed threshold. This is a sensitivity test. The installed game has no demonstrated one-metre offset.

### PS14 v13 intelligent loading trial · 15 December 2026

[Loading instructions](PS14-loading.md) cover arming, manual takeover and local calibration. The PS14 alone adjusts the error supplied to the shared grade controller during an armed loading pass. It issues one inverted lift request per tick. A rolling start excludes fill calibration until AUTO is released. The physical model, control IDs, grade sticks, power, stroke limits, pump rates and G14 are unchanged.

`tests/cut_load.lua` now runs the packaged controller twice with the same unmodified grade signal. Only the apron position at AUTO engagement differs. It reads dry body mass (30,800 kg), rated power (284 kW) and rimpull (205 kN) from the package. The test assumes a 10 cm bite, 1 m/s speed limit, constant drag of 8% of rimpull and cutting resistance proportional to depth. Four of ten seconds use 120% of rimpull at full depth, otherwise 45%. This is a timed load, so both variants face it for the same duration.

The test uses synthetic drive demand above 90%, resistance above 70% of rimpull and forward speed below 0.7 m/s for 0.2 s. Relief rises at 60 mm/s up to 60 mm and decays at 25 mm/s. The controller applies this offset internally. No actuator, stick or save gets an extra command. The G14 keeps the requested finishing grade throughout its own tests.

| 60 Hz synthetic pass | Fixed target | Temporary relief |
| --- | ---: | ---: |
| Time below 0.05 m/s | 3.50 s | 0.58 s |
| Travel in 10 s | 6.11 m | 7.93 m |
| Peak edge height above target | 0 mm | 36.1 mm |
| Geometric volume swept | 1.83 m³ | 2.16 m³ |

At all three tick rates the model reduced time near a stop, left a shallower cut in the hard section and returned within 3.1 mm at the end. Returning to grade later still leaves material behind on the earlier section. Swept volume ignores material loss, fill capacity, changes in traction and added mass. Drive demand is a proxy derived from assumed resistance. No native wheel-slip signal was established. The rolling start makes this a field trial. Check the native cut force units, timing, drive load and thresholds on a fresh solo site before relying on it. The [live cuts](#ps14-v13-loading-and-spreading) below did not reproduce the simulated relief. Offline tests also cover missed sensor reads, handoff, the 60 mm limit and repeated AUTO engagements switching between loading and spreading.

## Flower Hill drive on Mac

On 15 December 2026, Steam build 27366926 loaded PS14 v13 and G14 v3 and listed both at the station. The existing tutorial save restored the seated operator in the PS14. The game kept the scraper in place but reset its joints to rest because the saved joint layout had changed. After a normal save and relaunch, all 15 machines loaded without another joint warning.

The PS14 moved forward and backward, articulated under steering input and set its parking brake. After reloading, the apron opened and closed and the scraper drove and parked again. The G14 still needs a drive.

For repeat tests on the configured Mac, read the local `Dirt Town Playtest/README.md` in Application Support. Refresh the launch bundle before starting Skydive. Check the tutorial job ticket and live key bindings each time. The test uses the normal player profile.

### PS14 v14 on Flower Hill

**Mac drive, 15 December 2026.** The two existing sticks and the normal apron, ejector and lift controls were used. In the first round a −2 cm pass kept zero relief. A −18 cm pass collected material and ended against a parked loader. That stop had little cutting force and is excluded from the soil stall results. A −38 cm pass triggered relief at 1% drive load, then dropped out as the scraper rocked backwards. The final controller tolerates brief rebound under forward input and accounts for a pinned edge up to 55 cm above target.

**Repeat on the installed controller.** Two −38 cm passes triggered relief. One stopped briefly and reached 0.62 m/s before braking returned the scraper to grade only. On the other, speed rose from 0.09 through 0.46 and 1.48 to 1.75 m/s. Requested offsets at those samples were 26.1, 83.7, 43.4 and 0 mm. The measured edge was 123.5 mm above target on the last sample. Manual lift released AUTO. These passes used reworked ground, so they establish operation but cannot quantify a productivity gain.

**Ejection.** The 0.48 m rotated frame correction and a clearance check let the PS14 arm over a hollow. A loaded pass at +12 cm entered feed with an estimated 0.398 m gap. The game logged 24 mm extension at 1.18 m/s and the parked diagnostic showed about 40 mm. Feed stopped outside the speed or grade range. Rough starts sometimes rejected calibration, and the ram stayed back when the scraper could not advance. Manual extension and retraction remained available. Sustained placement accuracy, slope behaviour and the horizontal sample location remain open. A short ram stroke alone cannot establish the volume spread.

**Offline checks.** The 60 Hz synthetic cut reduced time below 0.05 m/s from 3.50 to 0.28 s and increased travel from 6.11 to 8.49 m. Peak relief was 57.3 mm. Tests also replay low drive load, a buried target, rollback, rotated bowl readings and a pre-existing hollow at 30, 60 and 120 Hz. The G14 has neither the PS14 knife reference nor its loading mechanism. Its shared grade tests passed unchanged. It still needs an in-game drive.

### PS14 v13 loading and spreading

A second session on 15 December 2026 ran for about 22 minutes on the existing Flower Hill tutorial. Two red road sticks 8.47 m apart marked 7.62 and 7.58 m on ground reading 7.68 m. The passes shared a lane beside the gravel pad. Excavation, spreading and wheel ruts changed the surface between runs. Offsets are relative to the stick line, not measured cut depths.

**Load assist armed seven times and never lifted.** All 36 periodic samples reported zero requested rise. The controller emitted no first-lift event. Braking cancelled six passes. Manual lift released grade on the other. Coasting through engagement produced ordinary grade hold. The forward key must still be down when AUTO engages.

| Offset | Live observation |
| --- | --- |
| −2 cm | Cut force reached 197,970 at 0.90 m/s. |
| −14 cm | The lifted load included dirt, gravel and road mix. |
| −28 cm | Stalled at full forward input. Four samples ranged from −0.04 to +0.07 m/s with cut force 215,135–258,076, pump load 100% and drive load 21–54%. |
| +18 cm | Light pass. Manual lift released AUTO while moving. |
| −18 cm | At 2.66 m/s the recorded bowl reference was 7.426 m, matching 7.606 m minus 0.180 m at that instant. |
| −28 cm repeat | Crossed the reworked lane. One wheel lost contact in the captured frame. |
| −40 cm | At 2.55 m/s the recorded bowl reference was 7.382 m against a 7.189 m target. One wheel was off the ground and another reported 0.891 slip. |

During the stall the recorded bowl reference was 7.603 m against a 7.350 m target. Raising the offset by 6 cm and then another 12 cm left the requested edge below that reference. The machine advanced less than a centimetre across both attempts. Manual lift freed it. The 90% drive-load gate excluded every sampled stall point. Small negative speeds also reset the timer. Before tuning, test detection using sustained force, forward demand, near-zero progress and the actual edge error. Compare matched approaches on fresh ground. The G14 shares the grade controller but has no scraper relief gate.

**Hauling and unloading.** Estimate retained material by transforming each diagnostic particle into the bowl frame using its recorded pose and counting centres within ±1.46 m across, 0.09–2.00 m above the lip and 0–2.85 m behind it. These counts approximate occupancy and do not measure tonnes, volume or rated capacity. On one run the count changed from 2,983 to 2,972 over a 14 m reverse haul, then to six after moving discharge and full retraction. An earlier stationary discharge left about 182 near the lip after backing off and retracting. Loads and ground differed. The ejector reached 2.50 m and returned to zero.

**Automatic ejection.** Two stationary trials failed to settle on disturbed ground. At +20 cm offset, script bowl Y fell 230 mm while edge error changed by 150 mm. The 80 mm mismatch exceeded the 25 mm tolerance. The settled script Y was 7.368 m and the subsequent diagnostic bowl reference was 7.846 m, close to the 0.48 m configured origin difference. Check coordinate frames and sample timing on a flat reference patch before changing calibration. Check the G14 board reference separately. Manual ejection remained available.

Manual raising and lowering both released grade. The closed-apron start kept ordinary grade hold. The final save retained both sticks, with the scraper parked, AUTO off and offset zero.

## PS14 v11 · moving bail and fixed push pads

New and fully raised correspond to zero degrees. Positive rotation about the local X axis lowers the bail. The body, joint, pump consumer, control and mesh parts are appended so existing identifiers and joint order remain intact. The tractor gives 180 kg to the new bail body. Rated engine, drive and cutting systems are unchanged. The foremost fixed cushion bottom moved from 0.739 to 1.020 m in the neutral frame. Other parts of the machine sit lower. This number only describes the leading face.

`tests/bail.py` reads the packaged mesh anchors and shape tables. It checks cylinder extension, stow, clearance throughout the swing and ten raised-bail push positions and first contact in ten straight-line pull positions. It assumes rigid wheels on level ground. It does not establish contact forces, retention over bumps, multiplayer stability or save compatibility. A parked PS14 v13 cycled the bail down and back up on Flower Hill. Two-machine contact remains untested. The G14 has no corresponding coupling hardware. Its controller and clearance tests still run in the combined suite.
