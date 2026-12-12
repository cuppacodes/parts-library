# BF PD130

A procedural, game-budget Blender model of a 1.9 litre pumpe-düse (PD) turbo-diesel four, 130 PS (EA188 "PD130"
layout), with its 5-speed transaxle. Built entirely by Python (bpy + bmesh), no bought or downloaded meshes.
No maker badges or lettering. Made for the BF Kaddi van (private repo `cuppacodes/bfkaddi`, which pulls this in as a
git submodule), but it stands on its own.

## Use

```
blender -b --python tools/build.py -- out/pd130.blend        # build, self-check (envelope, normals, budget), save
blender -b --python tools/preview.py -- out/previews          # six Cycles renders; add view names for close_* extras
```

From another Blender script:

```python
import sys; sys.path.insert(0, "<path to this repo>")
import pd130
objs = pd130.build(mats={"cast": m1, "alu": m2, ...})   # any key left out gets a plain preview material
```

## Frame (engine-local, metres, true scale)

- Origin on the crankshaft axis, half way along the block (between the flywheel flange and the belt-end face).
- **+X** toward the timing-belt end; the gearbox is at **-X**.
- **+Y** toward the intake side (front of a car with the engine transverse); turbo and exhaust are at **-Y**.
- **+Z** up, cylinders vertical (the car tilts it if it wants).

## Layout

Block 0.40 x 0.25, deck at z 0.22, head to z 0.35, domed top cover over the whole head (x -0.235..0.255). Intake, EGR/flap
housing, injector loom and dipstick at the front (+Y). Manifold, heat shield, turbo and downpipe at the back (-Y), turbo
inlet hose across the rear to the timing end. Belt end (+X): covers, damper, poly-V belt, alternator, AC compressor,
hydraulic mount. Gearbox end (-X): 02J bell, case, diff, starter, selector with two cables, tandem pump, coolant outlet.
The envelope and the battery / air box keep-clear regions are asserted by `tools/build.py`.

## Anchors

`pd130.ANCHORS` (engine-local metres; pipe ends are capped solids, the "faces" column is the open direction):

| name | position | faces |
|---|---|---|
| `ds_left` | (-0.585, -0.19, -0.12) | -X (flange at gearbox end) |
| `ds_right` | (-0.205, -0.19, -0.12) | +X (flange on the other side of the diff) |
| `downpipe_end` | (-0.17, -0.29, -0.15) | -Y and down |
| `ic_out` | (-0.262, 0.215, -0.10) | down (turbo to intercooler) |
| `ic_in` | (-0.205, 0.215, -0.12) | down (intercooler to intake) |
| `air_in` | (0.42, -0.20, 0.22) | +X (turbo inlet hose) |
| `mount_r` | (0.42, 0.0, 0.30) | +X (body-side face of the hydraulic mount) |
| `rad_top` | (-0.265, 0.265, 0.30) | +Y |
| `rad_bottom` | (-0.15, 0.265, 0.06) | +Y |

## Budget and parts

13.7k triangles in 77 objects (limit 16k, asserted). `tools/build.py` prints the per-object table. Objects are named
`pd_*` and grouped by material key, e.g. `pd_block`/`pd_gearbox_bolts`; one module per area:

- `block_head.py`: block, sump + drain plug, head, cam cover, oil filter housing, dipstick
- `cover.py`: top cover (rim, ribs, filler notch, four grommets), oil filler cap and yellow ring
- `intake.py`: manifold, flap/EGR housing + diaphragm, intercooler inlet pipe, EGR pipe, injector loom
- `exhaust_turbo.py`: 4-into-1 manifold, ribbed heat shield, VNT turbo + actuator, downpipe, inlet hose, boost pipe
- `timing.py`: belt covers, damper, pulleys, poly-V belt, alternator, AC compressor, engine mount
- `gearbox.py`: bell, case, diff + flanges, starter, slave cylinder, selector + cables, tandem pump, coolant outlet

Helpers are in `mesh.py` (box, cylinder, lathe, swept tube, extruded profile, loft). Shading is baked: faces smooth,
edges over 40 degrees split, no modifiers, no UVs.

## Material keys

`cast` (iron block), `alu` (cast alloy: head, intake, gearbox, sump), `plastic` (black covers, air ducts),
`rubber` (hoses, mounts, belts), `steel` (bright metal: pipes, clamps, bolts), `heat` (exhaust manifold, turbine,
downpipe), `yellow` (dipstick handle, oil-cap symbol), `white` (none yet, reserved), `red` (none yet, reserved).
