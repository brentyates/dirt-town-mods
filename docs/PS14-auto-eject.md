# Prairie Cut PS14 v14 · Auto-eject on Mac

The PS14 includes both manual and automatic ejection. Auto-eject checks the ground reading at the start of a pass. On [Flower Hill](engineering.md#ps14-v14-on-flower-hill) the ram advanced about 4 cm automatically with soil aboard. Sustained spreading and finished slopes still need field tests. It works through the existing ejector ram and never creates fill material. The operator controls the apron. One centre sample cannot detect every rut or the amount of material in the bowl. An empty ejector can still move. A partly open bowl can spill even with the ejector stopped.

## Install on a test site

1. Quit Dirt Town. Back up your profile. Move the previous `sc_prairie` folder outside the active mods folder. Keep it for rollback.
2. Unzip the v14 archive and put its `sc_prairie` folder in the same place. Check that `mods/sc_prairie/mod.toml` is present, with no extra folder around it. Look for **Prairie Cut - PS14 v14** on the Mods page. Use a separate solo site. No extra mod or loader is needed to try this.
3. Choose a level stick group with zero offset on ground already at the target. Plan a straight pass from that patch across a broad, gently edged hollow about 10–12 cm deep and back onto finished ground. A sharp step above 15 cm can trip the sensor check. Start with the bowl empty so you can watch the ejector without dropping a load.

Leave the bail raised and run this test solo. Test two-machine contact separately.

## One pass

Start AUTO while stopped. With the apron open and ejector back, driving forward when you engage AUTO can instead arm [intelligent loading](PS14-loading.md). The two assists cannot run on the same pass.

1. Leave AUTO off. On the flat patch or above a shallow hollow, stop and hold the brake. Retract the ejector fully with **Z**, open the apron fully with **E**, then let go of both keys. Raise the knife roughly 20–30 cm above grade.
2. Start **AUTO** with the game's normal grade control. Stay stopped for about four seconds while the knife settles. The test uses this motion to check the sensor. Where the game allows script notices, look for **Auto eject ready**. The script also tries to print its result to the game log.
3. Release the brake and creep forward at about **3 km/h**. Leave the apron open. The ejector should stay back on the finished patch, advance in the hollow and stop advancing as the ground returns to grade. It stays where it stopped. Use **Z** for manual retraction. After a good empty run, repeat with a small load.
4. Braking pauses feed. Manual ejection, closing the apron, backing up, leaving the seat, exceeding 5.76 km/h or a large error cancels the attempt. Manual lift drops AUTO. To retry, turn AUTO off and repeat from the flat patch. For ordinary grade hold, engage AUTO with the apron closed.

## If it stays manual

After a test, quit and use Finder's **Shift-Command-G** to open `~/Library/Application Support/Dirt Town/`. Check the active profile's `log` folder for the latest `run.*.log` if present. Search for **PS14-fill**. When reporting a problem, share only the relevant lines after removing usernames, account IDs and personal paths. Keep the full log and saves private. Some builds may omit script prints.

| Log message | Interpretation |
| --- | --- |
| start / settled | Estimated knife Y, clearance and signed grade error on Mac at the two points. |
| ready elevation / ready clearance | The samples fit one of the two expected height conventions. |
| feeding gap | The script requested ram motion. The number is estimated missing depth in metres. |
| manual only / no numeric body height | A query was missing or returned an unexpected value. Keep the exact message. |
| height convention or reference patch uncertain | The two samples failed the flat-ground check. Confirm that the reference patch is at the selected grade. |
| unreliable edge or terrain motion | The sampled ground shifted too far, the knife moved too little or the motion disagreed with grade. Reposition and retry. |
| height jump | A reading changed too fast or exceeded the test range. |

For manual ejection, use **X** to extend or **Z** to retract. Either input cancels automatic ejection for the current pass.

## Evidence and limits

On [Mac build 27366926](mac-scripting.md) the script adds `0.48 × up.y` to the bowl frame height and clearance to estimate the knife centre. The terrain query still uses the body position. The signed grade error plus corrected clearance estimates the depth to fill, including a hollow already under the bowl when AUTO starts. Expect `ready clearance` on a flat reference patch. If the game reports elevation instead, record the start and settled values and check the game build before trying a loaded pass. The shape's lowest corner can move relative to the bowl origin as the machine pitches.

The [mod loader's terrain documentation](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/LUAU.md#the-terrain-table) describes the game's own body height query separately from the loader's wider terrain API. It doesn't establish the sample location or return convention for a Mac step script. The [community scraper](https://github.com/testfax/DirtTownCurrentMods/blob/master/Mods/scraper_627f/scraper_627f.luau) uses the grade error for bowl lift. The PS14 checks whether the extra body reading agrees with movement of the cutting edge. Successful calibration still doesn't guarantee the reading is directly under the lip on a slope.

Auto-eject requests at most 35% of normal ejector speed. It starts after at least 0.14 seconds with 7 cm of estimated missing depth and stops below 3.5 cm. The feed estimate assumes a 1.25 m effective load height. The game determines actual material flow and settling.
