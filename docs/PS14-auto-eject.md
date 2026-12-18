# Prairie Cut PS14 v25 · Automatic spreading

**Select a grade, press the grade hold key (normally `/`) and drive.** One [AUTO engagement](PS14-loading.md) handles repeated cuts and fills. The apron can start closed. There is no minimum or maximum forward speed for spreading.

## Load first

AUTO starts by returning the plate to within 1.5 cm of home. The return continues across bumps and hollows. It takes about 6.4 seconds from full extension at rated flow. The controller opens the apron as you drive so there is room to collect material. An empty run over a hollow leaves the plate back.

Dirt Town exposes no verified bowl volume sensor. AUTO looks for at least 0.45 seconds of cutting and an estimated 0.18 m³ swept by the knife. It counts forward movement above 0.05 m/s with resistance near the ground, the apron at least 20° open and the plate home. A little force-based allowance covers the freshly shaved surface. Vibration, pauses and partial strokes no longer spend the estimate.

**Leave AUTO engaged between the cut and the fill.** A fresh engagement assumes the bowl is empty. It cannot recognize dirt loaded manually or before engaging AUTO. Loose sand, spillage, resistance from an obstruction and partial-width cuts can fool the estimate.

The [loading paddle](PS14-loading.md#loading-paddle) lifts and parks as the scraper switches to spreading. The same clearance check applies to automatic and manual extension. A blocked paddle can delay delivery.

## What to expect

- With a load, a hollow at least 7 cm deep needs 0.085–0.12 seconds of confirmation, depending on speed. A second measured hollow close ahead shortens that to 0.04–0.065 seconds if neither shoulder is in contact. At 3 m/s or faster, a loaded scraper keeps the apron around 31–33° across long level patches. Below 2.6 m/s it can close again. A predicted depression can open the apron early. Feed can start at 30° and continues until the deficit falls below 3.5 cm. The knife can be below target while still clear of the dirt.
- Heavy cutting, a knife more than 8 cm into the ground or active stall relief pauses feed. The plate retracts after a quarter second on high ground or under resistance. With a confirmed load, a second clear hollow can interrupt that return. A full push or fresh engagement still requires the plate to come all the way home. A brief neutral patch stops feed but preserves plate position for up to 1.25 seconds.
- The first 1.5 m of travel takes up space behind a partial load at up to the stock 0.39 m/s. After that, depth and speed set the flow. A nearby forecast can adjust the deficit to between 50% and 125% of the current measurement. Ground contact near a loaded end can interrupt spreading. At 2.46 m the plate returns home and a new cut is required. The initial travel alone takes about four seconds, plus about 1.7 seconds to reach the feed angle if the apron starts shut. A fast pass can still miss a short hollow.
- Braking or reversing pauses material handling. At a standstill the plate can retract, but cannot spread. Unreliable terrain, a gap beyond ±2.5 m or a jump over 15 cm between readings suspends spreading. After 0.75 seconds of uninterrupted suspension or standstill with brakes released, a partly extended plate retracts. AUTO remembers a confirmed cut and can resume on a stable hollow. Manual bowl lift, bank, apron or ejector input releases AUTO.
- A centre reading can miss a rut at one side of the bowl. A loaded tip is detectable only when the game reports a ground contact there.

## Measurement and diagnostics

The [fleet plugin](mac-scripting.md#fleet-plugin-on-apple-silicon) provides all nine measurements together. AUTO takes the median of the left, centre and right design gaps. A buried shoulder can veto feed. After take-up the trailing row can reduce flow where the last metre is already high or increase it modestly when a deficit remains. The game still exposes no verified amount of material retained in the bowl. Look for `grid=9` in the local AUTO trace.

**Fallback.** On [Mac build 27366926](mac-scripting.md), the vertical clearance estimate starts at `bowl:height() + 0.48 * bowl:up().y`. The script uses the estimated grade slope to account for the horizontal separation of the origin and the knife. It adds the corrected centre error to estimate the gap. End protection, stall relief and trunnion lead are excluded. The actual soil slope can differ from the survey. A reading equal to position Y is rejected because it can indicate missing terrain, even at a true elevation of zero.

Search a local run log for `PS14-auto`. Positive `gap` means low ground. Compare `native` with the corrected centre error `err` and learned `slope`. A question mark means the corresponding reading is unavailable. Check `loaded`, `action`, requested `feed` and actual `stroke` together. The trace distinguishes initial travel (`takeup`) from metered flow (`fill`). The temporary stall lift is `rise` in metres. The sampled flags `loss` and `strain` show speed collapse and drivetrain strain. Brief events can fall between reports. Keep logs and saves local.

## Field checks

Start fully extended over a hollow, then drive over a broad ridge, hollow and second ridge without disengaging AUTO. Watch the apron open, the ram advance in the hollow and the ejector return on the next ridge. Repeat on a finished climb and descent to check for false feed. On [Valley with v17](engineering.md#valley-road-drive-with-ps14-v17), short strokes fell well short of the load and the estimate dropped while parked. Manual extension discharged the load.
