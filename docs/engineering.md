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

## Prairie Crew prototype

[Operator guide, external build and test boundaries](crew.md). The CF5E3BC2 Mac adapter passed its five-operator synthetic host, including manual handoff and the first truck approach. The quick-order build adds two cab-based terrain picks, a fixed private pile polygon, paired operator handoff and single or repeating trips. The synthetic host passed overlapping orders, partial-load dispatch and temporary job removal with saved links intact. All 94 requested loader symbols resolved locally. Test mouse picking and bed alignment in a real cab first. The loader accepts two observed stock bucket classes. The fleet passed python3 verify.py --retail for nine archives. The optional R30 Rapier bed was skipped. Live crew driving, loading and grading remain unverified.

### Driver audit

The private CF5E build remains staged outside the game. The Mac host and signed library build passed with all 94 required loader symbols. The host also passed with AddressSanitizer and UndefinedBehaviorSanitizer enabled for the adapter and backend. The full fleet passed `python3 verify.py --retail` for nine archives. The optional R30 Rapier rock bed was unavailable. No live crew session ran.

| Failure or uncertainty | Change and offline evidence |
| --- | --- |
| A driver could interfere with a manual seat between wake and step | Recheck assignments before the hooked control call. Synthetic tests cover a late switch, owner change, held inputs and a same-address site tick rewind. Unknown sites and hook failures suspend work. |
| One truck could consume the next truck’s replan interval | Replace the shared cooldown with one per operator. Exercise independent timers, equal-distance pickup priority inside and outside the 8 m bay and occupied stops. |
| Returning to a pickup could cause repeated turns and missed approaches | Two of the three initial layouts failed to complete two loads within 210 simulated seconds. Quick pickups more than 6 m behind the truck along the stop axis now permit a backing approach. The controller completed 33 two-load cases at 30, 60 and 120 Hz, plus 120 at 60 Hz spanning 12–150 m longitudinal spacing, three lateral offsets and four starting headings. |
| A motor working against rollback could look productive | Measure signed progress. Portable tests cover 54 forward, reverse, rollback and stationary combinations, plus 8,192 wheel-line washout probes over 64 directions. The 45 s progress limit can pause a legitimate long detour. |
| Rocks, walkers, traffic and machinery near endpoints | Check the direction of travel independently of the route search. Include articulated hauler rears and attached loader tools. Local dump inspection of 372 distinct rock keys above 0.025 m³ gave a maximum bounding-box half-diagonal of about 1.058 times the cube root of volume. Use 1.1 with a 20 m cap. This is a conservative circle estimate for that sample. Only active body handles are located. |
| A loader could back up unchecked or keep scooping without transferring | Test all eight moving loader stages with a walker, plus an obstacle behind, missing tool, lost receiving truck, no measured load gain and repeated empty scoops. The guard also checks the stock bucket class. The host also rejects an out-of-reach excavator transfer, a departed truck and traffic at both ends of a dozer. Swing, blade contact and real clearances still need trials. |
| Premature departure, tipping off target, driving with a raised bed or false completion | Exercise partial dispatch, loss in transit, a misaligned bed, occupied dump, jam and retry, failed lowering and invalid telemetry. The truck holds the brakes during tipping. Residual mass must be at most the lesser of 5% of the starting load and 50 kg. Bed angle must be within 0.07 radians of down. |
| Assumed vehicle offsets | `tests/mac_cf5e.py` executes the retail debug argument preparation at 0x100b82e6c through the branch to 0x100b82efc, stopping before formatting. Four synthetic field sets verify tip radians at +0x13f4, gate radians at +0x1204 and kg at +0x140c. This does not execute the hydraulic or gravel simulation. |

The external host runs from `native/build_crew.py`. Its moving runs use the actual driver and planner with a synthetic articulated axle, steering rate, resistance, braking, payload and bed motion. They use an open flat test surface. Queue and fault fixtures isolate individual decisions. They do not establish a field success rate. The command-line fleet verifier separately runs portable navigation checks and selected retail calculations.

For live validation, start with an empty truck and manual handoff. Then test a weighed partial load, a repeated pile shuttle with a loader, two trucks waiting at a shared bay and a blocked return path. Record actual payload, bed angle, stopping distance, clearance and frame time. Repeat on graded shoulders and sand. Check dozer pivots and excavator swing separately. Keep clear of walkers, bridge edges and water. Check the water threshold under changing flow, bridge support, overhangs, long logs, inactive objects, tool reach, abrupt changes of direction, performance on dense maps and real traction. The crew cannot prove where spilled material landed.

### Offline sensor and load tests

The CF5E adapter remains staged. The evidence below separates retail calculations on synthetic memory from controller tests and actual vehicle operation.

| Area | Evidence and decision | Remaining limit |
| --- | --- | --- |
| Water | The retail open-cell diagnostic reads depth through 0x100626f44. The plugin checks the executable UUID, routine signature, grid bounds and backing buffers before calling it. Isolated tests cover six texel sizes, wet and dry surface reconstruction, direct depth fallback and pending cell overrides. A synthetic river forced a detour for both truck and loader. A flooded barrier blocked the truck. An inner tread sample caught a wet cell missed by three lines. | The 0.12 m cutoff is a crew policy. There is no load-bearing bridge query. A dry result can miss a gap and a wet result can exclude a deck. Sampling can miss a narrow patch. |
| Tool and roster identity | Across 105 archived site dumps the loader used `large_loader_bucket` or `large_loader_2_bucket`. Read the full stock class name at +8. A 15-character display name loses the suffix. The game diagnostic at 0x100b81450 reads the stowed byte at +0xa1. The route search and immediate clearance test exclude stowed entries and the carrier’s own attached tool. A detached tool is an obstacle. | Other tool classes stay ineligible. Stowed actors becoming active between callbacks still require a live check. |
| Wheelspin | The retail diagnostic extracts contact, sink, depth, slip, lateral slip and slip velocity. The ARM fixture verified six wheels and the out-of-range fallback. The controller uses contact, absolute slip above 0.5 and absolute slip velocity above 1.5 m/s. At least two and at least half the contacting wheels must agree. Above 0.45 s the travel demand is capped at 60%. Above 4 s it pauses. Missing channels leave the signed progress test active. | These are starting thresholds. The tests verify the data path and response. They do not reproduce actual soil forces. |
| Bucket load | At three headings the backend counted 300 live grains inside a synthetic bucket among 900 live, inactive and spilled grains. A separate check pauses after a transfer without a measured payload gain. | The host supplies grains and motion. Penetration, spillage, hydraulic timing and material settling require physical trials. |
| Crossing traffic | Up to 256 roster entries get a one-second straight projection from successive positions. Seat changes, stale slots and implausible jumps cancel the projection. Current occupancy still applies outside those slots. Tests cover a crossing walker, movement away, slot change and teleport. | Prediction assumes continuing velocity. Sudden turns, articulation, swing and vertical separation can produce a miss or an unnecessary stop. |
| Forest cost | The scan reads at most 4,096 records per site step and republishes only a complete map. The first survey holds work until ready. The next map reuses storage while the last one remains available. The 100,000-tree synthetic benchmark took 25 batches per pass. Four local optimized passes measured a maximum batch of about 0.6 ms. | This benchmark excludes pathfinding, rendering and game physics. Trees or rocks moved during a scan can be stale until a later pass. |

To repeat the optional scan benchmark from the repository root, run `c++ -std=c++17 -O2 tests/crew_dense.cpp -o build/crew_dense && build/crew_dense` after creating the build directory. No player data or game process is required.

### Unmarked routes

The private build intercepts the pinned backend's grid costs, final hauler plan, arrival and travel controls. The loader's search caches its soil and obstacle multiplier per cell for each search. The truck uses the original material and density cost, checks the shoulder materials and rewards recent player travel only on relatively smooth, low-gradient ground. Terrain checks include the start and the compulsory final alignment. The final sweep samples five lines at intervals up to 0.6 m. Hauler lateral limits start at 19% loaded and 25% empty. These values need driving measurements.

On CF5E3BC2, the value at site +0x162fc is used as a tick in the fleet. The executable writes a base plus loop index there in the replay path at 0x10084bf54. Testing two low bits of that value for guest status was inappropriate. Crew now relies on the local roster and drops assignments when another owner appears. The fixture runs 120 consecutive tick values and separately checks owner changes. This is still a solo prototype. Roster ownership alone cannot detect every network session.

The rock and timber scan follows the CF5E physics body lookup at 0x100353150 and 0x100f00468 and checks the generation before reading a centre. Its circles are estimates. A refresh starts every 60 site ticks during driving jobs when the previous pass is complete. Invalid handles are skipped. Profile this scan on a forested map. Look for dormant objects missing from the physics roster, partly buried rocks, articulated tail swing, bridges and water. The loader can still disturb a pile during the intentional final bite.

The isolated host rerouted around ruts, loose sand and a collapsed shoulder, rejected ruts extending into the final line-up, braked for changed terrain, and remembered a simulated stall. The loose-sand case supplies synthetic ground columns to the actual backend material reader. No vehicle was driven live. The external build and signature checks passed, as did python3 verify.py --retail for nine archives. Optional R30 Rapier bed skipped.

## Prairie Switch on foot

On CF5E3BC2 the loader returns the walker as the controlled roster entry when the player is on foot. Removed the early return that discarded the request in that state. The existing seat filter, owner check and native entry call still apply. A missing or stale controlled slot cancels the request. No previous seat is cached across exits.

The loader SDK callback test covers entering in either direction, skipping a foreign owner and an unavailable seat, one or zero eligible destinations, refusal, an open menu, normal boarding during a pending request, the first camera cut and the following consecutive tap.

All nine vehicle archives passed `python3 verify.py --retail` with the Mac loader SDK. The optional R30 rock-bed test was skipped. The installed plugin passed signature and byte checks, and all seven seat and camera signatures matched the installed executable. Live on-foot entry still needs checking after a modded launch. Try both brackets while walking, then step out and check that the usual on-foot tools still work.

## D9 v26

The installed Mezzgo D11 v2 was a reference for the native drive, float and cab APIs. All new scripts and geometry are original. No changes to the fleet plugin, shared grade code, vehicle IDs or controls.

**Tracks and steering.** Both physical and drawn shoes grew from 610 to 710 mm, retaining the 2.25 m gauge and 84 mm grouser. Each push arm and its fittings moved out 56 mm. The nominal full-contact pressure calculation in tests/d9.py drops from 117.4 to 100.9 kPa. Actual sinkage depends on support and compaction. Power remains 328 kW and rimpull 965 kN. First-range track speed is unchanged. The native turn and pivot limits are 0.43 and 0.57 of top speed. The CF5E3BC2 motor fixture checks both directions in three ranges, with either belt stopped or counter-rotating. This measures requests at settled stroke without ground resistance.

**Blade.** Lift, yaw, roll and pitch relief torques are 1.32, 1.28, 0.61 and 0.90 MN m. Rates are unchanged. Simultaneous full lift and tilt use about 95% of each valve command under the 326 kW worst-case budget. The 2.5 s float approach is optional and uses the minimum current tip and centre clearance. Contact, lost samples, a low lift pin or timeout latches true float until the operator changes mode. Either lift direction takes over immediately. Manual steering never commands lift.

**AUTO.** Height already follows the blade origin at the knife. The full pitch sweep moves its centre about 225 mm at zero roll. Applying another offset would double count that movement. The packed model test checks both ends across 14,641 combinations of lift, yaw, tilt and pitch. AUTO responds more strongly to a low edge while keeping the previous downward gain. Of five roll gains from 8 to 10, 8.5 gave the smallest maximum settled corner error across the raked blade and stall recovery fixtures. With 100 ms simulated lag at 30, 60 and 120 Hz the largest settled error was 2.46 mm or less. Worst moving centre error was 27.7 mm against 27.9 mm on v25. These are control simulations. The full terrain and hydraulic solver has not been run on this build.

**Cab and engine.** The native governor requests 1250, 1400 and 1550 rpm by range with up to 500 rpm load response. The original quiet voice blends drive demand and blade load. The four cab pivots are visual only. Their tests use simulated hands, RPM, audio and camera changes in Lua and Luau.

**Verification.** All nine vehicle archives passed `python3 verify.py --retail`, including the 18 steering cases. Optional R30 rock-bed and Mac switch SDK tests were skipped. The installed D9 matched all eight packaged files and v25 was backed up outside the mods folder.

**In-game checks pending.** Confirm the model and all three scripts load. Compare ruts and steering on the same sand, full-lock turns against an embedded blade, the float transition on a bank, grade recovery at full rake, cab sight lines and sound under sustained load. No playtest or save changes during this update.

## Fleet reverse

The C600 v5 log showed the delivered rig in use but gave no speed trace. The numbers below are transmission targets. The B16 rolls with the tractor. No trailer, steering, forward gearing, power, brake, grade controller or player configuration changed.

| Wheeled vehicle | Earlier first reverse | New first reverse | Highest reverse |
| --- | ---: | ---: | ---: |
| C600 v6 | 3.6 | 8.9 | 13.0 |
| B410 v2 | 4.5 | 9.4 | 19.6 |
| G14 v18 | 5.9 | 10.3 | 30.5 |
| PS14 v34 | 7.0 | 11.3 | 16.0 |

Nominal km/h at rated RPM uses wheel circumference × RPM × 0.06 divided by differential and absolute gear ratios. The game's shift decisions, slip and load determine actual speed. Each first gear now gives less mechanical advantage. At peak engine torque the ideal first-reverse force before grip and losses is 191 kN on C600, 36 kN on B410 and 70 kN on G14. PS14 retains its separate 205 kN wheel-drive rimpull setting. Both wheeled grade machines retain their forward-only pedal caps.

| Tracked vehicle | Range 1 forward → held reverse | Range 2 forward → held reverse | Range 3 both ways |
| --- | ---: | ---: | ---: |
| D9 | 3.8 → 8.4 | 6.6 → 10.9 | 11.6 |
| R30 | 3.2 → 6.7 | 5.6 → 8.8 | 9.4 |
| M800 | 2.7 → 5.5 | 5.6 → 7.2 | 7.5 |
| T320 | 0.45 → 5.8 | 1.26 → 7.9 | 9.0 |
| PistenBully 600 | 4.0 → 10.0 | 8.0 → 15.0 | 23.0 |

Nominal km/h at full pedal. On CF5E3BC2 the Mac fleet plugin checks the local driver, delivered ID, running engine, track mixer and range selector. After 18 uninterrupted ticks above 60% reverse demand, it eases the hydrostat share up over 54 ticks in proportion to pedal travel. It changes only the transient share after the game mixes the seat. The seat selection and position channel stay intact. The original mixer refreshes the share every tick. Braking, changing direction, leaving the seat or missing a tick cancels the ramp. Existing D9 differential trim and M800 forward feed control still run. The T320's reverse stow logic stays in its controller.

**Offline checks.** Compared all four wheeled packages against their predecessors. Only manifests and vehicle TOMLs changed. The native plugin fixture checks ramps, taps, steering, brake priority, input gaps and ownership. The current retail ARM64 mixer restored all 15 range selections. The retail hydrostatic routine checked both motor targets for 60 steady inputs with brakes off and on. Those tests supply settled stroke, full available power and no soil load.

**In-game checks pending.** Measure a flat return and loaded uphill start, especially with a full B16. Check fifth-wheel alignment at low speed, T320 boom clearance during stow, D9 backdrag and return to the selected forward range. The fleet log records the requested share at the end of each completed ramp.

## Fleet colours

Dirt Town shows mesh colour bytes directly as sRGB. The generators converted each colour to linear first, which turned greys, tracks and glass nearly black. All generators now store the hex colour as written, so previews and the game use the same values.

* The yellow families on the D9, T320, G14 and PS14 had already been raised to compensate. Their shipped values are unchanged and are now written directly in the palettes. The PS14's separate repaint step is gone.
* Every other colour now matches its original palette. The B410 moves from burnt orange to its intended amber. Reds on the R30, M800 and PB600 are brighter.
* Triangles, normals, pivots and wheel rigs of the seven checked-in meshes matched the previous versions exactly at that step. The PB600 was regenerated from the same private export.
* G14 and PS14 meshes were recoloured in place because their generators need a font missing from this Mac.
* `verify.py` rejects glass dark enough to indicate linear bytes.

**Reversed panels.** The shared `prism` helper assumed convex outlines, so notched plates got reversed or overlapping faces. It now triangulates them correctly. This repairs the B410 rear fenders, loader arms and boom, the T320 cutter cups and the M800 hood plate. D9, R30, C600 and B16 output was byte-identical with the new helper. The D9 hood and belly plate and a B16 hopper corner were also moved a few millimetres off surfaces they shared. The T320 mesh now matches the thinner bar in its vehicle file.

**Flicker.** Two colours at the same depth on one surface flicker in game. `models/separate.py` now runs on every generated mesh and lifts the smaller of two overlapping faces 2.5 mm clear, more where the faces are slightly tilted. At the bottom of a part the larger face sinks into the body instead, so cutting edges keep their exact height. It covers moving parts in their rest position. It stops above 15 mm so a real modelling error gets fixed in the source, as with the R30 box side that sloped through the floor. Collision shapes are unchanged. `verify.py` rejects any mesh with visible-size overlaps. The G14 and PS14 meshes were processed in place for the font reason above.

**Pending in game.** Compare each machine with its station picture after a restart. Check the view through the brighter glass.

## Mac playtest bridge

[Operating guide and route syntax](../playtest/README.md). The Apple Silicon driver is a separate Mac loader plugin. On 19 December 2026 the locally installed library matched the build and all 18 required loader and ImGui symbols were present. The ordinary game and mod launcher leave the plugin dormant. The test launcher creates a private directory and passes it to the child. The bridge uses a nonblocking Unix datagram socket and no system key or mouse events.

**Background evidence.** A previous Flower Hill session logged 502 D9 messages and eight tick summaries between losing and regaining SDL focus over 503.447 seconds. The application also reported resigning active status. That contradicts a blanket assumption that simulation always stops on focus loss. It does not prove all window configurations advance. No focus patch was installed. The driver measures advancing site and input ticks while the app is inactive before accepting a background route. On a focus change or stale data it disarms. If processing stops entirely, braking also has to wait for processing to resume. Do not rely on this for an unattended session.

**Integration.** The D2C66119 adapter checks the executable UUID and entry signature at the scripted vehicle step. It substitutes a bounded copy of the named seat inputs for the occupied fleet machine, leaving the normal mixer, range, traction and hydraulic code downstream. The adapter reads the control names and types from the seat. It rejects another owner, a walker, an unknown machine, a different seat layout or an implausible sample. Use only solo sites. The ownership check alone cannot prove a session is offline. Ground heights under body origins and along the route are experimental. Near-machine locations use centres, with conservative stops for obstacles and banks. Trees, water, rocks and full swept bounds require visual checks. There is no camera orbit or general menu navigation. Only the specific ticket below is supported.

**Offline verification.** The full seven-archive run with `python3 verify.py --retail` included 390 route requests through installed ARM64 seat code and downstream tracked input tests. The positions used for those tests were synthetic. The final `python3 verify.py` run with the SDK and `PRAIRIE_TEST_SOCKET=1` also exercised a separate simulated R30 host over a private socket, including seat identity checks, named inputs, lost commands, braking, a measured lift stop and local replay generation. That host has a simple motion model. Its background state is simulated. The Swift helper compiled without capturing a window. No game process was started.

**Flower Hill, December 19.** The Mac window capture helper now initializes AppKit without activating itself. ScreenCaptureKit returned the game alone while Finder had focus. The first D9 reverse stopped after 2.14 m on a 2.50 m request. With a shorter braking allowance for the measured low range only, a background pass recorded 2.419 m back and 2.416 m forward at a requested 0.52 m/s. The other drive profiles retain their allowances. A left 22° command gave 20.6° and the return 21° command gave 20.0°. Blade lift stopped from monitored height. The two attempts at interrupting travel never actually brought the game forward. A real manual takeover remains to be tested.

During the R30 haul the 250 ms deadline expired. The last position and next stationary reading were 11 cm apart. The next arm request failed the minimum simulation tick check. The updated observer requests a user-initiated macOS activity while serving tests and permits normal sleep. It cannot guarantee a frame budget or force a hidden window to draw. Safety deadlines are unchanged. Press actions now emit one input until released, and proximity checks skip the invisible walker stowed at the boarding point. Ordinary launches and site selection can still take focus.

**Background station and drive.** With Dirt Town inactive, the loader's development callback exited the R30 at the forward station, requested an M800 through the ordinary order path and seated the player. A later run used a temporary loader placement tool to align the parked M800 for testing. The drive to contact and the cutting passes used the actual seat controls. Placement is excluded from the bridge. During development the running driver needed a temporary correction to its one-shot mask. A read of the parked vehicle confirmed hold at +0x30, one-shot at +0x31 and toggle at +0x9C. The rebuilt driver and offline seat fixtures use this layout. The station status check and distinct frame paths were retested in the background. The full station sequence with the final menu guards and the permanent driver still needs a new session. Timing out or hitting a bank can stop a route. Each capture run keeps its timestamped frames under a separate directory.

