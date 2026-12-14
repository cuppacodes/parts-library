# BF PD130

A procedural, game-budget Blender model of a 1.9 litre pumpe-düse (PD) turbo-diesel four, 130 PS (EA188 "PD130"
layout), with its 5-speed transaxle. Built entirely by Python (bpy + bmesh), no bought or downloaded meshes.
No maker badges or lettering. Made for the BF Kaddi van (private repo `cuppacodes/bfkaddi`, which pulls
`parts-library` in as a git submodule), but it stands on its own.

## Use

From this folder (`engines/pd130`):

```
blender -b --python tools/build.py -- out/pd130.blend        # build, self-check (envelope, normals, budget), save
blender -b --python tools/preview.py -- out/previews          # six views, cover on (<view>.png) and off (<view>_nocover.png); --cover / --nocover for one set, view names for close_* extras
python tools/tile.py out/sheet.png out/previews/*.png         # tile PNGs into a contact sheet
```

From another Blender script:

```python
import sys; sys.path.insert(0, "<parts-library>/engines/pd130")
import pd130
objs = pd130.build(mats={"cast": m1, "alu": m2, ...})   # any key left out gets a plain preview material
```

## Frame (engine-local, metres, true scale)

- Origin on the crankshaft axis, half way along the block (between the flywheel flange and the belt-end face).
- **+X** toward the timing-belt end; the gearbox is at **-X**.
- **+Y** toward the intake side (front of a car with the engine transverse); turbo and exhaust are at **-Y**.
- **+Z** up, cylinders vertical (the car tilts it if it wants).

## Layout

Block 0.40 x 0.25, deck at z 0.22, head to z 0.35, black cam cover on top (ribs, raised panel, loom rail, oil cap).
The Mk4-era top cover `pd_cover` (x -0.235..0.255, y -0.15..0.235, z 0.32..0.445) sits over the whole head and the
intake manifold: slab sides with 30 mm radii, arched top, a filler hole with collar (rear,
gearbox side) and a dipstick hole low in the steep front. **Everything else is complete without it**: the cap,
its neck and the dipstick are separate objects, so a "cover delete" is just hiding/removing every `pd_cover*` object (`pd_cover` and the blank alloy badge plate
`pd_cover_plate`: raised border lip round a lower field, no lettering).
Intake, EGR dome, injector loom rail, glow-plug wires and N75 valve at the front (+Y). Manifold, heat shield, turbo
and downpipe at the back (-Y), turbo inlet hose across the rear to the timing end, breather hose from the cam cover
to the turbo inlet. Belt end (+X): covers, damper, poly-V belt, alternator, AC compressor, hydraulic mount. Gearbox end
(-X): 02J cast case (bellhousing flare with bead, webs and round bolt bosses, grooved parting line with a boss and
bolt at each flange corner, faceted case with ribs, bands and bearing pads, fill/drain plugs on bosses, the diff as a
lobe of the case, ribbed end cover with rim lip), starter, hydraulic clutch slave with boot and line, selector tower
with bracket, two cables and relay lever, reverse-light switch + plug, speed sender + plug, tandem pump, coolant outlet. Rubber hoses (intercooler, turbo inlet, breather, coolant) have shallow moulded rings.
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

About 19.4k triangles in 94 objects (limit 20k; `pd_cover` 1.2k of its own 2.5k limit, both asserted).
`tools/build.py` prints the per-object table. Objects are named `pd_*` and grouped by material key; one module per area:

- `block_head.py`: block, sump + drain plug, head, cam cover + bolts, oil filter housing, dipstick
- `cover.py`: `pd_cover`, `pd_cover_plate` (alloy badge plate), oil filler neck, cap and yellow ring
- `intake.py`: manifold, flap/EGR housing + dome, intercooler inlet hose, EGR pipe, loom rail, glow-plug wires, N75
- `exhaust_turbo.py`: 4-into-1 manifold, ribbed heat shield, VNT turbo + actuator, downpipe, inlet + breather hoses, boost hose
- `timing.py`: belt covers, damper, pulleys, poly-V belt, alternator, AC compressor, engine mount
- `gearbox.py`: bell, faceted case + diff lobe + end cover, plugs, starter, slave cylinder, selector tower, reverse switch, speed sender, tandem pump, coolant outlet

Helpers are in `mesh.py` (box, cylinder, lathe, `gusset` casting rib, `densify` outline resampler, swept tube with optional rings, extruded profile, loft, `carve` = exact boolean hole). Shading is baked: faces smooth,
edges over 40 degrees split, no modifiers, no UVs.

## Material keys

`cast` (iron block), `alu` (cast alloy: head, intake, gearbox, sump), `plastic` (black covers, air ducts),
`rubber` (hoses, mounts, belts), `steel` (bright metal: pipes, clamps, bolts), `heat` (exhaust manifold, turbine,
downpipe), `yellow` (dipstick handle, oil-cap symbol), `white` (none yet, reserved), `red` (none yet, reserved).
