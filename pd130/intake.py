"""Alloy intake manifold along the head front, flap / EGR housing, intercooler pipe, EGR pipe, glow-plug loom."""
from mathutils import Vector as V

from .layout import ANCHORS, BORES


def build(sc):
    _manifold(sc)
    _flap_housing(sc)
    _pipes(sc)
    _loom(sc)


def _manifold(sc):
    p = sc.part("intake_manifold", "alu")
    p.cyl((-0.13, 0.145, 0.272), (0.145, 0.145, 0.272), 0.031, n=14)
    for x in BORES:
        p.box((x, 0.138, 0.27), (0.04, 0.046, 0.07))  # runner
        p.box((x, 0.119, 0.27), (0.058, 0.008, 0.086))  # flange on the head face
    b = sc.part("intake_bolts", "steel")
    for x in BORES:
        for dz in (-0.036, 0.036):
            b.bolt((x, 0.123, 0.27 + dz), (0, 1, 0), 0.005, 0.004)


def _flap_housing(sc):
    p = sc.part("flap_housing", "alu")
    y, z = 0.21, 0.272
    p.lathe((-0.085, y, z), (1, 0, 0), [(0, 0.04), (0.008, 0.04), (0.008, 0.036), (0.075, 0.036), (0.081, 0.034), (0.087, 0.028), (0.092, 0.018), (0.094, 0)], n=16)
    p.box((-0.04, 0.188, z), (0.05, 0.03, 0.05))  # neck to the manifold
    s = sc.part("flap_actuator", "steel")  # vacuum diaphragm can on top
    s.lathe((-0.05, y, 0.304), (0, 0, 1), [(0, 0.022), (0.014, 0.027), (0.016, 0.03), (0.026, 0.03), (0.034, 0.02), (0.037, 0.008), (0.037, 0)], n=14)
    s.cyl((-0.05, y, 0.304), (-0.05, y, 0.322), 0.0055, n=6)
    v = sc.part("vacuum_hose", "rubber")
    v.tube([(-0.026, y, 0.33), (-0.005, y, 0.345), (0.05, 0.19, 0.348), (0.09, 0.185, 0.335)], 0.0045, n=6, bend=0.015)
    sc.part("vacuum_valve", "plastic").box((0.105, 0.185, 0.33), (0.03, 0.022, 0.034), bevel=0.003)


def _pipes(sc):
    ic = sc.part("ic_in_pipe", "plastic")
    x, y = ANCHORS["ic_in"][0], ANCHORS["ic_in"][1]
    ic.tube([(-0.08, y, 0.272), (x, y, 0.272), (x, y, ANCHORS["ic_in"][2])], 0.030, n=14, bend=0.05)
    st = sc.part("ic_in_clamps", "steel")
    for pos, ax in (((-0.082, y, 0.272), (1, 0, 0)), ((x, y, ANCHORS["ic_in"][2] + 0.012), (0, 0, 1))):
        c = V(pos)
        st.cyl(c, c + V(ax) * 0.012, 0.0345, n=14)
    e = sc.part("egr_pipe", "steel")
    e.tube([(-0.14, -0.165, 0.262), (-0.222, -0.15, 0.262), (-0.225, -0.10, 0.236), (-0.225, 0.14, 0.236), (-0.215, 0.17, 0.205),
            (-0.05, 0.17, 0.205), (-0.05, 0.21, 0.205), (-0.05, 0.21, 0.24)], 0.0105, n=8, bend=0.025)


def _loom(sc):
    p = sc.part("loom", "plastic")
    p.tube([(-0.19, 0.135, 0.322), (0.19, 0.135, 0.322)], 0.007, n=8)
    for x in BORES:
        p.box((x, 0.135, 0.309), (0.018, 0.016, 0.022), bevel=0.002)
