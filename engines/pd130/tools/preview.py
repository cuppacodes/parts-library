"""Build the engine and render preview PNGs, cover on (<view>.png) and with pd_cover hidden (<view>_nocover.png).
   blender -b --python tools/preview.py -- out/previews [--cover | --nocover] [view ...]"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pd130  # noqa: E402

TARGET = Vector((-0.05, 0.0, 0.12))
VIEWS = {  # name: (camera position, lens mm). +Y is the car's front, -X the gearbox end.
    "front_left": ((-0.75, 0.95, 0.85), 40), "front_right": ((0.95, 0.9, 0.8), 40),
    "rear_left": ((-0.75, -1.0, 0.8), 40), "top": ((-0.05, 0.0, 1.9), 50),
    "front": ((-0.05, 1.7, 0.3), 50), "under": ((-0.05, 0.0, -1.9), 50),
    "close_intake": ((-0.2, 0.75, 0.6), 85), "close_belt": ((0.85, 0.55, 0.35), 70), "close_turbo": ((-0.3, -0.8, 0.35), 85),
    "close_gearbox": ((-0.95, 0.8, 0.55), 70, (-0.4, 0.0, 0.0)), "close_gearbox_rear": ((-0.95, -0.85, 0.5), 70, (-0.4, -0.05, 0.0)),
    "close_bell": ((-0.5, 0.95, 0.3), 70, (-0.25, 0.1, 0.0)),
    "close_top": ((0.35, 0.55, 0.95), 70, (0.0, 0.0, 0.33)),
}
DEFAULT_VIEWS = ("front_left", "front_right", "rear_left", "top", "front", "under")


def light(kind, loc, energy):
    d = bpy.data.lights.new(kind, kind)
    d.energy = energy
    o = bpy.data.objects.new(kind, d)
    o.location = loc
    o.rotation_euler = (TARGET - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.abspath(argv[0] if argv else "out/previews")
    flags = [a for a in argv[1:] if a.startswith("--")]
    views = [a for a in argv[1:] if not a.startswith("--")] or DEFAULT_VIEWS
    sets = [("", False)] * ("--nocover" not in flags) + [("_nocover", True)] * ("--cover" not in flags)
    os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    for o in list(sc.objects):  # the startup file's cube, lamp and camera
        bpy.data.objects.remove(o)
    objs = pd130.build()
    sc.render.resolution_x = sc.render.resolution_y = 1000
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.62, 0.65, 1)
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    floor = bpy.data.objects.new("floor", bpy.data.meshes.new("floor"))
    floor.data.from_pydata([(-1.5, -1.5, -0.21), (1.5, -1.5, -0.21), (1.5, 1.5, -0.21), (-1.5, 1.5, -0.21)], [], [(0, 1, 2, 3)])
    fm = bpy.data.materials.new("floor")
    fm.diffuse_color = (0.35, 0.35, 0.35, 1)
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.35, 0.35, 1)
    floor.data.materials.append(fm)
    sc.collection.objects.link(floor)
    light('SUN', (0.5, 0.6, 1.5), 3.5)
    light('SUN', (-0.8, -0.4, 0.9), 1.2)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for suffix, hide_cover in sets:
        for o in objs:
            o.hide_render = hide_cover and o.name.startswith("pd_cover")
        for name in views:
            pos, lens, *aim = VIEWS[name]
            cam.location, cam.data.lens = pos, lens
            straight = {"top": (0, 0, 0), "under": (math.pi, 0, 0)}  # exactly along the Z axis, image up = +Y / -Y
            cam.rotation_euler = straight.get(name) or (Vector(aim[0] if aim else TARGET) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
            floor.hide_render = name == "under"
            sc.render.filepath = os.path.join(out, name + suffix + ".png")
            bpy.ops.render.render(write_still=True)


main()
