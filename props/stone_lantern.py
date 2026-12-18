"""Japanese garden stone lantern (kasuga style): hexagonal foot, round shaft with a collar, flared platform, an open
fire box with a lit paper pane behind each of its six windows, a hipped roof with upturned corners and a jewel finial.
Plain data, no bpy, like koi.py; flat-shaded on purpose (cut stone).

Frame: origin at the centre of the foot on the ground, z up, metres; a window faces -y. 1.28 m tall, 0.70 m across the
roof corners at scale 1.
Material keys: "stone" (any fine stone, UVs in metres: project them from the face) and "glow" (the paper panes; give
them an emissive material, and a small warm light at LIGHT).

faces(scale) -> [(key, [(x, y, z), ...])], planar polygons of 3 or 4 points, anticlockwise seen from outside.
collision(scale) -> [(lo, hi)] boxes.    Tris: 702.    Self-check: `python stone_lantern.py`.
"""
import math

HEIGHT = 1.28
LIGHT = (0.0, 0.0, 0.80)                                     # the middle of the fire box


def _ring(n, r, z, turn=0.0):
    return [(r * math.cos(2 * math.pi * (k + turn) / n), r * math.sin(2 * math.pi * (k + turn) / n), z) for k in range(n)]


def _loft(rings, key="stone", cap_bottom=True, cap_top=True):
    """Walls between stacked rings (bottom to top, same count), with flat caps fanned from the centre."""
    out, n = [], len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            out += [(key, [a[k], a[j], b[j]]), (key, [a[k], b[j], b[k]])]
    for ring, up in ((rings[0], False), (rings[-1], True)):
        if cap_top if up else cap_bottom:
            c = tuple(sum(p[i] for p in ring) / n for i in range(3))
            for k in range(n):
                a, b = ring[k], ring[(k + 1) % n]
                out.append((key, [c, a, b] if up else [c, b, a]))
    return out


def _quad(key, a, b, c, d):
    return [(key, [a, b, c, d])]


def _fire_box(z0, z1, r, t=0.035, post=0.045, sill=0.05):
    """Six walls with a window each: outer and inner frame faces, the window reveals, and a pane set into the opening."""
    out = []
    for k in range(6):
        # wall k runs between corners k and k+1 of a hexagon with corners at 30 deg + 60 k, so one window faces -y
        a0, a1 = math.radians(60 * k), math.radians(60 * k + 60)
        p, q = (r * math.cos(a0), r * math.sin(a0)), (r * math.cos(a1), r * math.sin(a1))
        L = math.dist(p, q)
        e = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (e[1], -e[0])                                    # outward

        def pt(s, d, z):
            return (p[0] + e[0] * s - n[0] * d, p[1] + e[1] * s - n[1] * d, z)
        s0, s1, w0, w1 = post, L - post, z0 + sill, z1 - sill
        out += _quad("stone", pt(0, 0, z0), pt(L, 0, z0), pt(L, 0, w0), pt(0, 0, w0))          # below the window
        out += _quad("stone", pt(0, 0, w1), pt(L, 0, w1), pt(L, 0, z1), pt(0, 0, z1))          # above
        out += _quad("stone", pt(0, 0, w0), pt(s0, 0, w0), pt(s0, 0, w1), pt(0, 0, w1))        # posts
        out += _quad("stone", pt(s1, 0, w0), pt(L, 0, w0), pt(L, 0, w1), pt(s1, 0, w1))
        out += _quad("stone", pt(s0, 0, w0), pt(s1, 0, w0), pt(s1, t, w0), pt(s0, t, w0))      # reveal: sill, head, jambs
        out += _quad("stone", pt(s0, t, w1), pt(s1, t, w1), pt(s1, 0, w1), pt(s0, 0, w1))
        out += _quad("stone", pt(s0, 0, w0), pt(s0, t, w0), pt(s0, t, w1), pt(s0, 0, w1))
        out += _quad("stone", pt(s1, t, w0), pt(s1, 0, w0), pt(s1, 0, w1), pt(s1, t, w1))
        out += _quad("glow", pt(s0, t, w0), pt(s1, t, w0), pt(s1, t, w1), pt(s0, t, w1))       # the paper pane
    return out


