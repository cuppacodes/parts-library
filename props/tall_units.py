"""Tall kitchen cupboard run for an interior (MLO): full-height 2.2 m larder units, 0.6 m deep, doors on a recessed
plinth with a bronze bar handle each. Axis-aligned boxes with face letters, as bar.py / shopfit.py, so a room build
feeds them straight into its own mesh, UVs and collision; `build` makes Blender objects for previews. Importing this
module does not need bpy.

Frame: the wall behind it is the plane y = 0, the room at -y; the floor is z = 0; x = 0..length; metres.

Material keys (`mats` maps them; a key left out gets a plain preview material):
  body   carcass and doors (ivory)      frame   plinth and handles (bronze)

Tris: ~100 for one 2.6 m run of five doors.
"""
DEPTH, HEIGHT, KICK = 0.6, 2.2, 0.1      # the plan's tall units: depth, height, plinth
G, HANDLE = 0.003, (0.08, 0.02)          # door gap, handle half-length and its standoff

PREVIEW = {"body": (0.93, 0.90, 0.80), "frame": (0.55, 0.38, 0.16)}


def boxes(length, depth=DEPTH, height=HEIGHT, door=0.52):
    """[(lo, hi, key, faces)] of one tall run. faces: t/b top/bottom, n/s +y/-y, e/w +x/-x."""
    L, D = length, depth
    out = [((0.02, -D + 0.06, 0), (L - 0.02, 0, KICK), "frame", "sew"),
           ((0, -D + 0.02, KICK), (L, 0, height - 0.04), "body", "sew"),
           ((0, -D + 0.02, height - 0.04), (L, 0, height), "body", "tsew")]
    n = max(1, round(L / door))
    for i in range(n):
        x0, x1 = i * L / n, (i + 1) * L / n
        xc = (x0 + x1) / 2
        out += [((x0 + G, -D, KICK + G), (x1 - G, -D + 0.02, height - 0.04 - G), "body", "sew"),
                ((xc - HANDLE[0], -D - HANDLE[1], 1.30), (xc + HANDLE[0], -D, 1.32), "frame", "tbsew")]
    return out


def collision(length, depth=DEPTH, height=HEIGHT):
    """[(lo, hi)]: the whole run as one box."""
    return [((0, -depth, 0), (length, 0, height))]


def footprints(length, depth=DEPTH):
    """[(x0, y0, x1, y1)]: the unit body (the handles are inside its depth)."""
    return [(0, -depth, length, 0)]


OUTWARD = {"t": (0, 0, 1), "b": (0, 0, -1), "n": (0, 1, 0), "s": (0, -1, 0), "e": (1, 0, 0), "w": (-1, 0, 0)}


def quads(lo, hi, faces):
    """[(face letter, 4 corners wound anticlockwise seen from outside)] of a box from `boxes`."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    q = {"t": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
         "b": [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
         "n": [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
         "s": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
         "e": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
         "w": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]}
    return [(f, q[f]) for f in faces]


def build(bxs, name="tall_units", mats=None):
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
            m.diffuse_color = (*PREVIEW[key], 1.0)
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


if __name__ == "__main__":  # blender -b --factory-startup --python tall_units.py
    b = boxes(2.6)
    t = _check(b, (0, -DEPTH - HANDLE[1], 0), (2.6, 0, HEIGHT), "tall units")
    n = sum(1 for lo, hi, k, f in b if k == "frame" and hi[2] - lo[2] < 0.1)   # handle bars
    assert n == 5, n
    assert collision(2.6) == [((0, -DEPTH, 0), (2.6, 0, HEIGHT))], collision(2.6)
    print("[tall_units] ok: %d tris, %d doors, envelope %s" % (t, n, footprints(2.6)))
