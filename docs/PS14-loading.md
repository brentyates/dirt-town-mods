# PS14 v17 · Automatic cut and fill

**Choose a target, press the game's grade hold key (normally `/`) and drive forward.** Start stopped or moving. AUTO controls the bowl, apron and ejector together. The same engagement can cross multiple high and low spots. The [Valley drive](engineering.md#valley-road-drive-with-ps14-v17) showed that v17 can cut below grade uphill and underestimate a load.

Use the game's grade group selector to follow sticks or choose Level. Level uses the current or previously held edge height. Check the target on the HUD, especially if the bowl was raised. Use the normal hold offset controls to adjust it. The controller follows your chosen grade and cannot choose a finished elevation for you.

| On the ground | What AUTO requests |
| --- | --- |
| Engaging AUTO | Pull the ejector fully back, even while stationary with the brake released. From fully forward, allow about 6.4 seconds at rated flow. |
| Collecting | Open the apron while moving forward and keep the ejector back. Follow grade and estimate the volume cut. |
| Knife bogs down under forward power | Lift to regain movement, then ease back to grade. Leave AUTO on for the next pass. |
| Ground below target | After an estimated 0.75 m³ of cutting, [meter the ejector](PS14-auto-eject.md) at any forward speed. Return it when the estimated load runs out. |
| Finished patch | Stop spreading and retract after a short delay. With a load, begin closing the apron after 1.25 seconds near grade without cutting. |
| Braking or reversing | Pause material handling. Forward work resumes automatically when moving forward. |

**Take over** by pressing the grade key again or using the bowl, apron or ejector controls. Manual input releases AUTO. The hydraulics stay where you leave them. Use the controls shown on the HUD if you have remapped the keys.

## When the knife bogs down

The PS14 can still request relief while pinned under forward power, even at a standstill. It looks for at least 70% forward input, absolute cut force over 143,500 and speed below 0.70 m/s for 0.20 seconds. Pump and drive loads can diverge in a stall. Drive load does not gate relief.

The controller accounts for up to 55 cm between a buried target and the actual edge. It adds relief at 14 cm/s, normally capped at 6 cm above that reference. After 0.8 seconds of sustained resistance the limit increases to 15 cm while speed is below 0.20 m/s. The offset holds for 0.35 seconds after recovery and decays at 5.5 cm/s. A reverse command cancels relief immediately. Brief rocking under power is tolerated. If the knife stays stuck, lift manually or take a shallower bite.

The valve uses the original pump. An eased cut can leave a high spot for a later finishing pass. See [engineering results](engineering.md#ps14-v17-load-before-spreading) for the simulation and its limits.
