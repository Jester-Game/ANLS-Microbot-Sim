"""Build a VIEWABLE swarm scene for Sid to navigate: his real base scene (artery + coil +
probe, his placements) + a visible swarm of instanced microbots inside a translucent vessel.
Sets viewport to Material shading so it opens showing everything. Saves as a NEW file
(does NOT touch anls_base_scene.blend). Then open the saved file in the GUI.
"""
import bpy, numpy as np
from mathutils import Matrix, Vector

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
BASE = REPO + "/blender_demo/scenes/anls_base_scene.blend"
BOT = REPO + "/blender_demo/assets/bot_lod_real.obj"
CSV = REPO + "/centerline_blender_FULL.csv"
OUT = REPO + "/blender_demo/scenes/anls_swarm_view.blend"
N = 18000

bpy.ops.wm.open_mainfile(filepath=BASE)

# translucent artery so the swarm shows through
art = next((o for o in bpy.data.objects if o.name == "Artery"), None)
if art and art.data.materials:
    m = art.data.materials[0]; b = m.node_tree.nodes.get("Principled BSDF")
    if b and "Alpha" in b.inputs: b.inputs["Alpha"].default_value = 0.30
    for a, v in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED"), ("show_transparent_back", False)):
        try: setattr(m, a, v)
        except Exception: pass

# bots along the whole visible vessel so it reads as a flowing stream
cl = np.genfromtxt(CSV, delimiter=",", names=True)
s = np.asarray(cl["s"]); band = np.where((s > 0.004) & (s < 0.16))[0]
np.random.seed(2); sel = band[np.random.randint(0, len(band), N)]
P = np.stack([cl["x"][sel], cl["y"][sel], cl["z"][sel]], axis=1)
r = np.asarray(cl["r"])[sel]; ang = np.random.uniform(0, 2*np.pi, N); frac = np.sqrt(np.random.uniform(0, 1, N))
Nv = np.stack([cl["nx"][sel], cl["ny"][sel], cl["nz"][sel]], axis=1)
Bv = np.stack([cl["bx"][sel], cl["by"][sel], cl["bz"][sel]], axis=1)
pts = P + (r*frac)[:, None]*(np.cos(ang)[:, None]*Nv + np.sin(ang)[:, None]*Bv)
me = bpy.data.meshes.new("Swarm"); me.from_pydata([tuple(p) for p in pts], [], [])
sw = bpy.data.objects.new("Swarm", me); bpy.context.collection.objects.link(sw)

# bot LOD instance source, visible ~0.5mm, glowing cyan so individuals pop when zoomed
bpy.ops.wm.obj_import(filepath=BOT)
src = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]; src.name = "Microbot_LOD"
for o in bpy.context.selected_objects: o.select_set(False)
src.select_set(True); bpy.context.view_layer.objects.active = src
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
src.data.transform(Matrix.Scale(0.0005 / (max(src.dimensions) or 1), 4)); src.data.update()
try: bpy.ops.object.shade_smooth()
except Exception: pass
mt = bpy.data.materials.new("BotMat"); mt.use_nodes = True; bp = mt.node_tree.nodes.get("Principled BSDF")
bp.inputs["Base Color"].default_value = (0.25, 0.95, 1, 1); bp.inputs["Metallic"].default_value = 0.7
bp.inputs["Emission Color"].default_value = (0.2, 0.9, 1, 1); bp.inputs["Emission Strength"].default_value = 3.0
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
sw.modifiers.new("SwarmGN", "NODES").node_group = ng

# frame a camera on a mid-vessel region and set viewport to Material shading so it opens lit
mid = int(np.argmin(np.abs(s - 0.05)))
tumor = Vector((float(cl["x"][mid]), float(cl["y"][mid]), float(cl["z"][mid])))
cam = bpy.context.scene.camera
if cam:
    cam.location = tumor + Vector((0.03, -0.05, 0.02))
    for c in list(cam.constraints):
        if c.type == "TRACK_TO" and c.target: c.target.location = tumor
for wsp in bpy.data.workspaces:
    for scr in wsp.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D":
                        sp.shading.type = "MATERIAL"

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"[view] built {OUT}: {N} bots in translucent artery, Material viewport, camera on tumor zone", flush=True)
