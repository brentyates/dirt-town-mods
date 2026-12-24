# Prairie Crew for Mac

This local prototype lets you run one machine and assign work to other operators. Each operator is tied to a machine slot for the session. The crew uses the stock hauler, wheel loader, excavator and dozer. You can drive a Prairie machine yourself. Automated Prairie implements, free-form voice commands and multiplayer sessions are outside this build.

## Quick orders from the cab

Press **0** and choose one of the following orders. Use **Option** to switch between looking around and pointing. You can place both points from a cab or on foot. Click open terrain outside the panel. The ray follows the terrain surface, so check the markers when a machine, tree or other object obscures the ground.

| Order | First click | Second click | Who does the work |
| --- | --- | --- | --- |
| Haul for me | Where you want the truck bed | Where to tip | You load. A driver hauls. |
| Move this pile | Top of a raised pile | Where to tip | A wheel loader and a driver work as a pair. |

The board suggests nearby idle operators. Review the markers for the bed and cab, change operators or flip the truck to the opposite side of the pile if needed. Choose **Send for one load** or enable **Repeat trips** for a shuttle. The truck aims for 8 tonnes. **Send now** dispatches a partial load. A one-load order or final partial load finishes after the bed comes down and the payload reading drops within tolerance. Material can still land outside the intended spot.

**Pause** holds the pair. **End order** releases its machines. Taking over either machine stops the order. Quick orders last for this session only. Use saved jobs for permanent routes, excavation to a specified grade or grading by dozer.

### What the points mean

- For loading by hand, point at the ground under the desired bed centre. The planner offsets the cab by 5.16 m for a straight stock hauler. The dump point uses the same bed reference. Material can tumble beyond it.
- For a pile, the loader picks targets in an 8 m diameter area. The highest of 16 edge samples sets a fixed floor. The centre must stand at least 25 cm above it. This avoids chasing a lowering surface on repeated trips. The loader can disturb soil beyond the selected area through physical bucket contact. No grade sticks are needed or changed.
- Pick two points at least 12 m apart. Loading a pile puts the bed 14 m to one side. The board checks slopes at both stops. Leave room to turn and check that the loader has a bucket. The crew accepts the two stock loader buckets seen in local site dumps. A claw or unidentified tool cannot start a pile order. A spot on the ground identifies a location, so mixed material can go into the same truck.

## Driving without marked roads

Leave automatic routing enabled (the default). Pick the two stops and give the driver room to line up at each end. The truck can prefer a strip you bulldozed if it is smoother, firmer or wider than the alternatives. The game does not need to classify that strip as a road. Marked routes remain optional.

- The hauler compares soil, density, slope and roughness. The loader considers material and shoulder conditions on its approaches. A recently driven stretch of smooth ground gets a small preference in the truck search for about ten minutes. The crew forgets it on site changes. No trail is required.
- A loaded truck takes fewer chances on side slopes and looks farther ahead to brake. It checks the planned centre and wheel lines again while moving. Some body-backed rocks and timber are treated as obstacles. Watch for water, low branches, long logs, objects without active physics bodies and other moving equipment, especially around the stops.
- After sustained throttle without progress, a truck brakes and replans around the suspected obstruction. Nearby drivers also avoid that patch for about 90 seconds. Repeated failures pause the job with a reason on the board. A wheel loader pauses on an unsafe approach. If the truck cannot line up, it should hold the load. Check the obstruction, move the machine yourself if needed and reassign after takeover.
- The limits and clearances are estimates. A truck can still get stuck. Crews avoid measured water deeper than 12 cm and hold on unknown readings. This conservative cutoff can also block a usable bridge. A dry reading alone cannot confirm support, so avoid bridges and critical edges until checked in the game.
- The driver watches for crossing traffic over roughly the next second. The crew ignores stowed roster entries and its own attached tool. A detached bucket can obstruct the route. On dense sites the first dispatch may briefly say **Checking timber and rocks** as the map fills.

