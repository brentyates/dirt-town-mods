# Prairie Cut PS14 v16 · Automatic spreading

**Select a grade, press the grade hold key (normally `/`) and drive.** One [AUTO engagement](PS14-loading.md) handles repeated cuts and fills. The apron can start closed. There is no minimum or maximum forward speed for spreading.

## What to expect

- Over a hollow at least 7 cm deep for 0.12 seconds, the apron starts opening. Feed can start at 30° and continues until the deficit falls below 3.5 cm. The knife can be below target while still clear of the dirt.
- Heavy cutting, a knife estimated more than 8 cm into the ground or active stall relief pauses feed. Light contact over a hollow is fine. Only ground at least 4.5 cm above target for 0.25 seconds triggers retraction. The apron starts opening after 0.12 seconds on high ground.
- The ejector moves faster as depth and speed increase, up to the normal 0.39 m/s ram rate. It stops extending at 2.46 m and retracts to within 1.5 cm of home. Opening from closed takes about 1.7 seconds to reach the feed angle at full hydraulic rate. At speed the scraper can cross a short hollow before the apron opens.
- Stopping, braking or reversing pauses material handling. Unreliable readings, a gap beyond ±2.5 m or a jump over 15 cm between readings also pause it. A stable patch qualifies again automatically. Manual bowl, apron or ejector input releases AUTO.
- The game provides no verified bowl volume reading. An empty ejector can move and a load can spill through an open apron. A centre reading can miss a rut at one side of the bowl.

## Measurement and diagnostics

On [Mac build 27366926](mac-scripting.md), estimated knife clearance is `bowl:height() + 0.48 * bowl:up().y`. Adding the native `grade:error()` gives the estimated gap between target and terrain. Temporary stall relief and uphill correction never enter this calculation. The horizontal terrain sample remains at the model origin. Its alignment with the working edge needs a field check. A height equal to position Y can indicate unavailable terrain and is rejected, even if the true ground is at exactly zero elevation.

Search a local run log for `PS14-auto`. Positive `gap` means low ground. A question mark means unknown clearance. `action` shows what the controller requested or why it held back. Compare `feed` with actual `stroke` over time. `rise` is the temporary lift for a stall and `lead` is the uphill correction, both in metres. Keep logs and saves local.

## Pending field checks

Compare an empty run with a small load over a broad ridge, hollow and second ridge. Watch the apron open, the ram advance in the hollow and the ejector return on the next ridge. Repeat on a finished climb and descent to check for false feed. The [v16 results](engineering.md#ps14-v16-uphill-tracking-and-spreading) are offline simulations.
