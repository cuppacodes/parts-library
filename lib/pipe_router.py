"""Pipe and hose routing through a box (an engine bay), so runs clear the engine, radiator, battery, body and each other.

A* over a lazily evaluated 2 cm grid (a cell is free when no obstacle surface is nearer than the pipe radius plus a
gap, and the pipe stays under the bonnet), then string-pulled to the fewest straight runs; tube() rounds the bends.
Points in and out are (x, y, h), h the height over the car's ground plane; obstacles are BVH trees in world space.
Call setup() once with the car's ground z and the box before routing. From the BF Kaddi (cuppacodes/bfkaddi)."""
import heapq
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

STEP = 0.02
GROUND = 0.0  # world z of h 0
LO = HI = None  # the routing box, world space (setup)
NB = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if (i, j, k) != (0, 0, 0)]


def setup(ground, lo, hi):
    """ground: world z of h 0; lo, hi: (x, y, h) corners of the box every run stays inside (e.g. the engine bay)."""
    global GROUND, LO, HI
    GROUND, LO, HI = ground, Vector((lo[0], lo[1], ground + lo[2])), Vector((hi[0], hi[1], ground + hi[2]))


def tree(objs, keep=None):
    """one BVH of the objects' world-space faces (only those whose world centre passes keep(), if given)."""
    verts, polys = [], []
    for ob in objs:
        n = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        polys += [tuple(n + i for i in p.vertices) for p in ob.data.polygons
                  if keep is None or keep(ob.matrix_world @ p.center)]
    return BVHTree.FromPolygons(verts, polys)


def run_tree(pts, r):
    """(KD tree of a routed run's points, its radius): later runs keep clear of it."""
    pts = [Vector((p[0], p[1], GROUND + p[2])) for p in pts]
    dense = [a.lerp(b, k / 8) for a, b in zip(pts, pts[1:]) for k in range(8)] + [pts[-1]]
    kd = KDTree(len(dense))
    for i, p in enumerate(dense):
        kd.insert(p, i)
    kd.balance()
    return kd, r


def route(a, b, r, trees, da=None, db=None, avoid=(), ceiling=None, gap=0.012, stub=0.05, keep_out=()):
    """points (x, y, h) for a pipe of radius r from a to b. da / db: unit (x, y, h) directions the pipe leaves a and
    arrives at b along (it runs `stub` straight out of each end first). ceiling(y) -> highest h the pipe may touch.
    avoid: run_tree()s of pipes already placed. keep_out: ((x, y, h) low, high) boxes no run may cross.
    Returns None when there is no way through."""
    A, B = Vector((a[0], a[1], GROUND + a[2])), Vector((b[0], b[1], GROUND + b[2]))
    sa = A + Vector(da) * stub if da else A
    sb = B + Vector(db) * stub if db else B

    def clear(p, rr):
        if not all(LO[i] <= p[i] <= HI[i] for i in range(3)):
            return False
        if ceiling and p.z + r > GROUND + ceiling(p.y):
            return False
        q = (p.x, p.y, p.z - GROUND)
        if any(all(lo[i] - rr <= q[i] <= hi[i] + rr for i in range(3)) for lo, hi in keep_out):
            return False
        if any(t.find_nearest(p, rr)[0] is not None for t in trees):
            return False
        for kd, rk in avoid:
            co, _, d = kd.find(p)
            if co is not None and d < rr + rk:
                return False
        return True

    cache = {}

    def pos(c):
        return LO + Vector(c) * STEP

    def free(c):
        if c not in cache:
            cache[c] = clear(pos(c), r + gap)
        return cache[c]

    def cell(p):
        return tuple(round(v) for v in (p - LO) / STEP)

    def nearest_free(p):
        c0 = cell(p)
        best = None
        for d in range(0, 5):
            for c in ((c0[0] + i, c0[1] + j, c0[2] + k) for i in range(-d, d + 1) for j in range(-d, d + 1) for k in range(-d, d + 1)):
                if max(abs(c[0] - c0[0]), abs(c[1] - c0[1]), abs(c[2] - c0[2])) == d and free(c):
                    if best is None or (pos(c) - p).length < (pos(best) - p).length:
                        best = c
            if best:
                return best
        return None

    s, e = nearest_free(sa), nearest_free(sb)
    if s is None or e is None:
        print("[router] no free cell near the", "start" if s is None else "end", tuple(round(v, 3) for v in (sa if s is None else sb)), flush=True)
        return None
    goal = pos(e)
    g, came, heap, done = {s: 0.0}, {}, [((pos(s) - goal).length, s)], set()
    while heap:
        _, c = heapq.heappop(heap)
        if c == e:
            break
        if c in done:
            continue
        done.add(c)
        if len(done) > 150000:
            print("[router] gave up after", len(done), "cells", flush=True)
            return None
        for d in NB:
            n = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
            if n in done or not free(n):
                continue
            cost = g[c] + STEP * math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
            if cost < g.get(n, 1e9):
                g[n], came[n] = cost, c
                heapq.heappush(heap, (cost + (pos(n) - goal).length, n))
    else:
        print("[router] no way through:", len(done), "cells reachable from the start", flush=True)
        return None
    path, c = [e], e
    while c != s:
        c = came[c]
        path.append(c)
    pts = [sa] + [pos(c) for c in reversed(path)] + [sb]

    def visible(p, q):  # samples near the two ends may touch what the pipe plugs onto
        n = max(1, int((q - p).length / 0.01))
        return all(clear(x, r + gap * 0.5) for x in (p.lerp(q, k / n) for k in range(n + 1))
                   if (x - sa).length > 0.03 and (x - sb).length > 0.03)

    way, i = [pts[0]], 0
    while i < len(pts) - 1:
        j = len(pts) - 1
        while j > i + 1 and not visible(pts[i], pts[j]):
            j -= 1
        way.append(pts[j])
        i = j
    out = ([A] if da else []) + way + ([B] if db else [])
    return [(p.x, p.y, p.z - GROUND) for p in out]


