# Geometry

The D9, G14, PS14, T320, M800, R30, B410, C600 and B16 use checked-in meshes. The grader used Blender 4.3.2 and the v25 scraper was rebuilt with Blender 5.2.1. Both use DejaVu Sans Condensed Bold and Bold Oblique. Set `DEJAVU_DIR` to the directory containing `DejaVuSansCondensed-Bold.ttf` and `DejaVuSansCondensed-BoldOblique.ttf`. The default is the Linux DejaVu font directory. On a Mac the Blender executable is normally `/Applications/Blender.app/Contents/MacOS/Blender`.

Run these commands from the checkout root. Use a fresh background Blender process for each script. The scripts initialize an empty scene.

```sh
blender -b -t 4 --python-exit-code 1 -P models/grader.py
blender -b -t 4 --python-exit-code 1 -P models/scraper.py
```

The generators write to `build/models`. Compare the output before promoting a mesh. For example, `cmp build/models/line.mesh src/sc_g14/line.mesh` will be silent if the files match. Copy a changed line.mesh or prairie.mesh into its matching src folder only after review. Run `python3 verify.py` after updating tracked files. The interactive viewers and thumbnails are separate snapshots.

The PS14 v25 mesh has 37 parts. The bank cylinders join the bowl to the rear axle carrier. The paddle cylinders use the carriage frame and attach to the flight. Keep the rails aligned with the haul axis when changing its rise. The [mechanical checks](../tests/bail.py) verify the pinned parts and swept collision shapes.

## Prairie Channel T320

Run `blender -b -t 5 --python-exit-code 1 -P models/trencher.py` from the checkout root. Review the complete tail, shoe and discharge pan in the preview. Move `t320.mesh`, `t320_rig.toml` and `sc_t320.jpg` together from `build/models` to `src/sc_t320` and copy `T320.jpg` into `docs`. The first 12 parts follow the vehicle frames in neutral pose. The four rakes have separate moving bodies. The guide chains and outside picks are fixed to the tilting bar. The model uses the D9 track direction convention.

## Prairie D9

Run `blender -b -t 6 --python-exit-code 1 -P models/d9.py` from the repository root with Blender 5.2.1. Check both camera angles. Promote `d9.mesh`, `d9_rig.toml` and `sc_d9.jpg` from `build/models` to `src/sc_d9` together. Copy `D9.jpg` and `D9-rear.jpg` into `docs`. The three external tangents in the track path connect the front idler, rear idler and high sprocket. Keep the first three parts in body order (tractor, push frame, blade) so the pin frames agree with the model. The rear counterweight and hitch belong to the tractor. Run `python3 verify.py` after promotion.

## M800 forestry mulcher

The M800 was generated with Blender 5.2.1. Run from the checkout root.

```sh
blender -b -t 6 --python-exit-code 1 -P models/mulcher.py
```

Review the outputs in `build/models`. Promote `breaker.mesh`, `track_rig.toml` and `sc_breaker800.jpg` together to `src/sc_m800`. Copy the larger render `M800.jpg` to `docs`. Run `python3 verify.py` to check the packaged geometry and controller.

## Rockhound R30

Run `blender -b -t 6 --python-exit-code 1 -P models/picker.py` from the checkout root. The script reads part origins and track dimensions from `src/sc_r30/r30.toml`. Promote `r30.mesh`, `r30_rig.toml` and `sc_r30.jpg` together from `build/models` to `src/sc_r30` and copy `R30.jpg`, `R30-rear.jpg` and `R30-open.jpg` into `docs`. The first five parts follow the vehicle frames. The counterweight is fixed to the carrier. `docs/R30-loaded.jpg` shows the earlier model in a simulated pass.

## PistenBully 600 Select

The model comes from a private 1:7 simulator export. Keep the source geometry, converted assets, renders and ZIP local and off the Workshop. The build expects `rig.json` and 40 GLBs under `~/projects/pistenbully/sim/assets/models`. Set `PB600_MODELS` to the directory containing those files to use another location.

Run `python3 verify.py` from the checkout root to build and check all available vehicles. The packager invokes Blender when the model needs rebuilding. It checks `BLENDER`, then the executable search path, then the standard Mac application path. The converter uses Blender's Python and NumPy. The local build used Blender 5.2.1.

To force a new conversion, run `blender -b -t 6 --python-exit-code 1 -P models/pb600.py` and then `python3 verify.py`. The converter writes `pb600.mesh`, `snowcat_rig.toml`, `sc_pb600.jpg` and local previews (`PB600.jpg`, `PB600-rear.jpg` and `PB600-transport.jpg`) under the ignored `build/models` directory. The three package assets can be reused without the original export. With neither the export nor cached assets, verification still exercises the PB600 controller and builds the other vehicles.

## Prairie Iron

Run `blender -b -t 6 --python-exit-code 1 -P models/iron.py` from the repository root. Inspect `C600.jpg`, `B16.jpg`, `C600-fifth-wheel.jpg`, `B16-kingpin.jpg` and the coupled `Iron.jpg` in `build/models`. Promote both meshes, both rig TOMLs and the two `sc_*.jpg` station cards to `src/sc_iron` together. Copy `Iron.jpg` and both hitch detail views to `docs`. The C600 has one rigid frame and six wheels. The B16 has four frames (chassis, bin, sector and landing gear) and four wheels. Both rigs list the right wheel first. Model the trailer around the hopper and use the generator’s 3.49 m translation to put the simulation origin below the tandem. The preview aligns the kingpin with the fixed plate at 1.65 m. Keep the live gate sweep clear of both the throat and the landing shoes.

## Prairie Dig B410

Run `blender -b -t 3 --python-exit-code 1 -P models/backhoe.py` from the repository root. Copy `b410.mesh`, `backhoe_rig.toml` and `sc_b410.jpg` from `build/models` to `src/sc_b410`. Promote `B410.jpg` and `B410-dig.jpg` to `docs`. The generator uses parked body origins from the vehicle definition. Inspect both poses after changing any of the eight frames or nine cylinder pairs.
