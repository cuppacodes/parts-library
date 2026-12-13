"""Mesh helpers. Each primitive adds a closed solid to a Part's bmesh; Part.finish() shades it and makes the object."""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SHARP = math.radians(40)  # edges sharper than this are split, the rest stay smooth


def frame(axis):
    """Orthonormal (u, v, w) with w along `axis`."""
    w = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(w.z) < 0.9 else Vector((1, 0, 0))
    u = ref.cross(w).normalized()
    return u, w.cross(u), w


def circle(c, u, v, r, n):
    return [c + (u * math.cos(a) + v * math.sin(a)) * r for a in (2 * math.pi * i / n for i in range(n))]


def rounded_rect(a0, a1, b0, b1, r, seg=3):
    """Counter-clockwise 2D outline of a rectangle with filleted corners."""
    pts = []
    for ca, cb, start in ((a1 - r, b1 - r, 0), (a0 + r, b1 - r, 90), (a0 + r, b0 + r, 180), (a1 - r, b0 + r, 270)):
        for k in range(seg + 1):
            t = math.radians(start + 90 * k / seg)
            pts.append((ca + r * math.cos(t), cb + r * math.sin(t)))
    return pts


def densify(pts, step):
    """Closed 2D outline with extra points so that no edge is longer than `step`."""
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        k = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    return out


def superellipse(cy, cz, hy, hz, n=20, p=4.0):
    """2D rounded-square outline (y, z)."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((cy + hy * math.copysign(abs(c) ** (2 / p), c), cz + hz * math.copysign(abs(s) ** (2 / p), s)))
    return out


def fillet(path, bend, k=3):
    """Round the corners of a polyline with quadratic arcs of reach `bend` (one number, or one per point)."""
    pts = [Vector(p) for p in path]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        d = min(bend[i] if hasattr(bend, '__len__') else bend, (a - p).length / 2, (b - p).length / 2)
        if d < 1e-6 or (p - a).normalized().dot((b - p).normalized()) > 0.999:
            out.append(p)
            continue
        q0, q1 = p + (a - p).normalized() * d, p + (b - p).normalized() * d
        out += [(1 - t) ** 2 * q0 + 2 * t * (1 - t) * p + t * t * q1 for t in (j / k for j in range(k + 1))]
    out.append(pts[-1])
    return out


def ringed(pts, a, b, pitch, depth):
    """Resample a polyline with a shallow bump (relative height `depth`) every `pitch` between arc lengths a and b
    (negative = from the far end). Returns the new points and a radius scale for each."""
    pts = [Vector(p) for p in pts]
    cum = [0.0]
    for p, q in zip(pts, pts[1:]):
        cum.append(cum[-1] + (q - p).length)
    total = cum[-1]
    a, b = (a if a >= 0 else total + a), (b if b > 0 else total + b)
    peaks = [a + pitch * (k + 0.5) for k in range(int((b - a) / pitch))]
    scale = lambda s: 1.0 + depth * max([0.0] + [1 - 2 * abs(s - c) / pitch for c in peaks])  # triangular ridges
    ss = sorted(set(cum) | {c + d for c in peaks for d in (-pitch / 2, 0.0, pitch / 2)})
    out, sc, j = [], [], 0
    for s in ss:
        while j < len(pts) - 2 and cum[j + 1] < s:
            j += 1
        t = (s - cum[j]) / ((cum[j + 1] - cum[j]) or 1.0)
        out.append(pts[j].lerp(pts[j + 1], min(max(t, 0.0), 1.0)))
        sc.append(scale(s))
    return out, sc


def hull_path(circles, n=48):
    """Outline of a belt wrapped round (cy, cz, r) circles, as 2D points."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        d = (math.cos(a), math.sin(a))
        cy, cz, r = max(circles, key=lambda c: c[0] * d[0] + c[1] * d[1] + c[2])
        pts.append((cy + r * d[0], cz + r * d[1]))
    return pts


