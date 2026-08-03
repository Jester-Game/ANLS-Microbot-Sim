"""CLOSE-UP v2 — the microbot SWIMS + CORKSCREWS (real physics), circulating cells drift past.

Physics grounded (constants.py):
  FREQ = 25 Hz driving field -> helix spins about its long axis at 25 rev/s.
  V_PROP_WALL = 95.4 um/s -> advances V_PROP/FREQ = 3.8 um per revolution (exact corkscrew pitch).
  Long axis aligns with the centerline TANGENT (swim direction). Both motions locked by physics.

Split-by-scene (Sid's call): the ARTERY flow shows CIRCULATING cells only -> RBC (real biconcave),
lymphocyte (real, the circulating WBC we own), platelet (real). Tissue immune cells (NK, macrophage,
dendritic, T-CAR) are reserved for the TUMOR scene where they belong. Neutrophil (dominant circulating
WBC) has NO real model locally -> NOT fabricated; lymphocyte stands in until one is sourced.

Honest time note: bot spin (25 Hz) and cell drift differ by ~100x in real time. The bot moves at TRUE
physics; the flow field is slowed by FLOW_SLOWDOWN so both read in one shot. Factor is logged + captioned.

Args after --: <n_frames> <out_prefix.mp4> [still]
"""
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix, Quaternion

sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild")
from constants import FREQ, OMEGA, V_PROP_WALL_FULL, BOT_PITCH  # real sim physics

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["200", "closeup_v2.mp4"]
NF = int(a[0]); OUTNAME = a[1]; STILL = len(a) > 2 and a[2] == "still"
REPO = "/Users/sid/Downloads/ANLS_Rebuild"
LIB = REPO + "/blender_demo/ASSET_LIBRARY"
RBCOBJ = "/Users/sid/Downloads/ANLS_Models/07_RBC/model_0.obj"
SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
CSV = REPO + "/centerline_blender_FULL.csv"
SCR = "/private/tmp/claude-501/-Users-sid-Downloads-ANLS-Rebuild/11169965-5368-43be-8318-4c7ce468e197/scratchpad"
CELLPREF = SCR + "/cells_local"

# --- animation clock -------------------------------------------------------
REVS = 2.5                          # visible corkscrew revolutions over the clip
DT_BOT = REVS / (FREQ * (NF - 1))   # sim seconds per frame for the bot (true 25 Hz)
FLOW_SLOWDOWN = 100.0               # flow field shown this-many-x slower than the bot (labeled)
V_PROP = V_PROP_WALL_FULL           # 95.4 um/s

bpy.ops.wm.read_factory_settings(use_empty=True)

# --- centerline (for the swim-direction tangent T = N x B) ------------------
cl = np.genfromtxt(CSV, delimiter=",", names=True)
CLs = np.asarray(cl["s"]); CX, CY, CZ = np.asarray(cl["x"]), np.asarray(cl["y"]), np.asarray(cl["z"])
NX, NY, NZ = np.asarray(cl["nx"]), np.asarray(cl["ny"]), np.asarray(cl["nz"])
BX, BY, BZ = np.asarray(cl["bx"]), np.asarray(cl["by"]), np.asarray(cl["bz"])

def tangent_at(pt):
    """Nearest centerline sample -> tangent T = normal x binormal (unit)."""
    d = (CX - pt.x) ** 2 + (CY - pt.y) ** 2 + (CZ - pt.z) ** 2
    i = int(np.argmin(d))
    Nv = Vector((NX[i], NY[i], NZ[i])); Bv = Vector((BX[i], BY[i], BZ[i]))
    T = Nv.cross(Bv)
    return T.normalized() if T.length > 0 else Vector((0, 0, 1))

# --- instance-source builders ----------------------------------------------
def unit_mesh_from_obj(path, target, name, rgba, emit=0.0):
    bpy.ops.wm.obj_import(filepath=path)
    ms = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.data.transform(Matrix.Scale(target / (max(ob.dimensions) or 1), 4)); ob.data.update()
    m = bpy.data.materials.new(name + "M"); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba; b.inputs["Roughness"].default_value = 0.35
    if emit > 0: b.inputs["Emission Color"].default_value = rgba; b.inputs["Emission Strength"].default_value = emit
    ob.data.materials.clear(); ob.data.materials.append(m)
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    ob.location = (1, 1, 1); ob.hide_render = ob.hide_viewport = False
    return ob

