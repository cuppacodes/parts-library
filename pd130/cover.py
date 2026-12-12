"""The Mk4-era (2000-2004) engine top cover, one object `pd_cover`, plus the oil filler cap that pokes through it.
The cap, its neck and the dipstick are separate objects: they stay when the cover is taken off."""
import math

from mathutils import Vector as V

from .mesh import fillet

XL, XR, YR, YF, Z0 = -0.235, 0.255, -0.15, 0.235, 0.32  # plan extent and the flat underside
XC, HX = (XL + XR) / 2, (XR - XL) / 2
H0, RP = 0.435, 0.03  # top height at the middle, plan corner radius (= roll radius at the x ends)
OIL = (-0.15, -0.075)  # filler hole / cap centre
DIP = (-0.15, 0.191)  # dipstick hole centre (the handle ring sits here)
PLATE = (0.05, -0.02, 0.28, 0.16)  # badge plate centre x, y and size: left plain


def top_z(x, y):
    """Height of the top between the rear roll and the front shoulder (the crowned plateau)."""
    h = H0 - 0.010 * ((x - XC) / HX) ** 2
    return h + 0.005 * (1 - abs(y + 0.03) / (0.12 if y < -0.03 else 0.125))


def stations():
    xs = [XL + d for d in (0, 0.004, 0.011, 0.02, 0.03)] + [-0.14, -0.075, -0.01, 0.055, 0.12, 0.185]
    return xs + [XR - d for d in (0.03, 0.02, 0.011, 0.004, 0)]


def section(x):
    """(y, z) outline at x: rounded rear edge, arched top, steep front shoulder, a chin with the dipstick hole, front lip."""
    h = H0 - 0.010 * ((x - XC) / HX) ** 2
    d = min(x - XL, XR - x)
    inset = RP - math.sqrt(RP * RP - (RP - d) ** 2) if d < RP else 0.0
    path = [(YR, Z0), (YR, h), (-0.03, h + 0.005), (0.095, h), (0.145, 0.372), (YF, 0.343), (YF, Z0)]
    pts = fillet(path, [0, 0.03, 0.05, 0.035, 0.03, 0.015, 0], 3)
    yb, yf, sq = YR + inset, YF - inset, (H0 - Z0 - inset) / (H0 - Z0)
    return [(yb + (p.x - YR) * (yf - yb) / (YF - YR), Z0 + (p.y - Z0) * sq) for p in pts]


def build(sc):
    p = sc.part("cover", "plastic")
    p.skin([[V((x, y, z)) for y, z in section(x)] for x in stations()])
    p.carve((OIL[0], OIL[1], 0.30), (OIL[0], OIL[1], 0.46), 0.0365)
    p.carve((DIP[0], DIP[1], 0.28), (DIP[0], DIP[1], 0.46), 0.026)
    zc = top_z(*OIL)  # raised collar round the filler hole
    p.lathe((OIL[0], OIL[1], zc), (0, 0, 1), [(-0.010, 0.0355), (0.006, 0.0355), (0.006, 0.040), (0.003, 0.0435), (-0.010, 0.0435)], n=20, closed=True)
    px, py, sx, sy = PLATE
    zp = top_z(px, -0.03) + 0.003  # flat plate raised ~3 mm at its crown
    p.box((px, py, zp - 0.008), (sx, sy, 0.016), bevel=0.0025)
    z0 = 0.413  # filler cap: neck on the cam cover, black lid with a yellow band
    sc.part("oil_neck", "plastic").cyl((OIL[0], OIL[1], 0.345), (OIL[0], OIL[1], z0 + 0.004), 0.028, n=12)
    sc.part("oil_cap", "plastic").lathe((OIL[0], OIL[1], z0), (0, 0, 1), [(0, 0.031), (0.012, 0.031), (0.018, 0.027), (0.026, 0.027), (0.029, 0.02), (0.029, 0)], n=14)
    sc.part("oil_cap_ring", "yellow").lathe((OIL[0], OIL[1], z0 + 0.012), (0, 0, 1), [(0, 0.0275), (0, 0.0335), (0.006, 0.0335), (0.006, 0.0275)], n=14, closed=True)
