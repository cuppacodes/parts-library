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


def case_k(x):
    """Radial scale of the case skin at x (it bulges 2 % half way along), so ribs and fittings sit on the surface."""
    x0, xm, x1 = X_CASE - 0.018, (X_CASE + X_END) / 2, X_END + 0.004
    f = (x0 - x) / (x0 - xm) if x > xm else (x - x1) / (xm - x1)
    return 1.0 + 0.02 * min(max(f, 0.0), 1.0)


def surf(x, q, dk=0.0):
    """Point q of the case outline on the skin at x (dk pushes it out or in)."""
    return ring(x, case_k(x) + dk)[q]


def build(sc):
    _case(sc)
    _diff(sc)
    _starter_and_slave(sc)
    _selector(sc)
    _senders(sc)
    _head_end(sc)


def _case(sc):
    p = sc.part("gearbox", "alu")
    b = sc.part("gearbox_bolts", "steel")
    _bell(p, b)
    _shell(p, b)
    _end_cover(sc, b)
    _pads_and_plugs(sc, p, b)
    sc.part("gearbox_breather", "plastic").cyl((-0.50, -0.02, surf(-0.50, 0).z - 0.004), (-0.50, -0.02, surf(-0.50, 0).z + 0.045), 0.01, n=10)


def _bell(p, b):
    """Bellhousing: engine-face flange, flared cone with a stiffening bead, round bolt bosses and tapered webs."""
    p.lathe((X_BELL, 0, 0), (-1, 0, 0), [(0, 0.198), (0.024, 0.198), (0.024, 0.174), (0.105, 0.163)], n=24)
    p.lathe((X_BELL, 0, 0), (-1, 0, 0), [(0.05, 0.166), (0.054, 0.1735), (0.066, 0.1735), (0.07, 0.166)], n=24, closed=True)
    for i in range(20):
        a = math.radians(18 * i + 9)
        c, s = math.cos(a), math.sin(a)
        if c > 0.85:  # starter side
            continue
        p.gusset((X_BELL - 0.024, 0.172 * c, 0.172 * s), (-1, 0, 0), (0, c, s), 0.06, 0.022, 0.0, 0.009)
        if 0.19 * c < 0.12 and 0.19 * s > -0.14 and not 115 < math.degrees(a) < 150:  # none on the front (pipes, starter) or at the slave
            y, z = 0.186 * c, 0.186 * s
            p.cyl((X_BELL - 0.002, y, z), (X_BELL - 0.032, y, z), 0.0155, n=8)
            b.bolt((X_BELL - 0.032, y, z), (-1, 0, 0), 0.0075, 0.006)


def _bead(p, x, w=0.014, h=0.025):
    """Raised casting band all the way round the case at x."""
    k = case_k(x)
    p.skin([ring(x + w / 2, k - 0.012), ring(x, k + h), ring(x - w / 2, k - 0.012)], closed=True)


def _shell(p, b):
    """Parting flange (with the casting parting line grooved round it, bolt bosses), the faceted case, ribs and bands."""
    xa = X_CASE + 0.007
    p.skin([ring(xa, 1.065), ring(X_CASE + 0.0015, 1.065), ring(X_CASE + 0.0015, 1.045), ring(X_CASE - 0.0015, 1.045),
            ring(X_CASE - 0.0015, 1.065), ring(X_CASE - 0.021, 1.065)])
    p.skin([ring(X_CASE - 0.018), ring((X_CASE + X_END) / 2, 1.02), ring(X_END + 0.004)])
    rr = ring(X_CASE - 0.021, 1.04)
    for i in range(13):  # a boss with a bolt head at every outline corner and the middle of each long edge
        a, c = rr[i], rr[(i + 1) % 13]
        for s in [a] + [(a + c) / 2] * ((a - c).length > 0.09):
            if (s.y > 0.14 and -0.08 < s.z < 0.06) or s.z < -0.185 or s.y < -0.255:  # starter in front, floor and rear of the lobe (keep the envelope)
                continue
            p.cyl((xa - 0.001, s.y, s.z), (X_CASE - 0.024, s.y, s.z), 0.0085, n=8)
            b.bolt((X_CASE - 0.024, s.y, s.z), (-1, 0, 0), 0.0065, 0.006)
    rib = [(-0.003, -0.0035), (0.0045, -0.0035), (0.0045, 0.0035), (-0.003, 0.0035)]
    for y in (-0.07, 0.0, 0.07):  # cast ribs along the top
        p.sweep([(x, y, surf(x, 0).z) for x in (-0.335, -0.40, -0.47, -0.54)], rib, up=(0, 0, 1))
    for x in (-0.345, -0.505):  # cross webs
        p.box((x, 0.0, surf(x, 0).z + 0.0005), (0.007, 0.17, 0.008))
    for x in (-0.40, -0.47, -0.53):  # fins up the flanks
        p.box((x, outline(x)[2][0], 0.02), (0.008, 0.02, 0.16))
        p.box((x, outline(x)[11][0], 0.06), (0.008, 0.02, 0.1))
    for x in (-0.372, -0.49):
        _bead(p, x)


