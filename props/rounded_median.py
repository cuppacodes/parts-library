"""Round-ended median planter, metres, origin at grade under its centre.

X runs along the road, Y across it, Z up. Pass grade(x) as relative elevation.
Material slots are stone, trim and soil. Open underside for embedding in pavement.
With N perimeter samples the mesh has 17N - 2 triangles (746 at 12 x 2 m).
Run blender -b --factory-startup --python rounded_median.py to check it.
"""
from math import ceil, cos, pi, sin


def build(length, width, grade=lambda x: 0.0, mats=None):
    import bpy

    if length <= width or width < 0.6:
        raise ValueError("Require length > width >= 0.6 metres")
    radius = width / 2
    run = (length - width) / 2
    steps = ceil(2 * run)
    verts, faces, slots = [], [], []

    def ring(r, height):
        for side in (1, -1):
            for j in range(13):
                angle = (j - 6) * pi / 12
                x = side * (run + r * cos(angle))
                verts.append((x, side * r * sin(angle), grade(x) + height))
            for j in range(1, steps):
                x = side * run * (1 - 2 * j / steps)
                verts.append((x, side * r, grade(x) + height))

    half = 12 + steps
    n = 2 * half
    profile = [(.055, -.16), (.055, .105), (.05, .135), (0, .15),
               (0, .207), (.025, .233), (.183, .233), (.20, .21), (.20, .15)]
    for k, (inset, z) in enumerate(profile):
        ring(radius - inset, z)
        if k:
            for i in range(n):
                a = (k - 1) * n + i
                b = (k - 1) * n + (i + 1) % n
                faces.append((a, b, b + n, a + n))
                slots.append(1 if k == 2 else 0)

    # Span the soil across the width at each station so it tracks changes in grade.
    start = len(verts) - n
    for tip in (start, start + half):
        for j in range(1, 12):
            faces.append((tip, tip + j, tip + j + 1))
    for j in range(12, half):
        faces.append(tuple(start + i % n for i in (j, j + 1, 11 - j, 12 - j)))
    slots.extend([2] * (len(faces) - len(slots)))
    mesh = bpy.data.meshes.new("Rounded median")
    mesh.from_pydata(verts, [], faces)
    for key in ("stone", "trim", "soil"):
        mesh.materials.append((mats or {}).get(key) or bpy.data.materials.new(key))
    for face, slot in zip(mesh.polygons, slots):
        face.material_index = slot
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


if __name__ == "__main__":
    for length, width in [(12, 2), (59, 2.32), (3, 2.8)]:
        mesh = build(length, width, lambda x: .02 * x).data
        assert not mesh.validate()
        coords = [(v.co.x, v.co.y, v.co.z - .02 * v.co.x) for v in mesh.vertices]
        for axis, lo, hi in zip(zip(*coords), (-length/2, -width/2, -.16), (length/2, width/2, .233)):
            assert abs(min(axis) - lo) < 1e-5 and abs(max(axis) - hi) < 1e-5
        mesh.calc_loop_triangles()
        assert len(mesh.loop_triangles) == 34 * (12 + ceil(length - width)) - 2
        assert all(p.normal.z > .99 for p in mesh.polygons if p.material_index == 2)
    print("Median checks passed")
