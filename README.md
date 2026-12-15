# Dirt Town mods

Unofficial construction mods for the Steam edition of Dirt Town on Mac. The focus is believable machinery, readable controls and the game's existing difficulty.

![Prairie Line G14 grader](docs/G14.jpg)
![Prairie Cut PS14 scraper](docs/PS14.jpg)

## From a fresh clone

Use Python 3.11 or newer. Packaging uses only the Python standard library. The controller tests also use Lua 5.3 or 5.4, or texlua. On a Mac with Homebrew you can install Python and Lua with `brew install python lua`. In a Linux cloud environment, install Python 3.11+ and Lua 5.4.

```sh
git clone https://github.com/brentyates/dirt-town-mods.git
cd dirt-town-mods
python3 build.py
python3 verify.py
```

The verification command rebuilds the releases, unpacks each ZIP into a temporary directory, checks the models and configuration, and runs offline controller simulations. Set `LUA` to a specific interpreter if needed. The [Flower Hill test](docs/engineering.md#flower-hill-drive-on-mac) covered PS14 driving, grade control, loading and discharge. The G14 still needs a drive.

## What to install

| ZIP in `dist/` | Contents |
| --- | --- |
| Prairie-Line-G14-v3-Mac | Articulated grader with independent blade ends, bank, drawbar swing, slide, circle rotation, pitch, float and grade lock |
| Prairie-PS14-v14-Mac | Scraper with [intelligent loading](docs/PS14-loading.md), [hydraulic bail](docs/PS14-push-pull.md), native grade hold, manual ejector and [auto-eject](docs/PS14-auto-eject.md) |

Quit Dirt Town, back up your profile, and move previous copies of the same mods outside the active Mods folder. Extract the ZIPs you want and copy their `sc_*` folders into the directory shown on the game's Mods page. Each folder should have a `mod.toml` directly inside. Keep this Git checkout separate from the live Mods folder. Buy the vehicles at the trailer in-game.

### PS14 v14

To try [intelligent loading](docs/PS14-loading.md), fully open the apron, retract the ejector, drive forward and engage AUTO while rolling. Look for **Load assist ready**. If the knife pins, **Easing cut** signals a temporary lift. [Flower Hill tests](docs/engineering.md#ps14-v14-on-flower-hill) confirmed lift and recovery, plus short automatic ejector strokes with material aboard. Lift manually if the scraper stays stuck. Start AUTO with the apron closed for a finishing pass. Use the stopped, raised-edge start for [auto-eject](docs/PS14-auto-eject.md). Manual bowl lift releases AUTO.

The bail starts raised. For manual ejection, use **X** to extend and **Z** to retract. Engage AUTO with the apron closed to grade without automatic ejection. Hold **J** to lower or **K** to raise. It uses the existing pump. Open the [scraper viewer](docs/PS14-Viewer.html) locally and choose **Push-pull** to see the two machines meet. [Pairing and upgrade notes](docs/PS14-push-pull.md) cover the rear catch and chain alternative. Back up before testing a save from an earlier version.

## Working between Mac and cloud

Open the clone as a local Codex project on the Mac. In Codex cloud, select `brentyates/dirt-town-mods` for the environment. The repository is public. To push changes, the GitHub integration needs write access. A cloud session only sees the files in its checkout plus changes it makes. A local session can use logs you explicitly give it access to. The Git repo carries project context through [AGENTS.md](AGENTS.md) and the notes below. It does not synchronize chat transcripts or game data.

Work directly on `main`. Before switching machines, commit and push your work. On the other machine, pull before editing. Keep a single build of each vehicle, including features awaiting in-game verification.

```sh
git switch main
git pull --ff-only
# Edit source, then run the checks.
python3 verify.py
git status --short
git add src/grade_core.luau
git diff --cached
git commit -m "Refine grade tracking on both vehicles"
git push origin main
```

For rollback, use `git log --oneline` to identify the change, then use `git revert <commit>` to record a reversal that preserves history. Rebuild and verify before pushing. If the two checkouts diverge, reconcile the changes before pushing. Avoid force pushes.

Report issues with a short description and a redacted test case. Keep raw logs, saves, credentials, account IDs and personal file paths off GitHub. Check `git diff --cached` before committing.

## Source map

- `src/grade_core.luau` holds the shared grade controller. The build adds the appropriate vehicle script to make each mod self-contained. The PS14 combines loading in `src/scraper.luau` and calibrated automatic ejection in `src/fill.luau`.
- `src/sc_g14` and `src/sc_prairie` contain configuration, rigs, model files and thumbnails. Do not install these partial source folders directly.
- `models/` contains the original Blender generators. [Model instructions](models/README.md) explain how to rebuild the meshes.
- `tests/` contains simulations and older controller snapshots used for comparison.
- [Mac scripting API and first live checks](docs/mac-scripting.md) · [Engineering notes](docs/engineering.md) · [Published grader comparison](docs/G14-Source-Review.md) · [G14 controls](docs/G14-Field-Card.pdf)
- Open the [grader](docs/G14-Viewer.html) and [scraper](docs/PS14-Viewer.html) HTML files locally for interactive model previews. These are visual snapshots of the geometry.