def _end_cover(sc, b):
    """End cover: bolted plate over the whole end (diff lobe too), rim lip, centre boss ring, crossed and diagonal ribs."""
    end = sc.part("gearbox_end_cover", "alu")
    end.skin([ring(X_END + 0.004, 1.03), ring(-0.568, 1.03), ring(-0.572, 0.96)])
    for z in (-0.05, 0.06):
        end.box((-0.573, -0.01, z), (0.008, 0.22, 0.008))
    for y in (-0.06, 0.05):
        end.box((-0.5735, y, 0.01), (0.006, 0.008, 0.2))
    for i in range(4):  # diagonal ribs out from the centre boss
        a = math.radians(90 * i + 45)
        end.gusset((-0.572, 0.05 * math.cos(a), 0.05 * math.sin(a)), (0, math.cos(a), math.sin(a)), (-1, 0, 0), 0.09, 0.009, 0.004, 0.008)
    end.cyl((-0.57, 0.0, 0.0), (-0.58, 0.0, 0.0), 0.034, n=12)
    end.lathe((-0.572, 0, 0), (-1, 0, 0), [(-0.003, 0.05), (0.0, 0.053), (0.004, 0.053), (0.007, 0.05)], n=16, closed=True)
    end.skin([ring(-0.560, 1.03), ring(-0.566, 1.045), ring(-0.570, 1.03)], closed=True)  # rim lip round the cover
    rr = ring(-0.572, 0.84)
    for q in (0, 1, 2, 3, 4, 8, 10, 11, 12):
        b.bolt(rr[q], (-1, 0, 0), 0.007, 0.006)
    b.bolt((-0.58, 0.0, 0.0), (-1, 0, 0), 0.012, 0.01)


def _pads_and_plugs(sc, p, b):
    """Bearing-cover pads (three bolts each) on the front flank, fill plug and drain plug on bosses."""
    for x, z in ((-0.43, 0.07), (-0.505, -0.03)):
        y0 = outline(x)[2][0]
        p.cyl((x, y0 - 0.004, z), (x, y0 + 0.01, z), 0.03, n=12)
        p.cyl((x, y0 + 0.01, z), (x, y0 + 0.0135, z), 0.012, n=10)
        for i in range(3):
            a = math.radians(120 * i + 90)
            b.bolt((x + 0.02 * math.cos(a), y0 + 0.01, z + 0.02 * math.sin(a)), (0, 1, 0), 0.006, 0.006)
    xf, zf = -0.46, -0.07  # fill plug on the front flank
    ys = surf(xf, 2).y
    p.cyl((xf, ys - 0.012, zf), (xf, ys + 0.004, zf), 0.016, n=12)
    b.cyl((xf, ys + 0.004, zf), (xf, ys + 0.006, zf), 0.0145, n=12)
    b.bolt((xf, ys + 0.006, zf), (0, 1, 0), 0.0115, 0.009)
    xd = -0.45  # drain plug on the lobe
    yd = surf(xd, 8).y
    p.cyl((xd, yd + 0.012, LZ), (xd, yd - 0.001, LZ), 0.019, n=12)
    b.cyl((xd, yd - 0.001, LZ), (xd, yd - 0.002, LZ), 0.0145, n=12)
    b.bolt((xd, yd - 0.002, LZ), (0, -1, 0), 0.0115, 0.007)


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
    sl.cyl((-0.288, -0.104, 0.152), (-0.288, -0.104, 0.158), 0.0075, n=6)  # bleed nipple hex
    sc.part("clutch_slave_cap", "plastic").cyl((-0.288, -0.104, 0.166), (-0.288, -0.104, 0.178), 0.0055, n=8)  # dust cap
    sl.cyl((-0.298, -0.104, 0.134), (-0.304, -0.104, 0.134), 0.021, n=12)  # body bands
    sl.cyl((-0.32, -0.104, 0.134), (-0.325, -0.104, 0.134), 0.0215, n=12)
    sl.cyl((-0.322, -0.104, 0.134), (-0.322, -0.104, 0.151), 0.0075, n=6)  # hydraulic union on the body
    for dy in (-0.017, 0.017):  # mounting ears on the boss
        sl.bolt((-0.24, -0.104 + dy, 0.134 + 0.027), (0, 0, 1), 0.0065, 0.006)
    sc.part("clutch_slave_boot", "rubber").lathe((-0.262, -0.104, 0.134), (1, 0, 0), [(0.0, 0.019), (0.01, 0.0135), (0.02, 0.019), (0.03, 0.0135), (0.038, 0.011)], n=12)  # bell-hole dust boot
    for t in (0.35, 0.8):  # line clips
        q = V((-0.325, -0.104, 0.134)).lerp(V((-0.34, -0.1, 0.19)), t)
        sl.cyl(q + V((0, 0, -0.002)), q + V((0, 0, 0.004)), 0.006, n=8)


