"""Foundational ANLS base scene, LIGHT + sim-exact.
The display vessel is generated as a low-poly tube straight from centerline_blender_FULL.csv
(same geometry the sim uses, guaranteed aligned, ~12k faces). The full-res artery mesh stays
the hero asset in ASSET_LIBRARY. Adds REAL Helmholtz coil (cube gone) + ultrasound probe +
overview camera, and the captured live bot trail INSIDE the translucent vessel. Saves .blend + PNG.
"""
import bpy, os, numpy as np
from mathutils import Vector, Matrix

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
LIB  = REPO + "/blender_demo/ASSET_LIBRARY"
CSV  = REPO + "/centerline_blender_FULL.csv"
NPZ  = "/private/tmp/claude-501/-Users-sid-Downloads-ANLS-Rebuild/11169965-5368-43be-8318-4c7ce468e197/scratchpad/path.npz"
OUT_BLEND = REPO + "/blender_demo/scenes/anls_base_scene.blend"
OUT_PNG   = REPO + "/blender_demo/output/base_scene_overview.png"
RING = 20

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

def pbsdf(name, rgba, metal=0.0, rough=0.5, alpha=1.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if "Alpha" in b.inputs: b.inputs["Alpha"].default_value = alpha
    if emit is not None:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = 6.0
    if alpha < 1.0:
        for attr, val in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
            try: setattr(m, attr, val)
            except Exception: pass
    return m

# ---- vessel tube generated from the centerline (sim-exact, light) ----
cl = np.genfromtxt(CSV, delimiter=",", names=True)
P = np.stack([cl["x"], cl["y"], cl["z"]], axis=1)
Nv = np.stack([cl["nx"], cl["ny"], cl["nz"]], axis=1)
Bv = np.stack([cl["bx"], cl["by"], cl["bz"]], axis=1)
R = np.asarray(cl["r"]) * 1.05           # slightly outside so bots read as inside
M = len(P)
verts, faces = [], []
for j in range(M):
    for k in range(RING):
        a = 2 * np.pi * k / RING
        verts.append(tuple(P[j] + R[j] * (np.cos(a) * Nv[j] + np.sin(a) * Bv[j])))
for j in range(M - 1):
    for k in range(RING):
        k2 = (k + 1) % RING
        faces.append((j*RING + k, j*RING + k2, (j+1)*RING + k2, (j+1)*RING + k))
vm = bpy.data.meshes.new("Artery"); vm.from_pydata(verts, [], faces); vm.update()
artery = bpy.data.objects.new("Artery", vm); bpy.context.collection.objects.link(artery)
for p in artery.data.polygons: p.use_smooth = True
artery.data.materials.append(pbsdf("ArteryGlass", (0.75, 0.10, 0.10, 1), rough=0.35, alpha=0.22))
print(f"[base] vessel tube: {len(faces)} faces from {M} centerline points", flush=True)

# ---- tumor-zone anchor (s = 50 mm) ----
i = int(np.argmin(np.abs(cl["s"] - 0.050)))
tumor = Vector((float(cl["x"][i]), float(cl["y"][i]), float(cl["z"][i])))
T = Vector((float(cl["tx"][i]), float(cl["ty"][i]), float(cl["tz"][i]))).normalized()
Ndir = Vector((float(cl["nx"][i]), float(cl["ny"][i]), float(cl["nz"][i]))).normalized()

# ---- REAL Helmholtz coil around the tumor zone (no more cube) ----
coil = append_mesh(LIB + "/coil.blend"); coil.name = "HelmholtzCoil"
normalize_mesh(coil, 0.055)
coil.rotation_euler = T.to_track_quat("Z", "Y").to_euler()
coil.location = tumor
coil.data.materials.clear()
coil.data.materials.append(pbsdf("Copper", (0.72, 0.45, 0.20, 1), metal=1.0, rough=0.35))

# ---- ultrasound probe scanning the tumor zone ----
probe = append_mesh(LIB + "/ultrasound_probe.blend"); probe.name = "UltrasoundProbe"
normalize_mesh(probe, 0.03)
probe_loc = tumor + Ndir * 0.045
probe.location = probe_loc
probe.rotation_euler = (tumor - probe_loc).to_track_quat("-Z", "Y").to_euler()
probe.data.materials.clear()
probe.data.materials.append(pbsdf("Probe", (0.55, 0.58, 0.63, 1), metal=0.3, rough=0.4))

# ---- captured live bot trail (all_xyz is a plain float array) ----
xyz = np.load(NPZ)["all_xyz"]
if len(xyz) > 700:
    xyz = xyz[np.linspace(0, len(xyz) - 1, 700).astype(int)]
me = bpy.data.meshes.new("BotTrail"); me.from_pydata([tuple(p) for p in xyz], [], [])
trail = bpy.data.objects.new("BotTrail", me); bpy.context.collection.objects.link(trail)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0006)
dot = bpy.context.active_object; dot.name = "BotDot"
dot.data.materials.append(pbsdf("BotGlow", (0.2, 0.9, 1.0, 1), emit=(0.2, 0.9, 1.0, 1)))
dot.hide_render = True; dot.hide_viewport = True
ng = bpy.data.node_groups.new("TrailGN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gin = ng.nodes.new("NodeGroupInput"); gout = ng.nodes.new("NodeGroupOutput")
iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = dot
ng.links.new(gin.outputs["Geometry"], iop.inputs["Points"])
ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(iop.outputs["Instances"], gout.inputs["Geometry"])
trail.modifiers.new("TrailGN", "NODES").node_group = ng

# ---- lights, world, overview camera ----
for rot, e in (((0.6, 0.2, 0.3), 4.0), ((-0.5, -0.4, 1.2), 2.5), ((1.1, 0.0, -0.6), 1.5)):
    l = bpy.data.lights.new("Sun", "SUN"); l.energy = e
    o = bpy.data.objects.new("Sun", l); o.rotation_euler = rot
    bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.015, 0.015, 0.02, 1)
bpy.context.scene.world = w

center = Vector((0.004, 0.008, -0.007))
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d)
cam.location = center + Vector((0.16, -0.20, 0.10)); bpy.context.collection.objects.link(cam)
tgt = bpy.data.objects.new("CamTgt", None); tgt.location = tumor
bpy.context.collection.objects.link(tgt)
cn = cam.constraints.new("TRACK_TO"); cn.target = tgt; cn.track_axis = "TRACK_NEGATIVE_Z"; cn.up_axis = "UP_Y"
cam_d.lens = 45
bpy.context.scene.camera = cam

sc = bpy.context.scene
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: continue
try: sc.eevee.taa_render_samples = 24
except Exception: pass
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT_PNG

os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print(f"[base] tumor xyz={tuple(round(v,4) for v in tumor)}  saved blend", flush=True)
bpy.ops.render.render(write_still=True)
print(f"[base] rendered {OUT_PNG}", flush=True)
