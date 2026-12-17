"""Shop, kitchen and bathroom fittings for an interior (MLO): a run of glass showcase counters, wall bays or gondolas of
shelving, signs, a fitted kitchen run, a walk-in shower. Every piece is an axis-aligned box, as in bar.py, so a room build feeds them straight into
its own mesh, UVs and collision; `build` makes Blender objects (no UVs) for previews. Importing this module does not
need bpy.

Showcase counter (`counter`): glass cases on a cabinet base: a recessed plinth, a dark display deck, front, back, end
and lid glass in an aluminium frame, with solid service sections (a worktop for the tills) where `cases` has an "s".
Stock stands on the deck at `counter_slots`.
Wall bay (`bay`): a back panel on a plinth, uprights every ~`bay` metres and shelves across; `bay_slots` gives the
surfaces stock stands on. `mirror` makes the other half of a free-standing gondola (two bays back to back on y = 0).
Sign board (`sign`): flat on a wall, or hung from the ceiling on two rods with artwork both sides; the artwork is a
texture across each whole face (tools/sign_tex.py draws one from text).
Kitchen run (`kitchen`): base units with a drawer over a door on a recessed plinth, a worktop and upstand, an inset
steel sink with a drainer and a mixer tap, wall cupboards; appliances stand on the worktop at z = WORKTOP.
Kitchen island (`island`): base units on both long sides, one worktop with a 0.25 m overhang on the guests' side.
Walk-in shower (`shower`): a corner tray, a frameless glass screen with an entry gap, a rain head and a valve.

Frames, metres, floor z = 0:
  counter  staff side on the plane y = 0, customers at -y; x = 0..length
  bay      the wall behind it is the plane y = 0, the room at -y; x = 0..length
  sign     on a wall: the wall is y = 0, the room at -y; hung: centred on y = 0; x = 0..length
  kitchen  the wall behind it is the plane y = 0, the room at -y; x = 0..length
  shower   the same; the corner's other wall at the end away from the entry

Material keys (`mats` maps them; a key left out gets a plain preview material):
  body   cabinet base, service sections, bay back panel, kitchen units and doors      plinth  plinths
  top    service worktops, the kitchen worktop and upstand, the shower tray    deck    the cases' deck   shelf  bay shelves and base
  frame  aluminium frame, bay uprights, sign edges, rods, kitchen handles, sink and tap, shower fittings
  glass  panes, both faces drawn: a room build gives them its own glass shader
  face   a sign's artwork faces: UVs (the room build's) span the whole image, upright, read from in front

Tris: ~240 for a 5-module counter (4 cases, 1 service section); ~95 for a 3.6 m bay of four shelves; 10-28 a sign;
~410 for a 2.7 m kitchen run with a sink and wall cupboards; ~70 a shower.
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
KIT_D, WORKTOP, KICK = 0.6, 0.92, 0.1 # kitchen base units: depth, worktop height, plinth height
WALL_D, WALL_Z = 0.33, (1.45, 2.2)    # kitchen wall cupboards: depth, bottom and top
ISLAND_OVER = 0.25                    # a kitchen island's worktop overhang on its guests' side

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


def bay(length=3.6, bay=1.2, height=BAY_H, shelves=SHELVES, depth=BAY_D, glaze=False):
    """[(lo, hi, key, faces)] of a wall bay: plinth, base shelf, back panel, uprights at both ends and every ~bay m
    between, shelves across. glaze=True closes the front as a glazed cabinet: a glass pane (key "glass") per bay in a
    frame (top and bottom rails, uprights at each joint) just in front of the shelves, F proud of the base."""
    n = max(1, round(length / bay))
    out = [((0.03, -depth + 0.05, 0), (length - 0.03, 0, 0.08), "plinth", "sew"),
           ((0, -depth, 0.08), (length, 0, BASE), "shelf", "tsew"),
           ((0, -0.02, BASE), (length, 0, height), "body", "tsew")]
    for i in range(n + 1):
        x = i * length / n
        out.append(((max(0, x - 0.015), -0.035, BASE), (min(length, x + 0.015), -0.02, height), "frame", "tsew"))
    out += [((0.015, -depth, z), (length - 0.015, -0.02, z + 0.025), "shelf", "tbsew") for z in shelves]
    if glaze:
        y0, y1, c = -depth - F, -depth, -depth - F / 2
        out += [((0, y0, 0.08), (length, y1, BASE), "frame", "tbnsew"), ((0, y0, height - F), (length, y1, height), "frame", "tbnsew")]
        out += [((i * length / n - F / 2 if i else 0, y0, BASE), (i * length / n + F / 2 if i < n else length, y1, height - F), "frame", "nsew")
                for i in range(n + 1)]
        out += [((F / 2, c - PANE / 2, BASE), (length - F / 2, c + PANE / 2, height - F), "glass", "ns")]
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


def kitchen(length, sink=None, wall=(), unit=0.6):
    """[(lo, hi, key, faces)] of a fitted kitchen run: base units (a drawer over a door, bar handles) on a recessed
    plinth, a worktop with an upstand, a steel bowl inset at x = sink with its rim, a drainer on the side with more room
    and a mixer tap, and wall cupboards over each (x0, x1) of `wall`."""
    L, F, T0, G = length, -KIT_D - 0.03, WORKTOP - 0.04, 0.003
    out = [((0.02, -KIT_D + 0.06, 0), (L - 0.02, 0, KICK), "plinth", "sew"),
           ((0, -KIT_D + 0.02, KICK), (L, 0, T0), "body", "sew"),                     # carcass: seen in the door gaps
           ((0, -0.012, WORKTOP), (L, 0, WORKTOP + 0.1), "top", "tsew")]             # upstand
    n = max(1, round(L / unit))
    dz = T0 - 0.17                                                                    # drawer / door line
    for i in range(n):
        x0, x1 = i * L / n, (i + 1) * L / n; xc = (x0 + x1) / 2
        out += [((x0 + G, -KIT_D, dz + G), (x1 - G, -KIT_D + 0.02, T0 - G), "body", "sew"),
                ((x0 + G, -KIT_D, KICK + G), (x1 - G, -KIT_D + 0.02, dz - G), "body", "sbew")]
        out += [((xc - 0.08, -KIT_D - 0.025, z - 0.01), (xc + 0.08, -KIT_D, z + 0.01), "frame", "tbsew") for z in ((dz + T0) / 2, dz - 0.06)]
    if sink is None:
        out.append(((0, F, T0), (L, 0, WORKTOP), "top", "tbsew"))
    else:
        hx0, hx1, hy0, hy1, R, bz = sink - 0.25, sink + 0.25, -0.5, -0.12, 0.025, WORKTOP - 0.18
        east = L - hx1 >= hx0                                                          # the drainer's side
        dx0, dx1 = (hx1 + R, hx1 + R + 0.42) if east else (hx0 - R - 0.42, hx0 - R)
        assert 0 <= min(hx0 - R, dx0) and max(hx1 + R, dx1) <= L, ("sink and drainer outside the run", sink, L)
        out += [((0, F, T0), (hx0, 0, WORKTOP), "top", "tbsw"), ((hx1, F, T0), (L, 0, WORKTOP), "top", "tbse"),
                ((hx0, F, T0), (hx1, hy0, WORKTOP), "top", "tbs"), ((hx0, hy1, T0), (hx1, 0, WORKTOP), "top", "t"),
                ((hx0 - 0.01, hy0, bz), (hx0, hy1, WORKTOP), "frame", "e"), ((hx1, hy0, bz), (hx1 + 0.01, hy1, WORKTOP), "frame", "w"),   # bowl
                ((hx0, hy0 - 0.01, bz), (hx1, hy0, WORKTOP), "frame", "n"), ((hx0, hy1, bz), (hx1, hy1 + 0.01, WORKTOP), "frame", "s"),
                ((hx0, hy0, bz - 0.01), (hx1, hy1, bz), "frame", "t"),
                ((hx0 - R, hy0 - R, WORKTOP), (hx1 + R, hy0, WORKTOP + 0.004), "frame", "tnsew"),                                   # rim
                ((hx0 - R, hy1, WORKTOP), (hx1 + R, hy1 + R, WORKTOP + 0.004), "frame", "tnsew"),
                ((hx0 - R, hy0, WORKTOP), (hx0, hy1, WORKTOP + 0.004), "frame", "te"), ((hx1, hy0, WORKTOP), (hx1 + R, hy1, WORKTOP + 0.004), "frame", "tw"),
                ((dx0, hy0 - R, WORKTOP), (dx1, hy1 + R, WORKTOP + 0.004), "frame", "tns" + ("e" if east else "w")),                  # drainer
                ((sink - 0.02, -0.075, WORKTOP), (sink + 0.02, -0.035, WORKTOP + 0.28), "frame", "tnsew"),                            # tap
                ((sink - 0.012, hy1 - 0.14, WORKTOP + 0.25), (sink + 0.012, -0.075, WORKTOP + 0.274), "frame", "tbsew"),
                ((sink - 0.012, hy1 - 0.14, WORKTOP + 0.22), (sink + 0.012, hy1 - 0.115, WORKTOP + 0.25), "frame", "bnsew"),
                ((sink + 0.02, -0.065, WORKTOP + 0.2), (sink + 0.07, -0.045, WORKTOP + 0.215), "frame", "tbnse")]
    for a, b in wall:
        out.append(((a, -WALL_D + 0.02, WALL_Z[0]), (b, 0, WALL_Z[1]), "body", "tbsew"))
        k = max(1, round((b - a) / 0.5))
        for i in range(k):
            x0, x1 = a + i * (b - a) / k, a + (i + 1) * (b - a) / k; xc = (x0 + x1) / 2
            out += [((x0 + G, -WALL_D, WALL_Z[0] + G), (x1 - G, -WALL_D + 0.02, WALL_Z[1] - G), "body", "tbsew"),
                    ((xc - 0.06, -WALL_D - 0.025, WALL_Z[0] + 0.04), (xc + 0.06, -WALL_D, WALL_Z[0] + 0.06), "frame", "tbsew")]
    return out


def kitchen_collision(length, wall=()):
    """[(lo, hi, "solid")]: the base run to the worktop's front edge, each stretch of wall cupboards."""
    return [((0, -KIT_D - 0.03, 0), (length, 0, WORKTOP), "solid")] + [((a, -WALL_D, WALL_Z[0]), (b, 0, WALL_Z[1]), "solid") for a, b in wall]


