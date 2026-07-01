"""
Blender-headless: build a low-poly Microbot LOD for 20k-instance swarm rendering.
Imports the 128k-face Microbot_Asy, decimates to ~TARGET faces, exports OBJ.
Run via: python safe_blender.py make_bot_lod.py
"""
import bpy

BASE = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets"
SRC = BASE + "/bot_full_128k.obj"      # symlink -> exported_models/Microbot_Asy.obj
OUT = BASE + "/bot_lod_500.obj"
TARGET = 500

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    raise SystemExit("[lod] no mesh imported")

for o in bpy.context.selected_objects:
    o.select_set(False)
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
nf = len(mesh.data.polygons)
print(f"[lod] imported {len(meshes)} obj(s), {nf} faces total", flush=True)

m = mesh.modifiers.new("dec", "DECIMATE")
m.decimate_type = "COLLAPSE"
m.ratio = min(1.0, TARGET / max(nf, 1))
bpy.ops.object.modifier_apply(modifier="dec")
out_faces = len(mesh.data.polygons)
print(f"[lod] decimated {nf} -> {out_faces} faces (ratio {m.ratio:.5f})", flush=True)

for o in bpy.context.scene.objects:
    o.select_set(o is mesh)
bpy.ops.wm.obj_export(filepath=OUT, export_selected_objects=True)
print(f"[lod] wrote {OUT}", flush=True)
