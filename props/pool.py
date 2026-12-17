"""Raised pool basin for a roof deck or a terrace, as an interior's built-in piece: a 0.25 m wall ring with travertine
coping 0.55 m above the deck, a tiled inside, a basin floor 0.05 m above the deck, two built-in steps in one corner,
and a flat water plane 0.45 m above the deck drawn as a separate material (visual only, no collision; a script can
replace it with a swimmable quad later). Axis-aligned boxes with face letters, as bar.py, so a room build feeds them
straight into its own mesh, UVs and collision; `build` makes Blender objects for previews. Importing this module does
not need bpy.

Frame: the basin's outer rectangle is x = 0..length, y = 0..width on the deck at z = 0; the steps are in the
(x 0, y 0) corner; metres.

Material keys (`mats` maps them; a key left out gets a plain preview material):
  stone  the coping (travertine)      body  the outer sides above the coping line (ivory)
  tile   the inside faces and the basin floor and steps      water  the water plane

Tris: ~92 for the default 7.7 x 5.2 m basin.
"""
WALL, COPE_H, COPE_T, COPE_W = 0.25, 0.55, 0.06, 0.35     # wall thickness; coping top, thickness, width
COPE_OVER = 0.05                                          # coping overhang each side
FLOOR_H, WATER_H = 0.05, 0.45                             # basin floor and water surface above the deck

PREVIEW = {"body": (0.93, 0.90, 0.80), "stone": (0.80, 0.70, 0.58), "tile": (0.16, 0.30, 0.45),
           "water": (0.16, 0.47, 0.59)}


def boxes(length=7.7, width=5.2, steps=2):
    """[(lo, hi, key, faces)] of one basin. faces: t/b top/bottom, n/s +y/-y, e/w +x/-x. The water box has no
    collision and is drawn on both faces; `steps` are 0.8 x 2.4 m treads in the (0, 0) corner."""
    L, W, T = length, width, WALL
    wt = COPE_H - COPE_T                                  # wall top (the coping sits on it)
    out = [((0, 0, 0), (T, W, wt), "body", "wsn"),                             # west wall: outside and both ends
           ((L - T, 0, 0), (L, W, wt), "body", "esn"),
           ((T, 0, 0), (L - T, T, wt), "body", "s"),
           ((T, W - T, 0), (L - T, W, wt), "body", "n"),
           # tile liners: the wall faces inside the basin
           ((T, T, FLOOR_H), (T + 0.01, W - T, wt), "tile", "e"),
           ((L - T - 0.01, T, FLOOR_H), (L - T, W - T, wt), "tile", "w"),
           ((T + 0.01, T, FLOOR_H), (L - T - 0.01, T + 0.01, wt), "tile", "n"),
           ((T + 0.01, W - T - 0.01, FLOOR_H), (L - T - 0.01, W - T, wt), "tile", "s"),
           ((T, T, FLOOR_H - 0.01), (L - T, W - T, FLOOR_H), "tile", "t"),     # basin floor
           # coping ring, 0.35 wide, 0.05 overhanging inside and outside
           ((-COPE_OVER, -COPE_OVER, wt), (COPE_W - COPE_OVER, W + COPE_OVER, COPE_H), "stone", "tbnsew"),
           ((L - COPE_W + COPE_OVER, -COPE_OVER, wt), (L + COPE_OVER, W + COPE_OVER, COPE_H), "stone", "tbnsew"),
           ((COPE_W - COPE_OVER, -COPE_OVER, wt), (L - COPE_W + COPE_OVER, COPE_W - COPE_OVER, COPE_H), "stone", "tbnsew"),
           ((COPE_W - COPE_OVER, W - COPE_W + COPE_OVER, wt), (L - COPE_W + COPE_OVER, W + COPE_OVER, COPE_H), "stone", "tbnsew"),
           # the water plane (double face, alpha in the room build's vertex colour)
           ((T, T, WATER_H - 0.005), (L - T, W - T, WATER_H + 0.005), "water", "tb")]
    if steps >= 1:                                        # the lower tread, in front of the upper one
        out.append(((T, T + 0.4, FLOOR_H), (T + 2.4, T + 1.2, FLOOR_H + 0.15), "tile", "t n e w"))
    if steps >= 2:                                        # the upper tread, against the south wall
        out.append(((T, T, FLOOR_H), (T + 2.4, T + 0.4, FLOOR_H + 0.30), "tile", "t n w"))
    return out


