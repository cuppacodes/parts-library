"""GM Detroit Diesel 6-71: a two-stroke straight six, the way GM shipped it in the 1940s, in GM Diesel green enamel.
No badges or lettering (the chrome data plate on the rocker cover is blank).

What is drawn: the cast block with its pan rail, crankcase ribs and six air-box hand-hole covers on the right; the oil
pan; the round flywheel housing behind with the gear-train lobe; the cylinder head with six exhaust port flanges; a
two-piece rocker cover (lower band, bead, domed upper) with three hold-down nuts, a breather and its draft tube, the oil
filler and a blank data plate. On the left: the ribbed Roots blower on its adapter, with end plates, the rear drive, the
governor housing (spring housing, throttle lever) and fuel pump at its front, the bellcrank and throttle rods, the
control link into the rocker cover, the flared air inlet and a tall oil-bath air cleaner (oil cup, screened intake, rain
cap, wing nut), the oil cooler with its filter, the starter with solenoid, the dipstick with its ring and the oil filler
tube. On the right: the cast exhaust log with six short ports, its rear outlet flange and studs, the water manifold on
six necks to the thermostat housing and outlet elbow, two fuel filters (one with a sediment bowl) and the fuel lines,
the dynamo on hinge lugs with its adjusting arm. At the front: the end plate, crank front cover, harmonic balancer and
two-groove crank pulley, the water pump with its inlet neck and fan pulley (two belts from the crank, one on to the
dynamo), and a four-blade fan with twisted, cambered blades.

build(b, mats, q=1.0, at=Matrix()) draws it into a lib/geo.py Builder `b` at detail q: 2.0 VERY HIGH (up close only;
the finest bits are drawn at q >= 1.5), 1 HIGH, 0.5 MEDIUM, 0.25 LOW.
Frame, metres: origin on the crank axis at the block's rear face, +y forward along the crank, z up, x right (the blower
on -x). Envelope: x -0.48..0.29 (air cleaner rain cap to dynamo), y -0.07..0.73 (flywheel housing and throttle rod to
fan), z -0.13..0.53. `at` places it.
Not included (a vehicle's own glue): engine mounts, radiator hoses (top from the thermostat elbow at x 0, y 0.58,
z 0.48 forward; bottom from the water pump neck at x 0.07, y 0.62, z 0.19), the exhaust downpipe from the log's rear
outlet (x 0.165, y 0.06, z 0.29, r 0.032).

Material keys (`mats` maps them; a key left out gets a plain preview material): engine (the enamel), galv (pulleys,
caps, nuts, filter bowl, fuel lines), rubber (belts, fan, dynamo, starter, the air cleaner's intake screen), chrome
(data plate, throttle rods).
Tris: ~13.2k VERY HIGH, ~4.0k HIGH, ~1.9k MEDIUM, ~0.85k LOW.

Self-check: blender -b --python engines/detroit_6071.py
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from geo import S, bend, frame, hull2, oface, prism  # noqa: E402

PREVIEW = {"engine": (0.05, 0.16, 0.08), "galv": (0.55, 0.56, 0.55), "rubber": (0.02, 0.02, 0.02),
           "chrome": (0.8, 0.8, 0.82)}
LEN, DECK, HEAD = 0.56, 0.30, 0.385  # block length, block deck z, head top z
CYL = [0.06 + 0.088 * i for i in range(6)]  # cylinder centres along y
BX, BZ0, BZ1, BR = -0.215, 0.19, 0.29, 0.075  # Roots blower: x, lower and upper rotor z, lobe radius
AC = (-0.405, 0.28)  # oil-bath air cleaner axis (x, y)
LOG = (0.165, 0.29, 0.032)  # exhaust log axis x, z and radius
PUMP, DYN = (0.0, 0.24), (0.23, 0.215)  # water pump / fan and dynamo axes (x, z); the crank is at (0, 0)
BELT = (0.652, 0.668, 0.684)  # belt planes (y): crank to fan pulley (a matched pair), fan pulley to dynamo
Y, X, Z = V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))


def _mat(mats, key):
    if mats and mats.get(key):
        return mats[key]
    m = bpy.data.materials.get("d6071_" + key) or bpy.data.materials.new("d6071_" + key)
    m.diffuse_color = (*PREVIEW[key], 1.0)
    return m


def build(b, mats=None, q=1.0, at=Matrix()):
    keep = b.xform
    b.xform = (keep or Matrix()) @ at
    _draw(b, {key: _mat(mats, key) for key in PREVIEW}, q)
    b.xform = keep


# ---------------------------------------------------------------------------------------------- shape helpers
def _S(n, q, lo=4):
    """segments for detail q, growing no further than 1.5x HIGH: VERY HIGH adds parts, not facets."""
    return S(n, min(q, 1.5), lo)


def _ring(c, n, r, segs):
    """points round axis n at c (the same ring geo's cyl and tube start with)."""
    u, w = frame(V(n))
    return [V(c) + (u * math.cos(a) + w * math.sin(a)) * r for a in (2 * math.pi * k / segs for k in range(segs))]


def _lathe(b, prof, base, axis, mat, segs, cap0=False, cap1=False, smooth=None, mats=None):
    """surface of revolution through prof [(radius, height)] along axis from base. Bands that are nearly flat
    annuli (machined faces) shade flat, the rest smooth, unless smooth is given. cap0 / cap1 close the first / last
    ring flat. mats: one per band. Normals sit on the right of the profile's travel (up the outside, in across the
    top)."""
    base, ax = V(base), V(axis).normalized()
    rings = [_ring(base + ax * h, ax, r, segs) for r, h in prof]
    C, L = 2 * math.pi * max(r for r, _ in prof), 0.0
    for i in range(len(prof) - 1):
        (r0, h0), (r1, h1) = prof[i], prof[i + 1]
        dl = math.hypot(r1 - r0, h1 - h0)
        sm = abs(h1 - h0) > 0.1 * abs(r1 - r0) if smooth is None else smooth
        m, A, B = mats[i] if mats else mat, rings[i], rings[i + 1]
        for k in range(segs):
            j = (k + 1) % segs
            u0, u1 = C * k / segs, C * (k + 1) / segs
            if r0 < 1e-6:
                b.face([A[k], B[j], B[k]], [(u0, L), (u1, L + dl), (u0, L + dl)], m, smooth=sm)
            elif r1 < 1e-6:
                b.face([A[k], A[j], B[k]], [(u0, L), (u1, L), (u0, L + dl)], m, smooth=sm)
            else:
                b.face([A[k], A[j], B[j], B[k]], [(u0, L), (u1, L), (u1, L + dl), (u0, L + dl)], m, smooth=sm)
        L += dl
    for on, i in ((cap0, 0), (cap1, -1)):
        r = prof[i][0]
        if on and r > 1e-6:
            uv = [(r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
            pts = rings[i] if i else rings[i][::-1]
            b.face(pts, uv if i else uv[::-1], (mats[i] if mats else mat) if i == 0 else (mats[-1] if mats else mat))


def _hex(b, p, n, mat, q, r=0.007, h=0.006):
    """hex nut or bolt head on the surface point p facing n: sunk 1 mm, no hidden underside; big ones chamfered at
    q >= 1.5."""
    prof = [(r, -0.001), (r, h)] if q < 1.5 or r < 0.008 else [(r, -0.001), (r, h - 0.0015), (r * 0.8, h)]
    _lathe(b, prof, p, n, mat, 6, cap1=True, smooth=False)


def _stud(b, p, n, mat, q, r=0.006, h=0.005):
    """nut on a stud: the nut, and at q >= 1.5 the stud's end standing out of it."""
    _hex(b, p, n, mat, q, r, h)
    if q >= 1.5:
        _lathe(b, [(r * 0.45, h - 0.001), (r * 0.45, h + 0.004)], p, n, mat, 6, cap1=True)


def _se(v, n):
    return math.copysign(abs(v) ** (2 / n), v)


def _loft(b, o, U, W, N, n, stations, segs, mat, top=True, bottom=False, mats=None):
    """stack of rounded rectangles (superellipses |u/a|^n + |w/c|^n = 1 in the plane o + U u + W w) at heights h along
    N, given as stations [(a, c, h)] or [(a, c, h, n)] (own exponent: a rectangle can flow into a circle), each
    bridged to the next: smooth walls and shoulders, flat steps, flat top (and bottom)."""
    o, U, W, N = V(o), V(U).normalized(), V(W).normalized(), V(N).normalized()
    ts = [2 * math.pi * k / segs for k in range(segs)]
    rings = [[o + U * (st[0] * _se(math.cos(t), st[3] if len(st) > 3 else n)) +
              W * (st[1] * _se(math.sin(t), st[3] if len(st) > 3 else n)) + N * st[2] for t in ts] for st in stations]
    s = [0.0]
    for k in range(segs):
        s.append(s[-1] + (rings[0][(k + 1) % segs] - rings[0][k]).length)
    for i in range(len(stations) - 1):
        a0, h0, a1, h1 = stations[i][0], stations[i][2], stations[i + 1][0], stations[i + 1][2]
        wall = abs(h1 - h0) > 0.5 * abs(a1 - a0)
        for k in range(segs):
            j = (k + 1) % segs
            pts = [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]]
            d = sum(pts, V()) / 4 - o
            oface(b, pts, [(s[k], h0), (s[k + 1], h0), (s[k + 1], h1), (s[k], h1)], mats[i] if mats else mat,
                  d - N * d.dot(N) if wall else (N if a1 < a0 else -N), smooth=abs(h1 - h0) > 0.1 * abs(a1 - a0))
    uv = lambda ring: [((p - o).dot(U), (p - o).dot(W)) for p in ring]
    if top:
        oface(b, rings[-1], uv(rings[-1]), mats[-1] if mats else mat, N, smooth=False)
    if bottom:
        oface(b, rings[0], uv(rings[0]), mats[0] if mats else mat, -N, smooth=False)


def _cover(b, o, U, W, N, a, c, n, wall, R, Rn, segs, ks, mat, **kw):
    """rounded-rectangle casting: walls `wall` high, then a shoulder of radii R (across) and Rn (up) to a flat top."""
    st = [(a, c, 0.0), (a, c, wall)]
    for k in range(1, ks + 1):
        ph = math.pi / 2 * k / ks
        st.append((a - R * (1 - math.cos(ph)), c - R * (1 - math.cos(ph)), wall + Rn * math.sin(ph)))
    _loft(b, o, U, W, N, n, st, segs, mat, **kw)


def _slab(b, outline, o, U, W, t, mat, back=False, smooth=False, skip=None):
    """flat casting: the 2D outline (u, w) on the plane o + U u + W w, its face at +t along N = U x W, edges back to
    the plane (smooth: rounded outlines), a back face if `back`. skip(p, q) drops the edge from p to q."""
    o, U, W = V(o), V(U).normalized(), V(W).normalized()
    N = U.cross(W)
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1])) < 0:
        outline = outline[::-1]
    lo = [o + U * x + W * y for x, y in outline]
    hi = [p + N * t for p in lo]
    b.face(hi, [tuple(p) for p in outline], mat)
    if back:
        b.face(lo[::-1], [tuple(p) for p in outline[::-1]], mat)
    L = 0.0
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        d = (lo[j] - lo[i]).length
        if not (skip and skip(outline[i], outline[j])):
            b.face([lo[i], lo[j], hi[j], hi[i]], [(L, 0), (L + d, 0), (L + d, t), (L, t)], mat, smooth=smooth)
        L += d


