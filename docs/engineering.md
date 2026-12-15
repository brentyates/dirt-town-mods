# Prairie Cut PS14 and Prairie Line G14

Review every new technique or defect for **both** machines. Put shared grade-control logic in `src/grade_core.luau`. The build inserts the same source into each standalone vehicle. There is no shared runtime dependency. Both can operate independently.

## Review checklist

- Check the source of the grade reading, the actual cutting edge and the direction of each joint. Positive error requests a higher edge on both machines. The scraper valve is inverted. G14 cross-slope uses the local bank axis. A missing locked cross-slope must release hold.
- Respect manual takeover, engine limits, grade deadband and each machine's physical stops. Retest the transition from AUTO back to manual and re-engagement. Avoid editing sticks or saves. Keep stock bindings for grade selection and do not add layer presets.
- Test simultaneous demands. The grader can keep lifting safely at a circle stop. The scraper must keep matching grade with a stalled or unavailable ejector. Verify the control descriptions and input direction on both machines.
- Keep mechanisms specific to the hardware. The scraper has a trunnion, apron and ejector. The grader has the circle, blade slide, centershift and independent end controls. Carry over the measurement and validation methods whenever applicable.
- Check load limits, axle ownership, articulation clearance, model anchors and controller rates before releasing geometry changes. Do not increase power, capacity or flow merely to improve a test score.
- Compare previous and new ZIP contents and preserve vehicle IDs. Build and verify separate operator-controlled and experimental fill variants for PS14. Only one scraper variant may be active.
- Verify on an expendable site in the game when available. Check raised and lowered targets, grade changes on actual slopes, changing load, manual takeover, cab controls and saving/reloading. Report simulator-only results as such.

## Build and verify

From the repository root run `python3 verify.py`. Python 3.11+ and a Lua interpreter are sufficient for routine tests. The script also checks DIGM headers, rig references, axle ownership and the grade edge. The original cloud workspace ran additional mesh and mod checks using external tools. These tools are excluded from this repository. The game remains the final check for compatibility.

The PS14 v8 and G14 v2 controller snapshots in tests/baseline are historical references. The v9 scraper used the v8 height controller. Keep the comparison stable as new controllers evolve. The standard scraper and fill test share the same identity, so only one variant should be active.

## Offline results for PS14 v10 and G14 v3

Mean absolute height error while the target was moving, averaged equally across 54 profiles for each machine.

| Vehicle | Previous | Updated |
|---|---:|---:|
| PS14 with manual ejector | 16.17 mm | 12.17 mm |
| PS14 with experimental fill disarmed | 16.17 mm | 12.17 mm |
| G14 with circle centered and cross lock off | 18.97 mm | 14.51 mm |

Each profile moves the target for two seconds, reverses for two seconds and holds level for four. The test uses ±3, ±6 and ±9 cm/s at 30, 60 and 120 Hz with nominal delays of 0, 50 and 100 ms rounded to ticks. Each individual profile improved. Final-second absolute error was below 3 mm. Separate tests cover locked cross-slope, clearance, float, missing signals and experimental ejector operation.

This measures controller response to synthetic inputs on fixed supports. Vehicle pitch on uneven terrain, soil flow, tyre flex, shared hydraulics, game API behavior and save compatibility need verification in Dirt Town. The experimental auto-eject still depends on an unconfirmed terrain measurement in the Mac build.