def island(length=3.5, depth=0.9):
    """[(lo, hi, key, faces)] of a kitchen island: base units (a drawer over a door, bar handles) on both long sides on a
    recessed plinth, one worktop 0.92 m high (key "top") overhanging 0.25 m on the -y side. Frame: the +y long face is the
    plane y = 0, the overhang side at -y; x = 0..length. `island_collision` gives the solids."""
    L, D, T0, G = length, depth, WORKTOP - 0.04, 0.003
    out = [((0.02, -D + 0.06, 0), (L - 0.02, -0.06, KICK), "plinth", "nsew"),
           ((0, -D + 0.02, KICK), (L, -0.02, T0), "body", "nsew"),
           ((0, -D - ISLAND_OVER, T0), (L, 0, WORKTOP), "top", "tbnsew")]
    n = max(1, round(L / 0.6))
    dz = T0 - 0.17
    for i in range(n):
        x0, x1 = i * L / n, (i + 1) * L / n
        xc = (x0 + x1) / 2
        for y0, y1, f, hy in ((-D, -D + 0.02, "s", (-D - 0.025, -D)), (-0.02, 0, "n", (0, 0.025))):
            out += [((x0 + G, y0, dz + G), (x1 - G, y1, T0 - G), "body", f + "ew"),
                    ((x0 + G, y0, KICK + G), (x1 - G, y1, dz - G), "body", f + "bew")]
            out += [((xc - 0.08, hy[0], z - 0.01), (xc + 0.08, hy[1], z + 0.01), "frame", "tb" + f + "ew") for z in ((dz + T0) / 2, dz - 0.06)]
    return out


