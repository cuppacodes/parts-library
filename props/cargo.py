"""Cargo props a work van or an overlander carries: 20 l jerry can + its rack holder, recovery (sand) board, 750 mm
road cone. Procedural (bpy + bmesh), no UVs: a car's export maps them.

Frame: each prop stands on the floor at the origin, z up, +y forward, metres; move it with `place`. Each builder
returns a list of objects (join them as the car needs).

Material keys (`mats` maps them to the car's materials; a key left out gets a plain preview material):
  red     jerry can body          trim    black plastic / powder-coated steel     steel   bare steel
  amber   recovery board, cone    white   cone reflective bands                    rubber  cone base

Tris: jerry can ~0.6k, holder ~1.0k, recovery board ~0.4k, cone ~0.4k.
"""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector

PREVIEW = {"red": (0.55, 0.03, 0.02), "trim": (0.03, 0.03, 0.03), "steel": (0.6, 0.6, 0.62),
           "amber": (0.9, 0.35, 0.02), "white": (0.9, 0.9, 0.9), "rubber": (0.02, 0.02, 0.02)}


def _mat(mats, key):
    if mats and mats.get(key):
        return mats[key]
    m = bpy.data.materials.get("cargo_" + key) or bpy.data.materials.new("cargo_" + key)
    m.diffuse_color = (*PREVIEW[key], 1.0)
    return m


def _active(name, mat):
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.data.materials.append(mat)
    return ob


def _box(mats, name, c, s, key, bevel=0.0, segs=2):
    """box centred at c, size s, edges bevelled."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    bpy.context.active_object.scale = s
    ob = _active(name, _mat(mats, key))
    if bevel > 0:
        m = ob.modifiers.new("bev", "BEVEL")
        m.width, m.segments, m.limit_method = bevel, segs, "NONE"
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def _cylinder(mats, name, c, r, depth, key, verts):
    """upright cylinder centred at c."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=c)
    return _active(name, _mat(mats, key))


def _obj(mats, name, verts, faces, keys, face_keys=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    for k in keys:
        me.materials.append(_mat(mats, k))
    for p, i in zip(me.polygons, face_keys or []):
        p.material_index = i
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def _tube(mats, name, pts, r, key, sides=10, per_seg=6):
    """capped round tube through pts (Catmull-Rom when more than two)."""
    P = [Vector(p) for p in pts]
    if len(P) > 2:
        c = []
        for i in range(len(P) - 1):
            if (P[i + 1] - P[i]).length < 1e-7:
                continue
            c += [_catmull(P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)], k / per_seg) for k in range(per_seg)]
        c.append(P[-1].copy())
    else:
        c = P
    rings = []
    for i, p in enumerate(c):
        t = (c[min(i + 1, len(c) - 1)] - c[max(i - 1, 0)]).normalized()
        u = (t.cross(Vector((0, 0, 1))) if abs(t.z) < 0.9 else t.cross(Vector((1, 0, 0)))).normalized()
        w = t.cross(u)
        rings.append([p + (u * math.cos(a) + w * math.sin(a)) * r for a in (2 * math.pi * k / sides for k in range(sides))])
    M = len(rings[0])
    faces = [(i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j)
             for i in range(len(rings) - 1) for j in range(M)]
    faces += [tuple(range(M - 1, -1, -1)), tuple((len(rings) - 1) * M + j for j in range(M))]
    ob = _obj(mats, name, [v for r in rings for v in r], faces, [key])
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _turned(mats, name, prof, keys, prof_keys, segs):
    """(radius, height) profile revolved about z, faces out."""
    n = len(prof)
    verts = [(r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), h)
             for i in range(segs) for (r, h) in prof]
    faces, fk = [], []
    for i in range(segs):
        i2 = (i + 1) % segs
        for j in range(n - 1):
            faces.append((i * n + j, i * n + j + 1, i2 * n + j + 1, i2 * n + j))
            fk.append(prof_keys[j])
    ob = _obj(mats, name, verts, faces, keys, fk)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    for f in bm.faces:
        c = f.calc_center_median()
        out = Vector((c.x, c.y, 0)) if Vector((c.x, c.y)).length > 1e-4 else Vector((0, 0, -1 if c.z < 0.01 else 1))
        if f.normal.dot(out) < 0:
            f.normal_flip()
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def place(objs, at):
    """move props built at the origin to `at` (a point on the floor)."""
    for ob in objs:
        ob.data.transform(Matrix.Translation(Vector(at)))
    return objs


