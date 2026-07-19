"""MARGINATION VIEW — the physically-correct blood layering, visible in one shot.
Idealized arteriole longitudinal slab (flow=x, radial=y, walls at y=+/-R): RBCs fill the core,
a cell-free layer forms at each wall, platelets & WBCs marginate into it, and the microbot
corkscrews in the near-wall margin where it actually swims (wall-stick). True 5.85um density.

Refs: Aarts 1988, Eckstein 1988, Firrell&Lipowsky 1989, Fedosov&Gompper 2014.
Args after --: <out.blend> [still]
"""
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild")
sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/scripts")
from constants import FREQ, OMEGA, V_PROP_WALL_FULL
from bot_geometry import nose_dir, describe   # TRUE nose axis measured from the mesh points

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["marg_view.blend", "still"]
OUTB = a[0]; STILL = (len(a) > 1 and a[1] == "still")
REPO = "/Users/sid/Downloads/ANLS_Rebuild"; LIB = REPO + "/blender_demo/ASSET_LIBRARY"
RBCOBJ = "/Users/sid/Downloads/ANLS_Models/07_RBC/model_0.obj"; SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
R = 45e-6; LEN = 150e-6; DEPTH = 15e-6; SP = 5.85e-6      # arteriole radius, slab dims (thin -> radial layering reads), RBC spacing
NF = 200; REVS = 4.0; DT = REVS / (FREQ * (NF - 1))
rng = np.random.default_rng(3)

bpy.ops.wm.read_factory_settings(use_empty=True)

def load(path, target, name, rgba, is_obj=False, decimate=None, emit=0.0, metal=0.0, rough=0.4):
    if is_obj:
        bpy.ops.wm.obj_import(filepath=path); objs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    else:
        with bpy.data.libraries.load(path, link=False) as (s, d): d.objects = list(s.objects)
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
        m = ob.modifiers.new("d", "DECIMATE"); m.ratio = decimate; bpy.ops.object.modifier_apply(modifier="d")
    ob.data.transform(Matrix.Scale(target / (max(ob.dimensions) or 1), 4)); ob.data.update()
    mat = bpy.data.materials.new(name + "M"); mat.use_nodes = True; b = mat.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit > 0: b.inputs["Emission Color"].default_value = rgba; b.inputs["Emission Strength"].default_value = emit
    ob.data.materials.clear(); ob.data.materials.append(mat)
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    ob.location = (1, 1, 1); ob.hide_render = ob.hide_viewport = False
    return ob

rbc = load(RBCOBJ, 8e-6, "RBCsrc", (0.72, 0.11, 0.09, 1), is_obj=True, decimate=0.12)
wbc = load(LIB + "/lymphocyte.blend", 12e-6, "WBCsrc", (0.93, 0.94, 0.99, 1), emit=0.7)
plt = load(LIB + "/platelet.blend", 4e-6, "PLTsrc", (1.0, 0.88, 0.18, 1), emit=4.5)  # distinct gold so platelets pop vs red RBC / white WBC

# microbot in the near-wall margin (top wall), corkscrewing along +x
with bpy.data.libraries.load(SRC, link=False) as (s, d): d.objects = ["Microbot_Asy"]
mb = [o for o in d.objects if o][0]; mb.name = "Microbot"; bpy.context.scene.collection.objects.link(mb)
for o in bpy.context.selected_objects: o.select_set(False)
mb.select_set(True); bpy.context.view_layer.objects.active = mb
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mb.data.transform(Matrix.Scale(26e-6 / (max(mb.dimensions) or 1), 4)); mb.data.update()
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
m = bpy.data.materials.new("MBM"); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.60, 0.67, 0.82, 1); b.inputs["Metallic"].default_value = 0.72; b.inputs["Roughness"].default_value = 0.3
b.inputs["Emission Color"].default_value = (0.25, 0.85, 1, 1); b.inputs["Emission Strength"].default_value = 2.0
mb.data.materials.clear(); mb.data.materials.append(m); mb.rotation_mode = "QUATERNION"
NOSE = nose_dir(mb)                       # tail->nose, measured from the actual mesh (nose = pointy end)
print(f"[marg] bot geometry: {describe(mb)}", flush=True)
FLOW = Vector((1, 0, 0)); wall_y = 0.84 * R
bot_x0 = -0.32 * LEN
def bot_state(f):
    t = f * DT; loc = Vector((bot_x0 + V_PROP_WALL_FULL * t, wall_y, 0.0))
    return loc, Quaternion(FLOW, OMEGA * t) @ NOSE.rotation_difference(FLOW)   # NOSE leads (drill-first)
try: bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
except Exception: pass
for f in range(NF):
    loc, q = bot_state(f); mb.location = loc; mb.rotation_quaternion = q
    mb.keyframe_insert("location", frame=f + 1); mb.keyframe_insert("rotation_quaternion", frame=f + 1)

