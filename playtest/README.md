# Dirt Town playtest bridge

This is a local test driver for the Mac build with UUID CF5E3BC2. Ordinary launches leave the driver dormant. Only an explicit test launch creates a private session. Driving the game changes the site and can trigger normal saves. Use an authorized single-player test site. The bridge does not edit saves, bindings, grade sticks or Steam files.

## Build

Set `DIRT_TOWN_MAC_SDK` to an external checkout of Mac Loader 0.12.0 with the CF5E3BC2 port, then run `sh playtest/build.sh`. The build produces the driver, station callback and optional capture helper under `build/playtest`. With the game closed, install `prairie_playtest.dylib` in `~/Library/Application Support/Dirt Town/macloader/mods/prairie_playtest/`. The library remains idle unless the test launcher provides its session directory. Rebuild and check the game signature, seat layout, loader and camera after updates.

## Background startup on the test Mac

With Steam already running and Dirt Town closed, use these commands separately. Wait for the title screen before the second command. Use a solo test site where gameplay and normal saves are authorized.

```sh
SESSION=$(python3 playtest/bridge.py launch --background)
python3 playtest/controls.py "$SESSION" --site 'Flower Hill' resume
```

The launch flags apply to the test process only. A fullscreen startup may change Spaces. The launcher temporarily requests windowed mode and restores the original machine settings when the game reports its window. It refuses multiple profiles or unfamiliar settings. If another edit prevents restoration or the launcher is killed, check the original in `$SESSION/original.machine.toml`. Check window mode again after the game exits. Focus behaviour can vary across SDL and macOS versions. The background app can be impossible to activate for manual driving. Use the normal launcher for personal play after closing the test.

Resume is optional. It requires local FFmpeg and Tesseract with English data, existing Screen Recording permission, and Flower Hill already selected. It checks the ticket and Continue text in a fresh game-only image, then checks the inactive menu layout again inside the game. Only the tested 1728 × 1052 viewport with a 1440 × 903 capture is supported. The callback queues one fixed ImGui click and leaves the system cursor alone. If anything fails, inspect a new capture and the current site before retrying. Driving always requires a separate probe.

## Background station controls

With a dedicated session already on a solo site, close menus and leave the game inactive. Check the actual result in the loader log and game window between requests. For example, when parked in an R30 at a forward station on Flower Hill, the following requests exit, order the M800 if absent and select it after delivery.

```sh
python3 playtest/controls.py "$SESSION" --site 'Flower Hill' status sc_breaker800
python3 playtest/controls.py "$SESSION" --site 'Flower Hill' exit sc_r30
python3 playtest/controls.py "$SESSION" --site 'Flower Hill' deliver sc_breaker800
python3 playtest/controls.py "$SESSION" --site 'Flower Hill' seat sc_breaker800
```

The short-lived loader development callback uses the game's station order and seat actions. An order requires a walker within 18 m of a station, no matching vehicle and no pending order. Normal game rules and site changes apply. Seat selection requires an eligible locally owned fleet vehicle. A consumed command may have been declined. Use `bridge.py status` to confirm the vehicle. The helper refuses to overwrite an existing loader command or development library. It cannot choose a different site or operate arbitrary menus.

## First drive

1. Once authorized to start the game, make sure Steam is running. From the checkout use `python3 playtest/bridge.py launch` and keep the printed directory as `$SESSION`. This runs the Steam executable with the existing Mac loader. The initial launch and site selection can take focus.
2. Check the actual job ticket, player, site and vehicle visually. Pick an open area. Sit in a fleet vehicle, start the engine, set range 1 and park with cruise, AUTO and other toggles off. Leave the game unpaused with menus closed. Switch to another app. Keep the game window open. Minimizing it or changing Spaces may suspend frames.
3. Run the read-only checks below. The probe requires the exact logged site, selected machine, two seconds of advancing ticks and recent input samples while unfocused. Check for other machines, trees, ledges and water visually. Use the status request again to see the vehicle's named controls. Try a short drive on clear ground before any working pass.

```sh
python3 playtest/bridge.py status "$SESSION"
python3 playtest/bridge.py probe "$SESSION" --site 'Flower Hill' --vehicle sc_r30
python3 playtest/bridge.py watch "$SESSION" --seconds 10 --images
python3 playtest/bridge.py aim "$SESSION" 0.50 0.68
```

`aim` projects a normalized point in the rendered viewport onto the ground up to 100 m away. The origin is top left. It ignores intervening props, machines and water. Check the camera and target before use. The driver does not move the desktop pointer or steer the camera.

4. To run the example only when the lane and dump area are clear, use the following command. On a level lane with small rocks the R30 opens the sweeper, tips and lowers the comb, travels eight metres, sweeps in, curls back and lifts until the hopper pivot is 3.1 m above local ground. It opens the sweeper, tips to −42°, then rolls back. Skip this high lift for boulders. It ends with the arms raised. This route still needs field testing.

```sh
python3 playtest/bridge.py run "$SESSION" playtest/r30.json --site 'Flower Hill' --vehicle sc_r30 --images
```