def _circ(cx, cz, r, segs):
    return [(round(cx + r * math.cos(2 * math.pi * k / segs), 5), round(cz + r * math.sin(2 * math.pi * k / segs), 5))
            for k in range(segs)]


def _stadium(cx, z0, z1, r, n):
    """closed (x, z) outline of two rotor lobes: semicircles of r round (cx, z1) on top and (cx, z0) below."""
    return ([(cx + r * math.cos(math.pi * k / n), z1 + r * math.sin(math.pi * k / n)) for k in range(n + 1)] +
            [(cx + r * math.cos(math.pi + math.pi * k / n), z0 + r * math.sin(math.pi + math.pi * k / n))
             for k in range(n + 1)])


def _fin(b, c, th, r, h, y0, y1, mat, ends=False):
    """a rib along y standing radially (angle th in x-z) on a round surface of radius r about c (x, z); its ends
    butt against end plates unless `ends`."""
    rd, tg = V((math.cos(th), 0, math.sin(th))), V((math.sin(th), 0, -math.cos(th)))
    R = Matrix((tg, Y, rd)).transposed().to_4x4()
    mid = V((c[0], (y0 + y1) / 2, c[1])) + rd * (r + h / 2 - 0.001)
    b.box(mid, (0.004, y1 - y0, h + 0.002), mat, rot=R, skip=("-z",) if ends else ("-z", "-y", "+y"))


def _pulley(b, x, z, r, y0, grooves, q, mat, hub=0.45):
    """belt pulley on +y from y0: V grooves at the belt planes at q >= 1.5, a plain rim below."""
    if q >= 1.5:
        prof = [(r * hub, y0), (r, y0)]
        for g in grooves:
            prof += [(r, g - 0.0075), (r - 0.009, g), (r, g + 0.0075)]
        y1 = grooves[-1] + 0.01
        prof += [(r, y1), (r * hub, y1), (r * hub, y1 + 0.006)]
        _lathe(b, prof, (x, 0, z), Y, mat, _S(12, q, 8), cap1=True)
    else:
        _lathe(b, [(r, y0), (r, grooves[-1] + 0.01)], (x, 0, z), Y, mat, _S(12, q, 8), cap0=True, cap1=True)


