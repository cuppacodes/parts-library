"""Built-in fireplace for an interior (MLO): a chimney breast from the floor to the ceiling, a travertine surround
1.2 m high with a black firebox and its granite back, a travertine mantel shelf and a granite hearth. No flame (a gas
or closed fireplace; a script adds fire if the room needs it). Axis-aligned boxes with face letters, as bar.py, so a
room build feeds them straight into its own mesh, UVs and collision; `build` makes Blender objects for previews.
Importing this module does not need bpy.

Frame: the wall behind it is the plane y = 0, the room at -y; the floor is z = 0; x = 0..width; metres. The breast
stands on the floor, its front at y = -depth. `height` is the ceiling (breast goes to it).

Material keys (`mats` maps them; a key left out gets a plain preview material):
  ivory   the chimney breast and its front above the surround      stone  the surround and the mantel shelf
  granite the hearth and the firebox back                          black  the firebox liner (opening and reveals)

Tris: ~76 for the default 2.4 m breast.
"""
WIDTH, DEPTH, HEIGHT = 2.4, 0.6, 4.4         # chimney breast: width, depth, height (to the ceiling)
SURROUND_H, MANTEL_Z, MANTEL_T = 1.2, 1.25, 0.05
OPEN_W, OPEN_H, OPEN_Z = 0.9, 0.7, 0.12       # the firebox opening: width, height, its bottom's height
MARGIN = 0.15                                  # surround width each side of the opening
PROUD = 0.03                                   # the surround stands this far out of the breast front
PANEL = 0.03                                   # the front's ivory panel thickness
RECESS = 0.22                                  # depth of the black firebox behind the surround's front plane
HEARTH_W, HEARTH_D, HEARTH_T = 1.6, 0.4, 0.05

PREVIEW = {"ivory": (0.93, 0.90, 0.80), "stone": (0.80, 0.70, 0.58), "granite": (0.16, 0.16, 0.18),
           "black": (0.03, 0.03, 0.03)}


def boxes(width=WIDTH, depth=DEPTH, height=HEIGHT):
    """[(lo, hi, key, faces)] of one fireplace. faces: t/b top/bottom, n/s +y/-y, e/w +x/-x."""
    W, D, H = width, depth, height
    xd, xu = (W - OPEN_W) / 2, (W + OPEN_W) / 2          # the opening's jambs
    xa, xb = xd - MARGIN, xu + MARGIN                     # the surround's outer edges
    zt = OPEN_Z + OPEN_H                                 # the opening's head
    out = [((0, -D + PANEL, 0), (W, 0, H), "ivory", "tew"),                                  # breast body (front panels drawn below)
           ((0, -D, SURROUND_H), (W, -D + PANEL, H), "ivory", "s"),                          # front above the surround
           ((0, -D, 0), (xa, -D + PANEL, SURROUND_H), "ivory", "s"),                          # front below it, west of the surround
           ((xb, -D, 0), (W, -D + PANEL, SURROUND_H), "ivory", "s"),
           ((xa, -D - PROUD, 0), (xd, -D + PANEL, SURROUND_H), "stone", "tsew"),             # surround: west pier
           ((xu, -D - PROUD, 0), (xb, -D + PANEL, SURROUND_H), "stone", "tsew"),             # east pier
           ((xd, -D - PROUD, 0), (xu, -D + PANEL, OPEN_Z), "stone", "tsew"),                 # under the opening
           ((xd, -D - PROUD, zt), (xu, -D + PANEL, SURROUND_H), "stone", "tbsew"),           # over it
           ((-0.05, -D - PROUD - 0.12, MANTEL_Z), (W + 0.05, -D - PROUD, MANTEL_Z + MANTEL_T), "stone", "tbsew"),
           (((W - HEARTH_W) / 2, -D - HEARTH_D, 0), ((W + HEARTH_W) / 2, -D + PANEL, HEARTH_T), "granite", "tnsew")]
    # the firebox: black liner sides, head and cill, recessed from the surround's front plane, granite back
    y0, y1 = -D - PROUD, -D - PROUD + RECESS
    out += [((xd, y0, OPEN_Z), (xd + 0.02, y1, zt), "black", "e"),
            ((xu - 0.02, y0, OPEN_Z), (xu, y1, zt), "black", "w"),
            ((xd, y0, zt - 0.02), (xu, y1, zt), "black", "b"),
            ((xd, y0, OPEN_Z), (xu, y1, OPEN_Z + 0.02), "black", "t"),
            ((xd + 0.02, y1 - 0.02, OPEN_Z + 0.02), (xu - 0.02, y1, zt - 0.02), "granite", "s")]
    return out


def collision(width=WIDTH, depth=DEPTH, height=HEIGHT):
    """[(lo, hi)]: the breast solid, the mantel and the hearth (the recess needs no collision: the breast is solid)."""
    W, D = width, depth
    return [((0, -D, 0), (W, 0, height)),
            ((-0.05, -D - PROUD - 0.12, MANTEL_Z), (W + 0.05, 0, MANTEL_Z + MANTEL_T)),
            (((W - HEARTH_W) / 2, -D - HEARTH_D, 0), ((W + HEARTH_W) / 2, -D, HEARTH_T))]


def footprints(width=WIDTH, depth=DEPTH):
    """[(x0, y0, x1, y1)]: breast, mantel and hearth in plan."""
    W, D = width, depth
    return [(0, -D, W, 0),
            (-0.05, -D - PROUD - 0.12, W + 0.05, 0),
            ((W - HEARTH_W) / 2, -D - HEARTH_D, (W + HEARTH_W) / 2, -D)]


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


def build(bxs, name="fireplace", mats=None):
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


if __name__ == "__main__":  # blender -b --factory-startup --python fireplace.py
    t = _check(boxes(), (-0.05, -DEPTH - HEARTH_D, 0), (WIDTH + 0.05, 0, HEIGHT), "fireplace")
    assert footprints()[0] == (0, -DEPTH, WIDTH, 0), footprints()
    assert collision()[0] == ((0, -DEPTH, 0), (WIDTH, 0, HEIGHT))
    b = boxes()
    assert any(k == "granite" and f == "s" for _, _, k, faces in b for f in faces), "no granite firebox back"
    print("[fireplace] ok: %d tris, %d boxes, envelope %s .. %s" % (t, len(b), footprints()[0], footprints()[1]))