## When a driver stops

Open **0** and read the reason beside the operator. A temporary traffic hold clears by itself. **Resume** retries a paused job once the obstruction is gone. For a missing machine, changed attachment, spilled load or unsafe slope, take over, recover the equipment and issue a fresh order. Taking a seat ends its quick order.

| Situation | What the crew does |
| --- | --- |
| Two trucks approach the same pickup | The closer truck gets first approach. Slot number breaks equal-distance ties. The other truck waits, then asks for help after two minutes. |
| A machine or walker blocks the direction of travel | A driver can brake even inside the loading or dumping area. A persistent traffic hold asks for help after 20 seconds. |
| Wheels are spinning under power | Trucks and travelling loaders ease off under sustained slip on multiple grounded wheels. Persistent spin prompts a stop. The loader can still push into the pile. |
| Truck is moving but losing ground | Rollback and sideways slip do not count as forward progress. An extended loss of progress toward the stop pauses the job. |
| Pickup lies behind the returning truck | Quick orders can back into position. Saved jobs keep their approach choice. Allow room for the cab to swing. |
| Loader has trouble | The loader checks reverse clearance, pauses after three empty scoops and checks that a tipped bucket increased the truck payload. A disappearing receiving truck interrupts transfer. |
| A load spills or the truck cannot tip | Losing more than half the load interrupts the trip. The driver checks alignment using the articulated bed, waits for the truck to settle, holds the brakes and checks for residual material and bed angle. A stuck load can be retried. |

These checks use approximate clearances. They cannot predict a fast vehicle crossing between ticks, guarantee safe clearance for an extended attachment or detect every unsupported surface. Leave room to work around the crew.

## First saved job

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

The portable ownership and job tests run in verify.py. The Mac host simulates a roster, site memory, poses and several terrain courses. It runs the actual dispatch UI and driver code, with a recorder replacing the game's final physics call. Tests cover five assignments across three jobs, a route to pickup, throttle and braking, separate lever records, manual takeover, other owners, consecutive tick values and an unstaffed reload. The installed executable's wake prologue, owner and input offsets and 228-byte input stride were checked separately.

The quick-order checks cover ground picking on slopes and behind ridges, rejection of bad stops, cab offsets, pile boundaries, empty trucks, attached tools, concurrent orders, takeover and save isolation. The host exercises the loader’s target selection against synthetic terrain. Focused fault cases set individual work stages directly.

With no networks or waypoints the host planned a near-straight 60 m trip on flat dirt, detoured up to 9 m sideways around loose sand and rerouted around a washed shoulder. The loader detoured 8.94 m around the sand. The host also changed the ground after route selection, held a truck stationary under power, and tested refusal to tip early. These checks exercise planner and lever outputs on synthetic data. They do not measure physical trips completed.

The moving truck test feeds the adapter’s throttle, brake and steer commands into an articulated model. It completed 153 two-delivery runs on open, level ground. These cover several tick rates, initial directions, haul lengths and lateral offsets. Payload changes and hydraulics are simulated. A separate isolated test executes the installed build’s diagnostic calculations to verify the bed angle, tailgate angle and payload readings. See the [driver audit](engineering.md#driver-audit) for evidence and live checks.

Additional offline checks exercised the retail water reader, roster stow flag and wheel diagnostics. The host tested wet shoulders, blocked channels, a walker crossing ahead, both stock bucket names, rejected tools, persistent wheelspin and grain counts. The forest benchmark measured only the scan.

No in-game validation yet. Verify the pointer, seat handoff, first approach, two-truck queuing, digger reach, tip clearance, slopes and loaded braking on an expendable single-player site. Watch for an idle or blocked driver and use Pause all before intervening. Do not rely on collision avoidance around the player. The synthetic tests cannot show whether a real machine stays awake under load, fills a bucket or makes a safe pass.
