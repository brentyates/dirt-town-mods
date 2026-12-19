# Choosing a road grade in Dirt Town

The [grade wheel update](https://steamdb.info/patchnotes/27184849/) added Level, Nearest and a specific stick group. The [group update](https://steamdb.info/patchnotes/27345207/) changed the earlier name “area” to “group”. With the tool out, check the colour, stick count and highlighted ROAD or PAD before planting.

| Job | What to select | What the blade follows |
| --- | --- | --- |
| Make a flat parking spot | Tab → Level, then Hold grade | A fixed elevation. Confirm the held height before moving, especially after resuming. |
| Shape a road or drainage channel to a known fall | Tab → the desired ROAD colour, then Hold grade | The elevation profile between the marks. |
| Finish a yard or ramp | Tab → the desired PAD colour, then Hold grade | The marked surface across the work area. |
| Work beside a single survey | Tab → Nearest, then Hold grade | The nearby stick group. Choose a specific colour when surveys overlap. |
| Let a blade ride the surface | Float on D9 or G14 | Ground contact. It can ride up over a bump. |
| Shave bumps while keeping the hill | Left Shift + / with the Mac fleet plugin | A short moving reference computed from the terrain. See below. |

## Try a road and a ditch side by side

1. On foot, press **5** for grade sticks. Use **Tab** to select a group. Left-click to plant a stick. Walk beside it and tap **F**. Holding **F** removes it.
2. Set **ROAD** with the stick mode keys. Set the height with the scroll wheel or the mark height keys in 2 cm steps. The ordinary defaults are Left/Right and Up/Down respectively. If rebound, use the prompts in Controls. Left-click to finish. Read the mark elevation rather than the exposed length of the stake.
3. In the same colour, place a second stick down the route. Marks at 10.00 m and 11.00 m over 20 m give a 5% climb. Follow the route in order and add marks at changes in slope. For a natural-looking hill, start with a few well-spaced marks and avoid marking every rut.
4. Switch colours before laying out a parallel ditch. For example, a drop from 9.40 m to 9.00 m over 20 m is a 2% fall. Use **1** to put the tool away. The colours separate designs. A red group can require fill and a blue group can require cutting.
5. In the cab, open **Tab**, choose the road colour explicitly and press **/** (Hold grade). Check AUTO, the held elevation and the offset. As you drive, watch the target change along the route. Switch to the other group when working the ditch. Hold grade controls the tool while you steer.
6. **G** cycles the grade grid. A red cut reading means remove soil. A blue fill reading means bring material. **H** switches between matching the cross slope and manual tilt. **.** raises the target and **,** lowers it. On a deep cut, start with a positive offset and work back down to zero. Press **/** to release.

For a **PAD**, use a separate group and lay out the corners around its perimeter. Equal heights make a flat yard. Two low corners at the entrance and two higher corners at the far end make a ramp. Check the grid before moving soil. The [illustrated controls guide](https://allthings.how/dirt-town-grade-sticks/) and [pad examples](https://gamerblurb.com/articles/dirt-town-how-to-use-grade-sticks) show the native workflow.

## Smooth an existing road without sticks

Start the [Mac fleet plugin](mac-scripting.md#fleet-plugin-on-apple-silicon). In the D9, G14, PS14 or PB600, turn off front blade float, select **1**, bring the cutting edge near the surface and release the blade controls. Press **Left Shift + /** once. Wait for **Smooth on** and drive forward. The plugin follows the slope at the front edge of the tool. It measures only the PB600 centre section. The rear finisher stays independent.

Use the D9 for the first push and the G14 for a light finish. The PS14 still needs a load to spread dirt. Overlapping shallow passes help. The 8 cm target cut limit applies to the representative surface at the blade, so a projecting corner can still take more. The machine can carry material across a dip, but cannot create fill. A broad hollow or long undulation can become part of the slope it follows. Use a surveyed group for a specified drain fall or a finished crown.

Press the shortcut again, take over lift or bank, or command reverse to stop smoothing. Re-engage for the next forward pass. Engaging native grade takes priority. Native offsets and tilt lock apply to native hold. If terrain readings drop out, bring the tool closer to ordinary ground and re-engage. If the shortcut does nothing, check **Smooth terrain (Mac)** in Controls and the loader. The Steam-only launch still provides native grade.