def island_collision(length=3.5, depth=0.9):
    """[(lo, hi, "solid")]: the base to the worktop's underside, the worktop with its overhang."""
    return [((0, -depth, 0), (length, 0, WORKTOP - 0.04), "solid"),
            ((0, -depth - ISLAND_OVER, WORKTOP - 0.04), (length, 0, WORKTOP), "solid")]


def shower(length, depth=0.9, entry="start", gap=0.6):
    """[(lo, hi, key, faces)] of a walk-in shower in a corner: a stone tray with a steel drain, a frameless glass screen
    on the room side from the corner to `gap` short of the entry end ("start": x = 0, "end": x = length) in a steel foot
    channel with a stay bar to the wall, a rain head on a wall arm and a mixer valve. The end away from the entry stands
    against the corner's other wall."""
    L, T = length, 0.04
    s0, s1 = (gap, L) if entry == "start" else (0, L - gap)
    e = s0 if entry == "start" else s1                                    # the screen's free edge
    c = (s0 + s1) / 2
    return [((0, -depth, 0), (L, 0, T), "top", "tsew"),
            ((0.1, -0.13, T), (L - 0.1, -0.07, T + 0.002), "frame", "t"),
            ((s0, -depth, T), (s1, -depth + PANE, T + 2.0), "glass", "ns" + ("w" if entry == "start" else "e")),
            ((s0, -depth - 0.012, T), (s1, -depth + PANE + 0.012, T + 0.03), "frame", "tnsew"),
            ((e - 0.01, -depth + PANE, T + 1.9), (e + 0.01, 0, T + 1.92), "frame", "tbew"),   # stay bar
            ((c - 0.015, -0.4, 2.13), (c + 0.015, 0, 2.16), "frame", "tbsew"),                    # arm and rain head
            ((c - 0.15, -0.55, 2.11), (c + 0.15, -0.25, 2.13), "frame", "tbnsew"),
            ((c - 0.07, -0.02, 1.0), (c + 0.07, 0, 1.14), "frame", "tsew"),                       # valve and its lever
            ((c - 0.01, -0.07, 1.06), (c + 0.01, -0.02, 1.08), "frame", "tbsew")]