def _belt(b, pulleys, y, q, mat):
    """V-belt round pulleys [((x, z), r)] in the plane y: in the grooves at q >= 1.5, on the rims below."""
    off = -0.003 if q >= 1.5 else 0.004
    n = _S(8, q, 6)
    ring = hull2([(round(px + (r + off) * math.cos(t), 5), round(pz + (r + off) * math.sin(t), 5))
                  for (px, pz), r in pulleys for t in (2 * math.pi * i / n for i in range(n))])
    b.tube([V((x, y, z)) for x, z in ring], 0.0055, mat, segs=6 if q >= 1.5 else 4, closed=True)


# ---------------------------------------------------------------------------------------------- the engine
def _draw(b, m, q):
    _block(b, m, q)
    _top(b, m, q)
    _blower(b, m, q)
    _cleaner(b, m, q)
    _exhaust(b, m, q)
    _front(b, m, q)
    _fan(b, m, q)
    _right(b, m, q)
    _left(b, m, q)


def _block(b, m, q):
    eng, galv = m["engine"], m["galv"]
    # block (its ends and deck are covered by the flywheel housing, front plate and head), pan rail, oil pan
    b.box((0, LEN / 2, (DECK - 0.01) / 2), (0.24, LEN, DECK + 0.01), eng, skip=("-y", "+y", "-z", "+z"))
    b.box((0, LEN / 2, -0.015), (0.27, LEN, 0.01), eng, skip=("-y",))
    pan = [(0.112, -0.02), (0.11, -0.088), (0.1, -0.11), (0.085, -0.118), (-0.085, -0.118), (-0.1, -0.11),
           (-0.11, -0.088), (-0.112, -0.02)]
    _slab(b, [(x, z) for x, z in pan], (0, 0.545, 0), X, Z, 0.525, eng, back=True,
          skip=lambda p, r: p[1] > -0.021 and r[1] > -0.021)
    if q >= 1.5:
        _hex(b, (0.0, 0.1, -0.118), -Z, galv, q, 0.009, 0.007)  # drain plug
    if q >= 0.5:  # crankcase ribs between the cylinders, right side
        for y in [(a + c) / 2 for a, c in zip(CYL, CYL[1:])]:
            b.box((0.124, y, 0.04), (0.008, 0.012, 0.1), eng, skip=("-x", "-z"))
        for y in CYL:  # air box hand-hole covers, right side
            if q >= 1.5:
                _cover(b, (0.12, y, 0.172), Y, Z, X, 0.028, 0.023, 4, 0.003, 0.0015, 0.0015, 12, 1, eng)
                for dz in (-0.013, 0.013):
                    _hex(b, (0.1245, y, 0.172 + dz), X, galv, q, 0.005, 0.004)
            else:
                b.box((0.1215, y, 0.172), (0.003, 0.054, 0.044), eng, skip=("-x",))
        if q >= 1.5:  # core plugs under the exhaust log
            for i in (0, 2, 4):
                _lathe(b, [(0.013, -0.001), (0.013, 0.002)], (0.12, (CYL[i] + CYL[i + 1]) / 2, 0.232), X, eng, 12,
                       cap1=True)
    # flywheel housing: the bell with the starter boss and the gear-train lobe over the blower drive
    out = hull2(_circ(0, 0.08, 0.195, _S(16, q, 8)) + _circ(-0.19, -0.02, 0.06, _S(8, q, 6)) +
                _circ(BX, 0.27, 0.06, _S(10, q, 6)) + _circ(0.05, 0.25, 0.05, _S(8, q, 6)))
    _slab(b, [(z, x) for x, z in out], (0, -0.07, 0), Z, X, 0.07, eng, back=True, smooth=True)
    if q >= 1.5:  # its bolts on the front face, round the rim outside the block
        for k in range(28):
            t = 2 * math.pi * k / 28
            x, z = 0.18 * math.cos(t), 0.08 + 0.18 * math.sin(t)
            if (abs(x) > 0.135 or z < -0.025) and math.hypot(x + 0.19, z + 0.02) > 0.07 and abs(z - 0.04) > 0.02:
                _hex(b, (x, 0.0, z), Y, galv, q, 0.0055, 0.005)
    # front end plate
    fo = hull2(_circ(-0.11, -0.0, 0.02, 6) + _circ(0.11, -0.0, 0.02, 6) + _circ(-0.11, 0.28, 0.02, 6) +
               _circ(0.11, 0.28, 0.02, 6))
    _slab(b, [(z, x) for x, z in fo], (0, 0.56, 0), Z, X, 0.012, eng)
    if q >= 1.5:
        for x, z in [(sx * 0.115, z) for sx in (-1, 1) for z in (0.0, 0.1, 0.2)] + [(-0.115, 0.285), (-0.05, 0.285)]:
            _hex(b, (x, 0.572, z), Y, galv, q, 0.005, 0.004)
    # lifting eyes: front left on the end plate, rear right on the flywheel housing's lobe
    for x, y0, z0 in ((-0.085, 0.561, 0.299), (0.05, -0.04, 0.299)):
        if q >= 1.5:
            b.box((x, y0 + 0.005, z0 + 0.008), (0.026, 0.01, 0.018), eng, skip=("-z",))
            b.tube([V((x + 0.011 * math.sin(2 * math.pi * k / 12), y0 + 0.005, z0 + 0.028 + 0.011 * math.cos(2 * math.pi * k / 12)))
                    for k in range(12)], 0.0035, eng, segs=6, closed=True)
        elif q >= 1.0:
            tongue = [(-0.012, 0), (0.012, 0), (0.012, 0.022), (0.006, 0.034), (-0.006, 0.034), (-0.012, 0.022)]
            _slab(b, tongue, (x, y0 + 0.01, z0), X, Z, 0.01, eng, back=True)


