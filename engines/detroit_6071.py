"""GM Detroit Diesel 6-71: a two-stroke straight six. Tall block under a long rocker cover, the Roots blower bolted
along the left side with its air inlet and an oil-bath air cleaner, the cast exhaust log down the right, the gear
train cover, water pump, pulleys, belt and four-blade fan at the front, dynamo, starter and twin fuel filters low
down. GM Diesel green enamel, as they left the factory. No badges or lettering.

build(b, mats, q=1.0, at=Matrix()) draws it into a lib/geo.py Builder `b` at detail q (1 HIGH, 0.5 MEDIUM, 0.25 LOW).
Frame, metres: origin on the crank axis at the block's rear face, +y forward along the crank, z up, x right (the
blower on -x). Envelope: x -0.47..0.29 (air cleaner to dynamo), y -0.07..0.73 (flywheel housing to fan), z -0.12..0.57. `at` places it.
Not included (a vehicle's own glue): engine mounts, radiator hoses, the exhaust downpipe from the log's rear end
(at x 0.165, y 0.06, z 0.29, r 0.032).

Material keys (`mats` maps them; a key left out gets a plain preview material): engine (the enamel), galv (pulleys,
caps, bolts), rubber (belt, fan, dynamo, starter, hoses' ends), chrome (nameplate and its screws).
Tris: ~2.6k HIGH, ~1.9k MEDIUM, ~0.7k LOW.

Self-check: blender -b --python engines/detroit_6071.py
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from geo import S, hull2, prism, superellipse  # noqa: E402

PREVIEW = {"engine": (0.05, 0.16, 0.08), "galv": (0.55, 0.56, 0.55), "rubber": (0.02, 0.02, 0.02),
           "chrome": (0.8, 0.8, 0.82)}
# drawn in a design frame with the block from y 1.36 to 1.92 and the crank at z -0.19; build() moves that to the origin
EY0, EY1, CZ = 1.36, 1.92, -0.19
BLOWER = (-0.215, 0.05, 0.075, 0.10)  # centre x, z, half width, half height (design frame)


def _mat(mats, key):
    if mats and mats.get(key):
        return mats[key]
    m = bpy.data.materials.get("d6071_" + key) or bpy.data.materials.new("d6071_" + key)
    m.diffuse_color = (*PREVIEW[key], 1.0)
    return m


def build(b, mats=None, q=1.0, at=Matrix()):
    keep = b.xform
    b.xform = (keep or Matrix()) @ at @ Matrix.Translation((0, -EY0, -CZ))
    _draw(b, {key: _mat(mats, key) for key in PREVIEW}, q)
    b.xform = keep


def _bolts(b, q, pts, n, mat, r):
    if q >= 0.5:
        for p in pts:
            b.bolt(p, n, mat, r=r)


def _draw(b, m, q):
    eng = m["engine"]
    sg = S(16, q, 8)
    ym = (EY0 + EY1) / 2
    # block, pan rail flange, sump, cylinder head, rocker cover with its flange
    b.box((0, ym, -0.02), (0.24, EY1 - EY0, 0.36), eng)
    b.box((0, ym, -0.205), (0.27, EY1 - EY0 - 0.02, 0.012), eng)
    prism(b, [(-0.11, -0.21), (0.11, -0.21), (0.095, -0.31), (-0.095, -0.31)], EY0 + 0.03, EY1 - 0.02, eng)
    b.box((0, ym, 0.20), (0.25, EY1 - EY0 - 0.01, 0.08), eng)
    b.box((0, ym, 0.247), (0.25, EY1 - EY0 - 0.03, 0.012), eng)
    prism(b, superellipse(0, 0.247, 0.115, 0.095, 4.0, sg, flat=0.247), EY0 + 0.025, EY1 - 0.025, eng)
    # flywheel housing behind, timing gear cover in front
    b.cyl((0, EY0, CZ + 0.1), (0, EY0 - 0.07, CZ + 0.1), 0.2, eng, segs=sg, r1=0.16)
    b.box((0, EY1 + 0.015, 0.0), (0.30, 0.03, 0.44), eng)
    if q >= 0.5:
        for y in (EY0 + 0.07, ym, EY1 - 0.07):  # rocker cover hold-down studs, filler cap, nameplate
            b.bolt((0, y, 0.343), (0, 0, 1), m["galv"], r=0.012, h=0.012)
        b.cyl((0.06, EY0 + 0.12, 0.31), (0.06, EY0 + 0.12, 0.36), 0.022, m["galv"], segs=S(10, q, 6))
        b.cyl((0.06, EY0 + 0.12, 0.36), (0.06, EY0 + 0.12, 0.372), 0.03, m["rubber"], segs=S(10, q, 6))
        b.box((0, ym + 0.1, 0.343), (0.07, 0.16, 0.004), m["chrome"])
        _bolts(b, q, [V((sx * 0.026, ym + 0.1 + sy * 0.07, 0.346)) for sx in (-1, 1) for sy in (-1, 1)], (0, 0, 1),
               m["chrome"], 0.004)
        for i in range(6):  # air box hand-hole covers along the blower side under it, head bolts along both edges
            b.box((-0.122, EY0 + 0.05 + i * 0.092, -0.11), (0.006, 0.06, 0.05), eng)
        _bolts(b, q, [V((sx * 0.118, EY0 + 0.04 + i * 0.096, 0.242)) for sx in (-1, 1) for i in range(6)], (0, 0, 1),
               m["galv"], 0.006)
    # Roots blower on the left: lobed housing, end covers, adapter to the block, air inlet housing, oil-bath cleaner
    bx, bz, ba, bh = BLOWER
    prism(b, superellipse(bx, bz, ba, bh, 3.0, sg), EY0 + 0.06, EY1 - 0.08, eng)
    for y0, y1 in ((EY0 + 0.04, EY0 + 0.06), (EY1 - 0.08, EY1 - 0.06)):
        prism(b, superellipse(bx, bz, ba + 0.012, bh + 0.012, 3.0, sg), y0, y1, eng)
        if q >= 0.5:
            y = y0 if y0 < ym else y1
            _bolts(b, q, [V((bx + (ba + 0.004) * math.cos(t), y + (-0.002 if y0 < ym else 0.002), bz + (bh + 0.004) * math.sin(t)))
                          for t in (2 * math.pi * i / 6 + 0.5 for i in range(6))], (0, -1 if y0 < ym else 1, 0), m["galv"], 0.006)
    b.box((-0.13, ym - 0.01, bz), (0.03, EY1 - EY0 - 0.18, 0.12), eng)
    b.box((bx - ba - 0.02, ym, bz), (0.04, 0.16, 0.14), eng)
    cx, cy = bx - ba - 0.095, ym
    b.cyl((cx, cy, -0.05), (cx, cy, 0.24), 0.07, eng, segs=sg)
    b.revolve([(0.078, 0.0), (0.078, 0.02), (0.06, 0.045), (0.0, 0.055)], (cx, cy, 0.24), (0, 0, 1), eng, segs=sg)
    if q >= 0.5:
        b.tube([V((cx + 0.072 * math.cos(t), cy + 0.072 * math.sin(t), 0.16)) for t in (2 * math.pi * i / sg for i in range(sg))],
               0.005, m["galv"], segs=6, closed=True)
        b.bolt((cx, cy, 0.295), (0, 0, 1), m["galv"], r=0.014, h=0.02)
    # exhaust log on the right: three port flanges and the log
    for y in (EY0 + 0.09, ym, EY1 - 0.09):  # painted with the engine, as they left the factory
        b.box((0.135, y, 0.1), (0.03, 0.09, 0.07), eng)
    b.tube([V((0.165, EY1 - 0.04, 0.1)), V((0.165, EY0 + 0.06, 0.1))], 0.032, eng, segs=S(12, q, 6))
    # front: water pump and thermostat housing, pulleys, belt, four-blade fan
    yf = EY1 + 0.03
    b.cyl((0, yf, 0.05), (0, yf + 0.05, 0.05), 0.05, eng, segs=sg)
    b.box((0, EY1 - 0.01, 0.27), (0.07, 0.06, 0.05), eng)
    dyn = (0.23, -0.06)
    pulleys = [((0.0, CZ), 0.075), ((0.0, 0.05), 0.06), (dyn, 0.035)]
    for (px, pz), r in pulleys:
        b.cyl((px, yf + 0.04, pz), (px, yf + 0.075, pz), r, m["galv"], segs=sg)
    if q >= 0.5:
        ring = hull2([(round(px + (r + 0.004) * math.cos(t), 5), round(pz + (r + 0.004) * math.sin(t), 5))
                      for (px, pz), r in pulleys for t in (2 * math.pi * i / 24 for i in range(24))])
        b.tube([V((x, yf + 0.0575, z)) for x, z in ring], 0.007, m["rubber"], segs=6, closed=True)
    b.cyl((0, yf + 0.075, 0.05), (0, yf + 0.12, 0.05), 0.03, eng, segs=S(10, q, 6))
    fy, R = yf + 0.12, 0.21
    for i in range(4):
        t = math.pi / 4 + i * math.pi / 2
        rd, tg = V((math.cos(t), 0, math.sin(t))), V((-math.sin(t), 0, math.cos(t)))
        pitch = tg * math.cos(math.radians(25)) + V((0, 1, 0)) * math.sin(math.radians(25))
        b.plate([(0.04, -0.025), (R, -0.042), (R + 0.006, 0.0), (R, 0.042), (0.04, 0.025)], V((0, fy, 0.05)), rd, pitch,
                0.004, m["rubber"])
    # dynamo and its bracket on the right, starter on the left behind the blower, two fuel filters on the right
    b.cyl((dyn[0], EY1 - 0.18, dyn[1]), (dyn[0], yf + 0.04, dyn[1]), 0.055, m["rubber"], segs=sg, r1=0.05)
    b.box((0.17, EY1 - 0.1, dyn[1]), (0.07, 0.03, 0.03), eng)
    b.cyl((-0.17, EY0 - 0.07, CZ + 0.02), (-0.17, EY0 + 0.12, CZ + 0.02), 0.045, m["rubber"], segs=sg)
    b.cyl((-0.17, EY0 - 0.03, CZ + 0.075), (-0.17, EY0 + 0.08, CZ + 0.075), 0.022, m["rubber"], segs=S(10, q, 6))
    for y in (ym + 0.06, ym + 0.15):
        b.cyl((0.175, y, -0.13), (0.175, y, 0.0), 0.032, eng, segs=S(12, q, 6))
        if q >= 0.5:
            b.bolt((0.175, y, 0.0), (0, 0, 1), m["galv"], r=0.01, h=0.01)
    b.box((0.135, ym + 0.105, -0.06), (0.02, 0.16, 0.05), eng)


if __name__ == "__main__":  # self-check: builds each detail level and checks the envelope and tri counts
    import geo
    for q, lo, hi in ((1.0, 2400, 2800), (0.5, 1800, 2100), (0.25, 650, 800)):
        me = bpy.data.meshes.new("d6071")
        b = geo.Builder(me, [], skin=False)
        build(b, q=q)
        b.close()
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        xs, ys, zs = ([v.co[i] for v in me.vertices] for i in range(3))
        env = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
        print(f"detroit_6071 q {q}: {tris} tris, envelope", " ".join(f"{e:.3f}" for e in env))
        assert lo <= tris <= hi, tris
        assert -0.47 < env[0] and env[1] < 0.29 and -0.071 < env[2] and env[3] < 0.731 and -0.121 < env[4] and env[5] < 0.57, env
    print("detroit_6071 self-check OK")
