"""OVERVIEW animation: the real captured microbot swarm trajectory streaming through the
LOD artery. Bots exaggerated + emissive (accurate size is sub-pixel at overview; close-up
scene uses true scale). Frame-change handler drives bot positions from the captured data.
Renders to mp4. Args after --: <n_anim_frames> <out_mp4> [cam: over|side|top]
"""
import bpy, sys, json, numpy as np
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["300", "overview.mp4", "over"]
NANIM = int(a[0]); OUTNAME = a[1]; CAM = a[2] if len(a) > 2 else "over"
REPO = "/Users/sid/Downloads/ANLS_Rebuild"
BASE = REPO + "/blender_demo/scenes/anls_base_scene.blend"
LODB = REPO + "/blender_demo/ASSET_LIBRARY/ulnar_artery_LOD.blend"
SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
SCR = "/private/tmp/claude-501/-Users-sid-Downloads-ANLS-Rebuild/11169965-5368-43be-8318-4c7ce468e197/scratchpad"
PREFIX = SCR + "/swarm_anim"
OUT = REPO + "/blender_demo/output/" + OUTNAME

bpy.ops.wm.open_mainfile(filepath=BASE)

# swap artery mesh to the LOD (7x lighter) + translucent
with bpy.data.libraries.load(LODB, link=False) as (s, d):
    d.meshes = [m for m in s.meshes]
lod = [m for m in d.meshes if m][0]
artery = next(o for o in bpy.data.objects if o.name == "Artery")
artery.data = lod
am = bpy.data.materials.new("ArteryGlass"); am.use_nodes = True
ab = am.node_tree.nodes.get("Principled BSDF")
ab.inputs["Base Color"].default_value = (0.80, 0.12, 0.12, 1); ab.inputs["Alpha"].default_value = 0.12
for at, v in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
    try: setattr(am, at, v)
    except Exception: pass
artery.data.materials.clear(); artery.data.materials.append(am)

# bot instance = glowing sphere (overview: bots read as bright points; real microbot geometry is for close-ups)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.0009)
bot = bpy.context.active_object; bot.name = "BotSrc"; bot.location = (1, 1, 1)
bot.hide_render = False; bot.hide_viewport = False
bm = bpy.data.materials.new("BotMat"); bm.use_nodes = True
bb = bm.node_tree.nodes.get("Principled BSDF")
bb.inputs["Base Color"].default_value = (0.2, 0.9, 1, 1)
bb.inputs["Emission Color"].default_value = (0.35, 0.95, 1, 1); bb.inputs["Emission Strength"].default_value = 28.0
bot.data.materials.clear(); bot.data.materials.append(bm)
try: bpy.ops.object.shade_smooth()
except Exception: pass

# swarm point mesh + GN instance
me = bpy.data.meshes.new("SwarmPts"); ob = bpy.data.objects.new("SwarmPts", me)
bpy.context.collection.objects.link(ob)
ng = bpy.data.node_groups.new("SwarmGN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); oi = ng.nodes.new("GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = bot
if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"]); ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
ob.modifiers.new("SwarmGN", "NODES").node_group = ng

# load captured trajectory
xyz = np.fromfile(PREFIX + "_xyz.f32", dtype=np.float32).reshape(-1, 3)
counts = np.fromfile(PREFIX + "_counts.i64", dtype=np.int64)
off = np.concatenate([[0], np.cumsum(counts)]).astype(np.int64)
nf = len(counts)
sel = np.linspace(0, nf - 1, NANIM).astype(int)

def upd(scene, depsgraph=None):
    f = max(0, min(scene.frame_current - 1, NANIM - 1))
    fi = int(sel[f]); pos = xyz[off[fi]:off[fi + 1]]
    m = ob.data
    m.clear_geometry(); m.vertices.add(len(pos))
    m.vertices.foreach_set("co", pos.reshape(-1)); m.update_tag()
    print(f"[upd] anim-frame {f} src-frame {fi}: {len(pos)} bots placed", flush=True)
bpy.app.handlers.frame_change_pre.append(upd)

# camera
center = Vector((0.004, 0.008, -0.007))
cam = bpy.context.scene.camera; cam.data.clip_start = 1e-5; cam.data.clip_end = 100.0; cam.data.lens = 40
offs = {"over": Vector((0.16, -0.22, 0.11)), "side": Vector((0.28, 0.0, 0.02)), "top": Vector((0.02, 0.02, 0.30))}
cam.location = center + offs.get(CAM, offs["over"])
tgt = next((c.target for c in cam.constraints if c.type == "TRACK_TO" and c.target), None)
if tgt: tgt.location = center

sc = bpy.context.scene
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = e; break
    except TypeError: continue
try: sc.eevee.taa_render_samples = 16
except Exception: pass
sc.frame_start = 1; sc.frame_end = NANIM; sc.render.fps = 30
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
print(f"[anim] {NANIM} frames, {nf} captured, peak {counts.max()} bots, cam={CAM} -> {OUT}", flush=True)
if OUT.endswith(".png"):
    # STILL TEST: render one mid-animation frame to verify handler + framing
    sc.render.image_settings.file_format = "PNG"
    sc.frame_set(NANIM // 2); sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print(f"[anim] STILL TEST frame {NANIM//2} -> {OUT}", flush=True)
else:
    import os
    seqdir = (OUT[:-4] if OUT.endswith(".mp4") else OUT) + "_frames"
    os.makedirs(seqdir, exist_ok=True)
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = seqdir + "/f_"
    bpy.ops.render.render(animation=True)
    print(f"[anim] DONE PNG seq -> {seqdir}/f_####.png", flush=True)
