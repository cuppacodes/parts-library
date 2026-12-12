"""The big black engine top cover: domed shell with rim and ribs, oil-filler notch, rubber mount points."""
import math

from mathutils import Vector as V

XL, XR, HW, Z0 = -0.235, 0.255, 0.15, 0.335  # plan extent, half width, underside height
XC, RHO = (XL + XR) / 2, 0.04  # centre, plan corner radius
NOTCH = (-0.15, 0.036)  # oil filler cut-out: centre x, radius
MOUNTS = ((-0.20, -0.095), (-0.20, 0.095), (0.215, -0.095), (0.215, 0.095))
OIL_CAP = (-0.15, 0.13)


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def top(x, y):
    """Height of the cover's top plateau."""
    nx, ny = (x - XC) / ((XR - XL) / 2), y / HW
    return 0.415 + 0.022 * (1 - nx * nx) * (1 - ny * ny) - 0.05 * smooth((y - 0.045) / 0.105) - 0.012 * smooth((-y - 0.09) / 0.06)


def stations():
    """x positions with the half width of the plan outline: rounded ends and the filler notch."""
    xs = [(XL + RHO * (1 - math.cos(a)), HW - RHO + RHO * math.sin(a)) for a in (0, math.pi / 6, math.pi / 3, math.pi / 2)]
    xs += [(XR - RHO * (1 - math.cos(a)), HW - RHO + RHO * math.sin(a)) for a in (math.pi / 2, math.pi / 3, math.pi / 6, 0)]
    xs += [(x, HW) for x in (-0.11, -0.07, -0.03, 0.01, 0.05, 0.09, 0.13, 0.17, 0.205)]
    xs += [(NOTCH[0] + d, HW) for d in (-0.036, -0.032, -0.02, 0, 0.02, 0.032, 0.036)]
    return sorted(xs)


def section(x, hw):
    nd = NOTCH[1] ** 2 - (x - NOTCH[0]) ** 2
    yf = HW - (math.sqrt(nd) if nd > 0 else 0.0)
    yb = -hw
    if hw < HW:  # rounded end: both sides pull in
        yf = min(yf, hw)
    t = lambda y: top(x, y)
    y0, y1 = yb + 0.02, yf - 0.05
    pts = [(yb, Z0), (yb, t(yb)), (yb + 0.008, t(yb + 0.008) + 0.007)]
    pts += [(y0 + (y1 - y0) * k / 6, t(y0 + (y1 - y0) * k / 6)) for k in range(7)]
    pts += [(yf - 0.025, t(yf - 0.025) + 0.001), (yf - 0.01, t(yf - 0.01) + 0.005), (yf, t(yf)), (yf, Z0)]
    return pts


def build(sc):
    p = sc.part("top_cover", "plastic")
    p.skin([[V((x, y, z)) for y, z in section(x, hw)] for x, hw in stations()])
    for x in (-0.07, 0.065, 0.19):  # raised cross ribs
        path = [(x, y, top(x, y) + 0.001) for y in (-0.10 + 0.19 * k / 7 for k in range(8))]
        p.sweep(path, [(-0.002, -0.004), (0.005, -0.004), (0.005, 0.004), (-0.002, 0.004)], up=(0, 0, 1))
    for y in (-0.045, 0.02):  # raised long ribs
        path = [(x, y, top(x, y) + 0.001) for x in (-0.19 + 0.38 * k / 9 for k in range(10))]
        p.sweep(path, [(-0.002, -0.004), (0.005, -0.004), (0.005, 0.004), (-0.002, 0.004)], up=(0, 0, 1))
    rubber = sc.part("cover_grommets", "rubber")
    for x, y in MOUNTS:  # recessed collar with a rubber grommet in it
        z = top(x, y)
        p.lathe((x, y, z), (0, 0, 1), [(-0.006, 0.022), (0.004, 0.022), (0.004, 0.0165), (-0.003, 0.0165), (-0.003, 0)], n=10)
        rubber.cyl((x, y, z - 0.003), (x, y, z + 0.003), 0.012, n=10)
    ox, oy = OIL_CAP
    sc.part("oil_neck", "alu").cyl((ox, oy, 0.30), (ox, oy, 0.362), 0.022, n=12)
    sc.part("oil_cap", "plastic").lathe((ox, oy, 0.36), (0, 0, 1), [(0, 0.031), (0.012, 0.031), (0.018, 0.027), (0.026, 0.027), (0.029, 0.02), (0.029, 0)], n=14)
    sc.part("oil_cap_ring", "yellow").lathe((ox, oy, 0.372), (0, 0, 1), [(0, 0.0275), (0, 0.0335), (0.006, 0.0335), (0.006, 0.0275)], n=14, closed=True)