# pack the slab at true density; type by MARGINATION vs radial fraction rf=|y|/R
nx, ny, nz = int(LEN / SP), int(2 * R / SP), int(DEPTH / SP)
gx = (np.arange(nx) - (nx - 1) / 2) * SP; gy = (np.arange(ny) - (ny - 1) / 2) * SP; gz = (np.arange(nz) - (nz - 1) / 2) * SP
P = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1).reshape(-1, 3) + rng.uniform(-0.3, 0.3, (nx * ny * nz, 3)) * SP
# carve a clearance tube around the bot's near-wall path so it isn't buried
axis = np.array([1.0, 0, 0]); p0 = np.array([bot_x0, wall_y, 0.0])
d = P - p0; tp = np.clip((d @ axis) / (LEN + 1e-9), 0, 1)[:, None]; dist = np.linalg.norm(d - tp * (axis * LEN), axis=1)
P = P[dist > 9e-6]
rf = np.abs(P[:, 1]) / R                                          # radial fraction (0 center, 1 wall)
# per-cell type weights: near wall -> RBC depleted ~30%, WBC+PLT strongly enriched
u = rng.uniform(0, 1, len(P)); ct = np.zeros(len(P), dtype=int)   # default RBC(0)
wallness = np.clip((rf - 0.80) / 0.20, 0, 1)                      # 0 in core, 1 at wall
p_plt = 0.02 + 0.42 * wallness                                    # platelets rise sharply at wall
p_wbc = 0.002 + 0.10 * wallness                                   # WBC rise at wall
p_rbc_drop = 0.30 * wallness                                      # RBC partly cleared at wall (not empty)
keep_rbc = rng.uniform(0, 1, len(P)) > p_rbc_drop                 # some near-wall RBC removed
ct[(u < p_plt)] = 2                                               # platelet
ct[(u >= p_plt) & (u < p_plt + p_wbc)] = 1                        # WBC
core_rbc = (u >= p_plt + p_wbc)
P = P[core_rbc | ~core_rbc]                                       # keep all; drop cleared RBC below
mask_drop = core_rbc & ~keep_rbc                                  # cleared near-wall RBC
P = P[~mask_drop]; ct = ct[~mask_drop]

def cloud(name, pts, src):
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.from_pydata([tuple(p) for p in pts], [], [])
    ng = bpy.data.node_groups.new(name + "GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
    if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
    rot = ng.nodes.new("FunctionNodeRandomValue"); rot.data_type = "FLOAT_VECTOR"
    rot.inputs["Min"].default_value = (0, 0, 0); rot.inputs["Max"].default_value = (6.283, 6.283, 6.283)
    ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"]); ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(rot.outputs["Value"], iop.inputs["Rotation"]); ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
    ob.modifiers.new("gn", "NODES").node_group = ng
cloud("RBCc", P[ct == 0], rbc); cloud("WBCc", P[ct == 1], wbc); cloud("PLTc", P[ct == 2], plt)
nR, nW, nP = int((ct == 0).sum()), int((ct == 1).sum()), int((ct == 2).sum())
rf_final = np.abs(P[:, 1]) / R; wall = rf_final > 0.9; core = rf_final < 0.6
ws = 100 * np.mean(ct[wall] == 2) if wall.any() else 0.0
print(f"[marg] {len(P)} cells: {nR}R/{nW}W/{nP}P | wall-shell(rf>0.9) plt-share {ws:.0f}% "
      f"vs core RBC-share {100*np.mean(ct[core]==0) if core.any() else 0:.0f}%", flush=True)

# faint translucent wall planes at y=+/-R for context
for yy in (R, -R):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, yy, 0)); pl = bpy.context.active_object
    pl.scale = (LEN, DEPTH, 1); pl.rotation_euler = (math.pi / 2, 0, 0); pl.name = "wall"
    wm = bpy.data.materials.new("wallM"); wm.use_nodes = True; wb = wm.node_tree.nodes.get("Principled BSDF")
    wb.inputs["Base Color"].default_value = (0.5, 0.12, 0.12, 1); wb.inputs["Roughness"].default_value = 0.6
    try: wb.inputs["Alpha"].default_value = 0.18; wm.blend_method = "BLEND"
    except Exception: pass
    pl.data.materials.append(wm)

# lights, world, broadside camera (look along -Z at the x-y radial plane)
for rot, e in (((0.5, 0.2, 0.3), 4.0), ((-0.4, -0.3, 1.0), 2.5), ((0, 0.9, 0.4), 2.0)):
    l = bpy.data.lights.new("S", "SUN"); l.energy = e; o = bpy.data.objects.new("S", l); o.rotation_euler = rot; bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.02, 0.03, 1); bpy.context.scene.world = w
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); bpy.context.collection.objects.link(cam)
cam.data.clip_start = 1e-7; cam.data.clip_end = 1.0; cam.data.lens = 34
cam.location = (0.0, 0.0, 2.15e-4); cam.rotation_euler = (0, 0, 0)   # straight down -Z onto the radial plane
bpy.context.scene.camera = cam
sc = bpy.context.scene
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = e; break
    except TypeError: continue
sc.frame_start = 1; sc.frame_end = NF; sc.render.fps = 30; sc.render.resolution_x = 1280; sc.render.resolution_y = 720
for scr in bpy.data.screens:
    for ar in scr.areas:
        if ar.type == "VIEW_3D":
            for sp in ar.spaces:
                if sp.type == "VIEW_3D":
                    sp.clip_start = 1e-7; sp.clip_end = 1.0; sp.shading.type = "RENDERED"; sp.region_3d.view_perspective = "CAMERA"
OUT = REPO + "/blender_demo/scenes/" + OUTB
bpy.ops.wm.save_as_mainfile(filepath=OUT)
if STILL:
    sc.frame_set(NF // 2); sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = REPO + "/blender_demo/output/marg_view_still.png"; bpy.ops.render.render(write_still=True)
    print("[marg] STILL -> output/marg_view_still.png", flush=True)
print(f"[marg] SAVED {OUT}", flush=True)
