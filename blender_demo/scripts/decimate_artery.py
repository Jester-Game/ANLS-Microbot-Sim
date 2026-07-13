"""One-time: bake a decimated LOD artery (~150k) from the full-res master (1.9M).
Full-res master is left untouched in ASSET_LIBRARY. Memory-heavy collapse, run once."""
import bpy
SRC = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/ASSET_LIBRARY/ulnar_artery_colored.blend"
OUT = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/ASSET_LIBRARY/ulnar_artery_LOD.blend"
bpy.ops.wm.open_mainfile(filepath=SRC)
ob = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.polygons))
for o in bpy.context.selected_objects: o.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
before = len(ob.data.polygons)
d = ob.modifiers.new("D", "DECIMATE"); d.decimate_type = "COLLAPSE"; d.ratio = 0.08
bpy.ops.object.modifier_apply(modifier="D")
print(f"[decimate] artery {before:,} -> {len(ob.data.polygons):,} faces", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"[decimate] saved {OUT}", flush=True)
