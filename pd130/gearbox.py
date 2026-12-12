"""02J transaxle and the gearbox end of the engine: bellhousing, case, diff, starter, selector, pumps, coolant outlet."""
import math

from mathutils import Vector as V

from .layout import ANCHORS
from .mesh import superellipse


def build(sc):
    _case(sc)
    _diff(sc)
    _starter_and_slave(sc)
    _selector(sc)
    _head_end(sc)


# (x, centre y, centre z, half y, half z, squareness) of the case cross-sections, bell end first
STATIONS = ((-0.20, 0.0, 0.0, 0.178, 0.178, 2.0), (-0.305, 0.0, 0.0, 0.172, 0.172, 2.0), (-0.345, 0.0, 0.0, 0.160, 0.170, 3.0),
            (-0.46, -0.005, 0.0, 0.152, 0.158, 3.5), (-0.575, -0.01, -0.01, 0.128, 0.128, 3.5))


def _station(x):
    """Case cross-section parameters interpolated at x."""
    for a, b in zip(STATIONS, STATIONS[1:]):
        if b[0] <= x <= a[0]:
            t = (a[0] - x) / (a[0] - b[0])
            return [a[i] + (b[i] - a[i]) * t for i in range(1, 6)]
    raise ValueError(x)


def _on_case(x, u, side):
    """Point just under the case surface: on top (side "top", u = y) or at its flank (side = +1/-1 in y, u = z)."""
    cy, cz, hy, hz, k = _station(x)
    if side == "top":
        return (x, u, cz + hz * (1 - abs((u - cy) / hy) ** k) ** (1 / k) - 0.001)
    return (x, cy + side * hy * (1 - abs((u - cz) / hz) ** k) ** (1 / k) * 0.995, u)


def _case(sc):
    p = sc.part("gearbox", "alu")
    p.skin([[V((x, y, z)) for y, z in superellipse(cy, cz, hy, hz, 24, k)] for x, cy, cz, hy, hz, k in STATIONS])
    p.skin([[V((x, y, z)) for y, z in superellipse(0, 0, h, h, 24, 2.0)] for x, h in ((-0.298, 0.186), (-0.326, 0.186))])  # bell / case parting flange
    for i in range(12):  # bolt lugs round the bell flange (the front ones are left off for the pipes)
        a = math.radians(30 * i)
        y, z = 0.19 * math.cos(a), 0.19 * math.sin(a)
        if y < 0.12 and z > -0.14:
            p.box((-0.228, y, z), (0.056, 0.03, 0.03), rot=(a, 0, 0))
    rib = [(-0.002, -0.004), (0.006, -0.004), (0.006, 0.004), (-0.002, 0.004)]
    for y in (-0.07, 0.0, 0.07):  # cast ribs along the top of the case
        p.sweep([_on_case(x, y, "top") for x in (-0.335, -0.40, -0.47, -0.53, -0.57)], rib, up=(0, 0, 1))
    for x in (-0.42, -0.52):  # and fins up the flanks
        for s in (1, -1):
            fin = [(-0.004, -0.002 * s), (0.004, -0.002 * s), (0.004, 0.006 * s), (-0.004, 0.006 * s)]
            p.sweep([_on_case(x, z, s) for z in (-0.09, -0.04, 0.0, 0.04, 0.09)], fin, up=(1, 0, 0))
    end = sc.part("gearbox_end_cover", "alu")
    end.skin([[V((x, y, z)) for y, z in superellipse(-0.01, -0.01, h, h, 24, 3.5)] for x, h in ((-0.572, 0.132), (-0.588, 0.118))])
    b = sc.part("gearbox_bolts", "steel")
    for i in range(6):
        a = math.radians(60 * i + 20)
        b.bolt((-0.588, -0.01 + 0.105 * math.cos(a), -0.01 + 0.105 * math.sin(a)), (-1, 0, 0), 0.007, 0.006)
    for a in (0.3, 1.3, 2.3, 3.5, 4.5):  # bell / case parting-flange bolts, none on the front
        b.bolt((-0.326, 0.178 * math.cos(a + 1.2), 0.178 * math.sin(a + 1.2)), (-1, 0, 0), 0.007, 0.006)
    b.bolt((-0.588, -0.01, -0.01), (-1, 0, 0), 0.012, 0.01)
    b.bolt((-0.46, 0.155, -0.07), (0, 1, 0), 0.012, 0.012)  # fill plug
    b.bolt((-0.5, -0.135, -0.1), (0, -1, 0), 0.012, 0.012)
    sc.part("gearbox_breather", "plastic").cyl((-0.50, -0.02, 0.15), (-0.50, -0.02, 0.185), 0.01, n=10)


