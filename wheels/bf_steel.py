"""BF painted steel wheel, 14 x 5.5J look (rim bead seat r 0.197, flanges to r 0.220, 0.18 m over the flanges), with
the drum brake that shows through its vents. Procedural (bpy + bmesh), ~5.1k tris, no UVs: a car's export maps it.

Wheel space as vanilla GTA: hub at the origin, axle along x, outer face -x, metres. Mirror x for the right-hand side.
Fit Rockstar's tyre round it with rockstar_tyre.fit(..., bead_r=0.206, ...): the bead tucks under the flanges.

Material keys (`mats` maps them to the car's materials; a key left out gets a plain preview material):
  paint   rim + disc, the wheel colour
  steel   nuts, washers, vent walls
  cap     centre cap (plain black, no lettering: it would read backwards on the mirrored side)
  rubber  valve, brake backing plate
  drum    brake drum
  alu     machined drum face
"""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector

# rim/disc sides: 48 keeps the 0.22 m flange within 0.5 mm of round (64 was 2.4k tris more for nothing);
# brake parts sit behind the disc, seen through the vents only
SEGS = 48
PREVIEW = {"paint": (0.85, 0.85, 0.83), "steel": (0.6, 0.6, 0.62), "cap": (0.02, 0.02, 0.02), "rubber": (0.03, 0.03, 0.03),
           "drum": (0.12, 0.11, 0.10), "alu": (0.55, 0.56, 0.58)}


def _mat(mats, key):
    if mats and mats.get(key):
        return mats[key]
    m = bpy.data.materials.get("bf_steel_" + key) or bpy.data.materials.new("bf_steel_" + key)
    m.diffuse_color = (*PREVIEW[key], 1.0)
    return m


