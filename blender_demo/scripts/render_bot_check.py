"""Compare the bot LOD (voxel-remesh) against the full-detail original, 3/4 view,
so we can judge if the LOD preserved the real bot shape. Headless EEVEE."""
import bpy, math

A = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets"
OUT = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/bot_check.png"
CAST = [("bot_full_128k.obj", "Full 128k", -1.6), ("bot_lod_real.obj", "LOD 4260", 1.6)]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(n, rgba):
    m = bpy.data.materials.new(n); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba; b.inputs["Metallic"].default_value = 0.8
    b.inputs["Roughness"].default_value = 0.28; return m

for f, lab, x in CAST:
    bpy.ops.wm.obj_import(filepath=f"{A}/{f}")
    ms = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    ob.scale = (2.4 / (max(ob.dimensions) or 1),) * 3
    bpy.context.view_layer.update()
    ob.location = (x, 0, 0)
    ob.data.materials.clear(); ob.data.materials.append(mat(lab, (0.6, 0.66, 0.8, 1)))
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    cu = bpy.data.curves.new(lab, "FONT"); cu.body = lab; cu.size = 0.35; cu.align_x = "CENTER"
    t = bpy.data.objects.new(lab, cu); t.location = (x, 0, -1.6); t.rotation_euler = (1.5708, 0, 0)
    t.data.materials.append(mat(lab+"t", (0.9, 0.9, 0.9, 1))); bpy.context.collection.objects.link(t)
    print(f"[botcheck] {lab}: {len(ob.data.polygons)} faces", flush=True)

for loc, e in (((-5, -7, 6), 2600), ((6, -6, 3), 1200), ((0, -5, -6), 700)):
    l = bpy.data.lights.new("L", "AREA"); l.energy = e; l.size = 7
    o = bpy.data.objects.new("L", l); o.location = loc; bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.025, 1); scene.world = w
camd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", camd)
cam.location = (2.5, -9, 5); bpy.context.collection.objects.link(cam)
tg = bpy.data.objects.new("T", None); bpy.context.collection.objects.link(tg)
cn = cam.constraints.new("TRACK_TO"); cn.target = tg; cn.track_axis = "TRACK_NEGATIVE_Z"; cn.up_axis = "UP_Y"
scene.camera = cam
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: scene.render.engine = eng; break
    except TypeError: continue
scene.render.resolution_x = 1100; scene.render.resolution_y = 620
scene.render.image_settings.file_format = "PNG"; scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print(f"[botcheck] wrote {OUT}", flush=True)
