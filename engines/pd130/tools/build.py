"""Build the engine, self-check it and save a .blend.   blender -b --python tools/build.py -- out/pd130.blend"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pd130  # noqa: E402

MAX_TRIS = 20000
MAX_COVER_TRIS = 2500
KEEP_CLEAR = (  # (name, test) regions the car needs for itself
    ("battery box", lambda x, y, z: x < -0.30 and y > -0.05 and z > 0.21),
    ("air box", lambda x, y, z: x > 0.26 and y > 0.08 and z > 0.30),
)


def inside_envelope(x, y, z, e=1e-5):
    y_lo = -0.30 if z > 0.10 else -0.34
    return (-0.60 - e <= x <= 0.44 + e and y_lo - e <= y <= 0.27 + e and z >= -0.20 - e
            and z <= 0.53 - 0.2 * max(y, 0) + e)


def island_volumes(mesh):
    """Signed volume of each position-welded island; negative means inside-out normals."""
    parent = {}

    def find(k):
        while parent.setdefault(k, k) != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    key = lambda i: tuple(round(c * 1e5) for c in mesh.vertices[i].co)
    for t in mesh.loop_triangles:
        for i in t.vertices[1:]:
            parent[find(key(i))] = find(key(t.vertices[0]))
    vol = {}
    for t in mesh.loop_triangles:
        a, b, c = (mesh.vertices[i].co for i in t.vertices)
        r = find(key(t.vertices[0]))
        vol[r] = vol.get(r, 0.0) + a.dot(b.cross(c)) / 6
    return vol.values()


def check(objs):
    total, table, bad = 0, [], {}
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        assert len(me.polygons) and n, f"{o.name}: no faces"
        assert not o.modifiers, f"{o.name}: modifiers left on object"
        for v in me.vertices:
            p = o.matrix_world @ v.co
            for why in ["outside the envelope"] * (not inside_envelope(*p)) + [f"in the {n} keep-clear" for n, t in KEEP_CLEAR if t(*p)]:
                bad.setdefault((o.name, why), tuple(round(c, 3) for c in p))
        assert all(v > 0 for v in island_volumes(me)), f"{o.name}: inside-out solid"
        total += n
        table.append((o.name, n))
    assert not bad, "\n".join(f"{n}: vertex {w} {why}" for (n, why), w in bad.items())
    return total, table


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "out/pd130.blend"
    objs = pd130.build()
    total, table = check(objs)
    for name, n in sorted(table, key=lambda r: -r[1]):
        print(f"{n:6d}  {name}")
    print(f"{total:6d}  TOTAL ({len(objs)} objects)")
    cover = sum(n for name, n in table if name == "pd_cover")
    print(f"{cover:6d}  of which pd_cover")
    assert cover <= MAX_COVER_TRIS, f"pd_cover is {cover} tris, over the {MAX_COVER_TRIS} budget"
    assert total <= MAX_TRIS, f"{total} tris is over the {MAX_TRIS} budget"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
