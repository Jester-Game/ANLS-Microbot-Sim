"""CLOSE-UP LIVE scene (GUI-navigable): real blood at TRUE density, artery wall visible,
microbot CORKSCREWS (real 25 Hz) as it swims. Cells packed at real 5.85um spacing inside a
small bubble (real blood is a dense jam, not scattered dots). Bot animation is BAKED to keyframes
so it just plays in the GUI (press Space); no script needs to run. Cells are a static packed field
(bot displaces a clearance tube). Saves a .blend to open and fly a camera around.

Physics (constants.py): FREQ=25Hz spin about the helix long axis; V_PROP_WALL_FULL=95.4um/s ->
3.8um advance per revolution; long axis aligns with the centerline tangent (swim direction).
Density: 45% hematocrit -> 200 um^3/RBC -> 5.85um spacing (Wolfram-verified).

Usage: build_closeup_live.py <out.blend> [n_frames]
"""
import bpy, sys, json, math, numpy as np
from mathutils import Vector, Matrix, Quaternion

sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild")
sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/scripts")
from constants import FREQ, OMEGA, V_PROP_WALL_FULL
from bot_geometry import nose_dir, describe   # TRUE nose axis measured from the mesh points

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["closeup_live.blend", "240"]
OUTBLEND = a[0]; NF = int(a[1]) if len(a) > 1 else 240
REPO = "/Users/sid/Downloads/ANLS_Rebuild"
LIB = REPO + "/blender_demo/ASSET_LIBRARY"
LODB = LIB + "/ulnar_artery_LOD.blend"
RBCOBJ = "/Users/sid/Downloads/ANLS_Models/07_RBC/model_0.obj"
SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
CSV = REPO + "/centerline_blender_FULL.csv"

# --- density + motion params ----------------------------------------------
SPACING = 5.85e-6                # real RBC center spacing (m) at 45% Hct
BOX = (100e-6, 100e-6, 130e-6)   # bubble (N, B, T-along-flow) -> ~ (100/5.85)^2*(130/5.85) ~ 6500 sites
REVS = 4.0                       # visible corkscrew revolutions across the clip (smooth: ~6 deg/frame)
DT = REVS / (FREQ * (NF - 1))    # sim seconds per frame (true 25 Hz)
V_PROP = V_PROP_WALL_FULL
RATIO = np.array([714.0, 1.0, 36.0]); RATIO /= RATIO.sum()   # RBC:WBC:PLT

bpy.ops.wm.read_factory_settings(use_empty=True)
rng = np.random.default_rng(42)

# --- centerline frame at a tumor-zone location -----------------------------
cl = np.genfromtxt(CSV, delimiter=",", names=True)
CLs = np.asarray(cl["s"])
def C(k): return np.asarray(cl[k])
s_mid = 0.052                                    # inside the tumor band (gates 47.8..76.8mm)
i = int(np.argmin(np.abs(CLs - s_mid)))
Cc = Vector((C("x")[i], C("y")[i], C("z")[i]))
R = float(C("r")[i])
Nv = Vector((C("nx")[i], C("ny")[i], C("nz")[i])).normalized()
Bv = Vector((C("bx")[i], C("by")[i], C("bz")[i])).normalized()
Tv = Nv.cross(Bv).normalized()                   # tangent = swim/flow direction
print(f"[live] s={s_mid*1e3:.1f}mm  vessel R={R*1e6:.0f}um  frame set", flush=True)

# bubble center: near the wall (bot is wall-pinned), offset along +N by 0.55R
bubble_c = Cc + Nv * (0.55 * R)

# --- artery wall (LOD) ------------------------------------------------------
with bpy.data.libraries.load(LODB, link=False) as (s, d):
    d.meshes = [m for m in s.meshes]
lodmesh = [m for m in d.meshes if m][0]
art = bpy.data.objects.new("Artery", lodmesh); bpy.context.collection.objects.link(art)
am = bpy.data.materials.new("ArteryWall"); am.use_nodes = True; ab = am.node_tree.nodes.get("Principled BSDF")
ab.inputs["Base Color"].default_value = (0.42, 0.05, 0.05, 1); ab.inputs["Roughness"].default_value = 0.55
ab.inputs["Subsurface Weight"].default_value = 0.2 if "Subsurface Weight" in ab.inputs else 0.0
art.data.materials.clear(); art.data.materials.append(am)

