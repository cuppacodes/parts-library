# BF PD130

A procedural, game-budget Blender model of a 1.9 litre pumpe-düse (PD) turbo-diesel four, 130 PS (EA188 "PD130"
layout), with its 5-speed transaxle. Built entirely by Python (bpy + bmesh), no bought or downloaded meshes.
No maker badges or lettering. Made for the BF Kaddi van (private repo `cuppacodes/bfkaddi`, which pulls this in as a
git submodule), but it stands on its own.

## Use

```
blender -b --python tools/build.py -- out/pd130.blend        # build + save
blender -b --python tools/preview.py -- out/previews          # build + render preview PNGs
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

## Material keys

`cast` (iron block), `alu` (cast alloy: head, intake, gearbox, sump), `plastic` (black covers, air ducts),
`rubber` (hoses, mounts, belts), `steel` (bright metal: pipes, clamps, bolts), `heat` (exhaust manifold, turbine,
downpipe), `yellow` (dipstick handle, oil-cap symbol), `white` (none yet, reserved), `red` (none yet, reserved).