def _top(b, m, q):
    """cylinder head, two-piece rocker cover and what sits on it."""
    eng, galv, chrome = m["engine"], m["galv"], m["chrome"]
    b.box((0, LEN / 2, (DECK + HEAD) / 2), (0.25, LEN, HEAD - DECK), eng, skip=("-z",))
    # rocker cover: base flange, lower band, bead, domed upper cover
    o, top = V((0, 0.27, 0)), 0.494
    st = [(0.127, 0.262, HEAD), (0.127, 0.262, HEAD + 0.007), (0.12, 0.255, HEAD + 0.007), (0.12, 0.255, 0.432)]
    if q >= 1.0:
        st += [(0.124, 0.259, 0.432), (0.124, 0.259, 0.439), (0.12, 0.255, 0.439)]
    st.append((0.12, 0.255, 0.446))
    ks = _S(3, q, 1)
    for k in range(1, ks + 1):
        ph = math.pi / 2 * k / ks
        st.append((0.12 - 0.03 * (1 - math.cos(ph)), 0.255 - 0.03 * (1 - math.cos(ph)), 0.446 + 0.048 * math.sin(ph)))
    _loft(b, o, X, Y, Z, 6, st, _S(14, q, 8), eng)
    # hold-down nuts, data plate (blank), oil filler, breather with its draft tube down the back left
    for y in (0.09, 0.27, 0.45):
        if q >= 1.5:
            _lathe(b, [(0.017, top - 0.001), (0.017, top + 0.003)], (0, y, 0), Z, galv, 16, cap1=True)
        if q >= 1.0:
            _stud(b, (0, y, top + (0.003 if q >= 1.5 else 0)), Z, galv, q, 0.011, 0.009)
    if q >= 0.5:
        _slab(b, [(-0.025, -0.045), (0.025, -0.045), (0.025, 0.045), (-0.025, 0.045)], (0, 0.36, top), X, Y, 0.0015,
              chrome)
        if q >= 1.5:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    _lathe(b, [(0.003, top), (0.003, top + 0.0025), (0.0, top + 0.0035)], (sx * 0.02, 0.36 + sy * 0.039, 0), Z,
                           chrome, 8)
        sg = _S(8, q, 6)
        _lathe(b, [(0.017, top - 0.002), (0.017, top + 0.02)], (-0.055, 0.455, 0), Z, eng, sg)
        if q < 1.0:
            _lathe(b, [(0.025, top + 0.02), (0.025, top + 0.03)], (-0.055, 0.455, 0), Z, galv, sg, cap0=True, cap1=True)
        else:
            _lathe(b, [(0.025, top + 0.02), (0.025, top + 0.028), (0.019, top + 0.034), (0.0, top + 0.036)],
                   (-0.055, 0.455, 0), Z, galv, sg, cap0=True)
            _lathe(b, [(0.02, top - 0.002), (0.02, top + 0.016)], (0.045, 0.075, 0), Z, eng, sg)
            _lathe(b, [(0.026, top + 0.016), (0.026, top + 0.024), (0.02, top + 0.031), (0.0, top + 0.033)],
                   (0.045, 0.075, 0), Z, galv, sg, cap0=True)
            path = bend([V((0.03, 0.075, top + 0.009)), V((-0.11, 0.075, top + 0.009)), V((-0.137, 0.04, 0.44)),
                         V((-0.137, 0.025, 0.12))], 0.025, 2 if q < 1.5 else 4)
            b.tube(path, 0.007, eng, segs=_S(5, q, 5))
    if q >= 1.5:  # bolts down the rocker cover flange
        for i in range(7):
            for sx in (-1, 1):
                _hex(b, (sx * 0.1235, 0.06 + 0.07 * i, HEAD + 0.007), Z, galv, q, 0.004, 0.004)


def _blower(b, m, q):
    eng, galv, chrome = m["engine"], m["galv"], m["chrome"]
    nh = _S(8, q, 3)
    prism(b, _stadium(BX, BZ0, BZ1, BR, nh), 0.065, 0.475, eng, caps=False)
    for y0, y1 in ((0.045, 0.065), (0.475, 0.495)):  # end plates
        prism(b, _stadium(BX, BZ0, BZ1, BR + 0.008, nh), y0, y1, eng)
    if q >= 0.5:  # ribs along the case
        ths = [65, 100, 135, 165] if q >= 1.0 else [100, 165]
        for th in ths:
            _fin(b, (BX, BZ1), math.radians(th), BR, 0.006, 0.065, 0.475, eng)
            _fin(b, (BX, BZ0), math.radians(360 - th), BR, 0.006, 0.065, 0.475, eng)
    b.box((-0.131, 0.27, 0.24), (0.022, 0.39, 0.16), eng, skip=("+x", "-x"))  # adapter to the block
    # rear: drive support into the flywheel housing's gear-train lobe, lower rotor bearing cap
    _lathe(b, [(0.035, 0.0), (0.035, 0.045)] if q < 1.5 else [(0.045, 0.0), (0.045, 0.006), (0.035, 0.006), (0.035, 0.045)],
           (BX, 0, BZ1), Y, eng, _S(12, q, 6))
    if q >= 1.5:
        _lathe(b, [(0.03, -0.001), (0.03, 0.007), (0.024, 0.011)], (BX, 0.045, BZ0), -Y, eng, 16, cap1=True)
        for y, n in ((0.045, -Y), (0.495, Y)):  # end plate bolts
            for th in (20, 90, 160, 200, 270, 340):
                c = BZ1 if th < 180 else BZ0
                p = V((BX + (BR + 0.0015) * math.cos(math.radians(th)), y, c + (BR + 0.0015) * math.sin(math.radians(th))))
                _hex(b, p, n, galv, q, 0.0055, 0.0045)
        for y in (0.11, 0.2, 0.34, 0.43):  # adapter bolts
            _hex(b, (-0.131, y, 0.32), Z, galv, q, 0.005, 0.004)
            _hex(b, (-0.131, y, 0.16), -Z, galv, q, 0.005, 0.004)
    # governor housing on the front end plate, its spring housing; fuel pump below it
    sg = _S(12, q, 8)
    if q >= 0.5:
        _cover(b, (-0.222, 0.495, 0.268), X, Z, Y, 0.045, 0.065, 4, 0.026, 0.012, 0.012, sg, 2 if q >= 1.5 else 1, eng)
    else:
        b.box((-0.222, 0.514, 0.268), (0.09, 0.038, 0.13), eng, skip=("-y",))
    if q >= 0.5:
        if q >= 1.5:
            _lathe(b, [(0.016, 0.53), (0.016, 0.562), (0.019, 0.562), (0.019, 0.572), (0.013, 0.577)], (-0.235, 0, 0.29),
                   Y, eng, 12, cap1=True, mats=[eng, galv, galv, galv])
        else:
            _lathe(b, [(0.016, 0.53), (0.016, 0.572)], (-0.235, 0, 0.29), Y, eng, 8, cap1=True)
        _lathe(b, [(0.03, 0.495), (0.03, 0.524), (0.027, 0.524), (0.027, 0.534)], (BX, 0, 0.165), Y, eng, _S(10, q, 6),
               cap1=True)
        if q >= 1.5:
            for sx in (-1, 1):  # fuel line unions on the pump
                _hex(b, (BX + sx * 0.029, 0.51, 0.165), sx * X, galv, q, 0.006, 0.008)
    if q >= 1.5:
        _cover(b, (-0.222, 0.51, 0.332), X, Y, Z, 0.032, 0.012, 4, 0.004, 0.003, 0.003, 12, 1, eng)  # top cover
        for sx in (-1, 1):
            for sz in (-1, 1):
                _hex(b, (-0.222 + sx * 0.022, 0.533, 0.268 + sz * 0.042), Y, galv, q, 0.004, 0.004)
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2
            _hex(b, (BX + 0.02 * math.cos(t), 0.534, 0.165 + 0.02 * math.sin(t)), Y, galv, q, 0.0035, 0.003)
    if q >= 1.0:
        # throttle: lever on the governor, bellcrank on a post on the end plate, link and the rod back to the cab
        _lathe(b, [(0.01, 0.0), (0.01, 0.012)], (-0.266, 0.515, 0.29), -X, eng, 8, cap1=True)
        b.bar(V((-0.28, 0.515, 0.29)), V((-0.281, 0.541, 0.326)), 0.01, 0.004, galv, up=X)
        p = V((-0.29, 0.485, 0.385))
        b.bar(V((-0.29, 0.485, 0.322)), p, 0.012, 0.008, eng, up=Y)
        a, c = p + V((-0.006, -0.022, 0.02)), p + V((-0.006, 0.025, -0.013))
        b.bar(p + V((-0.006, 0, 0)), a, 0.008, 0.004, galv, up=X)
        b.bar(p + V((-0.006, 0, 0)), c, 0.008, 0.004, galv, up=X)
        _lathe(b, [(0.005, -0.007), (0.005, 0.01)], p, -X, galv, 6, cap0=True, cap1=True)
        b.tube([a + V((-0.004, 0, 0)), V((a.x - 0.004, -0.045, a.z))], 0.003, chrome, segs=_S(6, q, 4))
        b.bar(V((-0.255, -0.04, 0.305)), V((-0.296, -0.04, a.z)), 0.012, 0.006, eng, up=Y)  # its stay on the housing
        b.tube([c + V((-0.004, 0, 0)), V((-0.285, 0.541, 0.326))], 0.0025, chrome, segs=_S(6, q, 4))
        # governor to the injector control tube: the link housing into the rocker cover's lower band
        b.tube(bend([V((-0.215, 0.518, 0.32)), V((-0.205, 0.514, 0.385)), V((-0.115, 0.49, 0.415))], 0.03,
                    2 if q >= 1.5 else 1), 0.009, eng, segs=_S(5, q, 5))


