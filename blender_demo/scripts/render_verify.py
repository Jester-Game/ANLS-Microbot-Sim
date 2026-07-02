"""
Blender-headless EEVEE verification sheet of the ASSEMBLED / processed assets, so we can
eyeball that the multi-part joins produced coherent shapes (not blobs) and the bot LOD is
right. Grid layout, each asset scale-normalized. Run via: python safe_blender.py render_verify.py
"""
import bpy

A = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets"
OUT = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/verify_assets.png"

# grid order (col-major rows of 3): file, label, rgba, metallic, roughness
CAST = [
    ("helmholtz_coil_joined.obj", "Coil(6->1)",     (0.70, 0.72, 0.78, 1), 0.9, 0.30),
    ("bot_lod_real.obj",          "Bot LOD(real)",  (0.55, 0.65, 0.80, 1), 0.85, 0.25),
    ("pericyte_joined.obj",       "Pericyte(2->1)", (0.65, 0.45, 0.80, 1), 0.0, 0.5),
    ("nkcell_joined.obj",         "NKcell(11->1)",  (0.35, 0.80, 0.45, 1), 0.0, 0.5),
    ("cart_cell_joined.obj",      "CAR-T(8->1)",    (0.30, 0.75, 0.85, 1), 0.0, 0.5),
    ("bloodclot_joined.obj",      "Clot(22->1)",    (0.75, 0.20, 0.18, 1), 0.0, 0.55),
]
COLS, TARGET, DX, DZ = 3, 2.4, 4.2, 4.2

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, rgba, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

def label(text, loc):
    cu = bpy.data.curves.new(text, "FONT"); cu.body = text; cu.size = 0.5; cu.align_x = "CENTER"
    o = bpy.data.objects.new(text, cu); o.location = loc
    o.rotation_euler = (1.5708, 0, 0)   # face -Y camera
    o.data.materials.append(mat(text + "_t", (0.9, 0.9, 0.9, 1), 0, 1))
    bpy.context.collection.objects.link(o)

for i, (f, lab, rgba, metal, rough) in enumerate(CAST):
    col, row = i % COLS, i // COLS
    x, z = (col - (COLS-1)/2) * DX, (0.5 - row) * DZ
    try:
        bpy.ops.wm.obj_import(filepath=f"{A}/{f}")
    except Exception as e:
        print(f"[verify] import FAIL {f}: {e}", flush=True); continue
    ms = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not ms:
        print(f"[verify] no mesh in {f}", flush=True); continue
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    ob.scale = (TARGET / (max(ob.dimensions) or 1.0),) * 3
    bpy.context.view_layer.update()
    ob.location = (x, 0, z)
    ob.data.materials.clear(); ob.data.materials.append(mat(lab, rgba, metal, rough))
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    label(lab, (x, 0, z - TARGET/2 - 0.55))
    print(f"[verify] {lab}: {len(ob.data.polygons)} faces @ ({x:.1f},{z:.1f})", flush=True)

def light(loc, e, s=8):
    l = bpy.data.lights.new("L", "AREA"); l.energy = e; l.size = s
    o = bpy.data.objects.new("L", l); o.location = loc; bpy.context.collection.objects.link(o)
light((-6, -10, 8), 3000); light((8, -8, 4), 1400); light((0, -6, -8), 900)

w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.025, 1)
scene.world = w

camd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", camd)
cam.location = (0, -20, 0); bpy.context.collection.objects.link(cam)
tgt = bpy.data.objects.new("T", None); tgt.location = (0, 0, 0); bpy.context.collection.objects.link(tgt)
cn = cam.constraints.new("TRACK_TO"); cn.target = tgt; cn.track_axis = "TRACK_NEGATIVE_Z"; cn.up_axis = "UP_Y"
scene.camera = cam

for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: scene.render.engine = eng; break
    except TypeError: continue
try: scene.eevee.taa_render_samples = 24
except Exception: pass
scene.render.resolution_x = 1280; scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"; scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print(f"[verify] wrote {OUT}", flush=True)
