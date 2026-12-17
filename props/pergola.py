"""Bronze pergola for a terrace, a roof deck or a garden: square posts, two long beams 0.12 x 0.25 m at 2.7 m and slats
every 0.4 m across. Posts go at the corners and every ~3.5 m along the long sides; a build can name the post corners
itself when a door or a glass wall must stay clear. Axis-aligned boxes with face letters, as bar.py, so a room build
feeds them straight into its own mesh, UVs and collision; `build` makes Blender objects for previews. Importing this
module does not need bpy.

Frame: the pergola's rectangle is x = 0..length (the long side the beams run along), y = 0..width, the floor at z = 0;
metres. Posts are 0.15 m square and stand on the two long edges.

Material keys (`mats` maps them; a key left out gets a plain preview material):
  frame  every bronze: posts, beams, slats

Tris: ~350 for the default 7.8 x 3.5 m pergola with 21 slats.
"""
POST, BEAM_W, BEAM_H, BEAM_Z = 0.15, 0.12, 0.25, 2.7      # post section; beam section; beams sit at 2.7 m
SLAT_W, SLAT_T, SLAT_GAP = 0.08, 0.05, 0.4                 # slat width, thickness, pitch
JOINT = 0.001                                              # beams start this far above the posts' tops (no z-fight)

PREVIEW = {"frame": (0.55, 0.38, 0.16)}


def post_xs(length, every=3.5):
    """Lower-left x of the posts along one long edge: flush at both ends, evenly spaced between, about `every` apart."""
    n = max(1, round(length / every))
    xs = []
    for i in range(n + 1):
        x = i * length / n
        xs.append(min(max(0.0, x - POST / 2), length - POST))
    return xs


def boxes(length, width, every=3.5, posts=None):
    """[(lo, hi, key, faces)] of one pergola. posts: lower-left (x, y) of each post, default both long edges at
    `post_xs`. faces: t/b top/bottom, n/s +y/-y, e/w +x/-x."""
    L, W = length, width
    if posts is None:
        posts = [(x, y) for x in post_xs(L, every) for y in (0.0, W - POST)]
    out = [((x, y, 0), (x + POST, y + POST, BEAM_Z), "frame", "tnsew") for (x, y) in posts]
    zb = BEAM_Z + JOINT
    out += [((0, 0, zb), (L, BEAM_W, BEAM_Z + BEAM_H), "frame", "tbnsew"),
            ((0, W - BEAM_W, zb), (L, W, BEAM_Z + BEAM_H), "frame", "tbnsew")]
    zs0, zs1 = BEAM_Z + BEAM_H - JOINT, BEAM_Z + BEAM_H - JOINT + SLAT_T
    n = max(1, round(L / SLAT_GAP))
    for i in range(n + 1):
        x = min(max(0.0, i * L / n - SLAT_W / 2), L - SLAT_W)
        out.append(((x, 0, zs0), (x + SLAT_W, W, zs1), "frame", "tbnsew"))
    return out


def collision(length, width, every=3.5, posts=None):
    """[(lo, hi)]: the posts and the beams (the slats overhead are not collided)."""
    L, W = length, width
    if posts is None:
        posts = [(x, y) for x in post_xs(L, every) for y in (0.0, W - POST)]
    out = [((x, y, 0), (x + POST, y + POST, BEAM_Z)) for (x, y) in posts]
    out += [((0, 0, BEAM_Z), (L, BEAM_W, BEAM_Z + BEAM_H)),
            ((0, W - BEAM_W, BEAM_Z), (L, W, BEAM_Z + BEAM_H))]
    return out


def footprints(length, width):
    """[(x0, y0, x1, y1)]: the rectangle the posts and beams fill."""
    return [(0, 0, length, width)]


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


def build(bxs, name="pergola", mats=None):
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


if __name__ == "__main__":  # blender -b --factory-startup --python pergola.py
    b = boxes(7.8, 3.5)
    t = _check(b, (0, 0, 0), (7.8, 3.5, 2.999), "pergola")
    xs = post_xs(7.8)
    assert [round(x, 3) for x in xs] == [0.0, 3.825, 7.65], xs
    assert len([x for x in b if abs((x[1][2] - x[0][2]) - BEAM_Z) < 1e-9 and abs(x[1][0] - x[0][0] - POST) < 1e-9]) == 6, "posts"
    beams = [x for x in b if abs(x[1][2] - x[0][2] - BEAM_H) < 2e-3 and abs(x[1][1] - x[0][1] - BEAM_W) < 1e-9]
    assert len(beams) == 2, beams
    slats = [x for x in b if abs(x[1][2] - x[0][2] - SLAT_T) < 1e-9]
    assert len(slats) == 21, len(slats)
    print("[pergola] ok: %d tris, %d posts, %d slats, beams top %.2f" % (t, 6, len(slats), BEAM_Z + BEAM_H))
