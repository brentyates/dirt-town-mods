# Geometry

Builds use the checked-in meshes. To edit the models, use Blender 4.3.2 and DejaVu Sans Condensed Bold and Bold Oblique. Set `DEJAVU_DIR` to the directory containing `DejaVuSansCondensed-Bold.ttf` and `DejaVuSansCondensed-BoldOblique.ttf`. The default is the Linux DejaVu font directory. On a Mac the Blender executable is normally `/Applications/Blender.app/Contents/MacOS/Blender`.

Run these commands from the checkout root. Use a fresh background Blender process for each script. The scripts initialize an empty scene.

```sh
blender -b -t 4 --python-exit-code 1 -P models/grader.py
blender -b -t 4 --python-exit-code 1 -P models/scraper.py
blender -b -t 4 --python-exit-code 1 -P models/gauges.py
blender -b -t 4 --python-exit-code 1 -P models/signs.py
```

The generators write to `build/models`. Compare the output before promoting a mesh. For example, `cmp build/models/line.mesh src/sc_g14/line.mesh` will be silent if the files match. Copy a changed line.mesh or prairie.mesh into its matching src folder only after review. Check attachment geometry against extras/RoadKit and extras/ShiftChange. Run `python3 verify.py` after updating tracked files. The interactive viewers and thumbnails are separate snapshots.
