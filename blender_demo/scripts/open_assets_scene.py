"""Open the real ANLS assets in the Blender GUI so Sid can inspect them live.
Launch:  open -a Blender --args --python .../open_assets_scene.py
Imports the core cast + two joined models (kept light), arranges, simple placeholder
colors (real PBR textures wired later). Leaves the GUI open — press Home to frame all.
"""
import bpy

A = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets"
CAST = [
    ("rbc_biconcave.obj",         "RBC",        (0.70, 0.06, 0.06, 1)),
    ("bot_lod_real.obj",          "Microbot",   (0.60, 0.66, 0.80, 1)),
    ("cancer_cell_light.obj",     "CancerCell", (0.85, 0.18, 0.48, 1)),
    ("healthy_cell_light.obj",    "HealthyCell",(0.20, 0.42, 0.85, 1)),
    ("platelet.obj",              "Platelet",   (0.92, 0.76, 0.20, 1)),
    ("helmholtz_coil_joined.obj", "Coil",       (0.70, 0.72, 0.78, 1)),
    ("pericyte_joined.obj",       "Pericyte",   (0.65, 0.45, 0.80, 1)),
]
TARGET, DX = 2.4, 3.4

bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(n, rgba):
    m = bpy.data.materials.new(n); m.use_nodes = True
    m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = rgba
    return m

n = len(CAST)
for i, (f, lab, rgba) in enumerate(CAST):
    bpy.ops.wm.obj_import(filepath=f"{A}/{f}")
    ms = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not ms:
        continue
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = lab
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    ob.scale = (TARGET / (max(ob.dimensions) or 1),) * 3
    bpy.context.view_layer.update()
    ob.location = ((i - (n-1)/2) * DX, 0, 0)
    ob.data.materials.clear(); ob.data.materials.append(mat(lab, rgba))
    try: bpy.ops.object.shade_smooth()
    except Exception: pass

light = bpy.data.lights.new("L", "AREA"); light.energy = 3000; light.size = 12
lo = bpy.data.objects.new("L", light); lo.location = (0, -10, 10); bpy.context.collection.objects.link(lo)
# frame all in the viewport
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        for region in area.regions:
            if region.type == "WINDOW":
                with bpy.context.temp_override(area=area, region=region):
                    bpy.ops.object.select_all(action="SELECT")
                    bpy.ops.view3d.view_all()
print("[scene] loaded real ANLS assets — inspect in the viewport")
