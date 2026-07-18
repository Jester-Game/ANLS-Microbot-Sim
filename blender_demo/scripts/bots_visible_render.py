"""Proof shot: 40K microbots instanced inside a TRANSLUCENT real artery, so the swarm
is visible. Confirms transparency + swarm render on the Mac Studio. Read-only on scene."""
import bpy, sys, time, numpy as np
from mathutils import Matrix, Vector
N = 40000
REPO = "/Users/sid/Downloads/ANLS_Rebuild"
SCENE = REPO + "/blender_demo/scenes/anls_base_scene.blend"
BOT = REPO + "/blender_demo/assets/bot_lod_real.obj"
CSV = REPO + "/centerline_blender_FULL.csv"
OUT = REPO + "/blender_demo/output/bots_visible_40k.png"

bpy.ops.wm.open_mainfile(filepath=SCENE)

# make the artery translucent so bots inside show
art = next((o for o in bpy.data.objects if o.name == "Artery"), None)
if art and art.data.materials:
    m = art.data.materials[0]; b = m.node_tree.nodes.get("Principled BSDF")
    if b and "Alpha" in b.inputs: b.inputs["Alpha"].default_value = 0.18
    for attr, val in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
        try: setattr(m, attr, val)
        except Exception: pass

# bots concentrated near the tumor zone (s=50mm) for a visible dense swarm
cl = np.genfromtxt(CSV, delimiter=",", names=True)
s = np.asarray(cl["s"]); band = np.where((s > 0.02) & (s < 0.09))[0]
np.random.seed(1); sel = band[np.random.randint(0, len(band), N)]
P = np.stack([cl["x"][sel], cl["y"][sel], cl["z"][sel]], axis=1)
r = np.asarray(cl["r"])[sel]; ang = np.random.uniform(0, 2*np.pi, N); frac = np.sqrt(np.random.uniform(0, 1, N))
Nv = np.stack([cl["nx"][sel], cl["ny"][sel], cl["nz"][sel]], axis=1)
Bv = np.stack([cl["bx"][sel], cl["by"][sel], cl["bz"][sel]], axis=1)
pts = P + (r*frac)[:, None]*(np.cos(ang)[:, None]*Nv + np.sin(ang)[:, None]*Bv)
me = bpy.data.meshes.new("Swarm"); me.from_pydata([tuple(p) for p in pts], [], [])
ob = bpy.data.objects.new("Swarm", me); bpy.context.collection.objects.link(ob)

bpy.ops.wm.obj_import(filepath=BOT)
src = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]; src.name = "BotSrc"
for o in bpy.context.selected_objects: o.select_set(False)
src.select_set(True); bpy.context.view_layer.objects.active = src
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
src.data.transform(Matrix.Scale(0.0009 / (max(src.dimensions) or 1), 4)); src.data.update()
mt = bpy.data.materials.new("Bot"); mt.use_nodes = True; bp = mt.node_tree.nodes.get("Principled BSDF")
bp.inputs["Base Color"].default_value = (0.2, 0.95, 1, 1)
bp.inputs["Emission Color"].default_value = (0.2, 0.9, 1, 1); bp.inputs["Emission Strength"].default_value = 4.0
src.data.materials.clear(); src.data.materials.append(mt); src.hide_render = True; src.hide_viewport = True

ng = bpy.data.node_groups.new("SwarmGN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gin = ng.nodes.new("NodeGroupInput"); gout = ng.nodes.new("NodeGroupOutput")
iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); oi = ng.nodes.new("GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = src
if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
ng.links.new(gin.outputs["Geometry"], iop.inputs["Points"]); ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(iop.outputs["Instances"], gout.inputs["Geometry"])
ob.modifiers.new("SwarmGN", "NODES").node_group = ng

# camera closer on the tumor/coil band
tz = int(np.argmin(np.abs(s - 0.05))); tumor = Vector((float(cl["x"][tz]), float(cl["y"][tz]), float(cl["z"][tz])))
cam = bpy.context.scene.camera
if cam:
    cam.location = tumor + Vector((0.05, -0.07, 0.04))
    for c in list(cam.constraints):
        if c.type == "TRACK_TO": c.target.location = tumor
sc = bpy.context.scene
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: continue
try: sc.eevee.taa_render_samples = 24
except Exception: pass
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT
t = time.time(); bpy.ops.render.render(write_still=True)
print(f"VISIBLE N={N} translucent-artery render {time.time()-t:.1f}s -> {OUT}", flush=True)
