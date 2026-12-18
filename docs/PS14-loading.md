# PS14 v27 · Automatic cut and fill

**Choose a target, press the game’s grade hold key (normally `/`) and drive forward.** Start stopped or moving. AUTO controls the bowl, apron, loading paddle and ejector together. Leave it on across ridges and hollows. The controller needs a moving cut to recognize a load.

Use the game's grade group selector to follow sticks or choose Level. Level uses the current or previously held edge height. Check the target on the HUD, especially if the bowl was raised. Use the normal hold offset controls to adjust it. The controller follows your chosen grade and cannot choose a finished elevation for you.

| On the ground | What AUTO requests |
| --- | --- |
| Engaging AUTO | Pull the ejector fully back, even while stationary with the brake released. From fully forward, allow about 6.4 seconds at rated flow. |
| Collecting | Open the apron while moving forward, keep the ejector back and cycle the paddle as the cut begins. Track cutting time and the strip swept by the knife. |
| Knife bogs down under forward power | Lift to regain movement, then ease back to grade. Leave AUTO on for the next pass. |
| Ground below target | After a confirmed cut, [advance the plate](PS14-auto-eject.md) at any forward speed. Return it after a full push or on the next sustained cut. |
| Finished patch | Stop spreading and retract after a short delay. With a load, close the apron after 1.25 seconds near grade at low speed. At 3 m/s and above keep a feed opening. |
| Braking or reversing | Pause loading and spreading. The paddle parks. Forward work resumes automatically when moving forward. |

**Take over** by pressing the grade key again or using the bowl lift, bank, apron or ejector controls. Manual input releases AUTO. The loading paddle returns to its parked position under power. Use the controls shown on the HUD if you have remapped the keys.

## Loading paddle

There is no separate elevator key. Drive forward in AUTO with a high spot or cutting resistance at the lip. Once the apron opens to 24° and the plate is home, the 2.64 m paddle drops behind the knife, sweeps up and back into the bowl, lifts and returns above the cut. The nine-point sampler can recognize a one-sided cut when the same end sees both high ground and contact under load. AUTO counts a narrow cut more slowly toward its load estimate.

The paddle parks for a hollow, reverse, braking, manual takeover or substantial stall relief. Either mode can start advancing the ejector while the paddle parks, but the plate waits at 1.25 m until the slides are home. If you see **Elevator stalled**, stop, retract the plate, clear the obstruction and toggle grade hold to retry. Re-engaging AUTO resets the load estimate. You can still retract the plate if a slide reading fails.

## Cross-levelling

For a flat bench across a hillside, select **Level** at the intended height, switch on **Tilt lock** and engage AUTO with `/`. For a shoulder, select a grade with the desired crossfall. Crawl forward to let the rear axle pivot while the bowl finds the slope. At the limit, expect the uphill end to leave a ridge. Cut that side down over successive passes.

With tilt lock off, AUTO leaves bank as set. To take over, move the bank control, release it at the desired angle and re-engage AUTO if needed. The default keyboard controls are **Left / Right** to lift the corresponding end and **X / Z** to extend or retract the ejector. Use the in-game bindings for a remapped profile.

The axle has 9° of travel each way and takes about 1.8 seconds from centre to a stop at full flow. Centre it for straight push-pull work. A sustained cross-slope error at a stop can trigger the same warning as an unreachable height.

## When the target is out of reach

A sustained large error, extreme terrain gap or travel limit can show **Grade out of reach, check target**. Check which sticks or Level height you selected. AUTO keeps your setting, limits travel at the stops and resumes normal tracking when the road comes back into reach. With a target more than 85 cm below the knife and a ground reading, it limits the requested bite to 8 cm before relief. The machine can still overshoot on bumps.

## On a climb

The game can follow the rear floor nearly 3 m behind the knife. AUTO starts with the native reading, then uses about 55 cm of travel with a consistent contact point to estimate the road slope. It projects the target to the cutting edge and allows for the lower end when the scraper leans. A stop preserves the estimate. Starting on a slope or changing grades abruptly can briefly reduce accuracy.

## Reading ahead

With the [fleet plugin](mac-scripting.md#fleet-plugin-on-apple-silicon), AUTO checks three points across the knife and two parallel rows a metre ahead and behind it. The current middle value after sorting the three grade gaps drives loading and spreading. A single deep rut cannot trigger a push on an otherwise level road. Use **1** for a 4 km/h forward throttle limit, **2** for 8 km/h or **3** for normal travel. Brake manually when rolling downhill.

### Without the plugin

Keep AUTO on when reversing along the work line. A short trail of measured soil heights can prepare the apron or ease the next bite. The PS14 also watches for a growing rise or dip on the first pass. A prediction alone cannot start a push. See the [shared fleet checks](engineering.md#ps14-v22-and-g14-v9).

## When the knife bogs down

Hold at least 70% forward input. On a ridge more than 10 cm above target, AUTO uses cutting resistance, speed and the estimated depth of the knife to take a shallower bite as the machine slows. Keep driving and make another pass to finish the ridge. This needs a usable ground reading. The original stall relief still works without it.

A rapid drop in speed below 1.65 m/s under cutting resistance can start a small lift before a stall. Below 1.10 m/s (4 km/h), an absolute cutting force reading above 112,750 for 0.12 seconds triggers a small lift of up to 6 cm. Below 0.25 m/s (0.9 km/h), 0.35 seconds of lost progress with recent cutting resistance can trigger a larger lift. Once triggered, the larger lift can continue if the wheels keep spinning and the force drops.

The controller allows for up to 55 cm between a buried target and the actual edge. During a sustained stall it can request another 52 cm at 27 cm/s, subject to the physical stops. During a confirmed stall under forward power, AUTO blocks lowering even if the target drops farther than the available lift. This protection continues for 0.35 seconds after the stall clears under power, then AUTO can ease back to grade. Reverse input cancels relief. If the knife stays stuck, lift manually or take a shallower bite.

The valve uses the original pump. An eased cut can leave a high spot for a later finishing pass. See [offline results and limits](engineering.md#ps14-v25).
