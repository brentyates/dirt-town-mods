# Geometry

Builds use the checked-in meshes. To edit the grader and scraper, use Blender 4.3.2 and DejaVu Sans Condensed Bold and Bold Oblique. Set `DEJAVU_DIR` to the directory containing `DejaVuSansCondensed-Bold.ttf` and `DejaVuSansCondensed-BoldOblique.ttf`. The default is the Linux DejaVu font directory. On a Mac the Blender executable is normally `/Applications/Blender.app/Contents/MacOS/Blender`.

Run these commands from the checkout root. Use a fresh background Blender process for each script. The scripts initialize an empty scene.

```sh
blender -b -t 4 --python-exit-code 1 -P models/grader.py
blender -b -t 4 --python-exit-code 1 -P models/scraper.py
```

The generators write to `build/models`. Compare the output before promoting a mesh. For example, `cmp build/models/line.mesh src/sc_g14/line.mesh` will be silent if the files match. Copy a changed line.mesh or prairie.mesh into its matching src folder only after review. Run `python3 verify.py` after updating tracked files. The interactive viewers and thumbnails are separate snapshots.

## M800 forestry mulcher

The M800 was generated with Blender 5.2.1. Run from the checkout root.

```sh
blender -b -t 6 --python-exit-code 1 -P models/mulcher.py
```

Review the outputs in `build/models`. Promote `breaker.mesh`, `track_rig.toml` and `sc_breaker800.jpg` together to `src/sc_m800`. Copy the larger render `M800.jpg` to `docs`. Run `python3 verify.py` to check the packaged geometry and controller.
