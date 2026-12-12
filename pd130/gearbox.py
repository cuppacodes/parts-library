"""02J transaxle and the gearbox end of the engine: cast case (faceted, ribbed), bellhousing with bolt bosses, diff lobe,
starter, selector tower, clutch slave, pumps, coolant outlet."""
import math

from mathutils import Vector as V

from .layout import ANCHORS
from .mesh import circle

LY, LZ = ANCHORS["ds_left"][1], ANCHORS["ds_left"][2]  # diff axis (the lobe of the case)
X_BELL, X_CASE, X_END = -0.20, -0.305, -0.552  # engine face, bell/case parting plane, case end
# Case cross-section (y, z) at the parting plane (A) and at the far end (B): same 13 points, so the loft is all flat
# facets. Points 6-11 are the diff lobe: it is part of the case outline, not a separate cylinder.
A = [(0.10, 0.17), (0.16, 0.12), (0.16, -0.07), (0.12, -0.15), (0.03, -0.172), (-0.1405, -0.1695), (-0.19, -0.19), (-0.2395, -0.1695),
     (-0.26, -0.12), (-0.2395, -0.0705), (-0.16, -0.05), (-0.16, 0.12), (-0.10, 0.17)]
B = [(0.08, 0.135), (0.128, 0.10), (0.128, -0.07), (0.10, -0.13), (0.03, -0.155), (-0.1405, -0.1695), (-0.19, -0.19), (-0.2395, -0.1695),
     (-0.26, -0.12), (-0.2395, -0.0705), (-0.13, -0.05), (-0.13, 0.10), (-0.08, 0.135)]


def outline(x):
    t = min(max((X_CASE - x) / (X_CASE - X_END), 0.0), 1.0)
    return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(A, B)]


def ring(x, k=1.0):
    """Case section at x, scaled by k about its centre."""
    pts = outline(x)
    cy, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return [V((x, cy + (y - cy) * k, cz + (z - cz) * k)) for y, z in pts]


def build(sc):
    _case(sc)
    _diff(sc)
    _starter_and_slave(sc)
    _selector(sc)
    _head_end(sc)


def _case(sc):
    p = sc.part("gearbox", "alu")
    b = sc.part("gearbox_bolts", "steel")
    # bellhousing: engine-face flange, flared cone, ring of bolt bosses and gusset ribs
    p.lathe((X_BELL, 0, 0), (-1, 0, 0), [(0, 0.198), (0.024, 0.198), (0.024, 0.174), (0.105, 0.163)], n=24)
    for i in range(10):
        a = math.radians(36 * i + 18)
        y, z = 0.19 * math.cos(a), 0.19 * math.sin(a)
        if (y < 0.12 and z > -0.14) and not 115 < math.degrees(a) < 150:  # none on the front (pipes, starter) or at the slave
            p.box((X_BELL - 0.014, y, z), (0.036, 0.034, 0.03), rot=(a - math.pi / 2, 0, 0))
            b.bolt((X_BELL - 0.032, y, z), (-1, 0, 0), 0.008, 0.006)
    for i in range(8):  # gusset ribs from flange to cone
        a = math.radians(45 * i + 22)
        p.box((-0.258, 0.172 * math.cos(a), 0.172 * math.sin(a)), (0.07, 0.022, 0.01), rot=(a, 0, 0))
    # parting flange, then the faceted case
    p.skin([ring(X_CASE + 0.007, 1.065), ring(X_CASE - 0.021, 1.065)])
    p.skin([ring(X_CASE - 0.018), ring((X_CASE + X_END) / 2, 1.02), ring(X_END + 0.004)])
    for q in (1, 3, 5, 7, 9, 11):  # flange bolts, none on the front
        y, z = outline(X_CASE - 0.021)[q % 13]
        if y < 0.12:
            b.bolt(ring(X_CASE - 0.021, 1.045)[q % 13], (-1, 0, 0), 0.007, 0.006)
    top = lambda x: outline(x)[0][1] - 0.001
    rib = [(-0.002, -0.004), (0.006, -0.004), (0.006, 0.004), (-0.002, 0.004)]
    for y in (-0.07, 0.0, 0.07):  # cast ribs along the top
        p.sweep([(x, y, top(x)) for x in (-0.335, -0.40, -0.47, -0.54)], rib, up=(0, 0, 1))
    for x in (-0.40, -0.47, -0.53):  # fins up the flanks
        p.box((x, outline(x)[2][0], 0.02), (0.008, 0.02, 0.16))
        p.box((x, outline(x)[11][0], 0.06), (0.008, 0.02, 0.1))
    # end cover: bolted plate over the whole end (diff lobe too), with ribs across it
    end = sc.part("gearbox_end_cover", "alu")
    end.skin([ring(X_END + 0.004, 1.03), ring(-0.568, 1.03), ring(-0.572, 0.96)])
    for z in (-0.05, 0.06):
        end.box((-0.573, -0.01, z), (0.008, 0.22, 0.008))
    for y in (-0.06, 0.05):
        end.box((-0.573, y, 0.01), (0.008, 0.008, 0.2))
    end.cyl((-0.57, 0.0, 0.0), (-0.58, 0.0, 0.0), 0.034, n=12)
    for q in (0, 1, 2, 3, 4, 8, 10, 11, 12):
        b.bolt(ring(-0.572, 0.84)[q], (-1, 0, 0), 0.007, 0.006)
    b.bolt((-0.58, 0.0, 0.0), (-1, 0, 0), 0.012, 0.01)
    for x, z in ((-0.43, 0.07), (-0.505, -0.03)):  # bearing-cover pads on the front flank
        y0 = outline(x)[2][0]
        p.cyl((x, y0 - 0.004, z), (x, y0 + 0.01, z), 0.03, n=12)
        b.bolt((x, y0 + 0.01, z), (0, 1, 0), 0.008, 0.006)
    yf = outline(-0.46)[2][0]
    b.bolt((-0.46, yf - 0.002, -0.07), (0, 1, 0), 0.012, 0.012)  # fill plug
    b.bolt((-0.45, -0.258, LZ), (0, -1, 0), 0.012, 0.012)  # drain plug on the lobe
    sc.part("gearbox_breather", "plastic").cyl((-0.50, -0.02, top(-0.50) - 0.004), (-0.50, -0.02, top(-0.50) + 0.045), 0.01, n=10)


