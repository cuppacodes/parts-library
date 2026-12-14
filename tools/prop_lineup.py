"""Render vanilla (or any exported) props one by one, to choose between them by eye.
  blender -b --python prop_lineup.py -- <props dir> <out dir> <name> [<name> ...] [--tex <dir>]
<props dir> holds CodeWalker XML exports laid out as `mapscan export` writes them: <name>.ydr/<name>.ydr.xml or
<name>.yft/<name>.yft.xml with the dds beside them. --tex: a folder of more dds (textures a prop takes from a shared
txd, `mapscan tex`). Writes <out dir>/<name>.png: a three-quarter view from the prop's front (-y, the vanilla
convention) on a grey floor, framed to its bounding box, with a 1 m grid on the floor for scale. Tile them with
contact_sheet.py. Needs Sollumz; embedded collision is dropped; shaders are shown as their diffuse texture."""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
tex_dirs = []
if "--tex" in argv:
    i = argv.index("--tex"); tex_dirs.append(os.path.abspath(argv[i + 1])); del argv[i:i + 2]
src, out, names = os.path.abspath(argv[0]), argv[1], argv[2:]
os.makedirs(out, exist_ok=True)

dds = {}
for d in [src] + tex_dirs:
    for dp, _, fs in os.walk(d):
        for f in fs:
            if f.lower().endswith(".dds"): dds.setdefault(f[:-4].lower(), os.path.join(dp, f))


def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)


def plain(name, rgba):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = rgba; b.inputs["Alpha"].default_value = rgba[3]; m.surface_render_method = "DITHERED"
    return m


def preview_materials(objs):
    """Sollumz shaders render black or untextured in Eevee: show each material as its diffuse texture; one whose
    texture is missing as plain grey, or as faint glass when its shader is a glass one."""
    for img in bpy.data.images:
        k = os.path.splitext(img.name)[0].lower()
        if (img.size[0] == 0 or img.source == "GENERATED") and k in dds: img.source = "FILE"; img.filepath = dds[k]; img.reload()
    for o in objs:
        for slot in getattr(o, "material_slots", []):
            m = slot.material
            img = m and m.node_tree and next((n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.size[0]
                                              and n.name == "DiffuseSampler"), None)
            if not img:
                if m and m.node_tree and any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes):
                    glass = "glass" in (getattr(getattr(m, "shader_properties", None), "filename", "") or "") or "glass" in m.name.lower()
                    slot.material = plain("pv_glass", (0.8, 0.9, 0.95, 0.15)) if glass else plain("pv_grey", (0.6, 0.6, 0.6, 1.0))
                continue
            pm = bpy.data.materials.new("pv_" + img.name); pm.use_nodes = True; nt = pm.node_tree
            b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
            b.inputs["Roughness"].default_value = 0.6; pm.surface_render_method = "DITHERED"; slot.material = pm


def stage(lo, hi):
    """Floor with a 1 m grid, lights and a camera framing the box (lo, hi)."""
    sc = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 900, 700
    if sc.world is None: sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.35, 0.36, 0.38)
    c, size = (lo + hi) / 2, max((hi - lo).length, 0.3)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=int(size * 4) + 2, y_subdivisions=int(size * 4) + 2, size=math.ceil(size * 2) + 2,
                                    location=(round(c.x), round(c.y), lo.z - 0.001))
    g = bpy.context.active_object; m = bpy.data.materials.new("floor"); m.diffuse_color = (0.5, 0.5, 0.52, 1); g.data.materials.append(m)
    w = g.modifiers.new("w", "WIREFRAME"); w.thickness = 0.01; w.use_replace = False
    for e, k in (((-1.5, -2.5, 3), 900), ((2.5, -1.0, 2.5), 500), ((0.5, 2.5, 3), 400)):
        L = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT")); L.data.energy = k * size ** 2
        L.location = c + Vector(e) * size; sc.collection.objects.link(L)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 50
    d = Vector((0.55, -1.0, 0.45)).normalized()
    cam.location = c + d * size * 1.9
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


for name in names:
    clear()
    for ext in ("ydr", "yft"):
        d = os.path.join(src, f"{name}.{ext}")
        if os.path.exists(os.path.join(d, f"{name}.{ext}.xml")): break
    else:
        print(f"[lineup] {name}: not exported, skipped"); continue
    before = set(bpy.data.objects)
    bpy.ops.sollumz.import_assets(directory=d + os.sep, files=[{"name": f"{name}.{ext}.xml"}])
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if str(getattr(o, "sollum_type", "")).startswith("sollumz_bound")]:
        new.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    for o in new:
        if o.type == "MESH" and o.name.lower().split(".")[0].endswith(("_med", "_low", "_vlow")): o.hide_render = True
    preview_materials(new)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" and not o.hide_render for c in o.bound_box]
    if not pts:
        print(f"[lineup] {name}: no mesh"); continue
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    stage(lo, hi)
    bpy.context.scene.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
    print(f"[lineup] {name}: {hi.x - lo.x:.2f} x {hi.y - lo.y:.2f} x {hi.z - lo.z:.2f} m")
