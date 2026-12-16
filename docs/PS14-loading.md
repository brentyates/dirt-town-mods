# PS14 v24 · Automatic cut and fill

**Choose a target, press the game’s grade hold key (normally `/`) and drive forward.** Start stopped or moving. AUTO controls the bowl, apron and ejector together. Leave it on across ridges and hollows. The controller needs a moving cut to recognize a load.

Use the game's grade group selector to follow sticks or choose Level. Level uses the current or previously held edge height. Check the target on the HUD, especially if the bowl was raised. Use the normal hold offset controls to adjust it. The controller follows your chosen grade and cannot choose a finished elevation for you.

| On the ground | What AUTO requests |
| --- | --- |
| Engaging AUTO | Pull the ejector fully back, even while stationary with the brake released. From fully forward, allow about 6.4 seconds at rated flow. |
| Collecting | Open the apron while moving forward and keep the ejector back. Track cutting time and the strip swept by the knife. |
| Knife bogs down under forward power | Lift to regain movement, then ease back to grade. Leave AUTO on for the next pass. |
| Ground below target | After a confirmed cut, [advance the plate](PS14-auto-eject.md) at any forward speed. Return it after a full push or on the next sustained cut. |
| Finished patch | Stop spreading and retract after a short delay. With a load, close the apron after 1.25 seconds near grade at low speed. At 3 m/s and above keep a feed opening. |
| Braking or reversing | Pause material handling. Forward work resumes automatically when moving forward. |

**Take over** by pressing the grade key again or using the bowl, apron or ejector controls. Manual input releases AUTO. The hydraulics stay where you leave them. Use the controls shown on the HUD if you have remapped the keys.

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

The controller allows for up to 55 cm between a buried target and the actual edge. During a sustained stall it can request another 52 cm at 27 cm/s, subject to the physical stops. Once moving again it holds briefly, then eases back to grade. Reverse input cancels relief. If the knife stays stuck, lift manually or take a shallower bite.

The valve uses the original pump. An eased cut can leave a high spot for a later finishing pass. See [offline results and limits](engineering.md#ps14-v24).
