"""CORRECTED base scene: the REAL full-detail artery (523-curve tree, no tube, no decimation)
+ real Helmholtz coil at the actual cube-placeholder (0,0,0.025) + ultrasound probe to the SIDE
facing the vessel centre (UNet view). Builds + SAVES headless. No render (render is what blows up
on 16GB; the GUI viewport handles the real artery fine). Prints placements to verify.
"""
import bpy, os
from mathutils import Vector, Matrix

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
LIB  = REPO + "/blender_demo/ASSET_LIBRARY"
OUT  = REPO + "/blender_demo/scenes/anls_base_scene.blend"
COIL_LOC = Vector((0.0, 0.0, 0.025))          # verified from ANLS_video.blend 'Portable Coil'

bpy.ops.wm.read_factory_settings(use_empty=True)

def append_mesh(blend):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    new = [o for o in dst.objects if o]
    for o in new: bpy.context.scene.collection.objects.link(o)
    ms = [o for o in new if o.type == "MESH"]
    if len(ms) > 1:
        for o in bpy.context.selected_objects: o.select_set(False)
        for o in ms: o.select_set(True)
        bpy.context.view_layer.objects.active = ms[0]; bpy.ops.object.join()
        ms = [bpy.context.view_layer.objects.active]
    return ms[0]

def normalize_mesh(ob, target):
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    ob.location = (0, 0, 0); bpy.context.view_layer.update()
    ob.data.transform(Matrix.Scale(target / (max(ob.dimensions) or 1), 4))
    ob.data.update(); bpy.context.view_layer.update()

def pbsdf(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

# ---- REAL artery (full detail, opaque so all branches read in Solid + Material view) ----
artery = append_mesh(LIB + "/ulnar_artery_colored.blend"); artery.name = "Artery"
artery.data.materials.clear()
artery.data.materials.append(pbsdf("ArteryRed", (0.70, 0.09, 0.09, 1), rough=0.4))
for o in bpy.context.selected_objects: o.select_set(False)
artery.select_set(True); bpy.context.view_layer.objects.active = artery
try: bpy.ops.object.shade_smooth()
except Exception: pass
ab = artery.bound_box; import statistics

# ---- REAL Helmholtz coil at the cube-placeholder location ----
coil = append_mesh(LIB + "/coil.blend"); coil.name = "HelmholtzCoil"
normalize_mesh(coil, 0.05)
coil.location = COIL_LOC
coil.data.materials.clear()
coil.data.materials.append(pbsdf("Copper", (0.72, 0.45, 0.20, 1), metal=1.0, rough=0.35))

# ---- ultrasound probe to the SIDE, facing the vessel centre under the coil ----
probe = append_mesh(LIB + "/ultrasound_probe.blend"); probe.name = "UltrasoundProbe"
normalize_mesh(probe, 0.03)
probe.location = COIL_LOC + Vector((0.05, 0.0, -0.005))     # to the side of the coil
look_at = Vector((0.0, 0.0, -0.004))                        # vessel region below the coil
probe.rotation_euler = (look_at - probe.location).to_track_quat("-Z", "Y").to_euler()
probe.data.materials.clear()
probe.data.materials.append(pbsdf("Probe", (0.55, 0.58, 0.63, 1), metal=0.3, rough=0.4))

# ---- lights, world, camera on the coil/tumour region ----
for rot, e in (((0.6, 0.2, 0.3), 4.0), ((-0.5, -0.4, 1.2), 2.5), ((1.1, 0.0, -0.6), 1.5)):
    l = bpy.data.lights.new("Sun", "SUN"); l.energy = e
    o = bpy.data.objects.new("Sun", l); o.rotation_euler = rot
    bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.025, 1)
bpy.context.scene.world = w
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d)
cam.location = COIL_LOC + Vector((0.14, -0.17, 0.10)); bpy.context.collection.objects.link(cam)
tgt = bpy.data.objects.new("CamTgt", None); tgt.location = COIL_LOC + Vector((0, 0, -0.02))
bpy.context.collection.objects.link(tgt)
cn = cam.constraints.new("TRACK_TO"); cn.target = tgt; cn.track_axis = "TRACK_NEGATIVE_Z"; cn.up_axis = "UP_Y"
cam_d.lens = 40
bpy.context.scene.camera = cam
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: bpy.context.scene.render.engine = eng; break
    except TypeError: continue

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"[real] artery={len(artery.data.polygons):,}f  loc={tuple(round(v,4) for v in artery.location)} dim={tuple(round(v,4) for v in artery.dimensions)}", flush=True)
print(f"[real] coil  loc={tuple(round(v,4) for v in coil.location)} dim={tuple(round(v,4) for v in coil.dimensions)}", flush=True)
print(f"[real] probe loc={tuple(round(v,4) for v in probe.location)} facing vessel centre", flush=True)
print(f"[real] saved {OUT} (NO render)", flush=True)