def mesh_from_blend(path, target, name, rgba, emit=0.0):
    with bpy.data.libraries.load(path, link=False) as (s, d): d.objects = list(s.objects)
    objs = [o for o in d.objects if o]
    for o in objs: bpy.context.scene.collection.objects.link(o)
    ms = [o for o in objs if o.type == "MESH"]
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    ob.hide_render = ob.hide_viewport = False
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.data.transform(Matrix.Scale(target / (max(ob.dimensions) or 1), 4)); ob.data.update()
    m = bpy.data.materials.new(name + "M"); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba; b.inputs["Roughness"].default_value = 0.4
    if emit > 0: b.inputs["Emission Color"].default_value = rgba; b.inputs["Emission Strength"].default_value = emit
    ob.data.materials.clear(); ob.data.materials.append(m); ob.location = (1, 1, 1)
    return ob

# accurate sizes; platelet/WBC given a faint emission so they read among the red RBC crowd
rbc_src = unit_mesh_from_obj(RBCOBJ, 8e-6, "RBCsrc", (0.75, 0.12, 0.10, 1))
wbc_src = mesh_from_blend(LIB + "/lymphocyte.blend", 12e-6, "WBCsrc", (0.90, 0.92, 0.99, 1), emit=1.2)  # real lymphocyte
plt_src = mesh_from_blend(LIB + "/platelet.blend", 3e-6, "PLTsrc", (1.0, 0.72, 0.12, 1), emit=3.2)  # distinct amber so 3um platelets read vs red RBC

# --- real microbot, animated (swim + corkscrew) ----------------------------
with bpy.data.libraries.load(SRC, link=False) as (s, d): d.objects = ["Microbot_Asy"]
mb = [o for o in d.objects if o][0]; mb.name = "Microbot"; bpy.context.scene.collection.objects.link(mb)
for o in bpy.context.selected_objects: o.select_set(False)
mb.select_set(True); bpy.context.view_layer.objects.active = mb
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mb.data.transform(Matrix.Scale(38e-6 / (max(mb.dimensions) or 1), 4)); mb.data.update()  # hero, mild exaggeration
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")   # center geometry so spin is about the body axis
mbm = bpy.data.materials.new("MBM"); mbm.use_nodes = True; b = mbm.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.58, 0.66, 0.82, 1); b.inputs["Metallic"].default_value = 0.72; b.inputs["Roughness"].default_value = 0.32
b.inputs["Emission Color"].default_value = (0.25, 0.85, 1, 1); b.inputs["Emission Strength"].default_value = 2.2  # lower bloom so helix threads read crisply
mb.data.materials.clear(); mb.data.materials.append(mbm)
mb.hide_render = mb.hide_viewport = False
mb.rotation_mode = "QUATERNION"

# local long axis of the helix = argmax of local bounding-box dimensions
dims = mb.dimensions; long_i = int(np.argmax([dims.x, dims.y, dims.z]))
LOCAL_LONG = Vector([(1 if k == long_i else 0) for k in range(3)])

# --- cell advection data (real Poiseuille+pulsatile field) -----------------
meta = json.load(open(CELLPREF + "_meta.json")); N = meta["n_cells"]; F = meta["n_frames"]
xyz = np.fromfile(CELLPREF + "_xyz.f32", dtype=np.float32).reshape(F, N, 3)
ct = np.fromfile(CELLPREF + "_type.i8", dtype=np.int8)
isR, isW, isP = ct == 0, ct == 1, ct == 2