def _selector(sc):
    """Selector tower on the top-rear of the case: two cable ends and the relay lever."""
    x, y = -0.41, -0.105
    zt = outline(x)[0][1]
    p = sc.part("selector", "alu")
    p.box((x, y, zt + 0.006), (0.11, 0.09, 0.016), bevel=0.003)  # base plate
    p.box((x, y, zt + 0.045), (0.08, 0.066, 0.062), bevel=0.006)  # tower
    p.cyl((x, y, zt + 0.075), (x, y, zt + 0.095), 0.03, n=14)
    for i in range(6):  # top cover bolts
        a = math.radians(60 * i + 30)
        sc.part("gearbox_bolts", "steel").bolt((x + 0.021 * math.cos(a), y + 0.021 * math.sin(a), zt + 0.095), (0, 0, 1), 0.0055, 0.005)
    for sx in (-1, 1):  # base plate bolts
        sc.part("gearbox_bolts", "steel").bolt((x + 0.045 * sx, y + 0.032, zt + 0.014), (0, 0, 1), 0.0065, 0.006)
        sc.part("gearbox_bolts", "steel").bolt((x + 0.045 * sx, y - 0.032, zt + 0.014), (0, 0, 1), 0.0065, 0.006)
    br = sc.part("selector_bracket", "steel")  # stamped cable bracket on the back of the tower
    br.box((x, y - 0.0355, zt + 0.078), (0.095, 0.004, 0.044), bevel=0.0015)
    for sx in (-1, 1):
        br.bolt((x + 0.038 * sx, y - 0.0375, zt + 0.058), (0, -1, 0), 0.0055, 0.005)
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


def _senders(sc):
    """Reverse-light switch with its plug on the rear flank, speed (VSS) sender with a plug on the ledge over the lobe."""
    x = -0.37  # reverse switch: boss, hex body, plastic plug and a short lead
    yw, z = surf(x, 10).y, 0.04
    sc.part("gearbox", "alu").cyl((x, yw + 0.01, z), (x, yw - 0.008, z), 0.017, n=12)
    sw = sc.part("reverse_switch", "steel")
    sw.cyl((x, yw - 0.008, z), (x, yw - 0.022, z), 0.0115, n=6)
    sw.cyl((x, yw - 0.022, z), (x, yw - 0.03, z), 0.007, n=8)
    pl = sc.part("reverse_switch_plug", "plastic")
    pl.box((x, yw - 0.047, z), (0.026, 0.02, 0.03), bevel=0.003)
    pl.box((x, yw - 0.047, z + 0.019), (0.014, 0.012, 0.008))  # locking tab
    sc.part("sender_leads", "rubber").tube([(x, yw - 0.057, z), (x - 0.02, yw - 0.08, z - 0.012), (x - 0.06, yw - 0.088, z - 0.025)], 0.0045, n=6, bend=0.02)
    xs = -0.40  # speed sender
    m = (surf(xs, 9) + surf(xs, 10)) / 2
    sc.part("gearbox", "alu").cyl((xs, m.y, m.z - 0.008), (xs, m.y, m.z + 0.012), 0.017, n=10)
    vs = sc.part("speed_sender", "steel")
    vs.cyl((xs, m.y, m.z + 0.012), (xs, m.y, m.z + 0.028), 0.0095, n=8)
    vs.cyl((xs, m.y, m.z + 0.024), (xs, m.y, m.z + 0.028), 0.013, n=6)
    sc.part("speed_sender_plug", "plastic").box((xs, m.y, m.z + 0.044), (0.022, 0.026, 0.026), bevel=0.003)
    sc.part("sender_leads", "rubber").tube([(xs, m.y, m.z + 0.057), (xs - 0.01, m.y - 0.02, m.z + 0.075), (xs - 0.05, m.y - 0.03, m.z + 0.08)], 0.0045, n=6, bend=0.02)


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