# --- instance-source meshes -------------------------------------------------
def load_join(path_or_obj, target, name, rgba, is_obj=False, decimate=None, emit=0.0, metal=0.0, rough=0.4):
    if is_obj:
        bpy.ops.wm.obj_import(filepath=path_or_obj)
        objs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    else:
        with bpy.data.libraries.load(path_or_obj, link=False) as (s, d): d.objects = list(s.objects)
        objs = [o for o in d.objects if o]
        for o in objs: bpy.context.scene.collection.objects.link(o)
        objs = [o for o in objs if o.type == "MESH"]
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if decimate:
        m = ob.modifiers.new("dec", "DECIMATE"); m.ratio = decimate
        bpy.ops.object.modifier_apply(modifier="dec")
    ob.data.transform(Matrix.Scale(target / (max(ob.dimensions) or 1), 4)); ob.data.update()
    mat = bpy.data.materials.new(name + "M"); mat.use_nodes = True; b = mat.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit > 0: b.inputs["Emission Color"].default_value = rgba; b.inputs["Emission Strength"].default_value = emit
    ob.data.materials.clear(); ob.data.materials.append(mat)
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    ob.location = (2, 2, 2); ob.hide_render = ob.hide_viewport = False    # park sources out of view
    return ob

rbc_src = load_join(RBCOBJ, 8e-6, "RBCsrc", (0.72, 0.11, 0.09, 1), is_obj=True, decimate=0.12)  # ~1.9k faces for a packed crowd (LOD)
wbc_src = load_join(LIB + "/lymphocyte.blend", 12e-6, "WBCsrc", (0.90, 0.92, 0.99, 1), emit=0.6)
plt_src = load_join(LIB + "/platelet.blend", 3e-6, "PLTsrc", (1.0, 0.72, 0.12, 1), emit=1.0)

# --- bot path (swim along tangent, near wall), baked keyframes --------------
with bpy.data.libraries.load(SRC, link=False) as (s, d): d.objects = ["Microbot_Asy"]
mb = [o for o in d.objects if o][0]; mb.name = "Microbot"; bpy.context.collection.objects.link(mb)
for o in bpy.context.selected_objects: o.select_set(False)
mb.select_set(True); bpy.context.view_layer.objects.active = mb
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mb.data.transform(Matrix.Scale(30e-6 / (max(mb.dimensions) or 1), 4)); mb.data.update()  # ~30um hero
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
mm = bpy.data.materials.new("MBM"); mm.use_nodes = True; b = mm.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.60, 0.67, 0.82, 1); b.inputs["Metallic"].default_value = 0.75; b.inputs["Roughness"].default_value = 0.30
b.inputs["Emission Color"].default_value = (0.25, 0.85, 1, 1); b.inputs["Emission Strength"].default_value = 1.6
mb.data.materials.clear(); mb.data.materials.append(mm)
mb.rotation_mode = "QUATERNION"
LOCAL_LONG = nose_dir(mb)                 # tail->nose from the actual mesh: the NOSE leads (drill-first)
print(f"[live] bot geometry: {describe(mb)}", flush=True)
bot_start = bubble_c - Tv * (BOX[2] * 0.32)      # start a third back so it swims across the bubble
def bot_state(f):
    t = f * DT
    loc = bot_start + Tv * (V_PROP * t)
    base = LOCAL_LONG.rotation_difference(Tv)
    spin = Quaternion(Tv, OMEGA * t)
    return loc, spin @ base
# bake keyframes (linear interpolation -> constant-rate corkscrew)
try: bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
except Exception: pass
for f in range(NF):
    loc, quat = bot_state(f)
    mb.location = loc; mb.rotation_quaternion = quat
    mb.keyframe_insert("location", frame=f + 1)
    mb.keyframe_insert("rotation_quaternion", frame=f + 1)

# --- pack cells at TRUE density in the bubble, carve the bot's clearance tube -
def grid_sites(box, spacing, center, jitter=0.30):
    ns = [max(1, int(box[k] / spacing)) for k in range(3)]
    gx = (np.arange(ns[0]) - (ns[0]-1)/2) * spacing
    gy = (np.arange(ns[1]) - (ns[1]-1)/2) * spacing
    gz = (np.arange(ns[2]) - (ns[2]-1)/2) * spacing
    P = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1).reshape(-1, 3)
    P += rng.uniform(-jitter, jitter, P.shape) * spacing            # jitter off the lattice
    # local (N,B,T) -> world
    M = np.stack([np.array(Nv), np.array(Bv), np.array(Tv)], axis=1)  # 3x3 columns
    W = P @ M.T + np.array(center)
    return W
