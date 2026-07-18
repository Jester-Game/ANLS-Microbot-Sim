"""Phase-1 catalogue: ONE of each main element (microbot, RBC, WBC, platelet) placed inside
the vessel at ACCURATE relative size, as the starting cast for movement/crowding. Fresh file.
"""
import bpy, numpy as np
from mathutils import Vector, Matrix

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
BASE = REPO + "/blender_demo/scenes/anls_base_scene.blend"
LIB  = REPO + "/blender_demo/ASSET_LIBRARY"
NT   = "/Users/sid/Downloads/ANLS_no_trace.blend"
CSV  = REPO + "/centerline_blender_FULL.csv"
OUT  = REPO + "/blender_demo/scenes/anls_catalogue.blend"
PROOF = REPO + "/blender_demo/output/catalogue.png"

bpy.ops.wm.open_mainfile(filepath=BASE)
cl = np.genfromtxt(CSV, delimiter=",", names=True)
i = int(np.argmin(np.abs(np.asarray(cl["s"]) - 0.03)))
c = Vector((float(cl["x"][i]), float(cl["y"][i]), float(cl["z"][i])))
tan = Vector((float(cl["tx"][i]), float(cl["ty"][i]), float(cl["tz"][i]))).normalized()

def add_asset(blend, objname, name, target_m, along):
    with bpy.data.libraries.load(blend, link=False) as (s, d):
        d.objects = [objname] if objname else list(s.objects)
    objs = [o for o in d.objects if o]
    for o in objs: bpy.context.scene.collection.objects.link(o)
    ms = [o for o in objs if o.type == "MESH"]
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    ob.hide_render = False; ob.hide_viewport = False
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.data.transform(Matrix.Scale(target_m / (max(ob.dimensions) or 1), 4)); ob.data.update()
    ob.location = c + tan * along
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    print(f"[cat] {name}: {max(ob.dimensions)*1e6:.1f}um, {len(ob.data.polygons)}f", flush=True)
    return ob

# accurate sizes: microbot ~26um, WBC ~12um, RBC ~8um, platelet ~3um; spaced ~35um apart
add_asset(NT,           "Microbot_Asy", "Microbot", 26e-6,  0.0)
add_asset(LIB+"/wbc.blend",      None,  "WBC",      12e-6,  35e-6)
add_asset(LIB+"/rbc.blend",      None,  "RBC",       8e-6,  60e-6)
add_asset(LIB+"/platelet.blend", None,  "Platelet",  3e-6,  80e-6)

# clip + material viewport + camera framing the lineup
mid = c + tan*40e-6
cam = bpy.context.scene.camera
cam.data.clip_start = 1e-6; cam.data.clip_end = 100.0
cam.location = mid + Vector((0.0, 0.0, 1.5e-4)) + tan.orthogonal().normalized()*2.0e-4
cam.data.lens = 50
for cn in cam.constraints:
    if cn.type == "TRACK_TO" and cn.target: cn.target.location = mid
for wsp in bpy.data.workspaces:
    for scr in wsp.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D": sp.clip_start = 1e-6; sp.clip_end = 100.0; sp.shading.type = "MATERIAL"
bpy.ops.wm.save_as_mainfile(filepath=OUT)
sc = bpy.context.scene
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = e; break
    except TypeError: continue
sc.eevee.taa_render_samples = 32; sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.filepath = PROOF; bpy.ops.render.render(write_still=True)
print(f"[cat] saved {OUT} + proof {PROOF}", flush=True)