**Background restart and preview check, December 19.** Closed the parked game normally through the window callback. The test launch with SDL background hints and temporary windowed startup restored machine settings byte for byte. The game logged ten refused activation attempts and no focus gain. A fixed ImGui Continue event on the already selected Flower Hill ticket succeeded without desktop input. The packaged guard adds English OCR, freshness and menu geometry checks. The saved menu passed OCR and an in-game frame failed it. Two later guarded resumes succeeded during the M800 v13 tests. Avoid activating this test session for manual play. Confirm settings after exit.

All 5,607 drive samples in this restart reported background operation. Preview selection now uses measured travel and heading, including turns and out-and-back routes, and prints a separate final still. All seven archives passed `python3 verify.py` including the Mac socket fixture and offline controller tests. Optional retail ARM64 emulation was skipped for this run.

## M800 v14

**Cross slopes.** The old skid boxes ended square under visibly sloping shoes. Both ends now rise, and the track frames ramp up around the end rollers. Frame friction is 0.40, head friction 0.35 and compaction depth 0.36. Track grip, 495 kN pull, 470 kW engine, mass and hydraulic limits are unchanged. The Mac plugin measures five tooth points, twelve skid points and three ahead. On a bank the script keeps a reserve of boom travel unless cutting timber. It raises the head during small stationary turns and can relieve a stalled reverse with valid skid readings. It logs the strongest contact for each body during slow high effort or a pivot. The rigid head cannot roll independently.

**Flower Hill timber.** One pass with the first v14 build covered 8.7 m on the diagonal across the bank. Other passes still stalled. The game reported four whole pine log failures (2.9, 2.1, 1.1 and 1.6 m). The 1.1 m piece broke during the return with the head up. For the 1.6 m piece the game reported 28 kN at the same tick as the drum submitted 27.9 kN on that body. The normal wood solver decides the outcome. Nearby tooth strikes did register together. The straight feed cap passed offline tests but its activation in this run was not confirmed. The final library logs actual pedal trimming.

The loose wood survey before and after these runs increased from 499.56 to 513.83 m across the site. Three standing pines fell. The original 11.47 m log and its last short fragment disappeared, but the 7.33 m log remained. Turning across a trunk, the map edge and a second timber contact can all interrupt a cut. Do not infer a clean site from break messages.

**Repeat stall.** After adding the carrier ramps and reverse relief, a repeat from the saved location still failed to back up. With the head and drum clear, the carrier reported rock contact up to 404 kN. Another stalled turn earlier showed a tree against the carrier. These are separate from skid ground clearance. A short forward move and a 57.5° turn freed the M800. This does not establish the cause of every v13 stall. The background driver increases finishing effort on a stalled M800 or R30 pivot, retaining the three-second abort.

**R30 recovery.** Switched to the existing R30 through the game seat command. The original pair of stones was still by the forward station. On the uphill approach a pine fell. AUTO registered a smaller rock but missed the large one. The chassis reached about 23° nose up and a reading near zero in the working pass did not reliably indicate ground contact. Recheck lip height against the actual tooth positions over crests. The picker can now make a short guarded downhill retreat in the test driver. A retreat stopped when measured slope and chassis pitch diverged.

With manual lift and curl the comb contacted the identified 6,575 kg boulder. The game logged a release at 101.7 kN against a 100.0 kN hold over 30 ticks. Its centre moved 0.80 m farther uphill and rose 0.38 m. It remained in front of the comb when the player took over. This exceeds the picker's intended 1.5 m stone size. No successful carry or deposit of that rock. Rock and timber surveys were read-only. The game saved normally on exit.

**Checks.** All 9,537 samples across the two v14 background sessions reported inactive windows. The installed M800 files and signed plugin matched the build. The normal Mac loader subsequently reported M800 v14 and R30 v3. Offline checks covered 151 lift poses, angled frame clearance, controller behaviour at 30, 60 and 120 Hz, contact aggregation, input overrides, terrain validation and the Mac socket fixture. The optional retail ARM64 suite was not repeated. The PS14 and G14 already measure their own implement edges. Neither uses skid shoes, a drum or tracked pivots.

## M800 v13

**Rough ground.** V12 repeatedly logged nominal clearance. The updated Mac plugin samples the physical head frame at five tooth positions, four skid corners and three points 0.70 m ahead projected along the carrier slope. It reads terrain only for the engaged M800. The script protects the lowest tooth or shoe, limits descent into a hollow, briefly holds on missing native data and asks for 21 cm of clearance on a pivot. With sustained forward effort on a bank it can lift 5° then 10° from entry. Manual lift still releases the drum. The wheeled fleet already samples its implement edges. Its grade and valve logic do not apply to a rigid mulcher head.

**Track changes.** In a constrained offline trial of the retail ARM64 track solver at 280 kN, changing lateral friction from 0.75 to 0.60 took the one-second end-loaded pivot from 17.85° to 25.15°. The live road-edge turn still stalled at ±140 kN, moving 4.5° with the head fully raised. The final drive uses 495 kN at stall, matching D9 and R30 pull per tonne. Mass, power, hydraulic rates, longitudinal grip and travel ranges are unchanged.

**Flower Hill with the installed build.** Near the same rutted road edge, v12 managed 9.7° on a 72° command. The final v13 turned 72.2° in about three seconds and 77.9° on the return. A hillside pivot with the cutter on reached 72.2° with about 1.24 m of displacement. Initial positions and deforming soil varied. At about 20° of roll one crossing still stalled with the boom pinned at the lower stop despite full lift. A different line passed the spot. A pivot beside the road needed a short forward move to free the tracks. Side drift, extreme banks, timber caught on the frame and deep ruts remain test cases.

The last two powered legs advanced 6.25 and 7.92 m. The game reported two pine falls, two root failures and four log breaks during these passes. The logs do not identify every piece or establish which force caused each break. This is not a wood removal guarantee. All 4,817 route samples in the final session reported background operation. Both guarded background resumes loaded Flower Hill. The terrain guard stopped several steep approaches. The test driver now supports a short checked downhill retreat and uses a minimum 2 m lookahead for straight M800 cuts to avoid chasing lateral drift at the end. No changes to player inputs or save files outside ordinary gameplay.

**Verification.** All seven archives passed `python3 verify.py` including synthetic head and skid checks, sampled slopes, limits, failed readings, manual takeover, native callback isolation, Luau and the Mac socket test. Only the separate pivot comparison used isolated retail code. The full optional ARM64 suite was not repeated. The installed archive contents and signed fleet library matched the build.

## M800 v12