class Part:
    def __init__(self, name, mat):
        self.name, self.mat, self.bm = name, mat, bmesh.new()

    def _face(self, vs):
        vs = [v for i, v in enumerate(vs) if v is not vs[i - 1]]
        if len(vs) >= 3 and len(set(vs)) == len(vs):
            self.bm.faces.new(vs)

    def skin(self, rings, caps=True, closed=False):
        """Bridge rings (equal-length point lists) with quads; a ring of one repeated point becomes an apex."""
        vr = []
        for pts in rings:
            same = all((p - pts[0]).length < 1e-9 for p in pts)
            vr.append([self.bm.verts.new(p) for p in (pts[:1] if same else pts)])
        for a, b in list(zip(vr, vr[1:])) + ([(vr[-1], vr[0])] if closed else []):
            n = max(len(a), len(b))
            for i in range(n):
                j = (i + 1) % n
                self._face([a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]])
        if caps and not closed:
            for ring in (vr[0], vr[-1]):
                if len(ring) > 2:
                    self._face(ring)

    def box(self, c, s, bevel=0.0, rot=None, seg=1):
        m = Euler(rot).to_matrix() if rot else Matrix.Identity(3)
        c = Vector(c)
        h = [x / 2 for x in s]
        ring = lambda z: [c + m @ Vector((sx * h[0], sy * h[1], z * h[2])) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        before = set(self.bm.edges)
        self.skin([ring(-1), ring(1)])
        if bevel:
            bmesh.ops.bevel(self.bm, geom=[e for e in self.bm.edges if e not in before], offset=bevel,
                            segments=seg, profile=0.5, affect='EDGES')

    def gusset(self, o, u, v, length, h0, h1, w):
        """Casting rib on a surface: starts at o, runs `length` along u, rises along v from h0 to h1, w thick (base sunk 3 mm)."""
        o, u, v = Vector(o), Vector(u).normalized(), Vector(v).normalized()
        s = u.cross(v) * (w / 2)
        ring = lambda d, h: [o + u * d + v * z + s * k for z, k in ((-0.003, -1), (-0.003, 1), (h, 1), (h, -1))]
        self.skin([ring(0, h0), ring(length, h1)])

    def cyl(self, a, b, r, r2=None, n=12, caps=True):
        a, b = Vector(a), Vector(b)
        u, v, _ = frame(b - a)
        self.skin([circle(a, u, v, r, n), circle(b, u, v, r if r2 is None else r2, n)], caps)

    def bolt(self, c, axis, r=0.006, h=0.005):
        """Hex head sitting on a surface, base at c, pointing along axis."""
        self.cyl(c, Vector(c) + Vector(axis).normalized() * h, r, n=6)

    def lathe(self, o, axis, profile, n=16, closed=False):
        """Revolve [(t along axis, radius)] round the axis through o."""
        u, v, w = frame(axis)
        o = Vector(o)
        self.skin([circle(o + w * t, u, v, r, n) for t, r in profile], closed=closed)

    def sweep(self, path, section, up=None, closed=False, taper=(1.0, 1.0), scales=None):
        """Sweep a 2D section [(a, b)] along a polyline. Frames are parallel-transported, or keep side = `up`.
        `scales` (one per point) multiplies the section size."""
        pts = [Vector(p) for p in path]
        n = len(pts)
        tans = [(pts[(i + 1) % n] if closed or i < n - 1 else pts[i]) - (pts[i - 1] if closed or i else pts[i])
                for i in range(n)]
        total = sum((pts[i] - pts[i - 1]).length for i in range(1, n)) or 1.0
        side, run, rings = frame(tans[0])[0], 0.0, []
        for i, (p, t) in enumerate(zip(pts, tans)):
            t = t.normalized()
            ref = Vector(up) if up is not None else side
            side = (ref - t * ref.dot(t)).normalized()
            bn = t.cross(side)
            run += (p - pts[i - 1]).length if i else 0.0
            k = (taper[0] + (taper[1] - taper[0]) * run / total) * (scales[i] if scales else 1.0)
            rings.append([p + side * a * k + bn * b * k for a, b in section])
        self.skin(rings, not closed, closed)

    def tube(self, path, r, n=10, bend=0.03, r2=None, rings=None):
        """Round hose or pipe along a polyline with filleted corners. rings = (start, end, pitch, depth) adds shallow
        moulded rings (see `ringed`)."""
        sec = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        pts, scales = fillet(path, bend, 2 if r < 0.012 else 3), None
        if rings:
            pts, scales = ringed(pts, *rings)
        self.sweep(pts, sec, taper=(1.0, 1.0 if r2 is None else r2 / r), scales=scales)

    def carve(self, a, b, r, n=24):
        """Cut a round hole (cylinder a..b, radius r) through everything built so far, with an exact boolean."""
        cut = Part("cut", None)
        cut.cyl(a, b, r, n=n)
        objs = []
        for part in (self, cut):
            bmesh.ops.recalc_face_normals(part.bm, faces=part.bm.faces[:])
            me = bpy.data.meshes.new("tmp")
            part.bm.to_mesh(me)
            objs.append(bpy.data.objects.new("tmp", me))
        mod = objs[0].modifiers.new("cut", 'BOOLEAN')
        mod.operation, mod.solver, mod.object = 'DIFFERENCE', 'EXACT', objs[1]
        coll = bpy.context.scene.collection
        for o in objs:
            coll.objects.link(o)
        res = bpy.data.meshes.new_from_object(objs[0].evaluated_get(bpy.context.evaluated_depsgraph_get()))
        self.bm.free()
        cut.bm.free()
        self.bm = bmesh.new()
        self.bm.from_mesh(res)
        for o in objs:
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
        bpy.data.meshes.remove(res)

    def prism(self, poly, o, u, v, depth):
        """Extrude a 2D polygon drawn on the plane (u, v) at o by `depth` along u x v."""
        o, u, v = Vector(o), Vector(u).normalized(), Vector(v).normalized()
        w = u.cross(v)
        self.skin([[o + u * a + v * b + w * d for a, b in poly] for d in (0, depth)])

    def finish(self):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons, quad_method='BEAUTY', ngon_method='EAR_CLIP')
        for f in bm.faces:
            f.smooth = True
        bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > SHARP])
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        return bpy.data.objects.new(self.name, mesh)


