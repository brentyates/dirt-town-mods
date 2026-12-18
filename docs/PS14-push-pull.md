# Prairie Cut PS14 v25 · hydraulic bail

The trailing machine operates the black U-shaped bail. A new PS14 starts with the bail raised. Hold **J** to lower and **K** to raise it. On a controller use **LB + D-pad down** or **LB + D-pad up**. Release to hold. A full stroke takes about 2.8 seconds at rated flow. Centre the [cross-level pivot](PS14-loading.md#cross-levelling) for straight push-pull work.

![Two level scrapers touching at their push pads, bail raised](PS14-raised.jpg)

## First test in Dirt Town

Quit before replacing the old `sc_prairie` folder. Keep a copy of your save and the previous mod outside the Mods directory. Install the single PS14 package. Versions before v11 lack the bail body and hinge. Test on a separate site with freshly purchased machines before opening an older save. Both players should use the same build.

1. **Push.** Line up nose to tail on a straight, level strip. Leave the trailing bail raised. Ease the rear machine forward until the flat pads touch. Start with both bowls clear of the ground.
2. **Seat the bar.** With both machines stopped, aligned and the pads touching, lower the trailing bail over the yellow upright. The crossbar should drop into the open space on the engine side of the upright. If it lands on top, raise it and realign.
3. **Test the pull.** Keep the leading bowl raised and ease the front machine forward. Allow roughly 30 cm of movement for the bar to contact the upright. Test empty first. If the bar rides through, slips off or starts shaking, stop and use the chain option.
4. **Release.** Remove the pull and close the gap until the pads touch again. With the bowls clear of the ground, raise the trailing bail completely before turning or separating.

![Lowered bail with the crossbar on the engine side of the rear catch](PS14-engaged.jpg)

## What still needs in-game verification

The catch relies on contact between the actual moving crossbar and the rear upright. There is no scripted latch or extra traction. Level-ground geometry checks passed offline. The game still has to resolve contact and transmit the load. Steering, a change of slope, tyre flex or a hard bump can unseat the open hook. The [interactive preview](PS14-Viewer.html) shows the ideal alignment. Open it locally, select **Push-pull**, then drag **Bail**.

**Chain alternative.** Leave the bail up, separate the pads and use the game's tow chain between the leading scraper's rear recovery point and the trailing scraper's front point. The points are on the same side of the fixed pads. Use the pads for compression and the chain for tension. This method also needs in-game testing.

The [Dirt Town update on mod vehicles](https://store.steampowered.com/news/app/5275590/view/1851729137126804) describes tow rings and the separate attachment system. The [format checker](https://github.com/veilednet/DirtTownModLoader/blob/main/tools/dt_check.py) restricts loader hooks to single-body attachments. I found no documented native hitch configuration that makes another powered PS14 a compatible trailer. This build uses ordinary collision shapes and recovery points and has no loader dependency.
