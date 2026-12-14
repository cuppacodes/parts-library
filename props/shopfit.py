"""Shop fittings for an interior (MLO): a run of glass showcase counters, wall bays or gondolas of shelving, signs. Every
piece is an axis-aligned box, as in bar.py, so a room build feeds them straight into its own mesh, UVs and collision;
`build` makes Blender objects (no UVs) for previews. Importing this module does not need bpy.

Showcase counter (`counter`): glass cases on a cabinet base: a recessed plinth, a dark display deck, front, back, end
and lid glass in an aluminium frame, with solid service sections (a worktop for the tills) where `cases` has an "s".
Stock stands on the deck at `counter_slots`.
Wall bay (`bay`): a back panel on a plinth, uprights every ~`bay` metres and shelves across; `bay_slots` gives the
surfaces stock stands on. `mirror` makes the other half of a free-standing gondola (two bays back to back on y = 0).
Sign board (`sign`): flat on a wall, or hung from the ceiling on two rods with artwork both sides; the artwork is a
texture across each whole face (tools/sign_tex.py draws one from text).

Frames, metres, floor z = 0:
  counter  staff side on the plane y = 0, customers at -y; x = 0..length
  bay      the wall behind it is the plane y = 0, the room at -y; x = 0..length
  sign     on a wall: the wall is y = 0, the room at -y; hung: centred on y = 0; x = 0..length

Material keys (`mats` maps them; a key left out gets a plain preview material):
  body   cabinet base, service sections, bay back panel     plinth  plinths          top    service worktops
  frame  aluminium frame, bay uprights, sign edges, rods    deck    the cases' deck   shelf  bay shelves and base
  glass  panes, both faces drawn: a room build gives them its own glass shader
  face   a sign's artwork faces: UVs (the room build's) span the whole image, upright, read from in front

Tris: ~240 for a 5-module counter (4 cases, 1 service section); ~95 for a 3.6 m bay of four shelves; 10-28 a sign.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bar import OUTWARD, quads  # noqa: E402  the same box faces as the bar

DEPTH, DECK, TOP = 0.6, 0.55, 1.0     # counter depth, display deck height, lid top
F, PANE, SHOE = 0.02, 0.008, 0.03     # frame section, glass thickness, height of the rail the glass stands in
PROUD = 0.002                         # frame rails stand this far out of the base, so their faces never meet it
BAY_D, BAY_H = 0.4, 2.4               # wall bay shelf depth and height
SHELVES = (0.55, 1.0, 1.45, 1.9)      # shelf undersides
BASE = 0.12                           # top of a bay's base shelf
BOARD, ROD = 0.025, 0.008             # sign board thickness, hanging rod section

PREVIEW = {"body": (0.92, 0.92, 0.9), "plinth": (0.05, 0.05, 0.05), "frame": (0.7, 0.7, 0.72), "deck": (0.03, 0.03, 0.04),
           "glass": (0.6, 0.7, 0.75), "top": (0.85, 0.85, 0.85), "shelf": (0.95, 0.95, 0.95), "face": (0.97, 0.78, 0.0)}


def spans(length, cases):
    """[(letter, x0, x1, inner)] runs of equal letters in `cases`, each module length / len(cases) long; inner = the x
    of the module joints inside a run."""
    w, out = length / len(cases), []
    for i, k in enumerate(cases):
        if out and out[-1][0] == k:
            out[-1][3].append(i * w); out[-1][2] = (i + 1) * w
        else:
            out.append([k, i * w, (i + 1) * w, []])
    return out


def counter(length=3.6, cases="ggg"):
    """[(lo, hi, key, faces)] of a showcase run. cases: one letter per equal module, g = glass case, s = service section.
    faces: t/b top/bottom, n/s +y/-y, e/w +x/-x; faces against the floor or another piece are left out."""
    D, out = DEPTH, [((0.05, -DEPTH + 0.06, 0), (length - 0.05, -0.06, 0.1), "plinth", "nsew")]
    runs = spans(length, cases)
    lid = TOP - PANE
    for j, (k, a, b, inner) in enumerate(runs):
        ends = ("w" if j == 0 else "") + ("e" if j == len(runs) - 1 else "")
        if k == "s":
            out += [((a, -D, 0.1), (b, 0, TOP - 0.04), "body", "nsew"),      # its ends close a glass neighbour
                    ((a, -D - 0.03, TOP - 0.04), (b, 0, TOP), "top", "tbnsew")]
            continue
        out += [((a, -D, 0.1), (b, 0, DECK), "body", "ns" + ends),
                ((a, -D, DECK), (b, 0, DECK), "deck", "t")]
        for y0, y1 in ((-D - PROUD, -D + F), (-F, PROUD)):                  # front, back: shoe, top rail, joints, pane
            out += [((a, y0, DECK), (b, y1, DECK + SHOE), "frame", "tns" + ends),
                    ((a, y0, lid - F), (b, y1, lid), "frame", "tbns" + ends)]
            out += [((x - F / 2, y0, DECK + SHOE), (x + F / 2, y1, lid - F), "frame", "nsew") for x in inner]
            c = (y0 + y1) / 2
            out.append(((a, c - PANE / 2, DECK + SHOE), (b, c + PANE / 2, lid - F), "glass", "ns"))
        for e in ends:                                                       # the run's ends: end rails, corner posts, pane
            x0, x1 = (a, a + F) if e == "w" else (b - F, b)
            out += [((x0, -D + F, DECK), (x1, -F, DECK + SHOE), "frame", "tew"),
                    ((x0, -D + F, lid - F), (x1, -F, lid), "frame", "tbew")]
            out += [((x0, y0, DECK + SHOE), (x1, y1, lid - F), "frame", "nsew") for y0, y1 in ((-D - PROUD, -D + F), (-F, PROUD))]
            c = (x0 + x1) / 2
            out.append(((c - PANE / 2, -D + F, DECK + SHOE), (c + PANE / 2, -F, lid - F), "glass", "ew"))
        out.append(((a, -D, lid), (b, 0, TOP), "glass", "t"))
    return out


def counter_collision(length=3.6, cases="ggg"):
    """[(lo, hi, kind)]: the solid base, glass over each run of cases, the service sections solid (kind solid/glass)."""
    out = [((0, -DEPTH, 0), (length, 0, DECK), "solid")]
    for k, a, b, _ in spans(length, cases):
        out.append(((a, -DEPTH - (0.03 if k == "s" else 0), DECK), (b, 0, TOP), "solid" if k == "s" else "glass"))
    return out


def counter_slots(length=3.6, cases="ggg", per=2):
    """[(x, y)] centres on the display deck (z = DECK) for stock, `per` to each glass case, and the service sections'
    worktop centres [(x, y)] (z = TOP) for tills."""
    w = length / len(cases)
    return ([(i * w + (j + 0.5) * w / per, -DEPTH / 2) for i, k in enumerate(cases) if k == "g" for j in range(per)],
            [((i + 0.5) * w, -DEPTH / 2) for i, k in enumerate(cases) if k == "s"])


def bay(length=3.6, bay=1.2, height=BAY_H, shelves=SHELVES, depth=BAY_D):
    """[(lo, hi, key, faces)] of a wall bay: plinth, base shelf, back panel, uprights at both ends and every ~bay m
    between, shelves across."""
    n = max(1, round(length / bay))
    out = [((0.03, -depth + 0.05, 0), (length - 0.03, 0, 0.08), "plinth", "sew"),
           ((0, -depth, 0.08), (length, 0, BASE), "shelf", "tsew"),
           ((0, -0.02, BASE), (length, 0, height), "body", "tsew")]
    for i in range(n + 1):
        x = i * length / n
        out.append(((max(0, x - 0.015), -0.035, BASE), (min(length, x + 0.015), -0.02, height), "frame", "tsew"))
    out += [((0.015, -depth, z), (length - 0.015, -0.02, z + 0.025), "shelf", "tbsew") for z in shelves]
    return out


def bay_slots(shelves=SHELVES, depth=BAY_D):
    """[(z, y)]: the heights stock stands at (base shelf, shelf tops) and the y of their middle; x runs 0..length."""
    return [(z, -(depth + 0.02) / 2) for z in (BASE, *[s + 0.025 for s in shelves])]


def sign(length, height, z, ceil=None):
    """[(lo, hi, key, faces)] of a sign board `height` tall, its bottom at z: on the wall (ceil None), artwork on the
    room side; or hung on two rods up to a ceiling at ceil, artwork both sides."""
    if ceil is None:
        lo, hi = (0, -BOARD, z), (length, 0, z + height)
        return [(lo, hi, "face", "s"), (lo, hi, "frame", "tbew")]
    lo, hi = (0, -BOARD / 2, z), (length, BOARD / 2, z + height)
    return [(lo, hi, "face", "ns"), (lo, hi, "frame", "tbew")] + [
        ((x - ROD / 2, -ROD / 2, z + height), (x + ROD / 2, ROD / 2, ceil), "frame", "nsew") for x in (0.1 * length, 0.9 * length)]


def mirror(bxs):
    """`bay` boxes reflected through y = 0 (n and s faces swapped): the other half of a gondola."""
    sw = str.maketrans("ns", "sn")
    return [((lo[0], -hi[1], lo[2]), (hi[0], -lo[1], hi[2]), key, faces.translate(sw)) for lo, hi, key, faces in bxs]


def build(bxs, name="shopfit", mats=None):
    """One Blender object per material key from `counter` / `bay` boxes, in the part's frame."""
    import bmesh
    import bpy
    objs = []
    for key in PREVIEW:
        bm = bmesh.new()
        for lo, hi, k, faces in bxs:
            if k == key:
                for _, vs in quads(lo, hi, faces):
                    bm.faces.new([bm.verts.new(v) for v in vs])
        if not bm.faces:
            bm.free()
            continue
        me = bpy.data.meshes.new(name + "_" + key)
        bm.to_mesh(me)
        bm.free()
        if mats and mats.get(key):
            me.materials.append(mats[key])
        else:
            m = bpy.data.materials.get("shopfit_" + key) or bpy.data.materials.new("shopfit_" + key)
            m.diffuse_color = (*PREVIEW[key], 0.25 if key == "glass" else 1.0)
            me.materials.append(m)
        ob = bpy.data.objects.new(name + "_" + key, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs


def _check(bxs, lo, hi, label):
    """Build boxes, assert their envelope and that every face points out of its box; returns the tri count."""
    objs = build(bxs, label)
    vs = [v.co for ob in objs for v in ob.data.vertices]
    a = [min(v[i] for v in vs) for i in range(3)]
    b = [max(v[i] for v in vs) for i in range(3)]
    assert all(a[i] >= lo[i] - 1e-6 and b[i] <= hi[i] + 1e-6 for i in range(3)), (label, a, b)
    for blo, bhi, k, faces in bxs:
        for f, (p, q, r, _) in quads(blo, bhi, faces):
            u, v = [q[i] - p[i] for i in range(3)], [r[i] - p[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            assert sum(n[i] * OUTWARD[f][i] for i in range(3)) > 0, (label, k, blo, f)
    return sum(len(p.vertices) - 2 for ob in objs for p in ob.data.polygons)


if __name__ == "__main__":  # blender -b --python shopfit.py: build a counter, a bay and a gondola, check envelopes and windings
    assert [s[:3] for s in spans(5.0, "ggsgg")] == [["g", 0, 2.0], ["s", 2.0, 3.0], ["g", 3.0, 5.0]]
    cases, tills = counter_slots(5.0, "ggsgg")
    assert len(cases) == 8 and tills == [(2.5, -DEPTH / 2)], (cases, tills)
    t1 = _check(counter(5.0, "ggsgg"), (0, -DEPTH - 0.03, 0), (5.0, PROUD, TOP), "counter")
    t2 = _check(bay(3.6), (0, -BAY_D, 0), (3.6, 0, BAY_H), "bay")
    t3 = _check(bay(2.4, height=1.4, shelves=(0.55, 0.95)) + mirror(bay(2.4, height=1.4, shelves=(0.55, 0.95))),
                (0, -BAY_D, 0), (2.4, BAY_D, 1.4), "gondola")
    t4 = _check(sign(1.6, 0.4, 2.4), (0, -BOARD, 2.4), (1.6, 0, 2.8), "wall sign")
    t5 = _check(sign(1.6, 0.4, 2.4, 3.2), (0, -BOARD / 2, 2.4), (1.6, BOARD / 2, 3.2), "hung sign")
    print("[shopfit] ok: counter %d tris, bay %d, gondola %d, signs %d / %d" % (t1, t2, t3, t4, t5))