PREVIEW = {  # key: (colour, metallic, roughness)
    "cast": ((0.18, 0.18, 0.18), 0.0, 0.7), "alu": ((0.45, 0.45, 0.45), 1.0, 0.4),
    "plastic": ((0.03, 0.03, 0.03), 0.0, 0.6), "rubber": ((0.012, 0.012, 0.012), 0.0, 0.85),
    "steel": ((0.6, 0.6, 0.6), 1.0, 0.35), "heat": ((0.12, 0.10, 0.08), 0.8, 0.7),
    "yellow": ((0.8, 0.58, 0.04), 0.0, 0.5), "white": ((0.62, 0.62, 0.62), 0.0, 0.6),
    "red": ((0.45, 0.03, 0.03), 0.0, 0.5),
}


def preview_material(key):
    col, metal, rough = PREVIEW[key]
    m = bpy.data.materials.new("pd_preview_" + key)
    m.diffuse_color = (*col, 1)
    m.metallic, m.roughness = metal, rough
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*col, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return m


class Scene:
    """Collects Parts by name (prefixed pd_) and turns them into linked, material-assigned objects."""

    def __init__(self, mats):
        self.mats, self.parts = dict(mats or {}), {}

    def part(self, name, key):
        name = "pd_" + name
        if name not in self.parts:
            self.parts[name] = Part(name, key)
        return self.parts[name]

    def finish(self, collection):
        collection = collection or bpy.context.scene.collection
        objs = []
        for p in self.parts.values():
            obj = p.finish()
            if p.mat not in self.mats:
                self.mats[p.mat] = preview_material(p.mat)
            obj.data.materials.append(self.mats[p.mat])
            collection.objects.link(obj)
            objs.append(obj)
        return objs
