"""Test the ACTUAL live-demo stack cost: the real scene (1.9M artery + coil + probe)
+ N microbots instanced on points via Geometry Nodes (exactly how the live subscriber
draws the swarm), rendered one frame. Reports effective faces + single-frame render time
(a proxy for realtime feasibility). Peak RAM captured by the /usr/bin/time -l wrapper.
Read-only on the scene (never saves). Arg after -- : N bots.
"""
import bpy, sys, time, numpy as np
from mathutils import Matrix

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["10000"]
N = int(a[0])
REPO = "/Users/sid/Downloads/ANLS_Rebuild"
SCENE = REPO + "/blender_demo/scenes/anls_base_scene.blend"
BOT = REPO + "/blender_demo/assets/bot_lod_real.obj"
CSV = REPO + "/centerline_blender_FULL.csv"
OUT = REPO + f"/blender_demo/output/livestack_{N}.png"

bpy.ops.wm.open_mainfile(filepath=SCENE)

# N bot positions inside the vessel (from the real centerline + radial offset)
cl = np.genfromtxt(CSV, delimiter=",", names=True)
np.random.seed(0)
M = len(cl["x"]); sel = np.random.randint(0, M, N)
P = np.stack([cl["x"][sel], cl["y"][sel], cl["z"][sel]], axis=1)
r = np.asarray(cl["r"])[sel]
ang = np.random.uniform(0, 2*np.pi, N); frac = np.sqrt(np.random.uniform(0, 1, N))
Nv = np.stack([cl["nx"][sel], cl["ny"][sel], cl["nz"][sel]], axis=1)
Bv = np.stack([cl["bx"][sel], cl["by"][sel], cl["bz"][sel]], axis=1)
pts = P + (r*frac)[:, None] * (np.cos(ang)[:, None]*Nv + np.sin(ang)[:, None]*Bv)

me = bpy.data.meshes.new("Swarm"); me.from_pydata([tuple(p) for p in pts], [], [])
ob = bpy.data.objects.new("Swarm", me); bpy.context.collection.objects.link(ob)

# bot LOD instance source, normalized to a visible ~0.4mm and given an emissive material
bpy.ops.wm.obj_import(filepath=BOT)
src = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]; src.name = "BotSrc"
for o in bpy.context.selected_objects: o.select_set(False)
src.select_set(True); bpy.context.view_layer.objects.active = src
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
src.data.transform(Matrix.Scale(0.0004 / (max(src.dimensions) or 1), 4)); src.data.update()
mat = bpy.data.materials.new("Bot"); mat.use_nodes = True
bp = mat.node_tree.nodes.get("Principled BSDF")
bp.inputs["Base Color"].default_value = (0.2, 0.9, 1.0, 1); bp.inputs["Metallic"].default_value = 0.8
bp.inputs["Emission Color"].default_value = (0.15, 0.7, 1.0, 1); bp.inputs["Emission Strength"].default_value = 2.0
src.data.materials.clear(); src.data.materials.append(mat)
src.hide_render = True; src.hide_viewport = True
bot_faces = len(src.data.polygons)

# Geometry Nodes: instance the bot on the swarm points (the live-subscriber method)
ng = bpy.data.node_groups.new("SwarmGN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gin = ng.nodes.new("NodeGroupInput"); gout = ng.nodes.new("NodeGroupOutput")
iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
if "As Instance" in [s.name for s in oi.inputs]:
    oi.inputs["As Instance"].default_value = True
ng.links.new(gin.outputs["Geometry"], iop.inputs["Points"])
ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(iop.outputs["Instances"], gout.inputs["Geometry"])
ob.modifiers.new("SwarmGN", "NODES").node_group = ng

sc = bpy.context.scene
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: continue
try: sc.eevee.taa_render_samples = 16
except Exception: pass
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT
t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
rt = f"~{1/dt:.0f} fps realtime-feasible" if dt < 1.5 else f"{dt:.1f}s (offline render)"
print(f"LIVESTACK N={N} bots x {bot_faces}f = {N*bot_faces:,} eff faces | 1-frame render {dt:.1f}s | {rt}", flush=True)