# frame the shot on the local cell bubble; place the hero just in front of the crowd
region_c = Vector(tuple(xyz[F // 2].mean(axis=0)))
T0 = tangent_at(region_c)                                   # swim direction here
bot_start = region_c + Vector((1.6e-5, -2.2e-5, 1.1e-5))    # toward camera, in front of cells
# cell playback: slower than bot by FLOW_SLOWDOWN so drift is legible next to the 25 Hz spin
cell_span = max(1, int((F - 1) / FLOW_SLOWDOWN * (NF / 60.0)))   # small slice of the cell sim
cell_sel = np.clip(np.linspace(0, cell_span, NF).astype(int), 0, F - 1)

def gn_instance(name, src):
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ng = bpy.data.node_groups.new(name + "GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); oi = ng.nodes.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = src
    if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
    ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"]); ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
    ob.modifiers.new(name + "GN", "NODES").node_group = ng
    return me

rbc_m = gn_instance("RBCpts", rbc_src); wbc_m = gn_instance("WBCpts", wbc_src); plt_m = gn_instance("PLTpts", plt_src)

def setpts(mesh, pos):
    mesh.clear_geometry(); mesh.vertices.add(len(pos)); mesh.vertices.foreach_set("co", pos.reshape(-1)); mesh.update_tag()

def upd(scene, depsgraph=None):
    f = max(0, min(scene.frame_current - 1, NF - 1))
    fr = xyz[int(cell_sel[f])]
    setpts(rbc_m, fr[isR]); setpts(wbc_m, fr[isW]); setpts(plt_m, fr[isP])
    # bot: swim forward along T0 at true V_PROP, spin about its long axis at true 25 Hz
    t = f * DT_BOT
    mb.location = bot_start + T0 * (V_PROP * t)
    base = LOCAL_LONG.rotation_difference(T0)               # align helix long axis -> swim direction
    spin = Quaternion(T0, OMEGA * t)                        # corkscrew about that axis, 25 Hz
    mb.rotation_quaternion = spin @ base
    print(f"[cu2] frame {f}: {isR.sum()}R/{isW.sum()}W/{isP.sum()}P  bot spin={math.degrees(OMEGA*t)%360:.0f}deg adv={V_PROP*t*1e6:.2f}um", flush=True)

bpy.app.handlers.frame_change_pre.append(upd)

# --- lights, world, camera --------------------------------------------------
for rot, e in (((0.6, 0.2, 0.3), 4.0), ((-0.5, -0.4, 1.2), 2.5), ((0, 1.0, 0.4), 2.2)):
    l = bpy.data.lights.new("Sun", "SUN"); l.energy = e; o = bpy.data.objects.new("Sun", l); o.rotation_euler = rot; bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.03, 1); bpy.context.scene.world = w
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); bpy.context.collection.objects.link(cam)
cam.data.clip_start = 1e-7; cam.data.clip_end = 1.0; cam.data.lens = 45
cam.location = bot_start + Vector((5.0e-5, -6.5e-5, 3.2e-5))
tg = bpy.data.objects.new("T", None); tg.location = bot_start; bpy.context.collection.objects.link(tg)
cn = cam.constraints.new("TRACK_TO"); cn.target = tg; cn.track_axis = "TRACK_NEGATIVE_Z"; cn.up_axis = "UP_Y"
bpy.context.scene.camera = cam

sc = bpy.context.scene
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = e; break
    except TypeError: continue
sc.eevee.taa_render_samples = 24 if STILL else 16
sc.frame_start = 1; sc.frame_end = NF; sc.render.fps = 30
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
print(f"[cu2] {N} cells ({isR.sum()}R/{isW.sum()}W/{isP.sum()}P), {NF} frames, {REVS} bot revs @ {FREQ}Hz, "
      f"flow slowed {FLOW_SLOWDOWN}x, cell_span={cell_span}, long_axis={long_i}", flush=True)
OUT = REPO + "/blender_demo/output/" + OUTNAME
if STILL:
    sc.render.image_settings.file_format = "PNG"; sc.frame_set(int(NF * 0.7))   # 0.7 -> bot mid-swim, some spin accrued
    sc.render.filepath = OUT[:-4] + "_still.png"; bpy.ops.render.render(write_still=True)
    print(f"[cu2] STILL -> {OUT[:-4]}_still.png", flush=True)
else:
    seqdir = OUT[:-4] + "_frames"; os.makedirs(seqdir, exist_ok=True)
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = seqdir + "/f_"
    bpy.ops.render.render(animation=True); print(f"[cu2] DONE seq -> {seqdir}", flush=True)
