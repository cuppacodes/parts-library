"""Spiral light string for tapered posts or trees. Local Z up, metres.

profile(z) returns section centre X, Y and radius at height z. Use the same
object transform as the host. Slots cord and bulbs take caller materials.
At 12 bulbs per turn and two samples per bulb, 240 triangles per turn.
Run Blender in background with --python tapered_string.py for the self-check.
"""
from math import cos, sin, tau


def build(profile, bottom, top, turns, per_turn=12, mats=None):
    import bpy

    if top <= bottom or turns < 1 or per_turn < 6:
        raise ValueError("Expected positive height, at least one turn and six bulbs per turn")
    verts, faces, bulbs = [], [], []
    steps = turns * per_turn * 2
    for i in range(steps + 1):
        z = bottom + (top - bottom) * i / steps
        x, y, radius = profile(z)
        if radius <= 0:
            raise ValueError("Section radius must be positive")
        angle = i * tau / (2 * per_turn)
        c, s = cos(angle), sin(angle)
        # Offset the chords enough to clear a circular section between samples.
        r = (radius + .012) / cos(tau / (4 * per_turn))
        for j in range(3):
            a = j * tau / 3
            d = r + .009 * cos(a)
            verts.append((x + d*c, y + d*s, z + .009*sin(a)))
            if i:
                m, n = i*3 + j, i*3 + (j+1) % 3
                faces.append((m-3, m, n, n-3))
        if i % 2 == 0 and i < steps:
            bulbs.append((x + (r+.022)*c, y + (r+.022)*s, z))

    split = len(faces)
    for p in bulbs:
        start = len(verts)
        for sign in (1, -1):
            for axis in range(3):
                v = list(p)
                v[axis] += sign * .035
                verts.append(v)
        for a, b in ((0, 1), (1, 3), (3, 4), (4, 0)):
            faces.extend([(start+a, start+b, start+2), (start+b, start+a, start+5)])

    mesh = bpy.data.meshes.new("Tapered light string")
    mesh.from_pydata(verts, [], faces)
    for key in ("cord", "bulbs"):
        mesh.materials.append((mats or {}).get(key) or bpy.data.materials.new(key))
    for face in mesh.polygons:
        face.material_index = int(face.index >= split)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


if __name__ == "__main__":
    for turns in (1, 12):
        mesh = build(lambda z: (.01*z, 0, .5-.02*z), 1, 6, turns).data
        assert not mesh.validate()
        mesh.calc_loop_triangles()
        assert len(mesh.loop_triangles) == 240 * turns
        assert sum(p.material_index for p in mesh.polygons) == 96 * turns
        for v in mesh.vertices:
            x, y, z = v.co
            assert abs(x) < .65 and abs(y) < .6 and .96 < z < 6.04
    print("Light string checks passed")
