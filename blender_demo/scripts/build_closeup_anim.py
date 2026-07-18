"""CLOSE-UP crowding: RBC/WBC/platelet at ACCURATE size advecting past a real microbot
(Microbot_Asy, accurate 26um), slow-motion. Cells from cell_flow (real advection). Distance
LOD context: full-res cells (few thousand) near the camera; full density beyond = red fluid
(physically unrenderable as meshes, ~28M/mm). Renders PNG sequence.
Args after --: <n_frames> <out_prefix.mp4> [still]
"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["200", "closeup.mp4"]
NF = int(a[0]); OUTNAME = a[1]; STILL = len(a) > 2 and a[2] == "still"
REPO = "/Users/sid/Downloads/ANLS_Rebuild"
LIB = REPO + "/blender_demo/ASSET_LIBRARY"
RBCOBJ = "/Users/sid/Downloads/ANLS_Models/07_RBC/model_0.obj"
SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
CSV = REPO + "/centerline_blender_FULL.csv"
SCR = "/private/tmp/claude-501/-Users-sid-Downloads-ANLS-Rebuild/11169965-5368-43be-8318-4c7ce468e197/scratchpad"
CELLPREF = SCR + "/cells_local"

bpy.ops.wm.read_factory_settings(use_empty=True)

def unit_mesh_from_obj(path, target, name, rgba, emit=0.0, metal=0.0):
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
    b.inputs["Base Color"].default_value = rgba; b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = 0.4
    if emit > 0: b.inputs["Emission Color"].default_value = rgba; b.inputs["Emission Strength"].default_value = emit
    ob.data.materials.clear(); ob.data.materials.append(m)
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    ob.location = (1, 1, 1); ob.hide_render = False; ob.hide_viewport = False
    return ob

def mesh_from_blend(path, target, name, rgba):
    with bpy.data.libraries.load(path, link=False) as (s, d): d.objects = list(s.objects)
    objs = [o for o in d.objects if o]
    for o in objs: bpy.context.scene.collection.objects.link(o)
    ms = [o for o in objs if o.type == "MESH"]
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in ms: o.select_set(True);
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    ob.hide_render = ob.hide_viewport = False
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.data.transform(Matrix.Scale(target / (max(ob.dimensions) or 1), 4)); ob.data.update()
    m = bpy.data.materials.new(name + "M"); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    ob.data.materials.clear(); ob.data.materials.append(m); ob.location = (1, 1, 1)
    return ob

# instance sources at accurate sizes
rbc_src = unit_mesh_from_obj(RBCOBJ, 8e-6, "RBCsrc", (0.75, 0.12, 0.10, 1))
wbc_src = mesh_from_blend(LIB + "/wbc.blend", 12e-6, "WBCsrc", (0.92, 0.92, 0.96, 1))
plt_src = mesh_from_blend(LIB + "/platelet.blend", 3e-6, "PLTsrc", (0.93, 0.78, 0.30, 1))
# real microbot
with bpy.data.libraries.load(SRC, link=False) as (s, d): d.objects = ["Microbot_Asy"]
mb = [o for o in d.objects if o][0]; mb.name = "MicrobotSrc"; bpy.context.scene.collection.objects.link(mb)
for o in bpy.context.selected_objects: o.select_set(False)
mb.select_set(True); bpy.context.view_layer.objects.active = mb
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mb.data.transform(Matrix.Scale(38e-6 / (max(mb.dimensions) or 1), 4)); mb.data.update()  # hero, mild exaggeration
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")   # center geometry on origin so instances aren't offset off-frame
mbm = bpy.data.materials.new("MBM"); mbm.use_nodes = True; b = mbm.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.55, 0.62, 0.78, 1); b.inputs["Metallic"].default_value = 0.85; b.inputs["Roughness"].default_value = 0.25
b.inputs["Emission Color"].default_value = (0.25, 0.85, 1, 1); b.inputs["Emission Strength"].default_value = 7.0
mb.data.materials.clear(); mb.data.materials.append(mbm); mb.location = (1, 1, 1)
mb.hide_render = False; mb.hide_viewport = False   # source hide_render hides instances (known trap)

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

# load cell advection + types
meta = json.load(open(CELLPREF + "_meta.json")); N = meta["n_cells"]; F = meta["n_frames"]
xyz = np.fromfile(CELLPREF + "_xyz.f32", dtype=np.float32).reshape(F, N, 3)
ct = np.fromfile(CELLPREF + "_type.i8", dtype=np.int8)
isR, isW, isP = ct == 0, ct == 1, ct == 2
sel = np.linspace(0, F - 1, NF).astype(int)

# a hero microbot placed among the cells (near cell centroid), instanced once
region_c = Vector(tuple(xyz[F // 2].mean(axis=0)))
bot_pos = region_c + Vector((2.0e-5, -2.6e-5, 1.3e-5))   # bring the hero bot toward the camera, in front of cells
mbpts = bpy.data.meshes.new("MBpts"); mbob = bpy.data.objects.new("MBpts", mbpts); bpy.context.collection.objects.link(mbob)
mbpts.from_pydata([tuple(bot_pos)], [], [])
ng = bpy.data.node_groups.new("MBGN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput"); iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); oi = ng.nodes.new("GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = mb
if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"]); ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"]); ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
mbob.modifiers.new("MBGN", "NODES").node_group = ng

def setpts(mesh, pos):
    mesh.clear_geometry(); mesh.vertices.add(len(pos)); mesh.vertices.foreach_set("co", pos.reshape(-1)); mesh.update_tag()

def upd(scene, depsgraph=None):
    f = max(0, min(scene.frame_current - 1, NF - 1)); fr = xyz[int(sel[f])]
    setpts(rbc_m, fr[isR]); setpts(wbc_m, fr[isW]); setpts(plt_m, fr[isP])
    print(f"[cu] frame {f}: {isR.sum()} RBC + {isW.sum()} WBC + {isP.sum()} PLT", flush=True)
bpy.app.handlers.frame_change_pre.append(upd)

# lights + camera close on the region
for rot, e in (((0.6, 0.2, 0.3), 4.0), ((-0.5, -0.4, 1.2), 2.5), ((0, 1.0, 0.4), 2.0)):
    l = bpy.data.lights.new("Sun", "SUN"); l.energy = e; o = bpy.data.objects.new("Sun", l); o.rotation_euler = rot; bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.03, 1); bpy.context.scene.world = w
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); bpy.context.collection.objects.link(cam)
cam.data.clip_start = 1e-7; cam.data.clip_end = 1.0; cam.data.lens = 45
cam.location = bot_pos + Vector((5.5e-5, -7e-5, 3.5e-5))
tg = bpy.data.objects.new("T", None); tg.location = bot_pos; bpy.context.collection.objects.link(tg)
cn = cam.constraints.new("TRACK_TO"); cn.target = tg; cn.track_axis = "TRACK_NEGATIVE_Z"; cn.up_axis = "UP_Y"
bpy.context.scene.camera = cam

sc = bpy.context.scene
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = e; break
    except TypeError: continue
sc.eevee.taa_render_samples = 24 if STILL else 16
sc.frame_start = 1; sc.frame_end = NF; sc.render.fps = 30
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
print(f"[cu] {N} cells ({isR.sum()}R/{isW.sum()}W/{isP.sum()}P), {NF} frames, region={tuple(round(v,4) for v in region_c)}", flush=True)
_dg = bpy.context.evaluated_depsgraph_get()
_mbc = sum(1 for i in _dg.object_instances if i.is_instance and i.parent and i.parent.original and i.parent.original.name == "MBpts")
print(f"[cu] BOT instances={_mbc} mb_faces={len(mb.data.polygons)} hide={mb.hide_render} bot_pos={tuple(round(v,5) for v in bot_pos)} cam={tuple(round(v,5) for v in cam.location)}", flush=True)
OUT = REPO + "/blender_demo/output/" + OUTNAME
if STILL:
    sc.render.image_settings.file_format = "PNG"; sc.frame_set(NF // 2)
    sc.render.filepath = OUT[:-4] + "_still.png"; bpy.ops.render.render(write_still=True)
    print(f"[cu] STILL -> {OUT[:-4]}_still.png", flush=True)
else:
    seqdir = OUT[:-4] + "_frames"; os.makedirs(seqdir, exist_ok=True)
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = seqdir + "/f_"
    bpy.ops.render.render(animation=True); print(f"[cu] DONE seq -> {seqdir}", flush=True)
