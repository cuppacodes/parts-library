"""Built-in home bar for an interior (MLO): a back bar against a wall and a serving counter across an aisle from it.
Back bar: cabinets with bar handles on a recessed plinth, a stone top, a splashback panel up the wall and two floating
shelves. Counter: a closed front on a recessed plinth, a stone top overhanging 0.25 m on the guests' side, a foot rail
on brackets. Every piece is an axis-aligned box, so a room build can feed `boxes` straight into its own mesh and UVs;
`build` makes Blender objects (no UVs) for previews and other consumers. Importing this module does not need bpy.

Frame: the wall the back bar stands against is the plane y = 0 with the room at -y; the floor is z = 0; the back bar
runs from x = 0 to x = back; metres. Turn and move it as the room needs.

Material keys (`mats` maps them; a key left out gets a plain preview material):
  wood    cabinet and counter fronts, shelves      stone   both tops
  steel   plinths, handles, foot rail, brackets    splash  the splashback panel

`boxes` is the whole bar; `counter_boxes` gives the serving counter alone, with its back on the plane y = cy1 (a roof
bar with no back bar passes cy1 = 0).

Tris: ~166 for the default 3.8 m back bar and 2.8 m counter.
"""
DEPTH, AISLE, COUNTER_D = 0.55, 1.0, 0.55   # back bar depth, aisle behind the counter, counter body depth
WORKTOP, COUNTER_TOP = 0.94, 1.09           # heights of the back bar's top and the counter's top
SHELVES = (1.45, 1.95)                      # floating shelves' undersides (0.04 thick, 0.25 deep)
TOP = 2.5                                   # splashback top

PREVIEW = {"wood": (0.25, 0.1, 0.05), "stone": (0.85, 0.82, 0.75), "steel": (0.6, 0.6, 0.62), "splash": (0.05, 0.06, 0.05)}


def counter_boxes(counter=(0.3, 3.1), cy1=-DEPTH - AISLE):
    """[(lo, hi, key, faces)] of the serving counter alone, with its back on the plane y = cy1 and its guests at
    cy0 - 0.25: a room with no back bar (a roof bar) passes cy1 = 0 and turns it as it needs."""
    c0, c1 = counter
    cy0 = cy1 - COUNTER_D
    out = [((c0 + 0.05, cy0 + 0.06, 0), (c1 - 0.05, cy1 - 0.06, 0.1), "steel", "nsew"),
           ((c0, cy0, 0.1), (c1, cy1, COUNTER_TOP - 0.04), "wood", "nsew"),
           ((c0 - 0.03, cy0 - 0.25, COUNTER_TOP - 0.04), (c1 + 0.03, cy1 + 0.05, COUNTER_TOP), "stone", "tbnsew"),
           ((c0 + 0.1, cy0 - 0.21, 0.2), (c1 - 0.1, cy0 - 0.17, 0.24), "steel", "tbsew")]           # foot rail
    out += [((u - 0.015, cy0 - 0.17, 0.205), (u + 0.015, cy0, 0.235), "steel", "tbew")              # its brackets
            for u in (c0 + 0.15, (c0 + c1) / 2, c1 - 0.15)]
    return out


def boxes(back=3.8, counter=(0.3, 3.1), shelves=SHELVES, top=TOP):
    """[(lo, hi, key, faces)]: faces names the box's faces to draw (t/b top/bottom, n/s +y/-y, e/w +x/-x); faces against
    the wall, the floor or another piece are left out. counter = its (x0, x1)."""
    out = [((0.05, -DEPTH + 0.06, 0), (back - 0.05, 0, 0.1), "steel", "sew"),                     # plinth, recessed
           ((0, -DEPTH, 0.1), (back, 0, WORKTOP - 0.04), "wood", "sew"),
           ((-0.02, -DEPTH - 0.03, WORKTOP - 0.04), (back + 0.02, 0, WORKTOP), "stone", "tbsew"),
           ((0, -0.01, WORKTOP), (back, 0, top), "splash", "s")]
    n = max(1, round(back / 0.6))
    for i in range(n):                                  # a door every ~0.6 m: a bar handle near its top
        u = (i + 0.5) * back / n
        out.append(((u - 0.12, -DEPTH - 0.025, 0.78), (u + 0.12, -DEPTH, 0.8), "steel", "tbsew"))
    out += [((0.3, -0.26, z), (back - 0.3, -0.01, z + 0.04), "wood", "tbsew") for z in shelves]
    out += counter_boxes(counter)
    return out


