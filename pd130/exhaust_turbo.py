"""Cast 4-into-1 exhaust manifold with ribbed heat shield, GT1749V-style VNT turbo, downpipe and intercooler pipe."""
import math

from mathutils import Vector as V

from .layout import ANCHORS, BORES

TY, TZ = -0.24, 0.05  # turbo axis (along X) in y, z
COLLECTOR = (-0.095, -0.20)  # x, y of the manifold outlet above the turbine


def build(sc):
    _manifold(sc)
    _shield(sc)
    _turbo(sc)
    _downpipe(sc)
    _compressor_pipes(sc)


def _manifold(sc):
    p = sc.part("exh_manifold", "heat")
    p.box((0, -0.123, 0.285), (0.34, 0.016, 0.075), bevel=0.003)  # port flange on the head rear
    cx, cy = COLLECTOR
    for x in BORES:
        p.tube([(x, -0.125, 0.285), (x, -0.16, 0.285), (cx, cy, 0.205)], 0.0165, n=10, bend=0.05)
    p.cyl((cx, cy, 0.135), (cx, cy, 0.215), 0.03, n=14)
    p.box((cx, cy, 0.138), (0.075, 0.075, 0.012), bevel=0.002)  # turbo flange


def _shield(sc):
    """Steel heat shield: one corrugated sheet folded over the runners, extruded along X."""
    path = [(-0.118, 0.318), (-0.165, 0.318), (-0.205, 0.287), (-0.236, 0.245), (-0.238, 0.20)]
    pts, up, dn = [], [], []
    for i, (y, z) in enumerate(path):  # sample along the path with a bead every ~25 mm
        for k in range(4):
            if i == len(path) - 1 and k:
                break
            t = k / 4
            a = path[i + 1] if i < len(path) - 1 else path[i]
            py, pz = y + (a[0] - y) * t, z + (a[1] - z) * t
            pts.append((py, pz))
    for j, (y, z) in enumerate(pts):
        d = 0.0035 * (j % 2)
        up.append((y - d, z + d + 0.0015))
        dn.append((y - d, z + d - 0.0015))
    p = sc.part("heat_shield", "steel")
    p.prism(up + dn[::-1], (-0.165, 0, 0), (0, 1, 0), (0, 0, 1), 0.33)


def _turbo(sc):
    ax = (1, 0, 0)
    c = (-0.15, TY, TZ)
    h = sc.part("turbine", "heat")  # volute, inlet neck up to the manifold, outlet facing the gearbox end
    h.lathe(c, ax, [(0, 0.03), (0.01, 0.034), (0.012, 0.05), (0.085, 0.05), (0.09, 0.042), (0.09, 0)], n=18)
    h.cyl((COLLECTOR[0], TY, TZ + 0.03), (COLLECTOR[0], COLLECTOR[1], 0.14), 0.034, 0.03, n=14)
    ch = sc.part("chra", "cast")
    ch.lathe((-0.065, TY, TZ), ax, [(0, 0.028), (0.012, 0.034), (0.03, 0.034), (0.038, 0.03), (0.038, 0)], n=14)
    ch.box((-0.05, TY, TZ - 0.04), (0.04, 0.03, 0.02), bevel=0.003)  # oil return foot
    co = sc.part("compressor", "alu")
    co.lathe((-0.025, TY, TZ), ax, [(0, 0.05), (0.01, 0.056), (0.045, 0.056), (0.052, 0.045), (0.062, 0.033), (0.092, 0.027), (0.092, 0.021), (0.1, 0.021)], n=18)
    st = sc.part("turbo_steel", "steel")
    st.lathe((0.060, TY, TZ), ax, [(0, 0.029), (0.004, 0.029)], n=14)  # clamp
    act = sc.part("vnt_actuator", "steel")  # round vacuum canister with rod to the VNT lever
    cy, cz = -0.172, 0.0
    act.lathe((0.0, cy, cz), ax, [(0, 0.022), (0.052, 0.022), (0.056, 0.016), (0.056, 0)], n=14)
    act.tube([(-0.002, cy, cz), (-0.045, cy - 0.01, cz + 0.01), (-0.09, TY + 0.052, TZ - 0.012)], 0.0035, n=6, bend=0.01)
    act.box((0.03, -0.185, 0.0), (0.04, 0.02, 0.012))  # bracket
    sc.part("vnt_vacuum_hose", "rubber").tube([(0.052, cy, cz + 0.01), (0.075, cy + 0.02, cz + 0.04), (0.1, -0.15, 0.04)], 0.0045, n=6, bend=0.015)
    oil = sc.part("turbo_oil_lines", "steel")  # feed from the block, return to the sump
    oil.tube([(-0.03, -0.13, 0.03), (-0.035, -0.17, 0.09), (-0.05, TY + 0.01, TZ + 0.045)], 0.004, n=6, bend=0.015)
    oil.tube([(-0.05, TY, TZ - 0.045), (-0.06, -0.16, -0.035), (-0.06, -0.13, -0.035)], 0.008, n=8, bend=0.02)


def _downpipe(sc):
    ex, ey, ez = ANCHORS["downpipe_end"]
    p = sc.part("downpipe", "heat")
    p.tube([(-0.16, TY, TZ), (ex, TY, TZ), (ex, -0.262, -0.06), (ex, -0.262, -0.12), (ex, ey, ez)], 0.03, n=12, bend=0.05)
    f = sc.part("downpipe_flange", "steel")
    f.cyl((ex, ey + 0.002, ez + 0.003), (ex, ey - 0.006, ez - 0.002), 0.042, n=14)


def _compressor_pipes(sc):
    """Turbo inlet hose to the timing end, and the boost pipe over the gearbox end to the front."""
    ax, ay, az = ANCHORS["air_in"]
    p = sc.part("air_in_hose", "rubber")
    p.tube([(0.10, TY, TZ), (0.13, TY, 0.12), (0.22, -0.22, 0.20), (0.34, ay, az), (ax, ay, az)], 0.027, n=10, bend=0.06, rings=(0.06, -0.05, 0.065, 0.1))
    sc.part("breather_hose", "rubber").tube([(0.17, -0.07, 0.365), (0.19, -0.1, 0.36), (0.215, -0.135, 0.31), (0.22, -0.17, 0.25), (0.22, -0.215, 0.215)], 0.009, n=8, bend=0.03, rings=(0.05, -0.04, 0.04, 0.12))  # cam cover to the turbo inlet
    cl = sc.part("hose_clamps", "steel")
    for pos in ((0.098, TY, TZ), (ax - 0.012, ay, az)):
        cl.cyl(V(pos), V(pos) + V((1, 0, 0)) * 0.01, 0.0305, n=14)
    ox, oy, oz = ANCHORS["ic_out"]
    b = sc.part("ic_out_pipe", "rubber")
    b.tube([(0.0, TY, 0.09), (0.0, -0.268, 0.15), (-0.08, -0.272, 0.185), (ox, -0.272, 0.215), (ox, oy, 0.215), (ox, oy, oz)], 0.024, n=10, bend=0.06, rings=(0.33, -0.33, 0.1, 0.1))
