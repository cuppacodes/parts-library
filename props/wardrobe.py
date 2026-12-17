"""Open wardrobe for an interior (MLO): an ivory carcass 0.6 m deep, 2.4 m high, open at the front, with a bronze
hanging rail at 1.7 m, a shelf at 2.0 m and a shoe shelf at 0.2 m, divided into bays about a metre wide. Axis-aligned
boxes with face letters, as bar.py / shopfit.py, so a room build feeds them straight into its own mesh, UVs and
collision; `build` makes Blender objects for previews. Importing this module does not need bpy.

Frame: the wall behind it is the plane y = 0, the room at -y; the floor is z = 0; x = 0..length; metres.

Material keys (`mats` maps them; a key left out gets a plain preview material):
  body   carcass, back, dividers, shelves (ivory)      frame   the hanging rail (bronze)

Tris: ~58 for one 2.0 m two-bay wardrobe.
"""
DEPTH, HEIGHT, BAY = 0.6, 2.4, 1.0        # the plan's wardrobe: depth, height, bay width
RAIL_Z, SHELF_Z, SHOE_Z = 1.7, 2.0, 0.2   # hanging rail's underside, shelf's and shoe shelf's undersides
SIDE, PANEL, SHELF_T, RAIL = 0.02, 0.02, 0.02, 0.02

PREVIEW = {"body": (0.93, 0.90, 0.80), "frame": (0.55, 0.38, 0.16)}


def boxes(length, depth=DEPTH, height=HEIGHT, bay=BAY):
    """[(lo, hi, key, faces)] of one open wardrobe. faces: t/b top/bottom, n/s +y/-y, e/w +x/-x."""
    L, D = length, min(depth, DEPTH)
    out = [((0, -PANEL, 0), (L, 0, height), "body", "sew"),                              # back panel (face to the room)
           ((0, -D, 0), (L, -PANEL, SHELF_T), "body", "ts"),                            # carcass bottom
           ((0, -D, height - SHELF_T), (L, -PANEL, height), "body", "tbs"),             # carcass top
           ((0, -D, 0), (SIDE, 0, height), "body", "tsew"),                             # both end panels
           ((L - SIDE, -D, 0), (L, 0, height), "body", "tsew")]
    out += [((0.02, -0.30, RAIL_Z), (L - 0.02, -0.30 + RAIL, RAIL_Z + RAIL), "frame", "nsew")]
    for z, t in ((SHELF_Z, SHELF_T), (SHOE_Z, SHELF_T)):
        out.append(((SIDE, -D + SHELF_T, z), (L - SIDE, -PANEL, z + t), "body", "tbs"))
    n = max(1, round(L / bay))
    for i in range(1, n):                                                               # divider between bays
        x = i * L / n
        out.append(((x - 0.01, -D + SHELF_T, SHELF_T), (x + 0.01, -PANEL, height - SHELF_T), "body", "sew"))
    return out


def collision(length, depth=DEPTH, height=HEIGHT):
    """[(lo, hi)]: the whole carcass as one box."""
    return [((0, -depth, 0), (length, 0, height))]


def footprints(length, depth=DEPTH):
    """[(x0, y0, x1, y1)]."""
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


def build(bxs, name="wardrobe", mats=None):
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


if __name__ == "__main__":  # blender -b --factory-startup --python wardrobe.py
    b = boxes(2.0)
    t = _check(b, (0, -DEPTH, 0), (2.0, 0, HEIGHT), "wardrobe")
    rails = [x for x in b if x[2] == "frame"]
    assert len(rails) == 1 and rails[0][0][2] == RAIL_Z, rails
    dividers = [x for x in b if x[0][1] == -DEPTH + SHELF_T and abs(x[0][2] - SHELF_T) < 1e-9]
    assert len(dividers) == 1, dividers                        # one divider between two bays
    assert any(x[0][2] == SHOE_Z for x in b) and any(x[0][2] == SHELF_Z for x in b)
    print("[wardrobe] ok: %d tris, %d boxes, envelope %s" % (t, len(b), footprints(2.0)))