**To stop**, bring the game back to the front during a background run or use `python3 playtest/bridge.py stop "$SESSION"` from another terminal. Actual vehicle input takes priority. Escape, a known menu, a lost driver or a focus change disarms the driver. With no manual input, cancellation requests up to 1.8 seconds of brake while the seat is processing input. A paused game cannot brake until it runs again. Check the vehicle is stationary before walking away. For an inactive background session use the terminal stop command first. After confirming a parked, disarmed solo vehicle, request normal window close with `python3 playtest/controls.py "$SESSION" --site 'Flower Hill' close sc_breaker800`, substituting the actual site and fleet vehicle. Confirm process exit before relaunch. Close can trigger the normal game save. The private directory under `/tmp` contains a PID and socket, and is disposable after exit.

## Route format

A JSON array holds up to 512 segments. Each segment has one motion instruction. The maximum run is one hour. Each new waypoint starts from the actual stopping point of the last segment.

| Instruction | Meaning |
| --- | --- |
| `{"go":-4,"speed":0.6}` | Reverse 4 m at a target 0.6 m/s using heading and position feedback. Positive drives forward. |
| `{"to":[40,53],"reverse":true}` | Approach absolute world X and Z in reverse. The maximum leg is 100 m. |
| `{"turn":45}` | Pivot right 45 degrees on tracks. Negative turns left. |
| `{"hold":1.5,"axes":{"lift":0.6}}` | Hold the brake and request 60% positive lift for 1.5 seconds. Axis signs depend on the actual machine. |
| `{"hold":6,"axes":{"lift":1},"until":["box","clearance",">=",2]}` | Stop lifting at 2 m above local ground. Abort if the target is missed after 6 seconds. |

`until` supports clearance in metres and pitch or bank in degrees, with `>=` or `<=`. The measurement is at the authored body origin. Cutting tips and corners may be elsewhere. For `axes`, use the control names from `status` and normalized values between −1 and 1. Use 0 or 1 for toggles and buttons. Unspecified axes return to zero. The bridge uses the range already selected. Gear changes, built-in grade commands, camera rotation, and general menus still need separate interaction. `--foreground` explicitly changes the required focus for `probe` and `run`.

For continuous M800 cutting set `"axes":{"mulch":1}` on both travel and the following hold. The bridge keeps the drum engaged while braking between them only when neither requests manual lift. A recovery, stop or end of route releases the request. In range 2 at up to 0.70 m/s the bridge brakes closer to the waypoint. It reduces small steering corrections when stalled so the head can relieve. Back out with the head lifted if it still hangs up.

A straight M800 `go` cut steers with at least 2 m of lookahead and brakes by distance along the lane. It aborts for lateral error above 1 m or heading error above 0.65 radians. Absolute waypoints retain point targeting.

When parked facing uphill with a clear route behind, `{"go":-1.2,"speed":0.35,"retreat":true}` requests a straight M800 or R30 retreat. Inspect the lane first. Only the M800 retreat allows a current cross-lane height difference up to 2 m. The R30 requires the three current readings to span no more than 85 cm. Its 5 m downhill readings must agree with the measured chassis pitch to within 1.05 m at each sample, with less than 2.45 m drop. It requires a lower, nearly level rear row, bounded chassis pitch and roll, and no implement commands. Maximum request is 1.5 m at 0.4 m/s. The distance, heading and drift checks cannot prevent sliding on loose ground.

Travel stops on a blocked path, large ground discontinuity, stale observation, loss of the seat, diverging position or a segment deadline (default 120 seconds). Set `timeout` in seconds to shorten it. `"recover":true` allows one short, opposite-direction attempt after a stall with the implements released. Only enable this after checking behind the vehicle. Terrain and machine checks do not detect every obstacle, including rocks and trees. No path planning around arbitrary obstacles is assumed.

## Replay

`watch` and `run` write a local trace and a standalone `replay.html` in the printed pass directory. If stopped abruptly, rebuild with `python3 playtest/report.py "$PASS"`. The map shows the actual travelled path. User is the seat input before the bridge, Sent is the last value passed to the vehicle, and Next is the following request. Prairie Fleet and the game may filter it further. The map, loads, heights, range and seat inputs are telemetry. The speed is a filtered estimate from changes in position.

`--images` uses ScreenCaptureKit with a single window owned by the exact game PID. It requires existing Screen Recording permission. The helper saves a separate timestamped JPEG per frame without sound or cursor. A small `latest.txt` pointer tracks image freshness. The replay prints up to three distinct viewpoint paths chosen from measured positions and headings. A stationary hold may yield only one. The separate final frame records where the pass ended. Share the timestamped files and check the actual images before describing an event. A following camera can still make distant positions look similar. It stops at roughly 512 MiB of frames. Capture failure stops the requested image-assisted run. Timestamps align frames to samples approximately. Driving uses telemetry. The ticket check runs only on explicit resume. Inspect frames between legs. The trace, images and replay remain under the ignored build directory.
