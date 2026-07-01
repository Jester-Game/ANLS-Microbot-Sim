"""
Blender-headless: build the swarm LOD from SID'S REAL Microbot_Asy (not a fabricated
proxy). The asset is a multi-island assembly that COLLAPSE-decimate can't reduce, so we
VOXEL-REMESH it into one watertight surface (preserving the real bot shape), then a light
decimate to a swarm-friendly count. Keeps his geometry; avoids over-decimation.
Run via: python safe_blender.py make_bot_lod_from_real.py
"""
import bpy

SRC = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets/bot_full_128k.obj"  # -> Microbot_Asy
OUT = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets/bot_lod_real.obj"
LOD_FACES = 4000          # target after remesh (keeps shape; 4k x 20k = 80M, fine)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.selected_objects:
    o.select_set(False)
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
nf0 = len(ob.data.polygons)

# real bbox from vertices (ob.dimensions can be stale/zero at micron scale)
import numpy as np
co = np.array([v.co[:] for v in ob.data.vertices])
real_dims = co.max(0) - co.min(0)
maxd = float(real_dims.max())
print(f"[botlod] imported real Microbot_Asy: {nf0} faces, real bbox max {maxd:.3e} m", flush=True)

# NORMALIZE to unit scale so the voxel remesher (needs sane absolute sizes) works,
# then restore the real size after. s baked into the mesh, so remesh sees ~2.0 units.
s = 2.0 / maxd
ob.scale = (s, s, s)
bpy.ops.object.transform_apply(scale=True)

ob.data.remesh_voxel_size = 2.0 / 110.0
ob.data.remesh_voxel_adaptivity = 0.0
bpy.context.view_layer.objects.active = ob
bpy.ops.object.voxel_remesh()
nf1 = len(ob.data.polygons)
print(f"[botlod] voxel-remeshed -> {nf1} faces", flush=True)

# light decimate only if still above target (never below LOD_FACES)
if nf1 > LOD_FACES:
    m = ob.modifiers.new("d", "DECIMATE")
    m.decimate_type = "COLLAPSE"
    m.ratio = LOD_FACES / nf1
    bpy.ops.object.modifier_apply(modifier="d")
nf2 = len(ob.data.polygons)
try:
    bpy.ops.object.shade_smooth()
except Exception:
    pass
# restore the real micron size (undo the normalization)
ob.scale = (1.0 / s, 1.0 / s, 1.0 / s)
bpy.ops.object.transform_apply(scale=True)
print(f"[botlod] final LOD from REAL bot: {nf2} faces (was {nf0}), real size restored", flush=True)

for o in bpy.context.scene.objects:
    o.select_set(o is ob)
bpy.ops.wm.obj_export(filepath=OUT, export_selected_objects=True)
print(f"[botlod] wrote {OUT}", flush=True)