def _cleaner(b, m, q):
    """oil-bath air cleaner beside the blower on a flared inlet: oil cup, body, screened intake, rain cap, wing nut."""
    eng, galv, rub = m["engine"], m["galv"], m["rubber"]
    base = (AC[0], AC[1], 0)
    if q >= 1.5:
        prof = [(0.0, 0.085), (0.052, 0.085), (0.058, 0.089), (0.06, 0.098), (0.06, 0.153), (0.066, 0.154), (0.067, 0.16),
                (0.066, 0.166), (0.062, 0.167), (0.062, 0.39), (0.06, 0.396),
                (0.053, 0.398), (0.053, 0.427), (0.07, 0.427), (0.073, 0.43), (0.073, 0.436), (0.068, 0.446),
                (0.05, 0.458), (0.025, 0.464), (0.0, 0.466)]
        screen = (11, 12)
    elif q >= 1.0:
        prof = [(0.0, 0.085), (0.056, 0.085), (0.06, 0.098), (0.06, 0.155), (0.066, 0.155), (0.066, 0.167),
                (0.062, 0.167), (0.062, 0.395), (0.053, 0.398), (0.053, 0.428), (0.073, 0.428), (0.073, 0.437),
                (0.05, 0.458), (0.0, 0.465)]
        screen = (8, 9)
    elif q >= 0.5:
        prof = [(0.0, 0.085), (0.06, 0.085), (0.06, 0.16), (0.062, 0.16), (0.062, 0.398), (0.053, 0.398),
                (0.053, 0.428), (0.073, 0.428), (0.073, 0.437), (0.0, 0.465)]
        screen = (5, 6)
    else:
        prof = [(0.0, 0.085), (0.062, 0.085), (0.062, 0.398), (0.053, 0.398), (0.053, 0.428), (0.073, 0.428),
                (0.0, 0.46)]
        screen = (3, 4)
    mats = [rub if screen[0] <= i < screen[1] else eng for i in range(len(prof) - 1)]
    _lathe(b, prof, base, Z, eng, _S(10, q, 6), mats=mats)
    # flared inlet from the blower's outer face (a flange on it) to the round neck into the cleaner
    st = [(0.09, 0.05, 0.0, 6), (0.09, 0.05, 0.006, 6), (0.08, 0.044, 0.006, 6), (0.058, 0.042, 0.022, 4),
          (0.038, 0.038, 0.042, 2.0), (0.038, 0.038, 0.06, 2.0)] if q >= 1.0 else \
         [(0.085, 0.05, 0.0, 6), (0.038, 0.038, 0.04, 2.0), (0.038, 0.038, 0.06, 2.0)]
    _loft(b, (BX - BR + 0.001, AC[1], 0.25), Y, Z, -X, 6, st, _S(10, q, 6), eng, top=False)
    if q >= 1.0:  # wing nut on its stud
        _lathe(b, [(0.0045, 0.463), (0.0045, 0.49)], base, Z, galv, 6, cap1=True)
        _hex(b, (AC[0], AC[1], 0.472), Z, galv, q, 0.009, 0.009)
        if q >= 1.5:
            for sx in (-1, 1):
                wing = [(0.007, 0.0), (0.022, 0.005), (0.024, 0.014), (0.02, 0.018), (0.007, 0.01)]
                _slab(b, [(sx * u, w) for u, w in wing], (AC[0], AC[1] - 0.0015, 0.472), X, Z, 0.003, galv, back=True)
    if q >= 1.5:  # strap band and its bolt lug, clips on the oil cup, clamp on the inlet neck
        _lathe(b, [(0.0615, 0.292), (0.065, 0.292), (0.065, 0.308), (0.0615, 0.308)], base, Z, galv, 24)
        b.box((AC[0], AC[1] + 0.068, 0.3), (0.012, 0.012, 0.016), galv, skip=("-y",))
        _hex(b, (AC[0], AC[1] + 0.074, 0.3), Y, galv, q, 0.004, 0.004)
        for t in (0.6, 0.6 + math.pi):
            d = V((math.cos(t), math.sin(t), 0))
            b.box(V((AC[0], AC[1], 0.157)) + d * 0.067, (0.01, 0.01, 0.03), galv,
                  rot=Matrix.Rotation(t, 4, "Z"), skip=("-x",))