def jerry_can(mats=None):
    """20 l jerry can: pressed body with the X sides, three handles, spout cap at the front (+y)."""
    o = [_box(mats, "jc_body", (0, 0, 0.235), (0.165, 0.345, 0.47), "red", 0.015)]
    for sx in (-1, 1):  # the pressed X on each side
        fx = sx * 0.084
        o.append(_tube(mats, "jc_x", [(fx, -0.14, 0.06), (fx, 0.14, 0.40)], 0.006, "red", 6))
        o.append(_tube(mats, "jc_x", [(fx, 0.14, 0.06), (fx, -0.14, 0.40)], 0.006, "red", 6))
    for k in (-1, 0, 1):
        y = -0.04 + k * 0.05
        o.append(_tube(mats, "jc_handle", [(-0.05, y, 0.47), (-0.04, y, 0.50), (0.04, y, 0.50), (0.05, y, 0.47)],
                       0.008, "red", 6, 3))
    o.append(_cylinder(mats, "jc_cap", (0, 0.13, 0.49), 0.022, 0.05, "trim", 10))
    return o


def jerry_holder(mats=None):
    """black steel holder a jerry can (jerry_can, on its tray 12 mm up) stands in, as roof-rack ones are: base tray,
    corner posts joined by side rails, a strap over the top behind the handles, clear of them and of the spout cap."""
    o = [_box(mats, "jh_tray", (0, 0, 0.006), (0.19, 0.37, 0.012), "trim", 0.002)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            o.append(_box(mats, "jh_post", (sx * 0.091, sy * 0.181, 0.17), (0.016, 0.016, 0.34), "trim", 0.002))
        o.append(_box(mats, "jh_rail", (sx * 0.091, 0, 0.33), (0.016, 0.378, 0.02), "trim", 0.002))
    o.append(_tube(mats, "jh_strap", [(-0.091, -0.15, 0.33), (-0.086, -0.15, 0.489), (0.086, -0.15, 0.489),
                                      (0.091, -0.15, 0.33)], 0.006, "trim", 6, 3))
    o.append(_box(mats, "jh_buckle", (0.05, -0.15, 0.496), (0.03, 0.022, 0.008), "steel", 0.002))
    return o


def recovery_board(mats=None):
    """orange recovery (sand) board lying flat, 0.32 x 1.10 m along y, cleated top."""
    o = [_box(mats, "board", (0, 0, 0.015), (0.32, 1.10, 0.03), "amber", 0.008)]
    for k in range(12):
        for sx in (-0.08, 0.08):
            o.append(_box(mats, "board_cleat", (sx, -0.50 + k * 0.09, 0.034), (0.10, 0.012, 0.008), "amber"))
    return o


def traffic_cone(mats=None):
    """750 mm-class road cone: black square base, orange cone, two white bands; 0.55 m tall."""
    prof = [(0.0, 0.0), (0.125, 0.0), (0.105, 0.17), (0.090, 0.23), (0.072, 0.31), (0.058, 0.37), (0.030, 0.50),
            (0.018, 0.52), (0.0, 0.52)]  # (radius, height above the base)
    cone = _turned(mats, "cone", prof, ["amber", "white"], [0, 0, 1, 0, 1, 0, 0, 0], 20)
    cone.data.transform(Matrix.Translation((0, 0, 0.03)))
    return [_box(mats, "cone_base", (0, 0, 0.015), (0.30, 0.30, 0.03), "rubber", 0.01), cone]


if __name__ == "__main__":  # blender -b --python cargo.py: build each and check its envelope
    for fn, lo, hi in ((jerry_can, (-0.09, -0.18, 0), (0.09, 0.18, 0.52)),
                       (jerry_holder, (-0.11, -0.19, 0), (0.11, 0.19, 0.52)),
                       (recovery_board, (-0.16, -0.55, 0), (0.16, 0.55, 0.04)),
                       (traffic_cone, (-0.15, -0.15, 0), (0.15, 0.15, 0.55))):
        objs = fn()
        vs = [v.co for ob in objs for v in ob.data.vertices]
        tris = sum(len(p.vertices) - 2 for ob in objs for p in ob.data.polygons)
        a = [min(v[i] for v in vs) for i in range(3)]
        b = [max(v[i] for v in vs) for i in range(3)]
        assert all(a[i] >= lo[i] - 1e-3 and b[i] <= hi[i] + 1e-3 for i in range(3)), (fn.__name__, a, b)
        print("[cargo] %s ok: %d tris, %s .. %s" % (fn.__name__, tris, [round(x, 3) for x in a], [round(x, 3) for x in b]))
