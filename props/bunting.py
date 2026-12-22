"""Hanging paper flags for a shop or festival. Plain mesh data, no bpy or collision.
Metres from the left anchor, +x along the span, +z up. Both anchors at z=0.
Map material key "paper" to a cutout texture. UV origin top left, one tile per
flag. The caller can use the flag index to select an atlas cell. Five strips
with both windings cost 20 triangles per flag. Self-check with python bunting.py.
"""
from math import sin, cos, pi


def quads(span=3.6, count=10, sag=0.22, drop=0.286, gap=0.018):
    """Yield (flag index, material, points, UVs) for each face."""
    if count < 1 or span <= gap * count or gap < 0 or drop <= 0 or sag < 0:
        raise ValueError("Check flag width, count, gap, sag and drop")
    step = span / count
    for i in range(count):
        def edge(u):
            x = step * i + gap / 2 + u * (step - gap)
            z = -sag * sin(pi * x / span)
            curl = drop * (0.056 * sin(2 * pi * u + 0.7 * i) + 0.042 * cos(i))
            height = drop * (1 + 0.049 * sin(i) + 0.028 * sin(pi * u))
            return (x, 0, z), (x, curl, z - height)

        left, bottom_left = edge(0)
        for j in range(5):
            a, b = j / 5, (j + 1) / 5
            right, bottom_right = edge(b)
            points = (bottom_left, bottom_right, right, left)
            uv = ((a, 1), (b, 1), (b, 0), (a, 0))
            yield i, "paper", points, uv
            yield i, "paper", points[::-1], uv[::-1]
            left, bottom_left = right, bottom_right


if __name__ == "__main__":
    for n in (1, 10, 16):
        faces = list(quads(count=n))
        assert len(faces) == 10 * n
        for front, back in zip(faces[::2], faces[1::2]):
            index, key, points, uv = front
            assert back == (index, key, points[::-1], uv[::-1])
            assert points[0][0] < points[1][0] and points[0][2] < points[3][2]
            assert all(0 < x < 3.6 and abs(y) < 0.03 and -0.53 < z <= 0 for x, y, z in points)
    print("Bunting geometry OK")
