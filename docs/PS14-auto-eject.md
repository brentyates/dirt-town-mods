# Prairie Cut PS14 v17 · Automatic spreading

**Select a grade, press the grade hold key (normally `/`) and drive.** One [AUTO engagement](PS14-loading.md) handles repeated cuts and fills. The apron can start closed. There is no minimum or maximum forward speed for spreading.

## Load first

AUTO starts by returning the plate to within 1.5 cm of home. The return continues across bumps and hollows. It takes about 6.4 seconds from full extension at rated flow. The controller opens the apron as you drive so there is room to collect material. An empty run over a hollow leaves the plate back.

Dirt Town exposes no verified bowl volume sensor. The controller estimates the strip cut from the 3 m mouth width, forward distance and estimated penetration up to 12 cm. It counts travel only with cutting resistance, an apron at least 20° open, the ejector home and the ground close to or above grade. It starts spreading after an estimated 0.75 m³. Measured extension uses up the estimate at 3.75 m³ per metre of stroke. Returning the plate never adds material.

**Leave AUTO engaged between the cut and the fill.** A fresh engagement starts with an empty estimate. It cannot detect a load picked up manually. Spillage, loose sand and partial-width cuts can make the estimate optimistic.

## What to expect

- With a load, a hollow at least 7 cm deep for 0.12 seconds requests an open apron. Feed can start at 30° and continues until the deficit falls below 3.5 cm. The knife can be below target while still clear of the dirt.
- Heavy cutting, a knife estimated more than 8 cm into the ground or active stall relief pauses feed. Light contact over a hollow is fine. After 0.25 seconds outside a hollow or under sustained resistance, the plate returns fully. Exhausting the estimate triggers a return even in a long hollow.
- The ejector moves faster as depth and speed increase, up to the normal 0.39 m/s ram rate. It stops extending at 2.46 m and retracts to within 1.5 cm of home. Opening from closed takes about 1.7 seconds to reach the feed angle at full hydraulic rate. At speed the scraper can cross a short hollow before the apron opens.
- Braking or reversing pauses material handling. At a standstill the plate can retract, but cannot spread. Unreliable terrain, a gap beyond ±2.5 m or a jump over 15 cm between readings suspends spreading. A stable patch qualifies again automatically. Manual bowl, apron or ejector input releases AUTO.
- A centre reading can miss a rut at one side of the bowl.

## Measurement and diagnostics

On [Mac build 27366926](mac-scripting.md), estimated knife clearance is `bowl:height() + 0.48 * bowl:up().y`. Adding the native `grade:error()` gives the estimated gap between target and terrain. Temporary stall relief and uphill correction never enter this calculation. The horizontal terrain sample remains at the model origin. Its alignment with the working edge needs a field check. A height equal to position Y can indicate unavailable terrain and is rejected, even if the true ground is at exactly zero elevation.

Search a local run log for `PS14-auto`. Positive `gap` means low ground. A question mark means unknown clearance. `action` shows what the controller requested or why it held back. `est_m3` is the estimated remaining load. Compare `feed` with actual `stroke` over time. `rise` is the temporary lift for a stall and `lead` is the uphill correction, both in metres. Keep logs and saves local.

## Field checks

Start fully extended over a hollow, then drive over a broad ridge, hollow and second ridge without disengaging AUTO. Watch the apron open, the ram advance in the hollow and the ejector return on the next ridge. Repeat on a finished climb and descent to check for false feed. On [Valley with v17](engineering.md#valley-road-drive-with-ps14-v17), short strokes fell well short of the load and the estimate dropped while parked. Manual extension discharged the load.
