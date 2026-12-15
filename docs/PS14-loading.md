# PS14 v13 · Intelligent loading

The scraper can ease the bowl upward briefly when a heavy cut slows it down. It returns toward the grade you selected as the resistance falls. The valve uses the existing pump. The operator still controls travel, the apron and the ejector.

**Mac field result, 15 December 2026.** [Seven Flower Hill passes](engineering.md#ps14-v13-loading-and-spreading) armed the assist. None triggered relief. If speed falls away, lift manually. Raising the grade offset by the full 6 cm did not free a buried knife in the stall test. Hold forward through engagement. Coasting into AUTO left the scraper in ordinary grade hold.

## First pass

Use a fresh single-player site and a new PS14. Choose a straight approach on firm ground and a shallow bank where the selected grade will take a bite. Leave the bail raised for this test.

1. Set the grade with the game's normal sticks. Keep AUTO off.
2. Retract the ejector completely and open the apron fully. Release both controls. With default bindings, retract with **Z** and open with **E**. Check the control labels if you have remapped the scraper.
3. Release the brake and drive forward at about 3 km/h. While still pressing forward, engage AUTO. Look for **Load assist ready**.
4. Keep driving into the cut. If drive demand and cutting resistance stay high while the scraper slows, look for **Easing cut** on the first lift. The target can rise temporarily by up to 6 cm. A light pass should produce no lift.
5. Lift the bowl manually to take over. For a finishing pass, engage AUTO with the apron closed. The earlier pass may have left a high spot where the controller eased the cut.

| When you engage AUTO | What to expect |
| --- | --- |
| Moving forward with forward input, apron open, ejector back | Load assist. The automatic ejector remains disarmed. |
| Stopped on finished ground with the apron open, ejector back and knife 20–30 cm high | [Auto-eject calibration](PS14-auto-eject.md). Loading remains disarmed. |
| Apron closed | Ordinary grade hold. You can open the apron afterward for a fixed-depth comparison. |

Brake input, reverse, closing the apron, manual ejection, leaving the seat, engine shutdown or unusable readings cancel loading for that pass. If AUTO remains engaged it returns to ordinary grade hold. Manual lift releases AUTO. To retry, switch AUTO off and repeat the rolling start.

## If the scraper bogs down

The rolling start needs at least 0.12 m/s, an apron angle of 30° or more and no more than 12 cm of ejector extension. During the cut, the trial requires at least 70% forward input, drive load above 90%, absolute cut force above 143,500 and speed from zero to below 0.70 m/s (2.52 km/h) for 0.20 seconds. The offset grows at 60 mm/s and recedes at 25 mm/s when the load eases. The cut threshold assumes the same units as the rated rimpull. That assumption still needs a live check.

If the game records script output, search the latest local run log for `PS14-load`. A ready line confirms arming. Samples appear about once a second and at the first relief event. Compare a light pass with a hard pass. `rise_mm` is the requested offset, not measured bowl movement. An off line gives the cancellation reason. Keep the full log local.
