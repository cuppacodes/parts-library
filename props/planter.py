"""Built-in planter for an interior (MLO) or a roof deck: an ivory box 0.6 m high with a travertine cap ring and a soil
top 0.08 m below the cap. Plants go in at build time as props, not here. Axis-aligned boxes with face letters, as
bar.py, so a room build feeds them straight into its own mesh, UVs and collision; `build` makes Blender objects for
previews. Importing this module does not need bpy.

Frame: the wall behind it is the plane y = 0, the room at -y; the floor is z = 0; x = 0..length; metres. Depth 0.6 m
by default.

Material keys (`mats` maps them; a key left out gets a plain preview material):
  body   the ivory box (its four sides)      stone  the travertine cap ring      soil  the soil top

Tris: ~30 for one planter.
"""
DEPTH, HEIGHT = 0.6, 0.6                  # the plan's planters: depth, box height
CAP_T, CAP_W, CAP_OVER = 0.04, 0.12, 0.03  # cap thickness, width, its overhang each side
SOIL_DROP, SOIL_T = 0.08, 0.14             # soil top below the cap's top; soil slab thickness
SIDE = 0.08                                # the ivory box's panel thickness

PREVIEW = {"body": (0.93, 0.90, 0.80), "stone": (0.80, 0.70, 0.58), "soil": (0.22, 0.16, 0.11)}


def boxes(length, depth=DEPTH, height=HEIGHT):
    """[(lo, hi, key, faces)] of one planter. faces: t/b top/bottom, n/s +y/-y, e/w +x/-x."""
    L, D = length, depth
    body_h, cap_z = height - CAP_T, height - CAP_T
    out = [((0, -D, 0), (L, -D + SIDE, body_h), "body", "nsew"),                  # front panel (inner face in the soil recess)
           ((0, -SIDE, 0), (L, 0, body_h), "body", "sew"),                        # back panel
           ((0, -D + SIDE, 0), (SIDE, -SIDE, body_h), "body", "ew"),               # west end panel
           ((L - SIDE, -D + SIDE, 0), (L, -SIDE, body_h), "body", "ew")]           # east end panel
    # the cap ring: front and back bands full width, the end bands between them
    yf, yb = -D - CAP_OVER, CAP_OVER
    out += [((0, yf, cap_z), (L, yf + CAP_W, height), "stone", "tbnew"),
            ((0, yb - CAP_W, cap_z), (L, yb, height), "stone", "tbnwe"),
            ((0, yf + CAP_W, cap_z), (CAP_W, yb - CAP_W, height), "stone", "tbwe"),
            ((L - CAP_W, yf + CAP_W, cap_z), (L, yb - CAP_W, height), "stone", "tbwe")]
    soil_top = height - SOIL_DROP
    out.append(((SIDE, yf + CAP_W, soil_top - SOIL_T), (L - SIDE, yb - CAP_W, soil_top), "soil", "t"))
    return out


def collision(length, depth=DEPTH, height=HEIGHT):
    """[(lo, hi)]: the whole planter as one box."""
    return [((0, -depth - CAP_OVER, 0), (length, CAP_OVER, height))]


def footprints(length, depth=DEPTH):
    """[(x0, y0, x1, y1)]: the cap's overhang included."""
    return [(0, -depth - CAP_OVER, length, CAP_OVER)]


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


def build(bxs, name="planter", mats=None):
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


if __name__ == "__main__":  # blender -b --factory-startup --python planter.py
    b = boxes(23.5)
    t = _check(b, (0, -DEPTH - CAP_OVER, 0), (23.5, CAP_OVER, HEIGHT), "planter")
    soil = [x for x in b if x[2] == "soil"]
    assert len(soil) == 1 and abs(soil[0][1][2] - (HEIGHT - SOIL_DROP)) < 1e-9, soil
    assert collision(2.0) == [((0, -DEPTH - CAP_OVER, 0), (2.0, CAP_OVER, HEIGHT))]
    print("[planter] ok: %d tris, %d boxes, envelope %s" % (t, len(b), footprints(23.5)))
