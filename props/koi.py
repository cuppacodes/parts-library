"""Small koi for a garden pond: a lofted body (oval sections, deeper than wide), a two-lobed tail, a dorsal fin and two
pectoral fins (fins double-sided), plus its own skin texture drawn here (kohaku: white with red patches; ogon: orange).
Plain data, no bpy: a build writes the mesh into its own drawable and the texture into its own dictionary; a script
swims the prop (it has no bones; a small heading wobble reads as swimming).

Frame: origin at the body's centre, nose along +y (GTA's entity forward), back up +z; metres. Default length 0.26 m.
UVs: the body runs u 0..0.8 tail to nose, v round the body from the back (v 0 and 1) to the belly (v 0.5); the fins
use the strip u 0.84..1.0. Material: one key, "skin" (the texture from `texture`).

Tris: ~280.  Self-check: `python koi.py` (writes koi_<variant>.png next to it when given an output folder).
"""
import math
import random

SECTIONS = [  # s along the body tail -> nose, half width, half height (fractions of the length)
    (0.00, 0.022, 0.032), (0.08, 0.034, 0.048), (0.20, 0.062, 0.082), (0.35, 0.088, 0.112), (0.50, 0.100, 0.124),
    (0.65, 0.100, 0.118), (0.78, 0.088, 0.100), (0.88, 0.068, 0.076), (0.95, 0.044, 0.050), (1.00, 0.0, 0.0)]
RING = 12


def mesh(length=0.26):
    """(verts, tris): verts [(position, normal, uv)], tris [(i, j, k)] wound anticlockwise seen from outside."""
    L = length
    V, T = [], []

    def add(p, n, uv):
        V.append((p, n, uv))
        return len(V) - 1

    rings = []
    for s, w, h in SECTIONS:
        y = (s - 0.5) * L
        if w == 0:
            rings.append([add((0.0, y, 0.0), (0.0, 1.0, 0.0), (0.8 * s, 0.5))])
            continue
        r = []
        for k in range(RING + 1):                        # a seam column, so v runs 0..1 without wrapping
            a = 2 * math.pi * k / RING                   # 0 at the back, pi at the belly
            x, z = w * L * math.sin(a), h * L * math.cos(a)
            n = (math.sin(a) / w, 0.0, math.cos(a) / h)
            m = math.hypot(n[0], n[2])
            r.append(add((x, y, z), (n[0] / m, 0.0, n[2] / m), (0.8 * s, k / RING)))
        rings.append(r)
    for a, b in zip(rings, rings[1:]):                   # a: tail side, b: nose side
        for k in range(RING):
            if len(b) == 1:
                T.append((a[k], a[k + 1], b[0]))
            else:
                T += [(a[k], a[k + 1], b[k + 1]), (a[k], b[k + 1], b[k])]
    tail = rings[0]                                      # close the tail end round its centre
    c = add((0.0, -0.5 * L, 0.0), (0.0, -1.0, 0.0), (0.0, 0.5))
    for k in range(RING):
        T.append((tail[k + 1], tail[k], c))

    def fin(pts, uvs, normal):
        """A flat fin, both faces."""
        for sgn in (1, -1):
            n = tuple(sgn * x for x in normal)
            ids = [add(p, n, uv) for p, uv in zip(pts, uvs)]
            for i in range(1, len(ids) - 1):
                tri = (ids[0], ids[i], ids[i + 1])
                T.append(tri if sgn == 1 else tri[::-1])

    yt = -0.5 * L
    # tail: two lobes and a notch, in the plane x = 0 (seen from +x the outline runs anticlockwise)
    fin([(0, yt + 0.01, 0.0), (0, yt - 0.30 * L, -0.20 * L), (0, yt - 0.17 * L, 0.0), (0, yt - 0.30 * L, 0.20 * L)],
        [(0.84, 0.5), (1.0, 0.95), (0.95, 0.5), (1.0, 0.05)], (1.0, 0.0, 0.0))
    # dorsal: along the back from s 0.32 to 0.68
    y0, y1 = (0.32 - 0.5) * L, (0.68 - 0.5) * L
    zb = 0.115 * L
    fin([(0, y0, zb - 0.01), (0, y1, zb - 0.01), (0, y1 - 0.08 * L, zb + 0.06 * L), (0, y0, zb + 0.02 * L)],
        [(0.84, 0.0), (0.98, 0.0), (0.96, 0.3), (0.86, 0.25)], (1.0, 0.0, 0.0))
    # pectorals: low on each side behind the head, swept back and down
    yp = (0.72 - 0.5) * L
    for sx in (1, -1):
        pts = [(sx * 0.06 * L, yp, -0.05 * L), (sx * 0.20 * L, yp - 0.14 * L, -0.11 * L), (sx * 0.08 * L, yp - 0.12 * L, -0.07 * L)]
        if sx < 0:
            pts = [pts[0], pts[2], pts[1]]
        fin(pts, [(0.84, 0.6), (1.0, 0.9), (0.9, 0.95)], (0.0, 0.0, 1.0))
    return V, T


