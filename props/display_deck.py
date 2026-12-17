"""Display plinth for a shop window: a 0.45 m base with a granite top proud on three sides and a recessed bronze kick,
an ivory body. One solid for collision. Axis-aligned boxes with face letters, as bar.py / shopfit.py, so a room build
feeds them straight into its own mesh, UVs and collision; `build` makes Blender objects (no UVs) for previews.
Importing this module does not need bpy.

Frame: the wall behind the plinth is the plane y = 0, the room at -y; the floor is z = 0; x = 0..length; metres.
Depth 0.9 m by default. The top's overhang is on the front and both ends; its back meets the wall.

Material keys (`mats` maps them; a key left out gets a plain preview material):
  body   the cabinet base (ivory)      top   the granite deck      frame   the bronze kick strip

Tris: 22 for one plinth (3 boxes).
"""
DEPTH, HEIGHT, TOP_T, KICK = 0.9, 0.45, 0.04, 0.07      # the plan's display deck: depth, height, granite top, kick
PROUD, INSET = 0.02, 0.08                                # top overhang (front, ends); kick recess

PREVIEW = {"body": (0.93, 0.90, 0.80), "top": (0.18, 0.18, 0.20), "frame": (0.55, 0.38, 0.16)}


def boxes(length, depth=DEPTH, height=HEIGHT):
    """[(lo, hi, key, faces)] of one display deck. faces: t/b top/bottom, n/s +y/-y, e/w +x/-x."""
    L, D, T = length, depth, height - TOP_T
    return [((0.06, -D + 0.10, 0), (L - 0.06, 0, KICK), "frame", "sew"),
            ((0, -D + 0.02, KICK), (L, 0, T), "body", "sew"),
            ((-PROUD, -D - PROUD, T), (L + PROUD, 0, height), "top", "tbsew")]


def collision(length, depth=DEPTH, height=HEIGHT):
    """[(lo, hi)]: the whole plinth as one box."""
    return [((0, -depth, 0), (length, 0, height))]


def footprints(length, depth=DEPTH):
    """[(x0, y0, x1, y1)]: the top's overhang included."""
    return [(-PROUD, -depth - PROUD, length + PROUD, 0)]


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


def build(bxs, name="display_deck", mats=None):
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


if __name__ == "__main__":  # blender -b --factory-startup --python display_deck.py
    t = _check(boxes(4.3), (-PROUD, -DEPTH - PROUD, 0), (4.3 + PROUD, 0, HEIGHT), "display deck")
    assert footprints(4.3) == [(-PROUD, -DEPTH - PROUD, 4.3 + PROUD, 0)], footprints(4.3)
    c = collision(4.3)
    assert c == [((0, -DEPTH, 0), (4.3, 0, HEIGHT))], c
    print("[display_deck] ok: %d tris, envelope %s" % (t, footprints(5)))
