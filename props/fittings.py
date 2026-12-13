"""Small bolt-on fittings: a round driving lamp, a hollow chrome exhaust tip, a 52 mm gauge. Procedural (bpy + bmesh),
no UVs: a car's export maps them. Each builder returns a list of objects (join them as the car needs).

Frames, metres:
  spot_lamp   lamp face (the glass) at the origin facing +y, z up; move it with `place`
  hollow_tip  between two world points the car gives (sleeve from a to its mouth at b)
  gauge       in a frame matrix m: face towards local +z, origin on the face, local y up

Material keys (`mats` maps them to the car's materials; a key left out gets a plain preview material):
  trim  black shell / cup     chrome  bezels, reflector, tip sleeve    glass  lenses     white  bulb, ticks
  gloss gauge face            yellow  needle                           exhaust  the tip's dark insert

Tris: spot lamp ~0.7k (n 28), tip ~0.2k (20 sides), gauge ~0.5k.
"""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector

PREVIEW = {"trim": (0.03, 0.03, 0.03), "chrome": (0.8, 0.8, 0.82), "glass": (0.6, 0.7, 0.75), "white": (0.9, 0.9, 0.9),
           "gloss": (0.01, 0.01, 0.01), "yellow": (0.95, 0.5, 0.02), "exhaust": (0.08, 0.07, 0.06)}


def _mat(mats, key):
    if mats and mats.get(key):
        return mats[key]
    m = bpy.data.materials.get("fit_" + key) or bpy.data.materials.new("fit_" + key)
    m.diffuse_color = (*PREVIEW[key], 1.0)
    return m


def _active(name, mat):
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.data.materials.append(mat)
    return ob


def _cylinder(mats, name, c, r, depth, axis, key, verts):
    rot = {"x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0), "z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=c, rotation=rot)
    return _active(name, _mat(mats, key))


def _box(mats, name, c, s, key):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    bpy.context.active_object.scale = s
    return _active(name, _mat(mats, key))


def _rings(mats, name, rings, key, cap_front=False, cap_rear=False):
    """closed rings joined in order into a skin (optionally capped)."""
    M = len(rings[0])
    faces = [(i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j)
             for i in range(len(rings) - 1) for j in range(M)]
    if cap_front:
        faces.append(tuple(range(M - 1, -1, -1)))
    if cap_rear:
        faces.append(tuple((len(rings) - 1) * M + j for j in range(M)))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for r in rings for v in r], [], faces)
    me.validate()
    me.materials.append(_mat(mats, key))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    if cap_front and cap_rear:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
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


def place(objs, at):
    """move parts built at the origin to `at`."""
    for ob in objs:
        ob.data.transform(Matrix.Translation(Vector(at)))
    return objs


def spot_lamp(mats=None, r=0.064, n=28):
    """round driving lamp facing +y: black shell, chrome bezel ring with its lip 1.5 mm proud of the glass, reflector
    and bulb seen through it. (A solid bezel disc whose face lay on the glass's z-fought over the whole lamp face.)"""
    circ = lambda rr, y: [(rr * math.cos(2 * math.pi * k / n), y, rr * math.sin(2 * math.pi * k / n)) for k in range(n)]
    bezel = _rings(mats, "spot_bezel", [circ(r - 0.004, -0.004), circ(r - 0.004, 0.008), circ(r + 0.003, 0.008),
                                        circ(r + 0.003, -0.004), circ(r - 0.004, -0.004)], "chrome")

    def out(c):  # front/back faces along y, walls radially
        rad = Vector((c.x, 0, c.z))
        if abs(c.y - 0.008) < 1e-4:
            return Vector((0, 1, 0))
        if abs(c.y + 0.004) < 1e-4:
            return Vector((0, -1, 0))
        return rad if rad.length > r - 0.0005 else -rad

    _orient(bezel, out)
    return [_cylinder(mats, "spot_shell", (0, -0.035, 0), r, 0.07, "y", "trim", n),  # front cap at y 0
            _cylinder(mats, "spot_back", (0, -0.075, 0), r * 0.75, 0.02, "y", "trim", 24),
            bezel,
            _cylinder(mats, "spot_reflector", (0, 0.0005, 0), r - 0.006, 0.002, "y", "chrome", n),
            _cylinder(mats, "spot_bulb", (0, -0.0048, 0), 0.010, 0.014, "y", "white", 12),  # 0.3 mm behind the glass
            _cylinder(mats, "spot_lens", (0, 0.0045, 0), r - 0.002, 0.004, "y", "glass", n)]