def _diff(sc):
    """The diff is the lobe of the case: a ribbed tube out to each driveshaft flange, bolted retainer rings."""
    p = sc.part("diff", "alu")
    ax = lambda x, r: circle(V((x, LY, LZ)), V((0, 1, 0)), V((0, 0, 1)), r, 12)
    p.skin([ax(X_CASE + 0.01, 0.07), ax(-0.222, 0.07), ax(-0.224, 0.06), ax(-0.208, 0.06)])  # toward the engine, ending in the right-hand flange boss
    p.skin([ax(-0.571, 0.066), ax(-0.578, 0.066)])  # retainer ring on the left-hand end
    for i in range(4):  # ribs along the lobe
        a = math.radians(90 * i + 45)
        p.box((-0.265, LY + 0.072 * math.cos(a), LZ + 0.072 * math.sin(a)), (0.07, 0.008, 0.008), rot=(a, 0, 0))
    b = sc.part("gearbox_bolts", "steel")
    for i in range(6):
        a = math.radians(60 * i)
        b.bolt((-0.578, LY + 0.055 * math.cos(a), LZ + 0.055 * math.sin(a)), (-1, 0, 0), 0.0055, 0.005)
    f = sc.part("driveshaft_flanges", "steel")
    f.cyl((-0.578, LY, LZ), V(ANCHORS["ds_left"]), 0.044, n=14)
    f.cyl((-0.222, LY, LZ), V(ANCHORS["ds_right"]), 0.044, n=14)
    for i in range(4):
        a = math.radians(90 * i + 45)
        for ax_, x in ((-1, -0.585), (1, -0.205)):
            f.bolt((x, LY + 0.03 * math.cos(a), LZ + 0.03 * math.sin(a)), (ax_, 0, 0), 0.0055, 0.006)


def _starter_and_slave(sc):
    y = 0.205  # starter on the front of the bellhousing, body alongside the case
    p = sc.part("starter", "cast")
    p.cyl((-0.34, y, -0.01), (-0.445, y, -0.01), 0.043, n=14)
    p.cyl((-0.288, y, -0.01), (-0.34, y, -0.01), 0.05, n=14)  # nose flange
    p.box((-0.265, 0.19, -0.01), (0.04, 0.05, 0.1), bevel=0.004)  # mounting boss on the bell
    s = sc.part("starter_solenoid", "steel")
    s.cyl((-0.35, y, 0.04), (-0.43, y, 0.04), 0.028, n=12)
    s.cyl((-0.43, y, 0.04), (-0.44, y, 0.04), 0.02, n=10)
    sc.part("starter_terminals", "red").cyl((-0.405, y, 0.068), (-0.405, y, 0.085), 0.008, n=8)
    sl = sc.part("clutch_slave", "steel")  # slave cylinder bolted on a boss on the bell, bleed nipple and line
    sl.cyl((-0.262, -0.104, 0.134), (-0.325, -0.104, 0.134), 0.018, n=12)
    sl.cyl((-0.288, -0.104, 0.152), (-0.288, -0.104, 0.168), 0.004, n=6)
    sc.part("clutch_slave_boss", "alu").box((-0.255, -0.104, 0.13), (0.03, 0.05, 0.05), bevel=0.004)
    sl.tube([(-0.325, -0.104, 0.134), (-0.34, -0.1, 0.19), (-0.30, -0.08, 0.26)], 0.003, n=6, bend=0.02)


