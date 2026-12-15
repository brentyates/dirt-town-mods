# Prairie Cut PS14 and Prairie Line G14

Review every new technique or defect for **both** machines. Put shared grade-control logic in `src/grade_core.luau`. The build inserts the same source into each standalone vehicle. There is no shared runtime dependency. Both can operate independently.

## Review checklist

- Check the source of the grade reading, the actual cutting edge and the direction of each joint. Positive error requests a higher edge on both machines. The scraper valve is inverted. G14 cross-slope uses the local bank axis. A missing locked cross-slope must release hold.
- Respect manual takeover, engine limits, grade deadband and each machine's physical stops. Retest the transition from AUTO back to manual and re-engagement. Avoid editing sticks or saves. Keep stock bindings for grade selection and do not add layer presets.
- Test simultaneous demands. The grader can keep lifting safely at a circle stop. The scraper must keep matching grade with a stalled or unavailable ejector. Verify the control descriptions and input direction on both machines.
- Keep mechanisms specific to the hardware. The scraper has a trunnion, apron and ejector. The grader has the circle, blade slide, centershift and independent end controls. Carry over the measurement and validation methods whenever applicable.
- Check load limits, axle ownership, articulation clearance, model anchors and controller rates before releasing geometry changes. Do not increase power, capacity or flow merely to improve a test score.
- Compare previous and new ZIP contents and preserve vehicle IDs. Build one archive per vehicle on main. Run the manual controls, bail and auto-eject checks against the same PS14 ZIP. Use commits for rollback.
- Verify on an expendable site in the game when available. Check raised and lowered targets, grade changes on actual slopes, changing load, manual takeover, cab controls and saving/reloading. Report simulator-only results as such.

## Build and verify

From the repository root run `python3 verify.py`. Python 3.11+ and a Lua interpreter are sufficient for routine tests. The script also checks DIGM headers, rig references, axle ownership and the grade edge. The original cloud workspace ran additional mesh and mod checks using external tools. These tools are excluded from this repository. The game remains the final check for compatibility.

The PS14 v8 and G14 v2 controller snapshots in tests/baseline are historical references. The v9 scraper used the v8 height controller. Keep the comparison stable as new controllers evolve.

## Offline results for PS14 v12 and G14 v3

Mean absolute height error while the target was moving, averaged equally across 54 profiles for each machine.

| Vehicle | Previous | Updated |
|---|---:|---:|
| PS14 with auto-eject disarmed | 16.17 mm | 12.17 mm |
| G14 with circle centered and cross lock off | 18.97 mm | 14.51 mm |

Each profile moves the target for two seconds, reverses for two seconds and holds level for four. The test uses ±3, ±6 and ±9 cm/s at 30, 60 and 120 Hz with nominal delays of 0, 50 and 100 ms rounded to ticks. Each individual profile improved. Final-second absolute error was below 3 mm. Separate tests cover locked cross-slope, clearance, float, missing signals and automatic ejector operation.

This measures controller response to synthetic inputs on fixed supports. Vehicle pitch on uneven terrain, soil flow, tyre flex, shared hydraulics, game API behavior and save compatibility need verification in Dirt Town.

## Mac API investigation and offline experiments · 15 December 2026

The [native API inventory and first live checks](mac-scripting.md) cover Steam build 27366926. Run `python3 verify.py` to reproduce the simulations at 30, 60 and 120 Hz. The API investigation used v12 and G14 v3. The loading trial below now runs against the packaged v13 controller. Vehicle physics parameters remain unchanged.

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

At all three tick rates the model reduced time near a stop, left a shallower cut in the hard section and returned within 3.1 mm at the end. Returning to grade later still leaves material behind on the earlier section. Swept volume ignores material loss, fill capacity, changes in traction and added mass. Drive demand is a proxy derived from assumed resistance. No native wheel-slip signal was established. The rolling start makes this a field trial. Check the native cut force units, timing, drive load and thresholds on a fresh solo site before relying on it. The rolling load assist still needs an in-game cut. Offline tests also cover missed sensor reads, handoff, the 60 mm limit and repeated AUTO engagements switching between loading and spreading.

## Flower Hill drive on Mac

On 15 December 2026, Steam build 27366926 loaded PS14 v13 and G14 v3 and listed both at the station. The existing tutorial save restored the seated operator in the PS14. The game kept the scraper in place but reset its joints to rest because the saved joint layout had changed. After a normal save and relaunch, all 15 machines loaded without another joint warning.

The PS14 moved forward and backward, articulated under steering input and set its parking brake. After reloading, the apron opened and closed and the scraper drove and parked again. The G14 still needs a drive. Terrain measurements, grade hold under load and the PS14 rolling assist remain unverified in the game.

For repeat tests on the configured Mac, read the local `Dirt Town Playtest/README.md` in Application Support. Refresh the launch bundle before starting Skydive. Check the tutorial job ticket and live key bindings each time. The test uses the normal player profile.

## PS14 v11 · moving bail and fixed push pads

New and fully raised correspond to zero degrees. Positive rotation about the local X axis lowers the bail. The body, joint, pump consumer, control and mesh parts are appended so existing identifiers and joint order remain intact. The tractor gives 180 kg to the new bail body. Rated engine, drive and cutting systems are unchanged. The foremost fixed cushion bottom moved from 0.739 to 1.020 m in the neutral frame. Other parts of the machine sit lower. This number only describes the leading face.

`tests/bail.py` reads the packaged mesh anchors and shape tables. It checks cylinder extension, stow, clearance throughout the swing and ten raised-bail push positions and first contact in ten straight-line pull positions. It assumes rigid wheels on level ground. It does not establish contact forces, retention over bumps, multiplayer stability or save compatibility. In-game results remain pending. The G14 has no corresponding coupling hardware. Its controller and clearance tests still run in the combined suite.