def _diff(sc):
    ly, lz = ANCHORS["ds_left"][1], ANCHORS["ds_left"][2]
    p = sc.part("diff", "alu")
    p.lathe((-0.58, ly, lz), (1, 0, 0), [(0, 0.034), (0.035, 0.034), (0.035, 0.06), (0.045, 0.072), (0.27, 0.072), (0.28, 0.06), (0.28, 0.036), (0.36, 0.036)], n=16)
    f = sc.part("driveshaft_flanges", "steel")
    f.cyl((-0.574, ly, lz), V(ANCHORS["ds_left"]), 0.044, n=14)
    f.cyl((-0.222, ly, lz), V(ANCHORS["ds_right"]), 0.044, n=14)
    for i in range(4):
        a = math.radians(90 * i + 45)
        for ax, x in ((-1, -0.585), (1, -0.205)):
            f.bolt((x, ly + 0.03 * math.cos(a), lz + 0.03 * math.sin(a)), (ax, 0, 0), 0.0055, 0.006)


def _starter_and_slave(sc):
    y = 0.182
    p = sc.part("starter", "cast")
    p.cyl((-0.33, y, -0.01), (-0.43, y, -0.01), 0.043, n=14)
    p.cyl((-0.30, y, -0.01), (-0.33, y, -0.01), 0.05, n=14)  # nose flange
    s = sc.part("starter_solenoid", "steel")
    s.cyl((-0.34, y, 0.04), (-0.42, y, 0.04), 0.028, n=12)
    s.cyl((-0.42, y, 0.04), (-0.435, y, 0.04), 0.02, n=10)
    sc.part("starter_terminals", "red").cyl((-0.395, y, 0.068), (-0.395, y, 0.085), 0.008, n=8)
    sl = sc.part("clutch_slave", "steel")
    sl.cyl((-0.268, -0.115, 0.13), (-0.33, -0.115, 0.13), 0.018, n=12)
    sl.tube([(-0.33, -0.115, 0.13), (-0.34, -0.1, 0.19), (-0.30, -0.08, 0.26)], 0.003, n=6, bend=0.02)


def _selector(sc):
    p = sc.part("selector", "alu")
    p.box((-0.41, -0.105, 0.2), (0.09, 0.075, 0.075), bevel=0.006)
    p.cyl((-0.41, -0.105, 0.235), (-0.41, -0.105, 0.255), 0.03, n=14)
    st = sc.part("selector_cables", "steel")
    rb = sc.part("selector_boots", "rubber")
    for x in (-0.435, -0.385):
        st.cyl((x, -0.105, 0.245), (x, -0.135, 0.262), 0.009, n=8)
        rb.lathe((x, -0.135, 0.262), (0, -1, 0.5), [(0, 0.014), (0.015, 0.0085)], n=10)
        rb.tube([(x, -0.151, 0.27), (x, -0.185, 0.29), (x - 0.01, -0.22, 0.285)], 0.0045, n=6, bend=0.02)
    sc.part("selector_lever", "cast").box((-0.40, -0.105, 0.13), (0.03, 0.05, 0.026), bevel=0.003)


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
    h.tube([(-0.262, 0.05, 0.30), (rt[0], 0.07, rt[2]), V(rt)], 0.019, n=12, bend=0.03)
    rb = ANCHORS["rad_bottom"]
    sc.part("coolant_pipe", "steel").tube([(rb[0], 0.125, rb[2]), (rb[0], 0.19, rb[2])], 0.012, n=10)
    h.tube([(rb[0], 0.19, rb[2]), V(rb)], 0.0195, n=12)
    cl = sc.part("coolant_clamps", "steel")
    for pos in ((-0.266, 0.075, 0.30), (rt[0], rt[1] - 0.014, rt[2]), (rb[0], rb[1] - 0.014, rb[2])):
        cl.cyl(V(pos), V(pos) + V((0, 1, 0)) * 0.01, 0.0235, n=12)