def _selector(sc):
    """Selector tower on the top-rear of the case: two cable ends and the relay lever."""
    x, y = -0.41, -0.105
    zt = outline(x)[0][1]
    p = sc.part("selector", "alu")
    p.box((x, y, zt + 0.006), (0.11, 0.09, 0.016), bevel=0.003)  # base plate
    p.box((x, y, zt + 0.045), (0.08, 0.066, 0.062), bevel=0.006)  # tower
    p.cyl((x, y, zt + 0.075), (x, y, zt + 0.095), 0.03, n=14)
    st = sc.part("selector_cables", "steel")
    rb = sc.part("selector_boots", "rubber")
    for dx in (-0.025, 0.025):
        st.cyl((x + dx, y, zt + 0.085), (x + dx, y - 0.03, zt + 0.1), 0.009, n=8)
        rb.lathe((x + dx, y - 0.03, zt + 0.1), (0, -1, 0.5), [(0, 0.014), (0.015, 0.0085)], n=10)
        rb.tube([(x + dx, y - 0.046, zt + 0.108), (x + dx, y - 0.08, zt + 0.128), (x + dx - 0.01, y - 0.115, zt + 0.123)], 0.0045, n=6, bend=0.02)
    lv = sc.part("selector_lever", "cast")  # relay lever: pivot pin through the tower, arm and ball end
    lv.cyl((x - 0.02, y - 0.032, zt + 0.045), (x - 0.02, y - 0.05, zt + 0.045), 0.008, n=8)
    lv.box((x - 0.02, y - 0.05, zt + 0.07), (0.012, 0.01, 0.06), bevel=0.002)
    lv.cyl((x - 0.02, y - 0.05, zt + 0.098), (x - 0.02, y - 0.05, zt + 0.108), 0.007, n=8)


def _head_end(sc):
    """Tandem pump and coolant outlet on the gearbox end of the head."""
    p = sc.part("tandem_pump", "alu")
    py, pz = -0.06, 0.285
    p.box((-0.205, py, pz), (0.012, 0.08, 0.075), bevel=0.003)
    p.cyl((-0.21, py, pz), (-0.265, py, pz), 0.03, n=14)
    p.cyl((-0.265, py, pz), (-0.285, py, pz), 0.02, n=12)
    for dy in (-0.012, 0.012):  # fuel nipples
        sc.part("pump_nipples", "steel").cyl((-0.235, py + dy, pz + 0.025), (-0.235, py + dy, pz + 0.045), 0.006, n=8)
    f = sc.part("fuel_lines", "steel")
    f.tube([(-0.235, py - 0.012, pz + 0.045), (-0.235, py - 0.03, 0.332), (-0.255, -0.11, 0.322), (-0.27, -0.16, 0.30)], 0.0045, n=6, bend=0.02)
    f.tube([(-0.235, py + 0.012, pz + 0.045), (-0.238, py + 0.03, 0.332), (-0.262, -0.025, 0.322), (-0.28, -0.1, 0.31), (-0.285, -0.16, 0.285)], 0.0045, n=6, bend=0.02)
    sc.part("vacuum_hose_pump", "rubber").tube([(-0.285, py, pz), (-0.30, py - 0.01, 0.30), (-0.30, -0.14, 0.255)], 0.006, n=6, bend=0.02)
    c = sc.part("coolant_flange", "plastic")
    c.cyl((-0.2, 0.045, 0.285), (-0.238, 0.045, 0.285), 0.03, n=14)
    c.tube([(-0.238, 0.045, 0.285), (-0.25, 0.045, 0.30), (-0.265, 0.05, 0.30)], 0.021, n=12, bend=0.02)
    rt = ANCHORS["rad_top"]
    h = sc.part("coolant_hoses", "rubber")
    h.tube([(-0.262, 0.05, 0.30), (rt[0], 0.07, rt[2]), V(rt)], 0.019, n=12, bend=0.03, rings=(0.05, -0.03, 0.045, 0.1))
    rb = ANCHORS["rad_bottom"]
    sc.part("coolant_pipe", "steel").tube([(rb[0], 0.125, rb[2]), (rb[0], 0.19, rb[2])], 0.012, n=10)
    h.tube([(rb[0], 0.19, rb[2]), V(rb)], 0.0195, n=12, rings=(0.015, -0.015, 0.045, 0.1))
    cl = sc.part("coolant_clamps", "steel")
    for pos in ((-0.266, 0.075, 0.30), (rt[0], rt[1] - 0.014, rt[2]), (rb[0], rb[1] - 0.014, rb[2])):
        cl.cyl(V(pos), V(pos) + V((0, 1, 0)) * 0.01, 0.0235, n=12)
