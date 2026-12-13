"""Bones, models, collisions, glass windows and tris per LOD of a built vehicle .yft (its _hi.yft merges in as
VERYHIGH), read back through Sollumz:  blender -b --python yft_stats.py -- <path/car.yft>  -> one line "V <file> ..."."""
import bpy, os, sys
f = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.sollumz.import_assets(directory=os.path.dirname(f) + os.sep, files=[{"name": os.path.basename(f)}])
from bl_ext.user_default.sollumz.sollumz_properties import LODLevel
models = [o for o in bpy.data.objects if o.sollum_type == "sollumz_drawable_model"]
arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
tot = {}
for o in models:
    for lvl in ("VERYHIGH", "HIGH", "MEDIUM", "LOW", "VERYLOW"):  # VERYHIGH = the _hi.yft merged in on import
        m = o.sz_lods.get_lod(getattr(LODLevel, lvl)).mesh
        if m: tot[lvl] = tot.get(lvl, 0) + sum(len(p.vertices) - 2 for p in m.polygons)
print("V", os.path.basename(f), "bones", len(arms[0].data.bones), "models", len(models),
      "cols", sum(1 for o in bpy.data.objects if "bound" in o.sollum_type),
      "windows", sum(1 for o in bpy.data.objects if "window" in o.sollum_type.lower() and "model" not in o.sollum_type), "LOD", tot)
