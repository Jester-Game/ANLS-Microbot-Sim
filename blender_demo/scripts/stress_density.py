"""STRESS TEST: how big a chunk of TRUE-density blood (5.85um spacing) can we render before
it stops being tenable? One Blender process, growing packed bubbles, decimated RBC (~mid LOD),
headless EEVEE render of one frame each. Reports cells, faces, build time, render time, peak RAM.
This proxies GUI tenability (viewport interactivity tracks render/eval cost + RAM).

Usage: stress_density.py <counts csv>   e.g. 6000,50000,200000,500000,1000000
"""
import bpy, sys, time, resource, math, numpy as np
from mathutils import Matrix

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["6000,50000,200000,500000,1000000"]
COUNTS = [int(x) for x in a[0].split(",")]
RBCOBJ = "/Users/sid/Downloads/ANLS_Models/07_RBC/model_0.obj"
SPACING = 5.85e-6
rng = np.random.default_rng(0)

def rss_gb():
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / 1e9 if r > 1e7 else r / 1e6   # macOS ru_maxrss is bytes

bpy.ops.wm.read_factory_settings(use_empty=True)
# one shared decimated RBC source (mid LOD ~1.9k faces)
bpy.ops.wm.obj_import(filepath=RBCOBJ)
objs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
for o in bpy.context.selected_objects: o.select_set(False)
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1: bpy.ops.object.join()
rbc = bpy.context.view_layer.objects.active; rbc.name = "RBCsrc"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
m = rbc.modifiers.new("dec", "DECIMATE"); m.ratio = 0.12; bpy.ops.object.modifier_apply(modifier="dec")
rbc.data.transform(Matrix.Scale(8e-6 / (max(rbc.dimensions) or 1), 4)); rbc.data.update()
mat = bpy.data.materials.new("RBCm"); mat.use_nodes = True; b = mat.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.72, 0.11, 0.09, 1); b.inputs["Roughness"].default_value = 0.4
rbc.data.materials.clear(); rbc.data.materials.append(mat); rbc.location = (5, 5, 5)
faces_each = len(rbc.data.polygons)

# camera + light (fixed, framing the bubble center)
cam_d = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cam_d); bpy.context.collection.objects.link(cam)
cam.data.clip_start = 1e-7; cam.data.clip_end = 10.0
bpy.context.scene.camera = cam
ld = bpy.data.lights.new("S", "SUN"); lo = bpy.data.objects.new("S", ld); lo.rotation_euler = (0.6, 0.2, 0.3); ld.energy = 4.0
bpy.context.collection.objects.link(lo)
sc = bpy.context.scene
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = e; break
    except TypeError: continue
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.filepath = "/tmp/stress_out.png"; sc.render.image_settings.file_format = "PNG"

def build_cloud(n):
    side = (n * (SPACING ** 3)) ** (1 / 3)                 # cube side for n cells at true spacing
    ns = max(1, int(round(side / SPACING)))
    g = (np.arange(ns) - (ns - 1) / 2) * SPACING
    P = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
    P += rng.uniform(-0.3, 0.3, P.shape) * SPACING
    P = P[:n]
    me = bpy.data.meshes.new("cloud"); ob = bpy.data.objects.new("cloud", me); bpy.context.collection.objects.link(ob)
    me.from_pydata([tuple(p) for p in P], [], [])
    ng = bpy.data.node_groups.new("gn", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); oi = ng.nodes.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = rbc
    if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
    ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"]); ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
    ob.modifiers.new("gn", "NODES").node_group = ng
    # frame the camera on the cube
    cam.location = (side * 1.1, -side * 1.1, side * 0.5)
    import mathutils
    d = -cam.location.normalized(); cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y")
    return ob, side

print("count,faces_each,total_faces_M,side_um,build_s,render_s,peak_RAM_GB", flush=True)
for n in COUNTS:
    t0 = time.time(); ob, side = build_cloud(n); tb = time.time() - t0
    t1 = time.time(); bpy.ops.render.render(write_still=True); tr = time.time() - t1
    tf = n * faces_each / 1e6
    print(f"RESULT,{n},{faces_each},{tf:.0f},{side*1e6:.0f},{tb:.1f},{tr:.1f},{rss_gb():.2f}", flush=True)
    bpy.data.objects.remove(ob, do_unlink=True)   # free for next iter
print("STRESS DONE", flush=True)
