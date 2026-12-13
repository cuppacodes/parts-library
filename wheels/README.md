# Wheels

Wheel space is vanilla GTA's: hub at the origin, axle along x, the outer face toward -x, true metres. The right-hand
wheels are mirrored copies (vanilla flips x).

How a GTA wheel is put together (vanilla speedo, burrito3, rumpo...): one model on the `wheel_lf` bone, everything
(tyre, rim, nuts, brake) on the `vehicle_tire` shader. In game other shaders on the wheel didn't draw, so a rim of
our own goes on a second `vehicle_tire` material with its own small texture. The wheel child has HIGH (the `_hi.yft`
full wheel), base-yft HIGH / MEDIUM / LOW and no VERYLOW (the body carries wheel blocks there).

## bf_steel.py

`build(mats=None, brake=True)` -> one object: rim, vented disc, nuts, cap, valve and the drum brake behind it
(~5.1k tris). Keys and dimensions in the module docstring. Self-check: `blender -b --python wheels/bf_steel.py`.

## rockstar_tyre.py

Rockstar's tyre on any rim: `fit(src, model, outer_r, bead_r, width)` cuts the tyre faces off a vanilla wheel
(every LOD: the `_hi` full one and the base yft's HIGH / MEDIUM / LOW), maps radius bead..tread onto
`bead_r..outer_r` and the width onto `width`, and keeps Rockstar's UVs onto the shared vehshare textures
(`vehicle_generic_tyrewallblack`, `_tyrewall_normal`, `_tyrewall_spec`, `_tyrewall_dirt`: referenced, never
embedded), its normals and vertex colours. `set_params(mat, params)` copies the vanilla shader values
(`tyreDeformParams2.x`, a radius, is refitted) onto a Sollumz `vehicle_tire` material.

`src` holds CodeWalker XML dumps `<model>.yft.xml` and `<model>_hi.yft.xml` (Rockstar's data: keep them in the
car's gitignored source folder; dump them with the gta5-vehicle-reference skill's kitdump: `kitdump <out> yft speedo`,
highest-numbered copies). Models measured so far: `speedo` (bead r 0.2285, tread r 0.359, width 0.25).