The original push bar extended to 4.146 m ahead of the origin against a tooth sweep ending at 3.77 m. The new bar ends at 3.511 m. The braces, model and collisions move together. The regression checks mouth clearance across working angles and checks against the carrier over the full lift range. This change was live in v11. See the [Mac wood pass](mac-scripting.md#m800-drum-observer-and-standing-trees). Standing timber still needs to fall through the game's own root mechanics.

**Flower Hill, December 19.** A powered approach to a pine in v11 tore the roots at tick 5740562 and left a 1,284 kg log at 5740731. The drum reported wood contacts while the original native bearing collector often had zero rows. Sampling script contacts resolved the same log repeatedly. A development callback tried five supplemental loads with an experimental 1.2 MN ceiling. The game reported a log giving way at tick 5757717 under 24 kN, 152 ticks after the last of those loads. A new log ID was then under the drum. This shows breakage during powered contact without establishing causality. The high ceiling was discarded. The revised callback registered powered hits on the remaining piece with the lower cap, without a second confirmed break. Wood remained visible after backing out. This is a reversing head. No instant removal or guaranteed chip size.

**Changes before restart.** V11 reached ±106 kN per track on a pivot and managed about 3° in 3.5 seconds. V12 lowers lateral friction from 0.85 to 0.75 and sets maximum pull to 280 kN total, about 1.10 times vehicle weight. The 470 kW engine, speed ranges and hydraulic rates stay fixed. A sustained low-speed stall at working height can ease the head 5° even when power demand is low. A jam above 24° no longer commands a drop during relief. The plugin uses the measured contact and the torque at the drum tips. Retest pivots, cross-slope drift, bank entry and the full per-tick wood path after restart. Check for additional splits and material left in the lane.

**Offline steering comparison.** Isolated retail track calculations used the same level, constrained carrier and a prescribed load distribution. With both ends loaded at ten times each middle station, the one-second pivot was 0.28° at 212 kN and 0.85 lateral friction. Changing friction alone gave 0.45°, pull alone gave 8.72° and both changes gave 17.85° left and right. This compares the settings under a reproducible load. It does not predict an actual turn rate on rutted gravel.

**Before restart.** R30 v3, M800 v12 and both signed libraries were verified on disk. The running process retained its earlier builds. All 1,091 telemetry samples from the felling, breakage and final withdrawal runs reported background focus. The final three-second watch showed neutral input, a disarmed driver and 13 separate JPEGs. The eight simulated rock beds delivered 55 of 58 stones.

**V12 live follow-up, Flower Hill.** The game reported a 44 kN pine break one tick after a powered contact on the existing log. Another pine fell at tick 5821637, lost its roots at 5821661 and needed another approach. A 53 kN break at 5823087 followed drum contact by five ticks. These timings support contact during fracture but do not isolate the plugin's contribution. Wood remained in the lane after more powered contacts. No third break was confirmed.

Road pivots measured 35.6° left and 37.0° right on 35° requests. On the rutted edge one 72° turn only reached 9.7° in seven seconds. Backing 2.2 m onto pavement with the head raised gave 73.4° on the same request. Separate head clearance and surface in the next test. Low-speed range 2 stops ended about 6–12 cm short. The test driver now holds the cutter across consecutive cutting segments. Reducing small steering corrections allowed head relief on a bank but still required backing out. No vehicle tuning changed during this follow-up.

## R30 rock picker

The R30 is a 30.3 t tracked carrier with lift arms, a combing hopper and a two-link rake. The same actions are used by real rock pickers: lift the rock with tines, sweep it over them and sieve out the soil. Engine power is 280 kW. Track pull remains 530 kN, about 1.78 times the ballasted weight.

**Why a comb.** Rocks in the game stay fixed until a machine pushes hard enough, then become loose bodies. A solid blade has to move the soil as well. Twelve tines at 26 cm pitch put the push into the rock and let soil through. The rake provides the pull that a blade lacks. The rake does not collide with the ground, so it can sweep close to the comb without digging in.

### R30 v5 manual sweeper and boulder clearance

The driver confirmed the large rock was picked up manually. On v4 the initial teeth sat about 25 cm above the slats and the two upper links had 1.76 m between their inner collision faces. Manual control previously cycled continuously through pull and return. The previous log establishes the version but has no record of the exact manual pose or rock size.

**Controls.** [The controller](../src/picker.luau) reads three independent axes. W/S raises and lowers, A/D rolls back and dumps, Q sweeps in and E lifts out to the [open stop](R30-open.jpg). Hold E before approaching a boulder. Either end stops there until the opposite key is pressed. Releasing the sweeper control holds at the current position. Lift retains the selected tilt. Bucket tilt and dumping leave the sweeper alone. AUTO, its depth controls and the contact-triggered cycle have been removed. Travel, steering, speeds, gamepad axes and vehicle ID are unchanged. The local loader, excavator and dozer tilt assignments already use A/D. No profile changes were required.

**Geometry.** Moving both sets of arm links 35 cm outboard leaves 2.46 m between their collision faces. The brace runs through the elbow pivots. With the rake fully open, the lowest rake collider sits 2.407 m above the bars. A centred 2.30 m sphere swept along the level hopper has at least 102 mm clearance to the arm and rake collision boxes in the unloaded pose. The closest sampled mesh vertex has 29 mm clearance. The calculation covers overhead hardware only. A tilted or off-centre rock can still catch. The counterweight, slats, power, joint stops and hydraulic rates remain unchanged.

**Offline checks.** All seven packages passed `python3 verify.py` with Lua, Luau, the Mac socket fixture and Rapier enabled. Manual checks at 30, 60 and 120 Hz covered release, reversal, both end stops, joint limits, a blocked pull, independent lift and curl, and seat changes. The geometry test now drives the packaged controller through opening, sweeping in and reopening. It samples unloaded joints at 10 Hz. Minimum sampled rake-to-hopper gap was 115 mm.

**Simulated pickups.** The test driver operates the manual levers. The vehicle script receives no soil readings. Eight beds raised 50 of 54 in-size rocks reached, with none left after tipping. In one drag bed the driver stalled for much of the run and reached only one eligible rock. The new manual route differs from the v4 AUTO test, so the two pickup rates are not directly comparable.

For a separate set of 24 trials the driver opened the sweeper, released it and scooped a single 2.3 m irregular boulder. Four shapes were tested at two burial fractions (5% and 18%) for each comb depth. No arm or sweeper contact was detected at the sampled frames. All lifted rocks cleared at dump. The routine verification includes the four deeper-burial cases with a 10 cm cut.

| Requested cut | Raised at 5% burial | Raised at 18% burial |
| --- | ---: | ---: |
| 10 cm | 3/4 | 3/4 |
| 15 cm | 2/4 | 0/4 |
| 20 cm | 3/4 | 2/4 |

These are simulated contacts and approximate soil forces. The game and optional retail ARM64 suite were not run. All six local v5 files matched the archive. Check the first manual pickup and release on uneven ground in-game. The [test route](../playtest/r30.json) now uses manual axes and still needs a live test with small rocks.

### R30 v4 rear counterweight

The [rear casting](R30-rear.jpg) surrounds a recessed draw pin and carries the tail lamps. Its 2,500 kg at 1.12 m high and 2.40 m behind the origin is part of the carrier. That body now weighs 25 t with its centre 798 mm aft. The inertia box combines the original 22.5 t and a 2.20 × 0.68 × 0.40 m casting envelope using parallel-axis shifts. Neither the engine nor the lift, curl, track or rake settings changed.

**Offline.** With 3 t centred in a level hopper, minimum static margin behind the front track station is 1.44 m over the lift sweep. With 6,575 kg fixed near the lip at full lift, the estimated forward tip angle changes from 20.65° to 25.98°. This assumes rigid ground, a stationary chassis and a fixed load. A rolling stone, a single unsupported track or a cross slope changes the result. All seven packages passed `python3 verify.py` including the Mac socket tests and Luau. The optional Rapier beds raised 50 of 52 in-size stones reached over eight runs, leaving none in the hopper after dumping. The optional ARM64 suite was not repeated.

**Flower Hill.** All six installed files matched the package. Both the background and the normal Mac launch logged v4. All 2,737 recorded driving samples were in the background. The 6,042 kg boulder at the edge of the roadside pile is larger than the nominal comb size. Reversing out while raising the hopper to over 4 m clearance on the uneven shoulder tipped the picker sideways. The loader's placement function righted the unloaded R30 at the same location, facing the rock. No rocks were placed by the test tooling.

On the second approach AUTO deepened to 35 cm but the boulder rolled ahead. Manual curl and a short lift got it onto the comb. The picker reversed 3.1 m and stopped with the same rock still touching the hopper and the lip 0.74 m above the ground. On further reverse the machine stalled in a rut and the rock came off beside the pile before the dump command. Moving forward slightly and turning 28° allowed it to back out onto the road. Keep oversized loads low. The live test did not establish a maximum load, a controlled dump of an oversized rock or a comparison against v3 on identical ground.

### R30 v2 review

**Soil separation.** Only the back and side plates opt into loose-grain contact. The comb and floor still collide with rigid rocks. This lets loose soil pass even where an individual simulated clod is wider than a gap. The 12 front tines keep their 19 cm openings. The hopper floor uses 95 mm bars with 16.5 cm gaps after a small rock wedged between the original bars during a dump.

The Mac test drops a layer of 66 grains over the level, raised comb and hopper for one second using the installed Metal kernels. The fixture builds the contact list from the packaged shape flags. It compares that list with a solid floor and with every bar enabled. Both diameters are test inputs. The test does not exercise the game's vehicle loader, conversion of intact ground to loose soil or a moving load mixed with rocks.

| Test grain diameter | Through solid floor | Through fully colliding bars | Through v2 |
| --- | ---: | ---: | ---: |
| 10 cm | 0 | 33 | 66 |
| 22.4 cm | 0 | 0 | 66 |

**Controls.** The rake stays over a load when leaving AUTO late in a pull. It clears a blockage without dropping abruptly back into it and opens as soon as the driver requests a dump. The default positive curl key is E for rollback and Q dumps. A and D step through the rake cycle in opposite directions. A seat change clears old lift and rake targets. Missing pose readings fall back to arm geometry. The packaged controller runs in Lua and Luau at 30, 60 and 120 Hz.

**Model.** The boom brace and front deck clear the hydraulic rods in the tested lift and dump poses. The mesh check measures actual rod overlap and verifies the starting position of all 92 track shoes after correcting belt travel. The cab has an open interior, seat, levers, mirrors and wiper. Lamp positions follow the housings. The loaded image uses a simulated pass. Power, mass, hydraulic rates and speed ranges are unchanged.

**Rock pickup.** With Rapier 0.21, each version drove the same 24 range 1 beds of eight rocks. The first 12 guided the choice of floor slats. The second 12 used fresh seeds. Counts include every rock inside at dump height, including oversized rocks. Slow time counts picking below 0.1 m/s after the first six seconds, including reversing. The simulator estimates soil forces and tests the rock bodies separately from the Metal grain test.

| Bed seeds, both soil types | v1 raised | v2 raised | v1 left after tipping | v2 left after tipping |
| --- | ---: | ---: | ---: | ---: |
| 1–6 | 78 of 96 | 86 of 96 | 1 | 0 |
| 7–12 | 69 of 96 | 77 of 96 | 0 | 0 |

Total slow time fell from 522 s to 402 s. Some individual beds still performed worse. On loose seed 1, v2 lifted three rocks and v1 lifted six. Large buried rocks can still stop the machine. The shorter verification run uses seeds 1, 2, 3 and 6 and counts only in-size rocks reached. V2 raised 52 of 58.

**Verification and installation.** All seven packages passed `python3 verify.py --retail` with the Rapier bed and Mac switch SDK enabled. The R30 passed 105 drive, 90 paired track, 75 hydraulic load and 240 valve checks against the installed code. On December 19, 2026, R30 v1 was backed up outside the mods folder and all six installed v2 files matched the archive. Dirt Town stayed closed.

### R30 v3 and live Flower Hill pickup

The **v2** live pass contacted two roadside stones but pushed them ahead at 20 cm. A second pass at 35 cm with deliberate rollback and lift carried the same 224.0 kg and 113.1 kg stones across the road. Four game diagnostics confirmed the original pair, their displacement, the lifted pair, and the deposit on gravel near the forward station. The stones finished about 1.07 m apart. A rake contact alone does not prove pickup. This test did not measure dirt retained in the load.

**v3** adds up to 15 cm of temporary extra depth during moving contact at the front of the comb, and rolls to 18° when AUTO ends. Any explicit depth selection takes priority. The extra bite decays when the rock passes the lip, the picker stops, or relief intervenes. Retest with similar stones and check whether a single pass now suffices. The vehicle IDs are unchanged.


### R30 v1 baseline

**Rock bed.** [picker_sim.cjs](../tests/picker_sim.cjs) drives the shipped controller against loose and buried convex rocks in the Rapier physics engine. Each row is nine 28 m passes with eight rocks in a 2.3 m strip, up to 1.6 m long. “Delivered” means still in the hopper at dump height, as a share of the rocks the comb reached. Firm soil keeps dragging on a freed rock. Loose soil lets it rise.

| Run | Firm soil | Loose soil |
| --- | ---: | ---: |
| Range 1 | 51 of 66 (77%) | 66 of 71 (93%) |
| Range 1, no contact readings | 53 of 69 (77%) | 57 of 69 (83%) |
| Range 2 | 47 of 71 (66%) | 50 of 71 (70%) |
| Range 1, 24 cm rolls every 9 m | 46 of 71 (65%) | 54 of 71 (76%) |

Everything raised left the hopper when dumped. The machine did not tip over. Rocks missed in firm soil were mostly pushed under the comb. Two passes in range 1 stopped behind a rock that was too heavy. Dense beds overfill the hopper at about 14 rocks and the extra rocks fall off the front.

**Limits of the test.** The soil and rock release forces are estimates tuned to the release forces in the game's own logs. They are not the game's code. The label the game gives rock contacts is not confirmed, so the controller excludes the known ones instead. The lowest point of the comb is 1.97 m above the ground when fully tipped.

**Checks.** All seven archives passed `python3 verify.py --retail` with the optional rock bed enabled through `RAPIER3D`. That bed uses made-up rock sizes and delivered 42 of 46. The drive, track and hydraulic checks run the game's own code. The optional Mac switch SDK checks were skipped.

**Installation history.** R30 v1 and T320 v12 were installed on December 19, 2026. The installed files matched the verified packages and T320 v11 was backed up.

**T320 v12.** The game log showed `[[body]] 'bar' cuts and has a box of half extents [0.47, 0.017, 0.8]` on every load and refused T320 v11. Four guide plates are now 0.02 m, the game's minimum. [verify.py](../verify.py) checks this for every cutting body. The trencher has not been driven since the fix.

## D9 v22 compared with the stock dozer

The game stores its own dozer in a packed file that we did not open. The reference values come from three published machines built from it. The Mezzgo D11 is a uniform 5.4 times the stock power (810 against 150 kW) and weighs 105.2 t, which puts the stock dozer at about 19.5 t. That agrees with the 36 kPa in the [v8 review](#d9-v8-drive-and-source-review). Its drawbar sits at the game's 2 MN limit, so the stock drawbar is at least 370 kN or 1.94 times its weight. This is an inference, not a reading of the stock file.

**Drawbar.** The D9 had 540 kN, 1.09 times its weight. The drive limits each track to half of that. The v20 and v21 logs show both tracks held at the limit during stalled turns, and the v21 assist reached its ceiling without moving the tractor. V22 sets 965 kN, 1.94 times the weight. Engine power stays at 328 kW, so the extra pull is only available at low speed. The two-stage plugin assist from v19–v21 is removed, along with the [alternating boost](#flower-hill-v21-drive-and-alternating-pivot-assist) it caused.

The [retail drive test](../tests/mac_tracks.py) turns both machines for two seconds in first range with 61/39 support. Resistance is a yaw moment divided by vehicle weight. Values are degrees turned to the left. V22 turns further than the stock scale in both directions in all 12 combinations of friction and resistance tested.

| Ground friction | Resistance, m | Stock scale | D9 v21, no plugin | D9 v21, full assist | D9 v22 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.60 | 0.50 | 5.7 | 48.5 | 54.2 | 57.7 |
| 0.85 | 0.30 | 57.2 | 44.3 | 61.7 | 63.3 |
| 0.85 | 0.50 | 26.8 | 2.6 | 55.1 | 54.9 |
| 1.20 | 0.15 | 51.7 | 1.7 | 54.9 | 54.8 |
| 1.20 | 0.50 | 15.1 | 1.3 | 43.0 | 45.3 |

**AUTO past the tilt stop.** V16 froze the blade whenever the requested side slope was more than 20 cm beyond the tilt range, because the native PAD reading could jump by metres. [Nine-point grading](#nine-point-stick-grading) removed those jumps in v17 but the freeze remained. On the v21 drive the blade stayed put while the tractor drove on, ending 1.16 m above the ground and 1.87 m above grade. With surveyed or smoothed readings V22 holds tilt at the stop and keeps following height. The freeze still applies to the native reading.

**Smaller corrections.** A pivot where the belts spin but the heading does not change now counts as stuck after half a second, and rotation the wrong way no longer counts as progress. The levelling axis is now set on every tick, including after leaving the seat or stopping the engine, as the reference scripts do. PB600 v10 gets the same levelling change.

**Remaining differences from stock.** The blade lifts at 11°/s and tilts at 8.5°/s against about 29 and 23°/s. The longer arm brings edge speed to about 0.75 against 1.0 m/s in lift and 0.32 against 0.8 m/s in tilt. These are unchanged because of the rule on hydraulic rates. AUTO still limits each pass to 8–14 cm with the plugin, where stock goes straight for grade. The M800, T320 and PB600 pull 0.83, 1.13 and 0.89 times their weight. They were not changed. The wheeled G14 and PS14 have no track drawbar, and neither has the tilt freeze.

**Checks.** All six archives passed `python3 verify.py --retail` with D9 v22 and PB600 v10. The optional Mac switch SDK checks were skipped. In the 11 D9 push runs, travel rose in nine, was level in one and fell from 4.00 to 3.93 m in one, which cut 1.070 m³ instead of 0.967. All ten runs that cut soil moved more than v21. The run that stalls on v21 still stalls, at 1.67 m of travel. The five-second ramp went from 4.92 to 4.99 m on firm ground and from 4.26 to 4.34 m with low grip.

**Outstanding.** D9 v22, PB600 v10 and the rebuilt plugin were installed on December 19, 2026. The installed files matched the verified packages and the previous versions were backed up. They have not been driven in the game. Check a loaded turn in both directions and an AUTO pass on a side slope steeper than the blade can tilt.

## D9 v21 track assist for stalled turns

The v20 Flower Hill drive recorded 47 manual samples, including 43 with full left steering and zero travel. In the last 3.5 s, track pull held at −324/+324 kN with the full 20% boost and scrub step 10. The D9 turned about 0.14° in the wrong direction. The lift pin stayed at −8.9°, the lowest edge sample was 16.3–23.7 cm below ground and cutting force ranged from 56.8 to 101.7 kN. That proves the old assist could saturate with almost no rotation. The log cannot isolate blade drag from track or hull resistance.

V21 leaves manual height under operator control. The second stage changes only the paired drive call. It requires the existing pivot conditions plus 0.70 s below 2.5°/s, forward speed magnitude below 0.18 m/s and measured lateral speed below 0.06 m/s. After engagement the rotation threshold rises to 6°/s to avoid dropping out at the first motion. The extra nine steps take about 0.3 s to reach full effect and taper with belt speed. At 0.06 m/s of drift the script drops to the original stage. Above 0.14 m/s it cancels both lateral reductions. Travel, braking or reversal cancels the pending correction in the drive callback. See [force and friction limits](mac-scripting.md#fleet-plugin-on-apple-silicon). The PS14 and G14 have wheel drives and no steering-only track pivot.

Replaying quarter-second samples at 60 Hz, v21 requested step 19 through the final 210 ticks. Neither manual controller commanded hoist or tilt. The [packaged controller tests](../tests/d9.lua) also check mirrored steering, 30/60/120 Hz, drift, reversal and travel. The native test checks the per-call friction pair, force taper and cancellation.

The [retail drive test](../tests/mac_tracks.py) now includes 330 and 480 kN m of imposed yaw resistance with the same 61/39 support split and end-weighted contacts. Over two seconds the left turn increased from 2.79° to 7.33° and 4.71° respectively. The right turn increased from 2.83° to 7.37° and 4.74°. In a separate 3.5 s check feeding the simulated motion back through each packaged Lua script with fixed manual height, left rotation at 330 kN m rose from 5.08° to 12.48°. At 480 kN m it reached 8.10°. At zero and 130 kN m the scripts turned equally far.

With sideways speed imposed at different points in the 100 ms sampling window, the script withdrew the second stage at 0.09 m/s and both reductions at 0.22 m/s within 0.16 s at 30, 60 and 120 Hz. The plugin acts on the next drive tick. A sensitivity test with a constant transverse force of 0.26 times vehicle weight in either direction produced 0.23–0.33 m of drift over 3.5 s in both versions. Neither reached the second stage. Sideways drift can still limit the available assistance.

All six archives passed `python3 verify.py --retail`. The installed D9 v21 and signed fleet plugin matched the verified files and the backup matched v20.

The artificial resistance represents a range of loads. There is no moving bank or blade collision in this test, and baseline rotation exceeded the real drive.

### Flower Hill v21 drive and alternating pivot assist

The manual steering-only samples with at least 50 kN of cutting force showed a median absolute turn rate of 0.02°/s (84 samples). Below 10 kN it was 2.07°/s (22 samples). These are different operating conditions, including steering transitions. During one 7.5 s stall, 30 consecutive motion samples alternated between 35% boost and 5.5–6.1% boost. Net rotation was about 0.01°. All 23 matching input records showed full left, zero travel, a buried edge and a −8.9° lift pin. The left belt stayed within 0.02 m/s of zero. The right belt read 0.47–0.48 m/s on the eight matched high samples and at most 0.01 m/s on the 15 low samples. Quarter-second logs cannot resolve individual physics ticks.

The [pinned feedback test](../tests/mac_tracks.py) reproduces that pattern at 60 Hz in all three ranges. It supplies zero contact speed, asymmetric support, fixed pull caps and a sustained step 19 request. Feeding the previous belt speeds into the v21 taper produces a repeating 364.5/285.9 kN per-track allowance. At full boost the lighter track falls below the game's [98% threshold](#flower-hill-v19-drive-and-the-belt-speed-cutoff) and reports 0.468 m/s. That speed removes the extra stage and reduces the first stage on both sides. Both belts then reach the lower force limit and report zero, restoring full boost. Using stationary carrier speed for the taper instead holds the allowance steady in this fixture.

This isolates a possible feedback loop. It cannot establish how much a buried blade would let the tractor turn. For the next drive comparison, distinguish actual chassis rotation from single-belt slip when tapering assist. Retain the drift, brake and release guards and leave manual blade height under operator control. The wheeled G14 and PS14 have no paired belt feedback path.

## D9 v20 turning under load

The [Flower Hill log](#flower-hill-v19-drive-and-the-belt-speed-cutoff) showed a buried tip after all 18 cm of relief. During a resisted AUTO pivot the hoist now follows the minimum of the three current edge clearances, including through a brief cut-force drop. It stops unloading on breakaway or at 8 cm clearance, tapers near the target and limits rise to 60 cm from entry or the mechanical stop. Without terrain readings, the previous 18 cm limit applies. Manual height, float and unlocked tilt keep priority.

The Mac controller checks horizontal motion about every 100 ms. Under heavy drive load with zero travel and at least 85% steering, it starts easing sideways resistance after 0.20 s if rotation is below 6°/s. The reduction ramps to full over a third of a second and decays as rotation recovers. A sideways speed above 0.14 m/s cancels the request. The [drive callback](mac-scripting.md#fleet-plugin-on-apple-silicon) gates each call, including belt speed below 0.60 m/s. This targets only the D9. Neither the wheeled G14 nor the PS14 uses counter-rotation.

In an isolated experiment bypassing the 98% feedback cutoff, belt separation integrated over two seconds rose from 0.01 to 2.23 m while left rotation fell from 1.13° to 0.50°. The shipped plugin leaves that calculation intact.

The [retail ARM64 test](../tests/mac_tracks.py) uses first range, end-weighted contacts, 61/39 support, a surface coefficient of 1.2 and imposed yaw resistance up to 130 kN m. In two seconds at 60 Hz the original pivot boost produced 1.13° left and 1.21° right. Adding the lateral friction ramp produced 13.72° left and 13.90° right. The test supplies the ramp at the drive boundary and discards the temporary friction pair immediately after each call. It models neither an excavating blade nor a sliding slope. Separate controller tests at 30, 60 and 120 Hz check both steering directions, clearance after the former cap, stale samples, slide cancellation, manual takeover and the fallback. Native tests check the transient pair, unchanged forward friction, reversal and braking.

In a separate 60 Hz check, the packaged Lua controller consumed simulated position, heading, drive load and belt feedback through a test bridge. Applying its requests to the next drive calculation yielded 13.28° left and 13.42° right under the same imposed load. Both free-turn controls reached 64.14° in two seconds without requesting reduced grip. All six archives passed `python3 verify.py --retail`. The installed v20 D9 and signed fleet plugin matched the staged files and the previous pair was backed up.

The [v20 drive](#d9-v21-track-assist-for-stalled-turns) tested manual mode. AUTO still needs live validation. Compare a loaded pivot with a raised-blade turn nearby. Check heading change, sideways speed, `scrub_step`, lift and edge clearance together. A blade at its mechanical stop or a bank against the track can still hold the machine.

## D9 v19 loaded pivots

The D9 treats steering over 45% with less than 6% travel and no braking as a pivot, even during rollback. AUTO holds the hoist and pauses locked bank. With a loaded blade, drive load of at least 86% and weak belt separation for 0.18 s, it can lift at up to 40% valve demand. The 18 cm allowance is measured along the arm arc from entry. Breaking free stops the lift. Automatic descent ramps back in over 0.65 s after steering release. Manual height, unlocked tilt and float retain priority. The G14 and PS14 have no counter-rotating tracks.

Offline, the two v18 snapshots that requested full descent at +0.50 and −0.36 m/s now hold and unload. Tests include both steering directions, rolling through ±0.12 m/s, tilt limits, manual takeover, loss of belt readings and return to grade at 30, 60 and 120 Hz. A simulated Mac loader verifies the pivot multiplier and pass-through. The separate retail ARM64 test supplies the same multiplier at the paired drive call and checks the power and drawbar settings.

In the [end-loaded test](#steering-from-rest), first-second rotation in range 1 increased from 20.83° to 24.87° in either direction. An additional sweep with 65% of the weight on one track reached 24.85° versus 20.78°. With 80% on one side it reached only 5.79° versus 5.11°. The test imposes static support and omits blade drag. An extreme imbalance can still make turning difficult.

With simulated 100 ms hydraulic lag, both replay cases began lifting after 0.18–0.20 s and reached 18.0–18.2 cm of rise in three seconds. All six archives passed `python3 verify.py --retail`. With Dirt Town closed, we verified the installed D9 v19 and signed fleet plugin against the build, and the backups against the previous installation.

### Flower Hill v19 drive and the belt speed cutoff

All 69 full-left samples with no travel input showed pivot mode, brake off and zero straight-line trim. The long hold included 23 consecutive quarter-second records with 17.9–18.1 cm arm rise. Across those 5.75 s the D9 turned about 1.18°. Left pull was −324 kN and right pull was +318.7 to +324 kN throughout those readings. Five records showed both belt speeds rounded to zero. One also showed zero yaw rate and zero lateral speed, 33.8 kN cut force, blade tilt at its stop and minimum edge clearance of −91 mm. The terrain profile put the left tip lowest. Arm rise alone cannot establish clearance.

On D2C66119 the drive feedback routine stores signed impulse divided by step duration as pull. With positive support and at least 98% of the applicable force limit, the belt speed becomes the load-weighted contact speed. The [isolated test](../tests/mac_tracks.py) supplies stationary contact with 267.4 and 171.7 kN of support. In range 1, raising the supplied force from 97.99% to 98.01% of the limit changes the reported speeds from ±0.898 m/s to zero. A nonzero contact speed passes through too. This checks the speed calculation independently of what resisted the turn.

The pivot assist reached its full 20% in game. Blade drag and track resistance remain possible contributors. No steering-only sample had a clear, unloaded blade. Compare a high-blade pivot at the same spot before changing grip. A future AUTO change could use remaining tip clearance and measured rotation to decide whether to unload further. This review leaves the installed vehicle and plugin unchanged.

## D9 v18 pivot adjustment

The D9 now uses 0.75 lateral friction, down from 1.0. Forward friction stays at 2.25. The drive, controls, blade and Mac plugin are unchanged. In the 60 Hz offline test below, first-range rotation in the first second rose from 0.69° to 20.83° in both directions under end loading and from 27.04° to 34.18° under even loading. The packaged D9 passed all 90 paired track cases. On Flower Hill, check the raised-blade pivot on sand and watch for sideways drift while cutting across a slope.

All six archives passed `python3 verify.py`. With the game closed, all six installed D9 files matched v18 and the backup matched v17.

### Flower Hill drive with v18

Of 231 D9 readings, 52 showed full steering with zero travel input. All 52 reported full drive load and zero differential trim. The median absolute belt speed difference rose from 0.07 m/s in the previous 34 samples on v17 to 0.11 m/s. The drives covered different ground and the logger samples transitions more frequently. These figures describe readings, not time spent turning or actual rotation.

Splitting v18 by the magnitude of the logged cut force gives 0.22 m/s median belt separation below 10 kN (29 readings) and 0.02 m/s at or above 10 kN (23 readings). With the heavier load and forward speed magnitude at most 0.15 m/s, 14 of 15 samples showed at most 0.10 m/s separation. Loaded turns struggled under manual control as well as AUTO. The cut threshold is an analysis choice. Track side loads were unavailable.

The controller skips bite relief during steering-only turns. Its stationary descent guard stops applying at 0.12 m/s in either direction. During one left turn with zero travel input, AUTO requested full down at +0.50 and −0.36 m/s as cut force rose from 21 to 49 kN. Replaying those two snapshots separately through the installed script with fixed inputs and synthetic clearance profiles reproduced full down at 30, 60 and 120 Hz. Holding the first snapshot otherwise fixed, ±0.119 m/s held height and ±0.121 m/s requested full down. Test a loaded pivot guard based on steering and travel intent. Preserve manual authority.

Chassis bank estimated from lean and pitch reached about 22°. The reported yaw is blade slew. Neither chassis heading nor lateral velocity was logged, so downhill drift cannot be established. Capture signed lateral speed, chassis turn rate and individual track loads before reducing grip further. No vehicle settings changed in this review.

## Steering from rest

The D9 v17 Flower Hill run recorded 34 full-left samples with zero travel demand. All had zero differential trim and 33 reported full drive load. In three consecutive manual samples the blade had 38–41 cm minimum clearance and zero cutting force. Left speed was 0.01 m/s and right speed was 0.03–0.04 m/s. These are periodic readings. The log lacks track contact loads, surface friction, selected range, brake pressure and measured yaw rate. It contains no equivalent full-right sample.

The earlier pivot check put one contact at the middle of each belt. That verified drive direction but gave lateral friction no lever arm to oppose rotation. The [pivot sweep](../tests/mac_tracks.py) now runs the Mac mixer, drive histories, paired hydrostat, contact impulses and Jolt velocity calculations at 60 Hz with every station active. Full steering alone requests opposing belts on all four machines. The D9's settled range 1 target is ±1.056 m/s. Its pivot speed setting caps the range share, so increasing 0.86 has no effect in ranges 1 and 2.

The table shows degrees turned in the first second from rest. The level fixture uses a material coefficient of 0.85 and a common squared radius of gyration of 3 m². End loading assigns each outermost station ten times the normal load of each interior station, holding total weight constant. Both directions matched in this case. The last column changes only lateral friction in the fixture.

| Machine | Even, range 1 | End loaded, range 1 | End loaded, range 3 | End loaded, range 1 with lateral 0.60 |
|---|---:|---:|---:|---:|
| D9 | 27.04 | 0.69 | 0.72 | 30.15 |
| M800 | 15.66 | 0.28 | 0.28 | 10.84 |
| PB600 | 25.48 | 14.32 | 18.91 | 23.84 |
| T320 | 0.25 | 0.03 | 29.49 | 0.17 |

The D9's 540 kN drawbar limit and 1.125 m track offset give at most 607.5 kN·m of turning moment. In this fixture the opposing lateral friction limit rises from 419 to 637 kN·m as weight shifts out to the ends. That can stall the turn even with both belts commanded fully. This is a plausible mechanism on uneven ground. The fixture omits soil displacement, tools, slopes and dynamic redistribution of weight. Check live station loads and yaw before tuning. Reducing lateral grip globally could worsen sidehill drift. The T320's 5% crawl range separately limits pivots. The wheeled G14 and PS14 do not use the track mixer. No vehicle settings changed.

## Nine-point stick grading

The D9 v17, G14 v17, PS14 v33 and PB600 v9 use the selected ROAD or PAD through the Mac fleet plugin. Use the normal grade key. The plugin measures nine equally spaced design elevations along the physical cutting edge. The PB600 uses the rigid centre section. The [fit](../native/blade_grade.hpp) takes the line between the tips as its reference and limits each sample's departure from that line to 40 mm before least squares. It constrains each fitted end to within 25 mm of the sampled tip before the rate limit.

On a rough surface, a tip can cross the join itself. The change in each target elevation per callback is then limited to 10 mm plus 30% of the larger tip displacement in the horizontal plane. A change of group, site or machine, a missed tick or a move of at least half a metre starts fresh. The allowance can briefly delay a genuine abrupt grade change. Blade feedback and operator offset remain immediate. The [shared adapter](../src/terrain_hold.luau) uses the native reading if the survey is unavailable or incomplete. For surveyed cuts the PS14 bypasses its original low-corner correction because the plugin already measures the knife. Its inverted valve and load history stay intact.

### Offline measurements

The same saved marks, fixed pose and 3.6 m path described below were used for each span. The Mac group's compiled height query supplied 181 sets of nine readings at 2 cm intervals. Each set went through the plugin's C++ fit. The numbers are the largest changes between successive requested heights and end-to-end rises. The grader angles rotate the survey axis relative to the reference pose.

| Edge | Height change in mm, native → fitted | Rise change in mm, native → fitted |
| --- | ---: | ---: |
| D9 | 399.4 → 8.4 | 2206.3 → 16.6 |
| G14 straight | 399.4 → 8.4 | 2152.8 → 16.6 |
| G14 +30° | 399.4 → 8.3 | 3656.8 → 15.4 |
| G14 −40° | 399.4 → 16.6 | 4686.3 → 32.0 |
| PS14 | 399.4 → 8.7 | 1512.5 → 32.0 |
| PB600 | 399.4 → 8.7 | 1609.3 → 29.3 |

On the D9 the requested left rise stayed between −0.772 m and −0.386 m through the join. The other machines can legitimately change sign when the two tips encounter different slopes. These are reference measurements. Actual movement in sand, frame cost and site-to-script timing need a live drive. Test the same pad with tilt lock, check an offset change, unlock tilt and take over manually. Check the loader log for `grade9=1` and `Grade9 tick=`. The offline bridge fixture checks all four controllers at 30, 60 and 120 Hz with a synthetic seam, including the direction of the offset and loss of the group.

Both `python3 verify.py --retail` and `python3 verify.py` passed for all six archives. With Dirt Town closed, we verified the four installed packages, the ad hoc signed Mac fleet plugin and the backups of the previous versions.

## Prairie D9 v16 on sand

### What the Mac PAD calculation does

The installed Mac build has a discontinuity in its PAD height calculation on narrow triangles. The v16 guard limits actuator motion when the requested tilt is unreachable. It cannot correct the underlying height or slope. The original fleet courses supplied smooth targets to the grade reader, so they missed this failure.

**Offline method.** On build D2C66119, the group rebuild at image offset `0xbb1b3c` calls `0x3a2dc0` to construct triangles, adjacency and boundary edges. The active hold update at `0xb81c00` calls `0x8b5cc4`, then `0x3a581c`. This samples `0x3a5940` at the edge reference and at ±0.125 m along each horizontal map axis. The mod grade reader at `0x16322c` projects those two finite differences along the blade, converts slope to rise over the blade width and subtracts the result from actual rise. Thus the tilt error can disagree with querying the PAD separately at the two tips.

**Reproduction.** Ran the compiled builder, sampler and grade reader in isolation with the five saved marks and emulated allocation, memory and math calls. With a 1 m value for the stick setting `soft`, inferred from the readings, all 42 logged engagement heights agreed within 0.7 mm at the rounded coordinates. The scan used the saved heading and estimated final blade pose held fixed along a 3.6 m line. It excludes sand physics, hydraulic motion and the vehicle controller. This reconstructs the fault mechanism, not the exact sequence of driving ticks.

**Cause.** In the same triangle at two points 1 mm apart, the triangle index at `0x3a5d38` remained 1 while the closest edge at `0x3a6850` changed from 2 to 0. The game switched from blending with the outer boundary to blending with the adjacent plane. Target elevation fell from 15.858 to 15.477 m. The jump persisted at 0.9 and 1.1 m smoothing. Over 0.72 m of travel the projected target changed from −4.12 to +3.68 m across the blade. The sampled left tip minus right tip stayed negative, changing from −0.46 to −0.63 m at those two positions. With equal mark elevations the same triangulation produced zero target rise throughout.

**Implications.** A local level group avoids the narrow join. For a controller fix, compare native targets at both physical tips and several points in between before commanding lift or tilt. Retain native offset, tilt lock and manual release. This input issue can affect the G14 and PS14 too. Test the G14 at several circle angles and the PS14 at its actual moving knife before sharing a correction. The current nine-point terrain sampler measures soil, not the requested design. No fleet controller or saved survey was edited during this investigation.

### Original drive and safeguards

**Field evidence from v15.** The five-stick pad had tilt locked on all three engagements. In consecutive diagnostic samples the cross error went from +0.023 m to +3.817 m at nearly identical tilt, then to −0.883 m as the tractor stopped. The hoist went from full up to full down with zero recorded stall relief at both samples. The arm subsequently reached −11.3° and tilt reached +12.4°. These sparse readings establish the command reversal. They cannot distinguish a pad boundary from a discontinuity in the game's reference, or reconstruct sand movement between samples.

**Control change.** Estimate the required end rise in the push frame from the current tilt and native cross error. The 4.376 m blade can produce about 0.94 m at 12.4°. Allow 0.20 m extra for ordinary corner protection at the stop. Beyond that, pause both grade valves and discard pitch history. Seven logged samples exceeded that threshold. A confirmed bog can still lift relative to the arm position at entry. Require 0.20 s back inside the margin before resuming, then ease descent back in. Keep the shallow pass limit while coasting. Block downward demand and automatic bank at rest with ground evidence and no pedal or with the brake applied.

**Scope and checks.** The G14 controls the ends individually and the PS14 limits end lift separately through its inverted trunnion. Neither uses the D9 push frame or its pedal-release logic. Leave their calibration and shared grade math unchanged. The [D9 fixture](../tests/d9.lua) uses selected readings and their mirror at 30, 60 and 120 Hz. It checks paused valves, recovery, a loaded stall during the pause, manual release and a coasting cut. V15 failed the unreachable-pad case. V16 passed the fixture. A live pass over the same sand is still needed to check the warning frequency, grade recovery and the steep fore-and-aft pitching.

**Verification.** `python3 verify.py --retail` passed all six archives, including the isolated Mac calculations and coupled D9 pushes. The low-grip run travelled 3.78 m with three slow ticks. Its ground and target differ from the field pad. Verified the six installed v16 files and the previous v15 backup with the game closed. Only the D9 controller and manifest changed in the package.

## Fleet proving grounds

These results compare the six packaged controllers at `3935b80` with the current releases. Dirt Town stayed closed. On the supported Mac, run `python3 verify.py --retail` to replay all five courses per vehicle, the traction climbs, hydraulic checks, Metal soil tests and eleven coupled D9 runs. The numerical course results go to `build/courses.json`. Open `build/d9-push.html` to compare individual D9 passes.

### What changed on each machine

The measurements below average the five course RMS errors with equal weight. Crossfall error means the height difference between the two ends relative to the requested difference. The M800 measurement is tooth clearance. The T320 measurement uses the low side of the swept rake envelope relative to the current pass limit. Smaller errors are better.

| Machine | Control change | Vertical error, mm | Crossfall error, mm |
| --- | --- | ---: | ---: |
| D9 v15 | Shorter pitch history and stronger tilt correction | 7.34 → 6.30 | 24.47 → 16.13 |
| PS14 v32 | Correct bank sooner through the rear mount. Keep the inverted trunnion response. | 19.86 → 17.30 | 22.00 → 14.17 |
| G14 v16 | Track motion at both ends over 40 ms on surveyed grades. Retain 85 ms for Smooth. | 6.69 → 5.76 | 7.81 → 6.62 |
| PB600 v8 | Increase bank response while keeping the original centre lift gain | 11.53 → 11.50 | 20.38 → 14.57 |
| M800 v10 | Raise or lower the head more promptly outside the existing 12 mm deadband | 18.84 → 16.73 | — |
| T320 v11 | Increase depth correction with the original pitch filter, plunge limits and relief | 3.27 → 3.13 | 2.36 → 2.36 |

The main tradeoff is more valve movement. Average command variation per second increased from 1.20 to 1.81 on the D9 and from 1.00 to 1.57 on the M800. The T320 gain is small. Its separate 28 m drainage test at 30 Hz improved from 15.22 to 14.75 mm worst centre error. Check for chatter over closely spaced bumps and delayed responses in a loaded machine. Power, pressure limits, valve rates, geometry, bindings and vehicle IDs are unchanged.

### Repeating the search

After verification, use the cached interpreter and the same local build. The search edits temporary copies of the controller scripts. It never writes to the archives or installation.

```sh
bin="$HOME/Library/Caches/PrairieFleetTests/bin"
game="$HOME/Library/Application Support/Steam/steamapps/common/Dirt Town/Dirt Town"
LUAU="$bin/luau" "$bin/python" tests/mac_courses.py "$game" --search
```

`tests/mac_courses.py` evaluates 36 settings pairs for each vehicle. Each pair runs twice at 30 Hz, once with fast feedback and once with 105 ms lag. The lowest combined score, original settings and packaged settings get three more runs at 60 and 120 Hz, including 130 ms lag. The four road machines use a 9.5% climb, a 9% descent, a banked shoulder, a Smooth run and a faster uneven grade. The two implement courses use the same timing variations and different disturbance phases. The T320 follows a 2% drainage line while pitching and rolling. The M800 crosses rough soil, encounters intermittent standing tree or wood contacts, then resumes travel. The contact interval and initial recovery are excluded from clearance scoring. Head lift and shaft reversals have separate checks.

The score adds vertical RMS, half the crossfall RMS, 20% of peak corner error in mm and one point per unit of valve command variation per second. Exclude the reversing motor from this last term. The release must also pass the response, takeover and safety regressions. Review the separate terms in `build/course-search.json` before adopting a setting. Ranking alone selected an excessively aggressive scraper lift, grader end response and groomer lift. A narrower mulcher deadband disturbed the stationary head. Faster trencher pitch compensation increased peak error on the longer drain. Those choices were rejected.

### Physics coverage and limits

* The retail seat, motion, grade and ram routines drive the course checks. The packaged scripts run in Lua and replay in Luau. The fixture supplies carrier motion, controller inputs and response delay. It uses velocity for the reversing motor and a lagged position command for boom movement. The T320 auxiliary sliders follow prescribed rates.
* The guided 8% ramp runs each machine for five seconds twice. One run loses grip for 1.5 seconds. The installed Jolt code advances the body. Track demand, contacts, wheel forces and brake limits use retail calculations. All six lost speed and recovered to at least 90% of their corresponding firm-run final speed. The fixture holds the machine upright, distributes weight equally and imposes the slope resistance and drag. It uses fixed first gear and a synthetic torque governor for wheels. It cannot establish rollover stability, articulation, steering or shift behaviour.
* The retail hydraulic routine reads supplied signed motor impulses, ram relief limits, commands and stops. It computes individual and combined loads in 792 checks across 43 rams. The D9 feeds back hoist load estimated from gravity and the prior blade reaction. The normal hydrostatic caller supplies rated power. The Power split comparison explicitly deducts estimated hoist demand before the retail transmission calculation. Peak draw was 59 kW. This sensitivity test does not establish the live engine power split.
* Belly support samples the underside of ground-enabled D9 boxes at up to 25 cm intervals. The fixture chooses vertical contacts and iterates the constraint impulses. Retail Jolt applies those impulses to both linear and angular velocity. The soft control stops at 4.57 s. The supported run completes 5 s and travels 3.38 m. The model still lacks a full collision manifold, side contacts, coupled joint dynamics and the game's world scheduler.
* The installed Metal flow kernels settle a central 4 m square from the D9 deposit and a separate 1 m wide, 2 m long drain. The drain reuses measured T320 height residuals on three successive 35 cm cuts and carries the settled surface forward. About 165, 457 and 813 L slid back inside the trench after the respective cuts. The test accounts for removed spoil separately and checks volume after every flow step. These dry loose banks and confined tray are synthetic. The test supplies the excavation footprint and omits water, chain transport, discharge and actual terrain failure. It cannot predict river diversion depth in a save.

All six archives passed the offline suite. The packaged settings reproduced all 30 course results in a separate sweep. After backup, all 36 installed files matched the verified packages. The six releases still need live verification, particularly grade transitions on side slopes, timber fracture and load recovery with an articulated or full machine.

## Recovery under load

These are offline comparisons with the previous six packages at `3fd81e7`. All six new cases failed against the earlier controllers. Power, grip, geometry, valve rates, bindings and IDs stay unchanged. No save or grade stick is needed.

| Vehicle | What changed | Measured effect |
| --- | --- | --- |
| D9 v14 | On a straight push, ease the bite as speed falls under heavy drive load with a buried edge. The extra request is limited by burial and capped at 45% lift. It needs the terrain profile. | On the hard rise the D9 travelled 4.03 m and cut 982 L, up from 3.33 m and 769 L. Slow ticks fell from 55 to 0. On low grip they fell from 31 to 3 with cut increasing from 734 to 777 L. The firm pass stayed at 4.74 m and 2,269 L. |
| PS14 v31 and G14 v15 | Check vertical and fore-aft components of contact vectors at both outer corners. Retain scalar support. Track speed loss over a short interval under load so repeated readings between drops do not reset relief. | Both machines halted descent on the first loaded sample and lifted on sustained contact. A sideways rub and wood contact left lowering available. In the stepped slowdown at 60 Hz, lift requests rose from zero to 22% on PS14 and 86% on G14. A 0.01 m/s oscillation alone caused no lift. |
| PB600 v7 | Hold the edge between closely spaced impacts. Only a fresh bog adds to the limited recovery height. | During one second of intermittent cutting the blade rose 39–45 mm. Previously it descended 112 mm. |
| M800 v9 | Let evidence of a blockage fade between tooth strikes. Require renewed contact to initiate timber relief. | The head rose about 3° instead of staying pinned, then returned within 0.6° of the start after clearing. This checks head motion only. |
| T320 v10 | Allow gentle re-entry below 0.055 m/s when both belts move, speed agrees with the belts and the tractor has stopped tipping. | At 0.04 m/s with spinning tracks the guard held. After grip returned, depth reached 347 mm of a 350 mm target in five seconds, up from 73 mm. |

The D9 measurements use the [coupled push](#d9-push-test-and-fleet-control-changes) at 60 Hz. The two five-second stress cases must each spend fewer than ten ticks below 0.15 m/s after the first second and meet minimum travel and cut volumes. On the hard rise a track station penetrated the test bed by up to 84 mm during the final 20 ticks. Before that interval the crawler had already covered 3.72 m and cut 919 L. Treat the final stretch cautiously because the fixture approximates track support. The soft bed still reaches the chassis guard, now at 4.57 s versus 4.67 s before. Its shorter run limits comparisons. Do not infer improved flotation. The remaining rows use packaged scripts with prescribed inputs at 30, 60 and 120 Hz. PB600 and M800 lose contact for 33 ms out of every 100 ms. The road tests supply both vector and scalar force formats. The live contact format, terrain samples, recovery on a bank, timber fracture and final trench profile need in-game checks.

## Terrain smoothing

D9 v12, G14 v13, PS14 v29 and PB600 v5 add [Smooth terrain](grade-sticks.md) through the Apple Silicon fleet plugin. The terrain adapter feeds the existing grade controller, tilt limits, pump and load relief. The PS14 already has a cutting-lip measurement here, so skip its native bowl-to-knife correction. Power, rates, capacities, vehicle IDs, grade sticks and saves are unchanged. T320 and M800 keep their existing packages.

The native sampler measures the left, centre and right stations. It takes the median of the three symmetric height averages at 1, 2 and 3 m from each station. This reproduces steady grades and rejects one isolated reading. Remove the longitudinal rise from blade yaw before limiting crossfall. If the centre disagrees with the end average by 25 cm, prefer the centre and remove bank compensation. The target is limited to 8 cm of cut or 18 cm of fill relative to the representative bed. These are target limits, not guarantees about individual corners. Anchor the target in the world between samples to avoid digging deeper in place. A new fit normally needs 12 cm of movement. Refuse a strip crossing the site boundary.

### What the checks measure

* `python3 verify.py` rebuilds the release archives, checks geometry and configuration, and exercises the scripts with synthetic machine inputs. Set `LUAU` to a [Luau CLI](https://github.com/luau-lang/luau/releases/tag/0.751) executable to repeat the controller fixtures in the upstream VM. The extra run exposed a two-argument arctangent difference in the old test fixtures. The VM uses its own math library. Dirt Town supplies its own bindings when playing.
* With the Mac native link enabled, the moving test drives 22 m up a 10% line with three short disturbances, independent carrier heave and delayed lift feedback. At 60 Hz with 1.03 m/s and 100 ms delay the simulated edge RMS errors were D9 10.1 mm, G14 10.1 mm, PS14 14.4 mm and PB600 13.5 mm. At 1.78 m/s and 150 ms they were 20.5, 23.0, 26.0 and 24.1 mm respectively. Speeds reflect earlier D9 AUTO observations. Delays are assumptions. This measures vertical blade tracking with prescribed motion. It cannot predict final surface roughness or actual soil flow.
* Separately, run `python3 tests/mac_game.py "/path/to/Dirt Town"` with Unicorn 2.1.4 and a C++17 compiler. It checks the installed binary digest first. Only the supported D2C66119 build is accepted. Isolated ARM64 instructions read synthetic cells and layer data, then feed 84 terrain queries through the four actual smoothing profiles. The stock blade minimum and 45 native lift cases use a synthetic box and supplied gains. This established that out-of-map queries can return edge soil. It does not run the game loop. Keep the executable and third-party tooling outside the repo.

**Offline handoff.** All six archives passed verification, including 17 upstream Luau fixture runs. The four updated vehicle folders matched their ZIPs and the installed fleet plugin matched the signed build after backup. Dirt Town remained closed.

**Still to test in game.** Confirm the shortcut registers separately from slash, the toast appears and smoothing releases on manual override. Compare repeat passes over the same short hill at range 1. Measure actual before/after heights, cut load, hydraulic delay and retained material separately. Check an angled G14 against a shoulder, PS14 discharge after loading, D9 stall recovery and the PB600 wings. The Mac installation has references to scripted drives and headless captures. No retail headless invocation was verified.

### Retail ARM64 regression suite

Run `python3 verify.py --retail` on the Mac. This rebuilds the same releases as the normal checks and runs the optional retail calculations on those exact archives. The Mac defaults to the Steam executable and looks for Python and Luau under `~/Library/Caches/PrairieFleetTests/bin`. Override with `DIRT_TOWN_GAME`, `DIRT_TOWN_EMU_PYTHON` (Python 3.11+ with Unicorn 2.1.4) and `LUAU` (tested with 0.751). Lua and a C++17 compiler are required. Without Luau the live fixture still uses Lua but the independent replay is skipped. Keep tools and game files outside the repo. A different executable digest stops the retail checks. Recheck the routines and data layout before accepting any new build.

The runner reads selected instructions from the local D2C66119 executable. It runs them under instruction limits with separate synthetic memory, five library callbacks, a single-threaded lock stub and a private thread-local buffer. It never starts Steam or the game. Python builds the input structures from the released TOML. This bypasses the retail parser, real key bindings, save loading and game scheduler. The cutting face and ground-enabled boxes stand in for the final collision geometry. Curved plate tessellation and the classification of decorative shapes remain unverified.

The six-archive run covered 630 input and range combinations, 240 motion readings including invalid body handles, 2,580 powered ram commands plus engine-off checks, 219 gimbal poses and 6,075 grade poses on the five grade-equipped machines. Another 264 D9 traction corrections from the plugin passed through the retail track mixer. This checks the left and right requests. Actual belt slip still requires ground contact.

**Hydraulics.** The tested command path keeps the next target within 5 mm or 0.005 radians of the measured position, subject to the stops. The velocity request can remain at full rate. Never infer actual travel from either output alone. Check physical motion under load on the T320 rakes, PS14 elevator and M800 drum before adjusting their rates.

**Moving checks before the fleet control changes.** The runner feeds retail terrain readings into the fleet C++ sampler, supplies either Smooth or surveyed AUTO readings to each packaged controller, and passes lift and roll requests through the retail ram code. Its next synthetic joint pose follows the position target. Upstream Luau replay matched both requests over 24 passes and 9,280 ticks. Each 12 m pass includes a 10 cm bump, a 13 cm dip, independent heave and roll, an 8% grade and 2% crossfall. The 30 Hz run climbs at 1.03 m/s. The two 60 Hz runs descend at 1.78 m/s with identical inputs except for joint response.

Centre height RMS error in millimetres relative to the underlying road line, excluding the first second at 60 Hz

| Vehicle | Smooth, fast | Smooth, slow | AUTO, fast | AUTO, slow |
| --- | ---: | ---: | ---: | ---: |
| D9 | 11.1 | 12.3 | 3.7 | 5.7 |
| G14 | 10.0 | 12.2 | 1.8 | 5.2 |
| PS14 | 15.7 | 19.6 | 14.4 | 18.8 |
| PB600 | 13.9 | 18.2 | 10.2 | 16.7 |

Fast moves 70% toward the commanded position per tick. Slow assumes a 150 ms first-order time constant. Both are sensitivity tests. The runner requires corrections both ways on both axes, RMS below 25 mm for centre and end-to-end height difference, and peak below 60 mm after settling. The road stays fixed. The fixture supplies chassis motion, linkage geometry, load and target plane. It cannot predict finished road quality, hydraulic force, traction, collisions, tree fracture, soil transport or FPS. A useful next comparison is simultaneous joint position, command, speed and edge height from a loaded pass in the game.

### Offscreen soil, contacts and wheel traction

On this Mac, `python3 verify.py --retail` also runs seven installed Metal compute kernels with API and shader validation and writes `build/soil-report.html`. Open the local HTML file to replay individual steps, compare cutting face dimensions and inspect traction curves. The screenshots are views of measured test data drawn by the report. No game renderer, game window or player profile is involved. The Metal checks require a Metal device and the Apple command line tools. The runner rejects changed shader digests before dispatch. Keep all game binaries, generated traces and reports local.

* **Surface movement.** Three dry 16 × 16 grids at 25 cm resolution ran for 24 pairs of `flow_out` and `flow_apply` each. The flat control stayed level. The single-cell mound spread to neighbours. On the 3 × 7 cell berm, peak layer thickness fell from 80.0 to 65.9 cm. Cells that gained soil gained 373.5 L in total. Each step conserved volume within 0.01 L. Material parameters and timestep settings are fixture inputs.
* **Loose grains.** The test runs `g_predict`, a CPU prefix sum of the game’s bin counts, `g_scatter`, `g_build`, five `g_solve` projections and `g_velocity` per tick. Each plate travels 0.90 m at 1 m/s through the same 196 grains at 60 Hz. The fixture uses the packaged width, height and thickness as a vertical box at 1 cm clearance. The raised D9 control at 25 cm clearance left every grain horizontally stationary. The counts below are sensitive to solver iteration count, grain spacing and contact at the very ends. One projection with full relaxation gave 168 on the D9. Five with 0.65 relaxation gave 172. These values are observations, not targets for tuning.
* **Sliding contact.** Thirty cases cover contact, separation, reversal, friction and normal load. A box as wide as one D9 shoe slides against a single grain. Check that the reaction opposes motion, matches momentum transfer and stays within the friction limit. This isolates a single contact. Track sinkage, grouser engagement and actual belt slip remain unverified.
* **Wheel traction.** The retail ARM64 calculation now reads the upright axle owner's Jolt mass, neutral box inertia and tyre contact position. It runs on both sides of each of the five axles. The 3,240 cases cover free rolling, spin, braking, reversal and zero load at 30, 60 and 120 Hz. The wheel tab compares 15 axle and grip curves with 49 torque samples each. At 10 kN normal load, 0.50 grip and 1,000 N m from rest for one 60 Hz tick, the PS14 front and back tyres produced 868 and 744 N. Both saturate at 5.2 kN. The G14 limit is 4.75 kN. These are independent wheel tests with imposed load, torque and grip. Chassis articulation, suspension motion and load transfer between axles are excluded.
* **Rotating inertia.** The G14 tests run the game's road drive inertia loop with unit hub ratios. They check neutral, all eight forward and six reverse ratios and the effect on each wheel's response to a fixed torque. The report uses neutral to isolate the tyre. The tests do not select shift points. The PS14 uses a different wheel drive. Its rotational inertia still uses a uniform annulus estimate from rim radius, tyre radius and mass.

| Face dimensions from | Grains moving forward over 10 cm |
| --- | ---: |
| D9 | 172 |
| G14 | 164 |
| PS14 | 116 |
| PB600 | 124 |
| T320 | 44 |
| D9 raised | 0 |

Those individual surface, plate and wheel checks remain independent. The T320 plate omits its chain and the PS14 plate omits its bowl. The M800 has no comparable grade face.

### D9 push test and fleet control changes

Run `python3 verify.py --retail` on the supported Mac. Open `build/d9-push.html` and switch between the eleven runs at the same time on the slider. The side view draws a schematic at the logged positions. It shows the centre strip of the soil bed and projects loose material from the full width of the blade. All eleven runs start from rest in first range at full forward demand. Each attempts five seconds at 60 Hz on a 15 cm rise. The Soft ground control stops at the first detected lower chassis corner touching the bed. Belly support continues with sampled contact impulses. The checks retain the original 3.5 second comparison window. It never opens a game window, loads a save or issues live inputs.

**Where the measurements come from**

1. The packaged D9 step runs in Lua. Upstream Luau replays its inputs and checks lift, bank and track trim. The Mac plugin runs in a separate fixture with a stub loader. Its site callback reads the moving edge, blade left axis and tractor forward axis. The plugin requests nine heights from the retail terrain reader, normalizes horizontal travel and applies the previous step's trim through its own seat filter. The fixture supplies the poses, level target and full forward pedal. The straight push may never request asymmetric trim. Another 264 mixer tests exercise that path directly.
2. The installed ARM64 calculations handle the blade reference, grade errors, valve commands, seat mixing, both track histories, brake rise and range smoothing. The game now passes the selected range to the hydrostatic drive itself. The earlier fixture scaled top speed in another input, changing compliance. After motion prediction the guest groups loaded stations, constructs the effective mass matrix and limits, solves one or two belts, distributes forward impulses and applies them to Jolt before lateral impulses. It reads back belt speeds and load. This path uses fixed ground and skips optional warm starting.
3. Jolt instructions apply gravity, forces and torques once and integrate the resulting motion. The fixture combines the three authored masses and neutral inertia boxes into one body. It supplies lift and tilt pivots, a 70% actuator response per tick and rolling resistance. Retail calculations place the 16 track stations, set spring and stop coefficients from the carrier and parser defaults, and evaluate the force at each loaded station. The fixture solves vertical speeds implicitly, compares predicted and guest forces and supplies the bearing cap. This omits the full suspension contact search. Only Belly support includes a sampled chassis response.
4. The game's dry material calculation provides both cutting pressure and the bearing limit under each loaded station inside the test bed. The retail calculation reads neighbouring columns, including heights one and two cells away. On a flat patch the chosen loose, half-packed and fully packed reference cases return 370, 463 and 740 kPa. Raising one column 10 cm above its neighbours reduces its resistance to 60% of the flat result. These are synthetic material settings.
5. After a rigid approach the fixture projects rectangular shoe patches onto 25 cm cells. Retail code projects travel along the track axis. The fixture still uses station spacing for each rectangle and load-weights overlapping exposures. The travel calculation now divides by the 3.966 m effective length computed for the entire D9 belt. Dividing by station spacing had exaggerated compaction. The retail dry compaction calculation updates the 16-bit packing fraction and reduces layer thickness. Each cell carries that state into the next contact. Zero load, saturation, repeated passes, forward and reverse motion, thin layers and depth limits have separate checks. In the depth check, settings below the material's 20 cm depth floor give the same shrink. The D9's 36 cm setting gives 1.8 times as much on a thick layer.
6. The fixture measures swept area in 1 cm increments along travel and converts the material pressure to a bounded cutting force. Each 15.625 L parcel enters a 16 m square Metal collision field surrounding the 8 m lane. The installed grain kernels return normal and tangential impulses to the chassis on the following tick. The volume check accounts separately for compression, live grains including spill, and the fractional parcel at the edge. Final binning does not predict settled pile shape.

**Comparisons.** Firm soil and No packing isolate settlement. Prepacked rise starts at the same height after 120 synthetic load steps at 160 kPa. Low grip and Soft ground use the same 0.15 grip with bearing parameters of 1,000 and 380 kPa respectively. Fixed lift holds the arm after the first second of the low-grip pass. No grain drag disconnects only the loose material reaction. Blade up must produce zero cut even with the tracks compressing soil.

**Regression coverage.** The D9, M800, PB600 and T320 have 360 steady drive checks across three ranges and three tick rates. Additional tests exercise history wraparound, gear changes, reversals, brake application and release, spring loading and unloading, a 1:3 split of contact load, lateral slip and driving on one or neither belt. The D9 reaches full straight demand in 24 ticks at 60 Hz. A stationary 1 mm deflection gives about 20.3 kN per D9 station before bearing limits. A 1 mm compression in a single tick gives about 49.9 kN.

**D9 v13 baseline before the [recovery update](#recovery-under-load).** Slow ticks count speeds below 0.15 m/s after the first second. Settlement is the maximum permanent compression of a cell. Sink is the deepest shoe bottom below the current surface. The two maxima can occur at different locations and times. The side view is a schematic. Small changes in particle contacts can change the last ticks.

| D9 v13 | Duration | Travel | Cut | Slow ticks | Settlement | Peak sink |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Firm soil | 5.00 s | 4.74 m | 2.269 m³ | 0 | 2.5 mm | 8.3 mm |
| Blade up | 5.00 s | 5.03 m | 0.000 m³ | 0 | 2.6 mm | 120.5 mm |
| Low grip | 5.00 s | 3.69 m | 0.734 m³ | 31 | 2.2 mm | 7.5 mm |
| Fixed lift | 5.00 s | 1.66 m | 0.362 m³ | 177 | 1.2 mm | 2.7 mm |
| Hard cut | 5.00 s | 3.33 m | 0.769 m³ | 55 | 2.0 mm | 7.6 mm |
| Soft ground | 4.67 s | 3.27 m | 0.618 m³ | 38 | 2.5 mm | 268.0 mm |
| No packing | 5.00 s | 4.74 m | 2.269 m³ | 0 | 0.0 mm | 5.9 mm |
| Prepacked rise | 5.00 s | 4.73 m | 2.258 m³ | 0 | 2.4 mm | 7.7 mm |
| No grain drag | 5.00 s | 4.77 m | 2.317 m³ | 0 | 2.6 mm | 7.4 mm |

The compression check requires over 1 mm of chassis height difference and over 0.1 L of cut volume difference between the packing and no-packing runs. Peak differences were 1.91 mm and 6.93 L. The final cut volumes can coincide even when the passes differ substantially in the middle. Mean pull from 2.0 to 3.5 seconds was 276.8 kN with loose grain feedback and 251.0 kN without it. Prepacking the rise increased mean cutting resistance from 168 to 176 kN. Six parcels left the central lane in the firm pass and stayed in the surrounding collision field.

**Important failure cases.** The low-grip pass recovered in the original 3.5 s window but slowed to 0.10 m/s at the end. The hard pass recovered to 0.97 m/s. The blade-up run crossed an uncut rise, where a station penetrated 120 mm. The soft run reached 7.6 degrees nose down with the edge 247 mm below target when a lower chassis corner reached the soil. Continuing without chassis contact forces previously exceeded the 0.2 radian pose limit. Keep that guard and stop before the next solve at the first detected corner contact. The corner check samples ground-enabled tractor boxes. It cannot establish the exact instant of first contact across a whole face. Treat both large penetrations as evidence of a limitation of the fixture. Verify support forces, pitch and edge clearance against live data before changing the D9 controller based on these results.

**D9 v13.** After a confirmed bog, the controller feathers the return into the same bank for up to 1.5 seconds. Under heavy drive load a buried edge can request lift again as forward speed returns. Manual takeover, a turn or reversing clears this intervention. Normal power, blade rates and track settings are unchanged.

The following earlier 3.5 second comparisons used the original simplified body and fixed cutting pressure. Keep these as historical controller measurements.

| 60 Hz synthetic pass | v12 travel | v13 travel | v12 cut | v13 cut | Ticks below 0.15 m/s after 1 s, old → new |
| --- | ---: | ---: | ---: | ---: | ---: |
| Firm, grip 0.55 and 370 kPa | 3.42 m | 3.42 m | 1.469 m³ | 1.469 m³ | 0 → 0 |
| Loose, grip 0.15 and 370 kPa | 2.65 m | 2.65 m | 0.456 m³ | 0.448 m³ | 23 → 23 |
| Hard, grip 0.55 and 1200 kPa | 2.21 m | 2.80 m | 0.345 m³ | 0.430 m³ | 44 → 13 |

In a separate eight-bed comparison, the four hardest cases (950–1300 kPa) each improved travel and cut volume. Slow ticks fell from 29, 35, 48 and 50 to 0, 0, 18 and 33. The other four cases had no slow ticks with either version. The loose pass above traded 8 L of cut for the same progress. These are sensitivity checks on dry, synthetic ground with chosen grip and strength.

**Other vehicles.** The seat checks now exercise all 69 named inputs including range selectors, releasing each non-selector while its neighbours remain active. The hydraulic fixtures cover 43 rams. The tests operate on control channels after key mapping. They cannot verify the player's bindings.

| Machine | Control change | Offline comparison |
| --- | --- | --- |
| G14 v14 | With tilt lock off, height follows changes in grade relative to the drawbar. Bank stays manual. | At 60 Hz with 100 ms lag, centre RMS fell from 24.0 to 8.5 mm on the moving target. The test also covers 30 and 120 Hz. |
| PS14 v30 | Respond earlier to a rising line while limiting extra lift near grade. A 7% manual lift input releases AUTO. The trunnion sign stays inverted. | On the 8.05% ramp at 60 Hz peak lag fell from 19.9 to 17.7 mm. The test checks level recovery and no unintended discharge. |
| PB600 v6 | Anticipate carrier motion on an unloaded blade. Clear the estimate in relief, on braking and when backing up. | The delayed 22 m terrain test at 60 Hz improved from 13.5 to 11.9 mm RMS at 1.03 m/s and from 24.1 to 21.3 mm at 1.78 m/s. The higher-speed 30 Hz peak fell from 68.2 to 67.7 mm. |
| T320 v9 | A braked stop or rollback beyond 0.025 m/s blocks further automatic lowering. Cutting and lifting can continue. | Held 1 m depth within 15 mm during a deeper request on the brake. Reached 3 m after release at all three test rates. |
| M800 v8 | Skip the extra timber pressure pulse on reverse selection or a steering demand of 20% or more. | With contact present, the pulse stays off through braking, reverse and turning, then resumes on a straight approach. |

**Limits and live follow-up.** The retail world, multi-body joint solver, grouser penetration and conversion of intact soil to grains remain outside this test. The reference runs assume full available engine power. Power split uses the estimated hoist draw. Soil properties, contact area, the vertical prediction, cut impulse reported to the controller, plate geometry and parcel creation are fixture inputs or approximations. The plate omits the curved mouldboard and wings. Compare measured speed, pitch, edge position and time to recover on the same uphill run before tuning machine power. The straight test does not establish sidehill stability, pile retention, tree cutting, water interaction or frame rate. All six releases still require in-game testing.

## Keyboard conventions for the fleet

Keep grade adjustments together by the arrow keys. Preserve the native comma and period offset controls and slash for grade hold. For finer steps, prefer Left Shift with comma and period if the game can distinguish them from the normal steps. Keep the normal adjustment direction. Check for simultaneous activation and conflicts with the active machine, camera and player controls before assigning anything. Leave 1, 2 and 3 available for speed ranges.

Apply these conventions to the G14, PS14 and future implements. Keep personal bindings local. No fine-step commands are implemented in the current vehicles. The [Mac drive and grade notes](mac-scripting.md#speed-ranges) cover the current speed-control limits.

## Build and verify

From the repository root run `python3 verify.py`. Python 3.11+ and a Lua interpreter are sufficient for routine tests. The script also checks DIGM headers, rig references, axle ownership and the grade edge. The original cloud workspace ran additional mesh and mod checks using external tools. These tools are excluded from this repository. The game remains the final check for compatibility.

The PS14 v8 and G14 v2 controller snapshots in tests/baseline are historical references. The v9 scraper used the v8 height controller. Keep the comparison stable as new controllers evolve.

## Fleet handling update

These builds address the [six-machine review](fleet-mechanical-review.md). The comparison below uses the same synthetic sensor cases as the review. All six packaged controllers passed `python3 verify.py` at 30, 60 and 120 Hz, including the Mac SDK and native control bridge tests. Each installed folder matched its release ZIP and the installed Apple Silicon fleet library matched the signed build. Dirt Town stayed closed. **None of these numbers are results from a live drive.**

| Machine | Result at 60 Hz | Check on the next drive |
| --- | --- | --- |
| PS14 v28 | Held on tick one at 6,000 and 43,320 cut force. First upward requests at 0.350 and 0.133 s. | Compare coast distance and reversal on a familiar hill. Watch the real flight, then check the hollow behind the knife. |
| G14 v12 | Held on tick one at both loads. Lift began at 0.467 and 0.117 s. The angled corner test kept both ends within 1 mm of equal rise. | Compare turn entry and release in 1 and 2 with travel in 3. Check side casting at the circle stop. |
| D9 v11 | The buried corner with 1% drive load, 0.04 m/s advance and both belts overrunning held immediately and lifted at 0.167 s. | Compare single-track trim time under a straight push and when turning. Check the reach warning over a crest. |
| PB600 v4 | Held on first contact, then lifted at 0.183 s at both 32,000 and 43,320. | Brush a single wing against a bank. Check swing direction on a wide bend and J/L takeover. |
| T320 v8 | The 0.60 m bed replay stopped at 0.530 m depth after slip and coast. Six seconds back at 0.125 m/s restored 0.947 m depth, previously about 0.67 m. | Confirm the incoming bed in a real trench, especially across a dip, and check left discharge. |
| M800 v7 | A moving shaft against timber at 0.005 m/s went from −4.20° to −1.20° under low load and +0.80° at high load. Previously it reached +10.92°. | Check re-entry against branches and real logs. No wood fracture or standing tree removal was simulated. |

### PS14 v28 and G14 v12

A [common contact check](../src/grade_core.luau) uses force, optional clearance and localized tip contact. Light resistance at 1,200 still allows descent. The scraper applies the guard before valve inversion and stays released through sustained rollback. The grader limits negative tip speeds before solving for lift and bank, then checks chassis clearance. The grader's work ranges soften full steering input on the updated Mac plugin. Full travel, release, braking and reverse remain available. Intentional articulation stays manual. There is no verified tip tracking benefit to automatic articulation yet.

The scraper retains the existing swept-volume and moving-cut thresholds. Load confirmation also needs measured travel of the lowered flight during cutting. A partial stroke of at least 30 cm qualifies. A blocked slide cannot establish a load on elapsed time alone. A full plate push or manual reset clears the estimate. Rear terrain still tapers feed. The wheel drive uses modest engine drag and direction-change braking with the same rated pull, ratios and power. Verify parameter acceptance and downhill behaviour in the game. Neither wheeled range limiter operates the service brake.

### Prairie D9 v11

The low-load rescue requires straight forward work, cut force, independent evidence of burial or edge contact and both belts outrunning the machine. Differential trim is separate. A smaller sustained lead now qualifies, with the previous dwell and maximum trim. A steering tap or brake still cancels the correction. The log adds cumulative seconds at the bottom and top with unreachable targets (`stop_s`), effective shallow-cut limits (`limited_s`) and applied left and right corrections (`trim_s`). The reach notice follows a sustained stop. No extra mechanical travel was added.

### Prairie Channel T320 v8

Limit each ordinary relief step to approximately 7 cm of clearance above the lower of the incoming and pass surfaces, using boom reach to convert the remaining lift into degrees. Keep the filtered pass surface for cutting so a sudden dip cannot command a plunge. Pitch recovery and jam escape retain independent authority. Without a terrain reading the original staged depth fallback remains.

### Hydraulics and feedback

[Shared diagnostics](../src/hydraulics.luau) sample pump load, drive load, requested motion and joint speed at trace time. A question mark means unavailable. These are raw signals and their timing and units need live confirmation. At high pump load the scraper pauses automatic material handling during relief, the D9 defers automatic squaring during lift, and the PB600 yields finisher steering. Manual controls retain priority. The groomer checks centre and wing ground loads separately when slow. The M800 separates straight travel loss, belt slip and actual shaft jam. Its normal unload is anchored to the first bite and releases gradually when progress returns.

## Fleet traction and stall recovery

The [six-vehicle mechanical review](fleet-mechanical-review.md) compares the earlier installed controllers with Nexus and public source examples. It documents the first downward requests on PS14, G14 and PB600, the T320's excessive lift after prolonged slip and the limits of the D9 trim evidence. These are follow-up tests and recommendations. The vehicle versions below are unchanged by the review.

**Track response.** The [D9 review](#d9-v8-drive-and-source-review) identified weaker defaults on all three of these machines. The new values are initial tuning choices. The wide groomer keeps the lowest lateral resistance for pivots. The mulcher favours frequent changes of direction. The trencher uses the stock dozer's forward grip and a slower response than the mulcher for lining up a cut. Power, rimpull, rolling resistance, shoe dimensions and speed ranges stay the same.

| Vehicle | Keyed | Longitudinal | Lateral | Drive stroke in seconds |
| --- | ---: | ---: | ---: | ---: |
| Previous defaults | 0 | 1.50 | 0.75 | 0.76 groomer, 0.62 others |
| PB600 v3 | 0.60 | 1.90 | 0.80 | 0.52 |
| M800 v6 | 0.90 | 2.15 | 0.85 | 0.46 |
| T320 v6 | 1.00 | 2.25 | 0.95 | 0.54 |

**PB600 v3.** Pivot and turn settings rise to 0.70 and 0.82. A levelling axis opposes arm rotation ahead of manual blade adjustments. The cutting edge follows the 1.379 m arm arc. Lowering the stop to −16.25° preserves cutting depth with the blade square. Across 163 lift positions the front cylinder pins stayed within the visual stroke and both push bars cleared flat ground. Square blade travel changes from −0.068 to +1.128 m to −0.072 to +0.880 m. The 25 cm reduction in carry clearance needs checking on crests.

Under a sustained heavy push the controller records the arm height at the stall and raises its minimum height by up to 20 cm. Losing cutting resistance alone cannot release that hold while stationary. Once forward speed reaches 0.15 m/s for 0.32 s without another confirmed bog, the minimum height settles at 14 cm/s. Braking, reversing or manual lift cancels assistance. Rear float and wing controls are unchanged.

**PS14 v27 and G14 v11.** The scraper blocks descent at the trunnion once forward demand and recent blade contact confirm a stall below 0.25 m/s for 0.35 s. It retains the guard for 0.35 s after breaking free under power. This works before valve inversion and leaves the original 52 cm relief cap, cross-levelling and material handling intact. The grader already lifted through both cases using its own drawbar control. Grade calculation and tyre settings are unchanged.

**Offline and installation.** All six packages passed `python3 verify.py` including the Mac plugin checks. At 30, 60 and 120 Hz, the [road tests](../tests/road.lua) changed the target gap from 31.6 to 53.8 cm after 0.55 and 1.5 seconds at 0.01 m/s and 77,385 N. Neither wheeled controller requested descent while pinned and both resumed tracking after release. The [groomer test](../tests/groom.lua) changed the gap after 1.5 seconds, allowed the arms to move and measured 20 cm of relief within 3 mm. The blade stayed up through a stationary loss of contact. These cases passed again against the installed scripts. All four updated installations matched their archives. Previous versions and local saves were backed up. D9 and G14 matched their prior releases.

**Pending in game.** Dirt Town stayed closed. Verify that a saved PB600 restores with the new axis. Check pivot scrub, slopes, stopping distance, holding a straight trench, turning with the mulcher head down and the scraper's return to grade after a stall. The tests exercise control commands and static geometry. Actual soil grip, tree breakage and hydraulic response require a drive.

## Prairie Channel T320 v7

**Pass control.** Keep the selected floor and offset throughout. The optional Mac profile samples a line 1 m ahead of the bar lip, inside the cut. Limit each pass to 35 cm below its median ground height. Reduce that allowance to as little as 15 cm as residual cross-slope increases. The reference can rise over a ridge but descends only with forward progress. A new engagement surveys again. On a machine without a profile the grade pass starts 35 cm below track centre with K/L adjustment. Free cut without a profile retains direct depth selection. The same plugin still supplies the existing PS14 and G14 profiles. They work at a forward edge with wheel feedback and keep their own relief logic.

**Stability.** Compare forward motion with the slower positive belt under straight forward demand. Inhibit lowering immediately on slip, high drive load at low speed or rollback under power. Accumulate 0.35 s of lost progress before taking 1.6° lift steps at half-second intervals. Nose drop of about 2° while nearly stopped can initiate relief even without throttle. Ease back into grade when travel resumes. Selecting reverse stows immediately. Short rollback spikes pause descent. Separate bank, reach and relief notices appear once per engagement. The deep-grade warning estimates level-ground reach. A lower working bench can still be necessary.

**Chain and spoil.** The [conventional rear boom](https://patentimages.storage.googleapis.com/63/e2/b2/bb7f565b56608c/CA2426575C.pdf#page=3) working run climbs the face under the boom. A [head and throat design](https://patents.google.com/patent/US6012241A/en) transfers soil to a lateral conveyor. Our four moving flights now have a cutting lip, back and side cheeks. Each follows the loop at a fixed orientation relative to the boom. The visible teeth share the flight's physical cup. A 1.6 m lower plate and three curved-guide segments support material approaching the head. A receiving apron leads to the cross pan. The left sweep still lifts for its return. Body IDs, joint order, chain speed, engine and hydraulic settings are unchanged.

**Offline results.** All six archives passed `python3 verify.py`. The installed T320 matched all six archive files and the signed plugin matched its build. The installed controller passed tests at 30, 60 and 120 Hz. With supplied soil elevations of 0, −0.35 and −0.70 m the cutter settled at depths of 0.35, 0.70 and 1.02 m on the same −1.02 m design. With v6 Valley belt speeds, 0.005 m/s travel and 1% load, the simulated cutter lifted from 35 cm to 23 cm depth in 0.6 s. On an already open 28 m finishing pass the largest sampled centre and cross errors stayed below 16 and 5 mm.

**Transfer checks.** Across 355 pitch and bank poses the sampled minimum gaps were 21 mm at the bar and 59 mm to the carrier and discharge parts. Separate packed-mesh checks at both bank stops found no sampled triangle crossings. An ideal point leaving the last guide along the tangent reached the paddle footprint at each quarter metre of nominal depth from 0.25 to 3 m, at 100% and 90% of chain speed on level tracks. The shallowest 90% case clears the pan edge by only about 15 mm. Actual release angle, slip, collisions, cross-slope and material sticking can change this result significantly.

**Pending in game.** Dirt Town stayed closed. Confirm the existing vehicle loads, the upper return reports negative speed, terrain readings stay plausible and a repeat pass deepens the same line. Check for spoil falling back, particularly at the shallow entrance and on steep banks. Compare [bed and left outlet measurements](mac-scripting.md#terrain-readings-for-the-ps14-and-g14) with visible discharge and inspect the settled channel for high spots. Offline checks cannot show whether the ditch drains.

## Prairie Channel T320 v6 Valley diversion

**Drive.** The first session recorded manual travel only. In the following session the T320 followed sticks. Across two early attempts the estimated target (`floor + err`) was 4.07–4.51 m below the carrier reference. The boom was within 0.2° of its −63° lower stop in 19 readings across the session. The median remaining shortfall there was 1.80 m. The controller calculates `floor` from machine geometry relative to the carrier. It does not sample the excavated bed.

**Lost progress.** In the two early attempts, 40 full-forward travel records with brakes off had median left and right belt speeds of 0.102 and 0.112 m/s. Median forward speed was 0.005 m/s and reported drive load peaked at 0.03. The current recovery timer requires forward demand, speed below 0.055 m/s and either rollback faster than 0.025 m/s or drive load above 0.80 for more than 0.45 s. The highest sampled timer value was 0.12 s. A pinned machine with slipping tracks can therefore miss relief. Of seven logged stows, four were due to rollback, two to reverse input and one to excess forward speed. The controller issued 29 combined bank or depth limit warnings.

**Reachable pass.** At the +3 m offset the 33 full-forward samples had median speed 0.285 m/s. Median absolute cutter error against the raised grade was 6 mm across 17 tool readings. Belt speeds, carrier position and the offset all changed between attempts. This is not a controlled comparison. Later the elevated target ran into the upper boom stop. Near the end, bank reached +6° and residual end-to-end error peaked at 74 mm in the final four readings. All 120 numeric upper rake speeds were +2.20 m/s. Maximum sampled flight lag was 0.103 m, below the 0.18 m jam threshold. Neither rake motion nor grade tracking establishes spoil throughput or a continuous downhill bed.

**Offline reproduction.** In the [T320 fixture](../tests/t320.lua) use a level design at −4.30 m with the chassis pitched −8°, full forward, 0.005 m/s travel, 0.105 and 0.113 m/s belt speeds and drive load 0.01. At 30, 60 and 120 Hz the installed controller reached −63° and stayed 1.64 m above target. Changing only load to 0.95 produced full lift within 0.6 s. Restoring low load and raising the target 3 m brought error below 3 mm after settling. This checks control logic on fixed supports without soil.

**Priorities.** Detect persistent loss of forward progress using both belts, including crawl speed. Exclude braking, reversing and pivots. Limit the initial plunge, lift in small increments until travel resumes and return gradually. Preserve the selected final grade through successive passes. Distinguish depth, bank and rollback in the feedback and suppress repeated limit warnings. Keep immediate stow for deliberate reverse. Measure actual bed height and left discharge before changing chain speed. If the intended floor remains beyond reach, lower the working bench first. No vehicle changes in this review.

## Prairie Channel T320 v5

**Drive on v4.** The driver reported improved digging. Of 75 numeric upper-run readings, 73 were positive with a median of 2.20 m/s. The log showed cutting resistance during free cut. Neither the amount discharged nor the settled profile was measured.

**Narrow cut.** The same T320 now has a centred 1 m lip and grade reference, 94 cm rakes, deck and hood, and a 92 cm trailing shoe. The 2.20 m inside track spacing gives 60 cm per side on a straight, level pass, previously 10 cm. Shorter clevises bring the lift rods inward. The bar and each rake have estimated masses of 3,400 kg and 90 kg respectively. The control uses the rake half width for tooth height and the full lip for cross slope. The carrier, drive, hydraulic rates, chain speed, pan and left sweep retain their v4 settings. The PS14 and G14 retain their own working widths.

**Offline and installation.** All six archives passed `python3 verify.py`. The installed T320 matched v5 and the other five installations matched their releases. Across 355 pitch and bank combinations the narrow tool collision shapes stayed at least 85 mm inside the projected track lines. Smallest sampled clearances were 21 mm to the bar and 72 mm to the carrier and discharge assembly. The packed Blender model passed sampled interference checks at both bank stops. The 28 m synthetic grade test at 30, 60 and 120 Hz stayed within 16 mm at the centre and 5 mm across the lip. Separate tests held the low rake end within 6 mm of flat grade at ±10° carrier roll.

**Pending in game.** Check that the lighter boom still settles smoothly and throws spoil clear. Try a straight shallow pass followed by a deeper pass along the same centreline. Actual bank support depends on soil slump, slope and how closely the cutter follows the tracks. No v5 playtest yet.

## Prairie Channel T320 v4

**First drive on v3.** The free-cut log showed the four rakes following their targets and the sweep cycling. The upper rakes ran away from the discharge pan. During the final 0.75 m request the carrier moved as slowly as −0.08 m/s on a roughly 4° uphill pitch. The driver also reported both travel keys acting in reverse. The old trace omitted input and belt speed, so it cannot establish the cause. Its floor value estimates tooth reach. It does not measure the resulting trench.

**Pickup and discharge.** Decreasing loop phase brings the rakes up around the buried tip, along the supported upper run and down beside the cross pan. The deck spans both turn centres and leaves 28 mm under the rakes, down from 103 mm. Four grain guides wrap the rising turn. The fixed cutting lip sits 100 mm lower in the neutral pose and slightly closer to the tractor for clearance. The grade reference includes the new geometry. The nominal loop speed is 2.20 m/s within the existing 2.45 m/s valve rates. Power, range shares and the left sweep are unchanged. Neither the PS14's reciprocating elevator nor the G14 has a comparable chain return.

**Drive.** Keep fleet defaults in the package. A local T320 travel override can reverse the pair independently of the dozer, other mods and gamepad. The travel trace now reports signed input, ground and belt speeds, brake, drive load and peak cutting resistance. The tool trace reports measured upper-run speed in bar coordinates. With forward input above 65% and brakes released, rollback faster than 0.025 m/s for over 0.45 s requests lift even at low drive load. Reverse input and faster rollback have separate stow messages.

**Offline.** All six archives passed `python3 verify.py`. The installed T320 matched the archive. Tests checked both straights and turns, relief under power, braking and coasting, reverse stow and grade following at 30, 60 and 120 Hz. Across 355 sampled poses the minimum clearances rounded to 21 mm at the bar and 57 mm at the carrier and discharge assembly. The packed mesh showed no crossings in the sampled Blender checks at either bank limit. A point leaving the leading rake face at full speed along the deck tangent reaches the sweep footprint at nominal depths of 0.25 through 2 m on level ground. This simple calculation ignores grain slip, impacts and losses.

**Pending in game.** With the tool raised, check that forward moves toward the hood and the reported pedal and both belts are positive. Check reverse and the stow message. Then try a shallow pass in first, watch for loose soil travelling up the deck and piling on the left, and measure the ditch after it settles. Deep cuts can fall short of the tray. Verify the native grade reference on deep passes where the hood could affect the selected low point. No v4 playtest yet.

## Prairie Channel T320 v3

**Drainage.** The game owns grade selection, engagement and offset. The packaged controller uses the fleet’s `readGrade` for the selected line. That error represents target plus offset minus sampled height. Following the PS14 measurements, the T320 reconstructs the lowest centre-plane point of the five bar shapes, including the shoe. It shifts that reference to the full swept path of the rakes. Successive surveyed elevations estimate local fall over at least 55 cm for the short horizontal correction. A switch of reference, a jump or lateral departure resets the estimate. The low end is protected during a bank correction. No terrain sampler, external plugin or changes to grade sticks are required. There is no change to shared PS14/G14 behaviour.

**Pitch and bank.** The carrier’s orientation gives pivot height relative to track centre. Tool up and forward vectors give the tooth envelope and actual cross tilt. The height loop anticipates pitch changes, plus carrier heave when following sticks. In free cut it targets a fixed vertical depth below track centre. Both modes level across the cut even if the selected road has crossfall. The boom gimbal applies Z bank then X lift, with ±6° hydraulic roll at 6°/s. The two existing pinned rams extend differentially. The machine retains its power rating and lift rate. The wider portal clears the banked picks. Shortening the pan by 6 cm increases the sampled carrier clearance from 15 to 57 mm at the bank limits.

**Controls.** Grade hold has priority over the separate free-cut toggle. Manual lift or roll releases both. Lost grade never resumes free cut. Stow centres the bank and raises the boom. Jam and drive-load relief override depth demand. The T320 trace includes mode, estimated floor relative to track centre, target error, pitch, bank, end-to-end rise, limit status and tool progress.

**Offline.** The six archives passed `python3 verify.py`. The installed T320 files matched v3 and the five other packages matched the previous installations. Checks covered 355 pitch and bank combinations, stroke limits, simultaneous hydraulic power, free cuts, lost and invalid readings, competing controls, offset edits, stops, takeover, reverse and blockage. The packed model was checked in Blender at both roll limits. The synthetic 28 m pass at 0.35 m/s used 2% fall, ±3° pitch, ±5° roll and ±25 cm carrier movement. The table reports worst sampled absolute errors after entry, using a simulated native probe and ideal rate-limited valves.

| Updates per second | Cutter centre | Rise across cutter |
| --- | --- | --- |
| 30 | 16.6 mm | 7.8 mm |
| 60 | 12.1 mm | 8.8 mm |
| 120 | 9.9 mm | 9.2 mm |

**Pending in game.** No game launch. Check v2 joint migration, the native reference on the moving bar, hold engagement and release, bank direction on uneven tracks, hydraulic lag, soil removal, side discharge and actual drainage. The simulation measures the cutter path. Soil can slump back and overload relief can leave a ridge.

## Prairie Channel T320 v2

**Appearance and fit.** The original discharge pan and step treads overlapped the rear track and belt. The arched shoe support lost thickness where its path ran parallel to the old fixed extrusion direction. V2 uses section normals along the arch, adds real support bosses, seats the shoe ribs against its backing plate and puts the ladder outside the shoes. The four travelling rakes have guide rollers on continuous inner rails. The outside pick rows still pitch with the boom and do not circulate. The cab, handrails and frame have new mounts.

**Discharge clearance.** Raised the tray, paddle and guide by 0.41 m and shortened the tray from 1.02 to 0.82 m front to back. The intermediate raised tray overlapped the moving cutter by 48 mm at the lower stop. The shorter tray keeps the 3.85 m cross stroke, 25 mm paddle gap and left outlet. The mesh and soil boxes share the same tray dimensions. No changes to cutter width, boom pivot, rig, hydraulic rates, controller or bindings.

**Validation.** All six archives passed `python3 verify.py`. The [assembly checks](../tests/t320.py) now check the step and pan against track dimensions, compare packed pan corners with collision shapes and check the sweep alignment. Across 71 boom poses the smallest sampled tool clearance to the carrier and discharge assembly was 72 mm. A separate Blender inspection of the packed mesh used six views, including a lowered boom. It checked the track shoes at rest against the carrier and sampled 17 positions of the cutters and discharge mechanism against the carrier, with five checks of the cutters against the bar. No triangle crossings remained in those samples. The T320 v2 installation matched all six packaged files. The game stayed closed. Check material transfer to the raised tray, loose-soil discharge and moving clearances under load in play.

## Prairie Channel T320 v1

**Design.** A 2 m cutting lip trails a 36,215 kg tracked machine (total including tools). The 2.2 m gap between track inner edges leaves only 10 cm on each side of a centred cut, so watch for collapsed banks. The operator sets depth below the track plane. There is no surveyed fall, terrain edit, grade-stick change or native plugin requirement. The quiet six-cylinder voice uses the same limits as the other five machines.

**Mechanism.** The [TX240 reference](https://github.com/RaresKeY/dirt-town-mods/blob/main/mods/vehicle-framework/src/vf_trencher.h) uses a Windows framework to excavate material and account for it during discharge. The T320 uses only original vehicle geometry, ordinary joint commands and native physical soil contact. One bar owns the blade face. Four additional cutting bodies follow a 5 m straight run and 0.595 m radius turns using paired hydraulic slides. They travel forward on the lower run. The side links and pick rows are fixed visual details. The rear cleaning shoe pitches with the bar. A fifth paddle pushes loose grains along a left-opening pan, rises and returns. It can only move material that actually enters the pan. The PS14 also uses a physical paddle, but handles loose bowl material and requires no cutting loop. The grader has no comparable mechanism.

**Depth and relief.** For positive downward pitch a, nominal depth in metres is 5.074 sin(a) + 0.117 cos(a) + 0.595 − 1.68. The slowest cutter limits the loop. Sustained drag at low speed with high drive load raises the boom. A blocked cutter or sweep lasting over two seconds disengages and requests stow. Manual boom input cancels automatic motion. Logs prefixed T320 report requested depth, pitch, travel speed, loop position, lag, sweep position, bog time and lift every two seconds while digging.

**Offline.** All six ZIPs passed `python3 verify.py` and matched the installed files. Checks cover 12 depth targets, 71 boom poses, pinned cylinders, nominal tool clearances and simultaneous power at relief. The moving bars cleared the fixed bar collision boxes by at least 35 mm along the nominal path. Synthetic hydraulics at 30, 60 and 120 Hz covered both runs, sweep return, controller restart, depth limits, reverse, manual takeover, disabled inputs, traction relief and blocked tools.

**Still to try in game.** Verify Mods accepts the item. Start on a short dry stretch at crawl, inspect the floor and spoil pile, then try a deeper pass. Check tooth lag under load, carrier stability, bank collapse, frame rate, and whether the trough captures enough soil. Neither the nominal width nor the target depth guarantees a finished channel or river flow. No game launch or live water test during installation.

## Prairie D9 v10

**Valley fixes.** The [v9 drive](#d9-v9-valley-drive) exposed two gaps in relief. A loaded stall now blocks descent immediately. The 0.16 s confirmation still applies to lifting so a brief impact alone cannot trigger a rescue lift. When forward input drops to coast during protection, the controller clears the raised target, holds off lowering for 0.30 s and ramps the maximum descent command from zero to full over one second. A brief pedal tap cannot bypass the ramp. Upward corrections and crossfall remain available. Manual takeover, float, braking, reverse and tight turns clear the ramp.

**Hillside passes.** With the Mac profile, the D9 uses the median of three soil elevations relative to the selected grade across the blade. In a straight forward cut it aims for 14 cm per pass, reducing toward 8 cm as speed falls under high load. If less soil remains, normal grade tracking finishes the cut. A moving pass can request at most 25% up from this calculation alone. The separate stall logic can still unload the blade. The controller takes the higher of these requests and retains the joint limits. A missing or invalid profile disables the shallow cut calculation. The stall guard and pedal release ramp also work without the plugin. No changes to power, tracks, geometry, bindings or grade sticks.

**Offline checks.** All six archives passed `python3 verify.py` with the Mac plugin checks. In the [D9 fixture](../tests/d9.lua) at 30, 60 and 120 Hz, the first loaded tick requested hold where v9 asked for 61% down. Both pedal releases at 0.713 and 0.328 m above target held before easing down. The one-sided stall still triggered lift at 0.167 s. With a target 1.21 m below level soil, full load and 100 ms valve delay, the settled bite measured 8.82 cm at 0.45 m/s and 14 cm at 1.4 m/s. A repeated pass simulation at 0.65 m/s finished within 1.3 mm of grade assuming the soil and carrier each drop by the previous cut depth. It cannot predict actual throughput, loose spoil movement or rutting.

**Fleet check.** A separate fixed-sensor check used the installed PS14 and G14 with the road fixture. At 0.04 m/s, full drive load, 43,320 cut force and a target 12.7 cm below the edge, both requested down on the first tick and lifted after 1.5 s. Moving the target 71.3 cm below the edge and releasing the pedal changed the PS14 from hold to full down. The G14 retained its drawbar lift. Recheck early descent on both and release on PS14 before changing the wheeled machines. They retain their own controllers.

**Installation and pending drive.** All six installed D9 files matched v10. Only the manifest and script differed from v9. The other five installations matched their releases. Dirt Town stayed closed. On Valley, check stop and restart during a heavy cut, cresting after successive passes, and changes of bank with spoil on one end. Watch `guard`, `down` and `bite` in the [blade diagnostics](mac-scripting.md#fleet-plugin-on-apple-silicon). A target far below the lowest physical blade position still requires another approach or pass.

### D9 v10 Valley drive

**Live observations.** The first v10 Valley session logged 711 D9 records including 268 straight forward AUTO samples. The next session logged T320 controller readings only. All 268 AUTO samples had nine terrain readings. Median absolute centre error was 1.8 cm, compared with 5.6 cm on the [v9 drive](#d9-v9-valley-drive). These passes differed substantially in slope and the logger favours transitions. The figures describe sampled edge position relative to the selected grade, not the finished road. Of 198 AUTO readings at 10° or more nose up, 151 were clear of both hoist stops. Their median absolute centre error was 1 cm.

**Protection.** Of 14 stall flags, ten coincided with a descent guard. Three commanded hold and seven lift. Each next logged speed was at least 0.71 m/s. The only downward request among the 14 had zero cut force and 47.2 cm minimum clearance. No sampled D9 record showed positive sustained relief. Three coast records showed the descent ramp starting at zero, all already at the lower stop. That leaves the full rescue lift and an unrestricted pedal release unverified in this drive.

**Hillsides.** The controller reported 37 shallow pass targets, median 10.2 cm. In 32 the arm was already at −11.3°. The median remaining distance to grade in those 32 was 44.8 cm. One climb had 14 consecutive such readings, with speed between 0.54 and 1.24 m/s. Grade was up to 1.184 m below the edge. Across all forward AUTO records, 19 of 20 errors over 50 cm were at a lift stop. The other five shallow pass readings included three upward commands. In one, a 10.6 cm bite target produced 25% up where grade and preview alone would have asked for approximately 6% down. Other commands also reflect crossfall protection and preview. The reported bite is a candidate limit before those constraints and the travel stops. It cannot establish actual cut depth.

**Offline geometry and priorities.** Using the [packed linkage fixture](../tests/d9.py), the square edge reaches 0.608 m below the level track plane. At −12.35° it reaches 0.679 m with less than 1 mm left above the fixture's 40 mm rod overlap requirement. At −12.4° it fails that check. With the existing stop, a square, unbanked blade pitched 5° forward moves its edge about 8.1 cm lower vertically at 22° tractor pitch. This assumes a fixed chassis. It also shifts the cutting point horizontally and changes bite angle. Test manually before automating. Compare pushing resistance, crest behaviour and the soil left behind. Preserve manual pitch and avoid increasing rake while stalled. For the next drive, distinguish a requested depth from an actual valve intervention, count time at each stop, and capture median clearance and the trailing profile. The last loader launch replaced the previous detailed terrain trace. No vehicle changes in this review.

## Prairie D9 v9

**Drive and blade.** The D9 specifies the [stock track settings](#d9-v8-drive-and-source-review) explicitly. Drive stroke takes 0.40 s, brake rise takes 0.14 s and pivot speed rises from 0.78 to 0.86. Engine power, mass, rimpull, ranges, shoe size and compaction depth stay unchanged. Steering and braking still override individual track trim.

The new levelling axis cancels push arm rotation before applying the operator's blade angles. Pitch stays relative to the chassis. Grade prediction follows the ball joint arc, 3.90 m forward and 0.19 m above the lift pivot at neutral. Longer lift cylinders and a −11.3° to 16° stroke preserve digging depth. The square cutting edge travels from −0.608 to +1.228 m. Maximum carry clearance drops about 20 cm from v8 to stay within the linkage and balance limits.

Lift and angle now reach 11°/s, bank 8.5°/s and pitch 10°/s. Pitch relief rises from 620 to 820 kN m. Combined demands share a 326 kW budget with up to a quarter reserved for simultaneous angle and pitch. **N** toggles native hoist float. Manual lift cancels float or AUTO. Engaging one mode releases the other.

**Offline checks.** With the [v8 stall readings](#d9-v8-drive-and-source-review), AUTO holds the hoist instead of commanding 13.2% down. Protection covers the loaded stall and initial recovery, preserves bank and keeps the 20 cm extra lift cap. First lift in the one-sided stall test came at 0.167 s. Across 30, 60 and 120 Hz with simulated hydraulic delay, moving grade error peaked at 28.9 mm and settled corner error stayed below 3 mm. The geometry sweep covered 14,641 poses and all six cylinder pairs. Minimum static margins were 0.834 m uphill at 45° and 0.451 m downhill at 40° assuming full track support. These calculations exclude impacts and soil movement.

**Fleet check.** T320, M800 and PB600 also omit all three grip settings. Each inherits the lower Mac defaults. Drive stroke takes 0.62 s on T320 and M800 and 0.76 s on PB600. Compare turning and slip on each before adopting the D9 values, especially on the wide groomer tracks. T320 already suppresses lowering during a jam and M800 has a minimum head angle during relief. The wheeled PS14 and G14 explicitly set tyre grip.

Using the installed scripts with the road and groomer test fixtures, hold speed at 0.01 m/s and cut force at 77,385 N. Increase the gap to grade from 31.6 to 53.8 cm while holding the mechanism stationary. At 30, 60 and 120 Hz, PS14 switched from lifting to lowering when the gap changed at 0.55 s and still requested down 0.3 s later. It kept lifting for a change at 1.5 s. G14 kept lifting in both cases. These directions account for the inverted PS14 valve. PB600 requested full down before and after the 1.5 s change because its relief could not cover the gap. Its blade also rotates with the lift arms. Prioritize a loaded descent guard for PB600 and PS14. The fixtures measure valve intent only. The other five vehicles are unchanged.

**Installation and pending drive.** All six archives passed `python3 verify.py` with the Mac plugin checks. All six installed D9 files matched v9 after backing up v8 and local saves. Dirt Town stayed closed. Confirm that a saved machine restores with the added axis. Check float over bumps, pitch under tree contact, clearance over crests, and grade recovery after a loaded stop. Compare rutting, turning and climbing on similar soil. The Mac terrain readings and actual grip gains still need field checks.

### D9 v9 Valley drive

**Observed in game.** The v9 session logged 537 D9 samples, including 304 straight forward AUTO samples. All 304 received the nine-point profile. Median absolute centre error fell from 12.7 cm in the earlier v8 drive to 5.6 cm. Both-track spin was flagged in 3 of 304 forward AUTO samples, previously 30 of 393. Individual track trim appeared in three samples, all 5% on the right. These are different passes and the logger samples transitions more often. The comparison cannot isolate the effect of grip or measure time spent stuck.

**Stall protection.** None of the 24 samples with a stall flag and active relief requested lowering, compared with 17 of 40 in v8. Six of the 42 stall samples still commanded down with relief inactive. The strongest asked for 61% down at 0.04 m/s with full drive load. On two transitions from the full 20 cm allowance to coasting, the hoist changed from hold to full down with neutral blade controls. On one of these the arm reached its lower stop by the next sample.

**Offline reproduction.** With the installed script and the [D9 fixture](../tests/d9.lua), hold speed at 0.04 m/s, belts at 0.09 and 0.15 m/s, load at 1, cut at 43,320, pin at −4.7°, error at −0.127 m, cross at 0.101 m and minimum clearance at −0.28 m. Initial command was −0.609 and became nonnegative at 0.167 s. In a separate fixed-pose test, build full relief at 0.20 m/s with the blade on grade. Move the target 0.713 or 0.328 m below the edge, then release forward. Both changed from 0 to −1 in one tick at 30, 60 and 120 Hz. This tests valve requests only.

**Next checks.** Test inhibiting descent immediately on a loaded, near-stationary cut while keeping the delay for upward motion. Ease out of relief on pedal release without delaying manual takeover. Of 57 forward AUTO errors above 50 cm, 40 had the blade near its lower stop and four near its upper stop. At 31.6° nose up the tractor still advanced at 0.99 m/s with grade 2.192 m below the fully lowered edge. Check shallow successive cuts on a steep approach separately from traction. No vehicle changes in this review.

## Prairie D9 v8

**Rear clearance and balance.** The same `sc_d9` now carries 5,550 kg of fixed ballast in place of the ripper and linkage. The weight sits 2.68 m behind the track midpoint with its lower face 945 mm above flat ground. The hitch is at the back of the weight. This shortens the tail by about 86 cm from the old neutral pose. The three remaining bodies total 50,684 kg. Across 14,641 sampled blade positions, gravity projected inside the track ends by at least 82 cm on a 45° ascent and 45 cm on a 40° descent. These static calculations assume full support and no blade load. They do not predict climb ability.

**Tracks.** The Mac loader reads `compact_depth` with a default of 0.60. V8 tries 0.36 to reduce disturbance. The 610 mm shoes, 84 mm visible grousers, 4.23 m² nominal footprint, 117 kPa static pressure, friction, shear, rolling resistance, 540 kN rimpull and independent slip control are unchanged. Rut depth and usable grip still depend on the simulated soil. Of 269 forward steering samples in the prior v6 drive, 199 had less than 0.10 m/s difference between the belts. Some include input transitions. To try quicker steering, the hydrostatic stroke takes 0.44 s instead of 0.56 s and turn speed rises from 0.94 to 1.00. Pivot and travel ranges are unchanged.

**Blade controls.** With the rear circuit removed, the controller can allocate up to 326 kW to the four front valves within the 328 kW rating. Lift and tilt have priority. Angle and pitch share any remaining capacity at their existing rate and torque limits. Z returns angle, pitch and free tilt to neutral without commanding lift. Locked AUTO keeps its cross slope. Press Z again or use any manual blade control to cancel. The reset times out at four seconds.

**Bite relief.** In the uphill v6 sample the blade was down at −9.6°, the nearest edge was 30 cm into the surface and the target was 1.22 m below the blade. The v7 allowance of 65 cm could still demand descent. A confirmed buried edge or loaded corner now permits a starting gap of up to 2.5 m. Extra lift stays capped at 20 cm. A loaded rollback with forward input and forward belt motion can keep relief active. Reverse input, braking or hard steering cancels it. When all three edge samples clear 12 cm for 150 ms without corner contact, the controller releases the stored gap. The PS14 and G14 use wheeled drives and different tool linkages. The changes stay local to the D9.

**Offline and installation.** All six archives passed `python3 verify.py` including native mixer and terrain link tests. At 30, 60 and 120 Hz, the one-sided stall fixture began lifting at 0.167 s. The uphill fixture lifted off the stop. The simulated moving grade stayed within 36 mm and the settled corner error stayed under 4 mm with 100 ms valve delay. Tests cover reset, tilt lock, takeover, rollback, crest recovery and simultaneous valve loads. All six installed D9 files matched v8. The other five installations matched their packages. The previous build and local saves were copied outside the game directory.

### D9 v8 drive and source review

**Drive.** The game restored the parked machine at its saved position with the new joints at rest. Of 793 sampled records, 393 were in forward AUTO and 389 of those had the nine-point profile. Of 103 forward AUTO samples with more than 50 cm of absolute height error, 75 were within 0.15° of a lift stop. Separate reachable grades from deep cuts and abrupt slope changes when evaluating tracking. The logger favours transitions, so these counts do not measure time spent stuck.

**Confirmed controller issue.** In 17 of 40 forward AUTO samples with both the stall flag and positive relief, the valve still asked down. One sustained example had speed 0.01 m/s, full drive load, a 53.8 cm gap to grade, a retained 31.6 cm starting gap and 20 cm of relief. The remaining 2.2 cm called for 13.2% down. A synthetic gap change from 31.6 to 53.8 cm reproduced that command with the installed script at 30, 60 and 120 Hz. Test blocking descent while a confirmed loaded stall continues, retaining manual takeover, the rise cap and prompt recovery once clear. Check the PS14 and G14 independently for the same symptom before changing their separate relief logic.

**Track settings.** The stock Apple Silicon dozer, [Mezzgo D11 v2](https://github.com/testfax/DirtTownCurrentMods/blob/master/Mods/bulldozer_d11/official/bulldozer_d11/bulldozer_d11.toml) and [Dozer XL](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-/blob/v0.11.0/examples/dozer_xl/assets/game/dozer_xl.toml) specify keyed, longitudinal and lateral values of 1, 2.25 and 1. D9 omits these. The supported Mac build initializes them to 0, 1.5 and 0.75 in the track parser. The existing D9 test enforces omission. Compare explicit stock settings on adjacent strips of soil before changing power or compaction again. Check turning resistance too. The stock dozer's nominal static pressure is about 36 kPa by the same calculation as the D9's 117 kPa. Rut depth remains unmeasured.

**Blade and hydraulics.** [Mezzgo's controller](https://github.com/testfax/DirtTownCurrentMods/blob/master/Mods/bulldozer_d11/official/bulldozer_d11/bulldozer_d11.luau) uses a separate levelling axis to counter arm rotation. The D9's manual rake moves with the frame. Investigate holding the selected cutting angle through lift and recheck the edge arc and cylinder travel. A manual sample showed rake changing from 0.01° to 4.70° and back to 0.26° with neutral sampled levers. The log cannot identify the collision. The sampled valve flow share stayed at 1.0. Test pitch resistance separately from lift speed. No vehicle changes in this review.

## Prairie D9 v7

**Drive on v6.** Of 1,446 D9 samples, 760 were straight AUTO pushes and 29 showed individual track reduction. The log didn't identify tree hits or record blade angles. The largest relief value, 0.991 m, combined the existing height above grade and requested lift. In that sample the grade was 1.22 m below the blade and the hoist was at the lower stop. The value cannot establish how far the blade moved.

**Blade.** The straight 4.376 m profile, grade width and Mac probes already agreed on the edge at local Y 0.16 m and Z 4.02 m. The drawn steel projected 33 mm farther in the centre and another 258 mm at the ends. The new lower strip follows the physical line across its width. The curved wings start above it and the backing ribs clear the sole. This change needs no sensor relocation. PS14 samples its own bowl geometry and G14 has a straight board. Neither has these swept wings.

**Holding torque.** The old angle relief of 230 kN m could sustain a steady longitudinal push of only 105 kN at the outer corner in neutral pose. At 1,200 kN m that becomes 548 kN, close to the 540 kN nominal drive limit. Pitch, tilt and lift relief are now 620, 560 and 1,240 kN m. These are static torque calculations. Collision impulses can still move the machine or overcome a valve. Neither the grip nor the available drive power has increased.

**Flow and balance.** At maximum pressure the blade valves share a 224 kW budget. The front lift and tilt together still have their full rates. This leaves enough of the 328 kW rating for the two rear circuits at their combined maximum of 102.63 kW. The 5,550 kg ripper and links remain in place. Removing both without ballast would move the calculated neutral centre of mass from 0.226 to 0.681 m forward of track centre. Keep any replacement weight low and recheck slope stability before changing the rear assembly.

**Grade.** The D9 compensates for the lift arm's arc when estimating vertical movement of the grade relative to the tractor. The PS14 already compensates for its inverted trunnion and G14 estimates both ends from its linkage. D9 bite reduction now stores the starting grade gap separately from a maximum 20 cm of extra lift. The gap can shrink during a push. After recovery the gap and extra lift decay at 40 and 16 cm/s respectively. Independent track assistance is unchanged.

**Tracks.** The [Caterpillar D9 undercarriage table](https://s7d2.scene7.com/is/content/Caterpillar/CM20200807-cbc8d-74cd9#page=3) gives a 610 mm shoe, 84 mm grouser and 3.47 m contact length. The packed shoes match those dimensions. Two fully supported level tracks give about 4.23 m² of nominal area. At 50,684 kg this gives 117 kPa average static pressure. Actual contact area changes with pitch, soil and blade load. The visible bars belong to the animated mesh. Dirt Town reads contact settings from the track pair, including separate compaction and shear parameters. The run log contains no direct track rut measurements.

**Offline checks.** All six archives passed `python3 verify.py`. All six installed D9 files matched v7 and the other five installations matched their releases. In a synthetic moving-grade test with a 19 cm sinusoidal change in target height and 100 ms valve delay, worst error after entry fell from 45.3 mm on v6 to 36.0 mm on v7 across 30, 60 and 120 Hz. The separate stalled crossfall test settled within 4 mm at both ends. Check an off-centre tree push with AUTO off, then a loaded crossing of a crest with tilt lock on. Confirm actual edge contact and compare rutting on the same soil. No v7 drive yet.

## Quieter custom engines

D9 v6, G14 v11, PS14 v26, M800 v5 and PB600 v2 keep the engine RPM, power and exhaust geometry. The previous vehicle voices used 0.73–0.90 turbo and 0.21–0.23 gain. The updated voices use 0.05–0.09 turbo, 0.03 fan, 2.6–3.2 block resonance Q and 1050–1200 Hz outlet settings. Gain drops by 3.6–4.6 dB before game mixing. These settings target long stretches of steady operation. No stock audio, global volume or third-party samples are involved.

The Mac engine voice reader accepts these fields. Offline verification passed for the five archives. A comparison with the previous installs found only the voice and manifest revisions changed. Listen at idle, during a sustained climb and on throttle release before judging in-game loudness or fatigue.

## Prairie D9 v5

**Track animation.** The player saw reversed belt motion in both directions on v4. The Mac renderer samples the path at the starting phase minus signed belt travel. The old loop already ran rearward on the bottom. The [generator](../models/d9.py) now exports the ground segment from rear to front and mirrors each phase about the same seam. The shoe centres and cleats stay aligned with their original mesh poses. The wheels use signed travel and radius independently. No drive, steering, binding, mesh, wheel or plugin changes were needed. The PS14 and G14 use road wheels. The M800 and PB600 have separate track paths that merit checking if the same symptom appears.

**Verification.** The [rig test](../tests/d9.py) rejected v4 and passed v5. It checks the positions and tangents of all 86 shoes, spacing, full-loop closure and both directions on the ground and return runs. All five archives passed offline. Only the D9 rig and version manifest changed inside the package. The six installed files matched v5. The active v4 session was left running. Confirm shoe and wheel motion at low speed after loading v5, including a pivot.

## Prairie D9 v4

**Flower Hill on v3.** The D9 kept moving through 46.9° of nose-up pitch at 0.68 m/s in manual. In a separate stall one track ran at 1.78 m/s and the other at −0.02 m/s. The existing two-track check deliberately ignores this split. AUTO produced 12 distinct runs of positive blade relief. The steep climbs were in manual. In 20 of 23 forward steering samples, belt speeds differed by at most 0.10 m/s. The log samples on input transitions, so these readings cannot establish turn radius or how long steering was held.

**Drive.** The [controller](../src/d9.luau) compares each belt with the other belt and vehicle speed along the requested direction. With at least 60% travel, 65% load and straight input, a lead over both references exceeding 0.32 m/s and 38% of the fast belt speed must persist for 180 ms. Reduction ramps in 5% steps up to 55% on that side. Releasing steering starts a 300 ms settling period before slip can qualify. Shared spin remains a blade-relief case in AUTO. [Mac mixer details](mac-scripting.md#fleet-plugin-on-apple-silicon) describe the one-tick handoff and diagnostics. The wheeled PS14 and G14 have no independent belt signals and retain the existing range and grade paths.

**Steering.** Hydrostatic stroke time drops from 0.76 to 0.56 s. The turn setting increases from 0.75 to 0.94 and pivot from 0.61 to 0.78. This affects normal drive response as well as steering. Top speed, ranges, power, rimpull, service brake response and v3 weight distribution are unchanged.

**Offline results.** All five archives passed. The [native fixture](../tests/m800_site.cpp) checks both sides at all 11 reduction levels, forward and reverse, full and partial pedal and three steering dead zones. It also checks cancellation and the original wheeled input path. The [packaged Lua fixture](../tests/d9.lua) exercises the v3 stalled and loaded split readings at 30, 60 and 120 Hz, including manual and AUTO, recovery, side changes, steering, pivot and braking. All six installed D9 files and the signed Mac fleet library matched the tested build.

**Drive follow-up.** The v4 controller reported `tc=0` and left-side reductions of 5% and 50% in play. Confirm the corrected side under sustained split traction. Compare turning from rest and at speed with the blade raised and cutting. Check for weaving, sudden takeoff or trim during intentional turns. Offline tests model mixer demands only. Real grip and the change in turning radius still need in-game confirmation.

## Prairie D9 v3

**Climbs on v2.** All 116 driving samples were in manual with the blade and ripper at their raised stops. Eleven recorded simultaneous two-track slip and low speed under load. One showed 0.07 m/s forward against belts at 0.94 and 1.05 m/s with zero cut. The v2 inclination includes side lean, so these samples establish a loss of progress but cannot identify the exact pitch or the cause of every stall. V3 records signed pitch separately.

**Balance.** The carrier mass centre moves from 260 mm behind the track midpoint to 240 mm ahead and drops from 1.17 to 1.04 m. With both tools raised the combined centre shifts from 156 mm aft to 219 mm forward and from 1.324 to 1.226 m high. This gives the front more support on climbs and reduces the forward tipping margin on descents. The D9 keeps the same mass, track contact length, driveline, blade controller and hydraulic rates. The change concerns the D9 carrier and rear ripper geometry. The wheeled PS14 and G14 use different supports and retain the shared grade code.

**Offline checks.** The [balance test](../tests/d9.py) sweeps 121 blade and ripper positions with the blade square and the shanks upright. It projects gravity onto the 3.47 m track footprint on a uniform slope. With both tools up at 45° uphill, the projected centre lies 0.727 m ahead of the rear station, previously 0.255 m. At 40° downhill the projection stays over 0.45 m behind the front station throughout the sweep. The calculation assumes full contact and excludes acceleration, soil forces and obstructions. These are test angles only. The [controller fixture](../tests/d9.lua) verifies both pitch signs during manual operation. All five archives passed offline and the six installed D9 files matched v3 byte for byte.

**Drive follow-up.** The v4 section above records the climb and blade relief results from v3. Watch for rear shank contact at abrupt slope transitions and forward pitching on descents. The new balance cannot guarantee grip or free a machine already wedged.

## Prairie D9 v2

**Flower Hill on v1.** All 30 logged pushes had nine terrain samples and zero relief. Drive load reached 1.0 on 26 of them. The largest cut reading was 1,764 against a 50,000 gate. A near stall at 0.14 m/s had a reading of 773 and just 22 mm clearance on one side while the centre was 181 mm clear. The final steep lean with both tools raised is consistent with a separate stability or obstruction problem. The old trace stopped outside forward AUTO pushes, so the cause of the final hang-up remains uncertain.

**Hillside changes.** The carrier mass centre moved down 170 mm. The combined neutral mass centre moves from 1.271 to 1.143 m above the track plane. The collision shapes follow the bevels at both ends of the 459 mm belly pan. Fixed track frames clear the ground by 260 mm, up from 188 mm, inside the original shoes. Power, mass, traction settings, hydraulic rates and control bindings are unchanged. The packed paint now uses the PS14 construction yellow palette.

**Bite and traction.** Compare the slower belt with forward speed independently of cutting resistance. When the blade is within 45 mm of the soil, both tracks slipping under load can trigger relief even at zero cut force. With high drive load and a slow or rapidly slowing machine, a cut reading of 150 at that distance also qualifies. A buried corner or blade-end contact provides direct evidence. Without the sampler or contact, require a cut reading of at least 500. The D9 uses its own belt and load signals. The wheeled G14 and PS14 keep their existing shared grade and terrain logic. [Diagnostics](mac-scripting.md#fleet-plugin-on-apple-silicon) continue through manual operation, braking, turning and reverse.

**Geometry and reference.** The [Caterpillar D9 technical specifications, pp. 2–6](https://s7d2.scene7.com/is/content/Caterpillar/CM20200807-cbc8d-74cd9) informed the original [Blender model](../models/d9.py). The build targets the 328 kW engine at 1,750 rpm, 50,684 kg operating weight with a multi-shank ripper, 2.25 m gauge, 610 mm shoes and 3.47 m of track on the ground. Each side has 43 moving shoes, eight track rollers, two idlers and an elevated drive sprocket. The DIGM contains 133 parts and 41,489 triangles. The five bodies, ten pinned hydraulic visuals, mass distribution and 540 kN rimpull are game approximations. The tracked hydrostatic transmission models the three rated forward speeds. It does not reproduce planetary gear changes or separate reverse ratios.

**Implements.** A longitudinal pair of push arms lifts the blade around the trunnions. The ball has ±12.4° roll, ±9° pitch and a custom ±14° angle adjustment for side casting. The semi-U blade uses a 4.376 × 1.934 m curved profile with end plates and a straight grade edge. The swept wing tips extend ahead of the simplified cutting profile. A second hinge follows the lower ripper links to approximate parallel lift. Three narrow cutting shanks share a beam. There is no scripted soil removal or rock fracture.

**Control.** The [D9 script](../src/d9.luau) uses the same grade error, end-height and terrain calculations as G14 and PS14. Track slip and the linked ripper are specific to D9. With forward input at 60% or more, both belts outrunning the tractor under load or sustained loss of progress can trigger lift after 160 ms. A sharp turn, reverse, braking or a released pedal cancels relief. A fixed ceiling limits the extra lift to 42 cm above the starting reference, allowing for up to 65 cm of buried grade. Recovery holds briefly before settling at 9.5 cm/s. While the ripper is down, require a buried blade sample or blade-end contact because cut force includes rear tools. The front row can soften an already loaded bite by up to 6 cm. The trailing row reduces that allowance if spoil is still high. Grade selection and sticks stay unchanged.

**Offline results.** All five archives passed verification. Holding the near-stall readings constant produced the first lift request at 0.167 s at 30, 60 and 120 Hz. A steady 1.30 m/s push with the larger cut reading did not trigger relief. The [controller tests](../tests/d9.lua) cover slip at zero cut, a clear blade, pivot rejection, ripper isolation, missing sensors, override, manual logging and recovery. With 100 ms simulated delay and 8° crossfall, settled corner error stayed below 4 mm. The Mac fixture passed both ends of the nine-point test with unchanged pedal input. The [mechanical fixture](../tests/d9.py) checks paint, mass centre, belly and track clearance, and pin separation against rod and barrel geometry. Neutral cutting edge travel remains −0.606 to +1.423 m and ripper tip travel −0.813 to +0.885 m. All six installed v2 files matched the archive.

**In-game follow-up.** V2 loaded and manual traces worked. The climb session above did not exercise AUTO. Test loaded side cuts and verify that relief settles back to grade. Check yellow paint and whether the revised undercarriage clears ridges on a hillside. The simulation cannot establish actual grip, deformable soil response or recovery from an existing tip.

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

**Direct camera cut.** Both bracket requests in the last log showed local entry before the request returned. The old log had no timings. On the supported Mac build, the chase controller stores the new roster index at +8, then passes its +0x240 member and the chase speed and minimum duration to the glide initializer. Positive speed makes the transition depend on distance and camera rotation. Passing zero speed takes the game's inactive glide path, so the next camera calculation uses the target pose. The loader hook forwards the original pose arguments and requests zero speed and minimum only on the next matching transition after confirmed entry. It leaves cab selection and global camera settings alone.

**Scope and checks.** A changed site or seat, a different destination, a plugin reset or 350 ms from input invalidates the cut. Refreshing the controlled vehicle after entry prevents a second tap arriving before another simulation step from being lost. `python3 verify.py` passed for six archives and the SDK callback tests, including consecutive taps, refused seats, ordinary glides and disabled switching. A separate read-only check matched the installed executable UUID, seat and camera signatures, rejected four simulated camera code changes and resolved the 13 loader and UI imports. The installed signed library matched the build. No live test yet. Check the two timing records, camera arrival at a distant machine and successive bracket taps on the next Mac loader run.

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

The following earlier 3.5 second comparisons used the original simplified body and fixed cutting pressure. Keep these as historical controller measurements.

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

## Prairie Iron C600 and B16

### Version 8 stability, cab and conventional belly dump

**Rollover.** Game logs from December 20–21 record the C600 being righted six times and the B16 four times. The old truck combined a 1.31 m mass centre with a front axle that gave no roll resistance before its 9° stop. The mass centre is now 1.10 m and the front axle has a leaf-spring rate that ramps in between 0.5° and 2°. The kingpin takes up trailer roll at 7° instead of 12°. A quasi-static estimate of the bobtail truck raises the tipping point from 0.59 g to 0.90 g, just under the 0.98 tyre friction. Mass, power, gearing, brakes and steering lock are unchanged.

**Trailer shape.** The full-length skirts are gone. The tub follows the usual belly dump profile, with both floors sloping to the cross gate, a visible gooseneck and an open subframe over the tandem. The hopper mouth grows from 5.73 to 7.60 m and the rail drops from 3.49 to 3.31 m. Struck volume stays 24.5 m³. Floor slope, throat, gate, gate pivot, hydraulic rate and empty mass are unchanged, so the spreading settings keep the same opening. The rear bumper moved 37 cm forward. One cross gate is retained, as on Midland cross-gate trailers. It is not a double clamshell.

**Truck appearance.** The C600 has real glass, an open cab with controls and seats, a windshield that leans back and open front wheel arches. The old driver view was blocked by painted panels. Dirt Town displays mesh colour bytes directly as sRGB, while the shared generator stores linear values. This was corrected for the C600 and B16 first. See [fleet colours](#fleet-colours) for the other machines.

**Offline checks.** `tests/iron.py` covers glass, sight lines, wheel arches, colours, the rollover estimate, hopper volume, crest clearance and gate opening. The CF5E3BC2 axle roll routine passed 132 free and sprung cases. The isolated grain kernels gave these counts through the gate, of 66 grains, after 123 ticks.

| Diameter and hopper | Shut | 6° | 10° | 14.46° |
| --- | ---: | ---: | ---: | ---: |
| 10 cm, v7 | 0 | 33 | 66 | 66 |
| 10 cm, v8 | 0 | 33 | 66 | 66 |
| 20 cm, v7 | 0 | 0 | 30 | 66 |
| 20 cm, v8 | 0 | 0 | 22 | 66 |

A separate run started 10 cm grains up to 3.3 m from the gate. All 66 cleared by 240 ticks at 6° and none passed the shut gate. This belly fixture runs only with the older full Mac suite. It was run by hand here because two unrelated soil-slump shaders changed in the current game build. The five grain shaders match.

**Pending in game.** No live test was run for v8. Drive full-lock turns empty and loaded, check glass and paint, load the longer hopper, spread at several settings and cross a crest. Remaining trailer roll with a high load is not covered by the estimate.

### Version 7 native coupling and clearance

In the v6 drive the game coupled the B16 with the eye 0.47 m from the pin. All 89 guide samples suggested either straightening or pulling forward. The guide's 24° heading cutoff was tighter than the game's pickup test. Version 7 removes the entire guide, including the landing-leg warning, projection, logging and search for nearby trailers. The operator checks the feet at the trailer. Only the built-in **T** control requests coupling and release.

The [C600 saddle](C600-fifth-wheel.jpg) has a flared throat, dropped horns, bolted pedestals, trunnion caps and a release handle. The [B16 kingpin](B16-kingpin.jpg) has a 50.8 mm neck and a retaining flange under the skid plate. The [SAF-Holland FW35 design bulletin](https://literature1.safholland.com/sites/damedit/literature/XL-FW10080MB_en-US.pdf) informed the throat and grease grooves. The jaw and handle are fixed visual details. Dirt Town supplies the joint and its angular limits. Both items keep their body counts, IDs and 1.65 m mating height.

The truck formerly had no collision surface above its frame at the saddle. Two new truck shapes provide a sloping approach and raised support. Their top stays 10 cm below the nominal rub face to avoid a second hard stop during articulation. The native eye accepts a horizontal error up to 82 cm, previously 70 cm. The vertical tolerance stays 44 cm. A taller forward crossmember clears the truck fenders. The skid shape matches the longer bearing face. Neither the kingpin nor the throat uses a second locking collider.

**Spreading.** The Mac Fleet plugin reads the existing game link and checks the reciprocal carrier, B16 ID, four-body layout and driver before processing any outlet input. Manual flow and **T** take priority. The spread script skips the plugin calls when idle. The B16 gate uses the same speed compensation, 20 settings and one-tick request expiry as v6. The truck runs entirely on the game's normal input when unhitched or towing other trailers.

**Offline evidence.** The CF5E3BC2 selector accepted 117 of the same 625 synthetic approaches that yielded 81 accepts on v5–6. An additional angled approach around 51° was accepted. The selector accepted 81 cm and rejected 83 cm horizontal displacement. A 45 cm height mismatch returned distinct high and low codes. This measures the capture envelope only. The packaged mesh tests check the throat, stepped pin and bearing faces, worst-case saddle clearance at 8° pitch, and landing shoe clearance from the rear bumper. The gate sensor has 1,140 relative-angle cases plus invalid poses.

**Installation.** All nine packages passed the offline suite. Precision spreading and manual takeover passed at 30, 60 and 120 Hz. The installed v7 files and signed Fleet library matched the builds. The old guide and previous installation are backed up outside the active mod folders.

**Pending in game.** Try an offset pickup, watch the nose over the lead-in, retract the feet, turn tightly and cross a crest. Check precision spreading with a load and release with the legs supporting the trailer. No live test was run for v7.

### Version 5 on Steam build 27535554

The [December 20 update](https://steamdb.info/patchnotes/27535554/) added towed mod items and hydraulics supplied by the carrier. The [Volvo VNX and Nooteboom](https://steamcommunity.com/sharedfiles/filedetails/?id=3860083170) describe separate delivery and coupling with T. The [HD20 gooseneck](https://steamcommunity.com/sharedfiles/filedetails/?id=3860190512) uses landing legs and a cab hydraulic control. The [Pilbara pack](https://steamcommunity.com/sharedfiles/filedetails/?id=3860059698) distinguishes tractor/semi geometry from rear drawbar configurations. Those are published usage descriptions. No third-party content was imported.

The C600 has a fixed fifth wheel above its tandem. Its native `[[hitch]]` drives the pin, brake and outlet signals. The B16 is a `[tow_eye]` item with a downward kingpin, a hand-operated slider and a single outlet-driven hinge. Its chassis origin is on the ground at the middle of the bogie. The reader permits a single axle or one bogie of two axles. The old tag axle, drive, seat, lift, tall collar, pushrod and Mac joint injection are gone. A 1.65 m high fifth wheel is intended for a compatible semi. A low drawbar can miss it even when the hitch type matches.

The previous B16 spawned with a 0.948 m lift in one session. That observation is about placement. It does not measure clearance under load. On the new nominal level pose the closed gate clears 0.755 m, up from 0.515 m. Retracted pads clear 0.85 m. `tests/iron.py` checks the box corners over a symmetric 8° crest on each side with 12 cm reserved for sag. It also checks all ten wheel pivots against the right-first wheel order in the installed rig reader. A stripe on the outer hub marks a revolution. Each dual pair shares one wheel transform.

Mac Fleet only adds rear outlet input when the native link points to the identified B16, the trailer reports this carrier, the local owner check passes and the driver leaves the lever neutral. The request expires after a tick. Gate feedback measures rotation relative to the trailer, so pitch and bank cancel. The now-retired v5 guide used the game link for confirmation and the slider pose for the legs-down warning. Basic coupling, braking and Q/E do not need either plugin.

**Offline checks.** The CF5E3BC2 fixture runs the actual selection routine at image offset `0x3f4408` and the game's trailer accessors on synthetic poses. Of 625 approaches, 81 were inside both reach tolerances and the heading limit. All decisions matched. The occupied trailer was excluded and became eligible again after clearing the test link. This checks selection and state queries only. Geometry, gate response at 30/60/120 Hz, manual priority and lost-link cases have separate tests.

**Installation.** The full nine-archive verification passed on rerun, including the socket replay that stopped on a stale sample in the first run. The previous installation was backed up outside the repository. The installed v5 package and the two signed Mac libraries matched the built files.

**Live checks pending.** Dirt Town stayed closed. Check both station entries, delivery on a clear site, coupling, real jack direction, braking, the gate under load and release. Confirm the wheel stripes roll in the direction of travel on both sides. Test a gentle crest empty and loaded before rougher terrain. Save restoration of an existing v4 rig with a different body count remains unverified. The item IDs are unchanged.

### Versions 1–4 history

One archive contains two station items. The C600 has a steer axle and driven tandem, a separate fifth-wheel slider and a concentric gate plunger. The B16 is an independent machine with a tridem, fixed landing shoes, a grain-contact shell and a gravity-return sector. Only the door plate in the moving sector bears grains. The loader offered only the tractor when the trailer had no seat. The B16 therefore keeps its own operator position and a low-power yard drive. Neither vehicle requires the playtest bridge for normal use.

The silhouette and hardware follow the [Midland Canadian MX brochure](https://midlandtrailers.com/wp-content/themes/midland/downloads/brochures/bottom-dump/MX%20Series-CDN.pdf) and [MX product description](https://midlandtrailers.com/trailer/mx-series/). The B16 has straight sides, a 1.32 m upper wall, sloping end covers, ladder, legs, dual tyres, reflective sill tape and an open roll tarp. Its clear opening measures about 2.32 × 5.73 m. The estimated 27.7 m³ to the rim is geometric space only. Do not infer a safe payload from it.

The Mac custom hitch schema lists stock types. A physical collar, backing stop and socket couple these two items instead. A raised saddle carries the trailer and a plunger operates a single cross gate through low side levers. That differs from the real MX double air gates. The design has no positive lock signal, independent rear coupler or second control circuit. It is a single trailer. Allow for pitch, side clearance, tridem scrub and hitch separation on severe terrain.

**Live background test on Flower Hill.** Both station items were delivered independently. During initial staging a test placement exceeded the site boundary and the game logged a driven machine beyond the edge. The test used the normal respawn and station flow to recover the tractor and redeliver the missing trailer. The game saved normally. No save file or grade stick was edited. The in-bounds staging used the loader to line up the unoccupied test vehicles. Reverse approach, pickup, towing, gate movement and uncoupling used vehicle inputs.

The revised trailer pitched from −1.56° to +2.32° on pickup. The tractor moved 2.88 m and the trailer moved 2.85 m. The fully open sector reached 14.46° relative to the bin and returned to within 0.01° of shut. The trailer moved about 2 mm during a 1.9 m departure after uncoupling. The first overhead view showed two projecting neck webs, corrected in the mesh. The coupled rig survived a normal reload. On the final empty crawl, the spread plunger reached about 1.06 m, returned to 0.42 m of free stroke when stopped, and retracted to about 0.005 m on cancellation. The player-facing setting changed from 6 to 7. The rig was saved coupled with spreading off.

**Offline tests.** `tests/iron.py` checks both packaged definitions, rig registration, nominal dimensions, pin height and gate sweep. `tests/iron.lua` runs the actual controller against simulated rams at 30, 60 and 120 Hz. The control target is 0.90 m plus 0.04 m per setting and a bounded speed correction. It senses plunger travel and vehicle motion. It cannot read gate angle, material flow or surface depth from the trailer.

The isolated Mac Metal fixture drops 66 loose grains on the packaged slopes at fixed gate angles. Both tests use the same synthetic material with different particle diameters. The diameters do not identify sand, gravel or a separate fine gravel product. The tests establish no material-specific spread settings. Counts below the throat after 123 ticks (2.05 s) were as follows.

| Diameter | Shut | 6° | 10° | 14.46° |
| --- | ---: | ---: | ---: | ---: |
| 10 cm | 0 | 44 | 66 | 66 |
| 20 cm | 0 | 0 | 36 | 66 |

The early sample keeps discharged grains inside the synthetic 8 m bed. A longer exploratory run at partial opening exceeded that boundary. The fixture uses installed grain kernels, prescribed geometry and synthetic particles. The background game did not haul a live load. Test actual crushed rock, metering on grades, loaded braking, gate closing under pressure, tight turns and long hauls before relying on uniform coverage.

The earlier v2–3 alignment experiments and v4 Mac point joint predated native towing. Their build instructions and alternative controls are retired. The earlier implementation remains in Git history.

## Prairie Dig B410

The B410 is an original 4×4 backhoe loader in the size class of a [Deere 310 P](https://www-cm-us.deere.com/en-us/products-solutions/construction-equipment/backhoes/310-p-tier-backhoe-mtdcmvq). It has a 2.32 m front scoop and 0.72 m rear bucket with separate cutting floors. Only the rear bucket specifies a reported cutting face. The front loader holds chassis-relative pitch. The rear elbow follows measured boom angle to keep the wrist clear on a deep pull. Each leg has its own ram and both share the operator lever. Folding leaves the legs alone. Neither machine uses grade control or changes grade sticks.

The packaged B410 weighs 7,833 kg including wheels. The geometry sweep gives 4.21 m maximum depth, 5.63 m ground reach from the tower and 2.35 m lip height at full front dump. These are kinematic limits. The loader cannot clear the B16's 3.31 m top rail at full tip on level ground. Use a raised loading pad or a taller loader.

Offline tests check frame registration, wheel centres, ram anchors, initial collision box separation, leg contact and the lift and digging envelopes. Lua and Luau simulate lever inputs, blocked joints, folding timeout, manual takeover and invalid readings at 30, 60 and 120 Hz. Isolated Mac game functions passed 480 valve cases and nine tower poses. The Metal fixture runs the game's grain kernels on the two bucket shells with prescribed rotation above a flat bed. It retained 108/108 and 30/30 synthetic grains at 9° and observed all crossing below the bucket after tipping. That excludes the rest of the vehicle and soil cutting. Station delivery, control conflicts, stabilizer sinkage, loaded balance and actual trenching still need live checks.

## PB600 v11 rear transport

The v10 rear gimbal stopped at 22° and reverse float requested 8°. The old trace reported the front arm only. The dedicated PB600-rear trace includes measured lift, yaw, manual demand, operating mode and available hydraulic readings.

The v11 transport angle is a model-specific choice. A local triangle sweep of the centred assembly showed new interference near the rear deck at 77°, in addition to the existing contact at the clevis. The 75° stop leaves some margin. The [600 Polar operating manual](https://www.manualzz.com/doc/32759113/pistenbully-600-polar-snow-groomer-operating-manual) describes independent tiller tilt during lift. This model rotates the rigid stinger and tiller together and keeps separate folding tips. No factory angle is assumed.

Both manual lift and reverse in float mode use the new travel. Centring starts at 4° and lift above 15° waits for measured yaw within 1° of centre. Swing remains centred above 15°. Forward travel meters descent to 8° before restoring float. The original 13°/s lift rate, hydraulic relief, front blade, key bindings and pivots are unchanged. Longer cylinder sleeves maintain overlap at full travel. The local mesh retains 538,173 triangles and occupies 16,770,120 bytes.

Offline tests sweep 80 pitch positions and 25 yaw positions per cylinder, including combinations beyond the controller limits. The lowest corner of the central grain-contact boxes on a level carrier rises from 0.726 m at 22° to 2.111 m at 75°. The Lua and Luau tests exercise a blocked swing, reversal during descent, manual takeover, full lift and return to float at 30, 60 and 120 Hz. Isolated Mac game routines passed 90 gimbal poses and 600 valve cases across the PB600. These checks do not simulate joint forces on a moving carrier. Confirm full lift, clearance on banks and the return to float in game.

## Mac loader and plugins for CF5E3BC2

On 20 December 2026 the installed Apple Silicon executable had UUID `CF5E3BC2-DA54-39D5-801C-3FD6C06C0FCB`. The previous loader failed its site and camera checks. The game moved entry points and changed several arrays from begin/end pointers to a pointer, count and capacity. The body pose stride changed from 224 to 256 bytes. Reusing the previous offsets would read the wrong vehicle or implement.

The local loader is based on [macloader 0.12.0 at 86a41f0](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-/commit/86a41f0af7a5f9aab62ff656ec6b18db2330e10c). The local port selects the new layout by full UUID and updates site, camera, translation, UI, terrain and machine access. The app refreshes its library on launch, so both the app bundle and the installed library must match. The build script and patch stay outside the repo under `Dirt Town/mod-backups/mac-CF5E3BC2-*/local-loader-source` in Application Support, alongside the previous installation. Replacing the app with an upstream release requires checking its build support first.

Fleet, Switch and the playtest bridge share the CF5E3BC2 guard. Fleet uses the revised seat and lever callbacks, survey groups, terrain, track inputs, wood load queue and physics entry points. Prairie Iron v5 moved coupling to the game. Version 7 retired the separate guide plugin. Switch checks seat ownership and camera routines. The playtest driver and station helper use the revised roster, controls and order layout. The driver remains dormant on a normal launch.

**Offline verification** passed for all nine archives with `python3 verify.py --retail`. The CF5E3BC2 fixture ran isolated game code against synthetic inputs for 1,024 terrain cell centres, 84 seat and named control cases, a wood queue append with free capacity and 252 point joint trials. The largest joint residual was 30.4 mm. The legacy D2C66119 physics replay remains specific to that build. Separate checks covered loader UUID rejection, roster selection, hook signatures, exported symbols and signatures of installed files.

**Subsequent startup checks** confirmed that the four plugins initialized on CF5E3BC2 before Prairie Iron v5. Live checks remain for seat switching, grade and track response, timber cutting under load and v5 towing. The background bridge needs a separately authorized test session. No live site was opened during this upgrade.