def counter_collision(counter=(0.3, 3.1), cy1=-DEPTH - AISLE):
    """[(lo, hi)] solid boxes of the serving counter alone (body, top's overhang), back on the plane y = cy1."""
    c0, c1 = counter
    cy0 = cy1 - COUNTER_D
    return [((c0 - 0.03, cy0, 0), (c1 + 0.03, cy1 + 0.05, COUNTER_TOP)),
            ((c0 - 0.03, cy0 - 0.25, COUNTER_TOP - 0.04), (c1 + 0.03, cy0, COUNTER_TOP))]


def collision(back=3.8, counter=(0.3, 3.1)):
    """[(lo, hi)] solid boxes for collision: the back bar, the counter body and its top's overhang."""
    return [((-0.02, -DEPTH - 0.03, 0), (back + 0.02, 0, WORKTOP))] + counter_collision(counter)


def footprints(back=3.8, counter=(0.3, 3.1)):
    """[(x0, y0, x1, y1)] floor footprints of the back bar and the counter (its top's overhang included)."""
    (a, b), (c, d), (e, f) = collision(back, counter)
    return [(a[0], a[1], b[0], b[1]), (c[0], e[1], d[0], d[1])]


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


def build(mats=None, **kw):
    """One Blender object per material key, built from `boxes(**kw)` in the part's frame."""
    import bmesh
    import bpy
    objs = []
    for key in PREVIEW:
        bm = bmesh.new()
        for lo, hi, k, faces in boxes(**kw):
            if k == key:
                for _, vs in quads(lo, hi, faces):
                    bm.faces.new([bm.verts.new(v) for v in vs])
        me = bpy.data.meshes.new("bar_" + key)
        bm.to_mesh(me)
        bm.free()
        if mats and mats.get(key):
            me.materials.append(mats[key])
        else:
            m = bpy.data.materials.get("bar_" + key) or bpy.data.materials.new("bar_" + key)
            m.diffuse_color = (*PREVIEW[key], 1.0)
            me.materials.append(m)
        ob = bpy.data.objects.new("bar_" + key, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs


if __name__ == "__main__":  # blender -b --python bar.py: build the default bar and check its envelope and windings
    objs = build()
    vs = [v.co for ob in objs for v in ob.data.vertices]
    tris = sum(len(p.vertices) - 2 for ob in objs for p in ob.data.polygons)
    a = [min(v[i] for v in vs) for i in range(3)]
    b = [max(v[i] for v in vs) for i in range(3)]
    lo, hi = (-0.03, -2.36, 0), (3.83, 0, TOP)
    assert all(a[i] >= lo[i] - 1e-3 and b[i] <= hi[i] + 1e-3 for i in range(3)), (a, b)
    for lo, hi, k, faces in boxes():                    # every face wound to point out of its box
        for f, (p, q, r, _) in quads(lo, hi, faces):
            u, v = [q[i] - p[i] for i in range(3)], [r[i] - p[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            assert sum(n[i] * OUTWARD[f][i] for i in range(3)) > 0, (k, lo, f)
    assert [round(c, 6) for c in footprints()[1]] == [0.27, -2.35, 3.13, -1.5], footprints()
    cb = counter_boxes((0.0, 5.5), cy1=0.0)             # the counter alone: back on y = 0, guests at -0.8
    assert counter_collision((0.0, 5.5), 0.0)[1][0][1] == -0.8, counter_collision((0.0, 5.5), 0.0)
    assert len(cb) == 7 and min(lo[1] for lo, hi, k, f in cb) == -0.8 and max(hi[1] for lo, hi, k, f in cb) == 0.05, cb
    print("[bar] ok: %d tris, %s .. %s" % (tris, [round(x, 3) for x in a], [round(x, 3) for x in b]))
