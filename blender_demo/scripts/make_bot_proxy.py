"""
Blender-headless: build a clean LOW-POLY helical microbot proxy for the 20k swarm.
The detailed Microbot_Asy (128k faces, multi-island assembly) can't be decimated
sensibly and is overkill for tiny distant instances. A low-poly helix captures the
magnetic-helical-swimmer shape at swarm scale (~few hundred tris). Detailed asset
stays for hero shots. Real bot ~ 20um long x 3um dia (~6.7:1); proxy matches aspect.
Run via: python safe_blender.py make_bot_proxy.py
"""
import bpy, math

OUT = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets/bot_proxy.obj"
TURNS = 4
RADIUS = 1.0
LENGTH = 6.7          # 6.7:1 aspect ~ 20um x 3um
PTS = 40             # spline resolution along the helix
BEVEL_DEPTH = 0.28   # filament thickness
BEVEL_RES = 2        # low -> ~6-sided tube

bpy.ops.wm.read_factory_settings(use_empty=True)

cu = bpy.data.curves.new("helix", "CURVE")
cu.dimensions = "3D"
cu.bevel_depth = BEVEL_DEPTH
cu.bevel_resolution = BEVEL_RES
cu.use_fill_caps = True
sp = cu.splines.new("POLY")
sp.points.add(PTS - 1)
for i in range(PTS):
    t = i / (PTS - 1)
    ang = TURNS * 2 * math.pi * t
    sp.points[i].co = (math.cos(ang) * RADIUS, math.sin(ang) * RADIUS, t * LENGTH, 1.0)

ob = bpy.data.objects.new("BotProxy", cu)
bpy.context.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.convert(target="MESH")
me = bpy.context.view_layer.objects.active.data
# center origin + orient long axis along Z already
print(f"[proxy] helical bot proxy: {len(me.vertices)} verts, {len(me.polygons)} faces", flush=True)

bpy.ops.wm.obj_export(filepath=OUT, export_selected_objects=True)
print(f"[proxy] wrote {OUT}", flush=True)
