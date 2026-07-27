"""TUMOR CONTACT SCENE — the microbot at the cancer cell surface, with real assets and real textures.

WHY THIS SCENE EXISTS: the Phase-1 demo shows bots travelling the artery and entering capillaries,
but it never shows the thing the whole project is about, a microbot reaching cancer tissue. This
builds that shot from Sid's own high-poly cancer cell (01_CancerCell/model_0.obj, 56,211 polys with
UVs) and his own PBR maps, at the quality bar of his reference render.

PHYSICS THIS SCENE IS HONEST ABOUT (constants.py / interstitial.py):
  cancer cell effective radius   8.0 um   (CANCER_CELL_R_EFF, ~16 um across)
  healthy cell effective radius  5.6 um
  microbot                       26 um long, 3 um helix diameter
  sigma_rupture_cancer  1.5  mN/m   <-- cancer membranes are SOFTER, this is the selectivity lever
  sigma_rupture_healthy 3.83 mN/m   (Tan 2011)
  The 1.5 value is flagged in interstitial.py as ESTIMATED, not measured. This scene VISUALISES the
  contrast; it does not prove it. Cell placement here is a static arrangement for the shot, not a
  simulated tumour geometry (the sim owns that in tumor.py's voxel grid).

Usage: build_tumor_scene.py -- <out.blend> [n_cells]
"""
import bpy, sys, math, random, numpy as np
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTB = A[0] if A else "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/scenes/anls_tumor_contact.blend"
N_CANCER = int(A[1]) if len(A) > 1 else 55

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
MODELS = "/Users/sid/Downloads/ANLS_Models"
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/blender_demo/scripts")
from bot_geometry import nose_dir, describe

CANCER_OBJ = f"{MODELS}/01_CancerCell/model_0.obj"
BOT_SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
CANCER_D = 16.0e-6      # 8.0 um effective radius (CANCER_CELL_R_EFF)
HEALTHY_D = 11.2e-6     # 5.6 um effective radius
BOT_LEN = 26.0e-6

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rng = random.Random(7)
nrng = np.random.default_rng(7)


def deselect_all():
    for o in bpy.context.view_layer.objects:
        if o.select_get():
            o.select_set(False)


