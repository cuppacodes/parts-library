"""Timing end (+X): belt covers, damper, poly-V belt, idlers, alternator, AC compressor, hydraulic engine mount."""
import math

from mathutils import Vector as V

from .layout import ANCHORS
from .mesh import hull_path, rounded_rect

BELT_X = 0.28  # inner face of the pulleys the poly-V belt runs on
BELT_W, BELT_T = 0.02, 0.0035
CRANK = (0.0, 0.0, 0.062)  # (y, z, radius) of each pulley on the belt plane
ALT = (0.19, 0.10, 0.03)
AC = (0.19, -0.075, 0.04)
IDLER = (0.07, 0.115, 0.026)
TENSIONER = (0.095, -0.07, 0.028)


def build(sc):
    _covers(sc)
    _pulleys_and_belt(sc)
    _alternator(sc)
    _ac_compressor(sc)
    _mount(sc)


def _covers(sc):
    p = sc.part("belt_covers", "plastic")
    x0 = (0.20, 0, 0)
    p.prism(rounded_rect(-0.098, 0.098, 0.115, 0.31, 0.03), x0, (0, 1, 0), (0, 0, 1), 0.052)  # upper cover over the cam drive
    p.prism(rounded_rect(-0.088, 0.088, 0.125, 0.30, 0.025), (0.252, 0, 0), (0, 1, 0), (0, 0, 1), 0.008)  # stepped lid
    p.prism(rounded_rect(-0.10, 0.108, -0.105, 0.125, 0.04), x0, (0, 1, 0), (0, 0, 1), 0.065)  # lower cover over crank and pump
    p.prism(rounded_rect(-0.082, 0.09, -0.087, 0.107, 0.03), (0.265, 0, 0), (0, 1, 0), (0, 0, 1), 0.008)
    b = sc.part("belt_cover_bolts", "steel")
    for y, z, x in ((-0.085, 0.29, 0.26), (0.085, 0.29, 0.26), (-0.085, 0.14, 0.26), (0.085, 0.14, 0.26), (0.09, -0.085, 0.273)):
        b.bolt((x, y, z), (1, 0, 0), 0.0065, 0.005)


def _pulley(p, c, x0=BELT_X):
    y, z, r = c
    p.lathe((x0, y, z), (1, 0, 0), [(0, r + 0.003), (0.004, r + 0.003), (0.004, r), (0.026, r), (0.026, r + 0.003), (0.03, r + 0.003)], n=18 if r > 0.05 else 10)
    p.cyl((0.252, y, z), (x0, y, z), min(r * 0.35, 0.012), n=8)


def _pulleys_and_belt(sc):
    p = sc.part("pulleys", "steel")
    for c in (CRANK, ALT, AC, IDLER, TENSIONER):
        _pulley(p, c)
    dm = sc.part("damper", "cast")  # crank vibration damper: thick outer ring
    dm.lathe((0.272, 0, 0), (1, 0, 0), [(0, 0.075), (0.016, 0.075), (0.016, 0.068), (0.008, 0.068), (0.008, 0.0)], n=20)
    ts = sc.part("tensioner_arm", "cast")
    ts.box((0.265, 0.075, -0.05), (0.014, 0.05, 0.03), bevel=0.003, rot=(0, 0, 0.5))
    path = hull_path([(y, z, r + BELT_T / 2) for y, z, r in (CRANK, ALT, AC, IDLER, TENSIONER)], 40)
    bp = sc.part("poly_v_belt", "rubber")
    bp.sweep([(BELT_X + 0.015, y, z) for y, z in path], [(-BELT_W / 2, -BELT_T / 2), (-BELT_W / 2, BELT_T / 2), (BELT_W / 2, BELT_T / 2), (BELT_W / 2, -BELT_T / 2)],
             up=(1, 0, 0), closed=True)


def _alternator(sc):
    y, z = ALT[0], ALT[1]
    p = sc.part("alternator", "alu")
    p.lathe((0.11, y, z), (1, 0, 0), [(0, 0.0), (0, 0.052), (0.012, 0.064), (0.15, 0.064), (0.15, 0.0)], n=18)
    p.box((0.2, y - 0.07, z - 0.01), (0.07, 0.025, 0.04), bevel=0.004)  # mounting ear to the block
    p.box((0.14, y, z + 0.068), (0.06, 0.03, 0.02), bevel=0.003)  # adjusting ear on top
    sc.part("alternator_cap", "plastic").lathe((0.075, y, z), (1, 0, 0), [(0, 0), (0, 0.04), (0.012, 0.058), (0.035, 0.064), (0.035, 0)], n=18)
    sc.part("alternator_terminal", "red").cyl((0.095, y, z + 0.06), (0.095, y, z + 0.085), 0.012, n=10)
    sc.part("alternator_cable", "rubber").tube([(0.095, y, z + 0.085), (0.08, y - 0.04, z + 0.1), (0.06, 0.12, 0.2)], 0.005, n=6, bend=0.02)


def _ac_compressor(sc):
    y, z = AC[0], AC[1]
    p = sc.part("ac_compressor", "alu")
    p.lathe((0.13, y, z), (1, 0, 0), [(0, 0.0), (0, 0.044), (0.01, 0.052), (0.10, 0.052), (0.114, 0.044), (0.114, 0.0)], n=16)
    p.box((0.2, y - 0.07, z + 0.01), (0.07, 0.025, 0.04), bevel=0.004)
    sc.part("ac_clutch", "steel").lathe((0.244, y, z), (1, 0, 0), [(0, 0.0), (0, 0.04), (0.008, 0.044), (0.016, 0.044), (0.016, 0.0)], n=16)
    for dx, dy in ((0.17, 0.0), (0.205, 0.0)):  # the two AC pipes
        sc.part("ac_pipes", "steel").tube([(dx, y + 0.01, z + 0.04), (dx, y + 0.01, -0.012), (dx, 0.255, -0.012)], 0.008, n=8, bend=0.02)


def _mount(sc):
    mx, my, mz = ANCHORS["mount_r"]
    p = sc.part("mount_bracket", "cast")
    p.box((0.22, my, 0.308), (0.28, 0.12, 0.034), bevel=0.004)  # arm bolted across the head end
    p.box((0.34, my, mz - 0.01), (0.04, 0.09, 0.07), bevel=0.004)
    p.cyl((0.35, my, mz), (0.395, my, mz), 0.05, n=18)  # hydraulic pot
    r = sc.part("mount_rubber", "rubber")
    r.cyl((0.395, my, mz), (mx - 0.006, my, mz), 0.042, 0.036, n=18)
    sc.part("mount_plate", "steel").cyl((mx - 0.006, my, mz), (mx, my, mz), 0.048, n=18)
    b = sc.part("mount_bolts", "steel")
    for y in (-0.04, 0.04):
        b.bolt((0.30, y, 0.325), (0, 0, 1), 0.008, 0.007)