def _exhaust(b, m, q):
    """cast exhaust log on the right, six short ports from the head, rear outlet flange; water manifold above it."""
    eng, galv = m["engine"], m["galv"]
    x, z, r = LOG
    prof = [(0.05, 0.06), (0.05, 0.072), (0.034, 0.072), (r, 0.08), (r, 0.505), (0.027, 0.522), (0.015, 0.531),
            (0.0, 0.534)]
    _lathe(b, prof, (x, 0, z), Y, eng, _S(10, q, 8), cap0=True)
    if q >= 1.5:  # outlet studs, ribs along the log's underside
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2
            _stud(b, (x + 0.041 * math.cos(t), 0.06, z + 0.041 * math.sin(t)), -Y, galv, q, 0.0055, 0.0045)
        for th in (250, 290):
            _fin(b, (x, z), math.radians(th), r, 0.005, 0.1, 0.49, eng, ends=True)
    if q >= 0.5:
        for y in CYL:  # port flanges on the head, runners down into the log, two studs each
            if q >= 1.5:
                _cover(b, (0.125, y, 0.335), Y, Z, X, 0.026, 0.02, 4, 0.007, 0.0015, 0.0015, 10, 1, eng)
            elif q >= 1.0:
                b.box((0.1285, y, 0.335), (0.007, 0.052, 0.04), eng, skip=("-x",))
            else:
                b.box((0.14, y, 0.326), (0.03, 0.044, 0.038), eng, skip=("-x",))
            if q >= 1.0:
                b.tube([V((0.129, y, 0.338)), V((0.158, y, 0.304))], 0.015, eng, segs=_S(6, q, 6), caps=False)
            if q >= 1.5:
                for sy in (-1, 1):
                    _stud(b, (0.132, y + sy * 0.019, 0.347), X, galv, q, 0.005, 0.004)
        # water manifold on necks off the head, round the front to the thermostat housing
        mp = bend([V((0.15, 0.075, 0.402)), V((0.15, 0.556, 0.402)), V((0.022, 0.56, 0.412))], 0.03, _S(2, q, 2))
        sg = _S(8, q, 6)
        b.tube(mp, 0.016, eng, segs=sg, caps=False)
        _lathe(b, [(0.0, 0.065), (0.012, 0.068), (0.016, 0.075)] if q >= 1.0 else [(0.0, 0.07), (0.016, 0.075)],
               (0.15, 0, 0.402), Y, eng, sg)
        for y in (CYL if q >= 1.5 else CYL[::2] if q >= 1.0 else ()):
            b.box((0.1345, y, 0.375), (0.015, 0.022, 0.026), eng, skip=("-x",))
        # thermostat housing at the front of the head and its outlet elbow (the top hose goes on at y 0.58)
        _lathe(b, [(0.026, 0.38), (0.026, 0.448), (0.03, 0.448), (0.03, 0.456), (0.023, 0.462)] if q >= 1.0 else
               [(0.026, 0.38), (0.026, 0.46)], (0, 0.56, 0), Z, eng, sg, cap0=True, cap1=True)
        el = bend([V((0, 0.56, 0.455)), V((0, 0.56, 0.48)), V((0, 0.585, 0.48))], 0.018, _S(2, q, 2))
        b.face(b.tube(el, 0.02, eng, segs=sg, caps=False)[-1], [(0, 0)] * sg, eng)
        if q >= 1.5:
            for k in range(3):
                t = 2 * math.pi * k / 3 + 0.5
                _hex(b, (0.03 * math.cos(t) * 0.85, 0.56 + 0.03 * math.sin(t) * 0.85, 0.456), Z, galv, q, 0.004, 0.004)
            _lathe(b, [(0.0205, -0.004), (0.023, -0.004), (0.023, 0.004), (0.0205, 0.004)], el[-1] - Y * 0.012, Y,
                   galv, 16)


def _front(b, m, q):
    """crank front cover, balancer and pulley, water pump with its inlet neck, pulleys, belts."""
    eng, galv, rub = m["engine"], m["galv"], m["rubber"]
    sg = _S(12, q, 8)
    if q >= 1.5:
        _lathe(b, [(0.075, 0.572), (0.075, 0.579), (0.062, 0.588), (0.062, 0.592), (0.088, 0.592), (0.088, 0.618),
                   (0.082, 0.622), (0.045, 0.622), (0.045, 0.642)], (0, 0, 0), Y, eng, sg,
               mats=[eng, eng, eng, galv, galv, galv, galv, galv])
    elif q >= 1.0:
        _lathe(b, [(0.075, 0.572), (0.075, 0.58), (0.062, 0.592), (0.088, 0.592), (0.088, 0.62), (0.045, 0.62),
                   (0.045, 0.642)], (0, 0, 0), Y, eng, sg, mats=[eng, eng, galv, galv, galv, galv])
    else:
        _lathe(b, [(0.075, 0.572), (0.075, 0.592), (0.088, 0.592), (0.088, 0.62), (0.045, 0.62), (0.045, 0.642)]
               if q >= 0.5 else [(0.088, 0.572), (0.088, 0.62), (0.045, 0.62), (0.045, 0.642)], (0, 0, 0), Y, galv, sg)
    _pulley(b, 0.0, 0.0, 0.074, 0.642, BELT[:2], q, galv)
    if q >= 1.0:
        _hex(b, (0, BELT[1] + 0.016 if q >= 1.5 else BELT[1] + 0.01, 0), Y, galv, q, 0.013, 0.01)
    if q >= 1.5:
        for k in range(6):
            t = 2 * math.pi * k / 6
            _hex(b, (0.081 * math.cos(t), 0.622, 0.081 * math.sin(t)), Y, galv, q, 0.0045, 0.004)
    # water pump: volute on the end plate, shaft boss, pulley; the inlet neck for the bottom hose
    px, pz = PUMP
    vol = hull2(_circ(px, pz, 0.058, _S(16, q, 8)) + _circ(0.035, 0.205, 0.045, _S(12, q, 6)))
    _slab(b, [(zz, xx) for xx, zz in vol], (0, 0.572, 0), Z, X, 0.043, eng, smooth=True)
    _lathe(b, [(0.024, 0.615), (0.024, 0.642)], (px, 0, pz), Y, eng, _S(10, q, 6))
    end, d = V((0.07, 0.62, 0.19)), V((0.13, 0.02, -0.1)).normalized()
    sn = _S(10, q, 6)
    b.face(b.tube([end - d * 0.06, end], 0.022, eng, segs=sn, caps=False)[-1], [(0, 0)] * sn, eng)
    if q >= 1.5:
        _lathe(b, [(0.0205, -0.004), (0.0235, -0.004), (0.0235, 0.004), (0.0205, 0.004)], end - d * 0.012, d, galv, 16)
        for k in range(5):
            t = 2 * math.pi * k / 5 + 0.3
            _hex(b, (px + 0.05 * math.cos(t), 0.615, pz + 0.05 * math.sin(t)), Y, galv, q, 0.004, 0.004)
    _pulley(b, px, pz, 0.06, 0.642, BELT, q, galv)
    _pulley(b, DYN[0], DYN[1], 0.036, BELT[2] - 0.01, BELT[2:], q, galv)
    if q >= 0.5:  # belts clear of the vehicle's bottom hose, which leaves the neck behind them
        _belt(b, [((0.0, 0.0), 0.074), (PUMP, 0.06)], BELT[0], q, rub)
        _belt(b, [(PUMP, 0.06), (DYN, 0.036)], BELT[2], q, rub)
        if q >= 1.5:
            _belt(b, [((0.0, 0.0), 0.074), (PUMP, 0.06)], BELT[1], q, rub)