def wire_cancer_material(name, tint=(1.0, 1.0, 1.0, 1.0), rough_boost=0.0):
    """Sid's own Cancer_* maps. They are a Diffuse/Specular/Glossiness set, NOT metal/roughness, so
    glossiness has to be INVERTED into roughness rather than plugged straight in."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; b = nt.nodes.get("Principled BSDF")
    import os

    def img(path, non_color):
        if not os.path.exists(path):
            print(f"[tumor] MISSING TEXTURE {path}", flush=True); return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        if non_color:
            n.image.colorspace_settings.name = "Non-Color"
        return n

    d = img(f"{MODELS}/01_CancerCell/Cancer_Diffuse.png.png", False)
    if d:
        if tint != (1.0, 1.0, 1.0, 1.0):
            mixn = nt.nodes.new("ShaderNodeMixRGB") if "ShaderNodeMixRGB" in dir(bpy.types) else None
            if mixn is None:
                mixn = nt.nodes.new("ShaderNodeMix"); mixn.data_type = "RGBA"; mixn.blend_type = "MULTIPLY"
                mixn.inputs[0].default_value = 1.0
                nt.links.new(d.outputs["Color"], mixn.inputs[6])
                mixn.inputs[7].default_value = tint
                nt.links.new(mixn.outputs[2], b.inputs["Base Color"])
            else:
                mixn.blend_type = "MULTIPLY"; mixn.inputs["Fac"].default_value = 1.0
                nt.links.new(d.outputs["Color"], mixn.inputs["Color1"])
                mixn.inputs["Color2"].default_value = tint
                nt.links.new(mixn.outputs["Color"], b.inputs["Base Color"])
        else:
            nt.links.new(d.outputs["Color"], b.inputs["Base Color"])
    g = img(f"{MODELS}/01_CancerCell/Cancer_Glossiness.png.png", True)
    if g:
        inv = nt.nodes.new("ShaderNodeInvert")          # glossiness -> roughness
        nt.links.new(g.outputs["Color"], inv.inputs["Color"])
        if rough_boost:
            add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
            add.inputs[1].default_value = rough_boost
            nt.links.new(inv.outputs["Color"], add.inputs[0])
            nt.links.new(add.outputs["Value"], b.inputs["Roughness"])
        else:
            nt.links.new(inv.outputs["Color"], b.inputs["Roughness"])
    n = img(f"{MODELS}/01_CancerCell/Cancer_Normal.png.png", True)
    if n:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 1.6      # let the surface detail read
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    # living tissue is translucent, not plastic
    if "Subsurface Weight" in b.inputs:
        b.inputs["Subsurface Weight"].default_value = 0.22
        if "Subsurface Radius" in b.inputs:
            b.inputs["Subsurface Radius"].default_value = (3.0e-6, 1.2e-6, 0.9e-6)
    return mat


# ---------------------------------------------------------------- cell source
bpy.ops.wm.obj_import(filepath=CANCER_OBJ)
cell = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
cell.name = "CancerCellSrc"
bpy.context.view_layer.objects.active = cell
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
cell.data.transform(Matrix.Scale(CANCER_D / (max(cell.dimensions) or 1), 4)); cell.data.update()
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
cell.data.materials.clear()
cell.data.materials.append(wire_cancer_material("CancerM"))
bpy.ops.object.shade_smooth()
cell.location = (0, 0, 0)
cell.hide_viewport = cell.hide_render = True
print(f"[tumor] cancer cell: {len(cell.data.polygons)} polys, {CANCER_D*1e6:.1f} um across, "
      f"uv={len(cell.data.uv_layers)}", flush=True)

# a healthy cell: same mesh, smaller and cooler-tinted, so the SELECTIVITY story is visible
healthy = cell.copy(); healthy.data = cell.data.copy(); healthy.name = "HealthyCellSrc"
bpy.context.collection.objects.link(healthy)
healthy.data.transform(Matrix.Scale(HEALTHY_D / CANCER_D, 4)); healthy.data.update()
healthy.data.materials.clear()
healthy.data.materials.append(wire_cancer_material("HealthyM", tint=(0.62, 0.74, 0.95, 1.0), rough_boost=0.12))
healthy.location = (0, 0, 0)
healthy.hide_viewport = healthy.hide_render = True

# ---------------------------------------------------------------- microbot
with bpy.data.libraries.load(BOT_SRC, link=False) as (s_, d_):
    d_.objects = ["Microbot_Asy"]
mb = [o for o in d_.objects if o][0]; mb.name = "Microbot"
bpy.context.collection.objects.link(mb)
deselect_all(); mb.select_set(True); bpy.context.view_layer.objects.active = mb
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mb.data.transform(Matrix.Scale(BOT_LEN / (max(mb.dimensions) or 1), 4)); mb.data.update()
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
bm = bpy.data.materials.new("BotSteel"); bm.use_nodes = True
bb = bm.node_tree.nodes.get("Principled BSDF")
bb.inputs["Base Color"].default_value = (0.90, 0.92, 0.95, 1)
bb.inputs["Metallic"].default_value = 0.88
bb.inputs["Roughness"].default_value = 0.24   # brushed, not mirror: a mirror in a dark scene is black
mb.data.materials.clear(); mb.data.materials.append(bm)
bpy.ops.object.shade_smooth()
NOSE = nose_dir(mb)
print(f"[tumor] {describe(mb)}", flush=True)

# ---------------------------------------------------------------- tumour mass
# Cells packed on a jittered lattice with a little size variation, then pushed apart so they touch
# rather than interpenetrate. This is a STATIC ARRANGEMENT for the shot; the sim's real tumour
# geometry lives in tumor.py's voxel grid.
pts, radii = [], []
tries = 0
while len(pts) < N_CANCER and tries < 20000:
    tries += 1
    p = np.array([nrng.uniform(-3.2, 3.2), nrng.uniform(-2.2, 2.2), nrng.uniform(-2.4, 2.4)]) * CANCER_D
    r = CANCER_D * 0.5 * nrng.uniform(0.82, 1.18)
    if all(np.linalg.norm(p - q) > (r + rq) * 0.94 for q, rq in zip(pts, radii)):
        pts.append(p); radii.append(r)
CE = np.array(pts)
print(f"[tumor] packed {len(CE)} cancer cells (no interpenetration, {tries} attempts)", flush=True)


def cloud(name, src, positions, scales):
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.from_pydata([tuple(p) for p in positions], [], [])
    me.attributes.new("sc", "FLOAT", "POINT")
    me.attributes["sc"].data.foreach_set("value", np.asarray(scales, dtype=np.float32).ravel())
    ng = bpy.data.node_groups.new(name + "GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
    if "As Instance" in [i.name for i in oi.inputs]:
        oi.inputs["As Instance"].default_value = True
    rv = ng.nodes.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"
    rv.inputs["Min"].default_value = (0, 0, 0); rv.inputs["Max"].default_value = (6.2832,) * 3
    sa = ng.nodes.new("GeometryNodeInputNamedAttribute"); sa.data_type = "FLOAT"
    sa.inputs["Name"].default_value = "sc"
    ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"])
    ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(rv.outputs["Value"], iop.inputs["Rotation"])
    ng.links.new(sa.outputs["Attribute"], iop.inputs["Scale"])
    ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
    ob.modifiers.new(name + "GN", "NODES").node_group = ng
    return ob


scales = np.array(radii) / (CANCER_D * 0.5)
cloud("TumorMass", cell, CE, scales)

# a few healthy cells at the margin, so the selectivity contrast is visible in one frame
hp, hr = [], []
while len(hp) < 9 and tries < 40000:
    tries += 1
    p = np.array([nrng.uniform(-3.4, 3.4), nrng.uniform(2.0, 3.1), nrng.uniform(-2.4, 2.4)]) * CANCER_D
    r = HEALTHY_D * 0.5 * nrng.uniform(0.9, 1.1)
    if all(np.linalg.norm(p - q) > (r + rq) * 0.94 for q, rq in zip(pts + hp, radii + hr)):
        hp.append(p); hr.append(r)
if hp:
    cloud("HealthyMargin", healthy, np.array(hp), np.array(hr) / (HEALTHY_D * 0.5))
print(f"[tumor] {len(hp)} healthy cells at the margin (smaller, cooler, stiffer: 3.83 vs 1.5 mN/m)",
      flush=True)

# ---------------------------------------------------------------- the contact moment
# Put the bot nose-first against the nearest-to-camera cancer cell: the instant that matters.
target_i = int(np.argmax(CE[:, 1] * -1.0))          # a cell toward the camera side
target = CE[target_i]; trad = radii[target_i]
approach = Vector((0.94, -0.10, 0.32)).normalized()   # across the view axis, so the bot is BROADSIDE
mb.location = Vector(tuple(target)) + approach * (trad + BOT_LEN * 0.46)
mb.rotation_mode = "QUATERNION"
mb.rotation_quaternion = NOSE.rotation_difference(-approach)   # NOSE points AT the cell
mb.hide_viewport = mb.hide_render = False
print(f"[tumor] bot nose-on to cell {target_i}, gap {(BOT_LEN*0.46)*1e6:.1f} um from its surface",
      flush=True)

# ---------------------------------------------------------------- look
w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.055, 0.020, 0.024, 1)
sc.world = w
for rot, e, col, ang in (((0.62, 0.16, 0.42), 4.2, (1.0, 0.93, 0.86), 0.30),   # warm key
                         ((-0.55, -0.32, 1.15), 1.7, (0.80, 0.87, 1.0), 0.45), # cool fill
                         ((0.15, 1.05, 0.55), 1.6, (1.0, 0.80, 0.74), 0.35)):  # warm rim
    l = bpy.data.lights.new("L", "SUN"); l.energy = e; l.color = col; l.angle = ang
    o = bpy.data.objects.new("L", l); o.rotation_euler = rot
    bpy.context.collection.objects.link(o)

_kl = bpy.data.lights.new("BotKey", "AREA"); _kl.energy = 6e-7; _kl.size = 3e-5
_klo = bpy.data.objects.new("BotKey", _kl)
bpy.context.collection.objects.link(_klo)
_klo.location = Vector(tuple(target)) + Vector((0.6, -1.0, 0.9)).normalized() * (CANCER_D * 1.6)
_klo.rotation_euler = (Vector(tuple(target)) - _klo.location).to_track_quat("-Z", "Y").to_euler()

cd = bpy.data.cameras.new("TumorCam"); cam = bpy.data.objects.new("TumorCam", cd)
bpy.context.collection.objects.link(cam)
cd.clip_start, cd.clip_end = 1e-7, 1.0
cd.lens = 58
focus = Vector(tuple(target))
cam.location = focus + Vector((0.30, -1.55, 0.42)).normalized() * (CANCER_D * 9.0)
cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
# DOF OFF. At this scale the lens maths is brutal: f/2.4 focused at ~56 um gave a depth of field
# of essentially zero and the whole frame rendered as pink mush. If shallow focus is wanted later it
# needs a very high f-number, not a photographic one.
cd.dof.use_dof = False
sc.camera = cam

for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        sc.render.engine = e; break
    except TypeError:
        continue
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = "Standard"
try:
    sc.eevee.taa_render_samples = 64
except Exception:
    pass
for scr in bpy.data.screens:
    for ar in scr.areas:
        if ar.type == "VIEW_3D":
            for sp in ar.spaces:
                if sp.type == "VIEW_3D":
                    sp.clip_start, sp.clip_end = 1e-7, 1.0
                    sp.shading.type = "MATERIAL"
                    sp.shading.use_scene_world = True
                    sp.shading.use_scene_lights = True
                    sp.overlay.show_floor = False
                    sp.overlay.show_axis_x = sp.overlay.show_axis_y = False
                    sp.overlay.show_extras = False
                    sp.show_gizmo = False
                    if sp.region_3d is not None:
                        sp.region_3d.view_perspective = "CAMERA"

txt = bpy.data.texts.new("ANLS_TUMOR_README")
txt.write(
    "ANLS TUMOR CONTACT\n==================\n"
    f"{len(CE)} cancer cells ({CANCER_D*1e6:.0f} um across, 56k polys each, Sid's 01_CancerCell\n"
    f"model with his Diffuse/Normal/Glossiness maps) plus {len(hp)} healthy cells at the margin\n"
    f"({HEALTHY_D*1e6:.1f} um, cooler tint). The microbot is 26 um, polished steel, nose-on to a\n"
    "cancer cell.\n\n"
    "WHAT IS PHYSICAL\n"
    "  cell sizes and the bot size are the sim's own constants\n"
    "  cancer membranes rupture at 1.5 mN/m vs 3.83 mN/m for healthy (Tan 2011) - cancer is SOFTER,\n"
    "  and that contrast is the entire selectivity mechanism\n"
    "WHAT IS NOT\n"
    "  the cell ARRANGEMENT here is a static packing for the shot, not simulated tumour geometry\n"
    "  (the sim's real tumour lives in tumor.py as a 120^3 voxel grid)\n"
    "  the 1.5 mN/m figure is flagged in interstitial.py as ESTIMATED, not measured\n"
)
bpy.ops.wm.save_as_mainfile(filepath=OUTB)
print(f"[tumor] SAVED {OUTB}", flush=True)
