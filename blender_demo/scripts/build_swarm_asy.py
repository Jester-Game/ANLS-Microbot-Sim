"""Fresh view scene with the REAL Microbot_Asy (128k faces) instanced at ACCURATE physical
size on the swarm points. No ugly LOD, no exaggerated scale. Saves a new file + a close-up
proof of one real bot. Read-only on sources.
"""
import bpy, numpy as np
from mathutils import Vector, Matrix

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
BASE = REPO + "/blender_demo/scenes/anls_base_scene.blend"
SRC  = "/Users/sid/Downloads/ANLS_no_trace.blend"
CSV  = REPO + "/centerline_blender_FULL.csv"
OUT  = REPO + "/blender_demo/scenes/anls_swarm_asy.blend"
PROOF = REPO + "/blender_demo/output/asy_closeup.png"
N = 5000

bpy.ops.wm.open_mainfile(filepath=BASE)

# append the REAL microbot at its real size
with bpy.data.libraries.load(SRC, link=False) as (s, d):
    d.objects = ["Microbot_Asy"]
asy = [o for o in d.objects if o][0]
bpy.context.scene.collection.objects.link(asy)
asy.name = "Microbot_ASY"; asy.hide_render = False; asy.hide_viewport = False
asy.location = (1, 1, 1)                     # park the lone source far away (a 26um speck, invisible)
print(f"[asy] real bot dims={tuple(f'{x*1e6:.1f}um' for x in asy.dimensions)} faces={len(asy.data.polygons)}", flush=True)

# swarm points inside the vessel
cl = np.genfromtxt(CSV, delimiter=",", names=True)
s = np.asarray(cl["s"]); band = np.where((s > 0.004) & (s < 0.16))[0]
np.random.seed(3); sel = band[np.random.randint(0, len(band), N)]
P = np.stack([cl["x"][sel], cl["y"][sel], cl["z"][sel]], axis=1)
r = np.asarray(cl["r"])[sel]; ang = np.random.uniform(0, 2*np.pi, N); frac = np.sqrt(np.random.uniform(0, 1, N))
Nv = np.stack([cl["nx"][sel], cl["ny"][sel], cl["nz"][sel]], axis=1)
Bv = np.stack([cl["bx"][sel], cl["by"][sel], cl["bz"][sel]], axis=1)
pts = P + (r*frac)[:, None]*(np.cos(ang)[:, None]*Nv + np.sin(ang)[:, None]*Bv)
me = bpy.data.meshes.new("Swarm"); me.from_pydata([tuple(p) for p in pts], [], [])
sw = bpy.data.objects.new("Swarm", me); bpy.context.collection.objects.link(sw)

# Geometry Nodes: instance the real bot at Scale=1 (accurate size), random rotation for life
ng = bpy.data.node_groups.new("SwarmGN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gin = ng.nodes.new("NodeGroupInput"); gout = ng.nodes.new("NodeGroupOutput")
iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = asy
if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
ng.links.new(gin.outputs["Geometry"], iop.inputs["Points"])
ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
try:
    rnd = ng.nodes.new("FunctionNodeRandomValue"); rnd.data_type = "FLOAT_VECTOR"
    for so in rnd.inputs:
        if so.name == "Max" and hasattr(so, "default_value") and len(so.default_value) == 3:
            so.default_value = (6.283, 6.283, 6.283)
    ng.links.new(rnd.outputs["Value"], iop.inputs["Rotation"])
except Exception as e:
    print("[asy] rotation skipped:", e, flush=True)
ng.links.new(iop.outputs["Instances"], gout.inputs["Geometry"])
sw.modifiers.new("SwarmGN", "NODES").node_group = ng

# default camera framing the tumor vessel section; clip fixed for micro-scale; Material viewport
i = int(np.argmin(np.abs(s - 0.05))); tumor = Vector((float(cl["x"][i]), float(cl["y"][i]), float(cl["z"][i])))
nrm = Vector((float(cl["nx"][i]), float(cl["ny"][i]), float(cl["nz"][i]))).normalized()
cam = bpy.context.scene.camera
cam.data.clip_start = 1e-6; cam.data.clip_end = 100.0
cam.location = tumor + nrm*0.02 + Vector((0.01, 0.0, 0.008)); cam.data.lens = 50
for c in cam.constraints:
    if c.type == "TRACK_TO" and c.target: c.target.location = tumor
for wsp in bpy.data.workspaces:
    for scr in wsp.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D":
                        sp.clip_start = 1e-6; sp.clip_end = 100.0; sp.shading.type = "MATERIAL"
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"[asy] saved {OUT} with {N} real bots (accurate size)", flush=True)

# CLOSE-UP proof of ONE real bot (camera ~80um away)
b0 = pts[i if i < N else 0]                  # a bot near the tumor
bpt = Vector((float(b0[0]), float(b0[1]), float(b0[2])))
cam.location = bpt + nrm*8e-5 + Vector((3e-5, 0, 2e-5)); cam.data.lens = 45
for c in cam.constraints:
    if c.type == "TRACK_TO" and c.target: c.target.location = bpt
sc = bpy.context.scene
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = e; break
    except TypeError: continue
sc.eevee.taa_render_samples = 32
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.filepath = PROOF
bpy.ops.render.render(write_still=True)
print(f"[asy] closeup proof -> {PROOF}", flush=True)
