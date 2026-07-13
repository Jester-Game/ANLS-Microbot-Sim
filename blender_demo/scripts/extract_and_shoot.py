"""Extract ONE object (with its materials/textures) from a source .blend into a clean
single-asset .blend, then render a recognizable beauty shot. Read-only on the source.
Args after --:  SRC_BLEND  OBJ_NAME  OUT_BLEND  OUT_PNG
"""
import bpy, sys, os

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OBJ, OUT_BLEND, OUT_PNG = a[0], a[1], a[2], a[3]

bpy.ops.wm.read_factory_settings(use_empty=True)

# --- append the object + its dependencies (mesh, materials, images) ---
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    if OBJ not in src.objects:
        print("OBJECT NOT IN SOURCE:", OBJ, "| have:", list(src.objects)[:20], flush=True)
        sys.exit(1)
    dst.objects = [OBJ]
loaded = [o for o in bpy.data.objects if o.name == OBJ or o.name.startswith(OBJ)]
ob = loaded[0]
bpy.context.scene.collection.objects.link(ob)
mats = [m.name for m in ob.data.materials] if ob.type == "MESH" and ob.data.materials else []
print(f"EXTRACTED {ob.name}: faces={len(ob.data.polygons) if ob.type=='MESH' else 'n/a'} "
      f"dims=({ob.dimensions.x:.3g},{ob.dimensions.y:.3g},{ob.dimensions.z:.3g}) mats={mats}", flush=True)

# --- save the clean asset (real scale, materials intact) BEFORE any render transforms ---
os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED ASSET", OUT_BLEND, flush=True)

# --- now set up a throwaway beauty shot (transforms here do NOT touch the saved asset) ---
for o in bpy.context.selected_objects: o.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
maxd = max(ob.dimensions) or 1.0
ob.scale = (2.4 / maxd,) * 3
bpy.context.view_layer.update()
ob.location = (0, 0, 0)
try: bpy.ops.object.shade_smooth()
except Exception: pass

scene = bpy.context.scene
for loc, e in (((-6, -8, 6), 3000), ((7, -6, 3), 1400), ((0, -5, -7), 800)):
    l = bpy.data.lights.new("L", "AREA"); l.energy = e; l.size = 8
    o = bpy.data.objects.new("L", l); o.location = loc; bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.025, 1); scene.world = w
camd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", camd)
cam.location = (3.2, -6.5, 3.2); bpy.context.collection.objects.link(cam)
tg = bpy.data.objects.new("T", None); bpy.context.collection.objects.link(tg)
cn = cam.constraints.new("TRACK_TO"); cn.target = tg; cn.track_axis = "TRACK_NEGATIVE_Z"; cn.up_axis = "UP_Y"
scene.camera = cam
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: scene.render.engine = eng; break
    except TypeError: continue
try: scene.eevee.taa_render_samples = 32
except Exception: pass
scene.render.resolution_x = 1280; scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"; scene.render.filepath = OUT_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT_PNG, flush=True)
