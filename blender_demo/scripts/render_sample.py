"""
Blender-headless EEVEE render of the real ANLS assets — a quick 'cast of characters'
sample so we can eyeball geometry quality. Each asset is scale-normalized (native
units differ wildly), placed in a row, given a clean material, lit, and rendered.
Run via: python safe_blender.py render_sample.py
"""
import bpy
from mathutils import Vector

ASSETS = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets"
OUT = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/asset_sample.png"

# (file, label, base_color RGBA, metallic, roughness)
CAST = [
    ("rbc_biconcave.obj",    "RBC",        (0.70, 0.06, 0.06, 1), 0.0, 0.35),
    ("bot_lod_real.obj",     "Microbot",   (0.62, 0.68, 0.78, 1), 0.9, 0.22),
    ("cancer_cell_light.obj","CancerCell", (0.85, 0.18, 0.48, 1), 0.0, 0.5),
    ("healthy_cell_light.obj","HealthyCell",(0.20, 0.42, 0.85, 1), 0.0, 0.5),
    ("platelet.obj",         "Platelet",   (0.92, 0.76, 0.20, 1), 0.0, 0.45),
]
TARGET = 2.2      # normalized max-dim per asset (Blender units)
SPACING = 3.2

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, rgba, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

n = len(CAST)
for i, (f, label, rgba, metal, rough) in enumerate(CAST):
    try:
        bpy.ops.wm.obj_import(filepath=f"{ASSETS}/{f}")
    except Exception as e:
        print(f"[render] import fail {f}: {e}", flush=True); continue
    objs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not objs:
        continue
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = label
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    dims = max(ob.dimensions) or 1.0
    ob.scale = (TARGET/dims,) * 3
    bpy.context.view_layer.update()
    ob.location = (((i - (n-1)/2) * SPACING), 0, 0)
    ob.data.materials.clear()
    ob.data.materials.append(mat(label + "_M", rgba, metal, rough))
    try:
        bpy.ops.object.shade_smooth()
    except Exception:
        pass
    print(f"[render] placed {label}: {len(ob.data.polygons)} faces", flush=True)

# lights
def add_light(loc, energy, size=6.0):
    l = bpy.data.lights.new("L", "AREA"); l.energy = energy; l.size = size
    o = bpy.data.objects.new("L", l); o.location = loc
    bpy.context.collection.objects.link(o); return o
add_light((-6, -8, 8), 2200)
add_light((8, -4, 5), 900)
add_light((0, 8, 4), 700)

# dark world
world = bpy.data.worlds.new("W"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.015, 0.015, 0.02, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
scene.world = world

# camera aimed at origin via Track To
cam_d = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_d)
cam.location = (0, -15, 4.5)
bpy.context.collection.objects.link(cam)
tgt = bpy.data.objects.new("Tgt", None); tgt.location = (0, 0, 0)
bpy.context.collection.objects.link(tgt)
c = cam.constraints.new("TRACK_TO"); c.target = tgt
c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
scene.camera = cam

# engine + output
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        scene.render.engine = eng; break
    except TypeError:
        continue
print(f"[render] engine = {scene.render.engine}", flush=True)
try:
    scene.eevee.taa_render_samples = 24
except Exception:
    pass
scene.render.resolution_x = 1200
scene.render.resolution_y = 640
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print(f"[render] wrote {OUT}", flush=True)