def spot(pref, r, half, trees, ceiling=None, gap=0.012):
    """nearest (x, y, h) to pref where an upright cylinder of radius r and half-height `half` fits, or None."""
    P = Vector((pref[0], pref[1], GROUND + pref[2]))

    def fits(c):
        for k in range(-2, 3):
            q = c + Vector((0, 0, half * k / 2))
            if not all(LO[i] <= q[i] <= HI[i] for i in range(3)) or any(t.find_nearest(q, r + gap)[0] is not None for t in trees):
                return False
            for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
                if any(t.find_nearest(q + Vector((dx, dy, 0)), gap)[0] is not None for t in trees):
                    return False
        return not ceiling or c.z + half + gap <= GROUND + ceiling(c.y)
    for d in range(0, 8):
        best = None
        for i in range(-d, d + 1):
            for j in range(-d, d + 1):
                for k in range(-d, d + 1):
                    if max(abs(i), abs(j), abs(k)) != d:
                        continue
                    c = P + Vector((i, j, k)) * STEP
                    if fits(c) and (best is None or (c - P).length < (best - P).length):
                        best = c
        if best:
            return (best.x, best.y, best.z - GROUND)
    return None


if __name__ == "__main__":  # blender -b --python pipe_router.py: route round a box in the way
    setup(0.0, (-0.5, -0.5, 0.0), (0.5, 0.5, 1.0))
    c = [Vector((x, y, z)) for x in (-0.15, 0.15) for y in (-0.15, 0.15) for z in (0.2, 0.8)]
    cube = BVHTree.FromPolygons(c, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    pts = route((-0.4, 0.0, 0.5), (0.4, 0.0, 0.5), 0.02, [cube])
    assert pts and (Vector(pts[0]) - Vector((-0.4, 0, 0.5))).length < 0.03 and (Vector(pts[-1]) - Vector((0.4, 0, 0.5))).length < 0.03, pts
    dense = [Vector(a).lerp(Vector(b), k / 20) for a, b in zip(pts, pts[1:]) for k in range(21)]
    assert all(cube.find_nearest(q, 0.02)[0] is None for q in dense), "a run cuts the box"
    print("[pipe_router] ok:", len(pts), "points", [tuple(round(v, 3) for v in q) for q in pts])
