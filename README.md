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

The verification command rebuilds the releases, unpacks each ZIP into a temporary directory, checks the models and configuration, and runs offline controller simulations. Set `LUA` to a specific interpreter if needed. In-game physics, save loading and terrain readings still need testing on the Mac.

## What to install

| ZIP in `dist/` | Contents |
| --- | --- |
| Prairie-Line-G14-v3-Mac | Articulated grader with independent blade ends, bank, drawbar swing, slide, circle rotation, pitch, float and grade lock |
| Prairie-PS14-v11-Mac | Scraper with [hydraulic bail](docs/PS14-push-pull.md), native grade hold and manual ejector |
| Prairie-PS14-v11-Fill-Test-Mac | Alternative PS14 with [experimental auto-eject](docs/PS14-v11-Fill-Test.md) |
| Dirt-Town-Road-Kit | Offline road planner and two gauges |
| Shift-Change-Mac | Seven portable signs in three packs |

Quit Dirt Town, back up your profile, and move previous copies of the same mods outside the active Mods folder. Extract the ZIPs you want and copy their `sc_*` folders into the directory shown on the game's Mods page. Each folder should have a `mod.toml` directly inside. Install only one PS14 variant. Keep this Git checkout separate from the live Mods folder. Buy the vehicles at the trailer in-game.

### PS14 v11

The new bail starts raised. Hold **J** to lower or **K** to raise. It uses the existing pump. Open the [scraper viewer](docs/PS14-Viewer.html) locally and choose **Push-pull** to see the two machines meet. [Pairing and upgrade notes](docs/PS14-push-pull.md) cover the experimental catch and chain alternative. Back up before testing a save from an earlier version.

## Working between Mac and cloud

Open the clone as a local Codex project on the Mac. In Codex cloud, select `brentyates/dirt-town-mods` for the environment. The repository is public. To push changes, the GitHub integration needs write access. A cloud session only sees the files in its checkout plus changes it makes. A local session can use logs you explicitly give it access to. The Git repo carries project context through [AGENTS.md](AGENTS.md) and the notes below. It does not synchronize chat transcripts or game data.

Start a branch from current main for each change. To switch machines mid-task, commit and push that branch before switching. Use separate branches for concurrent work. A convenient local example follows.

```sh
git switch main
git pull --ff-only
git switch -c fix/grading
# Edit source, then rebuild and run the offline tests.
python3 verify.py
git status --short
git add src/grade_core.luau
git commit -m "Refine grade tracking on both vehicles"
git push -u origin HEAD
```

On the other machine run `git fetch origin` and `git switch fix/grading` to pick up a new branch. If it already exists locally, switch to it and run `git pull --ff-only`. Review and merge through a pull request. Pull main on your Mac and rebuild before testing in game. Report issues with a short description and a redacted test case. Keep raw logs, saves, credentials, account IDs and personal file paths off GitHub. Check `git diff --cached` before committing.

## Source map

- `src/grade_core.luau` holds the shared grade controller. The build adds the appropriate vehicle script to make each mod self-contained. The optional fill script is included only in the experimental ZIP.
- `src/sc_g14` and `src/sc_prairie` contain configuration, rigs, model files and thumbnails. Do not install these partial source folders directly.
- `models/` contains the original Blender generators. [Model instructions](models/README.md) explain how to rebuild the meshes.
- `extras/` contains the road kit, signs and their original instructions.
- `tests/` contains simulations and older controller snapshots used for comparison.
- [Engineering notes](docs/engineering.md) · [Published grader comparison](docs/G14-Source-Review.md) · [G14 controls](docs/G14-Field-Card.pdf)
- Open the [grader](docs/G14-Viewer.html) and [scraper](docs/PS14-Viewer.html) HTML files locally for interactive model previews. These are visual snapshots of the geometry.