def hollow_tip(a, b, r, wall, depth, sides=20, mats=None, name="tip"):
    """chrome sleeve from world point a to its mouth at b with a rolled lip and a dark insert `depth` inside the mouth.
    Not a solid cylinder: its end disc lay on the insert's face (or the insert stuck out past it) and flickered."""
    a, b = Vector(a), Vector(b)
    t, L, ri = (b - a).normalized(), (b - a).length, r - wall
    u = t.cross(Vector((0, 0, 1))).normalized()
    w = t.cross(u)
    circ = lambda rr, d: [b - t * d + (u * math.cos(2 * math.pi * k / sides) + w * math.sin(2 * math.pi * k / sides)) * rr
                          for k in range(sides)]

    def out(c, bore=True):
        along = (c - a).dot(t)
        rad = c - a - t * along
        if along < 1e-4 or along > L - 1e-4:  # back cap / lip
            return t if along > L / 2 else -t
        if abs(along - (L - depth)) < 1e-4:  # insert face, looking out of the mouth
            return t
        return -rad if bore and rad.length < ri else rad  # walls out, the sleeve's bore in

    sleeve = _rings(mats, name, [circ(r, L), circ(r, 0), circ(ri, 0), circ(ri, depth + 0.02)], "chrome", cap_front=True)
    insert = _rings(mats, name + "_in", [circ(ri - 0.0005, depth), circ(ri - 0.0005, depth + 0.02)], "exhaust",
                    cap_front=True, cap_rear=True)
    _orient(sleeve, out)
    _orient(insert, lambda c: out(c, False))
    return [sleeve, insert]


def gauge(m, needle_deg, mats=None):
    """52 mm gauge in frame m (face towards local +z, origin on the face): cup, chrome bezel, dark face, white ticks
    over a 270 deg sweep, orange needle at needle_deg (225 = the start of the sweep), glass."""
    def placed(ob):
        ob.data.transform(m)
        return ob

    o = [placed(_cylinder(mats, "g_cup", (0, 0, -0.020), 0.0285, 0.040, "z", "trim", 24)),
         placed(_cylinder(mats, "g_bezel", (0, 0, 0.0015), 0.0292, 0.004, "z", "chrome", 24)),
         placed(_cylinder(mats, "g_face", (0, 0, 0.0040), 0.0250, 0.002, "z", "gloss", 24)),
         placed(_cylinder(mats, "g_cap", (0, 0, 0.0058), 0.0025, 0.0016, "z", "trim", 10)),
         placed(_cylinder(mats, "g_lens", (0, 0, 0.0075), 0.0252, 0.0008, "z", "glass", 24))]
    for k in range(9):
        a = math.radians(225 - 270 * k / 8)
        t = _box(mats, "g_tick", (0, 0, 0), (0.0014, 0.0045 if k % 2 == 0 else 0.003, 0.0006), "white")
        t.data.transform(Matrix.Translation((0.0195 * math.cos(a), 0.0195 * math.sin(a), 0.0053)) @
                         Matrix.Rotation(a - math.pi / 2, 4, "Z"))
        o.append(placed(t))
    a = math.radians(needle_deg)
    nd = _box(mats, "g_needle", (0, 0.008, 0), (0.0012, 0.018, 0.0006), "yellow")
    nd.data.transform(Matrix.Translation((0, 0, 0.0056)) @ Matrix.Rotation(a - math.pi / 2, 4, "Z"))
    o.append(placed(nd))
    return o


if __name__ == "__main__":  # blender -b --python fittings.py: build each and check its envelope
    for name, objs, lo, hi in (
            ("spot_lamp", spot_lamp(), (-0.068, -0.086, -0.068), (0.068, 0.009, 0.068)),
            ("hollow_tip", hollow_tip((0, 0, 0), (0, -0.14, 0), 0.04, 0.006, 0.015), (-0.041, -0.141, -0.041), (0.041, 0.001, 0.041)),
            ("gauge", gauge(Matrix(), 225), (-0.03, -0.03, -0.041), (0.03, 0.03, 0.009))):
        vs = [v.co for ob in objs for v in ob.data.vertices]
        a = [min(v[i] for v in vs) for i in range(3)]
        b = [max(v[i] for v in vs) for i in range(3)]
        tris = sum(len(p.vertices) - 2 for ob in objs for p in ob.data.polygons)
        assert all(a[i] >= lo[i] - 1e-4 and b[i] <= hi[i] + 1e-4 for i in range(3)), (name, a, b)
        print("[fittings] %s ok: %d tris, %s .. %s" % (name, tris, [round(x, 4) for x in a], [round(x, 4) for x in b]))
