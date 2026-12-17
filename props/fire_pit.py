"""Built-in fire pit for a roof deck or a terrace: a travertine square 0.45 m high, a granite top ring 0.3 m wide and a
sunken bed 0.2 m deep with soil (no flame; a script lights it if the room needs it). Axis-aligned boxes with face
letters, as bar.py, so a room build feeds them straight into its own mesh, UVs and collision; `build` makes Blender
objects for previews. Importing this module does not need bpy.

Frame: the pit's outer rectangle is x = 0..length, y = 0..width on the floor at z = 0; metres.

Material keys (`mats` maps them; a key left out gets a plain preview material):
  stone  the travertine body      granite  the top ring      soil  the bed

Tris: ~60 for the default 3.0 x 2.0 m pit.
"""
HEIGHT, RING, RING_T, BED = 0.45, 0.3, 0.04, 0.2   # body height, ring width, ring thickness, bed depth
SOIL_T = 0.07                                      # the soil slab's thickness in the bed

PREVIEW = {"stone": (0.80, 0.70, 0.58), "granite": (0.16, 0.16, 0.18), "soil": (0.22, 0.16, 0.11)}


def boxes(length=3.0, width=2.0):
    """[(lo, hi, key, faces)] of one fire pit. faces: t/b top/bottom, n/s +y/-y, e/w +x/-x."""
    L, W, R = length, width, RING
    zt = HEIGHT - RING_T                            # the body's top (the ring sits on it)
    out = [((0, 0, 0), (L, R, zt), "stone", "sn e w"),                          # south wall: outside, inside, both ends
           ((0, W - R, 0), (L, W, zt), "stone", "ns e w"),
           ((0, R, 0), (R, W - R, zt), "stone", "we"),
           ((L - R, R, 0), (L, W - R, zt), "stone", "ew")]
    out += [((0, 0, zt), (L, R, HEIGHT), "granite", "tbsenw"),                  # ring: south band
            ((0, W - R, zt), (L, W, HEIGHT), "granite", "tbsenw"),
            ((0, R, zt), (R, W - R, HEIGHT), "granite", "tbwe"),
            ((L - R, R, zt), (L, W - R, HEIGHT), "granite", "tbwe")]
    out.append(((R, R, HEIGHT - BED - SOIL_T), (L - R, W - R, HEIGHT - BED), "soil", "t"))
    return out


def collision(length=3.0, width=2.0):
    """[(lo, hi)]: the four walls below the ring and the bed's floor (the soil top is the walk-down surface)."""
    L, W, R = length, width, RING
    zt = HEIGHT - RING_T
    return [((0, 0, 0), (L, R, HEIGHT)), ((0, W - R, 0), (L, W, HEIGHT)),
            ((0, R, 0), (R, W - R, HEIGHT)), ((L - R, R, 0), (L, W - R, HEIGHT)),
            ((R, R, HEIGHT - BED - SOIL_T), (L - R, W - R, HEIGHT - BED))]


def footprints(length=3.0, width=2.0):
    """[(x0, y0, x1, y1)]."""
    return [(0, 0, length, width)]


OUTWARD = {"t": (0, 0, 1), "b": (0, 0, -1), "n": (0, 1, 0), "s": (0, -1, 0), "e": (1, 0, 0), "w": (-1, 0, 0)}


def quads(lo, hi, faces):
    """[(face letter, 4 corners wound anticlockwise seen from outside)] of a box from `boxes`; a space splits letters."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    q = {"t": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
         "b": [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
         "n": [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
         "s": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
         "e": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
         "w": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]}
    return [(f, q[f]) for f in faces.replace(" ", "")]


def build(bxs, name="fire_pit", mats=None):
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


if __name__ == "__main__":  # blender -b --factory-startup --python fire_pit.py
    b = boxes()
    t = _check(b, (0, 0, 0), (3.0, 2.0, HEIGHT), "fire pit")
    soil = [x for x in b if x[2] == "soil"]
    assert len(soil) == 1 and abs(soil[0][1][2] - (HEIGHT - BED)) < 1e-9, soil
    assert footprints() == [(0, 0, 3.0, 2.0)]
    print("[fire_pit] ok: %d tris, %d boxes, bed top %.2f m" % (t, len(b), soil[0][1][2]))
