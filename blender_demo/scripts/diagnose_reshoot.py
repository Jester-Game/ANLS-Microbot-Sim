"""Diagnose the blank/dark assets: print real dims (detect flat discs) and re-shoot
with an elevated camera + strong lights + lighter world so even flat/dark meshes read.
Loads the SAVED hero blends (fast). Overwrites their thumbnails."""
import bpy, os

HERO  = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets_hero"
THUMB = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/thumbs"
# name, keep_real_material?
JOBS = [("rbc", False), ("wbc", False), ("platelet", False), ("macrophage", True)]

def clay():
    m = bpy.data.materials.new("clay"); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.85, 0.4, 0.4, 1)
    b.inputs["Roughness"].default_value = 0.45
    return m

for name, keep in JOBS:
    bpy.ops.wm.open_mainfile(filepath=f"{HERO}/{name}.blend")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        print(f"{name}: NO MESH", flush=True); continue
    ob = max(meshes, key=lambda o: len(o.data.polygons))
    d = ob.dimensions
    dims = sorted([d.x, d.y, d.z])
    flat = dims[0] / (dims[2] or 1)
    print(f"{name}: dims=({d.x:.3g},{d.y:.3g},{d.z:.3g}) flatness={flat:.3f} "
          f"({'FLAT DISC' if flat < 0.2 else 'roundish'}) faces={len(ob.data.polygons)}", flush=True)
    # normalize
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    ob.scale = (2.2 / (max(d) or 1),) * 3
    bpy.context.view_layer.update(); ob.location = (0, 0, 0)
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    if not keep:
        ob.data.materials.clear(); ob.data.materials.append(clay())
    sc = bpy.context.scene
    # brighter world so dark/flat things silhouette
    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.12, 0.14, 1); sc.world = w
    for loc, e in (((-5,-6,7),3500), ((6,-5,5),2200), ((0,-6,-3),1400), ((0,8,4),1800)):
        l = bpy.data.lights.new("L","AREA"); l.energy=e; l.size=9
        o = bpy.data.objects.new("L", l); o.location=loc; bpy.context.collection.objects.link(o)
    # ELEVATED camera to catch flat discs face-on
    cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd)
    cam.location = (2.2, -4.5, 5.0); bpy.context.collection.objects.link(cam)
    tg = bpy.data.objects.new("T", None); bpy.context.collection.objects.link(tg)
    cn = cam.constraints.new("TRACK_TO"); cn.target=tg; cn.track_axis="TRACK_NEGATIVE_Z"; cn.up_axis="UP_Y"
    sc.camera = cam
    for eng in ("BLENDER_EEVEE_NEXT","BLENDER_EEVEE"):
        try: sc.render.engine=eng; break
        except TypeError: continue
    try: sc.eevee.taa_render_samples=24
    except Exception: pass
    sc.render.resolution_x=512; sc.render.resolution_y=512
    sc.render.image_settings.file_format="PNG"; sc.render.filepath=f"{THUMB}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print(f"{name}: reshot", flush=True)
print("RESHOOT DONE", flush=True)