sites = grid_sites(BOX, SPACING, bubble_c)                          # world positions (m)
# clearance tube: drop cells within TUBE of the bot's swept segment
p0 = np.array(bot_start); p1 = np.array(bot_state(NF - 1)[0]); axis = p1 - p0; L2 = axis @ axis
# CUTAWAY: keep a thick wall of true-density blood BEHIND the bot (+Bv), clear the front so a broadside
# camera sees the corkscrew against the blood wall. Real density is preserved in the retained half.
Bv_np = np.array(Bv)
proj_b = (sites - np.array(bubble_c)) @ Bv_np
sites = sites[proj_b > 4e-6]                       # remove the front half -> open viewing corridor
# small tube so the bot never clips wall cells
d = sites - p0; tproj = np.clip((d @ axis) / (L2 + 1e-30), 0, 1)[:, None]
perp = d - tproj * axis; dist = np.linalg.norm(perp, axis=1)
sites = sites[dist > 9e-6]
# assign types by ratio
ci = rng.choice(3, size=len(sites), p=RATIO)
def make_points(name, pts):
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.from_pydata([tuple(p) for p in pts], [], [])
    ng = bpy.data.node_groups.new(name + "GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); oi = ng.nodes.new("GeometryNodeObjectInfo")
    src = {"RBC": rbc_src, "WBC": wbc_src, "PLT": plt_src}[name[:3]]; oi.inputs["Object"].default_value = src
    if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
    # random per-instance rotation so cells aren't all aligned
    rot = ng.nodes.new("FunctionNodeRandomValue"); rot.data_type = "FLOAT_VECTOR"
    rot.inputs["Min"].default_value = (0, 0, 0); rot.inputs["Max"].default_value = (6.283, 6.283, 6.283)
    ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"]); ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(rot.outputs["Value"], iop.inputs["Rotation"])
    ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
    ob.modifiers.new(name + "GN", "NODES").node_group = ng
    return ob
make_points("RBCcloud", sites[ci == 0]); make_points("WBCcloud", sites[ci == 1]); make_points("PLTcloud", sites[ci == 2])
nR, nW, nP = int((ci == 0).sum()), int((ci == 1).sum()), int((ci == 2).sum())
print(f"[live] packed {len(sites)} cells at {SPACING*1e6:.2f}um spacing: {nR}R/{nW}W/{nP}P "
      f"(box {BOX[0]*1e6:.0f}x{BOX[1]*1e6:.0f}x{BOX[2]*1e6:.0f}um -> density {len(sites)/(np.prod(BOX)*1e18)*1e9:.2e}/mm^3, real 5e6)", flush=True)

# --- lights, world, camera --------------------------------------------------
for rot, e in (((0.6, 0.2, 0.3), 5.0), ((-0.5, -0.4, 1.2), 3.0), ((0, 1.0, 0.4), 2.5)):
    l = bpy.data.lights.new("Sun", "SUN"); l.energy = e; o = bpy.data.objects.new("Sun", l); o.rotation_euler = rot; bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.02, 0.03, 1); bpy.context.scene.world = w
cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd); bpy.context.collection.objects.link(cam)
cam.data.clip_start = 1e-7; cam.data.clip_end = 1.0; cam.data.lens = 50
mid = Vector(bot_state(NF // 2)[0])
cam.location = mid - Bv * (9.0e-5) + Nv * (1.2e-5) - Tv * (1.5e-5)   # BROADSIDE: looks at the bot profile against the blood wall
cn = cam.constraints.new("TRACK_TO"); cn.target = mb; cn.track_axis = "TRACK_NEGATIVE_Z"; cn.up_axis = "UP_Y"   # track the corkscrewing bot
bpy.context.scene.camera = cam

sc = bpy.context.scene
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = e; break
    except TypeError: continue
sc.frame_start = 1; sc.frame_end = NF; sc.render.fps = 30
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
# viewport: set clip + camera view + shading in the first 3D area so it opens ready to fly
for scr in bpy.data.screens:
    for ar in scr.areas:
        if ar.type == "VIEW_3D":
            for sp in ar.spaces:
                if sp.type == "VIEW_3D":
                    sp.clip_start = 1e-7; sp.clip_end = 1.0
                    sp.shading.type = "RENDERED"
                    sp.region_3d.view_perspective = "CAMERA"
OUT = REPO + "/blender_demo/scenes/" + OUTBLEND
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"[live] SAVED {OUT}  ({REVS} revs @ {FREQ}Hz, {NF} frames) -> open + press Space", flush=True)