def _obj(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _orient(ob, out_fn):
    """flip each face to agree with out_fn(centre)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for f in bm.faces:
        if f.normal.dot(out_fn(f.calc_center_median())) < 0:
            f.normal_flip()
    bm.to_mesh(ob.data)
    bm.free()


def _lathe(name, prof, segs, mat):
    """revolve a (radius, x) profile round the x axis, faces turned away from the axis."""
    n = len(prof)
    verts = [(x, r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs))
             for i in range(segs) for r, x in prof]
    faces = [(i * n + j, i * n + j + 1, (i + 1) % segs * n + j + 1, (i + 1) % segs * n + j)
             for i in range(segs) for j in range(n - 1)]
    ob = _obj(name, verts, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(ob.data)
    bm.free()
    _orient(ob, lambda c: Vector((0, c.y, c.z)) if Vector((0, c.y, c.z)).length > 1e-4 else Vector((1, 0, 0)))
    return ob


def _cylinder(name, x, cy, cz, r, depth, mat, segs):
    """closed cylinder along x centred at (x, cy, cz)."""
    verts = [(x + s * depth / 2, cy + r * math.cos(2 * math.pi * i / segs), cz + r * math.sin(2 * math.pi * i / segs))
             for s in (-1, 1) for i in range(segs)]
    faces = [tuple(range(segs - 1, -1, -1)), tuple(range(segs, 2 * segs))] + \
        [(i, (i + 1) % segs, segs + (i + 1) % segs, segs + i) for i in range(segs)]
    return _obj(name, verts, faces, mat)


def _apply(ob, mod):
    """bake a modifier into the mesh (no operators: works from any context)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.remove(mod)
    ob.data = me
    bpy.data.meshes.remove(old)


def _solidify(ob, t):
    m = ob.modifiers.new("sol", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset = t, -1.0, False
    _apply(ob, m)


def _cut(ob, cutter):
    m = ob.modifiers.new("bool", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", cutter, "EXACT"
    _apply(ob, m)
    bpy.data.objects.remove(cutter)


def _join(objs, name):
    """one object from several, materials merged."""
    mats, bm = [], bmesh.new()
    for o in objs:
        me = o.data.copy()
        me.transform(o.matrix_world)
        idx = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            idx.append(mats.index(m))
        for p in me.polygons:
            p.material_index = idx[p.material_index] if idx else 0
        bm.from_mesh(me)  # appends
        bpy.data.meshes.remove(me)
        old = o.data
        bpy.data.objects.remove(o)
        if not old.users:
            bpy.data.meshes.remove(old)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build(mats=None, brake=True, name="bf_steel"):
    """the wheel (and drum brake) as one object in wheel space."""
    M = lambda k: _mat(mats, k)
    # built facing +x, mirrored at the end
    rim = _lathe("w_rim", [(0.214, -0.089), (0.201, -0.083), (0.197, -0.062), (0.197, 0.050), (0.199, 0.074),
                           (0.205, 0.084), (0.212, 0.089), (0.218, 0.088), (0.220, 0.083)], SEGS, M("paint"))
    _solidify(rim, 0.003)
    disc = _lathe("w_disc", [(0.197, 0.030), (0.182, 0.032), (0.168, 0.038), (0.155, 0.042), (0.090, 0.046),
                             (0.082, 0.052), (0.076, 0.060), (0.070, 0.063), (0.0, 0.063)], SEGS, M("paint"))
    _orient(disc, lambda c: Vector((1, 0, 0)))  # flat rings: the lathe's radial test can't tell
    _solidify(disc, 0.003)
    r0, r1 = 0.098, 0.150
    for i in range(8):  # trapezoid vents with rounded corners
        ac = 2 * math.pi * (i + 0.5) / 8
        ring, n = [], 24  # 20 showed corners on the vent ends at 1 m
        for k in range(n):
            t = 2 * math.pi * k / n
            cu, su = math.cos(t), math.sin(t)
            u, w = math.copysign(abs(cu) ** 0.5, cu), math.copysign(abs(su) ** 0.5, su)
            r = (r0 + r1) / 2 + (r1 - r0) / 2 * u
            a = ac + math.radians(7.5 + 4.5 * (r - r0) / (r1 - r0)) * w
            ring.append((r * math.cos(a), r * math.sin(a)))
        verts = [(0.0, a, b) for a, b in ring] + [(0.10, a, b) for a, b in ring]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + \
            [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        cut = _obj("w_ventcut", verts, faces, M("paint"))
        bm = bmesh.new()
        bm.from_mesh(cut.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(cut.data)
        bm.free()
        _cut(disc, cut)
    disc.data.materials.append(M("steel"))
    for p in disc.data.polygons:  # vent walls
        c = Vector(p.center)
        if r0 - 0.004 < math.hypot(c.y, c.z) < r1 + 0.004 and abs(p.normal.x) < 0.5:
            p.material_index = 1
    hf = 0.063
    o = [rim, disc, _lathe("w_cap", [(0.034, hf), (0.035, hf + 0.006), (0.031, hf + 0.013), (0.018, hf + 0.016),
                                     (0.0, hf + 0.0165)], 24, M("cap"))]
    for i in range(4):  # 4 nuts on washers
        a = math.pi / 4 + i * math.pi / 2
        cy, cz = 0.054 * math.cos(a), 0.054 * math.sin(a)
        o.append(_cylinder("w_washer", hf + 0.002, cy, cz, 0.0105, 0.004, M("steel"), 16))
        o.append(_cylinder("w_nut", hf + 0.009, cy, cz, 0.0085, 0.011, M("steel"), 6))
    o.append(_cylinder("w_valve", 0.046, 0.0, -0.176, 0.0042, 0.020, M("rubber"), 10))
    ob = _join(o, name)
    ob.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    ob.data.flip_normals()
    ob.data.shade_smooth()  # smooth all over: the nuts read as domed and bright, the pressed edges soft
    if brake:  # flat shaded: drum + machined face spin with the wheel behind the vents; the backing plate closes the barrel
        b = [_cylinder("brake_drum", 0.010, 0, 0, 0.125, 0.070, M("drum"), 24),
             _cylinder("brake_face", -0.026, 0, 0, 0.118, 0.004, M("alu"), 24),
             _cylinder("brake_hub", -0.030, 0, 0, 0.055, 0.012, M("steel"), 16),
             _cylinder("backing_plate", 0.055, 0, 0, 0.150, 0.006, M("rubber"), 24)]
        ob = _join([ob] + b, name)
    return ob


if __name__ == "__main__":  # blender -b --python wheels/bf_steel.py: build and check the envelope
    ob = build()
    vs = [v.co for v in ob.data.vertices]
    r = max(math.hypot(v.y, v.z) for v in vs)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print("[bf_steel] r %.3f x %.3f..%.3f tris %d mats %s" % (r, min(v.x for v in vs), max(v.x for v in vs), tris,
                                                             [m.name for m in ob.data.materials]))
    assert abs(r - 0.220) < 0.002 and tris < 5200, (r, tris)
