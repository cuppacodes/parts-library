"""Cast-iron block, alloy sump, alloy head with cam cover, oil filter housing and the dipstick."""
import math

from mathutils import Vector as V

from .mesh import rounded_rect


def build(sc):
    _block(sc)
    _sump(sc)
    _head(sc)
    _cam_cover(sc)
    _oil_filter(sc)
    _dipstick(sc)


def _block(sc):
    p = sc.part("block", "cast")
    p.box((0, 0, 0.075), (0.40, 0.25, 0.29), bevel=0.006)
    p.box((0, 0, -0.068), (0.42, 0.27, 0.014), bevel=0.003)  # sump flange on the block
    for s in (1, -1):
        for x in (-0.088, 0.0, 0.088):  # vertical ribs between the bores
            p.box((x, s * 0.131, 0.07), (0.014, 0.012, 0.21))
        for z in (0.0, 0.16):
            p.box((0, s * 0.130, z), (0.38, 0.010, 0.012))
    p.box((0, 0, 0.221), (0.405, 0.255, 0.004))  # deck lip under the gasket
    g = sc.part("head_gasket", "steel")
    g.box((0, 0, 0.222), (0.41, 0.24, 0.003))


def _sump(sc):
    p = sc.part("sump", "alu")
    p.box((0, 0, -0.081), (0.42, 0.28, 0.014), bevel=0.003)
    ring = lambda z, x0, x1, y, r: [(x, yy, z) for x, yy in rounded_rect(x0, x1, -y, y, r, 2)]
    p.skin([[V(q) for q in ring(-0.088, -0.205, 0.195, 0.125, 0.02)],
            [V(q) for q in ring(-0.150, -0.200, 0.190, 0.118, 0.022)],
            [V(q) for q in ring(-0.190, -0.185, 0.175, 0.100, 0.03)]])
    for s in (1, -1):
        for x in (-0.1, 0.0, 0.1):
            p.box((x, s * 0.118, -0.135), (0.012, 0.016, 0.07))
    p.cyl((0.10, 0.118, -0.165), (0.10, 0.136, -0.165), 0.018, n=12)
    sc.part("sump_plug", "steel").bolt((0.10, 0.136, -0.165), (0, 1, 0), 0.011, 0.012)


def _head(sc):
    p = sc.part("head", "alu")
    p.box((0, 0, 0.285), (0.40, 0.23, 0.13), bevel=0.005)
    for x in (-0.176, -0.088, 0.0, 0.088, 0.176):  # head-bolt bosses down the front (the rear is under the heat shield)
        p.cyl((x, 0.118, 0.23), (x, 0.118, 0.33), 0.011, n=8)


def _cam_cover(sc):
    """Black plastic cam cover: ribbed slab with a raised centre panel and a row of bolts down each long side."""
    p = sc.part("cam_cover", "plastic")
    p.box((0, 0, 0.368), (0.39, 0.16, 0.044), bevel=0.008, seg=2)
    p.box((0, 0.005, 0.392), (0.31, 0.10, 0.012), bevel=0.004)  # raised centre panel
    for x in (-0.12, -0.04, 0.04, 0.12):  # transverse ribs over the panel
        p.box((x, 0.005, 0.399), (0.008, 0.10, 0.004))
    for s in (1, -1):  # ribs down the sloping long sides
        for x in (-0.17, -0.085, 0.0, 0.085, 0.17):
            p.box((x, s * 0.077, 0.372), (0.008, 0.012, 0.03))
    b = sc.part("cam_cover_bolts", "steel")
    for s in (1, -1):
        for x in (-0.17, -0.085, 0.0, 0.085, 0.17):
            b.bolt((x, s * 0.063, 0.39), (0, 0, 1), 0.0065, 0.008)


def _oil_filter(sc):
    x, y = 0.06, 0.168
    p = sc.part("oil_filter", "alu")
    p.box((x, 0.137, 0.01), (0.09, 0.026, 0.13), bevel=0.003)  # pad on the block face
    p.cyl((x, y, -0.065), (x, y, 0.062), 0.04, n=14)
    sc.part("oil_filter_cap", "plastic").lathe((x, y, 0.062), (0, 0, 1), [(0, 0.043), (0.012, 0.043), (0.018, 0.036), (0.022, 0.034), (0.022, 0)], n=14)


def _dipstick(sc):
    """Yellow handle sitting in the round hole low in the cover's front; the tube drops in front of the intake."""
    x, y = -0.15, 0.178
    sc.part("dipstick_tube", "steel").tube([(x, y, 0.345), (x, y, 0.215), (x, 0.17, 0.17), (x, 0.13, 0.15)], 0.004, n=6, bend=0.02)
    p = sc.part("dipstick_handle", "yellow")
    ring = [(x + 0.013 * math.cos(a), y + 0.013 + 0.013 * math.sin(a), 0.345) for a in (2 * math.pi * i / 12 for i in range(12))]
    p.sweep(ring, [(0.0045 * math.cos(a), 0.0045 * math.sin(a)) for a in (2 * math.pi * i / 6 for i in range(6))], up=(0, 0, 1), closed=True)
