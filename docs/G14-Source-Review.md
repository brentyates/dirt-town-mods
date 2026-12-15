# Prairie Line G14 · Grader source review

15 December 2026 · Dirt Town · Mac

**The biggest realism gap is how the operator sets up a bank.** The G14 can lift either blade end, swing the drawbar and slide the moldboard. Its saddle follows the bank angle automatically. Heavy Haul lets the operator reposition the saddle and lock it with a pin, changing the reach of the lift cylinders. That is the first mechanical improvement I would prioritize for the G14.

## What I checked

I inspected the shipped scripts and configuration in four Nexus downloads covering six graders. I could check the fifth download, Terra, through its manifest and instructions only. I did not run or install any of these mods, and the G14 package contains no third-party mod code or assets. Line numbers refer to the versions reviewed. Declared limits describe joint travel. They do not establish that every combination is safe or reachable in the game.

| Grader | Edge width | Circle rotation | Bank or tilt | Blade slide | Other controls |
|---|---:|---:|---:|---:|---|
| Prairie Line G14 v2 | 4.27 m | ±72° | ±82° | ±1.15 m | Independent ends, drawbar swing, pitch, separate frame bend, float |
| [Heavy Haul grader](https://www.nexusmods.com/dirttown/mods/237) | 3.658 m | ±175° | ±100° joint | −0.66 to +0.524 m | Lift cylinders, centershift, seven pin positions, pitch, frame bend, float, rear ripper |
| [DT10 pack grader](https://www.nexusmods.com/dirttown/mods/227) | 4.27 m | ±60° | ±8° | ±0.70 m | Lift, pitch, front blade, rear ripper |
| [CAT 140M and 160M](https://www.nexusmods.com/dirttown/mods/279) | 3.74 m | ±50° | ±8° | ±0.60 m | Lift, pitch, float, frame centering and optional steering follow |
| [CAT 16M](https://www.nexusmods.com/dirttown/mods/279) | 4.985 m | ±50° | ±8° | ±0.75 m | Same controller as the two smaller CAT machines |
| [John Deere 870GP](https://www.nexusmods.com/dirttown/mods/267) | 4.27 m | ±50° | ±15° | No slide joint | Lift, pitch compensation, float, linked steering and frame bend |
| [Terra G240](https://www.nexusmods.com/dirttown/mods/202) | Unknown | Documented | Unverified | Documented | Lift, pitch, frame articulation, door, lights and wipers documented |

For the G14, the centered blade stops near 49° of rotation and 20° of bank in the offline test. High banking requires moving the assembly outboard. Swing moves the whole circle under the frame. Slide moves the blade along its rails. Those two controls have different effects on the reach of the cutting edge.

## Findings by package

- **Heavy Haul v20.** In `grader.luau` lines 50, 91–150 and 400–483, the two lift cylinders and the centershift cylinder have commanded lengths. The controller solves for the drawbar position. It checks speed before releasing the saddle pin and alignment before seating it. The holes are at 0°, ±17°, ±33° and ±50°. The clearance calculations account for frame articulation and front axle movement. Lines 452–468 also use the rate of change of grade error and reverse the bank correction past a quarter turn of the circle. The G14 never turns that far. The separate `grader_cab.luau` animates levers and instruments, which confirms those are possible in this mod format.
- **DT10 grader, manifest v1.** In `motor_grader.toml` lines 105–178 and 409–429, the front blade and ripper are separate cutting bodies with their own controls. The middle blade owns grade hold. The short `motor_grader.luau` script handles height, cross-slope and manual release. There is no dedicated float control in this grader configuration.
- **CAT pack.** All three shipped step scripts are identical. In `motor_grader.luau` lines 54–116, the frame can follow steering, retain manual trim or straighten. Lines 121–155 use cutting force to help the blade seek contact when floating. The G14 lets the lift float directly, a behavior also present in Heavy Haul. I left float unchanged pending a comparison over actual soil.
- **Deere 870GP v1.1.** In `deere_870gp.toml` lines 86–91 and `deere870g_step.luau`, a separate leveling axis compensates for lift so the blade keeps its attack angle. Its tilt axis points in the opposite direction to the G14's, explaining the opposite sign of the cross-slope correction. The README describes both a Windows loader and a standalone format 2 folder.
- **Terra G240 v0.1.1.** The README and `mod.json` specify a native loader, a separate Vehicle Framework companion and a Windows DLL. The archive does not include the controller source. Its grade-hold behavior remains unverified.

Heavy Haul, DT10, CAT and the standalone Deere folder use format 2. That makes their configurations relevant to the Mac version. I have not confirmed compatibility in a running Mac game.

## What the review changed in the G14

**V1 could stay in AUTO while ignoring a perfectly safe height correction.** When the operator kept the circle-turn key pressed against the clearance stop, the old controller rejected every simultaneous motion. In a 60 Hz test, the cutting edge began 14 cm high with a 4 cm target. Four seconds later, it was still 10 cm above target. Releasing the key reduced that error to 2.9 mm.

In v2, if the combined motion fails the clearance check, the controller first tries the coupled lift and bank correction. It then checks each additional movement with the ones already accepted. A blocked turn can no longer veto an otherwise safe lift. A lift that would violate clearance is still rejected. See `sc_g14/grader.luau` lines 119–141.

| Offline check | Result |
|---|---|
| 36 cases holding turn into the stop, both directions, 30/60/120 Hz, two heights and three cross-slope settings | V1 failed all 36. V2 passed all 36. Final center error stayed below 3 mm and locked half-difference error below 2 mm. |
| 54 other locked-grade cases and six moving target profiles | Passed |
| Lift both ends or either end separately while holding turn | Passed in both turn directions |
| Float release, operator override, invalid readings, 55° and 82° bank and return | Passed |
| Freshly unpacked ZIP, format, mesh, axle ownership, cylinder anchors | Passed. Only the controller and manifest changed from v1. |

The test harness simulates joint speeds and supplies synthetic grade errors. It does not simulate hydraulic lag, tyre deflection, cutting forces, game input handling or the way the game chooses grade sticks. The millimetre results are controller checks. Field accuracy is still unknown. The published scripts support the G14's cross-slope sign convention. None of the readable grader scripts I inspected demonstrates a direct terrain-height query for the PS14. Cutting force alone cannot tell how far below target the ground lies.

## On your Mac

Quit Dirt Town. Keep a backup of the old `sc_g14` folder outside the active Mods folder. Unzip v2 and put the single `sc_g14` folder in the Mods folder shown by the game. Check that `sc_g14/mod.toml` is directly inside it. The IDs are unchanged. Avoid loading both versions together.

For the first field check, use a flat test strip with grade sticks set to one height. Engage AUTO with the blade slightly above target. Keep turning the circle into its stop while the edge comes down. Repeat with the turn key released and then in the other direction. The edge should keep correcting in all three runs whenever there is clearance. A separate gentle cross-slope pass with tilt lock will check the direction of the correction in the game.

## Next mechanical priorities

1. Model a stationary saddle change with discrete pin positions and actual cylinder travel limits. Keep ordinary road grading simple with a centered default.
2. Check clearance against the current frame bend and axle movement before extending circle travel. The present G14 uses fixed clearance envelopes.
3. Add a working articulation pointer and blade slope indicator in the cab. A driver should be able to see when the frame is straight without an extra settings panel.