def _fan(b, m, q):
    """four-blade fan on a spacer off the pump pulley: blades riveted flat to the spider, then twisted and cambered."""
    eng, galv, rub = m["engine"], m["galv"], m["rubber"]
    px, pz = PUMP
    yf = BELT[-1] + (0.016 if q >= 1.5 else 0.01)
    if q >= 0.5:
        _lathe(b, [(0.028, yf), (0.028, 0.707), (0.05, 0.707), (0.05, 0.712)], (px, 0, pz), Y, eng, _S(8, q, 6),
               cap1=True, mats=[eng, rub, rub])
    else:
        _lathe(b, [(0.04, yf), (0.04, 0.712)], (px, 0, pz), Y, rub, 6, cap1=True)
    c = V((px, 0.713, pz))
    nI, nJ = (_S(4, q, 2), 3 if q >= 1.5 else 2) if q >= 0.5 else (1, 1)
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        rd, tg = V((math.cos(t), 0, math.sin(t))), V((-math.sin(t), 0, math.cos(t)))
        grid = []
        for i in range(nI + 1):
            s = i / nI
            rr = 0.035 + 0.17 * s
            pitch = math.radians(min(34.0, 34.0 * (rr - 0.045) / 0.04) if rr > 0.045 else 0.0) - math.radians(12) * s
            chord = 0.034 + 0.05 * min(1.0, s * 1.4)
            if i == nI:
                chord *= 0.6
            row = []
            for j in range(nJ + 1):
                f = j / nJ - 0.5
                bump = 0.012 * (1 - (2 * f) ** 2) if i == nI else 0.0
                camber = 0.004 * (1 - (2 * f) ** 2) * min(1.0, s * 2)
                cd, nd = tg * math.cos(pitch) + Y * math.sin(pitch), -tg * math.sin(pitch) + Y * math.cos(pitch)
                row.append(c + rd * (rr + bump) + cd * (f * chord) + nd * camber)
            grid.append(row)
        b.sheet(grid, Y * 0.0025, rub, smooth=True)
        if q >= 1.5:
            for rr in (0.038, 0.047):
                _lathe(b, [(0.0035, 0.0025), (0.0028, 0.0045), (0.0, 0.0052)], c + rd * rr, Y, galv, 8)


def _right(b, m, q):
    """dynamo on hinge lugs with its adjusting arm, two fuel filters on a bracket, fuel lines."""
    eng, galv, rub = m["engine"], m["galv"], m["rubber"]
    dx, dz = DYN
    sg = _S(12, q, 6)
    prof = [(0.0, 0.43), (0.03, 0.43), (0.044, 0.434), (0.05, 0.445), (0.05, 0.615), (0.046, 0.622), (0.03, 0.628),
            (0.012, 0.628), (0.012, 0.674)] if q >= 1.5 else \
           [(0.0, 0.43), (0.042, 0.432), (0.05, 0.445), (0.05, 0.618), (0.03, 0.628), (0.012, 0.628), (0.012, 0.674)] \
           if q >= 0.5 else [(0.0, 0.43), (0.05, 0.445), (0.05, 0.628), (0.012, 0.628), (0.012, 0.674)]
    _lathe(b, prof, (dx, 0, dz), Y, rub, sg, mats=[rub] * (len(prof) - 2) + [galv])
    if q >= 1.5:  # cooling fan behind the pulley, band over the brushes, through bolts
        _lathe(b, [(0.012, 0.636), (0.042, 0.636), (0.042, 0.643), (0.012, 0.643)], (dx, 0, dz), Y, galv, 16)
        _lathe(b, [(0.0495, 0.5), (0.053, 0.5), (0.053, 0.53), (0.0495, 0.53)], (dx, 0, dz), Y, galv, 20)
        for t in (0.7, 0.7 + math.pi):
            p = V((dx + 0.051 * math.cos(t), 0, dz + 0.051 * math.sin(t)))
            b.tube([p + Y * 0.44, p + Y * 0.615], 0.0025, galv, segs=4)
    if q >= 0.5:
        for y in (0.456, 0.55):  # hinge lugs
            b.bar(V((0.118, y, 0.14)), V((0.21, y, 0.172)), 0.022, 0.012, eng, up=Y)
        if q >= 1.0:
            b.bar(V((0.105, 0.575, 0.272)), V((0.226, 0.618, 0.262)), 0.014, 0.004, eng, up=Y)  # adjusting arm
            _hex(b, (0.108, 0.577, 0.272), Y, galv, q, 0.006, 0.005)
            _hex(b, (0.222, 0.62, 0.262), Y, galv, q, 0.006, 0.005)
        if q >= 1.5:
            _lathe(b, [(0.005, 0.447), (0.005, 0.559)], (0.21, 0, 0.172), Y, galv, 6, cap0=True, cap1=True)
    # fuel filters: cast heads on a bracket off the block, cans hanging, the primary with its sediment bowl
    if q >= 0.5:
        b.box((0.135, 0.3375, 0.12), (0.03, 0.12, 0.02), eng, skip=("-x",))
        for y, bowl in ((0.30, True), (0.375, False)):
            b.box((0.175, y, 0.12), (0.05, 0.05, 0.03), eng, skip=("-x",))
            base = (0.175, y, 0.105)
            sf = _S(8, q, 6)
            if bowl:
                _lathe(b, [(0.027, 0.0), (0.027, 0.075), (0.021, 0.08)], base, -Z, eng, sf)
                _lathe(b, [(0.021, 0.08), (0.021, 0.112), (0.016, 0.12), (0.0, 0.122)], base, -Z, galv, sf)
            else:
                _lathe(b, [(0.027, 0.0), (0.027, 0.1), (0.02, 0.112), (0.0, 0.115)], base, -Z, eng, sf)
            if q >= 1.5:
                _hex(b, (0.2, y + 0.012, 0.12), X, galv, q, 0.006, 0.007)
                _hex(b, (0.175, y, 0.135), Z, galv, q, 0.008, 0.007)
                _hex(b, (0.2, y - 0.012, 0.12), X, galv, q, 0.006, 0.007)
                if bowl:
                    _lathe(b, [(0.004, 0.122), (0.004, 0.132)], (0.175, y, 0.105), -Z, galv, 6, cap1=True)
    if q >= 1.5:  # pump to the secondary filter across the front; filter to the head's fuel connector
        sl, rl = (6 if q >= 1.5 else 4), 0.0035
        b.tube(bend([V((-0.18, 0.51, 0.165)), V((-0.15, 0.53, 0.165)), V((-0.13, 0.578, 0.13)), V((0.13, 0.578, 0.13)),
                     V((0.21, 0.55, 0.12)), V((0.21, 0.40, 0.12)), V((0.207, 0.387, 0.12))], 0.02, _S(2, q, 1)),
               rl, galv, segs=sl)
        b.tube(bend([V((0.18, 0.375, 0.135)), V((0.18, 0.375, 0.15)), V((0.137, 0.42, 0.16)), V((0.137, 0.44, 0.235)),
                     V((0.137, 0.545, 0.24)), V((0.137, 0.545, 0.335)), V((0.13, 0.545, 0.335))], 0.02, _S(2, q, 1)),
               rl, galv, segs=sl)
        _hex(b, (0.125, 0.545, 0.335), X, galv, q, 0.007, 0.007)
        if q >= 1.5:  # the return from the head's rear connector, the feed from the tank to the primary
            _hex(b, (0.125, 0.018, 0.335), X, galv, q, 0.007, 0.007)
            b.tube(bend([V((0.13, 0.018, 0.335)), V((0.131, 0.018, 0.215)), V((0.17, 0.005, 0.2)),
                         V((0.17, -0.07, 0.2))], 0.02, 3), rl, galv, segs=sl)
            b.tube(bend([V((0.2, 0.288, 0.12)), V((0.21, 0.27, 0.12)), V((0.21, -0.07, 0.12))], 0.02, 3), rl, galv,
                   segs=sl)