def _roof_ring(r, z, lift):
    """12 points: six corners (lifted) and six edge middles, so the eaves sweep up to the corners."""
    out = []
    for k in range(12):
        a, corner = math.radians(30 * k), k % 2 == 0
        rr = r if corner else r * math.cos(math.radians(30)) * 0.985
        out.append((rr * math.cos(a), rr * math.sin(a), z + (lift if corner else 0.0)))
    return out


def faces(scale=1.0):
    F = []
    F += _loft([_ring(6, 0.270, 0.0), _ring(6, 0.270, 0.065), _ring(6, 0.255, 0.080)])                        # foot
    F += _loft([_ring(6, 0.215, 0.080), _ring(6, 0.205, 0.115), _ring(6, 0.130, 0.155)], cap_bottom=False)    # its shoulder
    F += _loft([_ring(12, r, z) for r, z in ((0.092, 0.155), (0.084, 0.330), (0.104, 0.345), (0.104, 0.385),
                                             (0.084, 0.400), (0.092, 0.560))], cap_bottom=False, cap_top=False)   # shaft, collar
    F += _loft([_ring(6, r, z) for r, z in ((0.120, 0.560), (0.215, 0.625), (0.235, 0.635), (0.235, 0.680), (0.222, 0.690))])  # platform
    F += _fire_box(0.690, 0.910, 0.168)
    F += _loft([_roof_ring(r, z, li) for r, z, li in ((0.150, 0.910, 0.0), (0.325, 0.915, 0.040), (0.350, 0.945, 0.055),
                                                      (0.240, 1.000, 0.018), (0.150, 1.050, 0.006), (0.085, 1.100, 0.0))])     # roof
    F += _loft([_ring(12, r, z) for r, z in ((0.060, 1.100), (0.078, 1.115), (0.066, 1.135), (0.040, 1.145), (0.066, 1.175),
                                             (0.070, 1.200), (0.050, 1.235), (0.020, 1.262), (0.006, HEIGHT))], cap_bottom=False)   # jewel
    return [(k, [tuple(c * scale for c in p) for p in f]) for k, f in F]


def collision(scale=1.0):
    boxes = [((-0.23, -0.23, 0.0), (0.23, 0.23, 0.13)), ((-0.10, -0.10, 0.13), (0.10, 0.10, 0.58)),
             ((-0.22, -0.22, 0.58), (0.22, 0.22, 1.05)), ((-0.07, -0.07, 1.05), (0.07, 0.07, 1.26))]
    return [tuple(tuple(c * scale for c in p) for p in b) for b in boxes]


def _check():
    F = faces()
    P = [p for _, f in F for p in f]
    lo, hi = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
    assert lo[2] == 0 and abs(hi[2] - HEIGHT) < 1e-9 and hi[0] - lo[0] < 0.72 and hi[1] - lo[1] < 0.72, (lo, hi)
    area = {}
    for k, f in F:
        assert k in ("stone", "glow") and len(f) in (3, 4)
        a, b, c = f[:3]
        u, w = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        m = math.sqrt(sum(x * x for x in n))
        assert m > 1e-9, f
        if len(f) == 4:                                      # planar
            assert abs(sum(n[i] * (f[3][i] - a[i]) for i in range(3))) / m < 1e-6, f
        cen = [sum(p[i] for p in f) / len(f) for i in range(3)]
        if k == "glow" or 0.0 < cen[2] < 0.68 and abs(n[2]) / m < 0.9:    # walls and panes face away from the axis
            assert n[0] * cen[0] + n[1] * cen[1] > 0, (k, cen)
        area[k] = area.get(k, 0) + m / 2
    assert any(k == "glow" and abs(sum(p[0] for p in f)) < 1e-6 and sum(p[1] for p in f) < 0 for k, f in F), "no window faces -y"
    return len(F), sum(len(f) - 2 for _, f in F)


if __name__ == "__main__":
    print("stone lantern: %d faces, %d tris" % _check())
