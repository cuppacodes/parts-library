"""BF PD130 engine model: see README.md for the frame and material keys."""
from . import block_head, cover, exhaust_turbo, gearbox, intake, timing
from .layout import ANCHORS
from .mesh import Scene


def build(mats=None, collection=None):
    """Create every part in the engine-local frame; returns the objects (names start with pd_)."""
    sc = Scene(mats)
    for area in (block_head, cover, intake, exhaust_turbo, timing, gearbox):
        area.build(sc)
    return sc.finish(collection)


__all__ = ["build", "ANCHORS"]