def texture(variant="kohaku", seed=7):
    """256 x 128 skin (PIL Image). kohaku: white with red patches on the back, red on the head; ogon: metallic orange.
    The fin strip (u > 0.84) is a paler version of the body colour."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 256, 128
    rnd = random.Random(seed)
    base = {"kohaku": (238, 234, 226), "ogon": (236, 138, 34)}[variant]
    im = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(im)
    body = int(0.8 * W)
    if variant == "kohaku":
        red = (196, 46, 26)
        for _ in range(4):                               # patches over the back: v near 0 and 1 (wrap both edges)
            u = rnd.uniform(0.15, 0.7) * body
            rw, rh = rnd.uniform(14, 30), rnd.uniform(18, 34)
            for vc in (0, H):
                d.ellipse((u - rw, vc - rh, u + rw, vc + rh), fill=red)
        d.ellipse((0.74 * body, -26, 0.98 * body, 26), fill=red)   # the head patch
        d.ellipse((0.74 * body, H - 26, 0.98 * body, H + 26), fill=red)
    else:
        for y in range(H):                               # a darker back fading to a lighter belly
            t = abs(y - H / 2) / (H / 2)
            d.line((0, y, body, y), fill=tuple(int(c * (1 - 0.18 * t)) for c in base))
    fin = tuple(min(255, int(c * 0.6 + 255 * 0.4)) for c in base)
    d.rectangle((int(0.84 * W), 0, W, H), fill=fin)
    for i in range(int(0.86 * W), W, 4):                 # fin rays
        d.line((i, 0, i, H), fill=tuple(int(c * 0.9) for c in fin))
    return im.filter(ImageFilter.GaussianBlur(1.2))


def _check(L=0.26):
    V, T = mesh(L)
    assert all(0 <= i < len(V) for t in T for i in t)
    xs, ys, zs = zip(*(p for p, _, _ in V))
    assert abs(max(ys) - 0.5 * L) < 1e-9 and min(ys) < -0.5 * L - 0.25 * L, (min(ys), max(ys))
    assert max(abs(x) for x in xs) < 0.3 * L and max(zs) < 0.3 * L
    for _, n, uv in V:
        assert abs(math.hypot(*n) - 1) < 1e-6 and 0 <= uv[0] <= 1 and 0 <= uv[1] <= 1
    # body triangles face outward: their normal points away from the body axis
    bad = 0
    for i, j, k in T[: RING * (len(SECTIONS) - 1) * 2]:
        a, b, c = (V[x][0] for x in (i, j, k))
        u = [b[m] - a[m] for m in range(3)]
        w = [c[m] - a[m] for m in range(3)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        cen = [(a[m] + b[m] + c[m]) / 3 for m in range(3)]
        bad += (n[0] * cen[0] + n[2] * cen[2]) < -1e-12
    assert bad == 0, bad
    return len(V), len(T)


if __name__ == "__main__":
    import sys
    nv, nt = _check()
    print("koi: %d verts, %d tris" % (nv, nt))
    if len(sys.argv) > 1:
        import os
        for v in ("kohaku", "ogon"):
            texture(v).save(os.path.join(sys.argv[1], "koi_%s.png" % v))
