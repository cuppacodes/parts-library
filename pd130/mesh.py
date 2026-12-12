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


def superellipse(cy, cz, hy, hz, n=20, p=4.0):
    """2D rounded-square outline (y, z)."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((cy + hy * math.copysign(abs(c) ** (2 / p), c), cz + hz * math.copysign(abs(s) ** (2 / p), s)))
    return out


def fillet(path, bend, k=3):
    """Round the corners of a polyline with quadratic arcs of reach `bend`."""
    pts = [Vector(p) for p in path]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        d = min(bend, (a - p).length / 2, (b - p).length / 2)
        if d < 1e-6 or (p - a).normalized().dot((b - p).normalized()) > 0.999:
            out.append(p)
            continue
        q0, q1 = p + (a - p).normalized() * d, p + (b - p).normalized() * d
        out += [(1 - t) ** 2 * q0 + 2 * t * (1 - t) * p + t * t * q1 for t in (j / k for j in range(k + 1))]
    out.append(pts[-1])
    return out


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

    def sweep(self, path, section, up=None, closed=False, taper=(1.0, 1.0)):
        """Sweep a 2D section [(a, b)] along a polyline. Frames are parallel-transported, or keep side = `up`."""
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
            k = taper[0] + (taper[1] - taper[0]) * run / total
            rings.append([p + side * a * k + bn * b * k for a, b in section])
        self.skin(rings, not closed, closed)

    def tube(self, path, r, n=10, bend=0.03, r2=None):
        """Round hose or pipe along a polyline with filleted corners."""
        sec = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        self.sweep(fillet(path, bend, 2 if r < 0.012 else 3), sec, taper=(1.0, 1.0 if r2 is None else r2 / r))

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
