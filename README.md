# Dirt Town mods

Unofficial construction mods for the Steam edition of Dirt Town on Mac. The focus is believable machinery, readable controls and the game's existing difficulty.

![Prairie Dig B410 backhoe loader](docs/B410.jpg)
![Prairie Iron C600 tractor and B16 belly dump](docs/Iron.jpg)
![Prairie Channel T320 chain trencher](docs/T320.jpg)
![Prairie D9 hillside crawler](docs/D9.jpg)
![Prairie Rockhound R30 rock picker](docs/R30-loaded.jpg)
![Prairie Breaker M800 forestry mulcher](docs/M800.jpg)
![Prairie Line G14 grader](docs/G14.jpg)
![Prairie Cut PS14 scraper](docs/PS14.jpg)

[Mac playtest bridge](playtest/README.md) · [Fleet proving grounds and latest measurements](docs/engineering.md#fleet-proving-grounds) · [Recovery under load](docs/engineering.md#recovery-under-load) · [Earlier fleet handling changes](docs/engineering.md#fleet-handling-update)

## From a fresh clone

Use Python 3.11 or newer. Packaging uses only the Python standard library. The controller tests also use Lua 5.3 or 5.4, or texlua. On a Mac with Homebrew you can install Python and Lua with `brew install python lua`. In a Linux cloud environment, install Python 3.11+ and Lua 5.4.

```sh
git clone https://github.com/brentyates/dirt-town-mods.git
cd dirt-town-mods
python3 build.py
python3 verify.py
```

With a C++17 compiler available as `c++`, verification also tests the [offline M800 fracture prototype](docs/mac-scripting.md#offline-prototype). The optional Mac fleet plugin supplies nine terrain samples to T320, D9, PS14 and G14, twenty head measurements to M800, independent track control to D9 and a forward throttle limiter to both wheeled vehicles. It is excluded from the vehicle ZIPs.

The verification command rebuilds the releases, unpacks each ZIP into a temporary directory, checks the models and configuration, and runs offline controller simulations. Set `LUA` to a specific interpreter if needed. The [earlier Flower Hill test](docs/engineering.md#flower-hill-drive-on-mac) covered PS14 driving, grade control, loading and discharge. G14 v18 and PS14 v34 still need live grade and reverse checks.

On Mac build `CF5E3BC2`, `python3 verify.py --retail` checks the terrain sampler, seat mixer, named controls, wood queue and native trailer selection using [isolated game routines](tests/mac_cf5e.py). The following D9 replay requires the earlier `D2C66119` build. On that build, run `python3 verify.py --retail` to produce `build/d9-push.html`. Compare Soft ground with Belly support at the same time on the slider. The [course search](docs/engineering.md#repeating-the-search) evaluates 216 controller settings across the six machines. See [D9 push test and fleet control changes](docs/engineering.md#d9-push-test-and-fleet-control-changes) for the measurements and model limits.

## Following grade sticks

With the Mac fleet plugin, use **/** as usual on a ROAD or PAD with the D9, G14, PS14 or PB600. The plugin measures nine elevations across the cutting edge, including both tips. The PB600 uses the rigid centre blade. On a sharp join the blade eases onto the next surface. **H** controls tilt lock and **,** / **.** adjust the offset. Level, manual controls and terrain smoothing work independently. [Flower Hill replay and limitations](docs/engineering.md#nine-point-stick-grading).

## Grading an existing road

Use **Left Shift + /** for terrain smoothing on the D9, G14, PS14 or PB600 with the updated Mac fleet plugin. Press again to release. Use **/** for ordinary Level or stick groups. [Grade sticks and terrain smoothing](docs/grade-sticks.md) covers a road, a downhill ditch and a pad. See the [offline evidence and limits](docs/engineering.md#terrain-smoothing).

## What to install

| ZIP in `dist/` | Contents |
| --- | --- |
| Prairie-Dig-B410-v5-Mac | 4×4 backhoe loader with parallel lift, stabilizers and folding rear arm |
| Prairie-Iron-C600-B16-v10-Mac | Separate C600 6×6 gravel tractor and B16 tandem belly dump with native coupling, trailer brakes and adjustable road spreading |
| Prairie-Rockhound-R30-v7-Mac | Tracked rock picker with a 3 m comb, manual sweeper and a high-dump hopper |
| Prairie-Channel-T320-v15-Mac | 1 m chain trencher with progressive digging, stall relief, cross-levelling and left discharge |
| Prairie-D9-v26-Mac | High-drive crawler with semi-U blade, automatic bite reduction and compact rear counterweight |
| PistenBully-600-Select-v12-Mac | [Local build](models/README.md#pistenbully-600-select) from the private simulator model with folding blade wings, grade hold and a passive rear finisher |
| Prairie-Breaker-M800-v17-Mac | Tracked forestry mulcher with a 2.3 m drum, push frame, automatic head height and three speed ranges |
| Prairie-Line-G14-v20-Mac | Articulated grader with independent blade ends, bank, drawbar swing, slide, circle rotation, pitch, float and grade lock |
| Prairie-PS14-v36-Mac | Scraper with powered cross-levelling, a hydraulic paddle elevator, [intelligent loading](docs/PS14-loading.md), [hydraulic bail](docs/PS14-push-pull.md), native grade hold, manual ejector and [auto-eject](docs/PS14-auto-eject.md) |

Quit Dirt Town, back up your profile, and move previous copies of the same mods outside the active Mods folder. Extract the ZIPs you want and copy their `sc_*` folders into the directory shown on the game's Mods page. Each folder should have a `mod.toml` directly inside. Keep this Git checkout separate from the live Mods folder. Buy the vehicles at the trailer in-game.

### Backing up

Use **Down** as usual. On the D9, R30, M800, T320 and PistenBully with the Mac fleet plugin, tap for placement or hold to back out faster. The first 0.3 seconds use your selected speed. Full reverse ramps up over the next 0.9 seconds. Brake or release to reset. Your forward working range stays selected. Range **3** already has full speed.

The C600, B410, G14 and PS14 use taller reverse gears with or without the plugin. First reverse at rated RPM is about 8.9, 9.4, 10.3 and 11.3 km/h respectively. Use short taps when lining up the fifth wheel. Taller gearing reduces reverse pulling force on a slope. See [nominal speeds and test limits](docs/engineering.md#fleet-reverse).

### Prairie Dig B410

![B410 working position](docs/B410-dig.jpg)

Drive with the **arrows** and brake with **Space**. Use **W / S** to raise or lower the loader and **A / D** to roll back or dump. Release tilt and the loader holds the chosen bucket angle relative to the chassis.

For rear digging, stop on firm ground, lower the front bucket for support and hold **H** to lower the stabilizers. Face the back of the machine.

| Control | First key / second key |
| --- | --- |
| I / K | Boom up / down |
| Q / E | Stick in / out |
| J / L | Rear bucket curl / dump |
| X / Z | Swing right / left facing rear |
| U / H | Raise / lower stabilizers |
| / | Fold rear arm or cancel |

Reach out with **E**, lower with **K**, then draw in with **Q** while curling with **J**. Lift before swinging. Stop and press **/** to fold. A rear lever cancels folding. Raise the feet separately with **U** before travel. [Dimensions and test limits](docs/engineering.md#prairie-dig-b410).

### Prairie Iron C600 and B16

Order the C600 and B16 separately at the station on Steam build 27535554. Drive the C600 with the arrows and **Space** for brakes. The B16 has no driver seat. The game now couples the vehicles and operates the trailer brakes and hydraulic circuit. The optional Mac Fleet plugin adds precision spreading. Remove the old `prairie_hitch` folder from the loader’s mods directory if upgrading manually.

1. Back the slotted fifth wheel under the downward kingpin. The amber marks line up in side view. Stop on level ground and tap **T** once. Dirt Town handles the lock and release. There is no extra alignment prompt or legs-down warning.
2. Check the landing legs. If extended, get out and operate the **Trailer jack** control by the left crank until both feet retract. Adjust the same legs if the nose is too high or too low to couple.
3. Hold **Q** to open the B16 gate or **E** to close it. Release to hold. These work the native rear outlet on any compatible hydraulic trailer. Hitch height and neck clearance still have to fit the truck.
4. For automatic B16 spreading on Mac, press **/** and drive forward. Try 3–4 km/h at the default **6/20**. Use **,** and **.** to decrease and increase the opening. The target varies with speed. Stopping, reversing or exceeding 4 m/s commands closure. Allow time for the gate to move. Press **/** again to close and cancel. Either manual direction takes over immediately.
5. Before dropping a trailer, fully close the gate, park on level ground, extend the legs to support the nose and tap **T**. Pull forward only after release.

The automatic setting controls gate angle. Road thickness depends on load, material, speed and soil. See the [fifth wheel](docs/C600-fifth-wheel.jpg), [kingpin](docs/B16-kingpin.jpg) and [v8 test results](docs/engineering.md#prairie-iron-c600-and-b16).

### Prairie Rockhound R30 v5

![R30 with the sweeper fully open](docs/R30-open.jpg)

Hold **E** before approaching a boulder. The sweeper lifts up and reaches forward, leaving about 2.4 m above the bars when fully open. Release **E** and it stays there while you scoop, lift or tip. The hopper and sweeper have independent manual controls. There is no AUTO or depth setting.

| Key | Action |
| --- | --- |
| Arrows, Space | Drive and steer, brake |
| 1 / 2 / 3 | 3.2 / 5.6 / 9.4 km/h nominal ranges |
| W / S | Raise / lower the arms |
| A / D | Roll back / dump the hopper |
| Q / E | Sweep inward / open the sweeper. Release to stop |

1. Select **1**, open the sweeper with **E** and centre the rock. Lower with **S** and tip slightly with **D** so the tines skim just under the rock.
2. For smaller rocks, hold **Q** to draw them back. For a boulder, leave the sweeper high and creep forward until the rock rides on the bars. Curl back with **A** and lift just enough with **W** to clear the ground.
3. Carry low, especially on slopes. At the pile, open with **E** before dumping with **D**. The lift linkage holds your chosen bucket angle while the arms move.

The 19 cm comb gaps and slatted floor let loose soil through. The usual working size is up to about 1.5 m. Larger rocks can roll off or hang up on the lower tines. The 2.5 t [rear counterweight](docs/R30-rear.jpg) brings the R30 to 30.3 t. The picker works without the Mac plugin. [Test results and limits](docs/engineering.md#r30-rock-picker).

### Prairie Channel T320 v12

V12 fixes a loading error. The game refused v11 and the machine was missing from the trailer.


The 1 m cutting lip runs midway between the tracks. With 2.2 m between the inner edges, a straight pass on level ground leaves 60 cm of support on each side before the banks slump. For a deeper pass, line up with the existing ditch before lowering the boom. On a tight curve the trailing cutter can take a different path from the tractor.

Drive **yellow hood first**, with the boom trailing. The four moving scoops go down around the buried tip, then up the underside toward the tractor. The upper run returns toward the tail. The fixed outer picks are visual details. Leave room on the left for spoil.

1. Select grade sticks at the final ditch floor. A 2% fall drops 60 cm over 30 m. Check the native offset before starting.
2. Line up, select **1**, press **/** and creep forward. With the [Mac fleet plugin](docs/mac-scripting.md#terrain-readings-for-the-ps14-and-g14), the controller aims for up to 35 cm below incoming soil on each pass. It reduces the bite on uneven banks and stops lowering at the selected grade.
3. Press **/** again to stow. Wait for the boom to clear before reversing. Return to the start, line up over the same ditch and repeat. Each engagement surveys the new surface. If the final grade is beyond the boom’s reach, lower the ground under the tracks first.

These are package defaults. Personal travel bindings may swap the arrows.

| Key | Action |
| --- | --- |
| Up / Down | Drive toward the hood / reverse toward the boom |
| Left / Right, Space | Steer, brake |
| 1 / 2 / 3 | Crawl, work, travel (nominal 0.45, 1.26, 9 km/h) |
| / (Grade hold) | Follow the selected grade, press again to stop and stow |
| Comma / period | Lower / raise the native grade offset by 2 cm |
| M | Start or stow a free cut without sticks |
| K / L | Deepen / shallow free cut by 25 cm (0.25–3 m, initially 1 m). Also adjust the pass limit when grading without terrain sensing |
| W / S | Raise / lower the boom manually |
| A / D | Raise the left / right end manually |

Both modes compensate for pitch and keep the cutter level across the ditch within ±6° of bank travel. No tilt lock is required. Free cut measures vertically below the track centre and follows changes in chassis height. Only grade hold follows a surveyed fall. The native binding for Grade hold may differ on other profiles.

Without the plugin, grade mode starts each pass with a 35 cm limit below the track centre. Use K or L to set a deeper or shallower limit. Free cut then uses the requested depth directly. With the plugin, both modes use progressive bites.

Manual lift or bank cancels automation. If the tracks slip, let the machine ease the cut and regain forward travel. Once both tracks grip again the boom can ease back in even at a slow crawl. Selecting reverse stows immediately. Holding the brake or rolling back faster than 0.025 m/s pauses automatic lowering. Rollback faster than 0.12 m/s for 0.25 s, rollback faster than 0.30 m/s, forward speed over 0.65 m/s, grade loss or persistent tool blockage requests stow. The tracks can move while the boom rises. [Offline results and remaining live checks](docs/engineering.md#prairie-channel-t320-v8).

### Prairie D9 v26

![Prairie D9 showing the compact counterweight and drawbar](docs/D9-rear.jpg)

Buy the **Prairie D9** at the trailer. For the first hillside pass, select **1**, angle the blade to shed spoil downhill and choose a grade. Enable **Tilt lock** and tap **/** to follow the target across both ends. Keep forward power on. When the tracks spin or the machine bogs under cutting load, AUTO reduces the bite and then eases back to grade. Make another pass over high spots.

| Keys | Action |
| --- | --- |
| Arrows, Space | Drive and steer, brake |
| 1 / 2 / 3 | 3.8 / 6.6 / 11.6 km/h nominal ranges |
| W / S | Raise / lower the blade manually, releasing AUTO |
| A / D | Raise left / right end, releasing AUTO if tilt is locked |
| Q / E | Pull left / right end back to angle the blade |
| Left Shift + S / W | Pitch forward / back |
| Z | Square the blade to the tractor. Press again or move a blade control to cancel |
| N | Toggle blade float for following the surface without a grade target |
| Grade hold, comma / period | Toggle AUTO, lower / raise the offset by 2 cm |

The D9 has 710 mm shoes and the same straight travel ranges. A tight turn with one track stopped tops out at about 5 km/h on the moving track. A pivot tops out at 6.6 km/h per track. Both keep the full first range. The cab shows travel and blade sticks, a brake pedal and an engine tachometer. Engine speed responds to range and pushing demand.

Float and AUTO take over from each other. When you press **N** with the blade raised, the Mac terrain sampler lets it lower gently until the nearest point across the edge is about 7.5 cm off the ground. The blade then settles by weight. Without reliable samples it goes straight to float. Use **W** or **S** to take manual control of lift. The blade holds its selected pitch relative to the tractor as the arms move. In AUTO, a loaded stall stops the blade from lowering immediately. If you release forward during relief, the blade pauses before easing down.

With the Mac plugin, AUTO keeps following height when a stick grade is steeper than the blade can tilt. Without it, if you see **Tilt out of reach**, AUTO pauses grade corrections because the requested side slope exceeds the available tilt by a wide margin. It resumes after 0.2 seconds back in range. If the warning persists, reposition the D9 or take manual control. While stopped with the blade against the soil, release the pedal to prevent AUTO from digging deeper.

Squaring returns angle and pitch to neutral and centres tilt unless AUTO controls the cross slope. It leaves lift alone. The fixed rear weight shortens the tail and carries the recovery hitch.

With the [Mac fleet plugin](docs/mac-scripting.md#fleet-plugin-on-apple-silicon), drive straight in AUTO for shallow cuts on a hillside. If the grade is buried, the D9 aims for an 8–14 cm bite per pass depending on speed and load. If a buried blade pulls the engine hard and the crawler loses speed, AUTO starts easing the bite before a stall. It returns to the selected grade for the last cut. The blade can only reach as far as its physical stops.

The plugin also eases off a single spinning track when driving straight under load. It works in forward and reverse with the blade in manual or AUTO. Steer or brake for immediate control. No new key is required. For a tight pivot, release travel and hold the left or right arrow.

The tracks can pull 1.94 times the weight of the D9, about the same as the stock dozer. Turning under load no longer needs the Mac plugin. In manual, the blade stays at the height you set. A buried corner can still block the turn.

During a steering-only pivot, AUTO holds blade height and pauses automatic tilt. If a loaded blade stalls the turn, AUTO lifts until the turn frees up or the lowest measured point clears the ground by about 8 cm. The lift is limited to 60 cm from entry and the available arm travel. Without terrain samples the limit is 18 cm. Releasing the turn eases the blade back to grade. Manual lift still takes over immediately.

Blade reset, bite relief and three ranges work with a regular Steam launch too. See the [comparison with the stock dozer](docs/engineering.md#d9-v22-compared-with-the-stock-dozer).


### PistenBully 600 Select v11

Install the generated `sc_pb600` folder. For a first pass, press **1**, drive with the arrows and lower the blade with **S**. Hold **I** for about six seconds to raise the stinger to the [75° transport position](docs/engineering.md#pb600-v11-rear-transport). Release it to hold any intermediate height. **K** lowers it. The stinger centres as it rises and swing is locked above 15°.

Press **N** to float the rear finisher. Reversing raises it to transport height and it stays up until you drive forward again. It lowers under power to 8° before floating. Starting float with the finisher centred enables gentle swing assistance in forward turns. J/L takes over until you re-engage float with the finisher centred. The speed ranges and grade hold work through the vehicle's own controls.

| Default keys | Action |
| --- | --- |
| Arrows, Space | Drive and steer, brake |
| 1 / 2 / 3 | Crawl, work and travel (nominally 4, 8 and 23 km/h) |
| W / S | Raise or lower blade and release grade hold |
| A / D, Q / E | Tilt blade, angle blade |
| Left Shift + W / S | Change blade pitch |
| Z / X | Cup or open both blade wings |
| Left Shift + Q / A | Cup or open left wing |
| Left Shift + E / D | Cup or open right wing |
| / | Toggle grade hold on the centre blade after selecting a grade |
| Comma / period | Lower or raise offset by 2 cm |
| N | Toggle finisher float and reverse lift |
| I / K, J / L | Raise or lower finisher (cancels float), swing finisher |
| Left Shift + I / K | Fold or unfold finisher tips |

Raising or lowering the arms holds your selected blade pitch relative to the carrier. If the groomer bogs in AUTO, keep forward power on. The arms can lift up to 20 cm from where they stalled and hold until the machine starts moving.

The finisher drags over dirt. Its shafts are stationary and it does not generate a snow surface. See [engineering notes and live checks](docs/engineering.md#fleet-traction-and-stall-recovery).

### Optional Mac terrain sensing and 1/2/3 speeds

The [fleet plugin](docs/mac-scripting.md#fleet-plugin-on-apple-silicon) targets Apple Silicon game build `CF5E3BC2`. Use the [locally patched Mac loader](docs/engineering.md#mac-loader-and-plugins-for-cf5e3bc2) for that build. Stock 0.12.0 lacks its site layout. Open **Dirt Town Mod Loader** to use the plugin. Steam Play runs the regular vehicle scripts without the nine-point measurements or wheeled throttle limiter.

On PS14 and G14, press **1** for a 4 km/h crawl, **2** for 8 km/h work or **3** for unrestricted travel. A range toast indicates the controller found the plugin. Keep driving with your normal keys. These are forward throttle limits. Use the brake on descents. The G14 eases into full steering in ranges 1 and 2 with the updated plugin. Release is immediate. Reverse remains manual. The range works independently of AUTO.

Choose a grade and press **/** for automatic tool control. The plugin samples soil under each tip and the centre, plus a metre ahead and behind each point. The scraper looks for a broad hollow. The grader can ease one end before it hits a ridge when tilt lock is engaged. See [offline tests and outstanding checks](docs/engineering.md#ps14-v23-and-g14-v11).

### Optional Mac vehicle switching

[Prairie Switch](docs/mac-scripting.md#prairie-switch) runs through **Dirt Town Mod Loader**. On foot or seated, tap `[` for the previous vehicle or `]` for the next one. Each tap requests a direct camera cut to the new seat, even across the map. Use the brackets without modifiers. Tab remains available to Dirt Town. On foot the search starts at your walker’s roster slot. It wraps around the site and skips unavailable seats, other players’ machines and walkers.

### Prairie Breaker M800 v14

Start in **1** for a heavy cut. Press **/** once to start the reversing drum and lower the head to working height. Drive with the arrow keys and brake with Space. Use **2** for lighter clearing and **3** for travel. The nominal speeds are 2.7, 5.6 and 7.5 km/h.

Use **,** to lower the clearance and **.** to raise it in 2.5 cm steps. It starts at 4.5 cm. The drum sweeps back and forth under hydraulic power. At the default height it can press briefly on recognized timber. When a tree blocks forward progress, the head takes a short lift and eases back in as you move. If it jams, the head can lift and reverse the stroke even while stationary. **W** raises the head manually and **S** lowers it. Either key releases AUTO and stops the drum drive. For travel, switch the drum off and lift the head.

With the updated Mac fleet plugin, AUTO reads the terrain beneath the teeth and both skid shoes. It looks 70 cm ahead while feeding, carries the head higher on a pivot and lifts in stages on a bank. Without this plugin the controller uses a valid local height or the nominal arm angle. On rough ground, back out and change the approach if a track or the head gets wedged. Leave room downhill when turning.

For fallen timber, line up along the trunk and feed it into the middle of the drum. The Mac fleet plugin combines nearby tooth strikes on one log and can slow straight travel briefly during a bite. Turning, lifting, braking or backing up overrides that speed limit. Standing trees still need to topple. Some logs may need several passes. See the [Flower Hill findings and offline tests](docs/engineering.md#m800-v14) and [Mac fracture investigation](docs/mac-scripting.md#m800-wood-contact-and-fracture).

### G14 v18

Use tilt lock with AUTO to follow the selected grade at both ends of the blade. With tilt lock off, AUTO follows the centre and leaves bank to you. At full lift the blade keeps trying to match the slope. If you see “Full lift, grade above reach”, the blade cannot reach the selected height from that wheel position. Check the grade and offset or approach from higher ground.

With tilt lock on, a ground contact at just one loaded tip can ease that end first. A developing ridge or a recent reading from reversing along the same path can start a small lift.

First reverse is geared for 10.3 km/h at rated RPM. The grader retains all-wheel drive.

**Press `/` to hold grade and keep driving forward through a tough patch.** If the blade bogs the machine down, AUTO takes a lighter cut. If the grader stays pinned, it requests a larger lift. Both blade ends rise together during a full rescue. Once moving, the blade eases back to grade. A high spot may need another pass. Manual lift, bank, individual end controls and float release AUTO. Manual driving gets the traction changes without automatic blade movement.

[Offline tests and limits](docs/engineering.md#ps14-v22-and-g14-v9) cover the new controls. Back up before opening an old v4 grader save because the joint layout changed in v4.

### PS14 v34

For a hillside cut, select the grade and enable **Tilt lock** as on the G14. With AUTO engaged, the rear axle pivots relative to the bowl to match the selected cross-slope. Choose **Level** for a flat bench. Use the [cross-levelling guide](docs/PS14-loading.md#cross-levelling) for controls and travel limits.

A [hydraulic paddle](docs/PS14-loading.md#loading-paddle) sweeps into the bowl as you cut in AUTO. It lifts clear on the return stroke and parks for unloading. Soil pickup and compatibility with an existing scraper still need in-game testing.

First gear now reaches about 5 km/h at rated RPM. The automatic transmission keeps the previous five gears above it. Both axles are powered. The lower gear and tyre changes also apply in manual mode.

**Choose your grade, press `/` and drive forward.** [Automatic cut and fill](docs/PS14-loading.md) retracts the ejector first, estimates the stick height at the knife and lifts the bowl if you get stuck. After a moving cut with measured elevator travel, it can [spread over low spots](docs/PS14-auto-eject.md) at any forward speed. Keep AUTO on between the cut and the fill. Braking or reversing pauses material handling. Manual bowl lift, bank, apron or ejector input releases AUTO. Keep forward power on through high ridges so AUTO can ease the cut before stalling. On closely spaced hollows a loaded scraper can resume a partial push while the plate is still returning. After a prolonged loss of usable terrain readings the plate retracts while AUTO remembers the cut. During a confirmed stall, a sudden drop in the target cannot command the knife down. See the [offline stall checks](docs/engineering.md#fleet-traction-and-stall-recovery).

AUTO can prepare the apron ahead of a hollow. A confirmed low spot at the knife and evidence of a moving cut are still required to feed. See the [shared terrain and relief tests](docs/engineering.md#ps14-v22-and-g14-v9).

The bail starts raised. With default bindings, use **J** to lower the bail and **K** to raise it. Open the [scraper viewer](docs/PS14-Viewer.html) locally and choose **Push-pull** to see the two machines meet. [Pairing and upgrade notes](docs/PS14-push-pull.md) cover the rear catch and chain alternative. Back up before testing a save from an earlier version.

## Working between Mac and cloud

Open the clone as a local Codex project on the Mac. In Codex cloud, select `brentyates/dirt-town-mods` for the environment. The repository is public. To push changes, the GitHub integration needs write access. A cloud session only sees the files in its checkout plus changes it makes. A local session can use logs you explicitly give it access to. The Git repo carries project context through [AGENTS.md](AGENTS.md) and the notes below. It does not synchronize chat transcripts or game data.

Work directly on `main`. Before switching machines, commit and push your work. On the other machine, pull before editing. Keep a single build of each vehicle, including features awaiting in-game verification.

```sh
git switch main
git pull --ff-only
# Edit source, then run the checks.
python3 verify.py
git status --short
git add src/grade_core.luau
git diff --cached
git commit -m "Refine grade tracking on both vehicles"
git push origin main
```

For rollback, use `git log --oneline` to identify the change, then use `git revert <commit>` to record a reversal that preserves history. Rebuild and verify before pushing. If the two checkouts diverge, reconcile the changes before pushing. Avoid force pushes.

Report issues with a short description and a redacted test case. Keep raw logs, saves, credentials, account IDs and personal file paths off GitHub. Check `git diff --cached` before committing.

## Source map

- `src/grade_core.luau` holds the shared grade controller. The build adds the appropriate vehicle script to make each mod self-contained. The PS14 combines cut relief in `src/scraper.luau` with the automatic apron and ejector controls in `src/fill.luau`.
- `src/sc_d9`, `src/sc_g14` and `src/sc_prairie` contain configuration, rigs, model files and thumbnails. Do not install these partial source folders directly.
- `models/` contains the original Blender generators. [Model instructions](models/README.md) explain how to rebuild the meshes.
- `tests/` contains simulations and older controller snapshots used for comparison.
- [Mac scripting API and first live checks](docs/mac-scripting.md) · [Engineering notes](docs/engineering.md) · [Published grader comparison](docs/G14-Source-Review.md) · [G14 controls](docs/G14-Field-Card.pdf)
- Open the [grader](docs/G14-Viewer.html) and [scraper](docs/PS14-Viewer.html) HTML files locally for interactive model previews. These are visual snapshots of the geometry.
