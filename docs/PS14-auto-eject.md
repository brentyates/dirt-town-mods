# Prairie Cut PS14 v15 · Automatic spreading

[Cut and fill](PS14-loading.md) uses a single AUTO engagement. As you drive, the PS14 estimates missing depth from the bowl's ground clearance and the native grade error. It can start over a hollow with the apron closed. No stationary calibration or separate eject command is required.

## What to expect

- A hollow at least 7 cm deep for 0.14 seconds starts an opening request. Feed requires an apron angle of at least 30°, knife error within 3.5 cm, no remaining stall relief and effectively zero cutting force. Once feeding, the ram stops below a 3.5 cm deficit.
- A high spot of at least 3.5 cm or absolute cutting force of at least 1,000 for 0.12 seconds opens the apron and retracts the ejector. These delays keep short bumps from reversing the ram.
- The ram extends at up to 35% of normal speed and stops requesting extension at 2.46 m. It retracts at normal speed until within 1.5 cm of home. The game controls movement and material flow. Opening from closed takes about 1.7 seconds to reach the feed angle at full hydraulic rate. Slow down for short hollows.
- Automatic handling pauses outside 0.12–5.5 m/s forward travel, on braking, reverse, unusable readings, a gap beyond ±45 cm or a jump greater than 15 cm between readings. A stable patch can qualify again automatically. Manual bowl, apron or ejector input releases AUTO.
- The game provides no verified bowl volume reading. An empty ejector can move and a load can spill through an open apron. A centre reading can miss a rut at one side of the bowl.

## Measurement and diagnostics

On [Mac build 27366926](mac-scripting.md), estimated missing depth is `bowl:height() + 0.48 * bowl:up().y + grade:error()`. This rotates the knife's vertical offset with the bowl. It uses the original target, excluding temporary cut relief. The horizontal terrain sample remains at the model origin. A height equal to position Y can indicate unavailable terrain and is rejected, even if the true ground is at exactly zero elevation.

Search a local run log for `PS14-auto`. Positive `gap` means low ground. A question mark means unknown clearance. The trace also reports forward speed, cutting force, requested relief, grade error, apron angle, ejector stroke and feed demand. Keep logs and saves local.

## Pending field checks

On a disposable site, compare an empty run with a small load over a broad ridge, hollow and second ridge. Check that the apron opens before feed, the ram stops on grade, and it retracts on the next ridge. Test braking and resuming, then manual takeover. Repeat on a finished climb and descent to check for false feed. The v15 results so far are [offline simulations](engineering.md#ps14-v15-automatic-cut-and-fill).
