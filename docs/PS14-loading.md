# PS14 v14 · Intelligent loading

The scraper can ease the bowl upward briefly when a heavy cut slows it down. It returns toward the grade you selected as the resistance falls. The valve uses the existing pump. The operator still controls travel, the apron and the ejector.

**Mac field result, 15 December 2026.** On [Flower Hill](engineering.md#ps14-v14-on-flower-hill) the PS14 eased a heavy cut and recovered from 0.09 to 1.75 m/s. Keep forward pressed through engagement. If the knife stays buried, lift manually and take a shallower bite.

## First pass

Use a fresh single-player site and a new PS14. Choose a straight approach on firm ground and a shallow bank where the selected grade will take a bite. Leave the bail raised for this test.

1. Set the grade with the game's normal sticks. Keep AUTO off.
2. Retract the ejector completely and open the apron fully. Release both controls. With default bindings, retract with **Z** and open with **E**. Check the control labels if you have remapped the scraper.
3. Release the brake and drive forward at about 3 km/h. While still pressing forward, engage AUTO. Look for **Load assist ready**.
4. Keep driving into the cut. If cutting resistance stays high as the scraper slows, look for **Easing cut** on the first lift. The controller aims up to 6 cm above the pinned edge, or 15 cm during a prolonged stall. A light pass should produce no lift.
5. Lift the bowl manually to take over. For a finishing pass, engage AUTO with the apron closed. The earlier pass may have left a high spot where the controller eased the cut.

| When you engage AUTO | What to expect |
| --- | --- |
| Moving forward with forward input, apron open, ejector back | Load assist. The automatic ejector remains disarmed. |
| Stopped with the apron open, ejector back and knife 20–30 cm high | [Auto-eject calibration](PS14-auto-eject.md). Loading remains disarmed. |
| Apron closed | Ordinary grade hold. You can open the apron afterward for a fixed-depth comparison. |

Brake input, reverse, closing the apron, manual ejection, leaving the seat, engine shutdown or unusable readings cancel loading for that pass. If AUTO remains engaged it returns to ordinary grade hold. Manual lift releases AUTO. To retry, switch AUTO off and repeat the rolling start.

## If the scraper bogs down

The rolling start needs at least 0.12 m/s, an apron angle of 30° or more and no more than 12 cm of ejector extension. Relief requires at least 70% forward input, absolute cut force above 143,500 and speed below 0.70 m/s for 0.20 seconds. Drive load is logged for diagnosis. A reverse command cancels immediately. Under forward power the scraper can rock back briefly. Rollback faster than 0.08 m/s for 0.15 seconds, or reaching 0.20 m/s backward, cancels the pass.

When the edge pins, the controller accounts for up to 55 cm of height already separating it from the target. It adds relief at 14 cm/s, normally capped at 6 cm above that reference. After 0.8 seconds of resistance at speeds below 0.70 m/s, the limit increases to 15 cm while speed is below 0.20 m/s. After recovery, it holds the offset for 0.35 seconds and reduces it by 5.5 cm/s. The game still sets actual hydraulic speed.

If the game records script output, search the latest local run log for `PS14-load`. A ready line confirms arming. Samples appear about once a second and at the first relief event. Compare a light pass with a hard pass. `rise_mm` is the requested total offset. `edge_above_mm` measures the edge relative to the original target. An off line gives the cancellation reason. Keep the full log local.
