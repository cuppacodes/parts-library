"""Rockstar's tyre on our own rim. The tyre (sidewalls + tread, every LOD) is cut off a vanilla wheel and fitted to
the rim's bead and the car's tyre size; it keeps Rockstar's UVs onto the shared vehshare tyre textures
(vehicle_generic_tyrewallblack, _tyrewall_normal, _tyrewall_spec, _tyrewall_dirt: referenced, never embedded), its
hand-set normals and its vertex colours. The rim stays the car's own.

Input: CodeWalker XML dumps <model>.yft.xml and <model>_hi.yft.xml (Rockstar's data: keep them out of git; dump them
with the gta5-vehicle-reference skill's kitdump, `kitdump <out> yft <model>`, highest-numbered copies). Wheel space as
vanilla: hub at the origin, axle along x, outer face -x."""
import json
import math
import os
import xml.etree.ElementTree as ET
import bpy

WHEEL_LF = "27922"  # wheel_lf bone tag: the one wheel child that carries a drawable
# per model: tyre faces have every vertex at or beyond this radius (the bead); rim faces don't
BEAD = {"speedo": 0.2285}
WIDTH = {"Position": 3, "Normal": 3, "Colour0": 4, "Colour1": 4, "TexCoord0": 2, "TexCoord1": 2, "TexCoord2": 2,
         "Tangent": 4, "BlendWeights": 4, "BlendIndices": 4}
# Sollumz LOD level <- (file suffix, drawable model list): the _hi file's one model is the full wheel, the base yft's
# HIGH/MEDIUM/LOW the lighter ones. No VERYLOW, as vanilla
LODS = {"VERYHIGH": ("_hi", "High"), "HIGH": ("", "High"), "MEDIUM": ("", "Medium"), "LOW": ("", "Low")}


def _load(src, model, suffix):
    root = ET.parse(os.path.join(src, model + suffix + ".yft.xml")).getroot()
    for c in root.findall("Physics/LOD1/Children/Item"):
        if c.find("BoneTag").get("value") == WHEEL_LF and c.find("Drawable/DrawableModelsHigh") is not None:
            return root, c.find("Drawable")
    raise ValueError("no wheel_lf drawable in %s%s" % (model, suffix))


def _tyre(drawable, models, bead):
    """(vertex rows as {field: floats}, triangles) of one LOD's tyre faces, merged over its geometries."""
    verts, tris = [], []
    for g in drawable.findall("DrawableModels%s/Item/Geometries/Item" % models):
        off, k = {}, 0
        for e in g.find("VertexBuffer/Layout"):
            off[e.tag] = k
            k += WIDTH[e.tag]
        rows = []
        for line in g.find("VertexBuffer/Data").text.strip().split("\n"):
            r = [float(x) for x in line.split()]
            rows.append({t: r[o:o + WIDTH[t]] for t, o in off.items()})
        ix = [int(i) for i in g.find("IndexBuffer/Data").text.split()]
        keep = {}
        for i in range(0, len(ix), 3):
            f = ix[i:i + 3]
            if min(math.hypot(*rows[j]["Position"][1:]) for j in f) >= bead:
                for j in f:
                    if j not in keep:
                        keep[j] = len(verts)
                        verts.append(rows[j])
                tris.append([keep[j] for j in f])
    return verts, tris


def _mesh(name, verts, tris, sx, rmap, b):
    """mesh of the tyre, x scaled by sx, radius r -> rmap(r) (slope b): normals by the inverse transpose in
    cylindrical terms (axial / sx, radial / b, tangential * r / r')."""
    pos, nrm = [], []
    for v in verts:
        x, y, z = v["Position"]
        r = math.hypot(y, z)
        r2 = rmap(r)
        cy, cz = y / r, z / r
        pos.append((x * sx, cy * r2, cz * r2))
        nx, ny, nz = v["Normal"]
        nr, nt = (ny * cy + nz * cz) / b, (-ny * cz + nz * cy) * r / r2
        n = (nx / sx, nr * cy - nt * cz, nr * cz + nt * cy)
        k = math.sqrt(sum(c * c for c in n)) or 1.0
        nrm.append(tuple(c / k for c in n))
    me = bpy.data.meshes.new(name)
    me.from_pydata(pos, [], tris)
    me.validate()
    me.shade_smooth()
    vi = [lp.vertex_index for lp in me.loops]
    for layer, field in (("UVMap 0", "TexCoord0"), ("UVMap 1", "TexCoord1")):  # Sollumz flips V
        uv = me.uv_layers.new(name=layer)
        uv.data.foreach_set("uv", [c for i in vi for c in (verts[i][field][0], 1.0 - verts[i][field][1])])
    col = me.color_attributes.new("Color 1", "BYTE_COLOR", "CORNER")
    col.data.foreach_set("color_srgb", [c / 255.0 for i in vi for c in verts[i]["Colour0"]])
    me.normals_split_custom_set_from_vertices(nrm)
    return me


def fit(src, model, outer_r, bead_r, width, name="tyre_lf"):
    """{Sollumz LOD level: tyre mesh} with outer radius outer_r, bead (inner edge, tuck it under the rim flanges) at
    bead_r and overall width `width`; meshes named name, name_high, name_medium, name_low. The vanilla tyre shader's
    Vector params ride on the full mesh as JSON (mesh["rockstar_tyre"]), tyreDeformParams2.x (a radius) refitted."""
    bead = BEAD[model]
    files = {s: _load(src, model, s) for s in {s for s, _ in LODS.values()}}
    full = _tyre(files["_hi"][1], "High", bead)[0]
    rv = max(math.hypot(*v["Position"][1:]) for v in full)
    xs = [v["Position"][0] for v in full]
    sx, b = width / (max(xs) - min(xs)), (outer_r - bead_r) / (rv - bead)
    rmap = lambda r: bead_r + (r - bead) * b
    out = {lvl: _mesh(name if lvl == "VERYHIGH" else name + "_" + lvl.lower(), *_tyre(files[s][1], m, bead), sx, rmap, b)
           for lvl, (s, m) in LODS.items()}
    root, wheel = files["_hi"]
    shader = root.findall("Drawable/ShaderGroup/Shaders/Item")[
        int(wheel.find("DrawableModelsHigh/Item/Geometries/Item/ShaderIndex").get("value"))]
    assert shader.find("Name").text == "vehicle_tire", shader.find("Name").text
    params = {p.get("name"): [float(p.get(a)) for a in "xyzw"] for p in shader.findall("Parameters/Item")
              if p.get("type") == "Vector"}
    params["tyreDeformParams2"][0] = rmap(params["tyreDeformParams2"][0])
    out["VERYHIGH"]["rockstar_tyre"] = json.dumps(params)
    print("[rockstar_tyre] %s: r %.3f..%.3f w %.3f -> r %.3f..%.3f w %.3f, tris %s" % (
        model, bead, rv, max(xs) - min(xs), bead_r, outer_r, width, {k: len(m.polygons) for k, m in out.items()}))
    return out


def set_params(mat, params):
    """vanilla Vector params onto a Sollumz vehicle_tire material."""
    for n in mat.node_tree.nodes:
        if n.bl_idname == "SOLLUMZ_NT_SHADER_Parameter" and n.name in params:
            for i, v in enumerate(params[n.name][:len(n.outputs)]):
                n.set(i, v)
