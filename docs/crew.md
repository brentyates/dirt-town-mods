# Prairie Crew for Mac

This local prototype lets you run one machine and assign work to other operators. Each operator is tied to a machine slot for the session. The crew uses the stock hauler, wheel loader, excavator and dozer. You can drive a Prairie machine yourself. Automated Prairie implements, free-form voice commands and multiplayer sessions are outside this build.

## First job

Try operating the excavator yourself with one stock hauler on an open, short haul.

1. Press **0** at the site to open Prairie Crew. **Option** toggles between pointing at the board and aiming into the world.
2. Choose **Haul material** and give the job a name. At the pickup and dump positions use **Here, as I stand** from a cab or **Place** on foot. On foot, use Option to aim, then click. Check the truck's facing and turn room at both ends. Keep your own machine clear of the marked locations.
3. Set a load in tonnes or use zero for manual dispatch. Select an operator under **Assign operators**. Your current seat is unavailable. Press **Start** and **0** to put the board away. The driver plans a route from the parked truck. A network under **Add route** can help direct it around a difficult approach.
4. Load the truck yourself. At the threshold the driver waits briefly for you to clear the bed, then hauls, tips and returns. Use **Send now** from the board to dispatch a partial load. You can add a second truck to the job once you've checked the turnaround.

To automate loading, park an excavator in reach of both the cut and the truck, or provide a wheel loader with a bucket and room to move. Use **Dig and load**, select the corresponding haul job and a plane colour with at least three grade sticks enclosing the cut. Start both jobs. For **Grade road or pad**, select a stock dozer and an existing road with at least two sticks or a plane with at least three. Pick a shallow pass and check the working limits. Playing will change the site through normal game physics.

**Pause all** pauses running jobs. Resume jobs individually. Taking the seat releases that operator, including when you switch directly into a truck. Reassign it explicitly after leaving. Lose a machine or change ownership and the crew relinquishes it. Site reloads restore routes and job definitions with no workers assigned. No game saves or grade sticks are written by the board.

## Private build

The adapter targets the Apple Silicon CF5E3BC2 retail executable, the compatible Mac loader and the [external Autopilot 0.13 source](https://github.com/follow-your-feet/Dirt-Town-Mod-Loader-macOS-/tree/cef1545088307da676145b22593a00eaa743406b/examples/autopilot) by Follow Your Feet. Keep the checkout, generated files and resulting plugin outside the repo. With that checkout and an existing external staging directory, run

```sh
python3 native/build_crew.py /path/to/external/loader-checkout /path/to/external/staging
```

The builder verifies the two backend source hashes, adapts the private functions in a temporary directory, runs the isolated host, compares loader symbols and ad hoc signs the plugin. The external MIT license accompanies the local build. Use the resulting prairie_crew directory as a single Mac loader plugin. Leave standalone Autopilot disabled because both need the same wake hook. Preserve the folder's job files on updates. The builder does not activate the plugin or start the game.

## Evidence and remaining work

The portable ownership and job tests run in verify.py. The Mac host simulates a roster, site memory, poses and a flat surface. It runs the actual dispatch UI and driver code, with a recorder replacing the game's final physics call. Tests cover five assignments across three jobs, a route to pickup, throttle and braking, separate lever records, manual takeover, other owners, guest mode and an unstaffed reload. The installed executable's wake prologue, owner and input offsets and 228-byte input stride were checked separately.

No in-game validation yet. Verify the pointer, seat handoff, first approach, two-truck queuing, digger reach, tip clearance, slopes and loaded braking on an expendable single-player site. Watch for an idle or blocked driver and use Pause all before intervening. Do not rely on collision avoidance around the player. The synthetic tests cannot show whether a real machine stays awake under load, fills a bucket or makes a safe pass.
