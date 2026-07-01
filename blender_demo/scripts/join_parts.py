"""
Blender-headless: join a multi-part downloaded model (model_0.obj..model_N.obj in a
folder) into ONE clean object and export a single OBJ. This is the 'make good' method
for the big assets that came split into parts.
Run via: python safe_blender.py join_parts.py <folder_with_model_*.obj> <out.obj>
"""
import bpy, sys, glob, os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    raise SystemExit("usage: join_parts.py <folder> <out.obj>")
FOLDER, OUT = argv[0], argv[1]

parts = sorted(glob.glob(os.path.join(FOLDER, "model_*.obj")))
if not parts:
    raise SystemExit(f"[join] no model_*.obj in {FOLDER}")

bpy.ops.wm.read_factory_settings(use_empty=True)
imported = []
for f in parts:
    bpy.ops.wm.obj_import(filepath=f)
    imported += [o for o in bpy.context.selected_objects if o.type == "MESH"]
if not imported:
    raise SystemExit("[join] nothing imported")

for o in bpy.context.selected_objects:
    o.select_set(False)
for o in imported:
    o.select_set(True)
bpy.context.view_layer.objects.active = imported[0]
if len(imported) > 1:
    bpy.ops.object.join()
m = bpy.context.view_layer.objects.active
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
nf = len(m.data.polygons)
print(f"[join] {len(parts)} parts -> 1 object, {nf} faces", flush=True)

for o in bpy.context.scene.objects:
    o.select_set(o is m)
bpy.ops.wm.obj_export(filepath=OUT, export_selected_objects=True)
print(f"[join] wrote {OUT} ({nf} faces)", flush=True)