def shower_collision(length, depth=0.9, entry="start", gap=0.6):
    """[(lo, hi, "glass")]: the screen. The 4 cm tray has none, so the floor under it keeps its room ID."""
    s0, s1 = (gap, length) if entry == "start" else (0, length - gap)
    return [((s0, -depth, 0), (s1, -depth + PANE, 2.04), "glass")]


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


if __name__ == "__main__":  # blender -b --python shopfit.py: build each fitting, check envelopes and windings
    assert [s[:3] for s in spans(5.0, "ggsgg")] == [["g", 0, 2.0], ["s", 2.0, 3.0], ["g", 3.0, 5.0]]
    cases, tills = counter_slots(5.0, "ggsgg")
    assert len(cases) == 8 and tills == [(2.5, -DEPTH / 2)], (cases, tills)
    t1 = _check(counter(5.0, "ggsgg"), (0, -DEPTH - 0.03, 0), (5.0, PROUD, TOP), "counter")
    t2 = _check(bay(3.6), (0, -BAY_D, 0), (3.6, 0, BAY_H), "bay")
    t3 = _check(bay(2.4, height=1.4, shelves=(0.55, 0.95)) + mirror(bay(2.4, height=1.4, shelves=(0.55, 0.95))),
                (0, -BAY_D, 0), (2.4, BAY_D, 1.4), "gondola")
    t4 = _check(sign(1.6, 0.4, 2.4), (0, -BOARD, 2.4), (1.6, 0, 2.8), "wall sign")
    t5 = _check(sign(1.6, 0.4, 2.4, 3.2), (0, -BOARD / 2, 2.4), (1.6, BOARD / 2, 3.2), "hung sign")
    t6 = _check(kitchen(2.7, 1.2, ((0, 2.7),)), (0, -KIT_D - 0.03, 0), (2.7, 0, WALL_Z[1]), "kitchen")
    t7 = _check(kitchen(1.8), (0, -KIT_D - 0.03, 0), (1.8, 0, WORKTOP + 0.1), "kitchen, no sink")
    t8 = _check(shower(1.8, 1.0) + shower(1.8, 1.0, "end"), (0, -1.0 - 0.012, 0), (1.8, 0, 2.16), "shower")
    t9 = _check(island(3.5), (0, -0.9 - ISLAND_OVER, 0), (3.5, 0.025, WORKTOP), "island")
    t9 += _check(bay(2.4, glaze=True), (0, -BAY_D - F, 0), (2.4, 0, BAY_H), "glazed bay")
    assert island_collision(3.5)[1] == ((0, -0.9 - ISLAND_OVER, WORKTOP - 0.04), (3.5, 0, WORKTOP), "solid")
    try:
        kitchen(1.0, 0.2)
        raise SystemExit("a sink off the end of the run was accepted")
    except AssertionError:
        pass
    print("[shopfit] ok: counter %d tris, bay %d, gondola %d, signs %d / %d, kitchen %d / %d, showers %d, island %d" % (t1, t2, t3, t4, t5, t6, t7, t8, t9))