def collision(length=7.7, width=5.2, steps=2):
    """[(lo, hi, kind)]: wall ring, coping ring, basin floor and the steps (the water is visual only)."""
    L, W, T = length, width, WALL
    wt = COPE_H - COPE_T
    out = [(box, "solid") for box in
           [((0, 0, 0), (T, W, COPE_H)), ((L - T, 0, 0), (L, W, COPE_H)),
            ((T, 0, 0), (L - T, T, COPE_H)), ((T, W - T, 0), (L - T, W, COPE_H)),
            ((-COPE_OVER, -COPE_OVER, wt), (COPE_W - COPE_OVER, W + COPE_OVER, COPE_H)),
            ((L - COPE_W + COPE_OVER, -COPE_OVER, wt), (L + COPE_OVER, W + COPE_OVER, COPE_H)),
            ((COPE_W - COPE_OVER, -COPE_OVER, wt), (L - COPE_W + COPE_OVER, COPE_W - COPE_OVER, COPE_H)),
            ((COPE_W - COPE_OVER, W - COPE_W + COPE_OVER, wt), (L - COPE_W + COPE_OVER, W + COPE_OVER, COPE_H)),
            ((T, T, FLOOR_H - 0.01), (L - T, W - T, FLOOR_H))]]
    if steps >= 1:
        out.append((((T, T + 0.4, FLOOR_H), (T + 2.4, T + 1.2, FLOOR_H + 0.15)), "solid"))
    if steps >= 2:
        out.append((((T, T, FLOOR_H), (T + 2.4, T + 0.4, FLOOR_H + 0.30)), "solid"))
    return out


def footprints(length=7.7, width=5.2):
    """[(x0, y0, x1, y1)]: the coping's overhang included."""
    return [(-COPE_OVER, -COPE_OVER, length + COPE_OVER, width + COPE_OVER)]


OUTWARD = {"t": (0, 0, 1), "b": (0, 0, -1), "n": (0, 1, 0), "s": (0, -1, 0), "e": (1, 0, 0), "w": (-1, 0, 0)}


def quads(lo, hi, faces):
    """[(face letter, 4 corners wound anticlockwise seen from outside)] of a box from `boxes`; a space splits the
    letters so a box can carry a face set like "t n e w"."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    q = {"t": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
         "b": [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
         "n": [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
         "s": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
         "e": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
         "w": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]}
    return [(f, q[f]) for f in faces.replace(" ", "")]


def build(bxs, name="pool", mats=None):
    """One Blender object per material key from `boxes`."""
    import bmesh
    import bpy
    objs = []
    for key in PREVIEW:
        bm = bmesh.new()
        for lo, hi, k, faces in bxs:
            if k == key:
                for _, vs in quads(lo, hi, faces):
                    bm.faces.new([bm.verts.new(v) for v in vs])
        if not bm.faces:
            bm.free()
            continue
        me = bpy.data.meshes.new(name + "_" + key)
        bm.to_mesh(me)
        bm.free()
        if mats and mats.get(key):
            me.materials.append(mats[key])
        else:
            m = bpy.data.materials.get(name + "_" + key) or bpy.data.materials.new(name + "_" + key)
            m.diffuse_color = (*PREVIEW[key], 0.35 if key == "water" else 1.0)
            me.materials.append(m)
        ob = bpy.data.objects.new(name + "_" + key, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs


def _check(bxs, lo, hi, label):
    objs = build(bxs, label)
    vs = [v.co for ob in objs for v in ob.data.vertices]
    a = [min(v[i] for v in vs) for i in range(3)]
    b = [max(v[i] for v in vs) for i in range(3)]
    assert all(a[i] >= lo[i] - 1e-6 and b[i] <= hi[i] + 1e-6 for i in range(3)), (label, a, b)
    for blo, bhi, k, faces in bxs:
        for f, (p, q, r, _) in quads(blo, bhi, faces):
            u, v = [q[i] - p[i] for i in range(3)], [r[i] - p[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            assert sum(n[i] * OUTWARD[f][i] for i in range(3)) > 0, (label, k, blo, f)
    return sum(len(p.vertices) - 2 for ob in objs for p in ob.data.polygons)


if __name__ == "__main__":  # blender -b --factory-startup --python pool.py
    b = boxes()
    t = _check(b, (-COPE_OVER, -COPE_OVER, 0), (7.7 + COPE_OVER, 5.2 + COPE_OVER, COPE_H), "pool")
    water = [x for x in b if x[2] == "water"]
    assert len(water) == 1 and water[0][0][2] == WATER_H - 0.005, water
    assert len(collision()) == 11, len(collision())
    steps = sorted(x[1][2] for x in b if x[2] == "tile" and x[1][0] - x[0][0] == 2.4)
    assert steps == [0.2, 0.35], steps
    print("[pool] ok: %d tris, %d boxes, envelope %s" % (t, len(b), footprints()))