def _left(b, m, q):
    """starter and solenoid, oil cooler and filter, dipstick, oil filler tube."""
    eng, galv, rub = m["engine"], m["galv"], m["rubber"]
    sx, sz = -0.19, -0.025  # low, clear of the vehicle's rear engine mount
    sg = _S(8, q, 6)
    _lathe(b, [(0.052, 0.0), (0.052, 0.012), (0.045, 0.016), (0.045, 0.19), (0.04, 0.198), (0.02, 0.204), (0.0, 0.206)]
           if q >= 1.0 else [(0.052, 0.0), (0.052, 0.014), (0.045, 0.014), (0.045, 0.196), (0.0, 0.206)],
           (sx, 0, sz), Y, rub, sg, mats=[eng, eng, rub, rub, rub, rub])
    _lathe(b, [(0.022, 0.02), (0.022, 0.12), (0.016, 0.126), (0.0, 0.128)], (sx - 0.062, 0, sz + 0.008), Y, rub,
           _S(8, q, 6), cap0=True)  # solenoid on the outboard side
    if q >= 1.5:  # solenoid saddle, terminal studs, starter bands
        b.box((sx - 0.044, 0.07, sz + 0.005), (0.012, 0.08, 0.012), rub)
        for dz in (-0.009, 0.009):
            _stud(b, (sx - 0.062, 0.126, sz + 0.008 + dz), Y, galv, q, 0.004, 0.004)
        _lathe(b, [(0.0445, 0.05), (0.048, 0.05), (0.048, 0.062), (0.0445, 0.062)], (sx, 0, sz), Y, galv, 16)
    if q >= 0.5:  # oil cooler housing on the block under the blower, full-flow filter hanging off its front
        _cover(b, (-0.12, 0.33, 0.045), Y, Z, -X, 0.1, 0.042, 6, 0.03, 0.01, 0.01, _S(10, q, 8), 2 if q >= 1.5 else 1,
               eng)
        if q >= 1.0:
            b.box((-0.175, 0.41, 0.03), (0.03, 0.03, 0.02), eng, skip=("+x",))
            _lathe(b, [(0.03, 0.0), (0.035, 0.006), (0.035, 0.1), (0.03, 0.108), (0.0, 0.11)], (-0.198, 0.41, 0.02), -Z,
                   eng, _S(8, q, 6), cap0=True)
        if q >= 1.5:
            for y in (0.25, 0.41):
                for zz in (0.012, 0.078):
                    _hex(b, (-0.162, y, zz), -X, galv, q, 0.0045, 0.004)
        # oil filler tube out under the blower and up beside it, its cap
        fp = bend([V((-0.122, 0.47, 0.07)), V((-0.25, 0.475, 0.085)), V((-0.345, 0.48, 0.17))], 0.05, _S(2, q, 2))
        b.tube(fp, 0.014, eng, segs=_S(8, q, 6), caps=False)
        d = (fp[-1] - fp[-2]).normalized()
        _lathe(b, [(0.014, -0.002), (0.022, -0.002), (0.022, 0.01), (0.016, 0.016), (0.0, 0.018)] if q >= 1.0 else
               [(0.014, -0.002), (0.022, -0.002), (0.022, 0.012)], fp[-1], d, galv, _S(8, q, 6), cap1=q < 1.0)
        if q >= 1.5:
            _lathe(b, [(0.0025, 0.016), (0.0025, 0.026)], fp[-1], d, galv, 6, cap1=True)
    if q >= 1.0:  # dipstick: tube from the block out under the blower and up its rear corner, ring handle
        dp = bend([V((-0.122, 0.215, 0.03)), V((-0.27, 0.205, 0.045)), V((-0.312, 0.16, 0.085)), V((-0.312, 0.14, 0.36))],
                  0.03, _S(2, q, 1))
        b.tube(dp, 0.005, eng, segs=6 if q >= 1.5 else 4, caps=False)
        top = V((-0.312, 0.14, 0.36))
        _lathe(b, [(0.0065, -0.001), (0.0065, 0.005), (0.0025, 0.007), (0.0025, 0.012)] if q >= 1.5 else
               [(0.0065, -0.001), (0.0065, 0.005), (0.0025, 0.012)], top, Z, galv, 6)
        n = 10 if q >= 1.5 else 6
        b.tube([top + V((0.011 * math.sin(2 * math.pi * k / n), 0, 0.023 + 0.011 * math.cos(2 * math.pi * k / n)))
                for k in range(n)], 0.0022, galv, segs=4, closed=True)


if __name__ == "__main__":  # self-check: builds each detail level and checks the envelope and tri counts
    import geo
    for q, lo, hi in ((2.0, 10000, 16000), (1.0, 3000, 4000), (0.5, 1500, 2200), (0.25, 600, 900)):
        me = bpy.data.meshes.new("d6071")
        b = geo.Builder(me, [], skin=False)
        build(b, q=q)
        b.close()
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        xs, ys, zs = ([v.co[i] for v in me.vertices] for i in range(3))
        env = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
        print(f"detroit_6071 q {q}: {tris} tris, envelope", " ".join(f"{e:.3f}" for e in env))
        assert lo <= tris <= hi, tris
        assert -0.49 < env[0] and env[1] < 0.31 and -0.09 < env[2] and env[3] < 0.75 and -0.14 < env[4] and env[5] < 0.59, env
    print("detroit_6071 self-check OK")
